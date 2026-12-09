"""An old song reworked by the new composers' rules (2026-12-09, the owner, who had liked nearly every new song: "just keep
making 4 new songs for every old one you iterate, with the new composer rules").

Every song the old writers made rests since 2026-12-04 under [old-1204] (Sky: "new fixed songs, so fix them or delete
them"). A rework fixes one: the song keeps what makes it itself and everything else is written again by the composer
that wrote the new songs (studio.compose for Knight Rock and Warcraft, studio.compose.house for House).

WHAT IT KEEPS. Its family (key, tempo, metre, changes and form never change for a family that has takes), its take and its
title, and its tunes: the first and the second theme as its own sheet has them, the notes the owner may have heard. They are
read from the old writer's voices (`read_theme`): the first statement of each theme where it is said plainly (its own part
before an arrival, a valley or a summit), sung by whoever sings the most notes there that is not a line under it, a twin or a
solo. The old writer's additions are taken off as it put them on (orchestra.Take: a band's lead guitar's answers, quick runs
in the tune's breaths; a wind player's breaths in a long note; a note put an octave out of the line by the player's range;
the performance's few milliseconds early or late), and the pitches are read as steps of the key.

WHAT IT MENDS: the tunes, by the composer's rule (`put_right`, material.faults), with the smallest changes. A note longer than
a beat or on a strong beat that is off its chord moves to the nearest note of the chord, by step where it can; a note off the
chord on a weak beat stays only where it passes or turns, and otherwise goes on to the chord the same way; no note is said
three times running. Of the notes a mend could move, the one moved is the one whose move keeps the most: the line's ups and
downs, its leaps no wider, no awkward interval, the fewest notes moved, each as little as it can be. The rhythm is never
touched. Every move is counted and said (`Mended.moves`). What the rule leaves to a tune's own character (a leap, its range)
is said and left.

WHAT IT WRITES ANEW: everything else, by the composer, around those tunes (`Rework`): the take's material is drawn as the
composer draws it for this family and take (the riff or the figure, the bass's ways), its themes are the old ones mended,
the lines under them are written against them (material.counter), and the old tune's own first unit is its motif and its
units' rhythms are the rhythms the opening, the rises, the solo and the close make their phrases of; then the cast is
chosen for these tunes (with the band's or the company's own instruments where the family is theirs), the arc is laid
over the family's sections and the drums are written, and the desk stacks on it as it does on a first draft
(`build.write`).

The result is a new revision of the take's sheet beside the old (tools/revise.py keeps the take of before), its writer
`about["writer"]` the composer's own with "rework" set to the revision that reworked it, and its history saying it is a
rework and how many notes of its tunes moved:

    cd app && uv run --no-sync --with numba python ../tools/revise.py knight/<family>/<take> --recipe ../tools/rework.py \\
        --why "one old song for every four new ones (2026-12-09)" --later
    ... python ../tools/rework.py knight/<family>/<take>         the same rework on paper: the tunes before and after, the summit

House (`HouseRework`): the hook is the old song's own, read from its lead's first drop (else from a theme where the loop has
its own chords), put right by House's rule (compose.house.material.faults) the same way; its answer, its development and
its phrases are made of it as the House composer makes them of a hook of its own, and everything else is written anew.
"""
from __future__ import annotations

import functools
import statistics
from dataclasses import dataclass, field

from . import build
from .compose import accompany, arrange, material
from .compose import song as composed
from .orchestra import BREATH, INSTRUMENTS, Family
from .score import Sheet
from .sheet import note_name
from .theory import Chord, Key

EPS = 1e-6
GRID = 0.25                    # the old writer's tunes are in sixteenths (orchestra._SPLITS)
# A voice in the lead channel that is not a theme's singer: the old writer's slower line under it, the twin guitar a third over
# the lead, the solo (orchestra.Take.lead's tags); and the composer's double and line under (arrange.Song.tune's), so that a
# song reworked once can be reworked again when the composer has moved on.
TAGS = (" under", " twin", " solo", " double", " counter")
# Where a theme is read, by what the old writer did there (orchestra.Take.lead): its own part says it first and alone; a
# valley by one player, plainly; an arrival by the strongest, a second one with it; a form's second verse begins with the
# theme varied; a summit may begin with a band's solo. A riff song's verse ("call") says only half of it.
PLAIN = {"first": 0, "second": 0, "valley": 1, "arrival": 2, "again": 3, "summit": 4}
QUICK = (0.25, 0.5)            # a band's lead guitar's answers: four sixteenths, or two eighths over 150 to the minute
LEGATO = 0.2                   # beats: a note that, as written, ends less than this before the next begins was held into it


# ---------------------------------------------------------------------------------------------------------------------
# The family a sheet belongs to
# ---------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=1)
def _planned() -> dict[str, Family]:
    return {fam.name: fam for fam, _ in build.plan()}


def planned(style: str, name: str):
    """A family as the plan has it now (Knight Rock's and Warcraft's, build.plan; House's, house.PLAN), or None."""
    if style == "house":
        from . import house
        return next((fam for fam in house.PLAN if fam.name == name), None)
    fam = _planned().get(name)
    return fam if fam is not None and fam.character.style == style else None


def family_of(sheet: Sheet):
    """The family a sheet is a take of, as the plan has it now; an error where the plan has no such family, or where the
    family is not what the sheet was written in (a family that has takes never changes)."""
    fam = planned(sheet.style, sheet.family)
    if fam is None:
        raise LookupError("%s/%s is not a family of the plan" % (sheet.style, sheet.family))
    differs = unlike(sheet, fam)
    if differs:
        raise ValueError("%s/%s/%d is not as its family is planned now: %s" % (sheet.style, sheet.family, sheet.take, "; ".join(differs)))
    return fam


def spans_of(fam: Family) -> list[tuple]:
    """Each section of a family with its first bar and its key (the higher key where it is lifted)."""
    out, bar = [], 0
    for section in fam.sections:
        out.append((section, bar, fam.key.lifted(fam.lift) if section.lifted else fam.key))
        bar += section.bars
    return out


