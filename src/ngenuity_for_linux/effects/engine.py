"""Effects engine (port of NGenuity2.Effects/EffectEngine.cs).

In NGENUITY the engine runs in a continuous loop (``CompositeEffects``): every ~5 ms
(``Thread.Sleep(5)``) it calls ``RunEffect`` on each effect, composites the layers and sends
the frame to the keyboard. Here ``render(now_ms)`` reproduces that loop: it advances the clock
in 5 ms steps since the last call (effects with a state machine depend on those steps,
e.g. Implosion, which advances one step per call) and composites the last step.
"""

from __future__ import annotations

import math
import random

from .base import (
    TRIGGER_NONE,
    TRIGGER_TRIGGERED,
    TRIGGER_TRIGGERING,
    EffectImpl,
    TriggerEffectImpl,
)
from .blocks import FallingBlocksImpl
from .catalog import DEFS, create_impl, normalize_config, normalize_grid
from .colors import COLOR_SOLID, ColorItem, Rgb, f32
from .compose import composite
from .stacked import MatrixImpl
from .sync import run_sync

TICK_MS = 5  # EffectEngine.CompositeEffects: Thread.Sleep(5)
MAX_CATCHUP_MS = 1000  # after a pause longer than this, the clock "jumps" instead of simulating everything

Frame = dict[tuple[int, int], Rgb]
_ONBOARD_TYPES = ("fade", "explosion", "blaze")  # KeyboardAlloyOrigins.FlushSyncFramesToDevice


