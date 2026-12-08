"""The program's core: connection, live mode, saving to profiles and notifications.

Threads:
- connection: looks for the keyboard and reconnects when it comes back;
- live: renders the effects ~30 times per second and sends them to the
  keyboard while PC mode is active; it also feeds the on-screen preview;
- notifications: reads interface 1 (transport.NotificationChannel);
- Game Link: checks every few seconds whether a linked game is running;
- jobs: saving to the onboard profiles, one at a time.

Every USB access goes through the _io lock, so the live mode simply waits
while a profile is being saved.
"""

from __future__ import annotations

import colorsys
import contextlib
import copy
import logging
import os
import queue
import shlex
import subprocess
import threading
import time
from pathlib import Path

from . import assets, i18n, model
from . import effects as fx
from . import protocol as p
from .device import AlloyOrigins, CommandRejected, NoAcks
from .i18n import LocalizedError
from .keycodes import key_label, short_label
from .layout import frame_from_grid, load_layout
from .storage import Storage
from .transport import CommandChannel, DeviceNotFound, NotificationChannel, TransportError, find_device

log = logging.getLogger("ngenuity_for_linux")

LIVE_FPS = 30
PREVIEW_FPS = 15
KEEP_ALIVE_S = 0.5  # KeyboardAlloyOrigins.SetLightings sends a keep-alive every 500 ms
RECONNECT_S = 1.0
GAME_LINK_POLL_S = 2.0
PC_MODE = "pc"
MAX_CAPTURE_FRAMES = 2000


class EventBus:
    """Delivers events to the web interface's SSE connections."""

    def __init__(self):
        self._subscribers: set[queue.Queue] = set()
        self._lock = threading.Lock()

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=256)
        with self._lock:
            self._subscribers.add(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            self._subscribers.discard(q)

    def publish(self, kind: str, data) -> None:
        with self._lock:
            subscribers = list(self._subscribers)
        for q in subscribers:
            # A slow client loses this event; the program never blocks on it.
            with contextlib.suppress(queue.Full):
                q.put_nowait((kind, data))


class ServiceError(LocalizedError):
    """An operation the user asked for cannot be done now (shown in the interface)."""


def _as_error(exc: Exception) -> LocalizedError:
    """The exception as a translatable error (unexpected ones keep their English detail)."""
    return exc if isinstance(exc, LocalizedError) else LocalizedError("errors.unexpected", reason=str(exc))


def _initial_state(language: str) -> dict:
    preset = model.default_preset(i18n.translate("presets.defaultName", language), [fx.default_config("wave")])
    return {
        "presets": [preset],
        "captures": [],
        "settings": {
            "brightness": 100,
            "mode": PC_MODE,
            "pc_preset": preset["id"],
            "slots": {"0": None, "1": None, "2": None},
            "game_link_enabled": True,
            "exit_slot": 0,
            "language": i18n.SYSTEM,
        },
    }


def vivid(color, rate: int):
    """NGENUITY's Color.ColorVivid: boosts saturation and darkens light tones."""
    r, g, b = color
    if abs(r - g) <= 10 and abs(r - b) <= 10:
        return color
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if 1 - s > 0:
        s += (1 - s) * rate / 100
    if l - 0.5 > 0:
        l -= (l - 0.5) * rate / 100
    return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h, l, s))


