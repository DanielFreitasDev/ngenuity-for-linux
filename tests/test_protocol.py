import unittest

from ngenuity_for_linux import model
from ngenuity_for_linux import protocol as p
from ngenuity_for_linux.device import AlloyOrigins, CommandRejected
from ngenuity_for_linux.layout import frame_from_keys, load_layout
from ngenuity_for_linux.transport import DeviceNotFound, TransportError


class FakeChannel:
    """Records the packets and answers like the real keyboard (echo [04 cmd 00 01])."""

    def __init__(self, reject: int | None = None):
        self.sent: list[bytes] = []
        self.reject = reject
        self.responses: list[bytes] = []

    def set_feature(self, payload: bytes) -> None:
        assert len(payload) == 64
        self.sent.append(payload)

    def get_feature(self) -> bytes:
        if self.responses:
            return self.responses.pop(0)
        last = self.sent[-1]
        ok = 0 if last[1] == self.reject else 1
        return bytes([4, last[1], 0, ok]) + bytes(60)


class ProtocolTest(unittest.TestCase):
    def test_command_layout(self):
        self.assertEqual(p.command(0xE0)[:3], bytes([4, 0xE0, 0]))
        self.assertEqual(p.command(0x05, ack=True)[8], 1)
        self.assertEqual(p.command(0x21, param=10)[8], 10)

    def test_slots(self):
        self.assertEqual(p.Cmd.get_profile(3), p.Cmd.GET_CURRENT_PROFILE)  # 0x56
        self.assertEqual(p.Cmd.set_profile(3), p.Cmd.SET_CURRENT_PROFILE)  # 0x57
        self.assertEqual(p.Cmd.sync_frames(2), 0x73)
        with self.assertRaises(ValueError):
            p.Cmd.sync_frames(3)

    def test_direct_frame(self):
        packets = p.direct_frame([(1, 2, 3)] * p.LED_SLOTS)
        self.assertEqual(len(packets), 10)
        self.assertEqual(packets[0][:9], bytes([4, 0xF2, 0, 0, 0, 0, 0, 0, 9]))
        self.assertEqual(packets[1][:8], bytes([0x81, 1, 2, 3, 0x81, 1, 2, 3]))

    def test_profile_roundtrip_matches_device_dump(self):
        # Block read from the real keyboard (current profile): id 1, brightness 255, AA 55 at the end.
        raw = bytes([1] + [0] * 11 + [0xFF] + [0] * 49 + [0xAA, 0x55])[:62] + p.TAIL_MAGIC
        settings = p.ProfileSettings.from_bytes(raw)
        self.assertEqual((settings.profile_id, settings.brightness), (1, 100))
        self.assertEqual(settings.to_bytes(), raw)
        flags = p.ProfileSettings(0, disable_alt_tab=True, disable_ctrl_esc=True).to_bytes()[8]
        self.assertEqual(flags, 0b1001)

    def test_device_info_dump(self):
        raw = bytes.fromhex("40 00 00 00 00 30 00 00 f0 03 00 00 91 05 00 00 00 21 21 00 00 00 00 00 07")
        info = p.parse_device_info(raw + bytes(64 - len(raw)))
        self.assertEqual((info["vendor_id"], info["product_id"]), (0x03F0, 0x0591))
        self.assertEqual(info["firmware"], "21.21")
        self.assertEqual(info["country_code"], 7)
        self.assertEqual(p.layout_for_country(7), 106)

    def test_assignment_codes(self):
        self.assertEqual(p.assignment_code({"type": "keyboard", "key": 224}, []), bytes([2, 1, 0, 0]))
        self.assertEqual(p.assignment_code({"type": "keyboard", "key": 4}, []), bytes([2, 0, 4, 0]))
        self.assertEqual(p.assignment_code({"type": "mouse", "function": "scroll_down"}, []), bytes([1, 3, 255, 0]))
        self.assertEqual(p.assignment_code({"type": "multimedia", "function": "web_browser"}, []), bytes([3, 35, 2, 0]))
        self.assertEqual(p.assignment_code({"type": "multimedia", "function": "mute_mic"}, []), bytes([5, 0, 0, 0]))
        self.assertEqual(p.assignment_code({"type": "shortcut", "function": "task_manager"}, []), bytes([2, 3, 41, 0]))
        macros = [{"id": "a"}, {"id": "b", "play_mode": "hold_repeat"}]
        self.assertEqual(p.assignment_code({"type": "macro", "macro_id": "b"}, macros), bytes([6, 1, 3, 0]))
        self.assertEqual(p.assignment_code({"type": "macro", "macro_id": "zz"}, macros), p.ASSIGN_DEFAULT)
        self.assertEqual(p.assignment_code({"type": "disabled"}, []), bytes([5, 0, 0, 0]))

    def test_macro_blob(self):
        macro = {
            "events": [
                {"kind": "key", "key": 4, "down": True, "delay_ms": 30},
                {"kind": "key", "key": 4, "down": False, "delay_ms": 999},
            ]
        }
        blob = p.macro_blob([macro])
        self.assertEqual(blob[:4], (400).to_bytes(4, "little"))
        self.assertEqual(blob[400:408], bytes([2, 0, 0, 0, 0, 0, 0, 0]))
        self.assertEqual(blob[408:412], bytes([30, 0, 4, 0xB0]))
        self.assertEqual(blob[412:416], bytes([0, 0, 4, 0x30]))  # last step: delay 0
        wheel = p.macro_event_bytes({"kind": "wheel", "direction": "down"}, 0)
        self.assertEqual(wheel, bytes([0, 0, 0xFF, 0xA0]))
        self.assertEqual(len(p.macro_packets(blob)), 7)

    def test_notifications(self):
        self.assertEqual(p.parse_notification(bytes([5, 0xAC, 0xAC, 0xAC, 0xAC])), {"type": "ack"})
        self.assertEqual(p.parse_notification(bytes([5, 4, 164, 1])), {"type": "key", "key": 255, "pressed": True})
        self.assertEqual(p.parse_notification(bytes([5, 7, 0, 1])), {"type": "game_mode", "enabled": True})
        self.assertEqual(p.parse_notification(bytes([5, 8, 255, 0]))["percent"], 100)
        self.assertIsNone(p.parse_notification(bytes([1, 0, 0, 0])))


