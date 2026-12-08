"""Effects triggered by a key (the "triggered" family).

Sources (NGenuity2.Effects.Keyboard/):
- KeyboardFadeEffectImpl.cs, KeyboardExplosionEffectImpl.cs,
  KeyboardImplosionEffectImpl.cs, KeyboardBlazeEffectImpl.cs, KeyboardFireworksEffectImpl.cs

The "template" object (TriggerState.None) stays in the engine list without drawing anything;
on each key press the engine clones it (EffectEngine.TriggerKey) and the clone runs until it
finishes (TriggerState.Triggered), when it is removed.
"""

from __future__ import annotations

import math

from .base import (
    MIN_INTERVAL,
    TRIGGER_TRIGGERED,
    LightingItem,
    TriggerEffectImpl,
)
from .colors import f32, random_color, with_alpha


def _find(items: list[LightingItem], x: int, y: int) -> LightingItem | None:
    for it in items:
        if it.x == x and it.y == y:
            return it
    return None


class _TriggerBase(TriggerEffectImpl):
    """Resolve the trigger color: random (on each trigger) or the selected key's."""

    def _trigger_color(self, key: LightingItem) -> tuple[int, int, int, int]:
        if self.item.color.is_random:
            c = random_color(self.rng)
            return (c[0], c[1], c[2], 255)
        return key.color

    def _rejects(self, key: LightingItem | None) -> bool:
        """Key outside the layout, or outside the selection when keys are selected."""
        return key is None or (self.item.allow_selection and not key.on)


# ---------------------------------------------------------------------------------
# Fade
# ---------------------------------------------------------------------------------
class FadeImpl(_TriggerBase):
    """The pressed key lights up and goes out (brightness triangle over the cycle)."""

    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self.state = 0
        self._items: list[LightingItem] = []
        self.color = (0, 0, 0, 255)

    def run_effect(self, now: float) -> bool:
        if not super().run_effect(now):
            return False
        self.result = []
        if self.state == 0:
            self.state = 1
            key = _find(self.item.selected, self.trigger_x, self.trigger_y)
            if self._rejects(key):
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            self.color = self._trigger_color(key)
            self._items.append(key.clone(on=True))
        num = float(self.time_position)
        if num > 0.5:
            num = 1.0 - num
        num /= 0.5
        for li in self._items:
            li.color = with_alpha(self.color, num)
            self.result.append(li)
        if self.time_position >= 1.0:
            self.trigger_state = TRIGGER_TRIGGERED
        return True


# ---------------------------------------------------------------------------------
# Explosion
# ---------------------------------------------------------------------------------
class ExplosionImpl(_TriggerBase):
    """Ring that grows from the key; ring width = 10 keys, with decreasing brightness."""

    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self.state = 0
        self._current_radius = 0.0
        self._max_radius = 0.0
        self._items: list[LightingItem] = []
        self._color = (0, 0, 0)

    def run_effect(self, now: float) -> bool:
        if not super().run_effect(now):
            return False
        self.result = []
        if self.state == 0:
            if self.trigger_x < 0 or self.trigger_y < 0:
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            self.state = 1
            lights = self.item.lightings
            min_x = min(o.x for o in lights)
            max_x = max(o.x for o in lights)
            min_y = min(o.y for o in lights)
            max_y = max(o.y for o in lights)
            # (int)Math.Sqrt(Math.Pow(minX - maxX, 2) + Math.Pow(minY - maxY, 2)) + 11
            self._max_radius = f32(
                float(int(math.sqrt(math.pow(min_x - max_x, 2.0) + math.pow(min_y - max_y, 2.0))) + 11)
            )
            key = _find(self.item.selected, self.trigger_x, self.trigger_y)
            if self._rejects(key):
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            rgba = self._trigger_color(key)
            self._color = (rgba[0], rgba[1], rgba[2])
            self._items = [o.clone(on=False) for o in lights]
            self._current_radius = 0.0
        self._current_radius = f32(self.time_position * self._max_radius)
        for li in self._items:
            dx = float(li.x - self.trigger_x)
            dy = float(li.y - self.trigger_y)
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > self._current_radius:
                li.on = False
                continue
            dist = self._current_radius - dist
            if dist > 10.0:
                li.on = False
                continue
            li.on = True
            li.color = with_alpha(self._color, (10.0 - dist) / 10.0)
        self.result.extend(self._items)
        if self.time_position >= 1.0:
            self.trigger_state = TRIGGER_TRIGGERED
        return True


