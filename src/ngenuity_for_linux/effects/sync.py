"""Generation of the frames written to the keyboard (port of EffectEngine.Sync, EffectEngine.cs 236-337).

In NGENUITY, "Sync" runs each effect for ``num2`` frames (at most ``MaxSyncFrameCount``)
and writes those frames to the keyboard memory, which loops them.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .base import EffectImpl
from .colors import f32


def _prepare(effect: EffectImpl, fps: int) -> None:
    effect.frames_per_second = fps
    effect.sync_mode = True  # the setter calls CalculateMaxFramesInCycle()
    effect.reset(0.0)
    # C# would divide by zero if FramesPerCycle * CycleCount were 0 (effect too fast
    # for the chosen fps); here the minimum is 1 frame per cycle.
    if effect.frames_per_cycle < 1:
        effect.frames_per_cycle = 1


def _total(effect: EffectImpl) -> int:
    return effect.frames_per_cycle * effect.cycle_count


def run_sync(
    effects: Sequence[EffectImpl],
    fps: int,
    max_frames: int,
    compose: Callable[[Sequence[EffectImpl]], dict],
) -> tuple[list[dict], int]:
    """Return ``(frames, total_sync_time_ms)``.

    ``effects`` in the same order as the layers (index 0 = top). The Impl objects must be new
    (C# recreates them in GenerateSyncFrames).
    """
    num = 999
    for e in effects:
        _prepare(e, fps)
    num2 = max(_total(e) for e in effects)
    if num2 > max_frames:
        num2 = max_frames
    total_sync_time = max(e.item.speed * e.cycle_count for e in effects)
    flag = True
    for e in effects:
        num3 = f32(f32(num2) / f32(_total(e)))
        if num3 < 2.0 and num3 > 1.2:
            # "Almost" compatible cycles: recompute so that each fits a whole number of
            # times in the total frame count.
            flag = False
            break
    if not flag:
        total_sync_time = 0
        for e in effects:
            _prepare(e, fps)
            if max_frames // _total(e) < num:
                num = max_frames // _total(e)
                num2 = num * _total(e) if num != 0 else max_frames
    for e in effects:
        num = num2 // _total(e)
        if num == 0:
            e.frames_per_cycle = num2 // e.cycle_count
            e.refer_frames_per_cycle = f32(f32(num2) / f32(e.cycle_count))
        else:
            e.frames_per_cycle = num2 // num // e.cycle_count
            e.refer_frames_per_cycle = f32(f32(num2) / f32(num * e.cycle_count))
    frames: list[dict] = []
    for _ in range(num2):
        for e in effects:
            e.run_effect(0.0)
        frames.append(compose(effects))
    return frames, total_sync_time
