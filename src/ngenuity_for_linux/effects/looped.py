"""Simple "looped" effects (no complex state).

Each class cites the C# source file (folder NGenuity2.Effects.Keyboard/).

About key colors: in NGENUITY the algorithm reads ``item.Color`` of the selected keys
(SelectedLightings), which the UI fills with the effect color. Here
``EffectItem.selected[i].color`` is born with the effect's solid color (first stop).
"""

from __future__ import annotations

import math

from .base import EffectImpl, EffectItem, LightingItem
from .colors import (
    COLOR_SOLID,
    ColorStop,
    f32,
    gradient_color,
    random_color,
    with_alpha,
)


def _opaque(rgb) -> tuple[int, int, int, int]:
    return (rgb[0], rgb[1], rgb[2], 255)


def _active(item: EffectItem):
    """Selected keys the effect must use: ``!AllowSelection || item.On``."""
    allow = item.allow_selection
    return [it for it in item.selected if it.on or not allow]


# ---------------------------------------------------------------------------------
# Solid / Paint  (KeyboardSolidEffectImpl.cs)
# ---------------------------------------------------------------------------------
class SolidImpl(EffectImpl):
    def calculate_max_frames_in_cycle(self) -> None:
        self.frames_per_cycle = 1  # KeyboardSolidEffectImpl.cs, lines 215-218

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        # Only rebuilds when TimePosition == 1 (every 100 ms, the Solid "speed").
        if self.time_position != 1.0:
            return True
        self.result = []
        for it in _active(self.item):
            li = it.clone(on=True)
            li.color = it.color
            self.result.append(li)
        return True


# ---------------------------------------------------------------------------------
# Breathing  (KeyboardBreathingEffectImpl.cs)
# ---------------------------------------------------------------------------------
class BreathingImpl(EffectImpl):
    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self._color_index = 0
        self._color = item.color.solid_color()
        if item.color.is_random:
            self._color = random_color(rng)

    def reset(self, now=None) -> None:
        super().reset(now)
        self._color_index = 0
        self._color = self.item.color.solid_color()
        self.cycle_count = 1 if self.item.color.type == COLOR_SOLID else 2

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        self.result = []
        color_item = self.item.color
        if not color_item.is_random:
            self._color = color_item.solid_color()
        num = self.time_position
        if num > 0.5:
            num = f32(1.0 - num)
        # Rises from 0 to 1 in the first half of the cycle and falls in the second.
        alpha = math.sin(num * math.pi)
        for it in _active(self.item):
            li = it.clone(on=True)
            base = self._color if color_item.is_random else it.color
            li.color = with_alpha(base, alpha)
            self.result.append(li)
        if self.time_position >= 1.0:
            self._color_index += 1
            if color_item.is_random:
                self._color = random_color(self.rng)
        return True


# ---------------------------------------------------------------------------------
# Confetti  (KeyboardConfettiEffectImpl.cs)
# ---------------------------------------------------------------------------------
class ConfettiImpl(EffectImpl):
    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self.state = 0
        self._first_cycle_items: list[LightingItem] = []

    def reset(self, now=None) -> None:
        super().reset(now)
        self.state = 0
        self.cycle_count = 4

    def _new_item(self, it: LightingItem) -> LightingItem:
        li = it.clone(on=True)
        li.from_color = _opaque(random_color(self.rng))
        li.to_color = _opaque(random_color(self.rng))
        li.color = li.from_color
        return li

    def _paint(self) -> None:
        for li in self.result:
            li.color = _opaque(gradient_color(li.from_color, li.to_color, self.time_position))

    def _run_sync_mode(self) -> bool:
        selected = self.item.selected
        allow = self.item.allow_selection
        if self.state == 0:
            self.state = 1
            self.result = []
            for it in selected:
                if not allow or it.on:
                    self.result.append(self._new_item(it))
            if not self._first_cycle_items:
                self._first_cycle_items = [i.clone() for i in self.result]
        self._paint()
        if self.time_position >= 1.0 and self.state < self.cycle_count:
            previous = {(o.x, o.y): o for o in self.result}
            first = {(o.x, o.y): o for o in self._first_cycle_items}
            self.result = []
            for child in selected:
                if allow and not child.on:
                    continue
                li = previous.get((child.x, child.y))
                if li is None:
                    self.result.append(self._new_item(child))
                    continue
                li.from_color = li.to_color
                li.to_color = _opaque(random_color(self.rng))
                li.color = li.from_color
                if self.state == 3:
                    # In the 4th cycle the final color returns to the 1st cycle's initial one: the recorded loop
                    # closes without a jump.
                    start = first.get((child.x, child.y))
                    if start is not None:
                        li.to_color = start.from_color
                self.result.append(li)
            self.state += 1
        return True

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        if self.sync_mode:
            return self._run_sync_mode()
        selected = self.item.selected
        allow = self.item.allow_selection
        if self.state == 0:
            self.result = []
            self.state = 1
            for it in selected:
                if not allow or it.on:
                    self.result.append(self._new_item(it))
        self._paint()
        if self.time_position >= 1.0:
            previous = {(o.x, o.y): o for o in self.result}
            self.result = []
            for child in selected:
                if not allow or child.on:
                    li = previous.get((child.x, child.y))
                    if li is None:
                        self.result.append(self._new_item(child))
                    else:
                        li.from_color = li.to_color
                        li.to_color = _opaque(random_color(self.rng))
                        li.color = li.from_color
                        self.result.append(li)
        return True


