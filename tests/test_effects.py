"""Tests of the effects engine (ngenuity_for_linux.effects), a port of HyperX NGENUITY 2.39.

Run: PYTHONPATH=src python3 -m unittest tests.test_effects -v
"""

from __future__ import annotations

import json
import random
import re
import unittest
from pathlib import Path

from ngenuity_for_linux import effects
from ngenuity_for_linux.effects import (
    EFFECT_CATALOG,
    ColorItem,
    ColorStop,
    EffectEngine,
    default_config,
    normalize_config,
)
from ngenuity_for_linux.effects.catalog import create_impl
from ngenuity_for_linux.effects.colors import blend, f32, with_alpha
from ngenuity_for_linux.effects.compose import composite
from ngenuity_for_linux.effects.engine import TICK_MS

LAYOUT_PATH = Path(__file__).resolve().parent.parent / "src" / "ngenuity_for_linux" / "layouts" / "layout106.json"
KEYS = json.loads(LAYOUT_PATH.read_text())
LAYOUT = sorted({(k["column"], k["row"]) for k in KEYS})

EXPECTED_TYPES = {
    "solid",
    "paint",
    "breathing",
    "confetti",
    "cycle",
    "wave",
    "swipe",
    "twilight",
    "sun",
    "hourglass",
    "stacking",
    "blocks",
    "playback",
    "fade",
    "explosion",
    "implosion",
    "blaze",
    "fireworks",
    "matrix",
}
TRIGGERED = {"fade", "explosion", "implosion", "blaze", "fireworks"}
BLACK = (0, 0, 0)


def make_engine(seed: int = 1) -> EffectEngine:
    return EffectEngine(KEYS, rng=random.Random(seed))


def solid_cfg(color: str, **extra) -> dict:
    cfg = default_config("solid")
    cfg["color"] = ColorItem.solid(effects.parse_color(color)).to_dict()
    cfg.update(extra)
    return cfg


def assert_valid_frame(test: unittest.TestCase, frame: dict) -> None:
    test.assertEqual(set(frame), set(LAYOUT))
    for xy, rgb in frame.items():
        test.assertEqual(len(rgb), 3, xy)
        for channel in rgb:
            test.assertIsInstance(channel, int, xy)
            test.assertTrue(0 <= channel <= 255, (xy, rgb))


def lit(frame: dict) -> int:
    return sum(1 for v in frame.values() if v != BLACK)


