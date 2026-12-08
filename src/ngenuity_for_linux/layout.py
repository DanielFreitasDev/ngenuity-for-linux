"""Physical layouts extracted from KeyboardAlloyOrigins.SetupNNNKeyboard.

Each key has:
- keyCode: the key's HID usage code;
- x, y, w, h: rectangle in pixels for drawing (same scale as NGENUITY);
- row, column: position in the grid used by the effects;
- ledX, ledY: LED position (index in the frame = ledY * 6 + ledX);
- kmX, kmY: position in the remapping matrix (index = kmY * 6 + kmX).

Labels are not part of the layout: they depend on the interface language
(see keycodes.py) and are added when the state is sent to the interface.
"""

from __future__ import annotations

import json
from functools import cache
from importlib.resources import files

from .protocol import GRID_STRIDE, LED_SLOTS, Rgb

SUPPORTED_LAYOUTS = (104, 105, 106, 108)
ENTER_TWO_ROWS_LAYOUTS = (105, 106)  # HasBigEnter: "L"-shaped Enter spanning two rows


@cache
def load_layout(layout: int) -> tuple[dict, ...]:
    if layout not in SUPPORTED_LAYOUTS:
        raise ValueError(f"unsupported layout: {layout}")
    keys = json.loads(files(__package__).joinpath("layouts", f"layout{layout}.json").read_text(encoding="utf-8"))
    for key in keys:
        key["led"] = key["ledY"] * GRID_STRIDE + key["ledX"]
        key["matrix"] = key["kmY"] * GRID_STRIDE + key["kmX"]
        if layout in ENTER_TWO_ROWS_LAYOUTS and key["keyCode"] == 40:
            key["h"] = 60
    return tuple(keys)


def frame_from_grid(layout: int, colors: dict[tuple[int, int], Rgb]) -> list[Rgb]:
    """Converts colors by (column, row) — the output of the effects engine — into 144 LEDs."""
    frame: list[Rgb] = [(0, 0, 0)] * LED_SLOTS
    for key in load_layout(layout):
        color = colors.get((key["column"], key["row"]))
        if color is not None:
            frame[key["led"]] = color
    return frame


def frame_from_keys(layout: int, colors: dict[int, Rgb]) -> list[Rgb]:
    """Converts colors by key code into 144 LEDs."""
    frame: list[Rgb] = [(0, 0, 0)] * LED_SLOTS
    for key in load_layout(layout):
        if key["keyCode"] in colors:
            frame[key["led"]] = colors[key["keyCode"]]
    return frame


def key_by_code(layout: int, code: int) -> dict | None:
    return next((k for k in load_layout(layout) if k["keyCode"] == code), None)
