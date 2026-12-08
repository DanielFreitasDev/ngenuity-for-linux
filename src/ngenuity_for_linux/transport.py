"""Access to the keyboard through the Linux kernel, using only the standard library.

Two paths to interface 3 (commands):
- hidraw: the kernel HID driver is bound to the interface; we use the
  HIDIOCSFEATURE/HIDIOCGFEATURE ioctls on /dev/hidrawN.
- usbfs: the interface has no driver (this happens after some program
  "releases" it and never gives it back); we send SET_REPORT/GET_REPORT as a
  control transfer on /dev/bus/usb/BBB/DDD (USBDEVFS_CONTROL ioctl).

Keyboard notifications (acknowledgment, keys, game mode, brightness) always
arrive on interface 1, read from /dev/hidrawN.
"""

from __future__ import annotations

import ctypes
import fcntl
import glob
import os
import select
import threading
import time
from dataclasses import dataclass

from .i18n import LocalizedError
from .protocol import ACK_REPORT, REPORT_SIZE

SUPPORTED_IDS = {(0x03F0, 0x0591), (0x0951, 0x16E5)}
COMMAND_INTERFACE = 3
NOTIFY_INTERFACE = 1


class DeviceNotFound(LocalizedError):
    pass


class TransportError(LocalizedError):
    pass


def _ioc(direction: int, kind: str, number: int, size: int) -> int:
    return (direction << 30) | (size << 16) | (ord(kind) << 8) | number


_IOC_READ_WRITE = 3
FEATURE_LEN = REPORT_SIZE + 1  # report ID 0 + 64 bytes
HIDIOCSFEATURE = _ioc(_IOC_READ_WRITE, "H", 0x06, FEATURE_LEN)
HIDIOCGFEATURE = _ioc(_IOC_READ_WRITE, "H", 0x07, FEATURE_LEN)


class _CtrlTransfer(ctypes.Structure):
    # struct usbdevfs_ctrltransfer from <linux/usbdevice_fs.h>
    _fields_ = [
        ("bRequestType", ctypes.c_uint8),
        ("bRequest", ctypes.c_uint8),
        ("wValue", ctypes.c_uint16),
        ("wIndex", ctypes.c_uint16),
        ("wLength", ctypes.c_uint16),
        ("timeout", ctypes.c_uint32),
        ("data", ctypes.c_void_p),
    ]


USBDEVFS_CONTROL = _ioc(_IOC_READ_WRITE, "U", 0, ctypes.sizeof(_CtrlTransfer))
HID_SET_REPORT, HID_GET_REPORT = 0x09, 0x01
FEATURE_REPORT_ID0 = 0x0300  # type 3 (feature) << 8 | report ID 0
CONTROL_TIMEOUT_MS = 1000


@dataclass(frozen=True)
class DeviceNodes:
    vendor_id: int
    product_id: int
    usb_node: str  # /dev/bus/usb/BBB/DDD
    command_hidraw: str | None  # interface 3, if the HID driver is bound
    notify_hidraw: str | None  # interface 1


def _read(path: str) -> str:
    with open(path) as f:
        return f.read().strip()


def find_device() -> DeviceNodes:
    """Finds the keyboard through sysfs (without opening anything)."""
    for usb_dir in sorted(glob.glob("/sys/bus/usb/devices/*")):
        try:
            vid = int(_read(f"{usb_dir}/idVendor"), 16)
            pid = int(_read(f"{usb_dir}/idProduct"), 16)
        except (OSError, ValueError):
            continue
        if (vid, pid) not in SUPPORTED_IDS:
            continue
        bus = int(_read(f"{usb_dir}/busnum"))
        dev = int(_read(f"{usb_dir}/devnum"))
        name = os.path.basename(usb_dir)
        return DeviceNodes(
            vendor_id=vid,
            product_id=pid,
            usb_node=f"/dev/bus/usb/{bus:03d}/{dev:03d}",
            command_hidraw=_hidraw_of(usb_dir, name, COMMAND_INTERFACE),
            notify_hidraw=_hidraw_of(usb_dir, name, NOTIFY_INTERFACE),
        )
    raise DeviceNotFound("errors.keyboardNotFound")