class CatalogTests(unittest.TestCase):
    def test_catalog_has_every_effect(self):
        self.assertEqual({e["type"] for e in EFFECT_CATALOG}, EXPECTED_TYPES)
        self.assertEqual(len(EFFECT_CATALOG), len(EXPECTED_TYPES))

    def test_catalog_entry_shape(self):
        kinds = {"int", "float", "bool", "enum", "color", "colorlist", "direction"}
        for entry in EFFECT_CATALOG:
            with self.subTest(entry["type"]):
                self.assertRegex(entry["type"], r"^[a-z]+$")
                self.assertTrue(entry["name"])
                self.assertIn(entry["family"], {"looped", "triggered", "matrix"})
                self.assertIn(entry["onboard_trigger"], {"fade", "explosion", "blaze", None})
                names = [p["name"] for p in entry["params"]]
                self.assertIn("speed", names)
                self.assertIn("opacity", names)
                self.assertEqual(len(names), len(set(names)))
                for p in entry["params"]:
                    self.assertIn(p["kind"], kinds)
                    self.assertTrue(p["label"])
                    self.assertIn("default", p)
                    if p["kind"] in ("int", "float"):
                        self.assertLessEqual(p["min"], p["default"])
                        self.assertLessEqual(p["default"], p["max"])
                    if p["kind"] in ("enum", "direction"):
                        self.assertIn(p["default"], p["options"])
                opacity = next(p for p in entry["params"] if p["name"] == "opacity")
                self.assertEqual((opacity["min"], opacity["max"], opacity["default"]), (0, 100, 100))
        json.dumps(EFFECT_CATALOG)  # must be serializable

    def test_families_and_onboard_triggers(self):
        by_type = {e["type"]: e for e in EFFECT_CATALOG}
        for t in TRIGGERED:
            self.assertEqual(by_type[t]["family"], "triggered")
        self.assertEqual(by_type["matrix"]["family"], "matrix")
        for t in EXPECTED_TYPES - TRIGGERED - {"matrix"}:
            self.assertEqual(by_type[t]["family"], "looped")
        self.assertEqual(by_type["fade"]["onboard_trigger"], "fade")
        self.assertEqual(by_type["explosion"]["onboard_trigger"], "explosion")
        self.assertEqual(by_type["blaze"]["onboard_trigger"], "blaze")
        self.assertIsNone(by_type["implosion"]["onboard_trigger"])
        self.assertIsNone(by_type["wave"]["onboard_trigger"])

    def test_defaults_come_from_csharp(self):
        by_type = {e["type"]: e for e in EFFECT_CATALOG}

        def speed(t):
            p = next(p for p in by_type[t]["params"] if p["name"] == "speed")
            return p["min"], p["default"], p["max"]

        self.assertEqual(speed("breathing"), (500, 2250, 4000))
        self.assertEqual(speed("wave"), (1000, 3000, 9000))
        self.assertEqual(speed("swipe"), (500, 2000, 3000))
        self.assertEqual(speed("twilight"), (300, 1000, 1000))
        self.assertEqual(speed("sun"), (500, 1000, 1375))
        self.assertEqual(speed("hourglass"), (100, 500, 2000))
        self.assertEqual(speed("stacking"), (1000, 1500, 2500))
        self.assertEqual(speed("fade"), (1000, 2000, 5000))
        self.assertEqual(speed("explosion"), (600, 1000, 10000))
        self.assertEqual(speed("implosion"), (5, 20, 50))
        self.assertEqual(speed("blaze"), (1000, 2000, 12000))
        self.assertEqual(speed("solid"), (100, 100, 100))


class DefaultConfigTests(unittest.TestCase):
    def test_default_config_for_every_type(self):
        for t in sorted(EXPECTED_TYPES):
            with self.subTest(t):
                cfg = default_config(t)
                json.loads(json.dumps(cfg))  # plain JSON
                for key in ("id", "type", "enabled", "keys", "opacity", "speed", "color"):
                    self.assertIn(key, cfg)
                self.assertEqual(cfg["type"], t)
                self.assertTrue(cfg["enabled"])
                self.assertIsNone(cfg["keys"])
                self.assertEqual(cfg["opacity"], 100)
                self.assertIsInstance(cfg["id"], str)
                # normalizing a default does not change it (round trip)
                self.assertEqual(normalize_config(cfg), cfg)
                # the color comes back identical through ColorItem
                self.assertEqual(ColorItem.from_dict(cfg["color"]).to_dict(), cfg["color"])

    def test_default_config_ids_are_unique_and_keys_are_kept(self):
        a = default_config("wave", keys=[(1, 2), [3, 4]])
        b = default_config("wave")
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(a["keys"], [[1, 2], [3, 4]])

    def test_unknown_type_is_rejected(self):
        with self.assertRaises(ValueError):
            default_config("rain")  # Rain has no implementation in NGENUITY
        with self.assertRaises(ValueError):
            default_config("frost")

    def test_specific_defaults(self):
        wave = default_config("wave")
        self.assertEqual(wave["speed"], 3000)
        self.assertEqual(wave["angle"], 180.0)
        self.assertEqual(wave["color"]["type"], "gradient")
        self.assertEqual(len(wave["color"]["stops"]), 10)
        self.assertAlmostEqual(wave["color"]["stops"][0]["position"], 0.05, places=6)
        self.assertEqual(wave["color"]["stops"][0]["color"], "#ff0000")
        swipe = default_config("swipe")
        self.assertEqual(swipe["direction"], "right")
        self.assertEqual(swipe["color"]["type"], "two_solid")
        self.assertEqual([s["color"] for s in swipe["color"]["stops"]], ["#ff0000", "#00ff00"])
        self.assertTrue(default_config("twilight")["color"]["random"])
        self.assertTrue(default_config("confetti")["color"]["random"])
        self.assertEqual(default_config("solid")["color"]["stops"][0]["color"], "#f20000")
        self.assertEqual(len(default_config("stacking")["color"]["stops"]), 5)

    def test_speed_is_clamped_to_catalog_limits(self):
        cfg = default_config("breathing")
        cfg["speed"] = 999999
        self.assertEqual(normalize_config(cfg)["speed"], 4000)
        cfg["speed"] = 1
        self.assertEqual(normalize_config(cfg)["speed"], 500)

    def test_invalid_color_type_is_rejected(self):
        cfg = default_config("wave")
        cfg["color"] = ColorItem.solid((1, 2, 3)).to_dict()
        with self.assertRaises(ValueError):
            normalize_config(cfg)


