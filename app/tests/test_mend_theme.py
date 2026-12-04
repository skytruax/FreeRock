"""The tunes as they are written since 2026-12-04, after the audit of the writer's tunes (take 1 of all 1,668 planned
families): their notes keep the classical rule (a note longer than a beat, and every note on a strong beat, is a note of
its bar's chord; a note of a beat or less on a weak beat may be off it only as a passing note or a neighbour; no note
three times running); bars that share a rhythm share their moves; a second theme's notes begin where the beat has them;
and what `varied` and `decorated` add begins on the metre's pulses.

Every character's two themes are written here as a take writes them (Take.lead): the first theme, its variation from the
same generator, the second theme told from the first, its variation."""
from __future__ import annotations

import functools
import hashlib
import random

import pytest

from freerock.studio import orchestra
from freerock.studio.theory import Line


@functools.cache
def _tunes() -> list[dict]:
    out = []
    for index, character in enumerate(orchestra.CHARACTERS):
        fam = orchestra.family(character, 300 + index, "f", "F")
        chords = {way: [fam.key.chord(figure) for figure in fam.section(way).chords[:fam.period]] for way in ("first", "second")}
        rng = random.Random(index)
        broad = character.busy >= 0.5
        first = orchestra.theme(rng, fam, chords["first"], character.busy)
        again = orchestra.varied(rng, first)
        second = orchestra.theme(rng, fam, chords["second"], character.busy * 0.45 if broad else min(character.busy + 0.55, 1.0), way="second",
                                 broad=broad, unlike=first)
        out.append({"fam": fam, "chords": chords, "broad": broad, "first": first, "second": second,
                    "varied": {"first": again, "second": orchestra.varied(rng, second)},
                    "decorated": {"first": orchestra.decorated(random.Random(index + 1), first),
                                  "second": orchestra.decorated(random.Random(index + 2), second)}})
    return out


def _bars(line: Line, fam: orchestra.Family) -> list[list[tuple[float, float, int]]]:
    """A tune bar by bar: where in its bar each note begins, how long it is, its scale step."""
    bars: list[list[tuple[float, float, int]]] = [[] for _ in range(fam.period)]
    for start, length, step, _ in line.notes:
        bar = min(int(start / fam.beats + 1e-6), fam.period - 1)
        bars[bar].append((start - bar * fam.beats, length, step))
    return bars


def _moves(notes: list[tuple[float, float, int]]) -> list[int]:
    return [after[2] - before[2] for before, after in zip(notes, notes[1:])]


def _on(at: float, grid: float) -> bool:
    return abs(at / grid - round(at / grid)) < 1e-6


# --- 1. the classical rule ---------------------------------------------------------------------------------------------
def _strong(fam: orchestra.Family) -> list[float]:
    """Where in a bar a group of the metre begins: its strong beats."""
    return [sum(fam.group[:count]) for count in range(len(fam.group))]


def _sung(each: dict, way: str) -> list[tuple[float, float, int, bool, bool]]:
    """A theme's notes, each with whether it is on its bar's chord and whether it must be (longer than a beat, or on a
    strong beat)."""
    fam, out = each["fam"], []
    for start, length, step, _ in each[way].notes:
        bar = min(int(start / fam.beats + 1e-6), fam.period - 1)
        bound = length > 1.0 + 1e-9 or any(abs(start - bar * fam.beats - at) < 1e-6 for at in _strong(fam))
        out.append((start, length, step, step % 7 in {tone % 7 for tone in each["chords"][way][bar].steps}, bound))
    return out


def test_a_note_longer_than_a_beat_or_on_a_strong_beat_is_a_note_of_its_bars_chord():
    """(Before the first mend: 20% of the notes of a beat or longer in first themes were off the chord, 7,239 of 35,720,
    and 13% in second themes. After it every note of a beat or longer was on, but 1,736 of the 16,216 notes on the strong
    beats of first themes were not, over take 1 of every second planned family.)"""
    bound = off = 0
    for each in _tunes():
        for way in ("first", "second"):
            for start, length, step, on, must in _sung(each, way):
                bound += must
                off += must and not on
    assert bound > 10000 and off == 0, "%d of %d notes longer than a beat or on a strong beat are off their bar's chord" % (off, bound)


