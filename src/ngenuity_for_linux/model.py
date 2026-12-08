"""Presets: what NGENUITY calls a keyboard "preset".

A preset bundles lighting (layers of effects), key remappings, macros, Game
Mode and the shortcuts Game Mode blocks. It is stored as JSON and can be
applied live (PC mode) or saved to one of the 3 onboard profiles.

Everything that comes from the web interface goes through validate_preset
before being stored: this is the program's trust boundary.
"""

from __future__ import annotations

import re
import uuid

from . import protocol as p
from .i18n import LocalizedError, Term

ASSIGNMENT_TYPES = {"default", "keyboard", "mouse", "multimedia", "shortcut", "macro", "open", "disabled"}
OPEN_KINDS = {"file", "folder", "website", "command"}
MACRO_PLAY_MODES = set(p.MACRO_PLAY_CODES)
MACRO_EVENT_KINDS = {"key", "mouse", "wheel"}
MOUSE_BUTTONS = {"left", "right", "middle", "back", "forward"}
MAX_NAME = 80
MAX_MACRO_EVENTS = 2000
MAX_EFFECTS = 32

GAME_MODE_FLAGS = ("disable_alt_tab", "disable_alt_f4", "disable_shift_tab", "disable_ctrl_esc")
PRESET_ID = re.compile(r"[0-9a-f]{32}")  # the API routes only accept these ids
EFFECT_ID = re.compile(r"[0-9a-zA-Z_-]{1,64}")


class InvalidData(LocalizedError, ValueError):
    """Data from outside (interface, imported file) that breaks a rule."""


def new_id() -> str:
    return uuid.uuid4().hex


def _id(value, pattern: re.Pattern) -> str:
    """The given id if it has the expected shape, otherwise a new one."""
    return value if isinstance(value, str) and pattern.fullmatch(value) else new_id()


def _name(value, default: str) -> str:
    text = str(value if value is not None else default).strip() or default
    return text[:MAX_NAME]


def _int(value, low: int, high: int, field: str) -> int:
    """An integer in [low, high]; ``field`` is the catalog key of the field name."""
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise InvalidData("errors.invalidNumber", field=Term(field), value=repr(value)) from exc
    if not low <= number <= high:
        raise InvalidData("errors.outOfRange", field=Term(field), number=number, low=low, high=high)
    return number


