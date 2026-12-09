"""A song's tunes, written before any instrument is chosen: the motif, the two themes, and the line that goes under each.

Everything here is in steps of the scale (theory.py): 0 is the key note, 7 the key note an octave up. A tune is a list of
notes, each (the beat it begins on, counted from the tune's first bar; its length in beats; its step; its weight).

A tune's notes are of two sorts (the classical rule). A note longer than a beat, and every note on a strong beat (the first
beat, and the third in four; each dotted quarter's first in six-eight; the first in three), is a note of the chord under it,
or an appoggiatura that goes by step to a note of the chord on the very next note. On a weak beat a note of a beat or less
may instead pass (by step, going one way, between notes of the chord) or turn (a neighbour: a step away and straight back).
No note is said three times running. The writer rests a tune on the chord at the start of each unit, before each breath
and at each unit's end too (`resting`); `faults` holds a tune to the rule.

THE MOTIF is a rhythm of one unit (a bar; two where the bars are short) with a shape laid on it, and the shape is counted
from the root of the chord under each bar. Every chord of the changes is three notes a third apart over its root, so the
same shape said over another chord keeps every one of its resting notes on that chord, and its passing notes passing: the
motif in sequence is the motif, interval for interval, and not a new tune (the old writer's motif was rebuilt note by note
on each chord, and its third bar kept its first bar's intervals in 23 themes of 100). A motif has at most one leap (a
fourth to a sixth), filled in by a step the other way inside it, a skip of a third or two besides, and a long note.

A THEME is a period of eight units:

    motif | answer | motif in sequence | half close, a breath || motif again | the high point | the drive | home

The answer moves against the motif and ends on a long note. The half close is a long note of the chord that is not the
key note, then a rest. The second half begins with the motif again, goes to the one highest note of the theme (on a note
of a beat or more, in its sixth unit), and the drive comes down to a step or a third from the key note (or to its fifth),
which it reaches on the first beat of the last bar, held, and then a rest. The whole lies within a tenth. `faults` says what a tune does wrong against
these rules; the writer draws periods until it has a number with no fault and keeps the most singable (`singable`):
mostly steps, the motif's leap and few others, few notes said twice running.

THE LINE UNDER A THEME (`counter`) is written against it: it holds a note of the chord while the tune moves and moves while
the tune holds or breathes, goes with the tune in thirds and sixths at its two cadences, never crosses it, and never sits
a second or a seventh from a note the tune holds (`counter_faults` checks every note of it).
"""
from __future__ import annotations

import collections
import random
import statistics
from dataclasses import dataclass, field
from functools import lru_cache

from ..theory import Chord

Note = tuple[float, float, int, float]          # (start, length, step, weight)
EPS = 1e-6
BEAT = 1.0                                      # a passing note is never longer than this, and never on a strong beat
DARK = ("minor", "dorian", "phrygian", "phrygian dominant")
# The beats of a bar the ear leans on, in the metres new music is written in.
STRONG = {"4/4": (0.0, 2.0), "3/4": (0.0,), "6/8": (0.0, 1.5)}
WIDE = 9                                        # steps from a theme's lowest note to its highest: a tenth
# How often each step of a period has failed in this process, by what failed: for reading the writer's behaviour on paper.
FAILED: collections.Counter = collections.Counter()

# One bar of a tune's rhythm, as note lengths in beats (a rest is a length under nought). Every rhythm ends on a note that
# can be rested on: its last note, or one before a rest. MOTIF rhythms have a long note in them; MOVING ones are what the
# answers, the high points and the drives are made of besides; a HALF close is a long note and a breath; an APPROACH is the
# bar before home where a unit is two bars; LAST is the key note, held, and a breath.
_MOTIF = {
    "4/4": ((1, 1, 2), (1.5, .5, 2), (2, 1, 1), (1, .5, .5, 2), (.5, .5, 1, 2), (1.5, .5, 1, 1), (2, .5, .5, 1), (-.5, .5, 1, 2),
            (3, 1), (.5, 1, .5, 2), (1, 2, 1), (.5, .5, .5, .5, 2), (1.5, .5, .5, .5, 1), (-1, 1, 2), (-1, .5, .5, 2), (.75, .25, 1, 2),
            (1.5, .5, 1.5, .5)),
    "3/4": ((2, 1), (1, 2), (1.5, .5, 1), (2, .5, .5), (.5, .5, 2), (-1, 2), (1.5, .5, .5, .5), (.75, .25, 2), (1, 1.5, .5),
            (.5, .5, 1.5, .5), (-.5, .5, .5, .5, 1)),
    "6/8": ((1.5, 1.5), (1, .5, 1.5), (1.5, 1, .5), (.5, .5, .5, 1.5), (1.5, .5, .5, .5), (-.5, .5, .5, 1.5), (.5, 1, 1.5)),
}
_MOVING = {
    "4/4": ((1, 1, 1, 1), (1, .5, .5, 1, 1), (.5, .5, 1, 1, 1), (2, 2), (1, 1, 1, .5, .5), (1, .5, .5, .5, .5, 1)),
    "3/4": ((1, 1, 1), (1, .5, .5, 1), (.5, .5, 1, 1), (3,)),
    "6/8": ((1, .5, 1, .5), (1, .5, .5, .5, .5), (.5, .5, .5, 1, .5), (3,)),
}
_HALF = {"4/4": ((3, -1), (2, -2), (1, 2, -1), (.5, .5, 2, -1)),
         "3/4": ((2, -1), (2.5, -.5), (.5, .5, 1.5, -.5)),
         "6/8": ((2.5, -.5), (1.5, 1, -.5), (.5, .5, .5, 1, -.5))}
_APPROACH = {"4/4": ((2, 1, 1), (1, 1, 1, 1), (2, 2), (1.5, .5, 1, 1), (3, 1)),
             "3/4": ((1, 1, 1), (2, 1), (1.5, .5, 1)),
             "6/8": ((1, .5, 1, .5), (1.5, 1, .5), (1, .5, 1.5))}
_LAST = {"4/4": (3, -1), "3/4": (2, -1), "6/8": (2.5, -.5)}

Cell = tuple[tuple[float, float], ...]          # (where each note begins in its unit, how long it is)


def laid(lengths, at: float = 0.0) -> Cell:
    """Note lengths, rests among them, as (where each note begins, how long it is)."""
    out = []
    for length in lengths:
        if length > 0:
            out.append((at, float(length)))
        at += abs(length)
    return tuple(out)


def tones(chord: Chord) -> frozenset[int]:
    """The notes of a chord, as steps of the scale from 0 to 6."""
    return frozenset(step % 7 for step in chord.steps)


