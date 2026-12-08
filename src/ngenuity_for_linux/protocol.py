"""USB protocol of the HyperX Alloy Origins (03f0:0591 and 0951:16e5).

Pure functions that build and parse packets; none of them touches USB.
Everything here was extracted from NGENUITY 2.39 (NGenuity2Helper.exe, classes
KeyboardAlloyOrigins, CMDKBAlloyOrigins* and ProfileAlloyOrigins) and checked
against a real keyboard (firmware 21.21).

Transport overview:
- Commands: 64-byte HID "feature" reports, report ID 0, on interface 3.
  The first byte is always 0x04 and the second is the command code.
- When byte 8 is 1, the keyboard acknowledges by sending the input report
  05 AC AC AC ... on interface 1 (collection 5). Afterwards, a GET feature
  returns the command echo: [04, cmd, 00, 01 (= accepted), ...].
- Commands that write to memory end with 0x02 (commit the write).

The indices in the "C# buf[n]" comments correspond to payload[n - 1] here,
because NGENUITY keeps the report ID in byte 0 of its buffer.
"""

from __future__ import annotations

from dataclasses import dataclass

REPORT_SIZE = 64
HEADER = 0x04

LED_SLOTS = 144  # 9 packets x 16 LEDs (some positions have no key)
LEDS_PER_PACKET = 16
PACKETS_PER_FRAME = 9
GRID_STRIDE = 6  # index = Y * 6 + X, for both LEDs and the key matrix

ONBOARD_PROFILES = 3  # profiles 0, 1 and 2 in the keyboard memory
APP_PROFILE_ID = 3  # "PC mode": NGENUITY uses 3 while it drives the keyboard live

MAX_SYNC_FRAMES = 110  # KeyboardAlloyOrigins.MaxSyncFrameCount
SYNC_FPS = 20  # KeyboardAlloyOrigins.FramePerSecond
MAX_MACROS = 100  # CMDKBAlloyOriginsSetMacro: table of 100 offsets
MACRO_TABLE_BYTES = 400
MACRO_MAX_BYTES = 65536

ACK_REPORT = bytes([0x05, 0xAC, 0xAC, 0xAC])
TAIL_MAGIC = bytes([0xAA, 0x55])


class Cmd:
    """Command codes (second byte of the packet)."""

    COMMIT = 0x02
    DEVICE_INFO = 0x05
    MACRO_BEGIN = 0x18
    MACRO_END = 0x19
    KEEP_ALIVE = 0xE0
    RELOAD = 0xF0
    DIRECT_FRAME = 0xF2

    GET_CURRENT_PROFILE = 0x56
    SET_CURRENT_PROFILE = 0x57
    GET_APP_PROFILE = 0x66
    SET_APP_PROFILE = 0x67

    # Slot 3 is the "PC mode": 0x26 + 16*3 = 0x56, the same code as the current
    # profile. It has its own key matrix, macros and settings, but it does not
    # store lighting (0x53 + 16*3 would collide with other commands): in PC mode
    # the colors come live from the program.
    @staticmethod
    def _slot(base: int, profile: int, allow_app: bool) -> int:
        last = APP_PROFILE_ID if allow_app else ONBOARD_PROFILES - 1
        if not 0 <= profile <= last:
            raise ValueError(f"invalid profile: {profile} (use 0 to {last})")
        return base + 16 * profile

    @classmethod
    def set_key_matrix(cls, profile: int) -> int:
        return cls._slot(0x21, profile, allow_app=True)

    @classmethod
    def sync_settings(cls, profile: int) -> int:
        return cls._slot(0x23, profile, allow_app=False)

    @classmethod
    def set_macros(cls, profile: int) -> int:
        return cls._slot(0x25, profile, allow_app=True)

    @classmethod
    def get_profile(cls, profile: int) -> int:
        return cls._slot(0x26, profile, allow_app=True)

    @classmethod
    def set_profile(cls, profile: int) -> int:
        return cls._slot(0x27, profile, allow_app=True)

    @classmethod
    def sync_frames(cls, profile: int) -> int:
        return cls._slot(0x53, profile, allow_app=False)