def test_a_note_off_the_chord_is_a_passing_note_or_a_neighbour():
    """A step between two notes of the chord going one way, or a step away and straight back, of a beat or less on a
    weak beat. (Over take 1 of every second planned family 3,997 notes off the chord in first themes were neither, 5,723
    in second themes, before the second mend of 2026-12-04.)"""
    passing = neighbour = 0
    for each in _tunes():
        for way in ("first", "second"):
            notes = _sung(each, way)
            for index, (start, length, step, on, must) in enumerate(notes):
                if on:
                    continue
                assert not must and 0 < index < len(notes) - 1, "%s, %s theme: a note off the chord at %g" % (each["fam"].character.name, way, start)
                before, after = notes[index - 1], notes[index + 1]
                assert before[3] and after[3] and abs(step - before[2]) == 1 and after[2] in (before[2], 2 * step - before[2]), \
                    "%s, %s theme: %d at %g, between %d and %d" % (each["fam"].character.name, way, step, start, before[2], after[2])
                passing += after[2] != before[2]
                neighbour += after[2] == before[2]
    assert passing > 1000 and neighbour > 1000


def test_a_slow_tune_in_quarters_steps_through_its_weak_beats():
    """A note of a beat on a weak beat may pass or turn (after the first mend none did, in 4,479 of them here, and a slow
    tune could only leap between the notes of its chord or say one again: a bugle call; 43% do now). First themes: steps
    54% of their moves, the same note twice running 7.0%; 50.8% and 9.4% after the first mend. (Before it, 63.2% and
    11.8%: its steps were the last notes of bars forced beside the next bar's first whatever the chord, so the floor
    for steps is below that value, the ceiling for the same note twice is not.)"""
    beat = passing = moves = steps = twice = 0
    for each in _tunes():
        for way in ("first", "second"):
            for start, length, step, on, must in _sung(each, way):
                if abs(length - 1.0) < 1e-9 and not must:
                    beat += 1
                    passing += not on
        line = [step for _, _, step, _ in each["first"].notes]
        moves += len(line) - 1
        steps += sum(1 for a, b in zip(line, line[1:]) if abs(b - a) == 1)
        twice += sum(1 for a, b in zip(line, line[1:]) if a == b)
    assert beat > 3000 and passing >= 0.35 * beat, "%d of %d notes of a beat on a weak beat pass or turn" % (passing, beat)
    assert steps >= 0.50 * moves and twice <= 0.085 * moves, "first themes: %d steps and %d notes said again in %d moves" % (steps, twice, moves)


def test_a_bar_still_leads_into_the_next_and_no_note_comes_three_times_running():
    """What the mend was not to lose, and so true before it as well: in a bar of three notes or more a short last note
    leads into the next bar by step (now and then by a third, where the motif keeps its move), and no note comes three
    times running. (A short last note off the chord must be a passing note or a neighbour since the classical rule, and
    where it cannot be one it sits on the chord: 53% of them lead in by step here, 92% after the first mend, 99% before
    it, when every such note was forced beside the next bar's first whatever the chord. This floor is below that value.)"""
    short = stepwise = 0
    for each in _tunes():
        fam = each["fam"]
        for way in ("first", "second"):
            steps = [step for _, _, step, _ in each[way].notes]
            assert not any(a == b == c for a, b, c in zip(steps, steps[1:], steps[2:])), "%s: a note three times running" % fam.character.name
            bars = _bars(each[way], fam)
            for bar, notes in enumerate(bars[:-1]):
                if len(notes) >= 3 and notes[-1][1] < 1.0 and bars[bar + 1] and bar % 8 != 7:
                    short += 1
                    stepwise += abs(bars[bar + 1][0][2] - notes[-1][2]) == 1
    assert short > 1000 and stepwise >= 0.45 * short, "%d of %d short last notes lead in by step" % (stepwise, short)


# --- 2. the motif ---------------------------------------------------------------------------------------------------
def test_bars_that_share_a_rhythm_share_their_moves():
    """(Before: bar 3 had bar 1's moves in 23% of first themes and the same ups and downs in 46%; in second themes
    30% and 61%. In this sample before: 21% and 45%, 28% and 61%; after the first mend 48% and 70%, 52% and 83%; under
    the classical rule, which moves a note the motif steps to where the chord it is said over will not have it there,
    38% and 69%, 31% and 79%. No floor is below its value before the mends.)"""
    for way, exact_floor, contour_floor in (("first", 0.30, 0.60), ("second", 0.28, 0.70)):
        have = exact = contour = 0
        for each in _tunes():
            bars = _bars(each[way], each["fam"])
            for base in range(0, each["fam"].period, 8):
                model, other = bars[base], bars[base + 2]
                if [note[1] for note in model] != [note[1] for note in other]:
                    continue
                have += 1
                exact += _moves(model) == _moves(other)
                contour += [(move > 0) - (move < 0) for move in _moves(model)] == [(move > 0) - (move < 0) for move in _moves(other)]
        assert have > 300
        assert exact >= exact_floor * have, "%s themes: bar 3 has bar 1's moves in %d of %d" % (way, exact, have)
        assert contour >= contour_floor * have, "%s themes: bar 3 has bar 1's ups and downs in %d of %d" % (way, contour, have)