def unlike(sheet: Sheet, fam) -> list[str]:
    """What a sheet says that its family as planned does not: its tempo, its metre, its sections' lengths, keys and
    chords (a House song's: its tempo and its story's parts and lengths). Nothing where they agree."""
    out = []
    if abs(sheet.tempo - fam.bpm) > EPS:
        out.append("its tempo is %g, the family's %g" % (sheet.tempo, fam.bpm))
    if sheet.style == "house":
        story, first = [], 0
        for part, bars in fam.story:
            story.append((part, first, bars))
            first += bars
        if [(each["story"], int(each["first"]), int(each["bars"])) for each in sheet.form] != story:
            out.append("its story is %s, the family's %s" % (" ".join("%s %d" % (each["story"], each["bars"]) for each in sheet.form),
                                                            " ".join("%s %d" % (part, bars) for part, _, bars in story)))
        return out
    if abs(sheet.beats - fam.beats) > EPS:
        out.append("it has %g beats a bar, the family %g" % (sheet.beats, fam.beats))
    if len(sheet.form) != len(fam.sections):
        out.append("it has %d sections, the family %d" % (len(sheet.form), len(fam.sections)))
        return out
    for written, (section, bar, key) in zip(sheet.form, spans_of(fam)):
        if int(written["bars"]) != section.bars or int(written["first"]) != bar or list(written["chords"]) != list(section.chords) \
                or written.get("key") != key.name:
            out.append("its %s is %d bars in %s from bar %d, the family's %d in %s from bar %d" % (
                written.get("part") or written["story"], written["bars"], written.get("key"), written["first"], section.bars, key.name, bar))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Reading a theme from an old sheet
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Read:
    """A theme as an old sheet has it: where it was read and its notes, (start, length, step) from the statement's first
    beat, in steps of the key (0 its key note, 7 an octave up)."""
    whose: str
    part: str                      # the section it was read in
    bar: int                       # that section's first bar
    voice: str                     # the old writer's voice that sang it there, and what played it
    instrument: str
    notes: list[tuple[float, float, int]]
    pitches: list[int]             # each note's pitch as it was played
    off_key: int = 0               # notes off the key (a band's lead guitar's bent notes) read as the nearest note of it
    answers: int = 0               # notes of the lead guitar's answers left out
    breaths: int = 0               # notes joined again where a wind player had breathed in one
    folded: int = 0                # notes put back into the line's octave


def step_of(pitch: int, key: Key, chord: Chord) -> tuple[int, bool]:
    """The step of the key a pitch is under a chord (counted from the key note nearest middle C, as `Key.pitch` counts),
    and whether it is a note of the key there. A pitch off the key is read as the nearest note of it: of two as near, the
    one that is a note of the chord, else the lower."""
    for step in range(-35, 50):
        if key.pitch(step, 60, chord) == pitch:
            return step, True
    near = min(range(-35, 50), key=lambda step: (abs(key.pitch(step, 60, chord) - pitch), step % 7 not in material.tones(chord), step))
    return near, False


def heard(voice, first: float, last: float, beats: float, held: bool, answers: bool) -> tuple[list[tuple[float, float, int]], int, int]:
    """A voice's notes from beat `first` to `last` as they were written: (start, length, pitch), the start counted from
    `first`. A performance's few milliseconds early or late are taken off (each start to the nearest sixteenth); a bow's
    or a breath's letting go before the next note is taken for the note held into it (the old writer's tunes run on from
    note to note); `answers`: a band's lead guitar's answers (orchestra.Take._answered: quick notes, each 0.92 of a
    sixteenth or of an eighth long, in the breath before a phrase) are left out, and a held note one was cut out of (let
    go 0.04 of a beat before it) runs on to the next note again; and a note a wind player breathed in
    (orchestra.Take.breathe: let go half a beat before a bar line and taken up on it) is one note again. `held`: the
    instrument the old writer wrote for is one that holds its notes (its notes were played 0.96 of their length,
    orchestra.Take.sing). Also returns how many answers' notes and breaths there were."""
    raw = sorted((note for note in voice.notes if first - GRID / 2 <= note.start < last - GRID / 2), key=lambda note: (note.start, -note.pitch))

    def grid(at: float) -> float:
        return round((at - first) / GRID) * GRID
    breaths = 0
    if voice.instrument in BREATH:
        # (A breath's piece is let go half a beat before the bar line as it stands, not 0.96 of it: joined before anything else.)
        joined: list = []
        for note in raw:
            before = joined[-1] if joined else None
            if before is not None and before.pitch == note.pitch and abs(grid(note.start) % beats) < EPS \
                    and 0.4 <= note.start - (before.start + before.length) <= 0.6:
                joined[-1] = type(note)(before.start, note.start + note.length - before.start, note.pitch, before.loud)
                breaths += 1
                continue
            joined.append(note)
        raw = joined
    raw.sort(key=lambda note: (grid(note.start), -note.pitch))
    kept, answered, on_into, answering = [], 0, set(), False
    for note in raw:
        if answers and any(abs(note.length - quick * 0.92) < 0.004 for quick in QUICK):
            # (Where the answer was played in a rest of the tune's, the note before it was not cut: it keeps its own length.)
            if kept and not answering and abs(kept[-1].length - (grid(note.start) - grid(kept[-1].start) - 0.04)) < 0.005:
                on_into.add(len(kept) - 1)
            answered += 1
            answering = True
            continue
        answering = False
        kept.append(note)
    starts = [grid(note.start) for note in kept]
    out: list[list] = []
    for index, note in enumerate(kept):
        if out and abs(out[-1][0] - starts[index]) < EPS:
            continue                                # (two notes struck together: the higher, as sung, is the tune's)
        out.append([starts[index], note.length / 0.96 if held else note.length, note.pitch, index in on_into])
    span = last - first
    for index, each in enumerate(out):
        start, written, _, runs_on = each
        after = out[index + 1][0] if index + 1 < len(out) else span
        if runs_on or after - (start + written) < LEGATO:
            each[1] = after - start
        else:
            each[1] = min(max(round((start + written) / GRID) * GRID, start + GRID), after) - start
    return [(start, length, pitch) for start, length, pitch, _ in out], answered, breaths