class Service:
    def __init__(self, storage: Storage, monotonic=time.monotonic, demo: bool = False):
        self.storage = storage
        # Demo: the interface works without looking for the keyboard (nothing goes to USB).
        self.demo = demo
        self.events = EventBus()
        self._now = monotonic
        self._io = threading.RLock()
        self._state_lock = threading.RLock()
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

        self.state = storage.load_state() or _initial_state(i18n.resolve(i18n.SYSTEM))
        self.settings.setdefault("language", i18n.SYSTEM)

        self.device: AlloyOrigins | None = None
        self._channel: CommandChannel | None = None
        self._notify: NotificationChannel | None = None
        self.info: dict = {}
        self.layout = 106
        self.keys = load_layout(self.layout)
        self.connected = False
        self.transport_mode = None
        self.job: dict | None = None
        self.assets_job: dict | None = None
        self.last_error: LocalizedError | None = None

        self.engine = fx.EffectEngine(list(self.keys))
        self._engine_lock = threading.Lock()
        self._game_link_saved: tuple | None = None
        self._rebuild_engine()

    # ============================================================ lifecycle

    def start(self) -> None:
        loops = [(self._live_loop, "ngl-live")]
        if not self.demo:
            loops += [(self._connection_loop, "ngl-connect"), (self._game_link_loop, "ngl-gamelink")]
        for target, name in loops:
            thread = threading.Thread(target=target, name=name, daemon=True)
            thread.start()
            self._threads.append(thread)

    def stop(self) -> None:
        """Clean shutdown: in PC mode, hands the keyboard back to an onboard profile."""
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=3)
        if self.connected and self.mode == PC_MODE:
            slot = int(self.settings.get("exit_slot", 0))
            try:
                with self._io:
                    self._activate_slot_io(slot)
            except (TransportError, CommandRejected) as exc:
                log.warning("could not switch the keyboard back to profile %s: %s", slot + 1, exc)
        self._disconnect()

    # ================================================================ state

    @property
    def settings(self) -> dict:
        return self.state["settings"]

    @property
    def mode(self):
        return self.settings["mode"]

    @property
    def locale(self) -> str:
        """The interface language in use (the saved choice, or the system's)."""
        return i18n.resolve(self.settings.get("language", i18n.SYSTEM))

    def _save(self) -> None:
        with self._state_lock:
            self.storage.save_state(self.state)

    def find_preset(self, preset_id: str) -> dict:
        for preset in self.state["presets"]:
            if preset["id"] == preset_id:
                return preset
        raise ServiceError("errors.presetNotFound")

    def displayed_preset(self) -> dict | None:
        """The preset whose lighting is showing now (on the keyboard and on screen)."""
        if self.mode == PC_MODE:
            try:
                return self.find_preset(self.settings["pc_preset"])
            except ServiceError:
                return None
        slot = self.settings["slots"].get(str(self.mode))
        return slot["snapshot"] if slot else None

    def _settings_view(self) -> dict:
        return {
            **self.settings,
            "locale": self.locale,
            "system_locale": i18n.system_language() or i18n.DEFAULT_LANGUAGE,
            "slots": {
                n: ({"preset_id": s["preset_id"], "name": s["name"], "synced_at": s["synced_at"]} if s else None)
                for n, s in self.settings["slots"].items()
            },
        }

    def snapshot(self) -> dict:
        """Everything the interface needs to draw itself."""
        language = self.locale
        with self._state_lock:
            return {
                "device": {
                    "connected": self.connected,
                    "demo": self.demo,
                    "transport": self.transport_mode,
                    "info": self.info,
                    "layout": self.layout,
                    "error": self.last_error.localized(language) if self.last_error else None,
                },
                "keys": [
                    {
                        **{k: key[k] for k in ("keyCode", "x", "y", "w", "h", "row", "column")},
                        "label": key_label(key["keyCode"], self.layout, language),
                        "short": short_label(key["keyCode"], self.layout, language),
                    }
                    for key in self.keys
                ],
                "catalog": [
                    {**entry, "default_config": fx.default_config(entry["type"])} for entry in fx.EFFECT_CATALOG
                ],
                "presets": self.state["presets"],
                "captures": self.state["captures"],
                "settings": self._settings_view(),
                "job": self.job,
                "assets_job": self.assets_job,
            }

    # ============================================================== presets

    def save_preset(self, raw: dict) -> dict:
        preset = model.validate_preset(raw, fx.normalize_config)
        with self._state_lock:
            presets = self.state["presets"]
            index = next((i for i, x in enumerate(presets) if x["id"] == preset["id"]), None)
            previous = presets[index] if index is not None else None
            if index is None:
                presets.append(preset)
            else:
                presets[index] = preset
            self._save()
        if self.mode == PC_MODE and self.settings["pc_preset"] == preset["id"]:
            self._rebuild_engine()
            if previous is None or self._basic_settings_changed(previous, preset):
                self._run_io(lambda: self._apply_pc_basics_io(preset))
        self.events.publish("presets", self.state["presets"])
        return preset

    @staticmethod
    def _basic_settings_changed(old: dict, new: dict) -> bool:
        fields = ("assignments", "macros", "game_mode", *model.GAME_MODE_FLAGS)
        return any(old.get(f) != new.get(f) for f in fields)

    def delete_preset(self, preset_id: str) -> None:
        with self._state_lock:
            if len(self.state["presets"]) == 1:
                raise ServiceError("errors.lastPreset")
            self.find_preset(preset_id)
            self.state["presets"] = [x for x in self.state["presets"] if x["id"] != preset_id]
            if self.settings["pc_preset"] == preset_id:
                self.settings["pc_preset"] = self.state["presets"][0]["id"]
                self._rebuild_engine()
            self._save()
        self.events.publish("presets", self.state["presets"])

    def duplicate_preset(self, preset_id: str) -> dict:
        source = copy.deepcopy(self.find_preset(preset_id))
        source["id"] = model.new_id()
        source["name"] = i18n.translate("presets.copyName", self.locale, name=source["name"])[: model.MAX_NAME]
        for effect in source["effects"]:
            effect["id"] = model.new_id()
        return self.save_preset(source)

    # ================================================================ modes

    def activate_pc(self, preset_id: str) -> None:
        """PC mode: the program drives the keyboard live with this preset.

        Without the keyboard, the choice is kept (the screen already shows the
        preset) and applied when it connects (_connect does that in PC mode).
        """
        preset = self.find_preset(preset_id)
        if self.connected:
            self._run_io(lambda: self._apply_pc_basics_io(preset))
        with self._state_lock:
            self.settings["mode"] = PC_MODE
            self.settings["pc_preset"] = preset_id
            self._save()
        self._rebuild_engine()
        self._publish_settings()

    def activate_slot(self, slot: int) -> None:
        """Uses one of the 3 profiles saved in the keyboard's memory."""
        self._check_slot(slot)
        self._require_device()
        with self._io:
            self._activate_slot_io(slot)
        with self._state_lock:
            self.settings["mode"] = slot
            self.settings["exit_slot"] = slot
            self._save()
        self._rebuild_engine()
        self._publish_settings()

    def _apply_pc_basics_io(self, preset: dict) -> None:
        """KeyboardAlloyOrigins.ApplyBasicSettings with CurrentPresetID = 3."""
        if not self.device:
            return
        macros = model.used_macros(preset)
        if macros:
            self.device.write_macros(p.APP_PROFILE_ID, macros)
        self.device.write_key_matrix(p.APP_PROFILE_ID, model.key_matrix(preset, self.keys, macros))
        self.device.write_profile(
            "current", model.profile_settings(preset, p.APP_PROFILE_ID, self.settings["brightness"])
        )

    def _activate_slot_io(self, slot: int) -> None:
        stored = self.device.read_profile(slot)
        self.device.write_profile(
            "current",
            p.ProfileSettings(
                profile_id=slot,
                game_mode=stored.game_mode,
                disable_alt_tab=stored.disable_alt_tab,
                disable_alt_f4=stored.disable_alt_f4,
                disable_shift_tab=stored.disable_shift_tab,
                disable_ctrl_esc=stored.disable_ctrl_esc,
                brightness=self.settings["brightness"],
            ),
        )

    @staticmethod
    def _check_slot(slot: int) -> None:
        if slot not in range(p.ONBOARD_PROFILES):
            raise ServiceError("errors.invalidSlot")

    def set_brightness(self, percent: int) -> None:
        """KeyboardAlloyOrigins.ChangeBrightness: rewrites the active profile with the new brightness."""
        percent = max(0, min(100, int(percent)))
        with self._state_lock:
            self.settings["brightness"] = percent
            self._save()
        if self.connected:
            if self.mode == PC_MODE:
                preset = self.displayed_preset()
                if preset:
                    settings = model.profile_settings(preset, p.APP_PROFILE_ID, percent)
                    self._run_io(lambda: self.device.write_profile("current", settings))
            else:
                self._run_io(lambda: self._activate_slot_io(int(self.mode)))
        self._publish_settings()

    def set_options(self, raw: dict) -> None:
        # Everything is validated before anything changes: a bad value leaves the settings intact.
        changes = {}
        if "game_link_enabled" in raw:
            changes["game_link_enabled"] = bool(raw["game_link_enabled"])
        if "exit_slot" in raw:
            slot = int(raw["exit_slot"])
            self._check_slot(slot)
            changes["exit_slot"] = slot
        if "language" in raw:
            if raw["language"] not in i18n.PREFERENCES:
                raise ServiceError("errors.unknownLanguage", language=raw["language"])
            changes["language"] = raw["language"]
        with self._state_lock:
            self.settings.update(changes)
            self._save()
        self._publish_settings()

    def read_onboard(self) -> list[dict]:
        """Reads the settings stored in each profile (to check them)."""
        self._require_device()
        with self._io:
            current = self.device.read_profile("current")
            slots = [self.device.read_profile(n) for n in range(p.ONBOARD_PROFILES)]
        return [{"slot": n, "active": current.profile_id == n, **s.__dict__} for n, s in enumerate(slots)] + [
            {"slot": "current", **current.__dict__}
        ]

    # ========================================================= saving (sync)

    def sync_slot(self, slot: int, preset_id: str) -> None:
        """Saves the preset to the keyboard's memory (works without the program) and activates the profile."""
        self._check_slot(slot)
        self._require_device()
        preset = copy.deepcopy(self.find_preset(preset_id))
        with self._state_lock:
            if self.job and self.job["state"] == "running":
                raise ServiceError("errors.syncInProgress")
            self.job = {"state": "running", "slot": slot, "preset": preset["name"], "progress": 0.0}
        self.events.publish("job", self.job)
        threading.Thread(target=self._sync_job, args=(slot, preset), name="ngl-sync", daemon=True).start()

    def _sync_job(self, slot: int, preset: dict) -> None:
        try:
            engine = fx.EffectEngine(list(self.keys))
            engine.set_effects(self._resolve_effects(preset["effects"], onboard=True))
            grids = engine.generate_sync_frames(fps=p.SYNC_FPS, max_frames=p.MAX_SYNC_FRAMES)
            frames = [frame_from_grid(self.layout, grid) for grid in grids]
            trigger = engine.onboard_trigger()
            macros = model.used_macros(preset)
            brightness = self.settings["brightness"]
            with self._io:
                device = self.device
                if device is None:  # unplugged after the job started
                    raise ServiceError("errors.keyboardDisconnected")
                if macros:
                    device.write_macros(slot, macros)
                device.write_key_matrix(slot, model.key_matrix(preset, self.keys, macros))
                device.write_lighting(slot, frames, trigger, fps=engine.sync_fps, progress=self._job_progress)
                settings = model.profile_settings(preset, slot, brightness)
                device.write_profile("current", settings)
                device.write_profile(slot, settings)
                device.write_profile("app", model.profile_settings(preset, p.APP_PROFILE_ID, brightness))
            with self._state_lock:
                self.settings["slots"][str(slot)] = {
                    "preset_id": preset["id"],
                    "name": preset["name"],
                    "synced_at": time.strftime("%Y-%m-%d %H:%M"),
                    "snapshot": preset,
                }
                self.settings["mode"] = slot
                self._save()
                self.job = {**self.job, "state": "done", "progress": 1.0, "frames": len(frames)}
            self._rebuild_engine()
            self._publish_settings()
        except Exception as exc:  # the job must never stay "running": it would block live mode
            log.exception("failed to save profile %s", slot + 1)
            error = _as_error(exc)
            with self._state_lock:
                self.job = {**self.job, "state": "error", "error": error.localized(self.locale)}
            if isinstance(exc, TransportError):
                self._disconnect(exc)
        self.events.publish("job", self.job)

    def _job_progress(self, fraction: float) -> None:
        with self._state_lock:
            self.job = {**self.job, "progress": round(fraction, 3)}
        self.events.publish("job", self.job)

    # ============================================================= lighting

    def _resolve_effects(self, effects: list[dict], onboard: bool = False) -> list[dict]:
        """Prepares the layers: loads video captures and leaves the screen mirror out of saved profiles."""
        resolved = []
        for effect in effects:
            effect = copy.deepcopy(effect)
            if effect["type"] == "playback" and effect.get("capture_id"):
                try:
                    effect["frames"] = self.storage.load_capture(effect["capture_id"])
                except (OSError, ValueError):
                    effect["frames"] = []
            if onboard and effect["type"] == "matrix":
                continue  # the screen does not exist without the PC; NGENUITY would save an arbitrary instant
            resolved.append(effect)
        return resolved

    def _rebuild_engine(self) -> None:
        preset = self.displayed_preset()
        engine = fx.EffectEngine(list(self.keys))
        engine.set_effects(self._resolve_effects(preset["effects"]) if preset else [])
        with self._engine_lock:
            self.engine = engine

    def push_matrix(self, effect_id: str, grid: list, vivid_rate: int = 0) -> None:
        """A frame of the screen mirror captured by the browser (rows x columns)."""
        rows = []
        for row in grid[:16]:
            cells = []
            for cell in row[:48]:
                r, g, b = (max(0, min(255, int(c))) for c in cell[:3])
                cells.append(vivid((r, g, b), vivid_rate) if vivid_rate else (r, g, b))
            rows.append(cells)
        with self._engine_lock:
            self.engine.set_matrix_frame(effect_id, rows)

    def _live_loop(self) -> None:
        last_keep_alive = 0.0
        last_preview = 0.0
        last_failure = None
        while not self._stop.is_set():
            started = self._now()
            try:
                last_keep_alive, last_preview = self._live_step(started, last_keep_alive, last_preview)
                last_failure = None
            except Exception as exc:  # keep the live mode and the preview running whatever happens
                if repr(exc) != last_failure:
                    log.exception("live update failed")
                last_failure = repr(exc)
            self._stop.wait(max(0.0, 1 / LIVE_FPS - (self._now() - started)))

    def _live_step(self, started: float, last_keep_alive: float, last_preview: float) -> tuple[float, float]:
        """One frame: render, send it to the keyboard in PC mode, and feed the on-screen preview."""
        with self._engine_lock:
            grid = self.engine.render(started * 1000)
        if self.connected and self.mode == PC_MODE and not self._job_running():
            frame = frame_from_grid(self.layout, grid)
            try:
                with self._io:
                    device = self.device
                    if device is not None:  # it may have been unplugged since `connected` was read
                        device.show_frame(frame)
                        if started - last_keep_alive >= KEEP_ALIVE_S:
                            device.keep_alive()
                            last_keep_alive = started
            except TransportError as exc:
                self._disconnect(exc)
            except CommandRejected as exc:
                log.debug("frame rejected: %s", exc)
        if started - last_preview >= 1 / PREVIEW_FPS:
            last_preview = started
            self.events.publish(
                "frame",
                {
                    str(k["keyCode"]): "#{:02x}{:02x}{:02x}".format(*grid.get((k["column"], k["row"]), (0, 0, 0)))
                    for k in self.keys
                },
            )
        return last_keep_alive, last_preview

    def _job_running(self) -> bool:
        job = self.job
        return bool(job and job["state"] == "running")

    # =========================================================== connection

    def _require_device(self) -> None:
        if not self.connected or not self.device:
            raise ServiceError("errors.keyboardDisconnected")

    def _run_io(self, action) -> None:
        if not self.connected:
            return
        try:
            with self._io:
                action()
        except TransportError as exc:
            self._disconnect(exc)
            raise ServiceError(exc.key, **exc.params) from exc
        except CommandRejected as exc:
            raise ServiceError(exc.key, **exc.params) from exc

    def _connection_loop(self) -> None:
        while not self._stop.is_set():
            if not self.connected:
                try:
                    self._connect()
                except DeviceNotFound:
                    pass
                except (TransportError, CommandRejected, OSError) as exc:
                    error = _as_error(exc)
                    self._set_error(error)
                    self._disconnect(error)
            self._stop.wait(RECONNECT_S)

    def _connect(self) -> None:
        nodes = find_device()
        channel = CommandChannel(nodes)
        try:
            notify = NotificationChannel(nodes, self._on_report)
        except TransportError as exc:
            log.warning("no notifications from the keyboard: %s", exc)
            notify = None
        with self._io:
            self._channel, self._notify = channel, notify
            self.device = AlloyOrigins(channel, notify or NoAcks())
            self.info = self.device.device_info()
            self.layout = p.layout_for_country(self.info["country_code"])
            self.keys = load_layout(self.layout)
            current = self.device.read_profile("current")
            self.connected = True
            self.transport_mode = channel.mode
            self.last_error = None
            if current.profile_id in range(p.ONBOARD_PROFILES):
                # Remember the profile the user was using, to switch back to it on exit.
                self.settings["exit_slot"] = current.profile_id
            if self.mode == PC_MODE:
                preset = self.displayed_preset()
                if preset:
                    self._apply_pc_basics_io(preset)
            elif current.profile_id in range(p.ONBOARD_PROFILES):
                self.settings["mode"] = current.profile_id
        self._rebuild_engine()
        log.info("keyboard connected through %s, layout %s", channel.mode, self.layout)
        self.events.publish("device", self.snapshot()["device"])
        self._publish_settings()

    def _disconnect(self, reason: LocalizedError | None = None) -> None:
        with self._io:
            was_connected = self.connected
            self.connected = False
            self.device = None
            for closer in (self._notify, self._channel):
                if closer:
                    with contextlib.suppress(OSError):
                        closer.close()
            self._notify = self._channel = None
        if reason:
            self._set_error(reason)
        if was_connected:
            self.events.publish("device", self.snapshot()["device"])

    def _set_error(self, error: LocalizedError) -> None:
        if self.last_error is None or str(error) != str(self.last_error):
            log.warning("%s", error)
        self.last_error = error

    # ======================================================== notifications

    def _on_report(self, report: bytes | None) -> None:
        if report is None:
            reason = ServiceError("errors.keyboardDisconnected")
            threading.Thread(target=self._disconnect, args=(reason,), daemon=True).start()
            return
        note = p.parse_notification(report)
        if not note or note["type"] == "ack":
            return
        if note["type"] == "key":
            self._on_key(note["key"], note["pressed"])
        elif note["type"] == "brightness":
            with self._state_lock:
                self.settings["brightness"] = note["percent"]
                self._save()
            self._publish_settings()
        elif note["type"] == "game_mode":
            preset = self.displayed_preset() if self.mode == PC_MODE else None
            if preset is not None:
                preset["game_mode"] = note["enabled"]
                self._save()
                self.events.publish("presets", self.state["presets"])
        self.events.publish("keyboard", note)

    def _on_key(self, code: int, pressed: bool) -> None:
        if not pressed:
            return
        key = next((k for k in self.keys if k["keyCode"] == code), None)
        if key is not None:
            with self._engine_lock:
                self.engine.trigger_key(key["column"], key["row"], self._now() * 1000)
        preset = self.displayed_preset() if self.mode == PC_MODE else None
        if preset:
            action = model.pc_side_assignments(preset).get(code)
            if action:
                threading.Thread(target=run_pc_action, args=(action,), daemon=True).start()

    # ============================================================ Game Link

    def _game_link_loop(self) -> None:
        while not self._stop.wait(GAME_LINK_POLL_S):
            if not self.settings.get("game_link_enabled") or not self.connected or self._job_running():
                continue
            try:
                self._check_game_links(running_programs())
            except LocalizedError as exc:
                log.warning("Game Link: %s", exc)
            except Exception:  # the loop must survive anything; it tries again on the next round
                log.exception("Game Link check failed")

    def _check_game_links(self, running: set[str]) -> None:
        linked = next(
            (pr for pr in self.state["presets"] if any(Path(g).name.lower() in running for g in pr["game_links"])),
            None,
        )
        if linked and (self.mode != PC_MODE or self.settings["pc_preset"] != linked["id"]):
            if self._game_link_saved is None:
                self._game_link_saved = (self.mode, self.settings["pc_preset"])
            self.activate_pc(linked["id"])
            self.events.publish("toast", i18n.translate("toasts.gameLinkActivated", self.locale, name=linked["name"]))
        elif not linked and self._game_link_saved is not None:
            mode, pc_preset = self._game_link_saved
            if mode == PC_MODE:
                self.activate_pc(pc_preset)
            else:
                self.activate_slot(int(mode))
            self._game_link_saved = None  # only once restored: a failure is retried on the next round
            self.events.publish("toast", i18n.translate("toasts.gameLinkRestored", self.locale))

    def _publish_settings(self) -> None:
        self.events.publish("settings", self._settings_view())

    # ======================================================= original look

    def download_assets(self) -> None:
        """Downloads the official NGENUITY installers and imports the original look, in the background."""
        with self._state_lock:
            if self.assets_job and self.assets_job["state"] == "running":
                raise ServiceError("errors.downloadInProgress")
            self.assets_job = {"state": "running", "done": 0, "total": assets.DOWNLOAD_SIZE}
        self.events.publish("assets", self.assets_job)
        threading.Thread(target=self._assets_job, name="ngl-assets", daemon=True).start()

    def _assets_job(self) -> None:
        last_report = 0.0

        def progress(done: int, total: int) -> None:
            nonlocal last_report
            now = self._now()
            if now - last_report >= 0.25 or done == total:
                last_report = now
                with self._state_lock:
                    self.assets_job = {"state": "running", "done": done, "total": total}
                self.events.publish("assets", self.assets_job)

        try:
            count = assets.download_and_import(progress=progress)
            log.info("original look imported: %s files", count)
            job = {"state": "done", "files": count, "done": assets.DOWNLOAD_SIZE, "total": assets.DOWNLOAD_SIZE}
        except Exception as exc:  # reported to the interface; the job must not stay "running"
            log.exception("could not download the original look")
            job = {"state": "error", "error": _as_error(exc).localized(self.locale)}
        with self._state_lock:
            self.assets_job = job
        self.events.publish("assets", job)

    # ============================================================= captures

    def save_capture(self, name: str, frames: list) -> dict:
        if not frames or len(frames) > MAX_CAPTURE_FRAMES:
            raise ServiceError("errors.captureFrames", max=MAX_CAPTURE_FRAMES)
        clean = [
            [[[max(0, min(255, int(c))) for c in cell[:3]] for cell in row[:48]] for row in grid[:16]]
            for grid in frames
        ]
        default_name = i18n.translate("capture.defaultName", self.locale)
        capture = {"id": model.new_id(), "name": str(name or default_name)[: model.MAX_NAME], "frames": len(clean)}
        self.storage.save_capture(capture["id"], clean)
        with self._state_lock:
            self.state["captures"].append(capture)
            self._save()
        self.events.publish("captures", self.state["captures"])
        return capture

    def delete_capture(self, capture_id: str) -> None:
        with self._state_lock:
            self.state["captures"] = [c for c in self.state["captures"] if c["id"] != capture_id]
            self._save()
        self.storage.delete_capture(capture_id)
        self.events.publish("captures", self.state["captures"])