class EffectEngine:
    """Effect layers of a keyboard.

    **Layer order:** ``configs[0]`` is the TOP layer (the one shown on top), as in
    NGENUITY's ``Preset.Keyboard.Effects``, where ``ApplyEffects`` calls ``AddEffect`` in
    list order and compositing treats index 0 as the base (EffectEngine.cs 135-163).
    Effects triggered by a key enter above all layers.
    """

    def __init__(self, keys: list[dict], rng: random.Random | None = None) -> None:
        self.rng = rng if rng is not None else random.Random()
        seen: set[tuple[int, int]] = set()
        self.layout: list[tuple[int, int]] = []
        # Where each key physically is (Falling Blocks follows it), when the layout says so.
        self._geometry: dict[tuple[int, int], dict] = {}
        for key in keys:
            xy = (int(key["column"]), int(key["row"]))  # LightingItem.X = Column, Y = Row
            if xy not in seen:
                seen.add(xy)
                self.layout.append(xy)
                if all(name in key for name in ("x", "w", "h")):
                    self._geometry[xy] = {"x": key["x"], "w": key["w"], "h": key["h"]}
        self._configs: list[dict] = []
        self._templates: dict[str, EffectImpl] = {}
        self._active: list[EffectImpl] = []  # triggered clones first, then the layers
        self._grids: dict[str, list] = {}
        self._last_tick: float | None = None
        self._last_frame: Frame | None = None
        self.total_sync_time = 0
        self.sync_fps = 0  # frame rate of the last generate_sync_frames: the keyboard must play them at it

    # -- configuration ---------------------------------------------------------------

    def set_effects(self, configs: list[dict]) -> None:
        """Set the layers. Effects with the same ``id`` and identical configuration keep
        their animation state (cycle phase); the others are recreated."""
        normalized = [normalize_config(c) for c in configs]
        ids = [c["id"] for c in normalized]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate effect ids in set_effects")
        previous = {c["id"]: c for c in self._configs}
        templates: dict[str, EffectImpl] = {}
        for cfg in normalized:
            old = self._templates.get(cfg["id"])
            if old is not None and previous.get(cfg["id"]) == cfg:
                templates[cfg["id"]] = old
                continue
            templates[cfg["id"]] = self._create_impl(cfg)
        current = {c["id"]: c for c in normalized}
        # Already triggered clones only continue if the source effect did not change.
        kept_clones = [
            i
            for i in self._active
            if isinstance(i, TriggerEffectImpl)
            and i.trigger_state != TRIGGER_NONE
            and i.source_id in current
            and previous.get(i.source_id) == current[i.source_id]
        ]
        self._configs = normalized
        self._templates = templates
        self._active = kept_clones + [templates[c["id"]] for c in normalized if c["enabled"]]
        self._last_frame = None

    def _create_impl(self, cfg: dict) -> EffectImpl:
        impl = create_impl(cfg, self.layout, self.rng)
        if isinstance(impl, MatrixImpl) and cfg["id"] in self._grids:
            impl.set_grid(self._grids[cfg["id"]])
        if isinstance(impl, FallingBlocksImpl) and len(self._geometry) == len(self.layout):
            impl.set_geometry(self._geometry)
        return impl

    def set_matrix_frame(self, effect_id: str, grid: list[list[tuple]]) -> None:
        """Hand the ``grid[row][column]`` grid to the "matrix" effect ``effect_id``."""
        grid = normalize_grid(grid)
        self._grids[effect_id] = grid
        impl = self._templates.get(effect_id)
        if impl is not None:
            if not isinstance(impl, MatrixImpl):
                raise ValueError(f"effect {effect_id!r} is not of type 'matrix'")
            impl.set_grid(grid)

    # -- live -----------------------------------------------------------------------

    def trigger_key(self, x: int, y: int, now_ms: float) -> None:
        """EffectEngine.TriggerKey: clone each triggerable effect and put it on top."""
        clones: list[EffectImpl] = []
        for impl in self._active:
            if isinstance(impl, TriggerEffectImpl) and impl.trigger_state == TRIGGER_NONE:
                try:
                    clone = impl.clone()
                except NotImplementedError:
                    # In C# the Fireworks Clone() throws and aborts the triggering of
                    # ALL effects; here only it is skipped (deliberate decision).
                    continue
                clone.trigger_state = TRIGGER_TRIGGERING
                clone.trigger_x = int(x)
                clone.trigger_y = int(y)
                clone.start_time = now_ms
                clones.append(clone)
        self._active[0:0] = clones

    def _run_tick(self, t: float, full: bool) -> None:
        for impl in reversed(list(self._active)):  # CompositeEffects runs from last to first
            if impl.start_time > t:
                continue
            if full or not impl.stateless_between_ticks:
                impl.run_effect(t)
            else:
                EffectImpl.run_effect(impl, t)  # only advances the clock

    def _drop_finished(self) -> None:
        self._active = [
            i for i in self._active if not (isinstance(i, TriggerEffectImpl) and i.trigger_state == TRIGGER_TRIGGERED)
        ]

    def render(self, now_ms: float) -> Frame:
        """Color of each layout key at instant ``now_ms`` (ms, the caller's clock)."""
        if self._last_tick is None:
            ticks = [now_ms]
        else:
            t = self._last_tick
            if now_ms - t > MAX_CATCHUP_MS:
                t = now_ms - MAX_CATCHUP_MS
                # A trigger not yet executed cannot be "skipped": its clock
                # starts at the first step after the key press.
                pending = [
                    i.start_time
                    for i in self._active
                    if isinstance(i, TriggerEffectImpl) and i.trigger_state == TRIGGER_TRIGGERING and i.timing is None
                ]
                if pending:
                    t = max(self._last_tick, min(t, min(pending) - TICK_MS))
            ticks = []
            while t + TICK_MS <= now_ms:
                t += TICK_MS
                ticks.append(t)
            if not ticks:
                if self._last_frame is not None:
                    return dict(self._last_frame)
                ticks = [now_ms]
        for t in ticks[:-1]:
            self._run_tick(t, full=False)
            self._drop_finished()
        last = ticks[-1]
        self._run_tick(last, full=True)
        frame = composite(self._active, self.layout)
        self._drop_finished()
        self._last_tick = last
        self._last_frame = frame
        return dict(frame)

    # -- writing to the keyboard (Sync) -----------------------------------------------------

    def generate_sync_frames(self, fps: int = 20, max_frames: int = 110) -> list[Frame]:
        """Frames that NGENUITY would write to the keyboard (HyperXDevice.GenerateSyncFrames).

        Only visible effects that are NOT triggered by a key take part (lines 2965-2972: C#
        discards ``TriggerEffectImplBase`` except the "reactive" ones, which do not exist here).
        With no effect at all, it returns a single black frame (lines 3032-3047).

        An effect that moves in steps of its own asks for one frame per step (``preferred_sync_fps``),
        and an effect that must be stored whole (``whole_cycle_ms``, e.g. Stacking) lowers the frame
        rate until it fits in ``max_frames``; ``sync_fps`` tells the rate used.
        """
        impls: list[EffectImpl] = []
        for cfg in self._configs:
            if not cfg["enabled"]:
                continue
            impl = self._create_impl(cfg)
            if isinstance(impl, TriggerEffectImpl):
                continue
            impls.append(impl)
        self.sync_fps = min([fps, *(rate for impl in impls if (rate := impl.preferred_sync_fps()) is not None)])
        if not impls:
            self.total_sync_time = 50
            return [{xy: (0, 0, 0) for xy in self.layout}]
        whole = [ms for impl in impls if (ms := impl.whole_cycle_ms()) is not None]
        if whole:
            longest = max(whole)
            while self.sync_fps > 1 and math.ceil(longest * self.sync_fps / 1000) > max_frames:
                self.sync_fps -= 1
        frames, self.total_sync_time = run_sync(
            impls, self.sync_fps, max_frames, lambda effects: composite(effects, self.layout)
        )
        return frames

    def onboard_trigger(self) -> dict | None:
        """Triggered effect that the keyboard runs by itself (KeyboardAlloyOrigins.cs 598-690).

        C# uses the first fade/explosion/blaze effect in the list, WITHOUT checking whether it is visible.
        """
        for cfg in self._configs:
            if cfg["type"] not in _ONBOARD_TYPES:
                continue
            d = DEFS[cfg["type"]]
            # float num = Speed - Min; if (num < 0) num = 0; num /= (Max - Min); num *= 255f
            num = f32(float(cfg["speed"] - d.min_interval))
            span = f32(float(d.max_interval - d.min_interval))
            if num < 0.0:
                num = 0.0
            num = f32(num / span)
            num = f32(num * 255.0)
            speed_byte = max(0, min(255, int(num)))
            color = ColorItem.from_dict(cfg["color"])
            if color.type == COLOR_SOLID:
                first = second = color.solid_color()
            else:
                first, second = color.stops[0].color, color.stops[1].color
            return {
                "effect": cfg["type"],
                "speed_byte": speed_byte,
                "colors": [first, second],
                "random": color.is_random,
            }
        return None
