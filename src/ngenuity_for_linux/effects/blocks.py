"""Falling Blocks: an effect of NGENUITY for Linux (NGENUITY has no such effect).

Pieces of four keys fall down the main block and the numeric keypad, two games at once. Each piece
lands where a small placement heuristic would put it, full rows flash and clear, the navigation keys
show the next piece and flash with every cleared row. After a fixed number of steps the stack drains
out of the bottom and the round starts again, so the keyboard can loop a whole round.

The board follows where the keys physically are, not the LED matrix: it is a grid of cells one key
wide, and each key covers the cells under it (the space bar six, the tall keypad keys two rows).
Pieces therefore fall straight down on the real keyboard, and a key that covers several cells lights
according to how many of them are filled.

Everything is a function of the step number, computed from a seeded random generator: the frames
written to the keyboard (one per step) are exactly what the screen shows during the first round.
"""

from __future__ import annotations

import itertools
import math
import random
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping

from .base import EffectImpl, EffectItem, LightingItem
from .colors import COLOR_GRADIENT, Rgb, random_color

ROWS = 6
ROUND_STEPS = 96  # one round: at most 110 frames on the keyboard, one per step
DRAIN_STEPS = ROWS  # the stack slides out of the bottom, one row per step
CLEAR_STEPS = 3  # a full row flashes white, shows its colors, flashes white again
# Pieces keep coming until shortly before the drain, which takes along whatever is still falling:
# a piece born four steps earlier is already inside the board and slides out with the stack.
LAST_SPAWN_STEP = ROUND_STEPS - DRAIN_STEPS - 4
KEYPAD_DELAY_STEPS = 3  # the second game starts a little later, so the two do not move in step

WHITE: Rgb = (255, 255, 255)
LOCKED_LEVEL = 0.75  # landed blocks are a little dimmer than the falling piece
PREVIEW_LEVEL = 0.6

# The seven pieces of four cells, each with its distinct rotations; (column, row), rows grow down.
PIECES: dict[str, tuple[tuple[tuple[int, int], ...], ...]] = {
    "I": (((0, 0), (1, 0), (2, 0), (3, 0)), ((0, 0), (0, 1), (0, 2), (0, 3))),
    "O": (((0, 0), (1, 0), (0, 1), (1, 1)),),
    "T": (
        ((0, 0), (1, 0), (2, 0), (1, 1)),
        ((1, 0), (0, 1), (1, 1), (1, 2)),
        ((1, 0), (0, 1), (1, 1), (2, 1)),
        ((0, 0), (0, 1), (1, 1), (0, 2)),
    ),
    "S": (((1, 0), (2, 0), (0, 1), (1, 1)), ((0, 0), (0, 1), (1, 1), (1, 2))),
    "Z": (((0, 0), (1, 0), (1, 1), (2, 1)), ((1, 0), (0, 1), (1, 1), (0, 2))),
    "J": (
        ((0, 0), (0, 1), (1, 1), (2, 1)),
        ((0, 0), (1, 0), (0, 1), (0, 2)),
        ((0, 0), (1, 0), (2, 0), (2, 1)),
        ((1, 0), (1, 1), (0, 2), (1, 2)),
    ),
    "L": (
        ((2, 0), (0, 1), (1, 1), (2, 1)),
        ((0, 0), (0, 1), (0, 2), (1, 2)),
        ((0, 0), (1, 0), (2, 0), (0, 1)),
        ((0, 0), (1, 0), (1, 1), (1, 2)),
    ),
}
# How each piece shows in the "next" box, three keys wide and two rows tall.
PREVIEW: dict[str, tuple[tuple[int, int], ...]] = {
    "I": ((0, 0), (1, 0), (2, 0)),
    "O": ((0, 0), (1, 0), (0, 1), (1, 1)),
    "T": ((0, 0), (1, 0), (2, 0), (1, 1)),
    "S": ((1, 0), (2, 0), (0, 1), (1, 1)),
    "Z": ((0, 0), (1, 0), (1, 1), (2, 1)),
    "J": ((0, 0), (0, 1), (1, 1), (2, 1)),
    "L": ((2, 0), (0, 1), (1, 1), (2, 1)),
}
# Placement heuristic: the usual weights of hand-tuned players of this kind of game.
W_HEIGHT, W_LINES, W_HOLES, W_BUMPS = -0.510066, 0.760666, -0.35663, -0.184483

