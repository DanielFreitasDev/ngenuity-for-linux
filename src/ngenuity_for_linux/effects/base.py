"""Effect base: effect item, lit key and algorithm base class.

Ports of:
- NGenuity2.Common/LightingItem.cs        -> LightingItem
- NGenuity2.Effects/EffectItemBase.cs     -> EffectItem
- NGenuity2.Effects/EffectImplBase.cs     -> EffectImpl
- NGenuity2.Effects/TriggerEffectImplBase.cs + TriggerState.cs -> TriggerEffectImpl

Time is never read from the clock: ``now`` (in milliseconds) is always passed as a parameter,
in place of the C# ``DateTime.Now``.
"""

from __future__ import annotations

import math
import random
from typing import Any

from .colors import Rgba, f32

MIN_INTERVAL = 5  # EffectImplBase.MIN_INTERVAL: engine loop step (Thread.Sleep(5)).

# TriggerState.cs
TRIGGER_NONE = 0
TRIGGER_TRIGGERING = 1
TRIGGER_TRIGGERED = 2


class LightingItem:
    """A key (x = column, y = row) with an RGBA color. See LightingItem.cs."""

    __slots__ = ("color", "from_color", "on", "step", "timestamp", "to_color", "x", "y")

    def __init__(self, x: int, y: int, color: Rgba = (0, 0, 0, 0), on: bool = True) -> None:
        self.x = x
        self.y = y
        self.color: Rgba = color
        self.on = on
        self.step = 0
        self.from_color: Rgba = (0, 0, 0, 0)
        self.to_color: Rgba = (0, 0, 0, 0)
        self.timestamp = 0.0
        # The compositing "subitems" live in the engine's local list (not here).

    def clone(self, on: bool | None = None) -> LightingItem:
        item = LightingItem(self.x, self.y, self.color, self.on if on is None else on)
        item.step = self.step
        item.from_color = self.from_color
        item.to_color = self.to_color
        item.timestamp = self.timestamp
        return item


class EffectItem:
    """Already "resolved" configuration of an effect (equivalent to EffectItemBase/KeyboardEffect).

    ``lightings``: every key of the layout (EffectItemBase._lightings, ``On = true``).
    ``selected``: one entry per layout key (EffectItemBase._selectedLightings); with
    ``allow_selection`` true only those with ``on = True`` take part.
    """

    def __init__(self) -> None:
        self.id = ""
        self.type = ""
        self.enabled = True
        self.speed = 1000
        self.min_interval = 500
        self.max_interval = 3000
        self.default_interval = 1000
        self.opacity = 100
        self.color: Any = None  # ColorItem
        self.allow_selection = False
        self.lightings: list[LightingItem] = []
        self.selected: list[LightingItem] = []
        self.params: dict[str, Any] = {}

    def clone(self) -> EffectItem:
        """Equivalent to the Clone() of triggered effects (copies the key lists).

        In C# the ColorItem is shared by reference; since no effect changes it
        (the Impl classes work on a copy), sharing it here is safe too.
        """
        other = EffectItem()
        other.__dict__.update(self.__dict__)
        other.lightings = [i.clone() for i in self.lightings]
        other.selected = [i.clone() for i in self.selected]
        other.params = dict(self.params)
        return other


