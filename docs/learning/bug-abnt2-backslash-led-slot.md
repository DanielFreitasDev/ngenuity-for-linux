---
name: The ABNT2 \| key had the wrong LED slot
description: NGENUITY's layout table sends the ABNT2 key left of Z to LED slot 6, which has no key; the real slot is 70
type: project
category: bug
date: 2026-12-09
---

On the ABNT2 layout (106) the `\|` key (HID 100, left of Z) stayed dark in every effect. The layout,
extracted from NGENUITY, gave it `ledX 0, ledY 1` (slot 6), the gap between Esc and F1. The real
LED is `ledX 4, ledY 11` (slot 70). Typing worked, because the remapping position (`kmX/kmY`) was
right, and the onboard reactive effect lit the key, so only frames sent by the PC missed it.

**Problem/Context:** reported by the owner while trying a per-key color scheme.
**Why it matters:** the layout tables came from NGENUITY and were trusted; at least one entry is
wrong for real hardware. Layout 105 (ISO) has the same slot 6 for key 100 and was left unchanged,
because no ISO keyboard was available to check it.
**How to apply:** to find the LED of a key, send live frames that code every slot (1..144) in base 8
with seven colors plus "off", in three timed rounds after a white flash; the three colors seen on
the key give the slot. A phone video of one cycle is enough. Keep hands off the keyboard: the
onboard reactive effect lights pressed keys red.
**Evidence:** owner's ABNT2 keyboard (firmware 21.21): the key showed white, off, cyan (slot 70),
then lit blue with slot 70 in a full frame (2026-12-09). Test
`tests/test_protocol.py::LayoutTest::test_abnt2_backslash_uses_its_own_led`.