def test_a_motif_said_again_over_the_same_chord_member_is_the_same_motif():
    """Over a chord a third lower, from the note a third lower, into a bar a third lower: the same moves."""
    fam = orchestra.Family("f", "F", orchestra.CHARACTERS[0], 1, orchestra.Key(9, "minor"), 100.0, "4/4", 0)
    chords = [fam.key.chord(figure) for figure in "1 1 6 6 4 4 5+ 1".split()]
    same = total = 0
    for seed in range(60):
        tune = orchestra.theme(random.Random(seed), fam, chords, 0.5)
        bars = _bars(tune, fam)
        if bars[2][0][2] - bars[0][0][2] == bars[3][0][2] - bars[1][0][2] == -2:
            total += 1
            same += _moves(bars[0]) == _moves(bars[2])
    assert total >= 5 and same == total, "%d of %d" % (same, total)


# --- 3. a second theme on the beat --------------------------------------------------------------------------------
def test_a_note_of_an_eighth_or_longer_begins_on_an_eighth():
    """(Before: in 23% of second themes, 32% of those in four, one did not; in 7% of first themes.)"""
    for each in _tunes():
        for way in ("first", "second"):
            late = [(start, length) for start, length, _, _ in each[way].notes if length >= 0.5 and not _on(start, 0.5)]
            assert not late, "%s, %s theme in %s: %s" % (each["fam"].character.name, way, each["fam"].metre, late[:4])


def test_a_second_theme_leans_on_its_first_note_within_the_beat():
    def lean(cell: list[float], group: tuple[float, ...]) -> list[float]:
        return orchestra._leanings(cell, group)[0]

    assert lean([0.75, 0.25, 1.0, 0.5, 0.5, 0.5, 0.5], (2.0, 2.0)) == [1.0, 0.75, 0.25, 0.5, 0.5, 0.5, 0.5]     # (sorted: 1, .75, .5 .5 .5 .5, .25)
    # The group with the long note first; the next way, for a motif that is not to have another tune's rhythm, as drawn.
    assert orchestra._leanings([0.5, 0.5, 0.5, 0.5, 2.0], (2.0, 2.0)) == [[2.0, 0.5, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5, 2.0]]
    assert orchestra._leanings([1.5, 0.5, 1.0], (3.0,)) == [[1.5, 0.5, 1.0], [1.0, 1.5, 0.5]]
    assert lean([0.5, 0.5, 1.0, 1.5, 0.5], (2.0, 2.0)) == [1.5, 0.5, 1.0, 0.5, 0.5]
    assert lean([1.5, 0.5, 1.0], (3.0,)) == [1.5, 0.5, 1.0]                 # (sorted, the quarter would begin on the and of two)
    assert lean([1.0, 2.0], (3.0,)) == [2.0, 1.0]
    assert lean([0.5, 1.0, 0.5, 0.5, 0.5], (1.5, 1.5)) == [1.0, 0.5, 0.5, 0.5, 0.5]
    assert lean([1.0, 2.0, 0.5, 0.5, 1.0], (3.0, 2.0)) == [2.0, 1.0, 1.0, 0.5, 0.5]                             # five-four keeps its three and its two
    # The answer's last two notes drawn into one: not from the sixteenth after a dotted eighth.
    assert orchestra._held([1.0, 1.0, 0.75, 0.25, 1.0]) == [1.0, 1.0, 2.0]
    assert orchestra._held([0.75, 0.25, 1.0, 2.0]) == [0.75, 0.25, 3.0]
    assert orchestra._held([2.0, 2.0]) == [4.0] and orchestra._held([3.0]) == [3.0]