def command(cmd: int, ack: bool = False, param: int | None = None) -> bytes:
    """Command packet: 04 CMD 00 .. 00, with byte 8 = 1 when it asks for an acknowledgment."""
    buf = bytearray(REPORT_SIZE)
    buf[0] = HEADER
    buf[1] = cmd
    if param is not None:
        buf[8] = param & 0xFF
    elif ack:
        buf[8] = 1
    return bytes(buf)


def with_tail_magic(packet: bytes | bytearray) -> bytes:
    """Puts the AA 55 mark in the last two bytes (end of a data block written to memory)."""
    buf = bytearray(packet)
    buf[-2:] = TAIL_MAGIC
    return bytes(buf)


def is_accepted(echo: bytes, cmd: int) -> bool:
    """GET feature echo: [04, cmd, 00, 01]. CMDKBAlloyOriginsBase.VerifyCommand."""
    return len(echo) >= 4 and echo[1] == cmd and echo[3] == 1


# ---------------------------------------------------------------- lighting

Rgb = tuple[int, int, int]


def color_packets(colors: list[Rgb], marker: int) -> list[bytes]:
    """9 packets with 16 entries [marker, R, G, B].

    marker 0x81 = live frame (CMDKBAlloyOriginsShowLighting);
    marker 0x80 = frame written to memory (CMDKBAlloyOriginsSync).
    """
    if len(colors) != LED_SLOTS:
        raise ValueError(f"expected {LED_SLOTS} colors, got {len(colors)}")
    packets = []
    for p in range(PACKETS_PER_FRAME):
        buf = bytearray(REPORT_SIZE)
        for i in range(LEDS_PER_PACKET):
            r, g, b = colors[p * LEDS_PER_PACKET + i]
            buf[i * 4 : i * 4 + 4] = bytes((marker, r, g, b))
        packets.append(bytes(buf))
    return packets


def direct_frame(colors: list[Rgb]) -> list[bytes]:
    """F2 header (byte 8 = 9 packets) followed by the 9 color packets."""
    return [command(Cmd.DIRECT_FRAME, param=PACKETS_PER_FRAME), *color_packets(colors, 0x81)]


def sync_frames_header(profile: int, frame_count: int) -> bytes:
    """Start of the frame write: bytes 8..9 = total packet count (LE16)."""
    buf = bytearray(command(Cmd.sync_frames(profile)))
    total = frame_count * PACKETS_PER_FRAME
    buf[8] = total & 0xFF
    buf[9] = (total >> 8) & 0xFF
    return bytes(buf)


def sync_timing_packet(frame_interval_ms: int, frame_count: int) -> bytes:
    """Data of the 0x23 block: type 8, interval between frames and total frame count."""
    buf = bytearray(REPORT_SIZE)
    buf[0] = 8
    buf[59] = frame_interval_ms & 0xFF
    buf[61] = frame_count & 0xFF
    return with_tail_magic(buf)


ONBOARD_TRIGGER_CODES = {None: 0, "fade": 4, "explosion": 5, "blaze": 6}


def sync_trigger_packet(trigger: dict | None) -> bytes:
    """Reactive effect stored on the keyboard (fires on a key press, even without the PC).

    trigger: {"effect": "fade"|"explosion"|"blaze", "speed_byte": 0..255,
              "colors": [(r,g,b), (r,g,b)], "random": bool} or None.
    """
    buf = bytearray(REPORT_SIZE)
    if trigger:
        buf[0] = ONBOARD_TRIGGER_CODES[trigger["effect"]]
        buf[59] = max(0, min(255, int(trigger["speed_byte"])))
        first, second = trigger["colors"][0], trigger["colors"][1]
        buf[1:4] = bytes(first)
        buf[5:8] = bytes(second)
        if trigger.get("random"):
            buf[57] = 1
    return with_tail_magic(buf)