def validate_assignment(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise InvalidData("errors.invalidAssignment")
    kind = raw.get("type", "default")
    if kind not in ASSIGNMENT_TYPES:
        raise InvalidData("errors.unknownAssignmentType", kind=kind)
    out: dict = {"type": kind}
    if kind == "keyboard":
        out["key"] = _int(raw.get("key"), 1, 255, "fields.targetKey")
    elif kind == "mouse":
        if raw.get("function") not in p.MOUSE_CODES:
            raise InvalidData("errors.unknownMouseFunction", name=raw.get("function"))
        out["function"] = raw["function"]
    elif kind == "multimedia":
        function = raw.get("function")
        if function not in p.MULTIMEDIA_CODES and function not in p.PC_SIDE_MULTIMEDIA:
            raise InvalidData("errors.unknownMediaFunction", name=function)
        out["function"] = function
    elif kind == "shortcut":
        if raw.get("function") not in p.SHORTCUT_CODES:
            raise InvalidData("errors.unknownShortcut", name=raw.get("function"))
        out["function"] = raw["function"]
    elif kind == "macro":
        out["macro_id"] = str(raw.get("macro_id", ""))
    elif kind == "open":
        open_kind = raw.get("open_kind", "file")
        if open_kind not in OPEN_KINDS:
            raise InvalidData("errors.unknownLaunchKind", kind=open_kind)
        target = str(raw.get("target", "")).strip()
        if not target:
            raise InvalidData("errors.launchTargetMissing")
        out["open_kind"] = open_kind
        out["target"] = target[:1000]
    return out


def validate_macro_event(raw: dict) -> dict:
    kind = raw.get("kind")
    if kind not in MACRO_EVENT_KINDS:
        raise InvalidData("errors.unknownMacroStep", kind=kind)
    out: dict = {"kind": kind, "delay_ms": _int(raw.get("delay_ms", 0), 0, 0xFFFF, "fields.delay")}
    if kind == "key":
        out["key"] = _int(raw.get("key"), 1, 255, "fields.macroKey")
        out["down"] = bool(raw.get("down"))
    elif kind == "mouse":
        if raw.get("button") not in MOUSE_BUTTONS:
            raise InvalidData("errors.unknownMouseButton", name=raw.get("button"))
        out["button"] = raw["button"]
        out["down"] = bool(raw.get("down"))
    else:
        if raw.get("direction") not in ("up", "down"):
            raise InvalidData("errors.invalidWheelDirection")
        out["direction"] = raw["direction"]
    return out


def validate_macro(raw: dict) -> dict:
    events = raw.get("events") or []
    if len(events) > MAX_MACRO_EVENTS:
        raise InvalidData("errors.tooManyMacroSteps", max=MAX_MACRO_EVENTS)
    play_mode = raw.get("play_mode", "once")
    if play_mode not in MACRO_PLAY_MODES:
        raise InvalidData("errors.unknownPlayMode", mode=play_mode)
    return {
        "id": str(raw.get("id") or new_id())[:64],
        "name": _name(raw.get("name"), "Macro"),
        "play_mode": play_mode,
        "use_standard_timing": bool(raw.get("use_standard_timing")),
        "standard_timing": _int(raw.get("standard_timing", 50), 0, 0xFFFF, "fields.defaultDelay"),
        "events": [validate_macro_event(e) for e in events],
    }


def validate_effect(raw, normalize) -> dict:
    """Sanitizes a layer with the effects engine normalizer.

    Fields that only this program uses are kept separately: capture_id (the
    Playback effect points to a saved capture) and vivid (color boost of the
    screen mirror, ScreenMirrorConfigs.VividRate).
    """
    if not isinstance(raw, dict):
        raise InvalidData("errors.invalidEffect")
    try:
        effect = normalize(raw)
    except (ValueError, KeyError, TypeError) as exc:
        raise InvalidData("errors.invalidEffectDetail", detail=str(exc)) from exc
    effect["id"] = _id(effect["id"], EFFECT_ID)
    if effect["type"] == "playback":
        effect["frames"] = []  # the frames live in the capture file
        capture_id = raw.get("capture_id")
        effect["capture_id"] = capture_id if isinstance(capture_id, str) and len(capture_id) == 32 else None
    if effect["type"] == "matrix":
        effect["vivid"] = _int(raw.get("vivid", 0), 0, 100, "fields.colorBoost")
    return effect


def validate_preset(raw: dict, normalize_effect) -> dict:
    if not isinstance(raw, dict):
        raise InvalidData("errors.invalidPreset")
    effects = raw.get("effects") or []
    if len(effects) > MAX_EFFECTS:
        raise InvalidData("errors.tooManyEffects", max=MAX_EFFECTS)
    effects = [validate_effect(effect, normalize_effect) for effect in effects]
    assignments = {}
    for key, value in (raw.get("assignments") or {}).items():
        code = _int(key, 1, 255, "fields.remappedKey")
        assignment = validate_assignment(value)
        if assignment["type"] != "default":
            assignments[str(code)] = assignment
    preset = {
        "id": _id(raw.get("id"), PRESET_ID),
        "name": _name(raw.get("name"), "Preset"),
        "effects": effects,
        "assignments": assignments,
        "macros": [validate_macro(m) for m in raw.get("macros") or []],
        "game_mode": bool(raw.get("game_mode")),
        "game_links": [str(g).strip()[:200] for g in raw.get("game_links") or [] if str(g).strip()],
    }
    for flag in GAME_MODE_FLAGS:
        preset[flag] = bool(raw.get(flag))
    return preset


def default_preset(name: str, effects: list[dict] | None = None) -> dict:
    preset = {
        "id": new_id(),
        "name": name,
        "effects": effects or [],
        "assignments": {},
        "macros": [],
        "game_mode": False,
        "game_links": [],
    }
    for flag in GAME_MODE_FLAGS:
        preset[flag] = False
    return preset


def used_macros(preset: dict) -> list[dict]:
    """Macros referenced by some key, in the order of their first reference.

    This is the list written to the keyboard; KeyboardAlloyOrigins.ApplyKeyAssignments does the same.
    """
    by_id = {m["id"]: m for m in preset["macros"]}
    result: list[dict] = []
    for assignment in preset["assignments"].values():
        macro = by_id.get(assignment.get("macro_id")) if assignment["type"] == "macro" else None
        if macro is not None and macro not in result:
            result.append(macro)
    return result


def key_matrix(preset: dict, layout_keys: tuple[dict, ...], macros: list[dict]) -> list[bytes]:
    """The preset's 144 remapping entries for the keyboard's physical layout."""
    entries = [p.ASSIGN_DEFAULT] * p.LED_SLOTS
    by_code = {k["keyCode"]: k for k in layout_keys}
    for code, assignment in preset["assignments"].items():
        key = by_code.get(int(code))
        if key is not None:
            entries[key["matrix"]] = p.assignment_code(assignment, macros)
    return entries


def profile_settings(preset: dict, profile_id: int, brightness: int) -> p.ProfileSettings:
    return p.ProfileSettings(
        profile_id=profile_id,
        game_mode=preset["game_mode"],
        disable_alt_tab=preset["disable_alt_tab"],
        disable_alt_f4=preset["disable_alt_f4"],
        disable_shift_tab=preset["disable_shift_tab"],
        disable_ctrl_esc=preset["disable_ctrl_esc"],
        brightness=brightness,
    )


def pc_side_assignments(preset: dict) -> dict[int, dict]:
    """Keys whose action is run by the program on the PC (launcher, microphone...)."""
    result = {}
    for code, assignment in preset["assignments"].items():
        if assignment["type"] == "open" or (
            assignment["type"] == "multimedia" and assignment["function"] in p.PC_SIDE_MULTIMEDIA
        ):
            result[int(code)] = assignment
    return result