class ColorTests(unittest.TestCase):
    def test_color_item_roundtrip(self):
        item = ColorItem([ColorStop((255, 0, 0), 0.0), ColorStop((0, 0, 255), 1.0)], "gradient", 90.0)
        again = ColorItem.from_dict(json.loads(json.dumps(item.to_dict())))
        self.assertEqual(again.to_dict(), item.to_dict())
        self.assertEqual(item.to_dict()["stops"][0]["color"], "#ff0000")

    def test_gradient_never_random(self):
        item = ColorItem([ColorStop((1, 2, 3)), ColorStop((4, 5, 6), 1.0)], "gradient", 0.0, True)
        self.assertFalse(item.is_random)  # ColorItem.IsRandom
        self.assertFalse(item.to_dict()["random"])

    def test_invalid_color_items(self):
        with self.assertRaises(ValueError):
            ColorItem.from_dict({"type": "gradient", "stops": ["#ffffff"]})
        with self.assertRaises(ValueError):
            effects.parse_color("not-a-color")

    def test_blend_matches_csharp_formula(self):
        # base 127/255 over opaque black
        out = blend((242, 0, 0, 127), (0, 0, 0, 255))
        self.assertEqual(out, (120, 0, 0, 255))
        self.assertEqual(with_alpha((10, 20, 30), 0.5), (10, 20, 30, 127))
        self.assertEqual(with_alpha((10, 20, 30), 7.0), (10, 20, 30, 255))

    def test_f32_rounds_like_a_c_float(self):
        self.assertNotEqual(f32(0.1), 0.1)
        self.assertEqual(f32(0.5), 0.5)