class EffectImpl:
    """EffectImplBase: effect clock (live mode and Sync mode) and result list."""

    # Effects whose result depends only on TimePosition (no state machine in
    # RunEffect) may skip the engine's intermediate 5 ms steps.
    stateless_between_ticks = False

    def __init__(self, item: EffectItem, rng: random.Random) -> None:
        self.item = item
        self.rng = rng
        self.source_id = item.id
        self.result: list[LightingItem] = []
        # Timing == 0 in C# (never set): the first RunEffect sees "infinite" time and
        # pins TimePosition = 1. Here: None.
        self.timing: float | None = None
        self._timing_at_first_run = False
        self.time_position = 0.0
        self.frames_per_speed = 0
        self.frames_per_second = 0
        self.frame_count = 0
        self.cycle_count = 1
        self._frames_per_cycle = 0
        self.refer_frames_per_cycle = 0.0
        self._sync_mode = False
        self.now = 0.0
        # Start time (ms) of the triggered effect; the engine does not run it before this.
        self.start_time = 0.0

    # -- properties equivalent to the C# ones -----------------------------------------

    @property
    def sync_mode(self) -> bool:
        return self._sync_mode

    @sync_mode.setter
    def sync_mode(self, value: bool) -> None:
        self._sync_mode = value
        if value:
            self.calculate_max_frames_in_cycle()

    @property
    def frames_per_cycle(self) -> int:
        return self._frames_per_cycle

    @frames_per_cycle.setter
    def frames_per_cycle(self, value: int) -> None:
        # The C# setter also sets ReferFramesPerCycle (EffectImplBase.cs, lines 47-58).
        self._frames_per_cycle = value
        self.refer_frames_per_cycle = f32(value)

    def calculate_max_frames_in_cycle(self) -> None:
        # float num = Item.Speed / 1000f; FramesPerCycle = (int)((float)fps * num)
        num = f32(f32(self.item.speed) / f32(1000.0))
        self.frames_per_cycle = int(f32(f32(self.frames_per_second) * num))

    def reset(self, now: float | None = None) -> None:
        """EffectImplBase.Reset(). Without ``now``, Timing becomes the instant of the first run."""
        if now is None:
            self.timing = None
            self._timing_at_first_run = True
        else:
            self.timing = now
            self._timing_at_first_run = False
        self.frame_count = 0
        self.frames_per_cycle = 0
        self.cycle_count = 1
        self.calculate_max_frames_in_cycle()

    def clone(self) -> EffectImpl:
        raise NotImplementedError

    def whole_cycle_ms(self) -> float | None:
        """Duration (ms) of an animation that the keyboard must store whole, or None.

        Most effects repeat every ``speed`` ms, and one cycle is enough to loop them. An effect
        whose full sequence spans several cycles returns its length, so that the frames written
        to the keyboard cover all of it (at a lower frame rate if needed).
        """
        return None

    def preferred_sync_fps(self) -> int | None:
        """Frame rate at which the keyboard frames follow the effect's own steps, or None.

        An effect that moves in steps of its own (Falling Blocks) asks for one frame per step, so
        that every step lasts the same on the keyboard.
        """
        return None

    # -- clock ----------------------------------------------------------------------

    def run_effect(self, now: float) -> bool:
        """EffectImplBase.RunEffect (lines 79-129): updates ``time_position``."""
        self.now = now
        if self._timing_at_first_run:
            self.timing = now
            self._timing_at_first_run = False
        if self._sync_mode and self._frames_per_cycle > 0:
            return self._run_sync_clock()
        return self._run_live_clock(now)

    def _run_sync_clock(self) -> bool:
        fpc = self._frames_per_cycle
        if fpc == 1:
            self.time_position = 1.0
            return True
        # int num = (int)((float)FrameCount % ReferFramesPerCycle)  (float remainder)
        num = int(math.fmod(float(self.frame_count), self.refer_frames_per_cycle))
        self.time_position = f32(num / f32(fpc - 1))
        if self.time_position > 1.0:
            self.time_position = 1.0
            if self.frame_count < fpc * self.cycle_count:
                if self.frame_count + 1 == fpc * self.cycle_count:
                    self.time_position = f32(0.999)
                else:
                    num = int(math.fmod(float(self.frame_count - 1), self.refer_frames_per_cycle))
                    if f32(num / f32(fpc - 1)) >= 1.0:
                        self.time_position = 0.0
        self.frame_count += 1
        return True

    def _live_elapsed(self, now: float) -> float:
        if self.timing is None:
            return math.inf
        # (Ticks - Timing) / 10000 is integer division: truncates to whole ms.
        return float(max(0, int(now - self.timing)))

    def _run_live_clock(self, now: float) -> bool:
        speed = self.item.speed
        self.frames_per_speed = speed // MIN_INTERVAL
        elapsed = self._live_elapsed(now)
        if elapsed > speed:
            elapsed = float(speed)
        if speed <= 0:
            self.time_position = 1.0
        else:
            self.time_position = f32(f32(elapsed) / f32(speed))
        if self.time_position >= 1.0:
            self.time_position = 1.0
            self.timing = now
        return True


class TriggerEffectImpl(EffectImpl):
    """TriggerEffectImplBase: effect cloned and triggered by a key."""

    def __init__(self, item: EffectItem, rng: random.Random) -> None:
        super().__init__(item, rng)
        self.trigger_state = TRIGGER_NONE
        self.trigger_x = -1
        self.trigger_y = -1

    def run_effect(self, now: float) -> bool:
        if self.sync_mode:
            return super().run_effect(now)
        if self.trigger_state != TRIGGER_TRIGGERING or self.trigger_x < 0 or self.trigger_y < 0:
            return False
        if self.timing is None:
            self.timing = now
        return super().run_effect(now)

    def clone(self) -> TriggerEffectImpl:
        """Clone the template for a new key (each Impl has its own Clone() in C#)."""
        other = type(self)(self.item.clone(), self.rng)
        return other