# ---------------------------------------------------------------------------------
# Implosion
# ---------------------------------------------------------------------------------
class ImplosionImpl(_TriggerBase):
    """Rings that run from the edges toward the key. The pace is by NUMBER OF CALLS to
    RunEffect (each call = one step), not by time: the engine calls it every ~5 ms.
    """

    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self.state = 0
        self._radius = 0
        self._count = 0
        self._items: list[LightingItem] = []
        self._color = (0, 0, 0)

    def run_effect(self, now: float) -> bool:
        if not super().run_effect(now):
            return False
        self.result = []
        item = self.item
        # num = DefaultInterval / MIN_INTERVAL;
        # num2 = (int)((float)FramesPerSpeed / (float)num * (float)(500 / MIN_INTERVAL))
        num = max(1, item.default_interval // MIN_INTERVAL)
        num2 = int(f32(f32(f32(self.frames_per_speed) / f32(num)) * f32(500 // MIN_INTERVAL)))
        num2 = max(1, num2)
        if self.state == 0:
            lights = item.lightings
            if self.trigger_x < 0 or self.trigger_y < 0:
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            self.state = 1
            key = _find(item.selected, self.trigger_x, self.trigger_y)
            if self._rejects(key):
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            rgba = self._trigger_color(key)
            self._color = (rgba[0], rgba[1], rgba[2], 255)
            self._items = []
            for o in lights:
                clone = o.clone(on=False)
                clone.step = num2
                self._items.append(clone)
            max_x = max(o.x for o in lights)
            self._radius = max(self.trigger_x, max_x - self.trigger_x)
        for li in self._items:
            if li.on:
                if li.step < 0:
                    li.on = False
                    continue
                li.color = with_alpha(self._color, li.step / num2)
                li.step -= 1
        for li in self._items:
            dx = float(li.x - self.trigger_x)
            dy = float(li.y - self.trigger_y)
            if int(math.sqrt(dx * dx + dy * dy)) == self._radius:
                li.color = self._color
                li.on = True
        self._count += 1
        if self._count >= num2 * 0.1:
            self._radius -= 1
            self._count = 0
        any_on = any(li.on for li in self._items)
        self.result.extend(self._items)
        if not any_on:
            self.trigger_state = TRIGGER_TRIGGERED
        return True


# ---------------------------------------------------------------------------------
# Blaze
# ---------------------------------------------------------------------------------
# Offsets (dx, dy) relative to the key, per flame "level" (lines 380-403).
# Only the Elite/Elite II have the top bar (hasTopBar); on the Origins it is always false,
# so those branches were omitted.
_BLAZE_LEVELS: dict[int, tuple[tuple[int, int], ...]] = {
    1: ((-1, -1), (-2, -2)),
    2: ((0, -1), (1, -1), (1, -2), (2, -3)),
    3: ((0, -2), (1, -3), (1, -4)),
    4: ((0, -3), (-1, -3), (-2, -4)),
    5: ((0, -4),),
    6: ((-1, -5),),
    7: ((-1, -6),),
}


class BlazeImpl(_TriggerBase):
    """The flame rises from the key to the rows above, fading out in Speed/2 ms per key."""

    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self._state = -1
        self._last_level = 0
        self._inited = False
        self._new_state_ts = 0.0
        self._state_interval = 0
        self._items: list[LightingItem] = []
        self._color = (0, 0, 0)

    def run_effect(self, now: float) -> bool:
        if not super().run_effect(now):
            return False
        self.result = []
        item = self.item
        if not self._inited:
            self._inited = True
            if self.trigger_x < 0 or self.trigger_y < 0:
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            self._state = self.trigger_y
            self._last_level = 0
            key = _find(item.selected, self.trigger_x, self.trigger_y)
            if self._rejects(key):
                self.trigger_state = TRIGGER_TRIGGERED
                return False
            rgba = self._trigger_color(key)
            self._color = (rgba[0], rgba[1], rgba[2])
            li = key.clone(on=True)
            li.timestamp = now
            self._items.append(li)
            self._state_interval = item.speed // 50
            self._new_state_ts = now
        if now - self._new_state_ts >= self._state_interval:
            self._last_level += 1
            self._new_state_ts = now
            targets = None
            if self._state >= 0:
                offsets = _BLAZE_LEVELS.get(self._last_level)
                if offsets is not None:
                    targets = {(self.trigger_x + dx, self.trigger_y + dy) for dx, dy in offsets}
                if self._last_level == 3:
                    self._state += 1
                self._state -= 1
            if targets:
                for o in item.lightings:
                    if (o.x, o.y) in targets:
                        li = o.clone(on=True)
                        li.timestamp = now
                        self._items.append(li)
        for li in self._items:
            num = (now - li.timestamp) / float(item.speed) * 2.0
            if num > 1.0:
                li.on = False
                continue
            li.on = True
            li.color = with_alpha(self._color, 1.0 - num)
        if self.time_position >= 1.0:
            self.trigger_state = TRIGGER_TRIGGERED
        self.result.extend(self._items)
        return True


# ---------------------------------------------------------------------------------
# Fireworks
# ---------------------------------------------------------------------------------
class FireworksImpl(TriggerEffectImpl):
    """In NGENUITY 2.39 Fireworks is a skeleton: RunEffect draws nothing and Clone()
    throws NotImplementedException. We keep the same behavior (draws nothing).
    """

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        self.result = []
        return True

    def clone(self):
        raise NotImplementedError("KeyboardFireworksEffectImpl.Clone is not implemented in NGENUITY")