class LayoutTest(unittest.TestCase):
    def test_layouts_have_unique_leds_and_matrix_positions(self):
        for layout in (104, 105, 106, 108):
            keys = load_layout(layout)
            self.assertEqual(len({k["led"] for k in keys}), len(keys))
            self.assertEqual(len({k["matrix"] for k in keys}), len(keys))
            self.assertTrue(all(k["led"] < p.LED_SLOTS for k in keys))

    def test_led_order_matches_known_positions(self):
        # Physical order confirmed on the keyboard: Esc=0, `=1, F1=12.
        frame = frame_from_keys(106, {41: (9, 9, 9), 53: (8, 8, 8), 58: (7, 7, 7)})
        self.assertEqual(frame[0], (9, 9, 9))
        self.assertEqual(frame[1], (8, 8, 8))
        self.assertEqual(frame[12], (7, 7, 7))

    def test_abnt2_backslash_uses_its_own_led(self):
        # Found with a color-coded scan of all 144 slots on an ABNT2 keyboard (firmware 21.21):
        # the key left of Z lights at slot 70. NGENUITY's table points at slot 6, an empty gap
        # between Esc and F1, so the key stayed dark.
        frame = frame_from_keys(106, {100: (5, 5, 5)})
        self.assertEqual(frame[70], (5, 5, 5))
        self.assertEqual(frame[6], (0, 0, 0))


