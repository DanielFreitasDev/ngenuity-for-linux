"""The service without a keyboard (demo mode)."""

import tempfile
import unittest
from pathlib import Path

from ngenuity_for_linux.effects import default_config
from ngenuity_for_linux.service import Service, ServiceError
from ngenuity_for_linux.storage import Storage


class DemoServiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.service = Service(Storage(Path(self.tmp.name)), demo=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_snapshot_marks_demo(self):
        device = self.service.snapshot()["device"]
        self.assertTrue(device["demo"])
        self.assertFalse(device["connected"])

    def test_activate_pc_without_keyboard_keeps_choice(self):
        second = self.service.save_preset({"name": "Outra", "effects": []})
        self.service.settings["mode"] = 1
        self.service.activate_pc(second["id"])
        self.assertEqual(self.service.settings["mode"], "pc")
        self.assertEqual(self.service.settings["pc_preset"], second["id"])
        self.assertEqual(self.service.displayed_preset()["id"], second["id"])

    def test_memory_profiles_still_need_keyboard(self):
        with self.assertRaises(ServiceError):
            self.service.activate_slot(0)


if __name__ == "__main__":
    unittest.main()


class RecordingDevice:
    """Stands in for the keyboard: keeps what a save would write to it."""

    def __init__(self):
        self.lighting = None

    def write_macros(self, slot, macros):
        pass

    def write_key_matrix(self, slot, assignments):
        pass

    def write_lighting(self, slot, frames, trigger, fps=20, progress=None):
        self.lighting = {"slot": slot, "frames": frames, "fps": fps}

    def write_profile(self, slot, settings):
        pass


class RobustnessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.service = Service(Storage(Path(self.tmp.name)), demo=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_saving_without_the_keyboard_ends_in_an_error(self):
        # The keyboard can be unplugged between the request and the job: the job must not stay "running".
        preset = self.service.state["presets"][0]
        self.service.job = {"state": "running", "slot": 2, "preset": preset["name"], "progress": 0.0}
        with self.assertLogs("ngenuity_for_linux", "ERROR"):
            self.service._sync_job(2, preset)
        self.assertEqual(self.service.job["state"], "error")
        self.assertFalse(self.service._job_running())

    def test_saving_writes_the_frame_rate_the_frames_were_made_for(self):
        device = RecordingDevice()
        self.service.device = device
        preset = self.service.save_preset({"name": "Stack", "effects": [default_config("stacking")]})
        self.service.job = {"state": "running", "slot": 1, "preset": preset["name"], "progress": 0.0}
        self.service._sync_job(1, preset)
        self.assertEqual(self.service.job["state"], "done")
        self.assertLess(device.lighting["fps"], 20)
        self.assertLessEqual(len(device.lighting["frames"]), 110)

    def test_falling_blocks_are_saved_at_one_frame_per_step(self):
        device = RecordingDevice()
        self.service.device = device
        preset = self.service.save_preset({"name": "Blocks", "effects": [default_config("blocks")]})
        self.service.job = {"state": "running", "slot": 2, "preset": preset["name"], "progress": 0.0}
        self.service._sync_job(2, preset)
        self.assertEqual(self.service.job["state"], "done")
        self.assertEqual(device.lighting["fps"], 10)  # 100 ms steps
        self.assertEqual(len(device.lighting["frames"]), 96)

    def test_a_bad_option_changes_nothing(self):
        self.assertTrue(self.service.settings["game_link_enabled"])
        with self.assertRaises(ServiceError):
            self.service.set_options({"game_link_enabled": False, "exit_slot": 9})
        self.assertTrue(self.service.settings["game_link_enabled"])

    def test_preset_and_effect_ids_get_a_safe_shape(self):
        saved = self.service.save_preset({"id": "x/../y", "name": "P", "effects": [{"type": "solid", "id": "a b"}]})
        self.assertRegex(saved["id"], r"^[0-9a-f]{32}$")
        self.assertRegex(saved["effects"][0]["id"], r"^[0-9a-zA-Z_-]{1,64}$")
        self.service.delete_preset(saved["id"])

    def test_live_step_survives_a_device_that_disappears(self):
        self.service.connected = True  # connected, but the device object is already gone
        self.service.device = None
        self.service.settings["mode"] = "pc"
        self.service._live_step(10.0, 0.0, 0.0)  # must not raise
