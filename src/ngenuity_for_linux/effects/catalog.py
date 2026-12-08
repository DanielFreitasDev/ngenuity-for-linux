"""Effect catalog, default configuration and EffectItem construction.

The defaults (speed, limits, colors) come from ``SetupDefaultValues`` and from the constructors
of each ``KeyboardXxxEffect.cs`` (NGenuity2.Effects.Keyboard/). Since the keyboard is the Alloy
Origins (model ``KeyboardAlloyOrigins``), the "generic" defaults apply: the per-model
``switch`` statements (Elite, MKW100, Origins60/65, FPS, Core) do not apply.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from .base import EffectItem, LightingItem
from .blocks import FallingBlocksImpl
from .colors import (
    COLOR_GRADIENT,
    COLOR_SOLID,
    COLOR_TWO_SOLID,
    THEME_COLOR,
    ColorItem,
    ColorStop,
    format_color,
    parse_color,
)
from .looped import (
    BreathingImpl,
    ConfettiImpl,
    CycleImpl,
    SolidImpl,
    SunImpl,
    SwipeImpl,
    TwilightImpl,
    WaveImpl,
)
from .stacked import HourglassImpl, MatrixImpl, PlaybackImpl, StackingImpl
from .triggered import BlazeImpl, ExplosionImpl, FadeImpl, FireworksImpl, ImplosionImpl

DIRECTIONS = ("up", "down", "left", "right")  # EffectDirection.cs (Up, Down, Left, Right)


# ---------------------------------------------------------------------------------
# Default colors
# ---------------------------------------------------------------------------------
def _theme() -> ColorItem:
    return ColorItem.solid(THEME_COLOR)


def _cycle_color() -> ColorItem:
    """KeyboardCycleEffect(keys): 10-stop rainbow (positions i/9)."""
    colors = [
        (255, 0, 0),
        (255, 151, 0),
        (206, 255, 0),
        (50, 255, 0),
        (0, 255, 103),
        (0, 255, 255),
        (0, 104, 255),
        (43, 0, 255),
        (205, 0, 255),
        (255, 0, 158),
    ]
    stops = [ColorStop(c, i / 9.0) for i, c in enumerate(colors)]
    return ColorItem(stops, COLOR_GRADIENT, 0.0)


def _wave_color() -> ColorItem:
    """KeyboardWaveEffect.SetupDefaultValues: the same rainbow, angle 180 and positions
    re-spaced to ``0.5/n + i/n`` (lines 119-122)."""
    base = _cycle_color()
    n = len(base.stops)
    stops = [ColorStop(s.color, 0.5 / n + i / n) for i, s in enumerate(base.stops)]
    return ColorItem(stops, COLOR_GRADIENT, 180.0)


def _stacking_color() -> ColorItem:
    """KeyboardStackingEffect(keys): 5 colors, angle 180, positions ``0.5/n + i/n``."""
    colors = [(255, 0, 0), (255, 0, 255), (0, 255, 0), (255, 255, 0), (0, 0, 255)]
    n = len(colors)
    stops = [ColorStop(c, 0.5 / n + i / n) for i, c in enumerate(colors)]
    return ColorItem(stops, COLOR_GRADIENT, 180.0)


def _blocks_color() -> ColorItem:
    """Falling Blocks (our own effect): the pieces take these colors in turn."""
    colors = [(255, 40, 40), (255, 150, 0), (255, 230, 0), (40, 220, 60), (0, 150, 255), (190, 60, 255)]
    n = len(colors)
    stops = [ColorStop(c, 0.5 / n + i / n) for i, c in enumerate(colors)]
    return ColorItem(stops, COLOR_GRADIENT, 180.0)


def _twilight_color() -> ColorItem:
    return ColorItem.solid(THEME_COLOR, is_random=True)  # KeyboardTwilightEffect: Color.IsRandom = true


def _confetti_color() -> ColorItem:
    return ColorItem.solid(THEME_COLOR, is_random=True)  # KeyboardConfettiEffect: IsRandom = true


# ---------------------------------------------------------------------------------
# Definition of each effect
# ---------------------------------------------------------------------------------
@dataclass
class EffectDef:
    type: str
    name: str
    family: str
    impl: type
    speed: int
    min_interval: int
    max_interval: int
    make_color: Callable[[], ColorItem] = _theme
    default_interval: int | None = None
    color_param: bool = True
    color_label: str = "Color"
    color_kind: str = "color"
    allowed_types: tuple[str, ...] = (COLOR_SOLID,)
    allow_random: bool = False
    allow_opacity: bool = True
    onboard_trigger: str | None = None
    extras: list[dict] = field(default_factory=list)
    data_fields: list[str] = field(default_factory=list)
    notes: str = ""

    @property
    def default_interval_value(self) -> int:
        return self.speed if self.default_interval is None else self.default_interval


_DIRECTION_LABEL = "Direction"


def _direction_param(default: str = "right") -> dict:
    return {
        "name": "direction",
        "label": _DIRECTION_LABEL,
        "kind": "direction",
        "options": list(DIRECTIONS),
        "default": default,
    }


_DEFS: list[EffectDef] = [
    EffectDef(
        "solid",
        "Solid color",
        "looped",
        SolidImpl,
        100,
        100,
        100,
        color_label="Color",
        notes="Speed fixed at 100 ms (KeyboardSolidEffect).",
    ),
    EffectDef(
        "paint",
        "Key paint",
        "looped",
        SolidImpl,
        100,
        100,
        100,
        data_fields=["key_colors"],
        notes="Same as Solid, but each chosen key can have its own color (key_colors).",
    ),
    EffectDef(
        "breathing",
        "Breathing",
        "looped",
        BreathingImpl,
        2250,
        500,
        4000,
        allow_random=True,
        allow_opacity=False,
    ),
    EffectDef(
        "confetti",
        "Confetti",
        "looped",
        ConfettiImpl,
        1000,
        500,
        3000,
        make_color=_confetti_color,
        color_param=False,
        notes="Always uses random colors; the configured color is not used.",
    ),
    EffectDef(
        "cycle",
        "Color cycle",
        "looped",
        CycleImpl,
        2250,
        500,
        4000,
        make_color=_cycle_color,
        color_kind="colorlist",
        color_label="Cycle colors",
        allowed_types=(COLOR_GRADIENT, COLOR_SOLID),
    ),
    EffectDef(
        "wave",
        "Wave",
        "looped",
        WaveImpl,
        3000,
        1000,
        9000,
        make_color=_wave_color,
        color_kind="colorlist",
        color_label="Wave colors",
        allowed_types=(COLOR_GRADIENT,),
        extras=[
            {
                "name": "angle",
                "label": "Wave angle (degrees)",
                "kind": "float",
                "min": 0.0,
                "max": 360.0,
                "default": 180.0,
            }
        ],
    ),
    EffectDef(
        "swipe",
        "Swipe",
        "looped",
        SwipeImpl,
        2000,
        500,
        3000,
        make_color=ColorItem.default_dual,
        color_kind="colorlist",
        color_label="Two colors",
        allowed_types=(COLOR_TWO_SOLID,),
        allow_random=True,
        extras=[_direction_param("right")],
    ),
    EffectDef(
        "twilight",
        "Twilight",
        "looped",
        TwilightImpl,
        1000,
        300,
        1000,
        make_color=_twilight_color,
        allow_random=True,
    ),
    EffectDef(
        "sun",
        "Sun",
        "looped",
        SunImpl,
        1000,
        500,
        1375,
        color_param=False,
        notes="Fixed palette of oranges; the configured color is not used.",
    ),
    EffectDef(
        "hourglass",
        "Hourglass",
        "looped",
        HourglassImpl,
        500,
        100,
        2000,
        color_kind="colorlist",
        allowed_types=(COLOR_SOLID, COLOR_TWO_SOLID),
        allow_random=True,
    ),
    EffectDef(
        "stacking",
        "Stacking",
        "looped",
        StackingImpl,
        1500,
        1000,
        2500,
        make_color=_stacking_color,
        color_kind="colorlist",
        color_label="Block colors",
        allowed_types=(COLOR_GRADIENT,),
        extras=[_direction_param("right")],
        notes="Only 'right' (from the right) and 'any other' (from the left) change the result.",
    ),
    EffectDef(
        "blocks",
        "Falling Blocks",
        "looped",
        FallingBlocksImpl,
        100,
        50,
        250,
        make_color=_blocks_color,
        color_kind="colorlist",
        color_label="Block colors",
        allowed_types=(COLOR_GRADIENT,),
        notes="An effect of NGENUITY for Linux, not of NGENUITY. Speed: time of one step, in ms.",
    ),
    EffectDef(
        "playback",
        "Frame playback",
        "looped",
        PlaybackImpl,
        1000,
        500,
        3000,
        color_param=False,
        extras=[
            {
                "name": "frame_interval",
                "label": "Interval between frames (ms)",
                "kind": "int",
                "min": 10,
                "max": 1000,
                "default": 50,
            }
        ],
        data_fields=["frames"],
        notes="'frames' is a list of grid[row][column] color grids; 'speed' becomes the interval between frames.",
    ),
    EffectDef(
        "fade",
        "Fade",
        "triggered",
        FadeImpl,
        2000,
        1000,
        5000,
        allowed_types=(COLOR_SOLID, COLOR_TWO_SOLID),
        allow_random=True,
        allow_opacity=False,
        onboard_trigger="fade",
    ),
    EffectDef(
        "explosion",
        "Explosion",
        "triggered",
        ExplosionImpl,
        1000,
        600,
        10000,
        allowed_types=(COLOR_SOLID, COLOR_TWO_SOLID),
        allow_random=True,
        allow_opacity=False,
        onboard_trigger="explosion",
    ),
    EffectDef(
        "implosion",
        "Implosion",
        "triggered",
        ImplosionImpl,
        20,
        5,
        50,
        allow_random=True,
        allow_opacity=False,
    ),
    EffectDef(
        "blaze",
        "Blaze",
        "triggered",
        BlazeImpl,
        2000,
        1000,
        12000,
        allowed_types=(COLOR_SOLID, COLOR_TWO_SOLID),
        allow_random=True,
        onboard_trigger="blaze",
    ),
    EffectDef(
        "fireworks",
        "Fireworks",
        "triggered",
        FireworksImpl,
        1000,
        500,
        3000,
        color_param=False,
        notes="In NGENUITY 2.39 this effect draws nothing (skeleton with no implementation).",
    ),
    EffectDef(
        "matrix",
        "Color matrix (external)",
        "matrix",
        MatrixImpl,
        1000,
        500,
        3000,
        color_param=False,
        extras=[
            {
                "name": "total_frames",
                "label": "Frames per cycle (Sync mode)",
                "kind": "int",
                "min": 1,
                "max": 110,
                "default": 1,
            }
        ],
        notes="The grid comes from outside (EffectEngine.set_matrix_frame); the effect only copies the colors.",
    ),
]

DEFS: dict[str, EffectDef] = {d.type: d for d in _DEFS}
EFFECT_TYPES: tuple[str, ...] = tuple(d.type for d in _DEFS)


def get_definition(effect_type: str) -> EffectDef:
    try:
        return DEFS[effect_type]
    except KeyError:
        raise ValueError(f"unknown effect type: {effect_type!r}") from None


def _build_catalog() -> list[dict]:
    catalog = []
    for d in _DEFS:
        params: list[dict] = [
            {
                "name": "speed",
                "label": "Speed (cycle length, ms)" if d.family != "triggered" else "Speed (effect length, ms)",
                "kind": "int",
                "min": d.min_interval,
                "max": d.max_interval,
                "default": d.speed,
            },
            {
                "name": "opacity",
                "label": "Opacity (%)",
                "kind": "int",
                "min": 0,
                "max": 100,
                "default": 100,
            },
        ]
        if d.color_param:
            default_color = d.make_color()
            param = {
                "name": "color",
                "label": d.color_label,
                "kind": d.color_kind,
                "default": default_color.to_dict(),
                "allowed_types": list(d.allowed_types),
                "allow_random": d.allow_random,
            }
            params.insert(1, param)
        params.extend(dict(p) for p in d.extras)
        catalog.append(
            {
                "type": d.type,
                "name": d.name,
                "family": d.family,
                "params": params,
                "onboard_trigger": d.onboard_trigger,
                "allow_opacity": d.allow_opacity,
                "data_fields": list(d.data_fields),
                "notes": d.notes,
            }
        )
    return catalog


EFFECT_CATALOG: list[dict] = _build_catalog()


# ---------------------------------------------------------------------------------
# default_config / normalize_config
# ---------------------------------------------------------------------------------
def _extras_defaults(d: EffectDef) -> dict[str, Any]:
    out: dict[str, Any] = {p["name"]: p["default"] for p in d.extras}
    if "key_colors" in d.data_fields:
        out["key_colors"] = {}
    if "frames" in d.data_fields:
        out["frames"] = []
    return out


def _normalize_keys(keys: Any) -> list[list[int]] | None:
    if keys is None:
        return None
    result: list[list[int]] = []
    seen: set[tuple[int, int]] = set()
    for k in keys:
        if len(k) != 2:
            raise ValueError(f"invalid key in 'keys': {k!r} (expected [x, y])")
        pair = (int(k[0]), int(k[1]))
        if pair not in seen:
            seen.add(pair)
            result.append([pair[0], pair[1]])
    return result


def default_config(effect_type: str, keys: Sequence[Sequence[int]] | None = None) -> dict:
    """Default (JSON-serializable) configuration of an effect type, with a new id."""
    d = get_definition(effect_type)
    config: dict[str, Any] = {
        "id": uuid.uuid4().hex,
        "type": d.type,
        "enabled": True,
        "keys": _normalize_keys(keys),
        "opacity": 100,
        "speed": d.speed,
        "color": d.make_color().to_dict(),
    }
    config.update(_extras_defaults(d))
    return config


def _clamp_int(value: Any, low: int, high: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"'{name}' must be numeric, got {value!r}")
    return max(low, min(high, int(value)))


def _normalize_frames(frames: Any) -> list:
    if not isinstance(frames, (list, tuple)):
        raise ValueError("'frames' must be a list of grids")
    return [normalize_grid(g) for g in frames]


def normalize_grid(grid: Any) -> list[list[list[int]]]:
    """Validate a grid[row][column] = (r, g, b) grid and return it as lists."""
    if not isinstance(grid, (list, tuple)):
        raise ValueError("invalid grid: expected a list of rows")
    out = []
    for row in grid:
        if not isinstance(row, (list, tuple)):
            raise ValueError("invalid grid: each row must be a list of colors")
        out.append([[max(0, min(255, int(c))) for c in cell[:3]] for cell in row])
    return out


def normalize_config(config: dict) -> dict:
    """Validate ``config`` and fill in whatever is missing with the type default. Does not modify the original."""
    if not isinstance(config, dict):
        raise ValueError("the effect configuration must be a dict")
    d = get_definition(config.get("type"))
    out: dict[str, Any] = {
        "id": str(config.get("id") or uuid.uuid4().hex),
        "type": d.type,
        "enabled": bool(config.get("enabled", True)),
        "keys": _normalize_keys(config.get("keys")),
        "opacity": _clamp_int(config.get("opacity", 100), 0, 100, "opacity"),
    }
    # EffectItemBase.Deserialize clamps Speed to [MinInterval, MaxInterval] (lines 380-387).
    out["speed"] = _clamp_int(config.get("speed", d.speed), d.min_interval, d.max_interval, "speed")
    if "color" in config and config["color"] is not None:
        color = ColorItem.from_dict(config["color"])
    else:
        color = d.make_color()
    if d.color_param and color.type not in d.allowed_types:
        raise ValueError(f"color type '{color.type}' is not accepted by '{d.type}' (accepted: {list(d.allowed_types)})")
    if d.color_param and not d.allow_random and color.is_random:
        color.is_random = False
    out["color"] = color.to_dict()
    extras = _extras_defaults(d)
    for p in d.extras:
        name = p["name"]
        value = config.get(name, p["default"])
        if p["kind"] == "direction":
            value = str(value).lower()
            if value not in p["options"]:
                raise ValueError(f"invalid direction: {value!r} (use {p['options']})")
        elif p["kind"] == "int":
            value = _clamp_int(value, p["min"], p["max"], name)
        elif p["kind"] == "float":
            value = float(value)
            value = max(p["min"], min(p["max"], value))
        extras[name] = value
    if "key_colors" in d.data_fields:
        raw = config.get("key_colors") or {}
        extras["key_colors"] = {str(k): format_color(parse_color(v)) for k, v in dict(raw).items()}
    if "frames" in d.data_fields:
        extras["frames"] = _normalize_frames(config.get("frames") or [])
    out.update(extras)
    return out


def _unique_layout(layout: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    seen: set[tuple[int, int]] = set()
    result = []
    for xy in layout:
        if xy not in seen:
            seen.add(xy)
            result.append(xy)
    return result


def build_item(config: dict, layout: Sequence[tuple[int, int]]) -> EffectItem:
    """Create the EffectItem (equivalent to KeyboardXxxEffect) from a NORMALIZED config.

    ``layout``: list of (x, y) = (column, row) of the keyboard keys.
    """
    d = DEFS[config["type"]]
    item = EffectItem()
    item.id = config["id"]
    item.type = d.type
    item.enabled = config["enabled"]
    item.speed = config["speed"]
    item.min_interval = d.min_interval
    item.max_interval = d.max_interval
    item.default_interval = d.default_interval_value
    item.opacity = config["opacity"]
    item.color = ColorItem.from_dict(config["color"])
    keys = config["keys"]
    # keys=None => all keys (AllowSelection false); list => AllowSelection true.
    item.allow_selection = keys is not None
    chosen = None if keys is None else {(k[0], k[1]) for k in keys}
    base_rgb = item.color.solid_color()
    key_colors = {}
    for name, value in (config.get("key_colors") or {}).items():
        x, y = name.split(",")
        key_colors[(int(x), int(y))] = parse_color(value)
    for x, y in _unique_layout(layout):
        item.lightings.append(LightingItem(x, y, (0, 0, 0, 0), True))
        rgb = key_colors.get((x, y), base_rgb)
        on = True if chosen is None else (x, y) in chosen
        item.selected.append(LightingItem(x, y, (rgb[0], rgb[1], rgb[2], 255), on))
    params: dict[str, Any] = {}
    for key in ("direction", "angle", "frame_interval", "frames", "total_frames"):
        if key in config:
            params[key] = config[key]
    if d.type == "wave":
        item.color.angle = float(params["angle"])  # C# reads the angle from Color.Angle
    item.params = params
    return item


def create_impl(config: dict, layout: Sequence[tuple[int, int]], rng) -> Any:
    item = build_item(config, layout)
    return DEFS[config["type"]].impl(item, rng)