def test_a_second_theme_is_broad_where_the_first_is_busy_and_busy_where_it_is_broad():
    notes = {True: [0, 0], False: [0, 0]}
    for each in _tunes():
        notes[each["broad"]][0] += len(each["first"].notes)
        notes[each["broad"]][1] += len(each["second"].notes)
    assert notes[True][1] < 0.85 * notes[True][0] and notes[False][1] > 1.15 * notes[False][0], notes
    told = [each for each in _tunes() if [note[1] for note in _bars(each["first"], each["fam"])[0]] == [note[1] for note in _bars(each["second"], each["fam"])[0]]]
    assert len(told) <= 0.02 * len(_tunes()), "%d second themes begin with the first theme's rhythm" % len(told)


# --- 4. what a variation adds ---------------------------------------------------------------------------------------
def _added(tune: Line, told: Line) -> list[tuple[float, float]]:
    was = {round(start, 4) for start, _, _, _ in tune.notes}
    return [(start, length) for start, length, _, _ in told.notes if round(start, 4) not in was]


def _turns(new: list[tuple[float, float]]) -> list[int]:
    """Where a turn begins among the notes added: three sixteenths running on from one another, and a fourth note."""
    return [index for index in range(len(new) - 3) if all(new[at][1] <= 0.25 + 1e-6 and abs(new[at][0] + new[at][1] - new[at + 1][0]) < 1e-6
                                                         for at in range(index, index + 3))]


@pytest.mark.parametrize("how", ("varied", "decorated"))
def test_what_a_variation_adds_begins_on_the_metres_pulses(how):
    """(Before: an added note of an eighth or longer began off the eighth-note grid in 230 of 295 varied first themes
    in six-eight and 195 of 254 in three-four; a decorated tune's turn began a sixteenth after the beat in both.)"""
    seen = set()
    for each in _tunes():
        fam = each["fam"]
        pulse = 0.5 if any(size % 1 for size in fam.group) else 1.0
        for way in ("first", "second"):
            tune, told = each[way], each[how][way]
            assert abs(sum(note[1] for note in told.notes) - sum(note[1] for note in tune.notes)) < 1e-6, "a variation is as long as its tune"
            assert [note[0] for note in told.notes] == sorted(note[0] for note in told.notes)
            new = _added(tune, told)
            turns = _turns(new)
            held = {index + 3 for index in turns}                   # a turn's last note lasts until its note did
            for index, (start, length) in enumerate(new):
                assert _on(start, 0.25), "%s in %s: a note added at %g" % (fam.character.name, fam.metre, start)
                assert length < 0.5 or index in held or _on(start, 0.5), "%s in %s: a note of %g added at %g" % (fam.character.name, fam.metre, length, start)
            for index in turns:
                assert _on(new[index][0], pulse), "%s in %s: a turn begun at %g" % (fam.character.name, fam.metre, new[index][0])
            seen.add(fam.metre)
    assert {"4/4", "3/4", "6/8"} <= seen


class _Yes(random.Random):
    """A generator that says yes to everything."""

    def random(self) -> float:
        return 0.0


def _line(group: tuple[float, ...] | None, *notes: tuple[float, float, int]) -> Line:
    line = Line([(start, length, step, 1.0) for start, length, step in notes])
    if group is not None:
        line.group = group
    return line


def _told(line: Line) -> list[tuple[float, float, int]]:
    return [(start, length, step) for start, length, step, _ in line.notes]


def test_a_passing_note_takes_its_notes_last_pulse():
    # A waltz's dotted half: a half and a quarter, not two dotted quarters.
    assert _told(orchestra.varied(_Yes(), _line((3.0,), (0.0, 3.0, 0), (3.0, 3.0, 2)))) == [(0.0, 2.0, 0), (2.0, 1.0, 1), (3.0, 2.0, 2), (5.0, 0.5, 3), (5.5, 0.5, 2)]
    # Six-eight's dotted quarter: a quarter and an eighth, not two notes of three sixteenths.
    assert _told(orchestra.varied(_Yes(), _line((1.5, 1.5), (0.0, 1.5, 0), (1.5, 1.5, 2))))[:3] == [(0.0, 1.0, 0), (1.0, 0.5, 1), (1.5, 1.5, 2)]
    # In four, as it was: a quarter in halves, a half in halves; a dotted quarter as a quarter and an eighth.
    assert _told(orchestra.varied(_Yes(), _line((2.0, 2.0), (0.0, 1.0, 0), (1.0, 2.0, 2), (3.0, 1.0, 4))))[:4] == [(0.0, 0.5, 0), (0.5, 0.5, 1), (1.0, 1.0, 2), (2.0, 1.0, 3)]
    assert _told(orchestra.varied(_Yes(), _line((2.0, 2.0), (0.0, 1.5, 0), (1.5, 0.5, 2))))[:2] == [(0.0, 1.0, 0), (1.0, 0.5, 1)]
    # A line that does not say its metre is taken to be in quarters.
    assert _told(orchestra.varied(_Yes(), _line(None, (0.0, 2.0, 0), (2.0, 2.0, 2))))[:2] == [(0.0, 1.0, 0), (1.0, 1.0, 1)]