def frame_interval_ms(fps: int = SYNC_FPS) -> int:
    """KeyboardAlloyOrigins.FlushSyncFramesToDevice: 1000/fps - 16, never negative.

    It travels in one byte, so it stops at 255 ms (below 4 frames per second) instead of wrapping.
    """
    return min(255, max(0, 1000 // fps - 16))


# ---------------------------------------------------------------- profiles


@dataclass(frozen=True)
class ProfileSettings:
    """64-byte block of a profile (ProfileAlloyOrigins.ToBytes / LoadBuffer)."""

    profile_id: int
    game_mode: bool = False
    disable_alt_tab: bool = False
    disable_alt_f4: bool = False
    disable_shift_tab: bool = False
    disable_ctrl_esc: bool = False
    brightness: int = 100  # 0..100 %

    def to_bytes(self) -> bytes:
        buf = bytearray(REPORT_SIZE)
        buf[0] = self.profile_id & 0xFF
        buf[4] = 1 if self.game_mode else 0
        flags = 0
        if self.disable_alt_tab:
            flags |= 1
        if self.disable_alt_f4:
            flags |= 2
        if self.disable_shift_tab:
            flags |= 4
        if self.disable_ctrl_esc:
            flags |= 8
        buf[8] = flags
        buf[12] = int(max(0, min(100, self.brightness)) * 255 / 100)
        return with_tail_magic(buf)

    @classmethod
    def from_bytes(cls, data: bytes) -> ProfileSettings:
        flags = data[8]
        return cls(
            profile_id=data[0],
            game_mode=data[4] == 1,
            disable_alt_tab=bool(flags & 1),
            disable_alt_f4=bool(flags & 2),
            disable_shift_tab=bool(flags & 4),
            disable_ctrl_esc=bool(flags & 8),
            brightness=round(data[12] * 100 / 255),
        )


def parse_device_info(data: bytes) -> dict:
    """Response of command 0x05 (CMDKBAlloyOriginsGetDeviceInfo).

    NGENUITY only uses the layout, the body color and the country; VID/PID/firmware
    were identified by comparing with the USB descriptor (bcdDevice 21.21).
    """
    return {
        "vendor_id": data[8] | data[9] << 8,
        "product_id": data[12] | data[13] << 8,
        "firmware": f"{data[17]:x}.{data[18]:x}",
        "layout": data[20],
        "color_skin": data[23],
        "country_code": data[24],
    }


def layout_for_country(country_code: int) -> int:
    """KeyboardAlloyOrigins.InitDevice: picks the physical layout from the country."""
    if country_code == 7:
        return 106  # ABNT2 (Brazil)
    if country_code == 8:
        return 108  # JIS
    if 2 <= country_code <= 6 or country_code in (19, 20, 29, 30, 31):
        return 105  # ISO
    return 104  # ANSI


# ------------------------------------------------------------ key remapping

ASSIGN_DEFAULT = bytes(4)

MODIFIER_BITS = {224: 0x01, 225: 0x02, 226: 0x04, 227: 0x08, 228: 0x10, 229: 0x20, 230: 0x40, 231: 0x80}

MOUSE_CODES = {
    "left": (1, 1),
    "right": (1, 2),
    "middle": (1, 4),
    "back": (1, 8),
    "forward": (1, 16),
    "scroll_up": (3, 1),
    "scroll_down": (3, 255),
    "double_click": (2, 1),
}

# (HID consumer usage, page) — KeyboardAlloyOrigins.GetKeyAssignment
MULTIMEDIA_CODES = {
    "volume_up": (233, 0),
    "volume_down": (234, 0),
    "mute": (226, 0),
    "play_pause": (205, 0),
    "next_track": (181, 0),
    "previous_track": (182, 0),
    "stop": (183, 0),
    "mail": (138, 1),
    "calculator": (146, 1),
    "my_computer": (148, 1),
    "web_browser": (35, 2),
    "www_search": (33, 2),
    "www_back": (36, 2),
    "www_forward": (37, 2),
    "www_favorites": (42, 2),
}

# Functions the keyboard does not execute: the key is "disabled" on the keyboard and
# the program on the PC acts when it receives the key notification (HyperXKeyboardDevice.OnKeyReceived).
# WWWHome/WWWStop/WWWRefresh exist in the enum, but NGENUITY does nothing with
# them on this keyboard (they fall into a "break" with no code), so they were left out.
PC_SIDE_MULTIMEDIA = {"mic_volume_up", "mic_volume_down", "mute_mic", "mute_all"}

# (modifiers, key) — Windows shortcuts converted into key combinations
SHORTCUT_CODES = {
    "task_manager": (0x03, 41),
    "system_menu": (0x08, 27),
    "show_desktop": (0x08, 7),
    "cycle_apps": (0x08, 43),
    "switch_apps": (0x04, 43),
    "close_app": (0x04, 61),
    "cut": (0x01, 27),
    "copy": (0x01, 6),
    "paste": (0x01, 25),
    "undo": (0x01, 29),
}

MACRO_PLAY_CODES = {"once": 0, "repeat": 2, "hold_repeat": 3}


def assignment_code(assignment: dict, macros: list[dict]) -> bytes:
    """4 bytes of a matrix position (KeyboardAlloyOrigins.GetKeyAssignment).

    Byte 0 = type: 1 mouse, 2 keyboard, 3 multimedia, 5 disabled, 6 macro.
    All zeros = the key's original behavior. `macros` is the list in the order
    it was written to the keyboard (byte 1 of a macro is its position in it).
    """
    kind = assignment.get("type", "default")
    code = bytearray(4)
    if kind == "keyboard":
        key = int(assignment["key"])
        code[0] = 2
        if key in MODIFIER_BITS:
            code[1] = MODIFIER_BITS[key]
        else:
            code[2] = key & 0xFF
    elif kind == "mouse":
        code[0] = 1
        code[1], code[2] = MOUSE_CODES[assignment["function"]]
    elif kind == "multimedia":
        function = assignment["function"]
        if function in PC_SIDE_MULTIMEDIA:
            code[0] = 5
        else:
            code[0] = 3
            code[1], code[2] = MULTIMEDIA_CODES[function]
    elif kind == "shortcut":
        code[0] = 2
        code[1], code[2] = SHORTCUT_CODES[assignment["function"]]
    elif kind == "macro":
        index = next((i for i, m in enumerate(macros) if m["id"] == assignment.get("macro_id")), None)
        if index is None:
            return ASSIGN_DEFAULT
        code[0] = 6
        code[1] = index
        code[2] = MACRO_PLAY_CODES[macros[index].get("play_mode", "once")]
    elif kind in ("disabled", "open"):
        code[0] = 5
    elif kind != "default":
        raise ValueError(f"unknown assignment type: {kind}")
    return bytes(code)


def key_matrix_packets(entries: list[bytes]) -> list[bytes]:
    """9 packets with 16 four-byte entries + a final empty packet with AA 55."""
    if len(entries) != LED_SLOTS:
        raise ValueError(f"expected {LED_SLOTS} entries, got {len(entries)}")
    packets = []
    for p in range(PACKETS_PER_FRAME):
        buf = bytearray(REPORT_SIZE)
        for i in range(LEDS_PER_PACKET):
            buf[i * 4 : i * 4 + 4] = entries[p * LEDS_PER_PACKET + i]
        packets.append(bytes(buf))
    packets.append(with_tail_magic(bytes(REPORT_SIZE)))
    return packets


# ------------------------------------------------------------------- macros

# Actions in the Windows message format, as NGENUITY stores them (MacroItem.Action).
KEY_DOWN, KEY_UP, SYS_KEY_DOWN, SYS_KEY_UP = 256, 257, 260, 261
MOUSE_ACTIONS = {
    # action: (button code, pressed?)
    513: (1, True),
    514: (1, False),  # left
    516: (2, True),
    517: (2, False),  # right
    519: (4, True),
    520: (4, False),  # middle
}
MOUSE_X_DOWN, MOUSE_X_UP, MOUSE_WHEEL = 523, 524, 522


def macro_event_bytes(event: dict, delay_ms: int) -> bytes:
    """4 bytes of a step: delay (LE16), code, flags (CMDKBAlloyOriginsSetMacro).

    Flags: 0x80 = press, 0x10 = button/key, 0x20 = keyboard (or mouse wheel).
    event: {"kind": "key", "key": HID usage, "down": bool}
         | {"kind": "mouse", "button": "left"|"right"|"middle"|"back"|"forward", "down": bool}
         | {"kind": "wheel", "direction": "up"|"down"}
    """
    buf = bytearray(4)
    delay = max(0, min(0xFFFF, int(delay_ms)))
    buf[0] = delay & 0xFF
    buf[1] = (delay >> 8) & 0xFF
    kind = event["kind"]
    if kind == "key":
        buf[2] = int(event["key"]) & 0xFF
        buf[3] = 0x30 | (0x80 if event["down"] else 0)
    elif kind == "mouse":
        buf[2] = {"left": 1, "right": 2, "middle": 4, "back": 8, "forward": 16}[event["button"]]
        buf[3] = 0x10 | (0x80 if event["down"] else 0)
    elif kind == "wheel":
        buf[2] = 1 if event["direction"] == "up" else 0xFF
        buf[3] = 0x80 | 0x20
    else:
        raise ValueError(f"unknown macro event: {kind}")
    return bytes(buf)


def macro_blob(macros: list[dict]) -> bytes:
    """Table of 100 offsets (int32 LE) + blocks [count int32, 4 zeros, steps].

    Each macro: {"events": [...], "delays": [...] (ms before the NEXT step),
    "use_standard_timing": bool, "standard_timing": ms}. The delay stored in
    each step is the time until the following step, as in NGENUITY.
    """
    table = bytearray(MACRO_TABLE_BYTES)
    body = bytearray()
    offset = MACRO_TABLE_BYTES
    for i, macro in enumerate(macros[:MAX_MACROS]):
        events = macro["events"]
        table[i * 4 : i * 4 + 4] = offset.to_bytes(4, "little")
        if MACRO_TABLE_BYTES + offset + 8 + len(events) * 4 >= MACRO_MAX_BYTES:
            break
        offset += 8 + len(events) * 4
        body += len(events).to_bytes(4, "little") + bytes(4)
        for n, event in enumerate(events):
            if macro.get("use_standard_timing"):
                delay = macro.get("standard_timing", 0)
            else:
                delay = event.get("delay_ms", 0) if n + 1 < len(events) else 0
            body += macro_event_bytes(event, delay)
    return bytes(table + body)


def macro_packets(blob: bytes) -> list[bytes]:
    """Splits the blob into 64-byte packets (the last one padded with zeros)."""
    packets = []
    for start in range(0, len(blob), REPORT_SIZE):
        chunk = blob[start : start + REPORT_SIZE]
        packets.append(chunk + bytes(REPORT_SIZE - len(chunk)))
    return packets


# ------------------------------------------------------ keyboard notifications


def parse_notification(report: bytes) -> dict | None:
    """Input reports with ID 5 from interface 1 (KeyboardAlloyOrigins.OnDeviceInputReportReceived)."""
    if len(report) < 4 or report[0] != 0x05:
        return None
    if report[1:4] == b"\xac\xac\xac":
        return {"type": "ack"}
    if report[1] == 0x04 and report[2] != 0:
        key = 255 if report[2] == 164 else report[2]  # 164 = Fn key
        return {"type": "key", "key": key, "pressed": report[3] == 1}
    if report[1] == 0x07:
        return {"type": "game_mode", "enabled": report[3] == 1}
    if report[1] == 0x08:
        return {"type": "brightness", "percent": int(report[2] / 255 * 100)}
    return {"type": "unknown", "raw": report.hex(" ")}
