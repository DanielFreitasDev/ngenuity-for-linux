"""Lighting effects engine of HyperX NGENUITY 2.39, ported to Python (stdlib only).

Public API:
- ``EFFECT_CATALOG``: description of the effects so the UI can build forms.
- ``default_config(type, keys=None)``: default configuration (JSON dict) of an effect.
- ``normalize_config(config)``: validate and complete a configuration.
- ``EffectEngine``: layers, ``render``, ``trigger_key``, ``set_matrix_frame``,
  ``generate_sync_frames`` and ``onboard_trigger``.
- ``ColorItem``/``ColorStop``: solid, two-color or gradient color (serializes to a dict).
"""

from .catalog import (
    DIRECTIONS,
    EFFECT_CATALOG,
    EFFECT_TYPES,
    default_config,
    normalize_config,
    normalize_grid,
)
from .colors import ColorItem, ColorStop, format_color, parse_color
from .engine import EffectEngine

__all__ = [
    "DIRECTIONS",
    "EFFECT_CATALOG",
    "EFFECT_TYPES",
    "ColorItem",
    "ColorStop",
    "EffectEngine",
    "default_config",
    "format_color",
    "normalize_config",
    "normalize_grid",
    "parse_color",
]
