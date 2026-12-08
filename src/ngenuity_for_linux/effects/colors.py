"""Colors of the effects engine (port of NGenuity2.Common/Color.cs, ColorItem.cs, ColorStop.cs).

Conventions:
- Opaque RGB color = tuple (r, g, b) with 0..255.
- Color with transparency (used in effect results and in compositing) = (r, g, b, a).
- C# does position/time arithmetic in 32-bit ``float`` in several places. To get the
  same result, ``f32`` rounds a Python (64-bit) number to 32 bits.
"""

from __future__ import annotations

import random
import re
import struct
from collections.abc import Sequence
from typing import Any

Rgb = tuple[int, int, int]
Rgba = tuple[int, int, int, int]

# Color.ThemeColor: only R gets a value (242); G and B stay 0 (Color.cs, lines 76-86).
THEME_COLOR: Rgb = (242, 0, 0)
# Color.White(0) = FromRGB(0, 0, 0): that is, opaque BLACK (despite the name). It is the compositing background.
BLACK_OPAQUE: Rgba = (0, 0, 0, 255)

COLOR_SOLID = "solid"
COLOR_GRADIENT = "gradient"
COLOR_TWO_SOLID = "two_solid"
COLOR_TYPES = (COLOR_SOLID, COLOR_GRADIENT, COLOR_TWO_SOLID)


def f32(value: float) -> float:
    """Round to a 32-bit ``float`` (C# uses ``float`` for positions and times)."""
    return struct.unpack("<f", struct.pack("<f", value))[0]


def to_byte(value: float) -> int:
    """Equivalent to the C# ``(byte)`` cast for values expected in 0..255.

    C# truncates toward zero. Out of range the cast result is undefined
    (it depends on the .NET version); here we saturate to 0..255, which is the
    safest behavior for an LED.
    """
    if value != value:  # NaN
        return 0
    if value >= 255.0:
        return 255
    if value <= 0.0:
        return 0
    return int(value)


def clamp_rgb(color: Sequence[int]) -> Rgb:
    return (
        max(0, min(255, int(color[0]))),
        max(0, min(255, int(color[1]))),
        max(0, min(255, int(color[2]))),
    )


def gradient_color(start: Sequence[int], end: Sequence[int], position: float) -> Rgb:
    """Color.GetGradientColor(Color, Color, double): per-channel linear interpolation."""
    return (
        to_byte(start[0] + position * (end[0] - start[0])),
        to_byte(start[1] + position * (end[1] - start[1])),
        to_byte(start[2] + position * (end[2] - start[2])),
    )


def with_alpha(color: Sequence[int], alpha: float) -> Rgba:
    """Color.ColorWithAlpha(double): ``A = (byte)(255 * alpha)``, with alpha capped at 1."""
    if alpha > 1.0:
        alpha = 1.0
    return (color[0], color[1], color[2], to_byte(255.0 * alpha))


def blend(c1: Rgba, c2: Rgba) -> Rgba:
    """Color.Blend(c1, c2): c1 over c2.

    Note (same as C#): the color channel of c2 is NOT weighted by c2's alpha; only the
    resulting alpha takes c2's into account.
    """
    a1 = c1[3] / 255.0
    a2 = c2[3] / 255.0
    r = c1[0] * a1 + c2[0] * (1.0 - a1)
    g = c1[1] * a1 + c2[1] * (1.0 - a1)
    b = c1[2] * a1 + c2[2] * (1.0 - a1)
    a2 = 1.0 - (1.0 - a1) * (1.0 - a2)
    return (to_byte(r), to_byte(g), to_byte(b), to_byte(a2 * 255.0))


def random_color(rng: random.Random) -> Rgb:
    """Color.RandomColor(): three random bytes."""
    data = rng.randbytes(3)
    return (data[0], data[1], data[2])


_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def parse_color(value: Any) -> Rgb:
    """Accept "#rrggbb" (or "rrggbb") or a [r, g, b] sequence."""
    if isinstance(value, str):
        match = _HEX_RE.match(value.strip())
        if not match:
            raise ValueError(f"invalid color: {value!r} (expected '#rrggbb')")
        digits = match.group(1)
        return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16))
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return clamp_rgb(value)
    raise ValueError(f"invalid color: {value!r}")


