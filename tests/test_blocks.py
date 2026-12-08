"""Falling Blocks: the board on the real keyboard, the rules of the games and the loop."""

import random
import unittest

from ngenuity_for_linux.effects import EffectEngine, blocks, default_config
from ngenuity_for_linux.layout import load_layout

ARROWS = {79, 80, 81, 82}
PRINT_SCROLL_PAUSE = {70, 71, 72}
INSERT_TO_PAGE_DOWN = {73, 74, 75, 76, 77, 78}


def engine(layout=106, **config):
    eng = EffectEngine(list(load_layout(layout)), rng=random.Random(1))
    cfg = {**default_config("blocks"), **config}
    eng.set_effects([cfg])
    return eng, eng._templates[cfg["id"]]


def codes(layout, cells, impl):
    by_position = {(k["column"], k["row"]): k["keyCode"] for k in load_layout(layout)}
    return {by_position[impl._owner[cell]] for cell in cells}


class BoardTest(unittest.TestCase):
    def test_two_games_and_the_panel_on_every_layout(self):
        for layout in (104, 105, 106, 108):
            with self.subTest(layout=layout):
                _, impl = engine(layout)
                self.assertEqual([len(well) for well in impl._wells], [15, 4])  # main block, keypad
                self.assertEqual(codes(layout, impl._box, impl), INSERT_TO_PAGE_DOWN)
                self.assertEqual(codes(layout, impl._flash, impl), ARROWS | PRINT_SCROLL_PAUSE)

    def test_wide_and_tall_keys_cover_several_cells(self):
        keys = {k["keyCode"]: (k["column"], k["row"]) for k in load_layout(106)}
        _, impl = engine(106)
        cells = impl._cells
        self.assertEqual(len(cells[keys[44]]), 6)  # space bar
        self.assertEqual({r for _, r in cells[keys[87]]}, {2, 3})  # keypad +
        self.assertEqual({r for _, r in cells[keys[88]]}, {4, 5})  # keypad Enter
        self.assertEqual({r for _, r in cells[keys[40]]}, {2, 3})  # the L-shaped Enter of ABNT2
        owners = [cell for own in cells.values() for cell in own]
        self.assertEqual(len(owners), len(set(owners)))  # no cell belongs to two keys


class GameTest(unittest.TestCase):
    def test_pieces_fall_one_row_a_step_and_never_overlap(self):
        _, impl = engine()
        seen = []
        original = blocks._Well.step

        def step(well, may_spawn, rng):
            before = {id(p): p["y"] for p in well.falling}
            clearing = well.clearing is not None or well.draining
            original(well, may_spawn, rng)
            cells = [cell for piece in well.falling for cell in well._cells_of(piece)]
            self.assertEqual(len(cells), len(set(cells)))
            self.assertFalse(set(cells) & set(well.filled))
            for piece in well.falling:
                if id(piece) in before and not clearing:
                    self.assertEqual(piece["y"], before[id(piece)] + 1)
            seen.append(len(well.falling))

        blocks._Well.step = step
        try:
            for number in range(8):
                impl._play(number)
        finally:
            blocks._Well.step = original
        self.assertEqual(max(seen), 2)  # the main block drops two pieces at a time

    def test_full_rows_flash_white_then_clear(self):
        _, impl = engine()
        frames = impl._play(0)
        main = impl._wells[0]
        flashes = [
            step
            for step, cells in enumerate(frames)
            if any(all(cells.get((c, r)) == blocks.WHITE for c in main) for r in range(1, blocks.ROWS))
        ]
        self.assertTrue(flashes, "no full row in the main block")
        first = flashes[0]
        self.assertIn(first + 2, flashes)  # white, its colors, white again
        self.assertNotIn(first + 1, flashes)
        for cell in impl._flash:  # the arrows and Print Screen to Pause flash too
            self.assertEqual(frames[first][cell], blocks.WHITE)

    def test_a_round_ends_on_an_empty_keyboard(self):
        _, impl = engine()
        for number in range(20):
            frames = impl._play(number)
            self.assertEqual(len(frames), blocks.ROUND_STEPS)
            self.assertEqual(frames[-1], {})

    def test_each_round_on_screen_is_new(self):
        _, impl = engine()
        self.assertNotEqual(impl._play(0), impl._play(1))
        self.assertEqual(impl._play(0), engine()[1]._play(0))  # but always the same for a given round


class KeyboardTest(unittest.TestCase):
    def test_saved_at_one_frame_per_step(self):
        for speed, fps in ((100, 10), (50, 20), (250, 4), (120, 8)):
            with self.subTest(speed=speed):
                eng, _ = engine(speed=speed)
                frames = eng.generate_sync_frames(20, 110)
                self.assertEqual(eng.sync_fps, fps)
                self.assertEqual(len(frames), blocks.ROUND_STEPS)

    def test_the_keyboard_loops_what_the_screen_shows_first(self):
        eng, _ = engine()
        saved = eng.generate_sync_frames(20, 110)
        live, _ = engine()
        speed = default_config("blocks")["speed"]
        live.render(0.0)
        for step, frame in enumerate(saved):
            self.assertEqual(live.render(step * speed + speed / 2), frame, f"step {step}")

    def test_only_the_chosen_keys_light(self):
        keypad = [(k["column"], k["row"]) for k in load_layout(106) if 83 <= k["keyCode"] <= 99]
        eng, _ = engine(keys=[list(xy) for xy in keypad])
        lit = {xy for frame in eng.generate_sync_frames(20, 110) for xy, rgb in frame.items() if rgb != (0, 0, 0)}
        self.assertTrue(lit)
        self.assertLessEqual(lit, set(keypad))

    def test_without_key_positions_each_led_is_a_cell(self):
        keys = [{"column": k["column"], "row": k["row"]} for k in load_layout(106)]
        eng = EffectEngine(keys, rng=random.Random(1))
        eng.set_effects([default_config("blocks")])
        frames = eng.generate_sync_frames(20, 110)
        self.assertEqual(len(frames), blocks.ROUND_STEPS)
        self.assertTrue(any(rgb != (0, 0, 0) for frame in frames for rgb in frame.values()))


if __name__ == "__main__":
    unittest.main()