Cell = tuple[int, int]


def _scale(rgb: Rgb, level: float) -> Rgb:
    return (round(rgb[0] * level), round(rgb[1] * level), round(rgb[2] * level))


def _toward_white(rgb: Rgb) -> Rgb:
    return ((rgb[0] + 255) // 2, (rgb[1] + 255) // 2, (rgb[2] + 255) // 2)


# ------------------------------------------------------------------------------- the board


def key_cells(geometry: Mapping[tuple[int, int], Mapping]) -> dict[tuple[int, int], list[Cell]]:
    """The cells each key covers, from its physical position, width and height.

    ``geometry``: LED position (column, row) -> {"x", "w", "h"} of the layout. The cell width is the
    usual distance between neighbouring keys; a key owns the cells whose centre falls on it.
    """
    by_row: dict[int, list[float]] = defaultdict(list)
    for (_column, row), key in geometry.items():
        by_row[row].append(float(key["x"]))
    steps: Counter[int] = Counter()
    for xs in by_row.values():
        xs.sort()
        steps.update(round(b - a) for a, b in itertools.pairwise(xs) if b > a)
    pitch = steps.most_common(1)[0][0] if steps else 35
    width = Counter(round(key["w"]) for key in geometry.values()).most_common(1)[0][0]
    height = Counter(round(key["h"]) for key in geometry.values()).most_common(1)[0][0]
    gap = max(0.0, pitch - width)
    x0 = min(float(key["x"]) for key in geometry.values())
    cells: dict[tuple[int, int], list[Cell]] = {}
    lower: list[tuple[tuple[int, int], list[Cell]]] = []
    for (column, row), key in geometry.items():
        left = (float(key["x"]) - x0 - gap / 2) / pitch
        right = (float(key["x"]) - x0 + float(key["w"]) + gap / 2) / pitch
        columns = [c for c in range(math.floor(left), math.ceil(right)) if left <= c + 0.5 < right]
        cells[(column, row)] = [(c, row) for c in columns]
        if key["h"] > 1.5 * height and row + 1 < ROWS:
            lower.append(((column, row), [(c, row + 1) for c in columns]))
    # The lower half of a tall key (the keypad + and Enter, an L-shaped Enter) is narrower than
    # its top: the keys of that row keep their cells.
    taken = {cell for own in cells.values() for cell in own}
    for key, extra in lower:
        cells[key] += [cell for cell in extra if cell not in taken]
    return cells


def _wells(owner: Mapping[Cell, tuple[int, int]]) -> list[list[int]]:
    """Runs of at least four columns with keys below the top row, widest first.

    A column may miss one key there (the Japanese layout lists its Enter as a one-row key): pieces
    pass that cell unseen, and full rows ignore it.
    """
    columns = sorted({c for c, _ in owner})
    full = [c for c in columns if sum((c, r) in owner for r in range(1, ROWS)) >= ROWS - 2]
    runs: list[list[int]] = []
    for c in full:
        if runs and runs[-1][-1] == c - 1:
            runs[-1].append(c)
        else:
            runs.append([c])
    return sorted((run for run in runs if len(run) >= 4), key=len, reverse=True)


def _hud(owner: Mapping[Cell, tuple[int, int]], wells: list[list[int]]) -> tuple[list[Cell] | None, set[Cell]]:
    """The "next piece" box (three keys wide, rows 1 and 2) and the keys that flash on cleared rows.

    Both live between the games: on a full-size keyboard, Insert to Page Down show the next piece,
    and Print Screen, Scroll Lock, Pause and the arrows flash.
    """
    in_wells = {c for well in wells for c in well}
    loose = sorted({c for c, _ in owner if c not in in_wells})
    box: list[Cell] | None = None
    for c in loose:
        trio = [c, c + 1, c + 2]
        if all((x, r) in owner for x in trio for r in (1, 2)):
            box = [(x, r) for r in (1, 2) for x in trio]
            break
    flash = {cell for cell in owner if cell[0] in loose and (box is None or cell not in box)}
    return box, flash


class _Well:
    """One game: the landed cells, the falling pieces and the next one.

    A wide well (the main block) lets a second piece start while the first is still falling, in
    other columns: on fifteen columns one piece at a time would rarely fill a row before the round
    ends. While full rows flash, the pieces in the air wait, as in the games of this kind.
    """

    def __init__(self, columns: list[int], visible: set[Cell], pieces: Iterator[str], colors, delay: int) -> None:
        self.columns = columns
        self.width = len(columns)
        # Cells with a key, by row: a row is full when all of them are (missing keys do not count).
        self.key_rows = {r: [i for i, c in enumerate(columns) if (c, r) in visible] for r in range(ROWS)}
        self.pieces = pieces
        self.colors = colors
        self.wait = delay
        self.most_falling = 2 if self.width >= 10 else 1
        self.filled: dict[Cell, Rgb] = {}
        self.falling: list[dict] = []
        self.clearing: tuple[list[int], int] | None = None
        self.count = 0
        self.next_piece = next(pieces)
        self.next_color = colors(0)
        self.draining = 0  # steps left of a stack sliding out after it reached the top
        self.locked_now: list[Cell] = []
        self.cleared_now = False

    # -- rules --------------------------------------------------------------------------

    def _fits(self, filled, shape, x: int, y: int) -> bool:
        for dx, dy in shape:
            column, row = x + dx, y + dy
            if not 0 <= column < self.width or row >= ROWS or (row >= 0 and (column, row) in filled):
                return False
        return True

    def _drop(self, filled, shape, x: int, y: int) -> int:
        while self._fits(filled, shape, x, y + 1):
            y += 1
        return y

    def _full_rows(self, filled) -> list[int]:
        return [r for r, cells in self.key_rows.items() if cells and all((i, r) in filled for i in cells)]

    def _score(self, filled) -> float:
        lines = self._full_rows(filled)
        if lines:
            filled = self._without_rows(filled, lines)
        heights, holes = [], 0
        for i in range(self.width):
            rows = [r for r in range(ROWS) if (i, r) in filled]
            top = min(rows) if rows else ROWS
            heights.append(ROWS - top)
            holes += sum(1 for r in range(top, ROWS) if (i, r) not in filled)
        bumps = sum(abs(a - b) for a, b in itertools.pairwise(heights))
        return W_HEIGHT * sum(heights) + W_LINES * len(lines) + W_HOLES * holes + W_BUMPS * bumps

    @staticmethod
    def _without_rows(filled, rows: list[int]) -> dict[Cell, Rgb]:
        return {
            (i, r + sum(1 for gone in rows if gone > r)): color for (i, r), color in filled.items() if r not in rows
        }

    @staticmethod
    def _cells_of(piece: dict, y: int | None = None) -> list[Cell]:
        y = piece["y"] if y is None else y
        return [(piece["x"] + dx, y + dy) for dx, dy in piece["shape"]]

    def _planned(self) -> dict[Cell, Rgb]:
        """The landed cells plus where the falling pieces will land."""
        planned = dict(self.filled)
        for piece in self.falling:
            for cell in self._cells_of(piece, piece["land"]):
                planned[cell] = piece["color"]
        return planned

    def _placement(self, name: str, rng: random.Random) -> tuple | None:
        """Best (shape, column, landing row) for the piece, or None when nothing fits.

        Columns of the pieces still falling are left alone, so the paths never cross.
        """
        planned = self._planned()
        busy = {piece["x"] + dx for piece in self.falling for dx, _ in piece["shape"]}
        options = [(shape, x) for shape in PIECES[name] for x in range(self.width)]
        rng.shuffle(options)  # equal scores: a different choice each round
        best, best_score = None, -math.inf
        for shape, x in options:
            if any(x + dx in busy for dx, _ in shape):
                continue
            top = -max(dy for _, dy in shape) - 1
            if not self._fits(planned, shape, x, top):
                continue
            y = self._drop(planned, shape, x, top)
            if any(y + dy < 0 for _, dy in shape):
                continue  # would stick out of the top
            score = self._score({**planned, **{(x + dx, y + dy): (0, 0, 0) for dx, dy in shape}})
            if score > best_score:
                best, best_score = (shape, x, y), score
        return best

    # -- one step -----------------------------------------------------------------------

    def step(self, may_spawn: bool, rng: random.Random) -> None:
        self.locked_now = []
        self.cleared_now = False
        if self.draining:
            self.filled = {(i, r + 1): color for (i, r), color in self.filled.items() if r + 1 < ROWS}
            self.draining -= 1
            return
        if self.clearing is not None:
            rows, done = self.clearing
            if done < CLEAR_STEPS:
                self.clearing = (rows, done + 1)
                return
            self.filled = self._without_rows(self.filled, rows)
            self.clearing = None
            # The rows below moved: the pieces in the air now land lower.
            for piece in self.falling:
                others = {**self.filled}
                for other in self.falling:
                    if other is not piece:
                        others.update(dict.fromkeys(self._cells_of(other, other["land"]), other["color"]))
                piece["land"] = self._drop(others, piece["shape"], piece["x"], piece["y"])
        landed = []
        for piece in self.falling:
            if piece["y"] < piece["land"]:
                piece["y"] += 1
            else:
                landed.append(piece)
        for piece in landed:
            self.falling.remove(piece)
            cells = self._cells_of(piece)
            for cell in cells:
                self.filled[cell] = piece["color"]
            self.locked_now += cells
        if landed:
            rows = self._full_rows(self.filled)
            if rows:
                self.clearing = (rows, 0)
                self.cleared_now = True
                return
        if self.wait > 0:
            self.wait -= 1
            return
        newest = self.falling[-1] if self.falling else None
        if (
            not may_spawn
            or len(self.falling) >= self.most_falling
            or (newest is not None and newest["y"] - newest["spawn"] < 2)  # a staggered rain
        ):
            return
        placement = self._placement(self.next_piece, rng)
        if placement is None:
            if not self.falling:
                self.draining = ROWS  # the stack reached the top: it slides out and the game goes on
            return
        shape, x, land = placement
        spawn = -max(dy for _, dy in shape)  # the lowest cells enter the top row
        piece = {"shape": shape, "x": x, "y": spawn, "spawn": spawn, "land": land, "color": self.next_color}
        self.falling.append(piece)
        self.count += 1
        self.next_piece = next(self.pieces)
        self.next_color = self.colors(self.count)

    def slid(self, rows: int) -> dict[Cell, Rgb]:
        """Everything in the well, stack and falling pieces, slid ``rows`` rows down (end of the round)."""
        out = {
            (self.columns[i], r + rows): _scale(color, LOCKED_LEVEL)
            for (i, r), color in self.filled.items()
            if r + rows < ROWS
        }
        for piece in self.falling:
            for i, r in self._cells_of(piece):
                if 0 <= r + rows < ROWS:
                    out[(self.columns[i], r + rows)] = piece["color"]
        return out

    def cells(self) -> dict[Cell, Rgb]:
        """Colors of the well's cells now, in physical (column, row)."""
        out: dict[Cell, Rgb] = {}
        flashing = set(self.clearing[0]) if self.clearing and self.clearing[1] in (1, 3) else set()
        for (i, r), color in self.filled.items():
            out[(self.columns[i], r)] = WHITE if r in flashing else _scale(color, LOCKED_LEVEL)
        for i, r in self.locked_now:
            out[(self.columns[i], r)] = _toward_white(self.filled[(i, r)])
        for piece in self.falling:
            for i, r in self._cells_of(piece):
                if r >= 0:
                    out[(self.columns[i], r)] = piece["color"]
        return out


def _bag(rng: random.Random) -> Iterator[str]:
    """Every piece once in each run of seven, in random order: no long droughts or floods."""
    while True:
        names = list(PIECES)
        rng.shuffle(names)
        yield from names


# ------------------------------------------------------------------------------- the effect


class FallingBlocksImpl(EffectImpl):
    stateless_between_ticks = True  # each frame depends only on the step number

    def __init__(self, item: EffectItem, rng) -> None:
        super().__init__(item, rng)
        self._start: float | None = None
        self._round: tuple[int, list[dict[Cell, Rgb]]] | None = None
        self.set_geometry(None)

    def set_geometry(self, geometry: Mapping[tuple[int, int], Mapping] | None) -> None:
        """Physical position of each key (see ``key_cells``); without it, one LED is one cell."""
        if not geometry:
            geometry = {(o.x, o.y): {"x": o.x * 35, "w": 24, "h": 27} for o in self.item.lightings}
        self._cells = key_cells(geometry)
        self._owner = {cell: key for key, cells in self._cells.items() for cell in cells}
        self._wells = _wells(self._owner)
        self._box, self._flash = _hud(self._owner, self._wells)
        self._round = None

    # -- timing -------------------------------------------------------------------------

    def whole_cycle_ms(self) -> float:
        return float(ROUND_STEPS * max(1, self.item.speed))

    def preferred_sync_fps(self) -> int:
        # One keyboard frame per step keeps the falling even (the keyboard plays frames of 1000/fps ms).
        return max(4, min(20, round(1000 / max(1, self.item.speed))))

    def calculate_max_frames_in_cycle(self) -> None:
        if self.sync_mode:
            self.frames_per_cycle = ROUND_STEPS
        else:
            super().calculate_max_frames_in_cycle()

    def run_effect(self, now: float) -> bool:
        if self.sync_mode:
            step = self.frame_count % ROUND_STEPS  # the keyboard loops the first round
            self.frame_count += 1
            number = 0
        else:
            if self._start is None:
                self._start = now
            total = int(max(0.0, now - self._start) // max(1, self.item.speed))
            number, step = divmod(total, ROUND_STEPS)
        self.result = self._render(self._frames(number)[step])
        return True

    # -- a round --------------------------------------------------------------------------

    def _palette(self, rng: random.Random):
        color = self.item.color
        if color.is_random:
            return lambda _index: random_color(rng)
        stops = [stop.color for stop in color.stops] if color.type == COLOR_GRADIENT else [color.stops[0].color]
        return lambda index: stops[index % len(stops)]

    def _frames(self, number: int) -> list[dict[Cell, Rgb]]:
        if self._round is None or self._round[0] != number:
            self._round = (number, self._play(number))
        return self._round[1]

    def _play(self, number: int) -> list[dict[Cell, Rgb]]:
        """The colored cells of every step of round ``number``."""
        rng = random.Random(f"falling-blocks/{number}")
        visible = set(self._owner)
        palette = self._palette(rng)
        # Each game runs through all the colors; the second one starts halfway.
        wells = [
            _Well(columns, visible, _bag(rng), lambda i, k=k: palette(i + 3 * k), KEYPAD_DELAY_STEPS * k)
            for k, columns in enumerate(self._wells)
        ]
        frames: list[dict[Cell, Rgb]] = []
        recent_clear = -10
        for step in range(ROUND_STEPS):
            cells: dict[Cell, Rgb] = {}
            drain = step - (ROUND_STEPS - DRAIN_STEPS) + 1
            for well in wells:
                if drain >= DRAIN_STEPS:
                    continue  # the last step: nothing is left (a piece still above the board vanishes)
                if drain > 0:
                    cells.update(well.slid(drain))
                    continue
                well.step(step <= LAST_SPAWN_STEP, rng)
                if well.cleared_now:
                    recent_clear = step
                cells.update(well.cells())
            if self._box and wells and drain <= 0 and step <= LAST_SPAWN_STEP and not wells[0].draining:
                main = wells[0]
                color = _scale(main.next_color, PREVIEW_LEVEL)
                for dx, dy in PREVIEW[main.next_piece]:
                    cells[self._box[dy * 3 + dx]] = color
            if step - recent_clear < 2:
                for cell in self._flash:
                    cells[cell] = WHITE
            frames.append(cells)
        return frames

    def _render(self, cells: dict[Cell, Rgb]) -> list[LightingItem]:
        """Each key shows the colors of its cells, dimmed by the share of them that is lit.

        The dimming follows the square root of the share: two cells of the six of the space bar
        light it at 58 %, enough to see the piece that rests on it.
        """
        allow = self.item.allow_selection
        out = []
        for key in self.item.selected:
            if allow and not key.on:
                continue
            own = self._cells.get((key.x, key.y), [])
            lit = [cells[cell] for cell in own if cell in cells]
            if not lit:
                continue
            share = math.sqrt(len(lit) / len(own))
            rgb = tuple(round(sum(color[i] for color in lit) / len(lit) * share) for i in range(3))
            if rgb == (0, 0, 0):
                continue
            out.append(LightingItem(key.x, key.y, (rgb[0], rgb[1], rgb[2], 255), True))
        return out
