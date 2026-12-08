"""High-level Alloy Origins operations, in the same sequence as NGENUITY.

Each method corresponds to an Execute() of CMDKBAlloyOrigins* and returns only
when the keyboard is done. The methods are not reentrant: the caller
(service.py) serializes access.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Protocol

from . import protocol as p
from .i18n import LocalizedError
from .protocol import Cmd, ProfileSettings, Rgb

ACK_TIMEOUT_S = 0.5  # HyperXDevice.IOTimeout
SYNC_ACK_TIMEOUT_S = 3.0  # CMDKBAlloyOriginsSync raises the limit when it opens


class Channel(Protocol):
    def set_feature(self, payload: bytes) -> None: ...
    def get_feature(self) -> bytes: ...


class Acks(Protocol):
    def request_ack(self) -> None: ...
    def wait_ack(self, timeout_s: float) -> bool: ...


class NoAcks:
    """Used when the notification interface is not available: it just waits a little."""

    def request_ack(self) -> None:
        pass

    def wait_ack(self, timeout_s: float) -> bool:
        time.sleep(0.01)
        return False


class CommandRejected(LocalizedError):
    pass


Progress = Callable[[float], None]


def _no_progress(_fraction: float) -> None:
    pass


class AlloyOrigins:
    def __init__(self, channel: Channel, acks: Acks | None = None, sleep=time.sleep):
        self.channel = channel
        self.acks = acks or NoAcks()
        self._sleep = sleep

    # ------------------------------------------------------------ primitivas

    def _send_acked(self, payload: bytes, timeout_s: float = ACK_TIMEOUT_S) -> None:
        """RequestAck + SetFeatureReport + WaitAck."""
        self.acks.request_ack()
        self.channel.set_feature(payload)
        self.acks.wait_ack(timeout_s)

    def _verify(self, cmd: int) -> None:
        echo = self.channel.get_feature()
        if not p.is_accepted(echo, cmd):
            raise CommandRejected("errors.commandRejected", command=f"0x{cmd:02X}", echo=echo[:6].hex(" "))

    def _commit(self) -> None:
        self._send_acked(p.command(Cmd.COMMIT))
        self._verify(Cmd.COMMIT)

    # ------------------------------------------------------------- leitura

    def keep_alive(self) -> None:
        """CMDKBAlloyOriginsKeepAlive: keeps live mode active."""
        self.channel.set_feature(p.command(Cmd.KEEP_ALIVE))
        self.channel.get_feature()

    def device_info(self) -> dict:
        self._send_acked(p.command(Cmd.DEVICE_INFO, ack=True))
        self._verify(Cmd.DEVICE_INFO)
        return p.parse_device_info(self.channel.get_feature())

    def read_profile(self, which: int | str) -> ProfileSettings:
        """which: 0..2 (memory), "current" (active profile) or "app" (PC mode)."""
        cmd = {"current": Cmd.GET_CURRENT_PROFILE, "app": Cmd.GET_APP_PROFILE}.get(which)
        if cmd is None:
            cmd = Cmd.get_profile(int(which))
        self._send_acked(p.command(cmd, ack=True))
        self._verify(cmd)
        return ProfileSettings.from_bytes(self.channel.get_feature())

    # ------------------------------------------------------------ live

    def show_frame(self, colors: list[Rgb]) -> None:
        """CMDKBAlloyOriginsShowLighting: one frame of 144 colors in live mode."""
        packets = p.direct_frame(colors)
        self.channel.set_feature(packets[0])
        self._verify(Cmd.DIRECT_FRAME)
        for packet in packets[1:]:
            self.channel.set_feature(packet)

    # ------------------------------------------------------------ writing

    def write_profile(self, which: int | str, settings: ProfileSettings) -> None:
        """CMDKBAlloyOriginsSetProfile. which: 0..2, "current" or "app".

        Writing to "current" with profile_id N makes the keyboard switch to profile N.
        """
        if which == "app":
            self.keep_alive()  # NGENUITY sends a keep-alive before PC mode
            cmd = Cmd.SET_APP_PROFILE
        elif which == "current":
            cmd = Cmd.SET_CURRENT_PROFILE
        else:
            cmd = Cmd.set_profile(int(which))
        self._send_acked(p.command(cmd, ack=True))
        self._verify(cmd)
        self._send_acked(settings.to_bytes())
        self._commit()

    def write_key_matrix(self, profile: int, entries: list[bytes]) -> None:
        """CMDKBAlloyOriginsSetKeyMatrix: the 144 remapping positions."""
        self.keep_alive()
        cmd = Cmd.set_key_matrix(profile)
        self._send_acked(p.command(cmd, param=10))
        self._verify(cmd)
        for packet in p.key_matrix_packets(entries):
            self._send_acked(packet)
        self._send_acked(p.command(Cmd.COMMIT))
        self.channel.get_feature()

    def write_macros(self, profile: int, macros: list[dict]) -> None:
        """CMDKBAlloyOriginsSetMacro: all the macros used by the profile."""
        packets = p.macro_packets(p.macro_blob(macros))
        self._send_acked(p.command(Cmd.MACRO_BEGIN))
        self.channel.get_feature()
        self.keep_alive()
        cmd = Cmd.set_macros(profile)
        self._send_acked(p.command(cmd, param=len(packets)))
        self._verify(cmd)
        for packet in packets:
            self.channel.set_feature(packet)
            self._sleep(0.01)
        self._send_acked(p.with_tail_magic(p.command(Cmd.COMMIT)))
        self._verify(Cmd.COMMIT)
        self._send_acked(p.command(Cmd.MACRO_END))
        self.channel.get_feature()

    def write_lighting(
        self,
        profile: int,
        frames: list[list[Rgb]],
        trigger: dict | None,
        fps: int = p.SYNC_FPS,
        progress: Progress = _no_progress,
    ) -> None:
        """CMDKBAlloyOriginsSync: writes the animation (up to 110 frames) and the reactive effect."""
        if not frames:
            frames = [[(0, 0, 0)] * p.LED_SLOTS]
        if len(frames) > p.MAX_SYNC_FRAMES:
            raise ValueError(f"at most {p.MAX_SYNC_FRAMES} frames")
        total_steps = len(frames) * p.PACKETS_PER_FRAME + 6
        step = 0

        def advance() -> None:
            nonlocal step
            step += 1
            progress(min(1.0, step / total_steps))

        cmd = Cmd.sync_frames(profile)
        self._send_acked(p.sync_frames_header(profile, len(frames)), SYNC_ACK_TIMEOUT_S)
        self._verify(cmd)
        advance()
        for frame in frames:
            for packet in p.color_packets(frame, 0x80):
                self._send_acked(packet)
                advance()
        self._send_acked(p.command(Cmd.COMMIT))
        self.channel.get_feature()
        self._sleep(2.0)  # NGENUITY waits 200 x 10 ms for the keyboard to finish writing
        advance()

        settings_cmd = Cmd.sync_settings(profile)
        self._send_acked(p.command(settings_cmd, param=2))
        self._verify(settings_cmd)
        self._send_acked(p.sync_timing_packet(p.frame_interval_ms(fps), len(frames)))
        self._send_acked(p.sync_trigger_packet(trigger))
        self._send_acked(p.command(Cmd.COMMIT))
        self.channel.get_feature()
        advance()
        self._sleep(0.02)
        self._send_acked(p.command(Cmd.RELOAD))
        self.channel.get_feature()
        advance()
        progress(1.0)
