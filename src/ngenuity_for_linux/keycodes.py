"""Key names (HID usage codes, the same values as NGENUITY's KeyCode enum).

Most labels are the legends printed on the keycaps and do not change with
the interface language. The few that are words (Space, Left Ctrl...) come
from the ``keyNames`` section of the catalogs.
"""

from __future__ import annotations

from .i18n import DEFAULT_LANGUAGE, translate

# fmt: off
# Legends printed on the ANSI (US) keyboard.
US_LABELS = {
    4: "A", 5: "B", 6: "C", 7: "D", 8: "E", 9: "F", 10: "G", 11: "H", 12: "I",
    13: "J", 14: "K", 15: "L", 16: "M", 17: "N", 18: "O", 19: "P", 20: "Q",
    21: "R", 22: "S", 23: "T", 24: "U", 25: "V", 26: "W", 27: "X", 28: "Y", 29: "Z",
    30: "1", 31: "2", 32: "3", 33: "4", 34: "5", 35: "6", 36: "7", 37: "8", 38: "9", 39: "0",
    40: "Enter", 41: "Esc", 42: "Backspace", 43: "Tab", 44: "Space", 45: "-", 46: "=",
    47: "[", 48: "]", 49: "\\", 50: "#", 51: ";", 52: "'", 53: "`", 54: ",", 55: ".",
    56: "/", 57: "Caps Lock",
    58: "F1", 59: "F2", 60: "F3", 61: "F4", 62: "F5", 63: "F6", 64: "F7", 65: "F8",
    66: "F9", 67: "F10", 68: "F11", 69: "F12",
    70: "Print Screen", 71: "Scroll Lock", 72: "Pause", 73: "Insert", 74: "Home",
    75: "Page Up", 76: "Delete", 77: "End", 78: "Page Down",
    79: "→", 80: "←", 81: "↓", 82: "↑",
    83: "Num Lock", 84: "Num /", 85: "Num *", 86: "Num -", 87: "Num +", 88: "Num Enter",
    89: "Num 1", 90: "Num 2", 91: "Num 3", 92: "Num 4", 93: "Num 5", 94: "Num 6",
    95: "Num 7", 96: "Num 8", 97: "Num 9", 98: "Num 0", 99: "Num .",
    100: "\\", 101: "Menu", 135: "/",
    104: "F13", 105: "F14", 106: "F15", 107: "F16", 108: "F17", 109: "F18",
    110: "F19", 111: "F20", 112: "F21", 113: "F22", 114: "F23", 115: "F24",
    224: "Left Ctrl", 225: "Left Shift", 226: "Alt", 227: "Win", 228: "Right Ctrl",
    229: "Right Shift", 230: "Alt Gr", 231: "Right Win", 255: "Fn",
}

# Differences of the Brazilian ABNT2 keyboard (layout 106, country code 7).
# Key 47 is the acute accent printed on the ABNT2 keycap, not a typo for the grave accent.
ABNT2_LABELS = {
    **US_LABELS,
    46: "=", 47: "´", 48: "[", 50: "]", 51: "Ç", 52: "~", 53: "'", 56: ";",  # noqa: RUF001
    100: "\\", 135: "/", 99: "Num ,",
}

# Short legends that fit on the drawn keycap (screen readers get the full label).
SHORT_LABELS = {
    42: "⌫", 57: "Caps", 70: "PrtSc", 71: "ScrLk", 72: "Pause", 73: "Ins", 75: "PgUp",
    76: "Del", 78: "PgDn", 83: "Num", 84: "/", 85: "*", 86: "-", 87: "+", 88: "Enter",
    89: "1", 90: "2", 91: "3", 92: "4", 93: "5", 94: "6", 95: "7", 96: "8", 97: "9", 98: "0",
    99: ".", 224: "Ctrl", 225: "Shift", 228: "Ctrl", 229: "Shift", 44: "",
}

# Labels that are words: translated through the catalogs (keyNames.<name>).
TRANSLATED_NAMES = {
    44: "space", 224: "leftCtrl", 225: "leftShift", 228: "rightCtrl", 229: "rightShift", 231: "rightWin",
}
# fmt: on

LABELS_BY_LAYOUT = {104: US_LABELS, 105: US_LABELS, 106: ABNT2_LABELS, 108: US_LABELS}


def key_label(code: int, layout: int = 104, language: str = DEFAULT_LANGUAGE) -> str:
    name = TRANSLATED_NAMES.get(code)
    if name:
        return translate(f"keyNames.{name}", language)
    label = LABELS_BY_LAYOUT.get(layout, US_LABELS).get(code)
    return label if label is not None else translate("keyNames.unknown", language, code=code)


def short_label(code: int, layout: int = 104, language: str = DEFAULT_LANGUAGE) -> str:
    if layout == 106 and code == 99:
        return ","
    return SHORT_LABELS.get(code, key_label(code, layout, language))


def assignable_keys(layout: int, language: str = DEFAULT_LANGUAGE) -> list[dict]:
    """Keys that can be chosen as the target of a remapping."""
    labels = LABELS_BY_LAYOUT.get(layout, US_LABELS)
    return [{"code": code, "label": key_label(code, layout, language)} for code in sorted(labels) if code != 255]
