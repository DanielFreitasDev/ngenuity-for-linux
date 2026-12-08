---
name: Stacking saved to a profile showed only its red block
description: Saved frames covered one speed period, and the per-cycle frame clock ignored the blocks' own timing
type: project
category: bug
date: 2026-12-08
---

Saving Stacking to an onboard profile wrote 30 frames (one 1.5 s period at 20 fps): only the
first block, red, sliding in. A whole round, five blocks stacking and unstacking, lasts 8.74 s
live at the default speed, and each block takes its own time.

**Problem/Context:** reported by the owner on the first day of v1.0.0: the effect looked right on
screen and live on the keyboard, but profile 2 showed only a red light.
**Why it matters:** the keyboard-frame generator (port of NGENUITY's Sync) assumes an effect repeats
every `speed` ms and derives `time_position` from a frame counter that restarts each period. An
effect with its own state machine and per-step resets breaks under that clock: even with more
frames, blocks 3 to 5 appeared at once.
**How to apply:** an effect whose sequence spans several periods overrides `whole_cycle_ms()`; the
engine then lowers the frame rate until the whole sequence fits in 110 frames and reports it in
`sync_fps`, and the service sends the matching interval byte. Stacking makes its keyboard frames by
running the live clock in 5 ms steps up to each frame's instant. Twilight (always) and Wave, Swipe,
Cycle and Confetti at their slowest speeds also need more than 110 frames at 20 fps; `run_sync`
squeezes them into 110 frames, so they play faster on the keyboard than on screen, as in NGENUITY.
The same mechanism could keep their speed.
**Evidence:** `tests/test_effects.py` (`test_stacking_records_a_whole_round_of_blocks`,
`test_stacking_on_the_keyboard_follows_the_screen`), `tests/test_service.py`
(`test_saving_writes_the_frame_rate_the_frames_were_made_for`). On hardware, the owner saved
Stacking to profile 2 with v1.0.1 (12 fps, 67 ms interval) and saw the whole effect (2026-12-08).