def unfolded(steps: list[int], notes: list[tuple[float, float, int]], ranges: list[tuple[int, int]]) -> tuple[list[int], int]:
    """A line with every note that a player's range put an octave out of it put back (orchestra.Take.sing moved such a
    note by itself where the line was wider than the instrument; sing_low left up the few it could not take down;
    orchestra.given moved a phrase by its own octaves into a band's instrument): a note an octave or more from a
    neighbour in its phrase that an octave the other way would lie within a sixth of both its neighbours, where that
    octave is out of the range of the instrument it was written for or of the one that played it (`ranges`), so that it
    cannot have been written there. A leap the tune itself made stays. Also returns how many were put back."""
    out, count = list(steps), 0
    pitches = [note[2] for note in notes]
    shifted = [0] * len(out)

    def outside(pitch: int) -> bool:
        return any(not low <= pitch <= high for low, high in ranges)
    for _ in range(len(out)):
        moved = False
        for index in range(len(out)):
            near = [other for other in (index - 1, index + 1) if 0 <= other < len(out)
                    and abs(notes[max(index, other)][0] - (notes[min(index, other)][0] + notes[min(index, other)][1])) < 1.0]
            if not near or max(abs(out[index] - out[other]) for other in near) < 7:
                continue
            for move in (-7, 7):
                if outside(pitches[index] + 12 * (shifted[index] + move // 7)) \
                        and all(abs(out[index] + move - out[other]) <= 5 for other in near):
                    out[index] += move
                    shifted[index] += move // 7
                    count += 1
                    moved = True
                    break
        if not moved:
            break
    return out, count


def read_theme(sheet: Sheet, fam: Family, whose: str) -> Read:
    """A theme's first plain statement in an old sheet (see the module's account). An error where no section of the
    family says it whole or nobody sings it there."""
    period, beats = fam.period, fam.beats
    spans = spans_of(fam)
    places = sorted((PLAIN[section.sings], index) for index, (section, _, _) in enumerate(spans)
                    if section.whose == whose and section.sings in PLAIN and section.bars >= period)
    strong = fam.character.strong[sheet.take % len(fam.character.strong)] if fam.character.strong else ""
    tried = []
    for _, index in places:
        section, bar, key = spans[index]
        first, last = bar * beats, (bar + period) * beats
        chords = [key.chord(figure) for figure in section.chords[:period]]
        singers = []
        for name, voice in (sheet.parts.get("lead") or {}).items():
            if name.endswith(TAGS) or voice.drums:
                continue
            count = sum(1 for note in voice.notes if first - GRID / 2 <= note.start < last - GRID / 2)
            if count:
                # (The most notes: the tune's singer, not a double that joins late. Where two sing as many, the strongest
                # the take has, whom the old writer gave an arrival's tune to.)
                singers.append((-count, name != strong, name))
        if not singers:
            tried.append("%s: nobody sings there" % section.part)
            continue
        _, _, name = min(singers)
        voice = sheet.parts["lead"][name]
        # (Only the old writer's lead guitar answered itself: a composer's quick note can be as short as an answer's.)
        answers = bool(fam.character.band) and name == "lead guitar" and (sheet.about.get("writer") or {}).get("name") != "compose"
        written = INSTRUMENTS.get(name) or INSTRUMENTS.get(voice.instrument)
        notes, answered, breaths = heard(voice, first, last, beats, written.held if written else True, answers)
        if len(notes) < 4:
            tried.append("%s: %s has %d notes there" % (section.part, name, len(notes)))
            continue
        steps, off_key = [], 0
        for start, _, pitch in notes:
            step, in_key = step_of(pitch, key, chords[min(int(start / beats + EPS), len(chords) - 1)])
            steps.append(step)
            off_key += not in_key
        ranges = [(INSTRUMENTS[each].low, INSTRUMENTS[each].high) for each in (name, voice.instrument) if each in INSTRUMENTS]
        steps, folded = unfolded(steps, notes, ranges)
        return Read(whose, section.part, bar, name, voice.instrument, [(start, length, step) for (start, length, _), step in zip(notes, steps)],
                    [pitch for _, _, pitch in notes], off_key, answered, breaths, folded)
    raise ValueError("%s/%s/%d: no plain statement of its %s theme (%s)" % (sheet.style, sheet.family, sheet.take, whose,
                                                                              "; ".join(tried) or "no section says it whole"))


# ---------------------------------------------------------------------------------------------------------------------
# A tune put right by the composer's rule
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Mended:
    """A tune put right: its notes (start, length, step), every move made (the note's start, its step before and after,
    and what was wrong), and what the rule leaves to the tune and is still there (material.faults' words)."""
    notes: list[tuple[float, float, int]]
    moves: list[tuple[float, int, int, str]] = field(default_factory=list)
    left: list[str] = field(default_factory=list)

    @property
    def moved(self) -> int:
        """How many notes are not where they were read."""
        return len({start for start, _, _, _ in self.moves})


ON_CHORD = "long or on a strong beat, off its chord"
NO_FIGURE = "off its chord, neither passing nor turning"
AWKWARD = "an augmented second, a tritone or a seventh from the note before"
AGAIN = "again"                                # (said as how many times running)
TIMES = {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


class ThemeRule:
    """The composer's rule for a theme (material.faults), as `put_right` asks it: times in beats, over a chord a bar. A
    note longer than a beat or on a strong beat is a note of its chord; any other off the chord passes or turns, joined to
    the notes either side; no note three times running. (An awkward interval is the tune's own here: the composer avoids
    making one, and says where one is.)"""
    breath = 1.0                                # beats of rest that part two phrases
    again = 2                                   # a note said this many times running and no more
    mends_awkward = False

    def __init__(self, chords: list[Chord], scale: tuple[int, ...], beats: float, metre: str):
        self.chords, self.scale, self.beats, self.metre = chords, scale, beats, metre

    def chord(self, start: float) -> Chord:
        return material.chord_under(self.chords, self.beats, start)

    def on(self, start: float, step: int) -> bool:
        return step % 7 in material.tones(self.chord(start))

    def must(self, start: float, length: float) -> bool:
        return material.must_be_on(start, length, self.beats, self.metre)

    def figure(self, line: list, ons: list[bool], index: int) -> bool:
        if index == 0 or index + 1 >= len(line) or abs(line[index - 1][0] + line[index - 1][1] - line[index][0]) > EPS \
                or abs(line[index][0] + line[index][1] - line[index + 1][0]) > EPS:
            return False
        return material.figure_ok([note[2] for note in line], ons, index)

    def semitone(self, start: float, step: int) -> int:
        return material.semitone(self.scale, self.chord(start), step)

    def awkward(self, before: tuple, after: tuple) -> bool:
        span = abs(self.semitone(after[0], after[2]) - self.semitone(before[0], before[2]))
        return after[0] - (before[0] + before[1]) < self.breath - EPS and (span == 6 or (abs(after[2] - before[2]) == 1 and span == 3)
                                                                            or span in (10, 11, 13, 14))

    def left(self, line: list) -> list[str]:
        return material.faults([(start, length, step, 0.7) for start, length, step in line], self.chords, self.beats, self.scale, self.metre,
                               wide=99)


def put_right(notes: list[tuple[float, float, int]], rule) -> Mended:
    """A tune put right by a rule (`ThemeRule`, House's `HookRule`) with the smallest changes (see the module's account).
    The rhythm stays as it is; each fault is mended by moving one note, chosen with where it goes by what the move costs
    (`cost`); a move that would leave a fault near it is not taken where another mends it clean. An error where something
    is still wrong after every way has been tried."""
    count = len(notes)
    starts, lengths = [note[0] for note in notes], [note[1] for note in notes]
    was = [note[2] for note in notes]
    steps = list(was)

    def line() -> list:
        return [(start, length, step) for start, length, step in zip(starts, lengths, steps)]

    def on(index: int, step: int | None = None) -> bool:
        return rule.on(starts[index], steps[index] if step is None else step)

    def phrase(before: int, after: int) -> bool:
        """Whether two notes are in one phrase: no breath between them."""
        return starts[after] - (starts[before] + lengths[before]) < rule.breath - EPS

    def fault(index: int) -> str:
        if not on(index):
            if rule.must(starts[index], lengths[index]):
                return ON_CHORD
            if not rule.figure(line(), [on(each) for each in range(count)], index):
                return NO_FIGURE
        if rule.mends_awkward and index and rule.awkward(line()[index - 1], line()[index]):
            return AWKWARD
        if index >= rule.again and len(set(steps[index - rule.again:index + 1])) == 1:
            return AGAIN
        return ""

    def faults_near(index: int) -> int:
        """The faults a move of this note can mend or make: its own, and its neighbours' as far as a run of passing notes
        through it reaches."""
        return sum(1 for each in range(max(index - 4, 0), min(index + 5, count)) if fault(each))

    def cost(index: int, step: int) -> float:
        """What moving a note to a step costs: a fault left near it most; then a note moved that was where it was read;
        how far from there it goes; an up or a down of the line turned round (a repeat made a move, or a move a repeat,
        a quarter of that); a leap over a sixth in a phrase, or an augmented second, a tritone or a seventh made with a neighbour;
        and last, where all else is even, away from the note that follows rather than towards it."""
        hold = steps[index]
        steps[index] = step
        price = 10.0 * faults_near(index)
        price += 1.0 if hold == was[index] else 0.0
        price += abs(step - was[index])
        for other in (index - 1, index + 1):
            if not 0 <= other < count or not phrase(min(index, other), max(index, other)):
                continue
            then = (was[index] > was[other]) - (was[index] < was[other])
            now = (step > steps[other]) - (step < steps[other])
            if then != now:
                price += 0.5 if 0 in (then, now) else 2.0
            if abs(step - steps[other]) > 5:
                price += 3.0
            first, second = sorted((index, other))
            if rule.awkward(line()[first], line()[second]):
                price += 2.0
        if index + 1 < count and abs(step - steps[index + 1]) > abs(hold - steps[index + 1]):
            price += 0.05
        steps[index] = hold
        return price

    def options(index: int) -> list[int]:
        """Where a note may go: a note of its chord within a fourth; a note on a weak beat, a step either way (a passing
        note or a neighbour, where it then passes or turns)."""
        here = steps[index]
        out = [step for step in range(here - 3, here + 4) if step != here and on(index, step)]
        if not rule.must(starts[index], lengths[index]):
            out += [step for step in (here - 1, here + 1) if not on(index, step)]
        return out

    # The notes a long or strong note must sit on are mended first, from the left: once they are on the chord most of
    # the notes between them pass or turn as they are (the old writer's motif said over another chord kept its quick notes
    # running from one note to the next, and only its notes on the beats were off). Then a quick note that still neither
    # passes nor turns, an awkward interval where the rule mends one, and last a note said too often.
    order = (ON_CHORD, NO_FIGURE, AWKWARD, AGAIN)
    moves: list[tuple[float, int, int, str]] = []
    for _ in range(6 * count):
        found = [(why, index) for index in range(count) for why in [fault(index)] if why]
        if not found:
            break
        why, wrong = min(found, key=lambda each: (order.index(each[0]), each[1]))
        movable = list(range(max(wrong - rule.again, 0), wrong + 1)) if why == AGAIN else [wrong - 1, wrong] if why == AWKWARD else [wrong]
        choices = [(cost(index, step), index, step) for index in movable for step in options(index)]
        if not choices:
            raise ValueError("a note at %g cannot be put right: %s" % (starts[wrong], why))
        _, index, step = min(choices)
        moves.append((starts[index], steps[index], step, "the same note %s times running" % TIMES.get(rule.again + 1, rule.again + 1)
                      if why == AGAIN else why))
        steps[index] = step
    still = [(starts[index], fault(index)) for index in range(count) if fault(index)]
    if still:
        raise ValueError("a tune could not be put right by the rule: %s" % "; ".join("at %g, %s" % each for each in still[:4]))
    # (A note moved and moved back is where it was: only the notes that end elsewhere are counted, each by its first reason.)
    first_why: dict[float, tuple[int, str]] = {}
    for start, before, _, why in moves:
        first_why.setdefault(start, (before, why))
    final = [(start, first_why[start][0], steps[starts.index(start)], first_why[start][1]) for start in sorted(first_why)
             if steps[starts.index(start)] != was[starts.index(start)]]
    return Mended(line(), final, rule.left(line()))


# ---------------------------------------------------------------------------------------------------------------------
# A theme of the composer's made of an old tune
# ---------------------------------------------------------------------------------------------------------------------
UNITS = ("motif", "answer", "sequence", "half close", "return", "high point", "drive")


def density(notes: list[tuple[float, float, int]]) -> float:
    """Notes to the beat over a tune's span: how busy it is."""
    if not notes:
        raise ValueError("a theme with no notes has no density")
    span = max(start + length for start, length, _ in notes) - min(start for start, _, _ in notes)
    return len(notes) / max(span, 1e-9)


def theme_of(notes: list[tuple[float, float, int]], chords: list[Chord], scale: tuple[int, ...], metre: str, beats: float,
             unit: int, bpm: float) -> material.Theme:
    """An old tune as the composer's own `material.Theme`, so that everything the composer makes of a theme it makes of
    this one: its first unit is the motif (its rhythm, its notes on the chord, its shape over the root of each bar's
    chord), its units are named as a period's are (the old writer's eight bars were a motif said three times and a close;
    its sixteen a question that ends away from home and its answer), and the rhythm of each kind of unit, which the
    opening's, the rises', the solo's and the close's phrases are made of, is that unit's own. A unit in which no note
    begins has the composer's first rhythm of that kind instead."""
    bars = len(chords)
    whole = unit * beats
    last_at = (bars - 1) * beats
    top = max(step for _, _, step in notes)

    def cell(first: float, last: float) -> material.Cell:
        return tuple((start - first, min(length, last - start)) for start, length, _ in notes if first - EPS <= start < last - EPS)
    spans = {"motif": (0.0, whole), "answer": (whole, 2 * whole), "half": (3 * whole, 4 * whole), "drive": (6 * whole, 7 * whole)}
    if unit == 2:
        spans["approach"] = (7 * whole, 7 * whole + beats)
    spans["last"] = (last_at, last_at + beats)
    dense = statistics.median(length for _, length, _ in notes) < 1.0
    plain = material.cells(metre, beats, unit, dense, beats * 60.0 / bpm)
    rhythms = {kind: cell(*span) or plain[kind][0] for kind, span in spans.items()}
    said = [(start, step) for start, _, step in notes if start < whole - EPS]
    if len(said) == len(rhythms["motif"]):
        shape = tuple(step - material.chord_under(chords, beats, start).root for start, step in said)
    else:
        shape = tuple(0 for _ in rhythms["motif"])          # (no note begins in the first unit: a motif of its rhythm alone)
    motif = material.Motif(rhythms["motif"], material.resting(rhythms["motif"], beats, metre), shape)
    told = [(name, index * whole, whole) for index, name in enumerate(UNITS)]
    if unit == 2:
        told.append(("approach", 7 * whole, beats))
    told.append(("close", last_at, beats))
    weighted = []
    for start, length, step in notes:
        chord = material.chord_under(chords, beats, start)
        weight = 0.62 + (0.1 if material.strong(start, beats, metre) else 0.0) + (0.06 if step % 7 in material.tones(chord) else 0.0) \
            + (0.12 if step == top else 0.0)
        weighted.append((round(start, 4), length, step, round(min(weight, 1.0), 3)))
    last = notes[-1][2]
    home = min((step for step in range(last - 6, last + 7) if step % 7 == 0), key=lambda step: (abs(step - last), step))
    return material.Theme(notes=weighted, bars=bars, unit=unit, beats=beats, motif=motif, rhythms=rhythms, units=told, peak=top,
                          start=notes[0][2], home=home)


def placed(first: list[tuple[float, float, int]], second: list[tuple[float, float, int]], lower: bool) -> tuple[list, list]:
    """The two tunes in the octaves a composer's would lie in: the first with its middle at about the key's fourth over its
    key note (where the composer's first themes lie), and the second a third to an octave and a third under it or over it,
    as the old song had it (`lower`), nearest a fourth or so away (song.Material)."""
    def middle(notes: list) -> float:
        total = sum(length for _, length, _ in notes)
        return sum(step * length for _, length, step in notes) / total

    def moved(notes: list, octaves: int) -> list:
        return [(start, length, step + 7 * octaves) for start, length, step in notes]
    first = moved(first, round((3.5 - middle(first)) / 7.0))
    aim = middle(first) + (-4.0 if lower else 3.0)
    shifts = [count for count in range(-6, 7) if 2.5 <= abs(middle(second) + 7 * count - middle(first)) <= 9.5
              and (middle(second) + 7 * count < middle(first)) == lower]
    shift = min(shifts or range(-6, 7), key=lambda count: abs(middle(second) + 7 * count - aim))
    return first, moved(second, shift)


# ---------------------------------------------------------------------------------------------------------------------
# The rework
# ---------------------------------------------------------------------------------------------------------------------
WHY = ("one old song reworked for every four new ones (the owner, 2026-12-09: \"just keep making 4 new songs for every old one "
       "you iterate, with the new composer rules\")")


class Rework:
    """An old Knight Rock or Warcraft song reworked (see the module's account), on paper: `sheet` is the new revision's
    music (nothing is saved here); `read` and `mended` are its two themes as read and as put right."""

    def __init__(self, old: Sheet):
        if old.style not in ("knight", "warcraft"):
            raise ValueError("%s is a %s song: House's are reworked by `HouseRework`" % (old.family, old.style))
        self.old, self.take = old, old.take
        self.fam = fam = family_of(old)
        if fam.metre not in material.STRONG:
            raise ValueError("%s is in %s: the composer writes in %s only" % (fam.name, fam.metre, ", ".join(material.STRONG)))
        writer = (old.about.get("writer") or {}).get("name")
        if writer == "compose" and not (old.about.get("writer") or {}).get("rework"):
            raise ValueError("%s/%s/%d was written by the composer already: it is not an old song" % (old.style, old.family, old.take))
        self.read = {whose: read_theme(old, fam, whose) for whose in ("first", "second")}
        # The take's material as the composer draws it, for everything but its tunes (the riff or the figures, the bass's
        # ways); the tunes are the old ones, put right over the chords the composer sings them over.
        self.made = made = composed.Material(fam, old.take)
        lower = statistics.median(self.read["second"].pitches) < statistics.median(self.read["first"].pitches)
        first, second = placed(self.read["first"].notes, self.read["second"].notes, lower)
        self.before = {"first": first, "second": second}
        self.mended = {whose: put_right(self.before[whose], ThemeRule(made.chords[whose], made.scale, fam.beats, fam.metre))
                       for whose in ("first", "second")}
        made.first, made.second = (theme_of(self.mended[whose].notes, made.chords[whose], made.scale, fam.metre, fam.beats, made.unit, fam.bpm)
                                   for whose in ("first", "second"))
        made.lower = lower
        made.under = {whose: material.counter(made.theme(whose), made.chords[whose], made.scale, fam.metre) for whose in ("first", "second")}
        # The second theme's riff (edition 2) follows the old tunes, not the ones drawn and set aside: busier where the old
        # second theme is the broader, an octave up where it lies over the first.
        if made.riff:
            busier = density(self.mended["second"].notes) < density(self.mended["first"].notes)
            made.riffs = {"first": made.riff, "second": accompany.second_riff(composed.stream(fam, old.take, "second riff"), made.riff,
                                                                              busier=busier, higher=not lower)}
        self.song = arrange.Song(fam, old.take, made=made)
        self.sheet = build.write(fam, old.take, written=self.song)
        self.sheet.about["writer"] = dict(self.sheet.about["writer"], rework=old.revision + 1)

    @property
    def what(self) -> str:
        """The rework as its sheet's history says it."""
        said = []
        for whose in ("first", "second"):
            read, mended = self.read[whose], self.mended[whose]
            said.append("the %s theme, the %s's at bar %d: %d of its %d notes moved" % (whose, read.voice, read.bar + 1, mended.moved, len(mended.notes)))
        return ("reworked by the composer (studio.compose, edition %d): its two themes kept as its sheet had them and put right by the "
                "rule (%s); its riff or figure, bass, lines under the tunes, drums, arc and players written anew" % (arrange.EDITION, "; ".join(said)))

    def lay_on(self, sheet: Sheet) -> None:
        """Puts the rework into the take's own sheet (the one tools/revise.py revises): its parts, what the desk needs and
        its form; its title, its take and its history stay."""
        if [(each["first"], each["bars"]) for each in sheet.form] != [(each["first"], each["bars"]) for each in self.sheet.form]:
            raise ValueError("%s/%d: the rework's form is not the sheet's" % (sheet.family, sheet.take))
        sheet.parts, sheet.about, sheet.airs, sheet.form = self.sheet.parts, self.sheet.about, self.sheet.airs, self.sheet.form


def rework(sheet: Sheet):
    """An old song reworked on paper, by its style's composer."""
    if sheet.style == "house":
        return HouseRework(sheet)
    return Rework(sheet)


def revise(sheet: Sheet) -> tuple[str, str]:
    """tools/revise.py's recipe: the sheet it is given reworked (see the module's account); what was done and why."""
    made = rework(sheet)
    made.lay_on(sheet)
    return made.what, WHY


# ---------------------------------------------------------------------------------------------------------------------
# On paper
# ---------------------------------------------------------------------------------------------------------------------
def degree(step: int) -> str:
    """A step as a degree of the scale (1 the key note), with ' for each octave over the key note's and , for each under."""
    octave = step // 7
    return "%d%s" % (step % 7 + 1, "'" * octave if octave > 0 else "," * -octave)


def bars_of(notes: list[tuple[float, float, int]], figures: list[str], beats: float, moved: set[float] = frozenset()) -> list[str]:
    """A tune bar by bar over its chords: each note as its degree and its length in beats (a * where it was moved)."""
    out = []
    for bar, figure in enumerate(figures):
        inside = [note for note in notes if bar * beats - EPS <= note[0] < (bar + 1) * beats - EPS]
        out.append("%3d %-3s %s" % (bar + 1, figure, " ".join("%s%s:%g" % ("*" if any(abs(note[0] - each) < EPS for each in moved) else "",
                                                                         degree(note[2]), note[1]) for note in inside) or "-"))
    return out


def paper(made) -> str:
    """What a rework is, as a musician reads it: where each tune was read, the first theme before and after over its
    chords, every note moved and why, what the rule leaves, and the summit as the rework has it."""
    if isinstance(made, HouseRework):
        return made.paper()
    fam, sheet = made.fam, made.sheet
    lines = ["%s (%s/%s/%d): %s, %s, %g to the minute; the composer's edition %d, its writer %s" % (
        sheet.title, sheet.style, sheet.family, sheet.take, fam.key.name, fam.metre, fam.bpm, arrange.EDITION, sheet.about["writer"])]
    for whose in ("first", "second"):
        read, mended = made.read[whose], made.mended[whose]
        lines.append("%s theme: read in the %s (bar %d) from %s (%s), %d notes%s%s%s%s" % (
            whose, read.part, read.bar + 1, read.voice, read.instrument, len(read.notes),
            "; %d off the key read as the key's" % read.off_key if read.off_key else "",
            "; %d answers' notes left out" % read.answers if read.answers else "",
            "; %d breaths joined" % read.breaths if read.breaths else "",
            "; %d notes put back into the line's octave" % read.folded if read.folded else ""))
        lines.append("  moved: %d of %d notes" % (mended.moved, len(mended.notes)))
        for start, before, after, why in mended.moves:
            lines.append("    beat %-6g %s -> %s (%s)" % (start, degree(before), degree(after), why))
        if mended.left:
            lines.append("  left to the tune (not the rule's to mend): %s" % "; ".join(mended.left))
    chords = made.made.figures["first"]
    moved = {start for start, _, _, _ in made.mended["first"].moves}
    lines.append("the first theme before (as read, degrees and lengths in beats over its chords):")
    lines += ["  " + row for row in bars_of(made.before["first"], chords, fam.beats)]
    lines.append("and after (* moved):")
    lines += ["  " + row for row in bars_of(made.mended["first"].notes, chords, fam.beats, moved)]
    lines.append(summit(made.song, made.sheet))
    return "\n".join(lines)


def summit(song, sheet: Sheet) -> str:
    """The summit as the rework has it: who plays it and in what role, how many notes a bar, their range; and the first
    eight notes the tune's singer has there."""
    section = next(each for each in sheet.form if each.get("part") == "summit" or each["story"] == "moment")
    for each in sheet.form:
        if each.get("part") == "summit":
            section = each
    first, last = section["first"] * sheet.beats, (section["first"] + section["bars"]) * sheet.beats
    roles = getattr(song, "roles", {})
    rows = ["the summit (%s, bars %d-%d, %s):" % (section.get("part") or section["story"], section["first"] + 1, section["first"] + section["bars"],
                                                  section.get("key", ""))]
    for channel, parts in sheet.parts.items():
        for name, voice in parts.items():
            inside = [note for note in voice.notes if first - EPS <= note.start < last - EPS]
            if not inside:
                continue
            role = roles.get((channel, name), "")
            if voice.drums:
                rows.append("  %-8s %-30s %-8s %5.1f strokes a bar" % (channel, name, role or "drums", len(inside) / section["bars"]))
                continue
            rows.append("  %-8s %-30s %-8s %5.1f notes a bar, %s to %s" % (channel, name, role, len(inside) / section["bars"],
                                                                        note_name(min(note.pitch for note in inside)), note_name(max(note.pitch for note in inside))))
    sung = [(name, voice) for (channel, name), role in roles.items() if channel == "lead" and role == "tune"
            for voice in [sheet.parts[channel].get(name)] if voice is not None and any(first - EPS <= note.start < last - EPS for note in voice.notes)]
    if sung:
        name, voice = max(sung, key=lambda each: sum(1 for note in each[1].notes if first - EPS <= note.start < last - EPS))
        notes = sorted((note for note in voice.notes if first - 0.12 <= note.start < last), key=lambda note: note.start)[:8]
        rows.append("  the tune there (%s): %s" % (name, " ".join("%s:%g" % (note_name(note.pitch), round(note.length * 4) / 4) for note in notes)))
    return "\n".join(rows)


# ---------------------------------------------------------------------------------------------------------------------
# House
# ---------------------------------------------------------------------------------------------------------------------
class HookRule:
    """House's rule for a hook (compose.house.material.faults), as `put_right` asks it: times in sixteenths, over a chord a
    bar. A note on a beat or longer than an eighth is a note of its chord; any other off it passes or turns, an eighth at
    the most, joined to the notes either side; no augmented second, tritone, seventh or leap over an octave between two
    notes a beat apart or less (the House composer's own hooks have none, and its phrases are held to that); and no note
    said more often running than the hook's manner allows (twice in a sung hook)."""
    breath = 4
    mends_awkward = True

    def __init__(self, chords: list, loop, manner):
        from .compose.house import material as hooks          # (House's composer and its desk, only where House is reworked)
        self.hooks, self.chords, self.loop, self.manner = hooks, chords, loop, manner
        self.again = manner.repeats

    def chord(self, start: float):
        return self.chords[min(int(start) // 16, len(self.chords) - 1)]

    def on(self, start: float, step: int) -> bool:
        return self.loop.on(self.chord(start), step)

    def must(self, start: float, length: float) -> bool:
        return self.hooks.strong(int(start), int(length))

    def figure(self, line: list, ons: list[bool], index: int) -> bool:
        return self.hooks.figure([(int(at), int(length), step, 0.8) for at, length, step in line], ons, index)

    def awkward(self, before: tuple, after: tuple) -> bool:
        return after[0] - (before[0] + before[1]) < self.breath and self.hooks.awkward(self.loop, before[2], after[2])

    def left(self, line: list) -> list[str]:
        return self.hooks.faults([(int(at), int(length), step, 0.8) for at, length, step in line], self.chords, self.loop,
                                 span=self.manner.span + 2, repeats=self.manner.repeats)


@dataclass
class HookRead:
    """A House song's hook as its old sheet has it: where it was read, and its two bars, (sixteenth, sixteenths long, step)
    with the step counted as the House composer counts it (0 the key note at or over middle C)."""
    where: str
    bar: int
    voice: str
    instrument: str
    notes: list[tuple[int, int, int]]
    pitches: list[int]
    off_key: int = 0
    cut: int = 0                   # notes held over a change of chord, cut at the bar line
    folded: int = 0


def heard16(voice, first: int, span: int) -> list[list[int]]:
    """A House voice's notes from sixteenth `first` for `span` sixteenths as the old writer wrote them: [sixteenth, how
    many sixteenths, pitch]. The old writer played a note 0.96 of its length (0.9 of a long one not joined to the one
    before, studio.house.Take.lead), each a few milliseconds early or late: each start to its sixteenth, each length the
    whole number of sixteenths it was, and none over the next note's start."""
    out: list[list[int]] = []
    for note in sorted(voice.notes, key=lambda note: (note.start, -note.pitch)):
        at = round(note.start * 4) - first
        if not 0 <= at < span or (out and out[-1][0] == at):
            continue
        played = note.length * 4
        written = min((played / 0.96, played / 0.9), key=lambda each: abs(each - round(each)))
        out.append([at, max(int(round(written)), 1), note.pitch])
    for index, each in enumerate(out):
        after = out[index + 1][0] if index + 1 < len(out) else span
        each[1] = max(min(each[1], after - each[0]), 1)
    return out


def read_hook(sheet: Sheet, fam, loop) -> HookRead:
    """A House song's hook (see the module's account): the first two bars its lead says in a drop, where the old writer
    said its tune whole from the loop's first bar (studio.house.Take.lead: every second eight bars of a drop), by the lead
    that sings most of those eight bars; a riff that is called and answered (a hard song's) takes its answer from the
    voice that says it. Else from a theme's second half, where the loop has the hook's own chords there. An error where no
    lead says it anywhere."""
    from .compose.house import material as hooks
    places = []
    for section in sheet.form:
        if section["story"] == "moment":
            places += [("drop at bar %d" % (section["first"] + 1 + inside), section["first"] + inside, min(8, section["bars"] - inside))
                       for inside in range(0, section["bars"], 16)]
    for section in sheet.form:
        half = section["bars"] // 2 if not fam.hard else 0
        if section["story"] == "theme" and loop.chords(half, 2) == loop.chords(0, 2):
            places.append(("theme at bar %d" % (section["first"] + 1 + half), section["first"] + half, 2))
    leads = [(name, voice) for name, voice in (sheet.parts.get("lead") or {}).items() if voice.notes and not voice.drums]
    tried = []
    for where, bar, bars in places:
        first = bar * hooks.BAR
        counted = [(sum(1 for note in voice.notes if first - 0.5 <= note.start * 4 < first + bars * hooks.BAR - 0.5), name) for name, voice in leads]
        count, name = max(counted, default=(0, ""))
        if not count:
            tried.append("%s: no lead" % where)
            continue
        notes = heard16(sheet.parts["lead"][name], first, 2 * hooks.BAR)
        if notes and all(at < hooks.BAR for at, _, _ in notes):
            # (A riff called and answered: its answer in the second bar is the other synth's.)
            answers = [(len(heard16(voice, first + hooks.BAR, hooks.BAR)), other) for other, voice in leads if other != name
                       and not heard16(voice, first, hooks.BAR)]
            if answers and max(answers)[0]:
                notes += [[at + hooks.BAR, length, pitch] for at, length, pitch in heard16(sheet.parts["lead"][max(answers)[1]], first + hooks.BAR, hooks.BAR)]
        if len(notes) < 3:
            tried.append("%s: %s has %d notes" % (where, name, len(notes)))
            continue
        chords = loop.chords(0, 2)
        cut = 0
        for each in notes:
            if each[0] < hooks.BAR < each[0] + each[1] and chords[0] != chords[1]:
                each[1] = hooks.BAR - each[0]
                cut += 1
        steps = [loop.nearest(pitch) for _, _, pitch in notes]
        off_key = sum(1 for step, (_, _, pitch) in zip(steps, notes) if loop.pitch(step) != pitch)
        played = sheet.parts["lead"][name].instrument
        ranges = [(0, 93)] + ([(INSTRUMENTS[played].low, INSTRUMENTS[played].high)] if played in INSTRUMENTS else [])
        steps, folded = unfolded(steps, [(at / 4.0, length / 4.0, pitch) for at, length, pitch in notes], ranges)
        return HookRead(where, bar, name, played, [(at, length, step) for (at, length, _), step in zip(notes, steps)],
                        [pitch for _, _, pitch in notes], off_key, cut, folded)
    raise ValueError("house/%s/%d: no lead says its hook (%s)" % (sheet.family, sheet.take, "; ".join(tried) or "it has no drop"))


def riffish(notes: list[tuple[int, int, int]], loop, chords: list) -> bool:
    """Whether a hook is a riff (a cell of the chord's notes struck again and again) rather than a sung one: six strokes or
    more, half of them a sixteenth or an eighth long, every one on its chord (the old writer's riffs spelt the chord)."""
    lengths = sorted(length for _, length, _ in notes)
    return len(notes) >= 6 and lengths[len(lengths) // 2] <= 2 and all(loop.on(chords[min(at // 16, len(chords) - 1)], step) for at, _, step in notes)


class HouseRework:
    """An old House song reworked (see the module's account), on paper: `sheet` is the new revision's music (nothing is
    saved here); `read` and `mended` are its hook as read and as put right; `hook` is what the House composer made of it."""

    def __init__(self, old: Sheet):
        from . import club, house
        from .compose.house import arrange as house_arrange
        from .compose.house import material as hooks
        self.old, self.take = old, old.take
        self.fam = fam = family_of(old)
        writer = old.about.get("writer") or {}
        if writer.get("name") == "compose" and not writer.get("rework"):
            raise ValueError("house/%s/%d was written by the composer already: it is not an old song" % (old.family, old.take))
        self.loop = loop = hooks.Loop(fam)
        self.read = read_hook(old, fam, loop)
        palette = house_arrange.palette_of(fam)
        chords = loop.chords(0, 2)
        if palette.get("low") and fam.role not in house.CALM_ROLES:
            self.kind, self.way = fam.hook or "hammer", "root"
        elif fam.role not in house.CALM_ROLES and riffish(self.read.notes, loop, chords):
            self.kind, self.way = "riff", "sequence"
        else:
            self.kind, self.way = "sung", "held"
        manner = hooks.MANNERS.get(self.kind, hooks.SUNG)
        self.mended = put_right(self.read.notes, HookRule(chords, loop, manner))
        if self.mended.left:
            raise ValueError("house/%s/%d: its hook breaks House's rule where it is not the rule's to mend: %s" % (
                old.family, old.take, "; ".join(self.mended.left[:3])))
        mended = [(int(at), int(length), step, 0.8) for at, length, step in self.mended.notes]
        centre = round(sum(step * length for _, length, step, _ in mended) / sum(length for _, length, _, _ in mended))
        with house.at(fam.bpm):
            self.hook = hooks.made_of(fam, old.take, mended, self.kind, self.way, centre)
            self.song = house_arrange.Song(fam, old.take, hook=self.hook)
        self.sheet = club.write(fam.name, old.take, written=self.song)
        self.sheet.about["writer"] = dict(self.sheet.about["writer"], rework=old.revision + 1)

    @property
    def what(self) -> str:
        from .compose.house import arrange as house_arrange
        return ("reworked by the House composer (studio.compose.house, edition %d): its hook kept as its sheet had it (the %s's, from the %s) and "
                "put right by the rule (%d of its %d notes moved), said as a %s hook; its answer, development, phrases, groove, bass, chords, pad, "
                "arc and players written anew" % (house_arrange.EDITION, self.read.voice, self.read.where, self.mended.moved,
                                                    len(self.mended.notes), self.kind))

    def lay_on(self, sheet: Sheet) -> None:
        """Puts the rework into the take's own sheet: its parts, what the desk needs and its form; its title, its take and
        its history stay."""
        if [(each["first"], each["bars"]) for each in sheet.form] != [(each["first"], each["bars"]) for each in self.sheet.form]:
            raise ValueError("house/%s/%d: the rework's form is not the sheet's" % (sheet.family, sheet.take))
        sheet.parts, sheet.about, sheet.airs, sheet.form = self.sheet.parts, self.sheet.about, self.sheet.airs, self.sheet.form

    def paper(self) -> str:
        """The rework as a musician reads it: where the hook was read, the hook before and after over its two chords (each
        note as its degree and its length in sixteenths), every note moved, what the composer made of it, and the last
        drop as the rework has it."""
        fam, read, mended = self.fam, self.read, self.mended
        figures = ["%d%s" % (root + 1, colour) for root, colour in self.loop.chords(0, 2)]
        lines = ["%s (house/%s/%d): %s %s, %g to the minute; a %s hook (%s); its writer %s" % (
            self.sheet.title, fam.name, self.take, fam.key, fam.mode, fam.bpm, self.kind, self.way, self.sheet.about["writer"]),
            "the hook: read from the %s (%s), the %s, %d notes%s%s%s" % (
                read.where, read.voice, read.instrument, len(read.notes), "; %d off the key" % read.off_key if read.off_key else "",
                "; %d held over a change of chord, cut at the bar line" % read.cut if read.cut else "",
                "; %d put back into the line's octave" % read.folded if read.folded else ""),
            "  moved: %d of %d notes" % (mended.moved, len(mended.notes))]
        for start, before, after, why in mended.moves:
            lines.append("    sixteenth %-4d %s -> %s (%s)" % (start, degree(before), degree(after), why))
        moved = {start for start, _, _, _ in mended.moves}

        def bars(notes, mark=frozenset()) -> list[str]:
            return ["  %d %-5s %s" % (bar + 1, figures[bar], " ".join("%s%s:%d" % ("*" if at in mark else "", degree(step), length)
                                                                       for at, length, step in notes if bar * 16 <= at < (bar + 1) * 16) or "-")
                    for bar in range(2)]
        lines.append("before (degrees and lengths in sixteenths):")
        lines += bars(read.notes)
        lines.append("after (* moved):")
        lines += bars(mended.notes, moved)
        lines.append("its answer: %s" % " ".join("%s:%d" % (degree(step), length) for _, length, step, _ in self.hook.answer))
        lines.append("its development: %s" % " ".join("%s:%d" % (degree(step), length) for _, length, step, _ in self.hook.development))
        drops = [each for each in self.sheet.form if each["story"] == "moment"]
        section = drops[-1]
        first, last = section["first"] * 4.0, (section["first"] + section["bars"]) * 4.0
        lines.append("the last drop (bars %d-%d):" % (section["first"] + 1, section["first"] + section["bars"]))
        for channel, parts in self.sheet.parts.items():
            for name, voice in parts.items():
                inside = [note for note in voice.notes if first - EPS <= note.start < last - EPS]
                if inside:
                    lines.append("  %-8s %-26s %-24s %5.1f a bar%s" % (channel, name, voice.instrument, len(inside) / section["bars"],
                                                                     "" if voice.drums else ", %s to %s" % (note_name(min(note.pitch for note in inside)),
                                                                                                          note_name(max(note.pitch for note in inside)))))
        return "\n".join(lines)
