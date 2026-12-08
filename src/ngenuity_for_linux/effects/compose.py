"""Compositing of layers into a frame (EffectEngine.CompositeEffects / Sync).

Rules copied from NGenuity2.Effects/EffectEngine.cs, lines 129-168 (live mode) and
295-335 (Sync), and from LightingItem.BlendColors (LightingItem.cs, lines 48-81):

- The effect list is walked from index 0 to the last. The FIRST layer that paints a key
  is the "base" (on TOP); the following ones enter as "subitems" (underneath).
  That is: index 0 is the top layer. Triggered effects (TriggerKey) are inserted at
  index 0, so they sit above all the others.
- Only items with ``on = True`` take part.
- If the effect opacity != 100: ``alpha = (byte)(255 * (A * opacity / 100 / 255))``.
- BlendColors: if the base is already opaque (A == 255) nothing changes (whatever is below
  disappears). Otherwise the base is blended with each subitem in order, stopping once it
  becomes opaque; any remaining transparency is blended with BLACK (Color.White(0) is
  opaque black).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from .base import EffectImpl
from .colors import BLACK_OPAQUE, Rgb, Rgba, blend, with_alpha

BLACK: Rgb = (0, 0, 0)


def _blend_stack(base: Rgba, subs: Sequence[Rgba]) -> Rgba:
    """LightingItem.BlendColors: return the final color (A can be < 255 only in edge cases)."""
    if base[3] == 255:
        return base
    color = base
    if not subs:
        return blend(color, BLACK_OPAQUE)
    for sub in subs:
        color = blend(color, sub)
        if color[3] == 255:
            break
    if color[3] == 255:
        return color
    return blend(color, BLACK_OPAQUE)


def composite(impls: Iterable[EffectImpl], layout: Iterable[tuple[int, int]]) -> dict[tuple[int, int], Rgb]:
    """Composite the layer results and return ``{(x, y): (r, g, b)}`` for the whole layout.

    Keys that no effect paints stay (0, 0, 0).
    """
    stacks: dict[tuple[int, int], list[Rgba]] = {}
    for impl in impls:
        opacity = impl.item.opacity
        for it in impl.result:
            if not it.on:
                continue
            color = it.color
            if opacity != 100:
                num = float(color[3])
                num = num * float(opacity) / 100.0 / 255.0
                color = with_alpha(color, num)
            stack = stacks.get((it.x, it.y))
            if stack is None:
                stacks[(it.x, it.y)] = [color]
            else:
                stack.append(color)
    frame: dict[tuple[int, int], Rgb] = {xy: BLACK for xy in layout}
    for xy, stack in stacks.items():
        if xy not in frame:
            continue  # key outside the layout: the device would ignore it
        final = _blend_stack(stack[0], stack[1:])
        frame[xy] = (final[0], final[1], final[2])
    return frame