def running_programs() -> set[str]:
    """Names (lowercase) of the running programs, read from /proc."""
    names = set()
    for entry in os.scandir("/proc"):
        if not entry.name.isdigit():
            continue
        try:
            with open(f"/proc/{entry.name}/cmdline", "rb") as f:
                argv0 = f.read().split(b"\0", 1)[0].decode(errors="replace")
            with open(f"/proc/{entry.name}/comm") as f:
                names.add(f.read().strip().lower())
        except OSError:
            continue
        if argv0:
            # Windows games running through Proton show up as "Z:\...\game.exe".
            names.add(argv0.replace("\\", "/").rsplit("/", 1)[-1].lower())
    return names


PC_COMMANDS = {
    "mute_mic": ["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"],
    "mic_volume_up": ["pactl", "set-source-volume", "@DEFAULT_SOURCE@", "+5%"],
    "mic_volume_down": ["pactl", "set-source-volume", "@DEFAULT_SOURCE@", "-5%"],
}


def run_pc_action(action: dict) -> None:
    """Runs the action of a key that the keyboard hands over to the PC. Never uses a shell."""
    try:
        if action["type"] == "open":
            if action["open_kind"] == "command":
                subprocess.Popen(shlex.split(action["target"]), start_new_session=True)
            else:
                subprocess.Popen(["xdg-open", action["target"]], start_new_session=True)
        elif action["function"] == "mute_all":
            subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"], check=False, timeout=5)
            subprocess.run(PC_COMMANDS["mute_mic"], check=False, timeout=5)
        else:
            subprocess.run(PC_COMMANDS[action["function"]], check=False, timeout=5)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        log.warning("key action failed: %s", exc)