# ---------------------------------------------------------------------------------
# Cycle  (KeyboardCycleEffectImpl.cs)
# ---------------------------------------------------------------------------------
class CycleImpl(EffectImpl):
    stateless_between_ticks = True

    def reset(self, now=None) -> None:
        super().reset(now)
        self.cycle_count = 1 if self.item.color.type == COLOR_SOLID else 2

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        self.result = []
        stops = [s.clone() for s in self.item.color.stops]
        stops.append(stops[0].clone())  # closes the loop: the last color returns to the first
        count = len(stops)
        for i in range(count - 1):
            stops[i].position = f32(f32(i) / f32(count - 1))
        stops[count - 1].position = 1.0
        for it in self.item.selected:
            if not it.on and self.item.allow_selection:
                continue
            li = it.clone(on=True)
            num = self.time_position
            if num > 1.0:
                num -= 1.0
            for j in range(count - 1):
                if stops[j].position <= num <= stops[j + 1].position:
                    num2 = (num - stops[j].position) / f32(stops[j + 1].position - stops[j].position)
                    li.color = _opaque(gradient_color(stops[j].color, stops[j + 1].color, num2))
            self.result.append(li)
        return True


# ---------------------------------------------------------------------------------
# Wave  (KeyboardWaveEffectImpl.cs)
# ---------------------------------------------------------------------------------
class WaveImpl(EffectImpl):
    stateless_between_ticks = True

    def run_effect(self, now: float) -> bool:
        if not super().run_effect(now):
            return False
        self.result = []
        item = self.item
        lightings = item.lightings
        if not lightings:
            return False
        stops = [s.clone() for s in item.color.stops]
        n = len(stops)
        if n < 2:
            return False  # C# would divide by zero (list.Count - 1)
        # Wave width = layout columns + a margin proportional to the number of colors.
        num = max(o.x for o in lightings) + 1
        num += num // (n - 1)
        angle = item.color.angle / 180.0 * math.pi
        center_x = float(num // 2)
        center_y = 3.0  # num4 (the Elite/Elite II uses 4.0; this port covers only the Origins)
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        first, last = stops[0], stops[n - 1]
        # float: 1f - last.Position + first.Position
        wrap = f32(f32(1.0 - last.position) + first.position)
        if wrap != 0.0:
            wrap = 1.0 - first.position / 1.0
        wrap_color = gradient_color(last.color, first.color, wrap)
        source = item.selected if item.allow_selection else lightings
        tp = self.time_position
        for it in source:
            if item.allow_selection and not it.on:
                continue
            li = it.clone(on=True)
            x = li.x - center_x
            y = li.y - center_y
            # Same as C#: the 2nd line already uses the rotated x (not the original).
            x = x * cos_a - y * sin_a + center_x
            y = x * sin_a + y * cos_a + center_y
            x += num * tp
            if x > num:
                x -= num
            x /= num
            for i in range(n):
                pos = stops[i].position
                if i == 0 and x < pos:
                    li.color = _opaque(gradient_color(wrap_color, stops[i].color, x / pos))
                    break
                if i == n - 1 and x > pos:
                    li.color = _opaque(gradient_color(stops[i].color, wrap_color, (x - pos) / f32(1.0 - pos)))
                    break
                if i < n - 1 and pos <= x <= stops[i + 1].position:
                    t = (x - pos) / f32(stops[i + 1].position - pos)
                    li.color = _opaque(gradient_color(stops[i].color, stops[i + 1].color, t))
                    break
            self.result.append(li)
        return True


# ---------------------------------------------------------------------------------
# Swipe  (KeyboardSwipeEffectImpl.cs)
# ---------------------------------------------------------------------------------
class SwipeImpl(EffectImpl):
    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self.state = 0
        if item.color.is_random:
            self.color1 = random_color(rng)
            self.color2 = random_color(rng)
        else:
            stops = item.color.stops
            self.color1 = stops[0].color
            self.color2 = stops[1 if len(stops) > 1 else 0].color

    def reset(self, now=None) -> None:
        super().reset(now)
        self.cycle_count = 2

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        self.result = []
        item = self.item
        lightings = item.lightings
        if not lightings:
            return False
        direction = item.params.get("direction", "right")
        max_x = max(o.x for o in lightings)
        max_y = max(o.y for o in lightings)
        tp = self.time_position
        flag = False
        for it in item.selected:
            if it.on or not item.allow_selection:
                li = it.clone(on=True)
                if direction == "up":
                    num = max_y + 1
                    limit = num - int(f32(tp * f32(num)))
                    flag = li.y < limit
                elif direction == "down":
                    num = max_y + 1
                    limit = int(f32(tp * f32(num)))
                    flag = li.y < limit
                elif direction == "left":
                    num = max_x + 1
                    limit = num - int(f32(tp * f32(num)))
                    flag = li.x < limit
                elif direction == "right":
                    num = max_x + 1
                    limit = int(f32(tp * f32(num)))
                    flag = li.x < limit
                li.color = _opaque(self.color2 if flag else self.color1)
                self.result.append(li)
        if self.time_position >= 1.0:
            stops = item.color.stops
            if item.color.is_random and not self.sync_mode:
                self.color1 = self.color2
                self.color2 = random_color(self.rng)
            else:
                # Alternates the two colors every cycle (back and forth).
                self.state += 1
                if self.state > 1:
                    self.state = 0
                second = stops[1 if len(stops) > 1 else 0].color
                if self.state == 0:
                    self.color1, self.color2 = stops[0].color, second
                else:
                    self.color1, self.color2 = second, stops[0].color
        return True


# ---------------------------------------------------------------------------------
# Twilight  (KeyboardTwilightEffectImpl.cs)
# ---------------------------------------------------------------------------------
class TwilightImpl(EffectImpl):
    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        self.inited = False
        self.synced_cycle_count = 0

    def reset(self, now=None) -> None:
        super().reset(now)
        self.time_position = 0.0
        self.result = []
        self.cycle_count = 8

    def _calibrate_time_position(self, now: float) -> None:
        # Same idea as EffectImplBase.RunEffect, but without the TP > 1 handling in Sync
        # and with TP = 0 on the first run (lines 82-118).
        self.now = now
        if self._timing_at_first_run:
            self.timing = now
            self._timing_at_first_run = False
        if self.sync_mode and self.frames_per_cycle > 0:
            fpc = self.frames_per_cycle
            if fpc == 1:
                self.time_position = 1.0
                return
            num = int(math.fmod(float(self.frame_count), self.refer_frames_per_cycle))
            self.time_position = f32(num / f32(fpc - 1))
            self.frame_count += 1
            return
        speed = self.item.speed
        elapsed = self._live_elapsed(now)
        self.frames_per_speed = speed // 5
        if elapsed > speed:
            elapsed = float(speed)
        self.time_position = 1.0 if speed <= 0 else f32(f32(elapsed) / f32(speed))
        if self.time_position >= 1.0:
            self.time_position = 1.0
            self.timing = now
        if not self.inited:
            self.time_position = 0.0
            self.timing = now

    def _pick_from_color(self):
        color_item = self.item.color
        if color_item.is_random:
            return _opaque(random_color(self.rng))
        return _opaque(color_item.solid_color())

    def _spawn(self, available: list[LightingItem], now: float) -> None:
        """Pick 1 to 3 free keys to start glowing."""
        val = self.rng.randrange(1, 4)  # Random.Next(1, 4)
        i = 0
        # The loop bound is re-evaluated on every iteration (the list shrinks), as in C#.
        while i < min(val, len(available)):
            upper = len(available) - 1  # Random.Next(0, Count - 1): the last one is never picked
            index = self.rng.randrange(0, upper) if upper > 0 else 0
            li = available[index].clone(on=True)
            li.step = 0
            del available[index]
            li.from_color = self._pick_from_color()
            li.timestamp = now
            li.color = (0, 0, 0, 0)  # FromRGB(0,0,0).ColorWithAlpha(0.0)
            self.result.append(li)
            i += 1

    def run_effect(self, now: float) -> bool:
        self._calibrate_time_position(now)
        item = self.item
        allow = item.allow_selection
        selected = item.selected
        existing = {(o.x, o.y) for o in self.result}
        available = [it for it in selected if (not allow or it.on) and (it.x, it.y) not in existing]
        if not self.inited:
            self.inited = True
            self._spawn(available, now)
        tp = self.time_position
        for li in self.result:
            if not li.on:
                continue
            if li.step == 0:
                if tp < 1.0:
                    li.color = with_alpha(li.from_color, tp)
            elif li.step == 3:
                li.color = with_alpha(li.from_color, 1.0 - tp)
            elif li.step >= 4:
                li.on = False
            else:
                li.color = li.from_color
            if tp == 1.0:
                li.step += 1
        if tp == 1.0:
            self.synced_cycle_count += 1
            self.inited = True
            if not self.sync_mode or self.synced_cycle_count <= self.cycle_count - 4:
                self._spawn(available, now)
        by_xy = {(o.x, o.y): o for o in self.result}
        all_done = True
        for it in selected:
            if not allow or it.on:
                li = by_xy.get((it.x, it.y))
                if li is None or li.on:
                    all_done = False
        if all_done:
            self.result = []
        return True


# ---------------------------------------------------------------------------------
# Sun  (KeyboardSunEffectImpl.cs)
# ---------------------------------------------------------------------------------
def _stops(*items) -> list[ColorStop]:
    return [ColorStop(color, pos) for color, pos in items]


# _themeColors[0..3] (lines 311-408). Index 3 exists in C#, but only 0..2 are drawn.
SUN_THEMES: list[list[ColorStop]] = [
    _stops(((255, 178, 0), 0.0), ((255, 97, 0), 0.5)),
    _stops(((255, 178, 0), 0.0), ((255, 97, 0), 0.25), ((255, 20, 0), 0.5), ((255, 183, 0), 0.75)),
    _stops(
        ((255, 130, 0), 0.0),
        ((255, 153, 0), 0.2),
        ((255, 161, 0), 0.4),
        ((255, 168, 0), 0.6),
        ((255, 97, 0), 0.8),
    ),
    _stops(((25, 10, 0), 0.0), ((25, 16, 0), 0.25), ((25, 9, 0), 0.5), ((25, 10, 0), 0.75)),
]


class SunImpl(EffectImpl):
    stateless_between_ticks = True

    def __init__(self, item, rng) -> None:
        super().__init__(item, rng)
        # Each key draws once which color theme to use (_states dictionary).
        self._states: dict[int, int] = {}

    def reset(self, now=None) -> None:
        super().reset(now)
        self.cycle_count = 4

    def run_effect(self, now: float) -> bool:
        self.result = []
        super().run_effect(now)
        tp = self.time_position
        for it in self.item.selected:
            if self.item.allow_selection and not it.on:
                continue
            key = it.x * 100 + it.y
            num = self._states.get(key)
            if num is None:
                num = self.rng.randrange(0, 3)  # Random.Next(0, 3)
                self._states[key] = num
            stops = SUN_THEMES[num]
            for i, stop in enumerate(stops):
                if i + 1 < len(stops):
                    stop2 = stops[i + 1]
                    end = stop2.position
                else:
                    stop2 = stops[0]
                    end = 1.0
                if tp >= stop.position and tp <= end:
                    t = f32(f32(tp - stop.position) / f32(end - stop.position))
                    li = it.clone(on=True)
                    li.color = _opaque(gradient_color(stop.color, stop2.color, t))
                    self.result.append(li)
        return True
