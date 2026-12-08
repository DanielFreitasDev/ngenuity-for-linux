"""Effects with their own state machine: Hourglass, Stacking, Playback and Matrix.

Sources (NGenuity2.Effects.Keyboard/ and NGenuity2.Effects.Matrix/):
- KeyboardHourglassEffectImpl.cs
- KeyboardStackedEffectImpl.cs ("Stacking" effect)
- KeyboardPlaybackEffectImpl.cs
- MatrixEffectBase.cs
"""

from __future__ import annotations

import math
from typing import Any

from .base import MIN_INTERVAL, EffectImpl, EffectItem, LightingItem
from .colors import COLOR_TWO_SOLID, f32, random_color

CENTER_X = 7  # KeyboardHourglassEffectImpl.CENTER_X: central column of the drawing


# ---------------------------------------------------------------------------------
# Hourglass (KeyboardHourglassEffectImpl.cs)
# ---------------------------------------------------------------------------------
class HourglassImpl(EffectImpl):
    """Falling sand: one key per step (``speed`` ms), from top to bottom, piling up
    in a triangle shape from column 7. When it fills up, it starts over.
    """

    def __init__(self, item: EffectItem, rng) -> None:
        super().__init__(item, rng)
        self._items: list[LightingItem] = []
        self._selected: list[LightingItem] = []
        self.level = 0
        self.max_level = 0
        self.start_level = 0
        self.need_reset = False
        self.dot_x = CENTER_X
        self.dot_y = 0
        self.direction = -1
        self._color = (0, 0, 0)
        self.reset()  # the C# constructor also calls Reset()

    # -- queries about the layers (rows) -----------------------------------------

    def _layer_stack_count(self, layer: int) -> tuple[int, int, int]:
        """GetLayerStackCount -> (count, left, right)."""
        xs = [o.x for o in self._items if o.y == layer]
        if not xs:
            return 0, 0, 0
        a1 = min(xs)
        b1 = max(xs)
        lefts = [o.x for o in self.item.lightings if o.y == layer and o.x < a1]
        rights = [o.x for o in self.item.lightings if o.y == layer and o.x > b1]
        num = a1 if not lefts else max(lefts)
        num2 = b1 if not rights else min(rights)
        return num2 - num - 1, num + 1, num2 - 1

    def _boundary_of_layer(self, layer: int) -> tuple[int, int]:
        if self.max_level == 0:
            return CENTER_X, CENTER_X
        num = 7.0 / float(self.max_level) * float(layer)
        num2 = 6.0 / float(self.max_level) * float(layer)
        return 7 - int(num), 7 + int(num2)

    def _layer_is_full(self, layer: int) -> bool:
        left, right = self._boundary_of_layer(layer)
        sel = [o for o in self._selected if o.y == layer]
        placed = [o for o in self._items if o.y == layer]
        if len(sel) == 0 or len(sel) == len(placed):
            return True
        placed_xy = {(o.x, o.y) for o in placed}
        for it in sel:
            if (not self.item.allow_selection or it.on) and left <= it.x <= right and (it.x, it.y) not in placed_xy:
                return False
        return True

    def _layer_is_balanced(self, layer: int) -> bool:
        count, left, right = self._layer_stack_count(layer)
        if count == 0:
            return False
        left = abs(7 - left)
        right = abs(7 - right)
        return abs(left - right) <= 1

    def _pre_select_stack_item(self, lights: list[LightingItem], direction: int) -> int:
        result = -1
        num = 999
        placed_xy = {(o.x, o.y) for o in self._items}
        for j, i in enumerate(lights):
            if self.item.allow_selection and not i.on:
                continue
            if direction < 0 and i.x > 7:
                break
            if (direction > 0 and i.x <= 7) or (i.x, i.y) in placed_xy:
                continue
            if direction < 0:
                if 7 - i.x < num:
                    num = 7 - i.x
                    result = j
            elif direction > 0:
                result = j
                break
        return result

    @staticmethod
    def _item_count(left: int, right: int) -> int:
        if left == 0 and right == 0:
            return 0
        return right - left + 1

    def _start_from_new_layer(self) -> int:
        """Decide in which row and toward which side the next "sand" falls (lines 244-357)."""
        max_level = self.max_level
        array = []
        for i in range(max_level + 1):
            _, left, right = self._layer_stack_count(i)
            array.append([left, right])
        num = -1
        for num2 in range(max_level, 0, -1):
            left, right = self._boundary_of_layer(num2)
            num3, num4 = array[num2]
            if self._layer_is_balanced(num2):
                if self._layer_is_full(num2) or num2 >= max_level:
                    continue
                num5, num6 = array[num2 + 1]
                if (num3 <= left or num3 - num5 <= 1) and (num4 >= right or num6 - num4 <= 1):
                    continue
            if self._item_count(num3, num4) == 0:
                if num2 < max_level and self._item_count(*array[num2 + 1]) > 1:
                    self.direction = -1
                    num = num2
                break
            if 7 - num3 > num4 - 7:
                if num4 < right:
                    self.direction = 1
                    num = num2
                    break
            elif num3 > left:
                self.direction = -1
                num = num2
                break
        if num < 0:
            for num7 in range(max_level, -1, -1):
                if not self._layer_is_full(num7):
                    count, n3, n4 = self._layer_stack_count(num7)
                    left, right = self._boundary_of_layer(num7)
                    if count == 0 or n4 >= right:
                        self.direction = -1
                    elif n3 <= left or abs(7 - n3) > abs(7 - n4):
                        self.direction = 1
                    else:
                        self.direction = -1
                    num = num7
                    break
        if num < 0:
            self.need_reset = True
        self.level = num
        color_item = self.item.color
        if color_item.is_random:
            self._color = random_color(self.rng)
        elif color_item.type == COLOR_TWO_SOLID:
            stops = color_item.stops
            self._color = stops[0].color if self.level == self.max_level else stops[1].color
        else:
            self._color = color_item.solid_color()
        return self.level

    # -- lifecycle -----------------------------------------------------------------

    def reset(self, now=None) -> None:
        super().reset(now)
        self.need_reset = False
        self._items = []
        self.dot_x = CENTER_X
        self.dot_y = 0
        self.direction = -1
        lightings = list(self.item.lightings)
        self._selected = list(self.item.selected)
        if lightings:
            self.level = max(o.y for o in lightings)
            self.max_level = self.level
            self.start_level = self._start_from_new_layer()
            self.level = self.start_level

    def run_effect(self, now: float) -> bool:
        super().run_effect(now)
        if self.time_position >= 1.0:
            if self.need_reset:
                self.reset(now)
            else:
                self._selected = list(self.item.selected)
            self.result = []
            row = sorted((l for l in self._selected if l.y == self.dot_y), key=lambda l: l.x)
            num = self._pre_select_stack_item(row, self.direction)
            if num > -1:
                li = row[num].clone(on=True)
                li.color = (self._color[0], self._color[1], self._color[2], 255)
                if self.dot_y == self.level:
                    self._items.append(li)
                    self._start_from_new_layer()
                    self.dot_y = -1
                else:
                    self.result.append(li)
            self.dot_y += 1
            self.result.extend(self._items)
        return True