def _hidraw_of(usb_dir: str, name: str, interface: int) -> str | None:
    nodes = glob.glob(f"{usb_dir}/{name}:1.{interface}/*/hidraw/hidraw*")
    return "/dev/" + os.path.basename(nodes[0]) if nodes else None


def _open(path: str, flags: int) -> int:
    try:
        return os.open(path, flags)
    except PermissionError as exc:
        raise TransportError("errors.permissionDenied", path=path) from exc


class CommandChannel:
    """Sends and reads 64-byte feature reports on interface 3."""

    def __init__(self, nodes: DeviceNodes):
        self.nodes = nodes
        self.mode = "hidraw" if nodes.command_hidraw else "usbfs"
        path = nodes.command_hidraw or nodes.usb_node
        self._fd = _open(path, os.O_RDWR)
        self._lock = threading.Lock()

    def close(self) -> None:
        os.close(self._fd)

    def set_feature(self, payload: bytes) -> None:
        if len(payload) != REPORT_SIZE:
            raise ValueError("the packet must be 64 bytes long")
        with self._lock:
            try:
                if self.mode == "hidraw":
                    fcntl.ioctl(self._fd, HIDIOCSFEATURE, b"\x00" + payload)
                else:
                    self._control(0x21, HID_SET_REPORT, payload)
            except OSError as exc:
                raise TransportError("errors.sendFailed", reason=str(exc)) from exc

    def get_feature(self) -> bytes:
        with self._lock:
            try:
                if self.mode == "hidraw":
                    buf = bytearray(FEATURE_LEN)
                    fcntl.ioctl(self._fd, HIDIOCGFEATURE, buf)
                    return bytes(buf[1:])
                return self._control(0xA1, HID_GET_REPORT, bytes(REPORT_SIZE))
            except OSError as exc:
                raise TransportError("errors.readFailed", reason=str(exc)) from exc

    def _control(self, request_type: int, request: int, data: bytes) -> bytes:
        buf = ctypes.create_string_buffer(data, REPORT_SIZE)
        xfer = _CtrlTransfer(
            request_type,
            request,
            FEATURE_REPORT_ID0,
            COMMAND_INTERFACE,
            REPORT_SIZE,
            CONTROL_TIMEOUT_MS,
            ctypes.cast(buf, ctypes.c_void_p),
        )
        fcntl.ioctl(self._fd, USBDEVFS_CONTROL, xfer)
        return buf.raw[:REPORT_SIZE]


class NotificationChannel:
    """Reads the ID 5 reports from interface 1 on a thread of its own.

    Forwards each report to the callback and releases whoever waits for the
    acknowledgment (05 AC AC AC), like HyperXDevice.RequestAck/WaitAck/EchoAck.
    """

    def __init__(self, nodes: DeviceNodes, on_report):
        if not nodes.notify_hidraw:
            raise TransportError("errors.notifyInterfaceMissing")
        self._fd = _open(nodes.notify_hidraw, os.O_RDONLY | os.O_NONBLOCK)
        self._on_report = on_report
        self._ack = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="hx-notify", daemon=True)
        self._thread.start()

    def request_ack(self) -> None:
        self._ack.clear()

    def wait_ack(self, timeout_s: float) -> bool:
        return self._ack.wait(timeout_s)

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=1)
        os.close(self._fd)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                ready, _, _ = select.select([self._fd], [], [], 0.2)
                if not ready:
                    continue
                report = os.read(self._fd, 64)
            except OSError:
                # Keyboard unplugged: notify and stop reading.
                self._on_report(None)
                return
            if report[:4] == ACK_REPORT:
                self._ack.set()
            self._on_report(report)


def wait_for_device(timeout_s: float, poll_s: float = 0.5) -> DeviceNodes | None:
    """Waits for the keyboard to appear (useful after reconnecting)."""
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            return find_device()
        except DeviceNotFound:
            if time.monotonic() >= deadline:
                return None
            time.sleep(poll_s)