def format_color(color: Sequence[int]) -> str:
    return f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}"


class ColorStop:
    """ColorStop.cs: color + position (32-bit float, 0..1)."""

    __slots__ = ("color", "position")

    def __init__(self, color: Sequence[int], position: float = 0.0) -> None:
        self.color: Rgb = clamp_rgb(color)
        self.position: float = f32(position)

    def clone(self) -> ColorStop:
        return ColorStop(self.color, self.position)

    def to_dict(self) -> dict:
        return {"color": format_color(self.color), "position": self.position}

    @classmethod
    def from_dict(cls, data: Any) -> ColorStop:
        if isinstance(data, dict):
            return cls(parse_color(data["color"]), float(data.get("position", 0.0)))
        return cls(parse_color(data), 0.0)


class ColorItem:
    """ColorItem.cs: solid color, two colors or gradient, with a random flag.

    ``type``: "solid" (1 stop), "two_solid" (2 stops) or "gradient" (>= 2 stops).
    In ``gradient`` the random flag is always false (ColorItem.IsRandom, lines 191-209).
    """

    def __init__(
        self,
        stops: Sequence[ColorStop] | None = None,
        type: str = COLOR_SOLID,
        angle: float = 0.0,
        is_random: bool = False,
    ) -> None:
        if type not in COLOR_TYPES:
            raise ValueError(f"invalid color type: {type!r}")
        self.type = type
        self.angle = float(angle)
        self.stops: list[ColorStop] = list(stops) if stops else [ColorStop(THEME_COLOR)]
        self._is_random = bool(is_random)
        self.validate()

    @property
    def is_random(self) -> bool:
        if self.type == COLOR_GRADIENT:
            return False
        return self._is_random

    @is_random.setter
    def is_random(self, value: bool) -> None:
        self._is_random = bool(value)

    def validate(self) -> None:
        # ColorItem.Serialize/CopyFrom throw FormatException in these cases.
        if self.type == COLOR_SOLID and len(self.stops) < 1:
            raise ValueError("'solid' color requires at least 1 stop")
        if self.type in (COLOR_GRADIENT, COLOR_TWO_SOLID) and len(self.stops) < 2:
            raise ValueError(f"'{self.type}' color requires at least 2 stops")

    def solid_color(self) -> Rgb:
        """ColorItem.GetSolidColor(): first stop."""
        return self.stops[0].color

    def clone(self) -> ColorItem:
        return ColorItem([s.clone() for s in self.stops], self.type, self.angle, self._is_random)

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "stops": [s.to_dict() for s in self.stops],
            "angle": self.angle,
            "random": self.is_random,
        }

    @classmethod
    def from_dict(cls, data: Any) -> ColorItem:
        if isinstance(data, ColorItem):
            return data.clone()
        if not isinstance(data, dict):
            raise ValueError(f"invalid ColorItem: {data!r}")
        ctype = data.get("type", COLOR_SOLID)
        raw_stops = data.get("stops")
        if not raw_stops:
            raise ValueError("ColorItem without 'stops'")
        stops = [ColorStop.from_dict(s) for s in raw_stops]
        return cls(stops, ctype, float(data.get("angle", 0.0)), bool(data.get("random", False)))

    # -- factories used by the effect defaults ---------------------------------

    @classmethod
    def solid(cls, color: Sequence[int] = THEME_COLOR, is_random: bool = False) -> ColorItem:
        """ColorItem(Color): Solid type with one stop (position 0)."""
        return cls([ColorStop(color, 0.0)], COLOR_SOLID, 0.0, is_random)

    @classmethod
    def default_dual(cls) -> ColorItem:
        """ColorItem.DefaultDualColor: red -> green (ColorItem.cs, lines 275-294)."""
        return cls([ColorStop((255, 0, 0), 0.0), ColorStop((0, 255, 0), 1.0)], COLOR_TWO_SOLID, 0.0)
