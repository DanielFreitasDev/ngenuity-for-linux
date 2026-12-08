"""The service without a keyboard (demo mode)."""

import tempfile
import unittest
from pathlib import Path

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