def test_a_turn_begins_on_a_pulse_wherever_its_note_ends():
    # A tune's last note is three quarters of its bar: in three-four it ends a sixteenth after the third beat.
    for group in ((3.0,), (1.5, 1.5)):
        told = _told(orchestra.decorated(_Yes(), _line(group, (0.0, 1.0, 2), (1.0, 2.0, 1), (3.0, 2.25, 0))))
        assert told[-5:] == [(3.0, 1.0, 0), (4.0, 0.25, 1), (4.25, 0.25, 0), (4.5, 0.25, -1), (4.75, 0.5, 0)], told
        told = _told(orchestra.varied(_Yes(), _line(group, (0.0, 1.0, 2), (1.0, 2.0, 1), (3.0, 2.25, 0))))
        assert told[-3:] == [(3.0, 1.0, 0), (4.0, 0.5, 1), (4.5, 0.75, 0)], told
    # In four it is where it was: the last beat of a note that ends on one.
    told = _told(orchestra.decorated(_Yes(), _line((2.0, 2.0), (0.0, 1.0, 2), (1.0, 3.0, 0))))
    assert told[-5:] == [(1.0, 2.0, 0), (3.0, 0.25, 1), (3.25, 0.25, 0), (3.5, 0.25, -1), (3.75, 0.25, 0)], told
    # The next note is anticipated only where it follows on an eighth: not across the rest after a held note.
    told = _told(orchestra.decorated(_Yes(), _line((3.0,), (0.0, 3.0, 0), (3.0, 2.25, 2), (6.0, 3.0, 1))))
    assert (5.0, 0.25, 1) not in told and all(_on(start, 0.5) for start, length, _ in told if length >= 0.5), told


# --- the take's draws ---------------------------------------------------------------------------------------------
STANDS = {
    "4/4": "cc98f9927d94478e",
    "3/4": "f775b7e4338a7d40",
    "6/8": "4b0c3559a80b5cbc",
    "5/4": "190bd590223492f0",
    "7/8": "d689c2ca920fcbf9",
}


@pytest.mark.parametrize("metre", sorted(STANDS))
def test_a_take_draws_after_its_tunes_what_it_drew_before_the_mend(metre):
    """Where a take's generator stands after its two themes and their variations, over 200 tunes a metre: written down
    from the writer as it was before 2026-12-04 (main at 0909a0d). The second theme's bars and first notes, the lines
    under both themes and everything else a take draws after a tune are drawn from there. (This one passed before the
    mend too: it holds what the mend was not to change.)"""
    first_figures, second_figures = "1 1 6 6 3 3 5+ 1".split(), "6 6 3 3 7 7 5+ 1".split()
    said = hashlib.sha1()
    for period in (8, 16):
        fam = orchestra.Family("f", "F", orchestra.CHARACTERS[0], 1, orchestra.Key(9, "minor"), 100.0, metre, 0, period=period)
        first = [fam.key.chord(figure) for figure in (first_figures[:7] + ["5+"] + first_figures if period == 16 else first_figures)]
        second = [fam.key.chord(figure) for figure in (second_figures[:7] + ["5+"] + second_figures if period == 16 else second_figures)]
        for busy in (0.2, 0.35, 0.5, 0.65, 0.8):
            for seed in range(20):
                rng = random.Random(seed)
                tune = orchestra.theme(rng, fam, first, busy)
                orchestra.varied(rng, tune)
                broad = busy >= 0.5
                other = orchestra.theme(rng, fam, second, busy * 0.45 if broad else min(busy + 0.55, 1.0), way="second", broad=broad, unlike=tune)
                orchestra.varied(rng, other)
                said.update(repr(rng.random()).encode())
                again = orchestra.theme(random.Random(seed), fam, first, busy)
                assert again.notes == tune.notes and again.before == tune.before, "the same draws write the same tune"
    assert said.hexdigest()[:16] == STANDS[metre]