class DeviceSequenceTest(unittest.TestCase):
    def setUp(self):
        self.channel = FakeChannel()
        self.device = AlloyOrigins(self.channel, sleep=lambda _s: None)

    def cmds(self):
        return [pkt[1] for pkt in self.channel.sent if pkt[0] == 4]

    def test_show_frame(self):
        self.device.show_frame([(0, 0, 0)] * p.LED_SLOTS)
        self.assertEqual(len(self.channel.sent), 10)

    def test_write_profile_sequence(self):
        self.device.write_profile(1, p.ProfileSettings(1, brightness=50))
        self.assertEqual(self.cmds(), [0x37, 0x02])
        self.assertEqual(self.channel.sent[1][12], 127)
        self.assertEqual(self.channel.sent[1][62:], p.TAIL_MAGIC)

    def test_write_key_matrix_sequence(self):
        self.device.write_key_matrix(0, [p.ASSIGN_DEFAULT] * p.LED_SLOTS)
        sent = self.channel.sent
        self.assertEqual(sent[0][1], 0xE0)  # keep-alive
        self.assertEqual(sent[1][:2], bytes([4, 0x21]))
        self.assertEqual(sent[1][8], 10)
        self.assertEqual(len(sent), 1 + 1 + 10 + 1)  # + 9 data + final AA55 + commit
        self.assertEqual(sent[11][62:], p.TAIL_MAGIC)
        self.assertEqual(sent[-1][1], 0x02)

    def test_write_lighting_sequence(self):
        progress = []
        frames = [[(10, 20, 30)] * p.LED_SLOTS] * 3
        trigger = {"effect": "explosion", "speed_byte": 128, "colors": [(1, 2, 3), (4, 5, 6)], "random": True}
        self.device.write_lighting(2, frames, trigger, progress=progress.append)
        sent = self.channel.sent
        self.assertEqual(sent[0][:2], bytes([4, 0x73]))
        self.assertEqual(int.from_bytes(sent[0][8:10], "little"), 27)
        self.assertEqual(sent[1][:4], bytes([0x80, 10, 20, 30]))
        after_frames = sent[1 + 27 :]
        self.assertEqual(after_frames[0][1], 0x02)
        self.assertEqual(after_frames[1][:2], bytes([4, 0x43]))
        self.assertEqual(after_frames[2][0], 8)
        self.assertEqual(after_frames[2][59], 34)  # 1000/20 - 16
        self.assertEqual(after_frames[2][61], 3)
        self.assertEqual(after_frames[3][:8], bytes([5, 1, 2, 3, 0, 4, 5, 6]))
        self.assertEqual(after_frames[3][57], 1)
        self.assertEqual(after_frames[3][59], 128)
        self.assertEqual(after_frames[4][1], 0x02)
        self.assertEqual(after_frames[5][1], 0xF0)
        self.assertEqual(progress[-1], 1.0)

    def test_frame_interval_fits_its_byte(self):
        self.assertEqual(p.frame_interval_ms(20), 34)
        self.assertEqual(p.frame_interval_ms(12), 67)
        self.assertEqual(p.frame_interval_ms(3), 255)  # 317 would wrap around to 61

    def test_write_lighting_sends_the_frame_interval_of_its_rate(self):
        self.device.write_lighting(1, [[(0, 0, 0)] * p.LED_SLOTS] * 2, None, fps=12)
        timing = next(pkt for pkt in self.channel.sent if pkt[0] == 8)
        self.assertEqual(timing[59], 67)  # 1000/12 - 16
        self.assertEqual(timing[61], 2)

    def test_write_macros_sequence(self):
        macros = [model.validate_macro({"name": "x", "events": [{"kind": "key", "key": 4, "down": True}]})]
        self.device.write_macros(1, macros)
        self.assertEqual(self.cmds()[:3], [0x18, 0xE0, 0x35])
        self.assertEqual(self.cmds()[-2:], [0x02, 0x19])

    def test_rejected_command_raises(self):
        device = AlloyOrigins(FakeChannel(reject=0x37), sleep=lambda _s: None)
        with self.assertRaises(CommandRejected):
            device.write_profile(1, p.ProfileSettings(1))


class LocalizedErrorsTest(unittest.TestCase):
    def test_permission_denied_message(self):
        error = TransportError("errors.permissionDenied", path="/dev/hidraw9")
        self.assertIn("/dev/hidraw9", str(error))
        self.assertIn("ngenuity-for-linux install-udev-rules", str(error))
        self.assertIn("/dev/hidraw9", error.localized("pt-BR"))
        self.assertNotEqual(error.localized("pt-BR"), str(error))

    def test_device_errors_have_catalog_text(self):
        self.assertNotEqual(str(DeviceNotFound("errors.keyboardNotFound")), "errors.keyboardNotFound")
        error = CommandRejected("errors.commandRejected", command="0x37", echo="04 37 00 00")
        self.assertIn("0x37", str(error))
        self.assertNotEqual(error.localized("pt-BR"), str(error))


def _reject_effect(config):
    raise ValueError(f"unknown type: {config.get('type')}")


class ModelTest(unittest.TestCase):
    def test_validate_rejects_bad_data(self):
        with self.assertRaises(model.InvalidData):
            model.validate_assignment({"type": "mouse", "function": "nope"})
        with self.assertRaises(model.InvalidData):
            model.validate_preset({"effects": [{"type": "unknown"}]}, _reject_effect)
        with self.assertRaises(model.InvalidData):
            model.validate_preset({"assignments": {"999": {"type": "disabled"}}}, _reject_effect)

    def test_key_matrix_uses_matrix_position(self):
        preset = model.validate_preset({"assignments": {"57": {"type": "keyboard", "key": 224}}}, _reject_effect)
        keys = load_layout(106)
        caps = next(k for k in keys if k["keyCode"] == 57)
        entries = model.key_matrix(preset, keys, [])
        self.assertEqual(entries[caps["matrix"]], bytes([2, 1, 0, 0]))
        self.assertEqual(sum(1 for e in entries if e != p.ASSIGN_DEFAULT), 1)

    def test_used_macros_order(self):
        preset = model.validate_preset(
            {
                "macros": [{"id": "m1", "events": []}, {"id": "m2", "events": []}],
                "assignments": {"4": {"type": "macro", "macro_id": "m2"}, "5": {"type": "macro", "macro_id": "m2"}},
            },
            _reject_effect,
        )
        self.assertEqual([m["id"] for m in model.used_macros(preset)], ["m2"])


if __name__ == "__main__":
    unittest.main()
