# HyperX Alloy Origins USB protocol

Learned from HyperX NGENUITY 2.39 (`NGenuity2Helper.exe`, a .NET program; classes
`KeyboardAlloyOrigins`, `CMDKBAlloyOrigins*` and `ProfileAlloyOrigins`) and checked on the keyboard
`03f0:0591`, firmware 21.21. The same code serves the Kingston version, `0951:16e5`.

The implementation lives in `src/ngenuity_for_linux/protocol.py` (packet layouts) and
`src/ngenuity_for_linux/device.py` (the sequence of each operation).

## How it was learned

1. The NGENUITY 2.39 installer is a .NET program that carries the app as an embedded resource
   (`Setup` → `Setup_2.39.0.0_x64.msix`).
2. The interface (`NGenuity2.dll`) only forwards requests to the helper process
   `Assets/Native/NGenuity2Helper.exe`, a regular .NET assembly that contains all the device code.
3. That code was read and decompiled for interoperability, without running NGENUITY.

## USB interfaces

| Interface | Use                                                                    |
| --------- | ---------------------------------------------------------------------- |
| 0         | keyboard (boot protocol)                                               |
| 1         | mouse/media + vendor collection: input report **ID 5** (notifications) |
| 2         | NKRO keyboard                                                          |
| 3         | **commands**: 64-byte _feature_ reports, report ID 0                   |

On Linux, interface 3 is reached through `/dev/hidrawN` with the `HIDIOCSFEATURE` and
`HIDIOCGFEATURE` ioctls, or, when no HID driver is bound to it, through usbfs control transfers.

Every command starts with `04 <cmd>`. With byte 8 = 1 the keyboard acknowledges with
`05 AC AC AC …` on interface 1. A GET feature then returns `04 <cmd> 00 01` (accepted). Blocks of
saved data end with `AA 55` in bytes 62–63.

## Commands

`P` = onboard profile 0, 1 or 2. Slot 3 is **PC mode** (the profile NGENUITY uses while it drives
the keyboard live): `0x26 + 16·3 = 0x56`.

| Code                   | Function                       | Sequence                                                                    |
| ---------------------- | ------------------------------ | --------------------------------------------------------------------------- |
| `02`                   | commit a write                 | —                                                                           |
| `05`                   | device information             | answer: VID 8–9, PID 12–13, firmware 17–18, layout 20, color 23, country 24 |
| `E0`                   | live-mode keep-alive           | every 500 ms                                                                |
| `F2`                   | live frame                     | byte 8 = 9; 9 packets of 16 × `81 R G B`                                    |
| `F0`                   | reload after writing lighting  | —                                                                           |
| `26+16P` / `56` / `66` | read profile P / current / PC  | answer = profile block                                                      |
| `27+16P` / `57` / `67` | write profile P / current / PC | header (ack) → block → `02`                                                 |
| `21+16P`               | key matrix (P = 0..3)          | byte 8 = 10; 9 packets of 16 × 4 bytes; `AA 55` packet; `02`                |
| `25+16P`               | macros (P = 0..3)              | `18`; keep-alive; byte 8 = number of packets; data; `02`+`AA 55`; `19`      |
| `53+16P`               | lighting frames                | bytes 8–9 = frames × 9 (LE); 9 packets of 16 × `80 R G B` per frame; `02`   |
| `23+16P`               | timing and key-press effect    | byte 8 = 2; timing block; key-press block; `02`; `F0`                       |

Writing the **current** profile (`57`) with `id = N` switches the keyboard to profile N (N = 3 is
PC mode).

### Profile block (64 bytes)

| Byte  | Content                                                         |
| ----- | --------------------------------------------------------------- |
| 0     | profile id                                                      |
| 4     | Game Mode (1 = on)                                              |
| 8     | blocked shortcuts: 1 Alt+Tab, 2 Alt+F4, 4 Shift+Tab, 8 Ctrl+Esc |
| 12    | brightness 0–255                                                |
| 62–63 | `AA 55`                                                         |

### Saved lighting

- Up to 110 frames; interval = `1000/fps − 16` ms (timing block: byte 0 = 8, byte 59 =
  interval, byte 61 = number of frames). NGENUITY always uses 20 fps, so 34 ms. NGENUITY for
  Linux lowers the rate when a whole animation does not fit in 110 frames at 20 fps (Stacking:
  12 fps, 67 ms, at its default speed), and saves Falling Blocks at one frame per step (10 fps,
  84 ms, at its default speed); the interval is one byte, so it stops at 255 ms.
- Key-press block: byte 0 = 0 none, 4 fade, 5 explosion, 6 blaze; bytes 1–3 and 5–7 = two colors;
  byte 57 = random colors; byte 59 = speed (0–255).

### Indexes

- LED: `ledY · 6 + ledX` (144 positions, some of them empty).
- Key matrix: `kmY · 6 + kmX`.
- The positions of each layout (104 ANSI, 105 ISO, 106 ABNT2, 108 JIS) are in
  `src/ngenuity_for_linux/layouts/`. Country code 7 (Brazil) uses 106, 8 uses 108 (JIS), and the
  European codes use 105 (ISO).

### Remapping (4 bytes per position)

| Byte 0 | Meaning                                 | Bytes 1–2                                                           |
| ------ | --------------------------------------- | ------------------------------------------------------------------- |
| 0      | original function                       | —                                                                   |
| 1      | mouse                                   | (1, button 1/2/4/8/16) click; (3, 1/255) wheel; (2, 1) double click |
| 2      | key                                     | (modifiers, HID usage)                                              |
| 3      | media                                   | (HID consumer usage, page 0/1/2)                                    |
| 5      | off (actions done by the PC also use 5) | —                                                                   |
| 6      | macro                                   | (index, mode: 0 once, 2 repeat, 3 while held)                       |

### Macros

A table of 100 `int32` LE offsets (400 bytes), then each macro: `int32` number of steps, 4 zero
bytes, and 4 bytes per step: `delay until the next step (LE16)`, `code`, `flags` (0x80 press,
0x10 key/button, 0x20 keyboard; the wheel is 0xA0 with code 1 or 255).

## Notifications (interface 1, report ID 5)

| Report                | Meaning                            |
| --------------------- | ---------------------------------- |
| `05 AC AC AC`         | command acknowledged               |
| `05 04 <key> <state>` | key press or release (164 = Fn)    |
| `05 07 xx <0/1>`      | Game Mode changed on the keyboard  |
| `05 08 <0–255>`       | brightness changed on the keyboard |