# ---------------------------------------------------------------------------------
# Stacking (KeyboardStackedEffectImpl.cs)
# ---------------------------------------------------------------------------------
_STACK_COUNT = 5
_DEFAULT_STACK_COLORS = [
    (255, 0, 0),
    (255, 0, 255),
    (0, 255, 0),
    (255, 255, 0),
    (0, 0, 255),
]


class StackingImpl(EffectImpl):
    """Five column blocks "stack" one by one, sliding from the edge to their position."""

    def __init__(self, item: EffectItem, rng) -> None:
        super().__init__(item, rng)
        self._color_cycle_count = 0
        self._stacking_items: list[list[LightingItem]] = [[] for _ in range(_STACK_COUNT)]
        self._inited = False
        self._current_index = 0
        self._reverse = False
        self._round_ms: float | None = None
        self._clock_ms: float | None = None  # live time reached while making keyboard frames

    def reset(self, now: float | None = None) -> None:
        super().reset(now)
        self._clock_ms = None

    def whole_cycle_ms(self) -> float:
        """One round, measured on the live animation: the blocks stack, then unstack.

        Each block takes its own time (the closer its place, the shorter its slide), so the
        round is not a whole number of ``speed`` periods.
        """
        if self._round_ms is None:
            probe = StackingImpl(self.item, self.rng)
            probe.reset(0.0)
            t = 0.0
            probe._live_step(t)
            # A slide never takes longer than one period, so this bounds the search.
            limit = 2 * _STACK_COUNT * (self.item.speed + MIN_INTERVAL)
            while probe._color_cycle_count == 0 and t < limit:
                t += MIN_INTERVAL
                probe._live_step(t)
            self._round_ms = t
        return self._round_ms

    def calculate_max_frames_in_cycle(self) -> None:
        if self.sync_mode and self.frames_per_second > 0:
            # On the keyboard one cycle is a whole round, the part that loops seamlessly.
            self.frames_per_cycle = max(1, math.ceil(self.whole_cycle_ms() * self.frames_per_second / 1000))
        else:
            super().calculate_max_frames_in_cycle()

    def _setup_stacking_items(self, lightings: list[LightingItem]) -> None:
        # Each key goes to a block (0..4) according to its column (SetupStackingItems).
        max_column = max(o.x for o in lightings)
        width = max(1, max_column // _STACK_COUNT)
        for o in lightings:
            index = min(o.x // width, _STACK_COUNT - 1)
            self._stacking_items[index].append(o)

    def _group_index(self, index: int) -> int:
        if self.item.params.get("direction", "right") == "right":
            return len(self._stacking_items) - 1 - index
        return index

    def _section_color(self, index: int) -> tuple[int, int, int]:
        num = (index + self._color_cycle_count) % _STACK_COUNT
        result = _DEFAULT_STACK_COLORS[num]
        stops = self.item.color.stops
        # C# tests "_currentIndex < Colors.Count" (not "index") and indexes Colors[num];
        # here, if there is no stop for that index, we keep the default color instead of failing.
        if self._current_index < len(stops) and num < len(stops):
            result = stops[num].color
        return result

    def _fill_still_sections(self) -> None:
        for i in range(self._current_index):
            color = self._section_color(i)
            idx = self._group_index(i)
            if idx < len(self._stacking_items):
                for o in self._stacking_items[idx]:
                    li = o.clone(on=True)
                    li.color = (color[0], color[1], color[2], 255)
                    self.result.append(li)

    def run_effect(self, now: float) -> bool:
        if self.sync_mode:
            return self._run_keyboard_frame()
        if not super().run_effect(now):
            return False
        return self._advance(now)

    def _run_keyboard_frame(self) -> bool:
        """A frame for the keyboard: the live animation at this frame's instant.

        The frame clock of the other effects restarts every ``speed`` period, which drops the
        blocks' own timing (they would appear at once). So the live clock runs here in the
        engine's 5 ms steps, as on screen, up to the time of the frame.
        """
        target = self.frame_count * 1000.0 / self.frames_per_second
        self.frame_count += 1
        ok = True
        if self._clock_ms is None:
            self._clock_ms = 0.0
            ok = self._live_step(0.0)
        while self._clock_ms + MIN_INTERVAL <= target:
            self._clock_ms += MIN_INTERVAL
            ok = self._live_step(self._clock_ms)
        return ok

    def _live_step(self, now: float) -> bool:
        self.now = now
        self._run_live_clock(now)
        return self._advance(now)

    def _advance(self, now: float) -> bool:
        """The stacking state machine, after the clock has set ``time_position``."""
        num = 1
        lightings = list(self.item.lightings)
        if not lightings:
            return False
        max_column = max(o.x for o in lightings) + 1
        offset = int(f32(f32(max_column) * self.time_position))
        right = self.item.params.get("direction", "right") == "right"
        if not self._inited:
            # Important: "offset" was already computed with the old TimePosition (same as C#).
            self.time_position = 0.0
            self.timing = now
            self._inited = True
            self._setup_stacking_items(lightings)
            self._current_index = 0
        self.result = []
        if self._reverse:
            num = -1
        group = self._stacking_items[self._group_index(self._current_index)]
        if not group:
            return False
        max_group_x = max(o.x for o in group)
        min_group_x = min(o.x for o in group)
        color = self._section_color(self._current_index)
        rgba = (color[0], color[1], color[2], 255)
        if right:
            x1 = min_group_x - offset if self._reverse else offset - 1 - max_group_x + min_group_x
        elif self._reverse:
            x1 = min_group_x + offset
        else:
            x1 = max_column - offset
        x2 = x1 + (max_group_x - min_group_x)
        for o in lightings:
            if x1 <= o.x <= x2:
                li = o.clone(on=True)
                li.color = rgba
                self.result.append(li)
        self._fill_still_sections()
        done = (offset == max_column or offset > max_group_x) if right else (max_column - offset == min_group_x)
        if done:
            self._current_index += num
            if self._current_index < 0 or self._current_index >= len(self._stacking_items):
                self._reverse = not self._reverse
                self._current_index -= num
                if not self._reverse:
                    self._color_cycle_count += 1
            self.timing = now
            self.time_position = 0.0
        return True


# ---------------------------------------------------------------------------------
# Playback (KeyboardPlaybackEffectImpl.cs)
# ---------------------------------------------------------------------------------
class PlaybackImpl(EffectImpl):
    """Play recorded frames in a loop; each frame lasts ``frame_interval`` ms.

    C# does ``item.Speed = item.FrameInterval`` in the constructor: the effect "speed" becomes
    the interval between frames (hence FramesPerCycle in Sync is ~1).
    """

    def __init__(self, item: EffectItem, rng) -> None:
        super().__init__(item, rng)
        item.speed = int(item.params.get("frame_interval", item.speed))
        self._step = 0
        self.frames: list[list[LightingItem]] = frames_to_items(item.params.get("frames") or [], item.lightings)

    def run_effect(self, now: float) -> bool:
        if not super().run_effect(now):
            return False
        if self.time_position >= 1.0:
            if not self.frames:
                self.result = []  # C# would throw IndexOutOfRange (missing frame)
                return True
            self.result = list(self.frames[self._step])
            self._step += 1
            if self._step >= len(self.frames):
                self._step = 0
        return True


def grid_to_items(grid: list, lightings: list[LightingItem]) -> list[LightingItem]:
    """Convert a ``grid[row][column]`` grid into items (one color per layout key)."""
    items: list[LightingItem] = []
    for key in lightings:
        try:
            color = grid[key.y][key.x]
        except (IndexError, TypeError):
            continue
        li = LightingItem(key.x, key.y, (int(color[0]), int(color[1]), int(color[2]), 255), True)
        items.append(li)
    return items


def frames_to_items(frames: list, lightings: list[LightingItem]) -> list[list[LightingItem]]:
    return [grid_to_items(g, lightings) for g in frames]


# ---------------------------------------------------------------------------------
# Matrix (MatrixEffectBase.cs): the grid comes from outside (ScreenMirror/VideoCapture etc.)
# ---------------------------------------------------------------------------------
class MatrixImpl(EffectImpl):
    def __init__(self, item: EffectItem, rng) -> None:
        super().__init__(item, rng)
        self.grid: list[list[Any]] | None = None

    def calculate_max_frames_in_cycle(self) -> None:
        # MatrixEffectBase.CalculateMaxFramesInCycle: GetTotalFrames() (>= 1 to avoid division by 0)
        self.frames_per_cycle = max(1, int(self.item.params.get("total_frames", 1)))

    def set_grid(self, grid: list[list[Any]]) -> None:
        self.grid = grid

    def run_effect(self, now: float) -> bool:
        # Does not call the base clock (MatrixEffectBase.RunEffect, lines 328-346).
        self.now = now
        self.result = []
        if self.grid is None:
            return True
        allow = self.item.allow_selection
        for it in self.item.selected:
            if not allow or it.on:
                try:
                    color = self.grid[it.y][it.x]
                except (IndexError, TypeError):
                    continue  # in C# this would be IndexOutOfRange; here the key is left without color
                li = it.clone(on=True)
                li.color = (int(color[0]), int(color[1]), int(color[2]), 255)
                self.result.append(li)
        return True