def semitone(scale: tuple[int, ...], chord: Chord, step: int) -> int:
    """A step as semitones over the key note, bent as the chord under it bends it."""
    return 12 * (step // 7) + scale[step % 7] + chord.bend(step % 7)


def chord_under(chords: list[Chord], beats: float, at: float) -> Chord:
    return chords[min(max(int(at / beats + EPS), 0), len(chords) - 1)]


def strong(at: float, beats: float, metre: str) -> bool:
    """Whether a beat of a bar is one the ear leans on (STRONG)."""
    return any(abs((at % beats) - each) < EPS for each in STRONG[metre])


def must_be_on(start: float, length: float, beats: float, metre: str) -> bool:
    """Whether a note must be a note of the chord (or an appoggiatura resolving by step at once): one longer than a beat,
    or any note on a strong beat."""
    return length > BEAT + EPS or strong(start, beats, metre)


def resting(cell: Cell, beats: float, metre: str) -> tuple[bool, ...]:
    """Which notes of a rhythm the writer puts on the chord: every note `must_be_on` it, and the first, the one before a
    rest and the last (so that each unit begins and ends on the chord)."""
    out = []
    for index, (at, length) in enumerate(cell):
        after = cell[index + 1][0] if index + 1 < len(cell) else None
        out.append(index == 0 or after is None or must_be_on(at, length, beats, metre) or after - (at + length) > EPS)
    return tuple(out)


def _quick(lengths) -> int:
    return sum(1 for length in lengths if 0 < length < 1)


def _count(lengths) -> int:
    return sum(1 for length in lengths if length > 0)


def cells(metre: str, beats: float, unit: int, dense: bool, bar_s: float) -> dict[str, list[Cell]]:
    """The rhythms a theme's units may have, by what each unit is: motif, answer, half close, drive, approach, last. A busy
    theme takes the busier half of the rhythms there are, a broad one the broader half (at least three notes to a bar
    where a bar is long). A fast bar has no run of quick notes nobody could sing, and no sixteenth quicker than an eighth
    of a second; in a slow bar a note of a beat counts as long."""
    beat_s = bar_s / beats

    def fit(bar) -> bool:
        if bar_s < 1.7 and _quick(bar) > 2:
            return False
        if any(0 < length < .5 for length in bar) and 0.25 * beat_s < 0.12:
            return False
        if bar_s >= 3.2 and not dense and _count(bar) < 3:
            return False
        return True
    def moves(bar) -> bool:
        """Whether a bar has a note on a weak beat, where a note may pass or turn: a bar of strong beats alone can only
        leap from one note of the chord to another, a bugle call and not a tune."""
        return any(not strong(at, beats, metre) and length <= BEAT + EPS for at, length in laid(bar)[1:])
    long_note = 1.0 if beat_s >= 0.9 else 1.5
    motifs = [bar for bar in _MOTIF[metre] + _MOVING[metre] if fit(bar) and max(bar) >= long_note - EPS and max(bar) < 3]
    motifs = [bar for bar in motifs if moves(bar)] or motifs
    moving = [bar for bar in _MOTIF[metre] + _MOVING[metre] if fit(bar)]
    moving = [bar for bar in moving if moves(bar)] or moving

    def mine(bars):
        """The busier half (or the broader half) of some rhythms, by how many notes each has."""
        ranked = sorted(bars, key=lambda bar: (-_count(bar) if dense else _count(bar), bars.index(bar)))
        keep = max((len(ranked) + 1) // 2, 2)
        edge = _count(ranked[min(keep, len(ranked)) - 1])
        return [bar for bar in ranked if (_count(bar) >= edge if dense else _count(bar) <= edge)]
    motif = mine(motifs) or motifs
    answer = [bar for bar in mine(moving) if [length for length in bar if length > 0][-1] >= 1.0 - EPS] or moving
    drive = [bar for bar in moving if bar[0] > 0 and bar[-1] > 0 and max(bar) < 3]
    if unit == 1:
        return {"motif": [laid(bar) for bar in motif], "answer": [laid(bar) for bar in answer], "half": [laid(bar) for bar in _HALF[metre]],
                "drive": [laid(bar) for bar in drive], "last": [laid(_LAST[metre])]}
    # Where a unit is two bars, a motif is a bar that moves and a bar that rests on a long note; an answer the same; a
    # half close a broad bar and a long note with a breath; a drive two bars that move on without a breath.
    ends = list(_HALF[metre])
    broad = [bar for bar in moving if _count(bar) <= 3] or moving

    def two(first, second) -> Cell:
        return laid(first) + laid(second, beats)
    return {"motif": [two(first, second) for first in motif for second in ends[:3]],
            "answer": [two(first, second) for first in answer for second in ends],
            "half": [two(first, second) for first in broad for second in ends[:2]],
            "drive": [two(first, second) for first in drive for second in broad if second[0] > 0 and second[-1] > 0 and max(second) < 3],
            "approach": [laid(bar) for bar in _APPROACH[metre]], "last": [laid(_LAST[metre])]}


# ---------------------------------------------------------------------------------------------------------------------
# The motif
# ---------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Motif:
    """A song's identity: a rhythm, which of its notes are notes of the chord, and its shape: each note's step over the
    root of the chord under its bar."""
    cell: Cell
    rests: tuple[bool, ...]
    shape: tuple[int, ...]

    @property
    def moves(self) -> tuple[int, ...]:
        return tuple(after - before for before, after in zip(self.shape, self.shape[1:]))

    @property
    def leap(self) -> int:
        return max((move for move in self.moves), key=abs, default=0)

    @property
    def profile(self) -> tuple[int, int]:
        """What the ear keeps of a motif's shape: which way its widest move goes, and whether it is a leap or a skip."""
        leap = self.leap
        return ((leap > 0) - (leap < 0), 1 if abs(leap) >= 3 else 0)


CHORD = (-5, -3, 0, 2, 4, 7, 9)                 # the notes of a chord counted from its root, an octave either way


def figure_ok(steps: list[int], ons: list[bool], index: int) -> bool:
    """Whether a note off the chord at `index` (`ons` says which notes are on their chords) passes or turns as the rule
    allows: a passing note, reached by step and left by step the same way, in a run of such notes going one way from a
    note of the chord to another; or a neighbour, a step away from a note of the chord and straight back to it."""
    if index == 0 or index + 1 >= len(steps):
        return False
    into, out_of = steps[index] - steps[index - 1], steps[index + 1] - steps[index]
    if abs(into) != 1 or abs(out_of) != 1:
        return False
    if out_of == -into:
        return ons[index - 1] and ons[index + 1] and steps[index - 1] == steps[index + 1]
    back = index - 1
    while back > 0 and not ons[back]:
        if steps[back] - steps[back - 1] != into:
            return False
        back -= 1
    ahead = index + 1
    while ahead < len(steps) - 1 and not ons[ahead]:
        if steps[ahead + 1] - steps[ahead] != into:
            return False
        ahead += 1
    return ons[back] and ons[ahead]




def _shape_ok(shape: tuple[int, ...], rests: tuple[bool, ...], cell: Cell) -> bool:
    """A motif's shape: at most one leap (a fourth to a sixth), landing on a note of the chord and left by step the other
    way inside the motif; at most two skips of a third; at least one of the two, so that it is more than a scale;
    every other move a step or (once) the note again; no wider than a sixth; every note off the chord on a weak beat, a
    passing note or a neighbour (`figure_ok`)."""
    moves = [after - before for before, after in zip(shape, shape[1:])]
    leaps = [index for index, move in enumerate(moves) if abs(move) >= 3]
    skips = sum(1 for move in moves if abs(move) == 2)
    if len(leaps) > 1 or skips > 2 or not (leaps or skips) or any(abs(move) > 5 for move in moves) \
            or sum(1 for move in moves if move == 0) > 1:
        return False
    for at in leaps:
        if shape[at + 1] % 7 not in (0, 2, 4):
            return False
        if at + 1 >= len(moves) or moves[at + 1] != (-1 if moves[at] > 0 else 1):
            return False                                # (filled in inside the motif: what follows it begins on the chord)
    if max(shape) - min(shape) > 5:
        return False
    ons = [step % 7 in (0, 2, 4) for step in shape]
    for index, step in enumerate(shape):
        if not ons[index] and (rests[index] or not figure_ok(list(shape), ons, index)):
            return False
    return True


@lru_cache(maxsize=None)
def motif_shapes(cell: Cell, rests: tuple[bool, ...]) -> tuple[tuple[float, tuple[int, ...]], ...]:
    """Every shape a rhythm can carry as a motif (`_shape_ok`), each with what it costs (`_shape_cost`), cheapest first:
    its resting notes on notes of a chord counted from its root, any other note on the chord or passing."""
    out: dict[tuple[int, ...], float] = {}

    def lay(chosen: list[int], leaps: int, skips: int, again: int) -> None:
        index = len(chosen)
        if index == len(cell):
            shape = tuple(chosen)
            if _shape_ok(shape, rests, cell):
                out[shape] = _shape_cost(shape, cell)
            return
        if index == 0:
            for step in CHORD:
                if -3 <= step <= 4:
                    lay([step], 0, 0, 0)
            return
        before = chosen[-1]
        for step in range(before - 5, before + 6):
            move = abs(step - before)
            leap, skip, same = move >= 3, move == 2, move == 0
            if leaps + leap > 1 or skips + skip > 2 or again + same > 1:
                continue
            if (rests[index] or leap) and step % 7 not in (0, 2, 4):
                continue
            lay(chosen + [step], leaps + leap, skips + skip, again + same)
    lay([], 0, 0, 0)
    return tuple(sorted(((cost, shape) for shape, cost in out.items()), key=lambda each: (each[0], each[1])))


def _shape_cost(shape: tuple[int, ...], cell: Cell) -> float:
    """What a motif's shape costs, the most characteristic and singable the least: one leap of a fourth or a fifth, early,
    from a note of the chord, going up and filled in coming down; a passing note in it; its long note the root or the
    fifth. A motif of skips alone (a chord broken) costs more than one with a leap."""
    moves = [after - before for before, after in zip(shape, shape[1:])]
    leaps = [index for index, move in enumerate(moves) if abs(move) >= 3]
    if leaps:
        at = leaps[0]
        leap = moves[at]
        cost = {3: 0.0, 4: 0.05, 5: 0.35}[abs(leap)]
        cost += (0.0, 0.1, 0.3)[min(at, 2)] + (0.2 if at == len(moves) - 1 and len(moves) > 1 else 0.0)
        cost += 0.0 if leap > 0 else 0.2
        cost += 0.4 if shape[at] % 7 not in (0, 2, 4) else 0.0
    else:
        cost = 0.45
    cost += 0.15 * sum(1 for move in moves if abs(move) == 2)
    cost += 0.3 * sum(1 for move in moves if move == 0)
    cost += 0.15 if all(step % 7 in (0, 2, 4) for step in shape) else 0.0
    cost += 0.1 * max(3 - len(shape), 0)
    longest = max(range(len(cell)), key=lambda index: cell[index][1])
    cost += 0.0 if shape[longest] % 7 in (0, 4) else 0.05
    return cost


# ---------------------------------------------------------------------------------------------------------------------
# A theme
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Theme:
    notes: list[Note]
    bars: int
    unit: int                                   # bars to a unit: one, or two where the bars are short
    beats: float
    motif: Motif
    rhythms: dict[str, Cell]                    # the rhythm of each kind of unit it has (motif, answer, half, drive, approach, last)
    units: list[tuple[str, float, float]] = field(default_factory=list)     # (what each unit is, where it begins, how long it is)
    peak: int = 0
    start: int = 0
    home: int = 0

    @property
    def low(self) -> int:
        return min(note[2] for note in self.notes)

    @property
    def high(self) -> int:
        return max(note[2] for note in self.notes)

    @property
    def length(self) -> float:
        return self.bars * self.beats

    def phrases(self) -> list[tuple[float, float]]:
        """Its two halves, each from its first beat to the end of its last unit."""
        half = self.length / 2.0
        return [(0.0, half), (half, self.length)]

    def cut(self, first: float, last: float) -> list[Note]:
        """Its notes from one beat to another, counted from the first."""
        return [(start - first, length, step, weight) for start, length, step, weight in self.notes if first - EPS <= start < last - EPS]

    def statements(self) -> list[tuple[float, float]]:
        """Where the motif is said in it: (beat it begins on, beat it ends on)."""
        return [(start, start + long) for what, start, long in self.units if what in ("motif", "sequence", "return")]


def octaves(theme: Theme, count: int) -> Theme:
    """A theme moved bodily by whole octaves (everything about it is in steps of the scale, so nothing else changes)."""
    move = 7 * count
    return Theme(notes=[(start, length, step + move, weight) for start, length, step, weight in theme.notes], bars=theme.bars, unit=theme.unit,
                 beats=theme.beats, motif=theme.motif, rhythms=theme.rhythms, units=list(theme.units), peak=theme.peak + move,
                 start=theme.start + move, home=theme.home + move)


def middle(theme: Theme) -> float:
    """The middle of a theme's notes, each counted for as long as it sounds."""
    total = sum(note[1] for note in theme.notes)
    return sum(note[2] * note[1] for note in theme.notes) / total


def place(motif: Motif, chords: list[Chord], at: float, beats: float, near: int) -> list[tuple[float, float, int, bool]]:
    """The motif said from beat `at`: each bar's notes over the root of that bar's chord, the first note in the octave
    nearest `near`, and across a bar line to another chord in the octave that keeps the motif's own interval nearest."""
    out: list[tuple[float, float, int, bool]] = []
    bar_before, rel_before = None, 0
    octave = 0
    for (on, length), rel, rest in zip(motif.cell, motif.shape, motif.rests):
        bar = int((at + on) / beats + EPS)
        root = chords[min(bar, len(chords) - 1)].root
        if bar_before is None:
            octave = round((near - (root + rel)) / 7.0)
        elif bar != bar_before:
            want = out[-1][2] + (rel - rel_before)
            octave = round((want - (root + rel)) / 7.0)
        out.append((at + on, length, root + rel + 7 * octave, rest))
        bar_before, rel_before = bar, rel
    return out


def _local(notes: list, scale, chords, beats, before: list) -> bool:
    """A unit's notes, joined to the notes before them (`before`, the last one or two), against the rules of a line: no
    leap over a sixth (an octave across a breath), a leap of a fourth or more left by step the other way (also where the
    leap is the last move before the unit), no augmented second or tritone between two notes."""
    line = list(before[-2:]) + list(notes)
    first = len(line) - len(notes)
    for index in range(max(first, 1), len(line)):
        a, b = line[index - 1], line[index]
        gap = b[0] - (a[0] + a[1])
        leap = b[2] - a[2]
        if abs(leap) > (7 if gap >= BEAT - EPS else 5):
            return False
        span = abs(semitone(scale, chord_under(chords, beats, b[0]), b[2]) - semitone(scale, chord_under(chords, beats, a[0]), a[2]))
        if gap < BEAT - EPS and (span == 6 or (abs(leap) == 1 and span == 3) or span in (10, 11, 13, 14)):
            return False
        if index >= 2 and line[index - 2][2] == a[2] == b[2]:
            return False                                # no note said three times running
        if index >= 2:
            c = line[index - 2]
            before_leap = a[2] - c[2]
            if abs(before_leap) >= 3 and a[0] - (c[0] + c[1]) < BEAT - EPS and gap < BEAT - EPS and leap != (-1 if before_leap > 0 else 1):
                return False
    return True


def _walk(rng: random.Random, cell: Cell, flags: tuple[bool, ...], chords: list[Chord], beats: float, at: float, context: list,
          reach: int, low: int, high: int, lean: int, scale, last=None, peak: int | None = None, cap: int | None = None,
          then: list | None = None, pull: float = 0.6, budget: int = 500) -> list[tuple[float, float, int, bool]] | None:
    """A unit's notes over a rhythm, note by note: a resting note on a note of the chord under it, any other note on the
    chord, passing or a neighbour (`figure_ok`); mostly steps and thirds, the way `lean` points by choice; the first note within `reach` steps of the last note of `context` (the notes before it).
    `last` says what its last note must be (a test on the step), `peak` a top it must reach once, on a resting note of a
    beat or more, `cap` a step every note stays under, `then` notes already written that follow it, which it must join
    well; `pull` how much a move against `lean` costs. None where nothing fits within `budget` tries."""
    count = len(cell)
    top = high if cap is None else min(high, cap - 1)
    tried = [0]
    before = context[-1][2]
    # Whether the note before this unit was reached by a leap it has not yet been left from.
    owed = 0
    if len(context) >= 2 and abs(context[-1][2] - context[-2][2]) >= 3 \
            and context[-1][0] - (context[-2][0] + context[-2][1]) < BEAT - EPS and at + cell[0][0] - (context[-1][0] + context[-1][1]) < BEAT - EPS:
        owed = -1 if context[-1][2] > context[-2][2] else 1

    def is_on(index: int, step: int) -> bool:
        return step % 7 in tones(chord_under(chords, beats, at + cell[index][0]))
    earlier = [note[2] for note in context[-2:]]

    def options(index: int, steps: list[int]) -> list[int]:
        previous = steps[-1] if steps else before
        line = earlier + steps
        out = []
        for step in range(max(low, previous - 5), min(top, previous + 5) + 1):
            move = step - previous
            if not steps:
                if abs(move) > reach or (owed and move != owed):
                    continue
            on = is_on(index, step)
            if (flags[index] or index == count - 1) and not on:
                continue
            if not on and abs(move) != 1:
                continue                                    # a note off the chord is reached by step
            if steps and not is_on(index - 1, steps[-1]):
                # ...and left by step: on the same way (passing), or straight back to the note of the chord (a neighbour).
                into = steps[-1] - (steps[-2] if len(steps) >= 2 else before)
                if not (move == into or (move == -into and on and len(line) >= 2 and step == line[-2])):
                    continue
            if len(steps) >= 2 and abs(steps[-1] - steps[-2]) >= 3 and move != (-1 if steps[-1] > steps[-2] else 1):
                continue                                    # a leap is left by step the other way
            if len(steps) == 1 and abs(steps[0] - before) >= 3 and move != (-1 if steps[0] > before else 1):
                continue
            if len(line) >= 2 and move == 0 and line[-1] == line[-2]:
                continue                                    # no note said three times running
            out.append(step)
        weigh = {0: 1.2, 1: 0.0, 2: 0.35, 3: 1.1, 4: 1.5, 5: 2.2}

        def cost(step: int) -> float:
            move = step - previous
            return weigh[abs(move)] + (0.0 if move * lean > 0 else pull * 0.5 if move == 0 else pull) + rng.random() * 0.9
        return sorted(out, key=cost)

    def search(steps: list[int]) -> list[int] | None:
        if tried[0] > budget:
            return None
        tried[0] += 1
        index = len(steps)
        if index == count:
            if last is not None and not last(steps[-1]):
                return None
            if peak is not None:
                tops = [each for each, step in enumerate(steps) if step == peak]
                if max(steps) != peak or len(tops) != 1 or not flags[tops[0]] or cell[tops[0]][1] < BEAT - EPS:
                    return None
            notes = [(at + on, length, step, rest) for (on, length), step, rest in zip(cell, steps, flags)]
            ons = [is_on(each, step) for each, step in enumerate(steps)]
            if not all(ons[each] or figure_ok(steps, ons, each) for each in range(count)):
                return None
            if not _local(notes, scale, chords, beats, context):
                return None
            if then and not _local(then, scale, chords, beats, list(context) + notes):
                return None
            return steps
        for step in options(index, steps)[:4]:
            if peak is not None and step > peak:
                continue
            made = search(steps + [step])
            if made is not None:
                return made
        return None
    steps = search([])
    if steps is None:
        return None
    return [(at + on, length, step, rest) for (on, length), step, rest in zip(cell, steps, flags)]


def faults(notes: list[Note], chords: list[Chord], beats: float, scale: tuple[int, ...], metre: str, wide: int = WIDE) -> list[str]:
    """What a tune does against the rules of a singable line, each fault in words; nothing where it is sound.

    - a note longer than a beat, or on a strong beat, is a note of the chord under it, or an appoggiatura that goes by step
      to a note of the chord on the very next note;
    - any other note off the chord (on a weak beat, a beat or less) passes or turns (`figure_ok`), with no breath about it;
    - no note is said three times running;
    - a leap of a fourth or more is left by step the other way; nothing leaps more than a sixth (an octave across a breath);
    - no augmented second, tritone or seventh between two notes;
    - the whole lies within a tenth."""
    out: list[str] = []
    if not notes:
        return ["no notes"]
    steps = [note[2] for note in notes]
    ons = [note[2] % 7 in tones(chord_under(chords, beats, note[0])) for note in notes]
    for index, (start, length, step, _) in enumerate(notes):
        chord = chord_under(chords, beats, start)
        after = notes[index + 1] if index + 1 < len(notes) else None
        before = notes[index - 1] if index else None
        joined = after is not None and after[0] - (start + length) < EPS
        if not ons[index]:
            if must_be_on(start, length, beats, metre):
                if not (joined and abs(after[2] - step) == 1 and ons[index + 1]):
                    out.append("a note of %g beats off the chord at beat %g, long or on a strong beat, not resolving at once" % (length, start))
            elif not (joined and before is not None and start - (before[0] + before[1]) < EPS and figure_ok(steps, ons, index)):
                out.append("a note off the chord that neither passes nor turns at beat %g" % start)
        if index >= 2 and steps[index - 2] == steps[index - 1] == step:
            out.append("the same note three times running at beat %g" % start)
        if after is not None:
            leap = after[2] - step
            apart = after[0] - (start + length)
            if abs(leap) > (7 if apart >= BEAT - EPS else 5):
                out.append("a leap of %d steps at beat %g" % (leap, after[0]))
            elif abs(leap) >= 3 and index + 2 < len(notes) and apart < BEAT - EPS:
                then, gap = notes[index + 2][2] - after[2], notes[index + 2][0] - (after[0] + after[1])
                if gap < BEAT - EPS and then != (-1 if leap > 0 else 1):
                    out.append("a leap of %d steps not left by step the other way at beat %g" % (leap, after[0]))
            span = abs(semitone(scale, chord_under(chords, beats, after[0]), after[2]) - semitone(scale, chord, step))
            if apart < BEAT - EPS and (span == 6 or (abs(leap) == 1 and span == 3) or span in (10, 11, 13, 14)):
                out.append("an awkward interval (%d semitones) at beat %g" % (span, after[0]))
    span = max(steps) - min(steps)
    if span > wide:
        out.append("%d steps from its lowest note to its highest" % span)
    return out


def step_share(notes: list[Note]) -> float:
    """The share of a tune's moves from one note to the next that are steps (a breath of a beat or more parts two phrases,
    and the move across it is not counted)."""
    moves = [after[2] - before[2] for before, after in zip(notes, notes[1:]) if after[0] - (before[0] + before[1]) < BEAT - EPS]
    return sum(1 for move in moves if abs(move) == 1) / len(moves) if moves else 0.0


def singable(theme: Theme) -> float:
    """How far a theme is from one a listener sings back, 0 the nearest: counted on paper, for choosing among a take's own
    tries and for nothing else. Most moves are steps; the leaps are the motif's own and few others; few notes are said
    twice running; the tune has room, and its units join smoothly."""
    steps = [after[2] - before[2] for before, after in zip(theme.notes, theme.notes[1:])]
    if not steps:
        return 99.0
    by_step = step_share(theme.notes)
    again = sum(1 for move in steps if move == 0) / len(steps)
    leaps = sum(1 for move in steps if abs(move) >= 3)
    cost = 10.0 * max(0.55 - by_step, 0.0) + 25.0 * max(0.4 - by_step, 0.0) + 8.0 * max(again - 0.12, 0.0) + 1.2 * max(leaps - 4, 0)
    cost += 2.0 if theme.high - theme.low < 5 else 0.0
    edges = [start for _, start, _ in theme.units[1:]]
    for edge in edges:
        before = [note for note in theme.notes if note[0] < edge - EPS][-1:]
        after = [note for note in theme.notes if note[0] >= edge - EPS][:1]
        if before and after and abs(after[0][2] - before[0][2]) >= 4 and after[0][0] - (before[0][0] + before[0][1]) < BEAT - EPS:
            cost += 0.6
    return cost


def _period(rng: random.Random, motif: Motif, rhythm: dict[str, Cell], chords: list[Chord], scale, metre: str, beats: float, unit: int,
            up: bool, avoid: int | None, near: int, loose: bool = False) -> Theme | None:
    """One try at a period over `chords`. The motif's three statements come first: its first note near the step `near`,
    the sequence and the return each in an octave that keeps the three close (`statements`). Then the room the theme has
    (`_room`): a tenth, its home, and a note of the high point's chord over everything before it. Then the units between, in
    order: the answer leading into the sequence, the half close, the high point, the drive, home (`_between`). Several
    placements of the statements are tried; None where none comes out. `loose` lets the drive end anywhere within a fourth
    of home."""
    whole = unit * beats
    tried = 0
    for said in statements(motif, chords, beats, whole, near, avoid):
        fits = _room(said, chords, beats, whole, up)
        if fits is None:
            continue
        tried += 1
        made = _between(rng, said, fits, motif, rhythm, chords, scale, metre, beats, unit, loose)
        if made is not None:
            return made
        if tried >= 4:
            break
    FAILED["room" if not tried else "between"] += 1
    return None


def statements(motif: Motif, chords: list[Chord], beats: float, whole: float, near: int, avoid: int | None):
    """The ways the motif's three statements can lie (the first unit's, the third's, the fifth's), the most compact first:
    the first's first note near `near` (or an octave either way), each later one in either of the two octaves nearest."""
    out = []
    for start in (near, near - 7, near + 7):
        first = place(motif, chords, 0.0, beats, start)
        if avoid is not None and first[0][2] % 7 == avoid % 7:
            return []
        thirds = sorted((place(motif, chords, 2 * whole, beats, first[-1][2] + 7 * octave) for octave in (-1, 0, 1)),
                        key=lambda each: abs(each[0][2] - first[-1][2]))[:2]
        fifths = sorted((place(motif, chords, 4 * whole, beats, first[0][2] + 7 * octave) for octave in (-1, 0, 1)),
                        key=lambda each: abs(each[0][2] - first[0][2]))[:2]
        for third in thirds:
            for fifth in fifths:
                steps = [note[2] for each in (first, third, fifth) for note in each]
                out.append((max(steps) - min(steps) + 0.3 * abs(start - near) / 7.0, (first, third, fifth)))
    out.sort(key=lambda each: each[0])
    return [said for _, said in out]


def _room(said, chords: list[Chord], beats: float, whole: float, up: bool) -> tuple[int, int, int, int] | None:
    """The theme's lowest and highest steps, its home and the least its high point can be, around three statements; None
    where they do not fit. The theme lies within a tenth; the high point is a note of its chord over the statements, by a
    third at most; home is a key note in the tenth the drive can come down to: the lowest (in reach of the statements) or,
    `up`, the highest under the high point."""
    steps = [note[2] for each in said for note in each]
    bottom, top = min(steps), max(steps)
    heard = {step % 7 for bar in (int(5 * whole / beats + EPS), int((6 * whole - EPS) / beats)) for step in chords[min(bar, len(chords) - 1)].steps}
    least = next((step for step in range(top + 1, top + 4) if step % 7 in heard), None)
    if least is None or least - bottom > WIDE:
        return None
    choices = []
    for low in range(least - WIDE, bottom + 1):
        high = low + WIDE
        for home in range(7 * -(-low // 7), high, 7):
            if home >= bottom - 4 and home < least and (home >= low + 1 or home == low):
                choices.append((low, high, home, least))
    if not choices:
        return None
    if up:
        return max(choices, key=lambda each: (each[2], -abs(each[1] - least)))
    return min(choices, key=lambda each: (each[2], abs(each[0] - min(each[2] - 1, bottom))))


def _between(rng: random.Random, said, fits, motif: Motif, rhythm: dict[str, Cell], chords: list[Chord], scale, metre: str,
             beats: float, unit: int, loose: bool = False) -> Theme | None:
    """The units between the motif's statements, and the end, written in order; None where one does not come out."""
    whole = unit * beats
    flags = {kind: resting(cell, beats, metre) for kind, cell in rhythm.items()}
    (first, third, fifth), (low, high, home, least) = said, fits
    ceiling = max(note[2] for each in said for note in each)
    notes = list(first)
    told = [("motif", 0.0, whole)]
    # The answer: towards the sequence (against the motif's way where it is near), ending on a long note from which the
    # sequence follows smoothly, no higher than the statements.
    goal = third[0][2]
    net = first[-1][2] - first[0][2]
    lean = (1 if goal > notes[-1][2] else -1) if abs(goal - notes[-1][2]) > 2 else (-1 if net > 0 else 1 if net < 0 else 1)
    answer = _walk(rng, rhythm["answer"], flags["answer"], chords, beats, whole, notes, 2, low, ceiling, lean, scale,
                   last=lambda step: 1 <= abs(step - goal) <= 2 or (abs(step - goal) == 3 and step % 7 == goal % 7), then=third)
    if answer is None or not _local(third, scale, chords, beats, notes + answer):
        FAILED["answer"] += 1
        return None
    notes += answer + third
    told += [("answer", whole, whole), ("sequence", 2 * whole, whole)]
    # The half close: a long note of the chord that is not the key note, and a breath; the return follows it.
    goal = fifth[0][2]
    half = _walk(rng, rhythm["half"], flags["half"], chords, beats, 3 * whole, notes, 2, low, ceiling, 1 if goal > notes[-1][2] else -1, scale,
                 last=lambda step: step % 7 != 0 and abs(step - goal) <= 4, then=fifth)
    if half is None or not _local(fifth, scale, chords, beats, notes + half):
        FAILED["half"] += 1
        return None
    notes += half + fifth
    told += [("half close", 3 * whole, whole), ("return", 4 * whole, whole)]
    # The high point: higher than anything before it, once, on a note of a beat or more.
    so_far = max(note[2] for note in notes)
    sixth = None
    for peak in range(max(so_far + 1, least), min(so_far + 3, high) + 1):
        sixth = _walk(rng, rhythm["answer"], flags["answer"], chords, beats, 5 * whole, notes, 3, low, high, 1, scale, peak=peak)
        if sixth is not None:
            break
    if sixth is None:
        FAILED["high point"] += 1
        return None
    peak = max(note[2] for note in sixth)
    notes += sixth
    told.append(("high point", 5 * whole, whole))
    # The drive: down from the high point to a step or a third from home (or to its fifth), under the high point all the
    # way. (Over the fourth's chord, dorian's way home, no note of the chord is a step from the key note.)
    if loose:
        ends = lambda step: abs(step - home) <= 3 or step - home in (4, -4)     # noqa: E731
    elif unit == 1:
        ends = lambda step: 1 <= abs(step - home) <= 2 or step - home in (4, -3)     # noqa: E731
    else:
        ends = lambda step: abs(step - home) <= 4                               # noqa: E731
    drive = _walk(rng, rhythm["drive"], flags["drive"], chords, beats, 6 * whole, notes, 2, low, high, -1 if home < notes[-1][2] else 1,
                  scale, last=ends, cap=peak, pull=1.6)
    if drive is None:
        FAILED["drive"] += 1
        return None
    notes += drive
    told.append(("drive", 6 * whole, whole))
    last_at = (len(chords) - 1) * beats
    if unit == 2:
        approach = _walk(rng, rhythm["approach"], flags["approach"], chords, beats, 7 * whole, notes, 2, low, high,
                         -1 if home < notes[-1][2] else 1, scale, last=lambda step: 1 <= abs(step - home) <= 2 or step - home in (4, -3), cap=peak,
                         pull=1.6)
        if approach is None:
            FAILED["approach"] += 1
            return None
        notes += approach
        told.append(("approach", 7 * whole, beats))
    close = [(last_at + on, length, home, True) for on, length in rhythm["last"]]
    if not _local(close, scale, chords, beats, notes):
        FAILED["close"] += 1
        return None
    notes += close
    told.append(("close", last_at, beats))
    weighted = []
    for at, length, step, rest in notes:
        weight = 0.62 + (0.1 if any(abs((at % beats) - each) < EPS for each in STRONG[metre]) else 0.0) + (0.06 if rest else 0.0) \
            + (0.12 if step == peak else 0.0)
        weighted.append((round(at, 4), length, step, round(min(weight, 1.0), 3)))
    return Theme(notes=weighted, bars=len(chords), unit=unit, beats=beats, motif=motif, rhythms=dict(rhythm), units=told, peak=peak,
                 start=weighted[0][2], home=home)


def _fits(motif: Motif, chords: list[Chord], beats: float, whole: float) -> bool:
    """Whether a motif said three times over these chords (the first unit's, the third's and the fifth's), each time in the
    octave nearest the others, leaves room in a tenth for a high point over all three."""
    first = place(motif, chords, 0.0, beats, 2)
    pool = [note[2] for note in first]
    for at, target in ((2 * whole, first[-1][2]), (4 * whole, first[0][2])):
        made = [place(motif, chords, at, beats, target + 7 * octave) for octave in (-1, 0, 1)]
        best = min(made, key=lambda each: max(pool + [note[2] for note in each]) - min(pool + [note[2] for note in each]))
        pool += [note[2] for note in best]
    return max(pool) - min(pool) <= WIDE - 1


def theme(rng: random.Random, chords: list[Chord], scale: tuple[int, ...], metre: str, beats: float, unit: int, bpm: float,
          dense: bool, up: float, near: int, avoid: int | None = None, shares: dict[str, Cell] | None = None,
          unlike: tuple[Motif, ...] = (), contrast: Motif | None = None, tries: int = 80, enough: int = 6) -> Theme:
    """A theme over `chords`: a period with no fault (`faults`), the most singable (`singable`) of the first `enough` that
    come out. `dense` says whether it is the busy theme of its song or the broad one; `up` how likely it is to come home to
    the key note over its motif (else under it); `near` the step its motif begins near; `avoid` a degree it does not begin
    on (the other theme's); `shares` the rhythms of the other theme's drive and approach, which this one comes home on
    too; `unlike` motifs it must not have (an earlier take's); `contrast` the other theme's motif, whose rhythm this one's
    is not and whose shape it does not share (the way its widest move goes, and whether that is a leap or a skip).

    Where nothing comes out, it tries again with one thing let go at a time, in this order: the most singable motifs
    first (all of them, drawn at random); the contrast's shape (its rhythm is still another); the degree it does not begin
    on; with twice the tries, where the drive ends (anywhere within a fourth of home); and last, the other density's
    rhythms (a broad theme's few notes, all on the chord, cannot always come down over one chord held three bars). A theme
    that does not come out after all of that is an error."""
    whole = unit * beats
    rounds = [(True, True, True, False, dense), (False, True, True, False, dense), (False, False, True, False, dense),
              (False, False, False, False, dense), (False, False, False, True, dense), (False, False, False, True, not dense)]
    for best_first, keep_shape, keep_degree, loose, busy in rounds:
        options = cells(metre, beats, unit, busy, beats * 60.0 / bpm)
        motifs: list[tuple[float, Motif]] = []
        for cell in options["motif"]:
            flags = resting(cell, beats, metre)
            for cost, shape in motif_shapes(cell, flags)[:14 if best_first else 40]:
                motif = Motif(cell, flags, shape)
                if motif in unlike or not _fits(motif, chords, beats, whole):
                    continue
                if contrast is not None and (cell == contrast.cell or (keep_shape and motif.profile == contrast.profile)):
                    continue
                motifs.append((cost + rng.random() * 0.8, motif))
        if not motifs:
            continue
        motifs.sort(key=lambda each: each[0])
        found: list[tuple[float, Theme]] = []
        for attempt in range(tries * (2 if loose else 1)):
            motif = motifs[min(attempt // 4, len(motifs) - 1)][1] if best_first else rng.choice(motifs)[1]
            rhythm = {"motif": motif.cell}
            answers = [cell for cell in options["answer"] if cell != motif.cell] or options["answer"]
            rhythm["answer"] = rng.choice(answers)
            rhythm["half"] = rng.choice(options["half"])
            rhythm["drive"] = shares["drive"] if shares else rng.choice(options["drive"])
            if unit == 2:
                rhythm["approach"] = shares["approach"] if shares and "approach" in shares else rng.choice(options["approach"])
            rhythm["last"] = options["last"][0]
            made = _period(rng, motif, rhythm, chords, scale, metre, beats, unit, rng.random() < up, avoid if keep_degree else None,
                           near + rng.choice((-1, 0, 0, 1)), loose)
            if made is None:
                continue
            if faults(made.notes, chords, beats, scale, metre):
                FAILED["faults"] += 1
                continue
            if step_share(made.notes) < 0.35 and not loose:
                FAILED["few steps"] += 1
                continue                                        # (a tune of leaps between notes of the chord is a bugle call)
            found.append((singable(made), made))
            if len(found) >= enough:
                break
        if found:
            return min(found, key=lambda each: each[0])[1]
    raise ValueError("No period came out over these %d bars in %s" % (len(chords), metre))


def plain(theme: Theme) -> list[Note]:
    """A theme as it is hummed: its quick notes off the beat left out, each taken up into the note before it, except where
    that would leave a leap wider than a fifth between the notes either side of it. What a single player has in a song's
    valley."""
    notes = theme.notes
    out: list[list] = []
    for index, (start, length, step, weight) in enumerate(notes):
        after = notes[index + 1] if index + 1 < len(notes) else None
        short = length < BEAT - EPS and out and abs(out[-1][0] + out[-1][1] - start) < EPS
        off = abs(start % theme.beats) > EPS and abs(start % 1.0) > EPS
        if short and off and (after is None or abs(after[2] - out[-1][2]) <= 4):
            out[-1][1] += length
        else:
            out.append([start, length, step, weight])
    return [tuple(note) for note in out]


# ---------------------------------------------------------------------------------------------------------------------
# The line under a theme
# ---------------------------------------------------------------------------------------------------------------------
def on_chord(start: float, length: float, beats: float, metre: str) -> bool:
    """Whether a note of the line under a tune must be a note of the chord: by the tune's own rule (`must_be_on`)."""
    return must_be_on(start, length, beats, metre)


def _clash(scale, chord_a: Chord, step_a: int, chord_b: Chord, step_b: int) -> bool:
    """Whether two steps sound a second or a seventh apart."""
    gap = abs(semitone(scale, chord_a, step_a) - semitone(scale, chord_b, step_b)) % 12
    return gap in (1, 2, 10, 11)


def counter(theme: Theme, chords: list[Chord], scale: tuple[int, ...], metre: str) -> list[Note]:
    """The line under a theme, written against it.

    Bar by bar it holds a note of the chord while the tune moves: a third to an octave and a third under the tune's lowest
    note there, the chord's third by choice (then its fifth, then its root), not the octave of a note the tune holds, and
    near the note it held before. Where the tune holds a note of a beat and a half or more, or breathes, it moves: by step
    towards the note it holds in the next bar, or under the note it holds and back. At the two cadences (the half close
    and the last two bars) it goes with the tune, a third or a sixth under it, whichever is a note of the chord and nearer
    where it was. Whatever then fails `counter_faults` is put right by `_mended`."""
    beats, bars, notes = theme.beats, theme.bars, theme.notes
    pulse = 0.5 if metre == "6/8" else 1.0
    cadence: set[int] = {bars - 2, bars - 1}
    for what, start, long in theme.units:
        if what == "half close":
            cadence.add(int((start + long) / beats + EPS) - 1)

    def in_bar(bar: int) -> list[Note]:
        return [note for note in notes if bar * beats - EPS <= note[0] < (bar + 1) * beats - EPS]

    def clear(step: int, start: float, length: float) -> bool:
        return not _note_faults(notes, (start, length, step, 0.6), chords, scale, beats, metre)
    holds: list[int] = []
    for bar in range(bars):
        mine = in_bar(bar) or [note for note in notes if note[0] < bar * beats][-1:]
        floor = min(note[2] for note in mine)
        chord = chords[bar]
        long_ones = {note[2] % 7 for note in mine if note[1] >= 1.5 - EPS}
        reach = [step for step in range(floor - 12, floor - 1) if step % 7 in tones(chord) and clear(step, bar * beats, beats)]
        if not reach:
            reach = [step for step in range(floor - 12, floor - 1) if step % 7 in tones(chord)]
        aim = holds[-1] if holds else floor - 4
        rank = {(chord.root + 2) % 7: 0.0, (chord.root + 4) % 7: 0.8, chord.root % 7: 1.2}

        def cost(step: int) -> float:
            jump = abs(step - aim)
            return jump * 0.7 + (4.0 if jump >= 5 else 0.0) + rank.get(step % 7, 1.0) + (1.5 if step % 7 in long_ones else 0.0) \
                + (0.6 if step < floor - 9 else 0.0)
        holds.append(min(reach, key=cost))
    out: list[Note] = []
    for bar in range(bars):
        at, mine = bar * beats, in_bar(bar)
        ahead = holds[bar + 1] if bar + 1 < bars else holds[bar]
        if bar in cadence and mine:
            was = out[-1][2] if out else holds[bar]
            for start, length, step, weight in mine:
                under = chord_under(chords, beats, start)
                ways = sorted((step - 2, step - 5), key=lambda each: abs(each - was))
                if on_chord(start, length, beats, metre):
                    ways = [each for each in ways if each % 7 in tones(under)] or ways
                was = ways[0]
                out.append((start, length, was, round(weight * 0.9, 3)))
            continue
        # Where the tune holds in this bar: its longest note of a beat and a half or more, or a breath of a beat or more.
        spans = [(max(note[0], at), min(note[0] + note[1], at + beats)) for note in mine if note[1] >= 1.5 - EPS]
        ends = max((note[0] + note[1] for note in mine), default=at)
        if at + beats - ends >= BEAT - EPS:
            spans.append((ends, at + beats))
        held = max(spans, key=lambda span: span[1] - span[0]) if spans else None
        here = holds[bar]
        path: list[int] = []
        if held is not None:
            begin = max(held[0] + pulse, at + pulse)
            room = int((held[1] - begin) / pulse + EPS)
            way = 1 if ahead > here else -1
            if abs(ahead - here) > 1:
                path = list(range(here + way, ahead, way))[-min(room, 3):] if room > 0 else []
                if path and abs(path[0] - here) > 2:
                    path = []                                  # (a run that would begin with a leap is not taken)
            elif room >= 1:
                # Under the held note and back, on whichever side is clear; or to the chord's next note and back; or, a
                # step from where it goes next, there a beat early.
                start = held[1] - 2 * pulse
                chord = chords[bar]
                ways = [[here + side, here] for side in (-1, 1)] if room >= 2 else []
                ways += [[here + side] + ([here] if room >= 2 else []) for side in (-2, 2) if (here + side) % 7 in tones(chord)]
                if ahead != here:
                    ways.append([ahead])
                for way in ways:
                    begin = held[1] - len(way) * pulse
                    if all(clear(step, begin + index * pulse, pulse) for index, step in enumerate(way)) and all(step < min(
                            (note[2] for note in mine), default=99) - 1 for step in way):
                        path = way
                        break
        if not path:
            out.append((at, beats, here, 0.6))
            continue
        begin = held[1] - len(path) * pulse
        out.append((at, begin - at, here, 0.6))
        for index, step in enumerate(path):
            out.append((begin + index * pulse, pulse, step, 0.64))
    return _breathed(_mended([note for note in out if note[1] > EPS], theme, chords, scale, metre), theme.beats)


def _breathed(line: list[Note], beats: float) -> list[Note]:
    """A line that has to leap an octave or more does it after a breath of a beat (the note before it let go early, or
    left out where it is too short to lose a beat)."""
    out: list[Note] = []
    for note in line:
        if out and abs(note[2] - out[-1][2]) >= 7 and note[0] - (out[-1][0] + out[-1][1]) < BEAT - EPS:
            before = out[-1]
            if before[1] >= 2.0 * BEAT - EPS:
                out[-1] = (before[0], note[0] - BEAT - before[0], before[2], before[3])
            else:
                out.pop()
        out.append(note)
    return out


def _mended(line: list[Note], theme: Theme, chords: list[Chord], scale, metre: str) -> list[Note]:
    """A line under a tune with every note put right that crosses the tune (or comes within a step of it), sits a second or
    a seventh from a note the tune holds, or must be on the chord and is not: moved to the nearest note of the chord that is
    clear (a note that would then sound again what is sounding is held over instead), else the note before it held over
    it, else left out."""
    beats = theme.beats
    out: list[Note] = []

    def joined(start: float) -> bool:
        return bool(out) and abs(out[-1][0] + out[-1][1] - start) < EPS

    def hold_over(length: float) -> bool:
        longer = (out[-1][0], out[-1][1] + length, out[-1][2], out[-1][3])
        if _note_faults(theme.notes, longer, chords, scale, beats, metre):
            return False
        out[-1] = longer
        return True
    for start, length, step, weight in line:
        chord = chord_under(chords, beats, start)
        note = (start, length, step, weight)
        if not _note_faults(theme.notes, note, chords, scale, beats, metre):
            if joined(start) and out[-1][2] == step and hold_over(length):
                continue
            out.append(note)
            continue
        moved = sorted((each for each in range(step - 5, step + 3) if each % 7 in tones(chord)), key=lambda each: abs(each - step))
        moved = [each for each in moved if not _note_faults(theme.notes, (start, length, each, weight), chords, scale, beats, metre)
                 and (not out or abs(each - out[-1][2]) <= 4)]
        if moved:
            if joined(start) and out[-1][2] == moved[0] and hold_over(length):
                continue
            out.append((start, length, moved[0], weight))
            continue
        if joined(start):
            hold_over(length)
    return out


def _note_faults(tune: list[Note], note: Note, chords: list[Chord], scale, beats: float, metre: str) -> list[str]:
    start, length, step, _ = note
    out = []
    if on_chord(start, length, beats, metre) and step % 7 not in tones(chord_under(chords, beats, start)):
        out.append("a note of %g beats off the chord at beat %g" % (length, start))
    for at, long, over, _ in tune:
        together = min(start + length, at + long) - max(start, at)
        if together < 0.25 - EPS:
            continue
        if step >= over - 1:
            out.append("it crosses the tune, or comes within a step of it, at beat %g" % max(start, at))
        elif long >= BEAT - EPS and _clash(scale, chord_under(chords, beats, at), over, chord_under(chords, beats, start), step):
            out.append("a second or a seventh under the tune's held note at beat %g" % max(start, at))
    return out


def counter_faults(theme: Theme, line: list[Note], chords: list[Chord], scale: tuple[int, ...], metre: str) -> list[str]:
    """What a line under a tune does against it: where it crosses the tune (or comes within a step of it), where it sits a
    second or a seventh from a note the tune holds (a beat or more), and where a note of it that must be on the chord is
    not (`on_chord`)."""
    out: list[str] = []
    for note in line:
        out += _note_faults(theme.notes, note, chords, scale, theme.beats, metre)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Phrases made of a take's material for the other parts of a song: the opening's, the rises', the close's, the solo's
# ---------------------------------------------------------------------------------------------------------------------
def phrase(rng: random.Random, theme: Theme, chords: list[Chord], scale, metre: str, near: int, ending, rest: bool = True,
           drive: bool = False, tries: int = 24) -> list[Note] | None:
    """A phrase of four units made of a theme's own material over `chords` (as many bars as four units have): the motif, its
    answer, the motif again over its chords (or, `drive`, the theme's drive to a step or a third from where it ends), and a
    last unit coming to a long note that `ending` accepts (a test on the step), then (`rest`) a breath. The opening's
    pre-echo comes to the fifth of the key; the close's drives home to the key note. None where nothing comes out with no
    fault."""
    beats, unit, motif = theme.beats, theme.unit, theme.motif
    whole = unit * beats
    flags = {kind: resting(cell, beats, metre) for kind, cell in theme.rhythms.items()}
    last_cell = theme.rhythms["half"] if rest else laid((beats * unit,))
    last_flags = resting(last_cell, beats, metre)
    for _ in range(tries):
        first = place(motif, chords, 0.0, beats, near + rng.choice((-1, 0, 1)))
        low, high = min(note[2] for note in first) - 3, max(note[2] for note in first) + 3
        notes = list(first)
        answer = _walk(rng, theme.rhythms["answer"], flags["answer"], chords, beats, whole, notes, 2, low, high,
                       -1 if first[-1][2] > first[0][2] else 1, scale)
        if answer is None:
            continue
        notes += answer
        if drive:
            # (Coming home: the third unit drives to a step or a third from a note `ending` accepts.)
            goals = [step for step in range(low - 4, high + 5) if ending(step)]
            again = _walk(rng, theme.rhythms["drive"], resting(theme.rhythms["drive"], beats, metre), chords, beats, 2 * whole, notes, 2,
                          low - 3, high + 2, -1, scale, last=lambda step: any(1 <= abs(step - goal) <= 2 for goal in goals))
            if again is None:
                continue
        else:
            again = min((place(motif, chords, 2 * whole, beats, notes[-1][2] + 7 * octave) for octave in (-1, 0, 1)),
                        key=lambda each: abs(each[0][2] - notes[-1][2]))
            if not _local(again, scale, chords, beats, notes):
                continue
        notes += again
        end = _walk(rng, last_cell, last_flags, chords, beats, 3 * whole, notes, 3, low - 2, high + 2, rng.choice((-1, 1)), scale,
                    last=ending)
        if end is None:
            continue
        notes += end
        made = [(round(at, 4), length, step, 0.66) for at, length, step, _ in notes]
        if not faults(made, chords, beats, scale, metre, wide=WIDE + 2):
            return made
    return None


# Where a rise says the motif's head over and over (`developed`), the slot each saying fills, in beats; and, nearer the
# arrival, the shorter slot its head fills in diminution (in six-eight a dotted quarter each, its rhythm halved in it).
FRAGMENT = {"4/4": 2.0, "3/4": 3.0, "6/8": 1.5}
QUICKER = {"4/4": 1.0, "3/4": 1.0, "6/8": 1.5}
QUICKEST = 0.12                                 # seconds: no note of a diminished head shorter than this (as `cells` has it)


def head(motif: Motif, span: float, scale: float = 1.0) -> Cell:
    """The motif's head in a slot of `span` beats: its first notes, in its own rhythm times `scale`, as many as begin in the
    slot, but not ending on the landing of a leap, which the motif leaves by step inside itself (at least two notes, or
    nothing); the last of them held to the slot's end, less a breath of half a beat where it would be held more than a
    beat (and made a note of the chord where it is said: `sequenced`)."""
    notes = [(on * scale, length * scale) for on, length in motif.cell if on * scale < span - EPS]
    moves = motif.moves
    while len(notes) >= 2 and abs(moves[len(notes) - 2]) >= 3:
        notes.pop()
    if len(notes) < 2:
        return ()
    on, _ = notes[-1]
    end = span - 0.5 if span - on > 1.0 + EPS else span
    notes[-1] = (on, max(end - on, 0.25))
    return tuple(notes)


def sequenced(cell: Cell, moves: tuple[int, ...], chords: list[Chord], beats: float, metre: str, at: float, target: int, context: list,
              low: int, high: int, scale) -> list[tuple[float, float, int, bool]] | None:
    """A saying of the motif (or of its head: `cell`, `moves` its intervals) from beat `at`, beginning on `target` as a
    composer moves a motif in sequence: its intervals kept where the harmony lets them be, each note moved a step at most
    where it does not, so that every note on a strong beat, longer than a beat, first or last is a note of the chord and
    every other passes or turns (`figure_ok`), joined well to what comes before it (`_local`) and within `low` and `high`.
    Of those, the one that changes its intervals least and begins nearest the target, a step from the target costing as
    much as two intervals changed by a step (so that a saying keeps its place in the climb, its intervals bending to the
    harmony, as a tonal sequence does); None where none comes out."""
    count = len(cell)
    flags = [index in (0, count - 1) or must_be_on(at + on, length, beats, metre) for index, (on, length) in enumerate(cell)]
    best: list = [None, 99.0]

    def on_chord(index: int, step: int) -> bool:
        return step % 7 in tones(chord_under(chords, beats, at + cell[index][0]))

    def search(steps: list[int], cost: float) -> None:
        if cost >= best[1]:
            return
        index = len(steps)
        if index == count:
            notes = [(at + on, length, step, flag) for (on, length), step, flag in zip(cell, steps, flags)]
            ons = [on_chord(each, step) for each, step in enumerate(steps)]
            if all(ons[each] or figure_ok(steps, ons, each) for each in range(count)) and _local(notes, scale, chords, beats, context):
                best[0], best[1] = notes, cost
            return
        if index == 0:
            ways = [(target + shift, 2.0 * abs(shift)) for shift in (0, 1, -1, 2, -2, 3, -3)]
        else:
            ways = [(steps[-1] + moves[index - 1] + shift, (0.0, 1.0, 2.5)[abs(shift)]) for shift in (0, 1, -1, 2, -2)]
        for step, more in ways:
            if not low <= step <= high:
                continue
            if flags[index] and not on_chord(index, step):
                continue
            if index and not on_chord(index - 1, steps[-1]) and abs(step - steps[-1]) != 1:
                continue                                   # (a note off the chord is left by step)
            if not on_chord(index, step) and index and abs(step - steps[-1]) != 1:
                continue                                   # (...and reached by step)
            search(steps + [step], cost + more)
    search([], 0.0)
    return best[0]


def climbs(sayings: list[list[int]], first: int, last: int, statements: int) -> bool:
    """Whether a rise climbs (`developed`): the sayings that climb (their steps, in order; the first `statements` of them the
    motif's whole) begin higher, on the whole, in the second half of the rise than in the first, it ends higher than it
    began, and the motif is not said three times running on the same notes (its head may be, hammered at the top before
    the arrival)."""
    began = [each[0] for each in sayings]
    half = len(began) // 2
    if len(began) < 2:
        return last > first
    whole = sayings[:statements]
    return statistics.mean(began[half:]) > statistics.mean(began[:half]) + 1 and last > first \
        and not any(a == b == c for a, b, c in zip(whole, whole[1:], whole[2:]))


def developed(theme: Theme, chords: list[Chord], scale, metre: str, bpm: float, near: int, low: int, top: int,
              rng: random.Random | None = None) -> list[Note] | None:
    """A rise that develops the motif, climbing to the arrival (2026-12-09: the rises had said the motif once or twice in
    sequence over each chord and then held a note, or walked the same bar over and over at the top of their singer).

    - SEQUENCE: the motif and its answer, a unit each, said as a pair again and again, each pair a step higher than the
      last for three pairs and then back a step. The motif is moved as a tonal sequence moves it (`sequenced`: from where
      the plan has it, its intervals kept where the harmony lets them be); the answer, the theme's own rhythm, is walked
      from where the motif ends into the next pair, as the theme's answer leads into its sequence (`_walk`).
    - FRAGMENTATION: then its head alone (`head`, a bar of it where a unit is two), said twice a bar, climbing a step every
      second saying.
    - DIMINUTION: nearer the arrival its head in half its note values in half the slot, where those are not too quick to
      sing (QUICKEST; else the head that fits the shorter slot), a step higher each time: the line hurries as it climbs.
      Where a head will not climb on (one that begins with a leap cannot follow itself at the top), its last two notes
      alone, turning, to the arrival (liquidation).
    - The last unit is the note the rise has come to, held (the breath before what follows is taken from its end).

    Each part climbs as much of the room as it has of the rise's time; the room is from a third under `near` (lower, as far
    as `low`, where that leaves less than an octave to climb) to `top`, a tenth at most, and no saying goes over where
    the climb has come to by then. Nothing is moved by an octave. Every note keeps the classical rule (`faults`).

    None where a saying does not come out over these chords, or the line does not climb (`climbs`): then the rise is
    written the old way (`rising`). What gave up is counted in FAILED ("rise: ...")."""
    beats, unit, motif = theme.beats, theme.unit, theme.motif
    whole = unit * beats
    units = int(round(len(chords) * beats / whole))
    if units < 2:
        return None
    before = units - 1                                   # (units before the last, which holds)
    quick_units = 0 if before < 3 else 1 if before < 8 else 2
    fragment_units = 0 if before < 3 else 1 if before < 5 else 2
    sequence_units = before - quick_units - fragment_units
    beat_s = 60.0 / bpm
    fragment_span = FRAGMENT[metre] * unit
    fragment = head(motif, fragment_span)
    if not fragment and whole > fragment_span + EPS:
        fragment_span = whole
        fragment = head(motif, fragment_span)
    # (In diminution: the head in half its note values in half the fragment's slot; where that is too quick to sing, or
    # there is no such head, the head that fits that slot as it was.)
    quick_span = fragment_span / 2.0
    quick = head(motif, quick_span, 0.5)
    if not quick or min(length for _, length in quick) * beat_s < QUICKEST - EPS:
        quick = head(motif, quick_span)
    if not fragment:
        fragment, fragment_units, sequence_units = motif.cell, 0, sequence_units + fragment_units
    if not quick:
        quick, quick_units, sequence_units = fragment, 0, sequence_units + quick_units
    # The answer, as the theme has it: its rhythm, its intervals, and how it begins from the motif's last note.
    said = [note for note in theme.notes if whole - EPS <= note[0] < 2 * whole - EPS]
    answer = tuple((round(note[0] - whole, 4), note[1]) for note in said)
    answer_moves = tuple(b[2] - a[2] for a, b in zip(said, said[1:]))
    motif_said = [note for note in theme.notes if note[0] < whole - EPS]
    answer_from = said[0][2] - motif_said[-1][2] if said and motif_said else 0
    # The sayings, in order: (where each begins, its rhythm, its intervals, how far up the climb it begins, as a share of
    # the room: each part of the rise climbing as much of it as it has of the rise's time; or, for an answer, None, since
    # it begins from where the motif before it ended, as it does in the theme).
    plan: list[tuple[float, Cell, tuple[int, ...], float | None]] = []
    pairs = (sequence_units + 1) // 2 if answer else sequence_units
    ladder = [index - 2 * (index // 4) for index in range(pairs)]           # (three pairs up, one back)
    to_fragments, to_quick = sequence_units / before, (sequence_units + fragment_units) / before
    pair = 0
    for index in range(sequence_units):
        if index % 2 == 0 or not answer:
            plan.append((index * whole, motif.cell, motif.moves, to_fragments * ladder[pair] / max(max(ladder), 1)))
            pair += 1
        else:
            plan.append((index * whole, answer, answer_moves, None))
    count = int(round(fragment_units * whole / fragment_span))
    for index in range(count):
        share = to_fragments + (to_quick - to_fragments) * ((index // 2 + 1) / max((count + 1) // 2, 1))
        plan.append((sequence_units * whole + index * fragment_span, fragment, motif.moves[:len(fragment) - 1], share))
    count = int(round(quick_units * whole / quick_span))
    for index in range(count):
        plan.append(((sequence_units + fragment_units) * whole + index * quick_span, quick, motif.moves[:len(quick) - 1],
                     to_quick + (1.0 - to_quick) * (index + 1) / count))
    if not plan:
        return None
    # Where the climb begins, and how far it has to go: from a third under `near` (lower where that leaves less than an
    # octave to climb, as far as the singer goes down), to the top.
    def reach(moves: tuple[int, ...]) -> tuple[int, int]:
        sums = [0] + [sum(moves[:index + 1]) for index in range(len(moves))]
        return min(sums), max(sums)
    climbing = [each for each in plan if each[3] is not None]
    lowest = max(low - reach(moves)[0] for _, _, moves, _ in climbing)
    highest = min(top - reach(moves)[1] for _, _, moves, _ in climbing)
    start = max(min(near - 2, highest - 7), lowest)
    room = min(max(highest - start, 0), WIDE)            # (a rise climbs a tenth at most, as a theme spans)
    planned = [None if share is None else start + int(round(share * room)) for _, _, _, share in plan]
    length_of = before * whole

    def said(cell: Cell, moves: tuple[int, ...], at: float, target: int, before: list, began: int | None = None) -> list | None:
        """A climbing saying near its target (`sequenced`), not where the saying before it began where it can move on from
        there (up, or down where the plan goes down); where none comes out there, one that begins where the line is, a step
        or a third either side, or where the saying before it began, or a step under that; else its shape counted from the
        chord's root (`place`) in the octave nearest the target."""
        last = before[-1][2] if before else target
        again = (began, began - 1) if began is not None else ()
        # (No saying goes over where the climb has come to by then, a step or two of leeway: the top is the arrival's.)
        ceiling = min(top, int(round(start + reach(moves)[1] + room * (at + whole) / length_of)) + 2)
        for aim in (target, last, last + 2, last - 2) + again:
            made = sequenced(cell, moves, chords, beats, metre, at, aim, before, low, ceiling, scale)
            if made is None:
                continue
            if aim == target and began is not None and made[0][2] == began:
                way = 1 if target >= began else -1
                onward = sequenced(cell, moves, chords, beats, metre, at, began + 2 * way, before, low, ceiling, scale)
                if onward is not None and onward[0][2] != began and abs(onward[0][2] - began) <= 3:
                    return onward
            return made
        shaped = motif if cell is motif.cell else Motif(cell, motif.rests[:len(cell)], motif.shape[:len(cell)])
        options = [place(shaped, chords, at, beats, near_ + 7 * octave) for near_ in (target, last) for octave in (0, -1, 1)]
        options = [each for each in options if low <= min(note[2] for note in each) and max(note[2] for note in each) <= ceiling
                   and abs(each[0][2] - target) <= 3 and _local(each, scale, chords, beats, before)]
        if options:
            return min(options, key=lambda each: abs(each[0][2] - target))
        return None

    def liquidated(before: list, at: float, end: float) -> list | None:
        """The last two notes of the saying before, as a figure on the eighths from `at` to `end`: the one that is a note of
        each beat's chord on the beat, the other between, turning about it; None where neither is a note of a chord it
        falls on, or the figure does not join what came before."""
        if len(before) < 2:
            return None
        a, b = before[-2][2], before[-1][2]
        if a == b or abs(a - b) > 2:
            return None
        out = []
        on = at
        while on < end - EPS:
            chord_tones = tones(chord_under(chords, beats, on))
            here = b if b % 7 in chord_tones else a if a % 7 in chord_tones else None
            if here is None:
                return None
            other = a if here == b else b
            if on + 1.0 >= end - EPS:
                out.append((on, end - on, here, True))         # (its last beat the note of the chord, once)
                break
            out.append((on, 0.5, here, True))
            out.append((on + 0.5, 0.5, here if strong(on + 0.5, beats, metre) else other, False))
            on += 1.0
        steps = [note[2] for note in out]
        ons = [note[2] % 7 in tones(chord_under(chords, beats, note[0])) for note in out]
        if not all(ons[each] or (each + 1 < len(out) and figure_ok(steps, ons, each)) for each in range(len(out))):
            return None
        return out if _local(out, scale, chords, beats, before) else None

    def answered(at: float, before: list, after: list) -> list | None:
        """The answer between two sayings: its rhythm walked from where the motif ended into the next saying, joining it
        well (`_walk`), as the theme's own answer leads into its sequence; else its intervals as the theme has them
        (`sequenced`), where the next saying follows it well."""
        last = before[-1][2]
        if rng is not None:
            lean = 1 if after[0][2] > last else -1
            made = _walk(rng, answer, resting(answer, beats, metre), chords, beats, at, before, 2, low, top, lean, scale, then=after)
            if made is not None:
                return made
        for aim in (last + answer_from, last + 1, last - 1, last + 2, last - 2):
            made = sequenced(answer, answer_moves, chords, beats, metre, at, aim, before, low, top, scale)
            if made is not None and _local(after, scale, chords, beats, before + made):
                return made
        return None

    # First the sayings that climb, each near where the plan has it, then the answers between them.
    said_as: dict[int, list] = {}
    began = None
    for index, (at, cell, moves, climbed) in enumerate(plan):
        if climbed is None:
            continue
        before = said_as.get(index - 1, [])
        # (Near where the plan has it, but never more than a fourth over where the saying before began, nor more than a
        # third under it: the line climbs, it does not jump.)
        target = planned[index] if began is None else min(max(planned[index], began - 2), began + 3)
        made = said(cell, moves, at, min(target, top - reach(moves)[1]), before, began)
        if made is None and before and before[0][1] == cell[0][1] and len(before) == len(cell):
            # (A head that comes out nowhere near the plan: the one before it said again, where it was, or a step under it,
            # where the two join as a line does.)
            shift = at - before[0][0]
            for lower in (0, -1, 1):
                again_ = [(start_ + shift, length_, step + lower, flag) for start_, length_, step, flag in before]
                ons = [note[2] % 7 in tones(chord_under(chords, beats, note[0])) for note in again_]
                steps = [note[2] for note in again_]
                if all(ons[each] or (not again_[each][3] and figure_ok(steps, ons, each)) for each in range(len(again_))) \
                        and low <= min(steps) and max(steps) <= top and _local(again_, scale, chords, beats, before):
                    made = again_
                    break
        if made is None and before and cell is not motif.cell:
            # (Liquidation: where the head will not climb on (a head that leaps cannot follow itself at the top), its last
            # two notes alone, the one of the chord on the beats and the other turning about it, until the arrival.)
            made = liquidated(before, at, at + (plan[index + 1][0] - at if index + 1 < len(plan) else cell[-1][0] + cell[-1][1]))
        if made is None:
            FAILED["rise: the motif" if cell is motif.cell else "rise: its head"] += 1
            return None
        began = made[0][2]
        said_as[index] = made
    notes: list[tuple] = []
    previous = None                                     # (where the last climbing saying began, as written)
    for index, (at, cell, moves, climbed) in enumerate(plan):
        if climbed is None:
            following = next((each for each in range(index + 1, len(plan)) if each in said_as), None)
            made = answered(at, notes, said_as[following]) if following is not None and notes else None
            if made is None and following is not None and notes:
                # (Where no answer leads into the saying after it, the answer as the theme has it, and that saying written
                # again from where the answer ends.)
                last = notes[-1][2]
                made = next((each for each in (sequenced(answer, answer_moves, chords, beats, metre, at, aim, notes, low, top, scale)
                                               for aim in (last + answer_from, last + 1, last - 1)) if each is not None), None)
            if made is None:
                FAILED["rise: the answer"] += 1
                return None
            notes += made
        else:
            if notes and not _local(said_as[index], scale, chords, beats, notes):
                again_said = said(cell, moves, at, said_as[index][0][2], notes, previous)
                if again_said is None:
                    FAILED["rise: the motif after its answer"] += 1
                    return None
                said_as[index] = again_said
            notes += said_as[index]
            previous = said_as[index][0][2]
    # The last unit: the note the rise has come to, held.
    chord = chords[-1]
    last = notes[-1][2]
    options = sorted((step for step in range(last - 4, min(last + 4, top) + 1) if step % 7 in tones(chord)),
                     key=lambda step: (step < last, abs(step - last)))
    end = (units - 1) * whole
    closing = next(((end, whole, step, True) for step in options if _local([(end, whole, step, True)], scale, chords, beats, notes)), None)
    if closing is None:
        FAILED["rise: its last note"] += 1
        return None
    notes.append(closing)
    statements = sum(1 for index in said_as if plan[index][1] is motif.cell)
    if not climbs([[note[2] for note in said_as[index]] for index in sorted(said_as)], notes[0][2], closing[2], statements):
        FAILED["rise: it does not climb"] += 1
        return None
    length = units * whole
    out = [(round(start_, 4), length_, step, round(0.62 + 0.18 * start_ / length + (0.06 if strong(start_, beats, metre) else 0.0), 3))
           for start_, length_, step, _ in notes]
    if faults(out, chords, beats, scale, metre, wide=99):
        FAILED["rise: faults"] += 1
        return None
    return out


def rising(rng: random.Random, theme: Theme, chords: list[Chord], scale, metre: str, near: int, top: int) -> list[Note]:
    """The motif in rising sequence over a rise's chords, the old way (where `developed` does not come out). Over each run of
    bars on one chord: the motif, each statement beginning higher than the one before (by a step or a third, and none of it
    over `top`), and where the run has room the answer's rhythm after it, coming to rest on a note of the chord; a run too
    short for the motif holds a note of its chord. Each unit is whole, so the line rests at its ends."""
    beats, unit, motif = theme.beats, theme.unit, theme.motif
    whole = unit * beats
    flags = resting(theme.rhythms["answer"], beats, metre)
    runs: list[tuple[int, int]] = []                     # (first bar, bars) of each run of one chord
    for bar, chord in enumerate(chords):
        if runs and chords[runs[-1][0]] == chord and bar == runs[-1][0] + runs[-1][1]:
            runs[-1] = (runs[-1][0], runs[-1][1] + 1)
        else:
            runs.append((bar, 1))
    notes: list[tuple] = []
    height = near - 3
    for first_bar, bars in runs:
        at = first_bar * beats
        units = int(bars * beats / whole + EPS)
        chord = chords[first_bar]
        if units == 0:
            near_here = notes[-1][2] if notes else height
            step = min((each for each in range(near_here - 3, near_here + 4) if each % 7 in tones(chord)), key=lambda each: abs(each - near_here))
            notes.append((at, bars * beats * 0.9, step, True))
            continue
        for index in range(units):
            here = at + index * whole
            if index % 2 == 0:
                options = [place(motif, chords, here, beats, height + 1 + 7 * octave) for octave in (-1, 0, 1)]
                options = [each for each in options if each[0][2] > height and max(note[2] for note in each) <= top]
                options = [each for each in options if not notes or _local(each, scale, chords, beats, notes)]
                if options:
                    made = min(options, key=lambda each: each[0][2])
                    notes += made
                    height = made[0][2]
                    continue
            tail = _walk(rng, theme.rhythms["answer"], flags, chords, beats, here, notes or [(here - 1.0, 1.0, height, True)], 2,
                         height - 5, top, 1, scale) if notes else None
            if tail is not None:
                notes += tail
            else:
                here_chord = chords[min(int(here / beats + EPS), len(chords) - 1)]
                near_here = notes[-1][2] if notes else height
                step = min((each for each in range(near_here - 3, near_here + 4) if each % 7 in tones(here_chord)),
                           key=lambda each: abs(each - near_here))
                notes.append((here, whole * 0.75, step, True))
    # Its last unit: a note of the last chord held (the breath before what follows is taken from its end).
    end = len(chords) * beats
    last_unit = end - whole
    notes = [note for note in notes if note[0] < last_unit - EPS]
    chord = chords[-1]
    before = notes[-1][2] if notes else height
    step = min((each for each in range(before - 4, before + 5) if each % 7 in tones(chord) and each <= top), key=lambda each: abs(each - before),
               default=before)
    notes.append((last_unit, whole, step, True))
    return [(round(start, 4), length, step, 0.66) for start, length, step, _ in notes]


def embellished(rng: random.Random, notes: list[Note], chords: list[Chord], beats: float, scale, metre: str) -> list[Note]:
    """A tune as a guitarist sings it in a solo: a long note of the chord turned at its end (the note, the note over it, the
    note again, in eighths), and a third between two notes filled by the note between, wherever the rule still holds
    after it (`faults`); the tune's own notes stay where they are."""
    out: list[Note] = []
    for index, (start, length, step, weight) in enumerate(notes):
        after = notes[index + 1] if index + 1 < len(notes) else None
        joined = after is not None and abs(after[0] - (start + length)) < EPS
        chord = chord_under(chords, beats, start)
        tail = chord_under(chords, beats, start + length - 0.5)
        if joined and length >= 1.5 - EPS and abs(after[2] - step) == 2 and rng.random() < 0.7:
            between = step + (1 if after[2] > step else -1)
            trial = out + [(start, length - 0.5, step, weight), (start + length - 0.5, 0.5, between, weight * 0.9)]
            if not strong(start + length - 0.5, beats, metre) and step % 7 in tones(tail):
                out = trial
                continue
        if joined and length >= 2.0 - EPS and step % 7 in tones(tail) and not strong(start + length - 1.0, beats, metre) \
                and rng.random() < 0.6:
            upper = step + 1
            out += [(start, length - 1.0, step, weight), (start + length - 1.0, 0.5, upper, weight * 0.9), (start + length - 0.5, 0.5, step, weight * 0.9)]
            continue
        out.append((start, length, step, weight))
    if faults(out, chords, beats, scale, metre, wide=WIDE + 3):
        return list(notes)
    return out
