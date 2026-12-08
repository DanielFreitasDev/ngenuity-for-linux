# Capturing a device's USB traffic

To support another HyperX device, we need to see what NGENUITY sends to it. NGENUITY runs on
Windows, so the device is passed to a Windows virtual machine while Linux records the USB traffic
with `usbmon`.

## Before you start

- While the device is passed to the virtual machine, it does **not** work on Linux. If it is a
  keyboard, keep another keyboard (or the laptop's) connected.
- Never use NGENUITY's **firmware update** during the captures.

## 1. Prepare Linux (once)

```bash
sudo apt install tshark              # or: sudo dnf install wireshark-cli / sudo pacman -S wireshark-cli
sudo modprobe usbmon
sudo usermod -aG wireshark "$USER"   # then log out and back in
```

## 2. Create the Windows virtual machine

1. Download the Windows 11 ISO from <https://www.microsoft.com/software-download/windows11>.
2. In virt-manager (or GNOME Boxes): new machine from the ISO, 4 GB of RAM, 2 CPUs, 64 GB of disk.
3. Install Windows (activation can be skipped), then install NGENUITY from the HyperX website.

## 3. Pass the device to the virtual machine

In virt-manager, with the machine running: **Virtual Machine › Redirect USB device** (or _Add
Hardware › USB Host Device_), then pick the HyperX device. Check that NGENUITY recognizes it.

## 4. Capture, one action per file

Find the bus number (the number after `Bus`):

```bash
lsusb | grep -i hyperx        # e.g. "Bus 001 Device 009" → bus 1
```

For each action, start a capture, do **only that action** in NGENUITY, and stop with Ctrl+C:

```bash
tshark -i usbmon1 -w 01-open-ngenuity.pcapng
```

Suggested list (file → action):

| File                                  | Action in NGENUITY                             |
| ------------------------------------- | ---------------------------------------------- |
| 01-open-ngenuity                      | open the app with the device connected         |
| 02-solid-red / 03-solid-blue          | solid effect, red (FF0000), then blue (0000FF) |
| 04-brightness-50                      | change the brightness to 50 %                  |
| 05-effect-NAME                        | one file per effect                            |
| 06-single-key                         | paint only one key, in green                   |
| 07-save-profile-1 / 08-save-profile-2 | save to onboard profile 1, then 2              |
| 09-remap                              | remap one key and save                         |
| 10-macro                              | create a simple macro on a key and save        |
| 11-game-mode                          | turn Game Mode and its options on and off      |

Write down what each capture did (colors, profile, key). Pairs that change a single value (red ×
blue, profile 1 × profile 2) show exactly which byte means what. Attach the files to the issue of
the device, or describe what you found there.