class RenderTests(unittest.TestCase):
    def test_every_effect_renders_at_two_instants(self):
        for t in sorted(EXPECTED_TYPES):
            with self.subTest(t):
                eng = make_engine()
                eng.set_effects([default_config(t)])
                if t in TRIGGERED:
                    eng.trigger_key(5, 2, 10)
                for now in (0, 33, 700, 2600):
                    assert_valid_frame(self, eng.render(now))

    def test_engine_without_effects_is_black(self):
        eng = make_engine()
        frame = eng.render(0)
        assert_valid_frame(self, frame)
        self.assertEqual(lit(frame), 0)

    def test_solid_paints_every_key(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#336699")])
        frame = eng.render(0)
        self.assertEqual(set(frame.values()), {(0x33, 0x66, 0x99)})

    def test_key_selection_limits_the_effect(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000", keys=[[0, 0], [1, 1]])])
        frame = eng.render(0)
        self.assertEqual(frame[(0, 0)], (255, 0, 0))
        self.assertEqual(frame[(1, 1)], (255, 0, 0))
        self.assertEqual(lit(frame), 2)

    def test_paint_uses_per_key_colors(self):
        cfg = default_config("paint", keys=[[0, 0], [2, 0]])
        cfg["color"] = ColorItem.solid((10, 20, 30)).to_dict()
        cfg["key_colors"] = {"2,0": "#ff00ff"}
        eng = make_engine()
        eng.set_effects([cfg])
        frame = eng.render(0)
        self.assertEqual(frame[(0, 0)], (10, 20, 30))
        self.assertEqual(frame[(2, 0)], (255, 0, 255))
        self.assertEqual(lit(frame), 2)

    def test_cycle_goes_through_the_gradient(self):
        eng = make_engine()
        eng.set_effects([default_config("cycle")])
        eng.render(0)
        seen = {eng.render(now)[(0, 0)] for now in range(0, 2400, 50)}
        self.assertGreater(len(seen), 10)

    def test_wave_moves_with_time(self):
        eng = make_engine()
        eng.set_effects([default_config("wave")])
        a = eng.render(100)
        b = eng.render(1100)
        self.assertNotEqual(a, b)
        # different columns get different colors (it is a spatial gradient)
        self.assertNotEqual(a[(0, 0)], a[(10, 0)])
        # the color is the same along a column (the wave only depends on x at angle 180)
        column = [xy for xy in LAYOUT if xy[0] == 4]
        self.assertGreater(len(column), 3)
        self.assertEqual(len({a[xy] for xy in column}), 1)

    def test_swipe_right_fills_from_the_left(self):
        eng = make_engine()
        eng.set_effects([default_config("swipe")])
        frames = eng.generate_sync_frames(fps=20, max_frames=110)
        first, mid = frames[0], frames[len(frames) // 4]
        self.assertEqual(set(first.values()), {(255, 0, 0)})  # TimePosition 0: everything is color 1
        self.assertEqual(mid[(0, 0)], (0, 255, 0))
        self.assertEqual(mid[(20, 1)], (255, 0, 0))

    def test_random_effects_are_deterministic_with_the_same_seed(self):
        for t in ("confetti", "twilight", "sun"):
            with self.subTest(t):
                runs = []
                for _ in range(2):
                    eng = make_engine(seed=42)
                    eng.set_effects([{**default_config(t), "id": "x"}])
                    runs.append([eng.render(now) for now in (0, 500, 1200, 2500)])
                self.assertEqual(runs[0], runs[1])

    def test_no_module_reads_the_clock(self):
        package = Path(effects.__file__).parent
        pattern = re.compile(r"time\.time|time\.monotonic|perf_counter|datetime|time\.sleep")
        for path in package.glob("*.py"):
            code = "\n".join(line for line in path.read_text().splitlines() if not line.lstrip().startswith("#"))
            self.assertIsNone(pattern.search(code), path.name)


class CompositionTests(unittest.TestCase):
    def test_first_config_is_the_top_layer(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000", id="top"), solid_cfg("#0000ff", id="bottom")])
        self.assertEqual(eng.render(0)[(3, 3)], (255, 0, 0))
        eng.set_effects([solid_cfg("#0000ff", id="bottom"), solid_cfg("#ff0000", id="top")])
        self.assertEqual(eng.render(10)[(3, 3)], (0, 0, 255))

    def test_opacity_over_black(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000", opacity=50)])
        # A = (byte)(255 * 0.5) = 127; R = (byte)(255 * 127/255) = 127
        self.assertEqual(eng.render(0)[(0, 0)], (127, 0, 0))
        eng.set_effects([solid_cfg("#ff0000", opacity=0, id="b")])
        self.assertEqual(eng.render(10)[(0, 0)], (0, 0, 0))

    def test_opacity_blends_with_the_layer_below(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000", opacity=50, id="top"), solid_cfg("#0000ff", id="below")])
        r, g, b = eng.render(0)[(0, 0)]
        # A = 127 -> 127/255 ~ 0.498: red 127, blue (1-0.498)*255 = 127.99 -> 127
        self.assertEqual((r, g), (127, 0))
        self.assertIn(b, (127, 128))

    def test_disabled_effect_is_ignored(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000", enabled=False)])
        self.assertEqual(lit(eng.render(0)), 0)

    def test_duplicate_ids_are_rejected(self):
        eng = make_engine()
        with self.assertRaises(ValueError):
            eng.set_effects([solid_cfg("#ff0000", id="a"), solid_cfg("#00ff00", id="a")])

    def test_same_config_keeps_the_animation_phase(self):
        eng = make_engine()
        cfg = default_config("wave")
        eng.set_effects([cfg])
        impl = eng._templates[cfg["id"]]
        eng.set_effects([dict(cfg)])  # same: the Impl (and the cycle phase) is kept
        self.assertIs(eng._templates[cfg["id"]], impl)
        eng.set_effects([{**cfg, "speed": 4000}])  # changed: it is recreated
        self.assertIsNot(eng._templates[cfg["id"]], impl)


class TriggerTests(unittest.TestCase):
    def test_fade_lights_only_the_pressed_key_and_ends(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#000000", id="bg"), {**default_config("fade"), "id": "f"}])
        eng.render(0)
        eng.trigger_key(4, 3, 100)
        # 2000 ms cycle: the peak (alpha 1) is at the midpoint
        peak = eng.render(1100)
        self.assertEqual(peak[(4, 3)], (242, 0, 0))
        self.assertEqual(lit(peak), 1)
        end = eng.render(3200)
        self.assertEqual(lit(end), 0)
        # the clone finished and was removed: only the template is left
        self.assertEqual(len(eng._active), 2)

    def test_triggered_effect_sits_above_looped_layers(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#0000ff", id="bg"), {**default_config("fade"), "id": "f"}])
        eng.render(0)
        eng.trigger_key(2, 2, 100)
        peak = eng.render(1100)
        self.assertEqual(peak[(2, 2)], (242, 0, 0))
        self.assertEqual(peak[(3, 2)], (0, 0, 255))

    def test_template_alone_draws_nothing(self):
        for t in TRIGGERED:
            with self.subTest(t):
                eng = make_engine()
                eng.set_effects([default_config(t)])
                self.assertEqual(lit(eng.render(0)), 0)
                self.assertEqual(lit(eng.render(500)), 0)

    def test_explosion_ring_expands(self):
        eng = make_engine()
        eng.set_effects([default_config("explosion")])
        eng.render(0)
        eng.trigger_key(10, 2, 0)

        def reach(frame):
            return max(
                (((x - 10) ** 2 + (y - 2) ** 2) ** 0.5 for (x, y), v in frame.items() if v != BLACK),
                default=0.0,
            )

        early = eng.render(100)
        later = eng.render(600)
        self.assertGreater(reach(later), reach(early))
        self.assertEqual(lit(eng.render(1500)), 0)  # 1000 ms long: already finished

    def test_explosion_respects_key_selection(self):
        eng = make_engine()
        eng.set_effects([{**default_config("explosion", keys=[[0, 0]]), "id": "e"}])
        eng.render(0)
        eng.trigger_key(10, 2, 0)  # key outside the selection: does not trigger
        self.assertEqual(lit(eng.render(300)), 0)

    def test_implosion_blaze_run_and_finish(self):
        for t in ("implosion", "blaze"):
            with self.subTest(t):
                eng = make_engine()
                eng.set_effects([default_config(t)])
                eng.render(0)
                eng.trigger_key(8, 4, 0)
                seen = max(lit(eng.render(now)) for now in range(10, 1500, 20))
                self.assertGreater(seen, 0)
                self.assertEqual(lit(eng.render(14000)), 0)

    def test_blaze_climbs_to_upper_rows(self):
        eng = make_engine()
        eng.set_effects([default_config("blaze")])
        eng.render(0)
        eng.trigger_key(8, 4, 0)
        rows = set()
        for now in range(10, 1200, 10):
            frame = eng.render(now)
            rows |= {y for (x, y), v in frame.items() if v != BLACK}
        self.assertIn(4, rows)
        self.assertTrue(rows & {0, 1, 2, 3})

    def test_fireworks_draws_nothing_and_does_not_break_other_triggers(self):
        eng = make_engine()
        eng.set_effects([default_config("fireworks"), {**default_config("fade"), "id": "f"}])
        eng.render(0)
        eng.trigger_key(1, 1, 0)
        self.assertEqual(eng.render(1005)[(1, 1)], (242, 0, 0))  # first clone step: t = 5

    def test_trigger_without_triggered_effects_is_a_noop(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000")])
        eng.trigger_key(1, 1, 0)
        self.assertEqual(len(eng._active), 1)


class SyncTests(unittest.TestCase):
    def test_empty_engine_returns_one_black_frame(self):
        eng = make_engine()
        frames = eng.generate_sync_frames()
        self.assertEqual(len(frames), 1)
        assert_valid_frame(self, frames[0])
        self.assertEqual(lit(frames[0]), 0)
        self.assertEqual(eng.total_sync_time, 50)

    def test_every_looped_effect_generates_valid_frames(self):
        for t in sorted(EXPECTED_TYPES - TRIGGERED - {"matrix"}):
            with self.subTest(t):
                eng = make_engine()
                cfg = default_config(t)
                if t == "playback":
                    cfg["frames"] = [[[(255, 0, 0)] * 21] * 6, [[(0, 255, 0)] * 21] * 6]
                eng.set_effects([cfg])
                frames = eng.generate_sync_frames()
                self.assertTrue(1 <= len(frames) <= 110)
                for frame in frames:
                    assert_valid_frame(self, frame)

    def test_frame_count_follows_speed_and_fps(self):
        eng = make_engine()
        eng.set_effects([default_config("breathing")])  # 2250 ms
        self.assertEqual(len(eng.generate_sync_frames(fps=20)), 45)
        self.assertEqual(len(eng.generate_sync_frames(fps=10)), 22)
        self.assertEqual(eng.total_sync_time, 2250)

    def test_max_frames_is_respected(self):
        for t in ("wave", "cycle", "twilight", "confetti", "swipe", "stacking"):
            with self.subTest(t):
                eng = make_engine()
                eng.set_effects([default_config(t)])
                for limit in (110, 30, 7):
                    self.assertLessEqual(len(eng.generate_sync_frames(20, limit)), limit)

    def test_twilight_is_capped_at_110_frames(self):
        eng = make_engine()
        eng.set_effects([default_config("twilight")])  # 8 cycles x 20 = 160 > 110
        self.assertEqual(len(eng.generate_sync_frames(20, 110)), 110)

    def test_stacking_records_a_whole_round_of_blocks(self):
        # Regression: only the first block, red, reached the keyboard.
        eng = make_engine()
        eng.set_effects([default_config("stacking")])
        frames = eng.generate_sync_frames(20, 110)
        self.assertLessEqual(len(frames), 110)
        self.assertLess(eng.sync_fps, 20)  # a whole round does not fit in 110 frames at 20 per second
        lit = [{color for color in frame.values() if color != BLACK} for frame in frames]
        self.assertEqual(lit[0], set())  # the round starts on a dark keyboard,
        fullest = max(lit, key=len)
        self.assertEqual(fullest, {(255, 0, 0), (255, 0, 255), (0, 255, 0), (255, 255, 0), (0, 0, 255)})  # stacks all,
        self.assertLessEqual(len(lit[-1]), 1)  # and unstacks them before the keyboard loops

    def test_stacking_on_the_keyboard_follows_the_screen(self):
        # Every block takes its own time; the saved frames are the live animation at each frame's instant.
        cfg = default_config("stacking")
        eng = make_engine()
        eng.set_effects([cfg])
        frames = eng.generate_sync_frames(20, 110)
        live = create_impl(normalize_config(cfg), eng.layout, random.Random(1))
        live.reset(0.0)
        t = 0.0
        live.run_effect(t)
        for k, frame in enumerate(frames):
            while t + TICK_MS <= k * 1000 / eng.sync_fps:
                t += TICK_MS
                live.run_effect(t)
            self.assertEqual(frame, composite([live], eng.layout), f"frame {k}")

    def test_other_effects_keep_twenty_frames_per_second(self):
        eng = make_engine()
        eng.set_effects([default_config("wave")])
        eng.generate_sync_frames(20, 110)
        self.assertEqual(eng.sync_fps, 20)

    def test_triggered_effects_do_not_enter_the_frames(self):
        eng = make_engine()
        eng.set_effects([default_config("fade"), default_config("explosion")])
        frames = eng.generate_sync_frames()
        self.assertEqual(len(frames), 1)
        self.assertEqual(lit(frames[0]), 0)
        eng.set_effects([default_config("fade"), solid_cfg("#00ff00")])
        self.assertEqual(set(eng.generate_sync_frames()[0].values()), {(0, 255, 0)})

    def test_disabled_effects_are_not_recorded(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#00ff00", enabled=False)])
        self.assertEqual(lit(eng.generate_sync_frames()[0]), 0)

    def test_breathing_frames_peak_in_the_middle_and_loop_closed(self):
        eng = make_engine()
        cfg = default_config("breathing")
        eng.set_effects([cfg])
        frames = eng.generate_sync_frames()
        reds = [f[(0, 0)][0] for f in frames]
        self.assertEqual(reds[0], 0)
        self.assertEqual(reds[-1], 0)
        self.assertEqual(max(reds), reds[len(reds) // 2 - 1 : len(reds) // 2 + 2][1])
        self.assertGreaterEqual(max(reds), 240)

    def test_sync_is_deterministic(self):
        a = make_engine(7)
        b = make_engine(7)
        cfg = default_config("confetti")
        a.set_effects([cfg])
        b.set_effects([cfg])
        self.assertEqual(a.generate_sync_frames(), b.generate_sync_frames())

    def test_two_layers_use_the_longest_cycle(self):
        eng = make_engine()
        eng.set_effects(
            [
                {**default_config("breathing"), "id": "a", "opacity": 50},
                {**default_config("cycle"), "id": "b"},
            ]
        )
        frames = eng.generate_sync_frames()
        self.assertEqual(len(frames), 90)  # cycle: 45 frames x 2 cycles
        for frame in frames:
            assert_valid_frame(self, frame)

    def test_playback_in_sync_plays_recorded_frames(self):
        eng = make_engine()
        cfg = default_config("playback")
        cfg["frame_interval"] = 50
        cfg["frames"] = [[[(255, 0, 0)] * 21] * 6, [[(0, 0, 255)] * 21] * 6]
        eng.set_effects([cfg])
        frames = eng.generate_sync_frames()
        self.assertEqual(set(frames[0].values()), {(255, 0, 0)})


class OnboardTriggerTests(unittest.TestCase):
    def test_none_without_triggered_effects(self):
        eng = make_engine()
        eng.set_effects([default_config("wave"), default_config("implosion")])
        self.assertIsNone(eng.onboard_trigger())

    def test_fade_default(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#00ff00"), default_config("fade")])
        info = eng.onboard_trigger()
        self.assertEqual(info["effect"], "fade")
        # (2000 - 1000) / (5000 - 1000) * 255 = 63.75 -> 63
        self.assertEqual(info["speed_byte"], 63)
        self.assertEqual(info["colors"], [(242, 0, 0), (242, 0, 0)])
        self.assertFalse(info["random"])

    def test_speed_byte_limits(self):
        for t, lo, hi in (("fade", 1000, 5000), ("explosion", 600, 10000), ("blaze", 1000, 12000)):
            with self.subTest(t):
                eng = make_engine()
                cfg = default_config(t)
                cfg["speed"] = lo
                eng.set_effects([cfg])
                self.assertEqual(eng.onboard_trigger()["speed_byte"], 0)
                cfg = {**cfg, "speed": hi}
                eng.set_effects([cfg])
                self.assertEqual(eng.onboard_trigger()["speed_byte"], 255)
                self.assertEqual(eng.onboard_trigger()["effect"], t)

    def test_first_matching_effect_wins_and_two_colors(self):
        eng = make_engine()
        explosion = default_config("explosion")
        explosion["color"] = ColorItem([ColorStop((1, 2, 3)), ColorStop((4, 5, 6), 1.0)], "two_solid").to_dict()
        eng.set_effects([default_config("implosion"), explosion, default_config("fade")])
        info = eng.onboard_trigger()
        self.assertEqual(info["effect"], "explosion")
        self.assertEqual(info["colors"], [(1, 2, 3), (4, 5, 6)])

    def test_random_flag(self):
        eng = make_engine()
        cfg = default_config("blaze")
        cfg["color"] = ColorItem.solid((9, 9, 9), is_random=True).to_dict()
        eng.set_effects([cfg])
        self.assertTrue(eng.onboard_trigger()["random"])


class MatrixTests(unittest.TestCase):
    def grid(self, color):
        return [[color for _ in range(22)] for _ in range(6)]

    def test_matrix_copies_the_grid(self):
        eng = make_engine()
        cfg = {**default_config("matrix"), "id": "m"}
        eng.set_effects([cfg])
        self.assertEqual(lit(eng.render(0)), 0)  # no frame yet
        grid = self.grid((1, 2, 3))
        grid[2][5] = (200, 100, 50)
        eng.set_matrix_frame("m", grid)
        frame = eng.render(10)
        self.assertEqual(frame[(5, 2)], (200, 100, 50))
        self.assertEqual(frame[(0, 0)], (1, 2, 3))
        eng.set_matrix_frame("m", self.grid((9, 9, 9)))
        self.assertEqual(eng.render(30)[(5, 2)], (9, 9, 9))

    def test_matrix_frame_survives_set_effects_and_respects_keys(self):
        eng = make_engine()
        eng.set_matrix_frame("m", self.grid((7, 7, 7)))
        eng.set_effects([{**default_config("matrix", keys=[[0, 0]]), "id": "m"}])
        frame = eng.render(0)
        self.assertEqual(frame[(0, 0)], (7, 7, 7))
        self.assertEqual(lit(frame), 1)

    def test_matrix_wrong_effect_is_rejected(self):
        eng = make_engine()
        eng.set_effects([solid_cfg("#ff0000", id="s")])
        with self.assertRaises(ValueError):
            eng.set_matrix_frame("s", self.grid((0, 0, 0)))

    def test_matrix_in_sync_repeats_the_grid(self):
        eng = make_engine()
        eng.set_effects([{**default_config("matrix"), "id": "m", "total_frames": 5}])
        eng.set_matrix_frame("m", self.grid((4, 5, 6)))
        frames = eng.generate_sync_frames()
        self.assertEqual(len(frames), 5)
        self.assertEqual(set(frames[0].values()), {(4, 5, 6)})

    def test_small_grid_leaves_missing_keys_black(self):
        eng = make_engine()
        eng.set_effects([{**default_config("matrix"), "id": "m"}])
        eng.set_matrix_frame("m", [[(5, 5, 5)] * 3])  # only row 0, columns 0..2
        frame = eng.render(0)
        self.assertEqual(lit(frame), len([xy for xy in LAYOUT if xy[1] == 0 and xy[0] <= 2]))


class PlaybackTests(unittest.TestCase):
    def test_live_playback_loops_frames(self):
        cfg = default_config("playback")
        cfg["frame_interval"] = 100
        cfg["frames"] = [
            [[(255, 0, 0)] * 21] * 6,
            [[(0, 255, 0)] * 21] * 6,
            [[(0, 0, 255)] * 21] * 6,
        ]
        eng = make_engine()
        eng.set_effects([cfg])
        seen = []
        for now in range(0, 1000, 10):
            color = eng.render(now)[(0, 0)]
            if not seen or seen[-1] != color:
                seen.append(color)
        self.assertEqual(seen[:4], [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 0, 0)])

    def test_playback_without_frames_draws_nothing(self):
        eng = make_engine()
        eng.set_effects([default_config("playback")])
        self.assertEqual(lit(eng.render(0)), 0)


class HourglassStackingTests(unittest.TestCase):
    def test_hourglass_starts_empty_and_piles_up(self):
        eng = make_engine()
        cfg = default_config("hourglass")
        cfg["speed"] = 100
        eng.set_effects([cfg])
        counts = [lit(eng.render(now)) for now in range(0, 6000, 50)]
        self.assertEqual(counts[0], 0)
        self.assertGreater(max(counts), 5)

    def test_stacking_blocks_use_five_column_groups(self):
        eng = make_engine()
        eng.set_effects([default_config("stacking")])
        counts = {lit(eng.render(now)) for now in range(0, 8000, 50)}
        self.assertGreater(len(counts), 3)

    def test_stacking_left_direction_renders(self):
        eng = make_engine()
        cfg = default_config("stacking")
        cfg["direction"] = "left"
        eng.set_effects([cfg])
        for now in range(0, 3000, 100):
            assert_valid_frame(self, eng.render(now))


if __name__ == "__main__":
    unittest.main()
