"""House's tune, written before any sound is chosen: the hook, its answer and its development, over the loop's own chords.

Everything here is in sixteenths and steps of the scale. A line is a list of notes, each (where it begins, in sixteenths
from the line's own first bar; how long it is, in sixteenths; its step, 0 the key note at or above middle C as
`house.Changes.pitch` counts; how hard). The chord under a note is the chord of its bar: no note of a hook is held over a
change of chord.

THE RULE. A note on a beat, or longer than an eighth, is a note of the chord under it. Any other note may be off the chord
only as a passing note (reached by step and left by step the same way, between notes of the chord, with nothing between
them) or as a neighbour (a step away and straight back); and no such note is longer than an eighth. Between two notes in a
row there is no tritone, no augmented second, no seventh and nothing wider than an octave (`faults`).

THE HOOK is two bars, or four over a loop that changes chord every bar, in some takes. It is made in one of three manners:

- sung: a call (a bar with a note off the beat held over the next one, the syncopation a house tune leans on) and a
  landing (a bar that comes to a long note and a breath), its steps found note by note under the rule, with one leap of a
  fourth or more and one high point;
- a riff: a cell of three or four notes of the chord (counted on the chord: its root, third, fifth, octave) said over a
  syncopated rhythm again and again, so that the cell runs across the beat; over each chord it is spelt on that chord's
  own notes and keeps its shape, as an arpeggiated house hook does;
- a hard song's riff, in the family's own way (`house.HOOKS_OF`): one note hammered with its turns, a machine's line of
  sixteen steps, long notes slid into one another, a call low down and its answer, a guitarist's riff with its holes, a
  toll, or an odd cell running over the four. Its rhythm is the old writer's table for that way; its steps are found
  under the rule here.

Of the lines that come out, the one kept is the one nearest a hook that stays in the head (`catchy`): three to six
pitches, one leap that is its own, one high point that is not its first note, mostly steps, its second bar beginning as
its first did, and a landing on the root, the third or the fifth.

THE ANSWER keeps the hook's first half and comes down to a long note on the root of its chord. THE DEVELOPMENT keeps the
hook's first half and lifts its second: higher by a third, to a high point over the hook's own. It is what the second
half of a song says in the hook's place: the hook developed, not a new tune.

THE PHRASE is eight bars, as a house phrase is: the hook, the hook over the next chords, the hook again and the answer (A
A' A B), or the hook and its answer where the hook is four bars (A B); in the second half of a song the development comes
in the third place (A A' V B, or V B). Said over other chords than its own, a statement keeps its rhythm and as many of its
notes as the rule lets it ("held"), or moves with the root ("sequence"), whichever the take drew; a riff's cell is spelt
on the other chords' notes; whatever still breaks the rule is put right note by note, and if anything is left the line is
found again over those chords with the same rhythm and the same shape. Every section starts at the top of the loop and
every phrase is eight bars, so a phrase is the same notes wherever it comes: a riff is a loop.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from ... import house

BAR = 16                       # sixteenths in a bar
PHRASE = 8                     # bars in a phrase
DARK = ("minor", "dorian", "phrygian", "phrygian dominant")
HARD_WAYS = ("hammer", "line", "glide", "call", "power", "toll", "odd")

Note = tuple                   # (at, length, step, loud): sixteenths, sixteenths, a step of the scale, 0 to 1


def stream(fam: house.Family, take: int, what: str) -> random.Random:
    """A generator of the House composer's own for one thing it decides: the same family, take and name always draw the same."""
    return random.Random("house/%s/%d/%d" % (what, fam.seed, take))


def strong(at: int, length: int) -> bool:
    """Whether a note must be a note of its chord: one on a beat, or one longer than an eighth."""
    return at % 4 == 0 or length > 2


class Loop:
    """A family's chord loop as a composer reads it: the chord under any bar of a section (every section starts at the top
    of the loop), its notes as steps of the scale, and a step's pitch."""

    def __init__(self, fam: house.Family):
        self.fam = fam
        self.changes = house.Changes(fam)
        self.scale = self.changes.scale
        self.slot, self.turn = self.changes.slot, self.changes.turn
        self.mode = fam.mode

    def chord(self, bar: int) -> tuple[int, str]:
        return self.changes.chord(bar)

    def chords(self, bar: int, bars: int) -> list[tuple[int, str]]:
        return [self.chord(bar + count) for count in range(bars)]

    def tones(self, chord: tuple[int, str]) -> frozenset[int]:
        """A chord's notes as steps of the scale from 0 to 6."""
        root, colour = chord
        return frozenset((root + step) % 7 for step in house.COLOURS[colour])

    def on(self, chord: tuple[int, str], step: int) -> bool:
        return step % 7 in self.tones(chord)

    def pitch(self, step: int) -> int:
        """A step's MIDI note: step 0 is the key note at or above middle C."""
        return self.changes.pitch(step)

    def nearest(self, midi: float) -> int:
        """The step whose pitch is nearest a MIDI note."""
        return min(range(-21, 29), key=lambda step: (abs(self.pitch(step) - midi), step))

    def root_near(self, chord: tuple[int, str], step: int) -> int:
        """A chord's root in the octave nearest a step."""
        return min((chord[0] + 7 * octave for octave in range(-4, 5)), key=lambda each: (abs(each - step), each))

    def root_between(self, chord: tuple[int, str], low: int, high: int) -> int:
        """A chord's root in the octave whose pitch lies from `low` to `high` (MIDI; twelve semitones apart or more)."""
        return next(each for each in (chord[0] + 7 * octave for octave in range(-4, 5)) if low <= self.pitch(each) <= high)


# ---------------------------------------------------------------------------------------------------------------------
# Rhythms
# ---------------------------------------------------------------------------------------------------------------------
# A sung hook's call: a bar of (sixteenth, how long), each with a note off the beat held over the next beat.
CALLS = (
    ((0, 3), (3, 3), (6, 2), (8, 4), (12, 4)),
    ((0, 2), (2, 2), (4, 2), (6, 4), (10, 2), (12, 4)),
    ((0, 3), (3, 3), (6, 4), (10, 2), (12, 2), (14, 2)),
    ((2, 4), (6, 2), (8, 2), (10, 6)),
    ((0, 4), (4, 2), (6, 6), (12, 2), (14, 2)),
    ((0, 2), (3, 3), (6, 2), (8, 6), (14, 2)),
    ((0, 6), (6, 2), (8, 2), (10, 6)),
    ((3, 3), (6, 2), (8, 4), (12, 2), (14, 2)),
    ((0, 3), (3, 1), (4, 2), (6, 4), (10, 2), (12, 4)),
    ((0, 2), (2, 4), (6, 2), (8, 2), (10, 6)),
)
# ...and its landing: a bar that comes to a long note, with an eighth's breath before the hook comes round.
LANDS = (
    ((0, 3), (3, 3), (6, 8)),
    ((0, 4), (4, 4), (8, 6)),
    ((0, 2), (2, 2), (4, 10)),
    ((0, 6), (6, 2), (8, 6)),
    ((2, 2), (4, 4), (8, 6)),
    ((0, 3), (3, 5), (8, 6)),
    ((0, 8), (8, 2), (10, 4)),
    ((0, 2), (2, 2), (4, 4), (8, 6)),
)
# A riff's bar: the cell runs over these strokes again and again (three-three-two and its kin).
RIFF_BARS = (
    ((0, 2), (3, 2), (6, 2), (8, 2), (11, 2), (14, 2)),
    ((0, 1), (2, 1), (3, 2), (6, 2), (8, 1), (10, 1), (11, 2), (14, 2)),
    ((0, 2), (3, 3), (6, 2), (10, 2), (12, 2), (14, 2)),
    ((0, 3), (3, 3), (6, 3), (9, 3), (12, 2), (14, 2)),
    ((2, 2), (5, 1), (6, 2), (10, 2), (13, 1), (14, 2)),
    ((0, 2), (2, 1), (3, 2), (6, 2), (8, 2), (10, 1), (11, 2), (14, 2)),
    ((0, 1), (3, 1), (6, 1), (8, 1), (11, 1), (14, 1)),
)
# A riff's last bar ends on a held note of the chord instead of its last strokes.
RIFF_ENDS = (((0, 2), (3, 2), (6, 8)), ((0, 2), (3, 3), (6, 2), (8, 6)), ((0, 1), (2, 1), (3, 3), (6, 8)))


def bar_of(text: str, at: int = 0) -> tuple:
    """A bar written as the old writer's tables write it ("x" a stroke, "-" it held, "." air), as (sixteenth, how long)."""
    out = []
    for index, mark in enumerate(text):
        if mark == "x":
            length = 1
            while index + length < len(text) and text[index + length] == "-":
                length += 1
            out.append((at + index, length))
    return tuple(out)


def hard_rhythm(rng: random.Random, way: str) -> tuple:
    """Two bars of a hard song's riff in its way, drawn from the old writer's tables (their rhythms; the steps are found
    here)."""
    if way == "hammer":
        first, second = rng.sample(house.HAMMERS + house.HAMMERS_LATER, 2)
        return bar_of(first) + bar_of(rng.choice((first, second)), 16)
    if way == "line":
        while True:
            on = [True] + [rng.random() < 0.72 for _ in range(15)]
            if 10 <= sum(on) <= 13 and not any(not on[k] and not on[k + 1] and not on[k + 2] for k in range(14)):
                break
        bar = tuple((at, 1) for at in range(16) if on[at])
        return bar + tuple((at + 16, length) for at, length in bar)
    if way == "glide":
        return tuple(rng.choice(house.GLIDES))
    if way == "call":
        low, (text, _) = rng.choice(house.CALLS), rng.choice(house.ANSWERS)
        return bar_of(low) + bar_of(text, 16)
    if way == "power":
        return tuple((at, length) for at, length, _ in rng.choice(house.POWERS))
    if way == "toll":
        return tuple((at, length) for at, length, _ in rng.choice(house.TOLLS))
    if way == "odd":
        cell = rng.choice(house.ODDS)
        return tuple((at, 1) for at in range(30) if cell[at % len(cell)] == "x")
    raise ValueError("No hard way of making a riff called %r" % way)


def within_bars(rhythm, bars: int = 2) -> tuple:
    """A rhythm with no note held over a bar line: a note that would be is cut at it (a change of chord may be there)."""
    out = []
    for at, length in rhythm:
        end = min(at + length, (at // BAR + 1) * BAR, bars * BAR)
        if end > at:
            out.append((at, end - at))
    return tuple(out)


# ---------------------------------------------------------------------------------------------------------------------
# The rule
# ---------------------------------------------------------------------------------------------------------------------
def awkward(loop: Loop, a: int, b: int) -> bool:
    """Whether two steps next to one another make an interval a line does not sing: a tritone, an augmented second, a
    seventh, or anything wider than an octave."""
    span = abs(loop.pitch(b) - loop.pitch(a))
    return span == 6 or span in (10, 11) or span > 12 or (abs(b - a) == 1 and span == 3)


def faults(line: list, chords: list, loop: Loop, span: int = 9, repeats: int = 8) -> list[str]:
    """What a line does against the rule (see the module's account), each fault in words; nothing where it is sound.
    `chords` is the chord of each bar of the line."""
    out = []
    if not line:
        return ["no notes"]
    steps = [note[2] for note in line]
    ons = [loop.on(chords[min(note[0] // BAR, len(chords) - 1)], note[2]) for note in line]
    for index, (at, length, step, _) in enumerate(line):
        if at // BAR != (at + length - 1) // BAR and chords[min(at // BAR, len(chords) - 1)] != chords[min((at + length - 1) // BAR, len(chords) - 1)]:
            out.append("a note held over a change of chord at %d" % at)
        if not ons[index]:
            if strong(at, length):
                out.append("a note on a beat or longer than an eighth off its chord at %d" % at)
            elif not figure(line, ons, index):
                out.append("a note off its chord that neither passes nor turns at %d" % at)
        if index:
            before = line[index - 1]
            if at - (before[0] + before[1]) < 4 and awkward(loop, before[2], step):
                out.append("an awkward interval at %d" % at)
        if index >= repeats and len(set(steps[index - repeats:index + 1])) == 1:
            out.append("the same note %d times running at %d" % (repeats + 1, at))
    if max(steps) - min(steps) > span:
        out.append("%d steps from its lowest note to its highest" % (max(steps) - min(steps)))
    return out


def figure(line: list, ons: list[bool], index: int) -> bool:
    """Whether a note off its chord passes or turns: no longer than an eighth, joined to the notes either side of it (a
    sixteenth's gap at the most), reached by step; and either left by step the same way (a run of such notes going one way
    between notes of the chord) or straight back to the note of the chord it came from."""
    at, length, step, _ = line[index]
    if length > 2 or index == 0 or index + 1 >= len(line):
        return False
    before, after = line[index - 1], line[index + 1]
    if at - (before[0] + before[1]) > 1 or after[0] - (at + length) > 1:
        return False
    into, out_of = step - before[2], after[2] - step
    if abs(into) != 1 or abs(out_of) != 1:
        return False
    if out_of == -into:
        return ons[index - 1] and ons[index + 1]
    back = index - 1
    while back > 0 and not ons[back]:
        if line[back][2] - line[back - 1][2] != into:
            return False
        back -= 1
    ahead = index + 1
    while ahead < len(line) - 1 and not ons[ahead]:
        if line[ahead + 1][2] - line[ahead][2] != into:
            return False
        ahead += 1
    return ons[back] and ons[ahead]


# ---------------------------------------------------------------------------------------------------------------------
# Finding steps for a rhythm
# ---------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Manner:
    """How a hook moves: what each size of move costs (a move not named is not taken), how many times a note may be said
    running, how many leaps (a fourth or more) it may have, how wide it may lie, and how closely it follows its shape."""
    name: str
    moves: dict
    repeats: int
    leaps: int
    span: int
    pull: float


SUNG = Manner("sung", {0: 0.9, 1: 0.0, 2: 0.35, 3: 0.9, 4: 1.1, 5: 1.7, 7: 1.5}, repeats=2, leaps=1, span=8, pull=0.55)
HAMMERED = Manner("hammered", {0: 0.0, 1: 0.5, 2: 0.9, 3: 1.4, 4: 1.0, 7: 0.7}, repeats=8, leaps=2, span=8, pull=0.9)
SLID = Manner("slid", {0: 1.5, 1: 0.2, 2: 0.0, 3: 0.4, 4: 0.6, 7: 1.4}, repeats=1, leaps=1, span=8, pull=0.8)
MANNERS = {"sung": SUNG, "hammer": HAMMERED, "line": HAMMERED, "odd": HAMMERED, "power": HAMMERED, "call": HAMMERED, "toll": SLID,
           "glide": SLID}
# The shape a sung hook follows, as steps over its middle along its length (0 to 1): one high point, placed differently.
import math                                                       # noqa: E402  (for the shapes below)

SHAPES = {
    "arch": lambda u: 3.2 * math.sin(math.pi * min(u * 1.25, 1.0)) - 1.0,
    "climb": lambda u: -2.0 + 4.5 * min(u * 1.6, 1.0) - 2.0 * max(u - 0.7, 0.0) / 0.3,
    "fall": lambda u: 2.5 - 4.0 * u,
    "wave": lambda u: 2.0 * math.sin(2.0 * math.pi * u + 0.4),
}


def walk(rng: random.Random, rhythm, chords: list, loop: Loop, low: int, high: int, target, manner: Manner,
         before: tuple = (), last=None, tries: int = 240) -> list[list[int]]:
    """Steps for a rhythm that keep the rule, each chosen in turn among those the rule allows after the notes before it,
    the cheaper (by `manner`, and by how far from `target(index)` it lies) the likelier. `before` is steps already written
    for the rhythm's first notes; `last` a test the last step must pass. Every different line that came out of `tries`."""
    found: dict[tuple, None] = {}
    count = len(rhythm)
    for _ in range(tries):
        steps = list(before)
        leaps = sum(1 for a, b in zip(steps, steps[1:]) if abs(b - a) >= 3)
        ok = True
        for index in range(len(steps), count):
            at, length = rhythm[index]
            chord = chords[min(at // BAR, len(chords) - 1)]
            must = strong(at, length) or index == count - 1 or index == 0
            prev = steps[-1] if steps else None
            joined = prev is not None and at - (rhythm[index - 1][0] + rhythm[index - 1][1]) <= 1
            ahead = index + 1 < count and rhythm[index + 1][0] - (at + length) <= 1
            # A note off the chord before this one is resolved here: on by the same step, or straight back.
            owed = None
            if steps and not loop.on(chords[min(rhythm[index - 1][0] // BAR, len(chords) - 1)], prev):
                into = prev - steps[-2]
                owed = (prev + into, prev - into)
            run = 1
            while run < len(steps) and steps[-1 - run] == prev:
                run += 1
            leapt = len(steps) >= 2 and abs(steps[-1] - steps[-2]) >= 4 and joined
            options = []
            for step in range(low, high + 1):
                on = loop.on(chord, step)
                if must and not on:
                    continue
                if owed is not None and step not in owed:
                    continue
                if not on and (length > 2 or not joined or not ahead or prev is None or abs(step - prev) != 1):
                    continue
                cost = manner.pull * abs(step - target(index))
                if prev is not None:
                    move = abs(step - prev)
                    if move not in manner.moves:
                        continue
                    if move >= 3 and (leaps >= manner.leaps or not on):
                        continue
                    if move == 0 and run >= manner.repeats:
                        continue
                    if at - (rhythm[index - 1][0] + rhythm[index - 1][1]) < 4 and awkward(loop, prev, step):
                        continue
                    if leapt and (step - prev) * (steps[-1] - steps[-2]) >= 0 and move != 0:
                        continue                                  # a leap of a fifth or more is left the other way
                    cost += manner.moves[move]
                whole = steps + [step]
                if max(whole) - min(whole) > manner.span:
                    continue
                options.append((cost + rng.random() * 0.9, step))
            if not options:
                ok = False
                break
            options.sort()
            pick = options[0][1] if len(options) == 1 or rng.random() < 0.62 else options[min(1 + int(rng.random() * 2), len(options) - 1)][1]
            if steps and abs(pick - steps[-1]) >= 3:
                leaps += 1
            steps.append(pick)
        if ok and (last is None or last(steps[-1])):
            found[tuple(steps)] = None
    return [list(each) for each in found]


def catchy(line: list, loop: Loop, chords: list, manner: Manner, centre: int | None = None) -> float:
    """How far a hook is from one that stays in the head, 0 the nearest (counted on paper, for choosing among a take's
    own tries and for nothing else): three to six pitches, one leap that is its own, one high point that is not its first
    note, mostly steps and skips, its second bar beginning as its first did, and a landing on a long root, third or fifth."""
    steps = [note[2] for note in line]
    moves = [b - a for a, b in zip(steps, steps[1:])]
    pitches = len(set(steps))
    hammered = manner is HAMMERED
    cost = 0.45 * max(pitches - 6, 0) + 0.8 * max(3 - pitches, 0) + 0.2 * abs(pitches - (3 if hammered else 5))
    leaps = sum(1 for move in moves if abs(move) >= 3)
    cost += 0.0 if leaps == 1 else 0.5 if leaps == 0 else 0.3 * (leaps - 1)
    top = max(steps)
    cost += 0.35 * (steps.count(top) - 1) + (0.4 if steps[0] == top and not hammered else 0.0)
    if not hammered:
        stepwise = sum(1 for move in moves if abs(move) <= 2) / max(len(moves), 1)
        cost += 2.0 * max(0.6 - stepwise, 0.0)
        again = sum(1 for move in moves if move == 0) / max(len(moves), 1)
        cost += 2.0 * max(again - 0.2, 0.0)
        # (A tune that keeps coming back to one note is a riff, not a tune: no note more than two in five of the hook.)
        for first_bar in range(0, max(note[0] for note in line) // BAR + 1, 2):
            pair = [note[2] for note in line if first_bar * BAR <= note[0] < (first_bar + 2) * BAR]
            if pair:
                most = max(pair.count(each) for each in set(pair)) / len(pair)
                cost += 3.0 * max(most - 0.34, 0.0)
    if centre is not None:
        # (A hook lies where it was meant to: its middle within a third of the centre asked for.)
        middle = sum(step * note[1] for step, note in zip(steps, line)) / sum(note[1] for note in line)
        cost += 0.3 * max(abs(middle - centre) - 2.0, 0.0)
    first = [note for note in line if note[0] < BAR]
    second = [note for note in line if BAR <= note[0] < 2 * BAR]
    if first and second and not hammered:
        # (A landing a sixth under its call is two tunes: the second bar lies near the first.)
        apart = abs(sum(note[2] for note in second) / len(second) - sum(note[2] for note in first) / len(first))
        cost += 0.35 * max(apart - 2.5, 0.0)
    if len(first) >= 3 and len(second) >= 3:
        echo = [b[2] - a[2] for a, b in zip(first, first[1:3])] == [b[2] - a[2] for a, b in zip(second, second[1:3])]
        cost -= 0.35 if echo else 0.0
    end = line[-1]
    chord = chords[min(end[0] // BAR, len(chords) - 1)]
    rest = (end[2] - chord[0]) % 7
    cost += 0.0 if rest in (0, 2, 4) else 0.4
    cost += 0.0 if end[1] >= 4 or hammered else 0.3
    return cost


# ---------------------------------------------------------------------------------------------------------------------
# The hook
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Hook:
    """A take's hook and what is made of it (see the module's account)."""
    kind: str                        # "sung", "riff", or a hard song's way (HARD_WAYS)
    bars: int                        # 2 or 4
    way: str                         # how a statement is said over other chords: "held", "sequence", "spelt" (a riff's cell), "root" (a hard riff)
    centre: int                      # the step its middle is near
    statement: list                  # A, over the loop's first bars
    answer: list                     # B, over the phrase's last statement's bars
    development: list                # V
    cell: tuple = ()                 # a riff's cell (chord notes counted from the root: 0, 1, 2, 3 ...)
    rhythm: tuple = ()
    first: list = field(default_factory=list)       # the eight bars of the first half of a song
    second: list = field(default_factory=list)      # ... and of its second half
    reached: bool = False                           # its development made again to reach its high point (`_reaching`)

    @property
    def low(self) -> int:
        return min(note[2] for note in self.first + self.second)

    @property
    def high(self) -> int:
        return max(note[2] for note in self.first + self.second)

    def phrase(self, half: str) -> list:
        return self.first if half == "first" else self.second


def kind_of(fam: house.Family, palette: dict, rng: random.Random) -> str:
    """How a take's hook is made: a hard song's riff in its family's way; a calm song's sung; any other sung or a riff, as
    the take draws."""
    if palette.get("low") and fam.role not in house.CALM_ROLES:
        return fam.hook or "hammer"
    if fam.role in house.CALM_ROLES:
        return "sung"
    return rng.choice(("sung", "riff", "sung"))


def centre_of(fam: house.Family, palette: dict, loop: Loop, kind: str) -> int:
    """The step a hook's middle lies near: A4 for a song's tune (the warm middle, with room under it for the chords); C4
    for a hard song's riff (low, its middle under E4, with room under it for a root and a fifth from G2); D4 for an
    after-hours song's tune (sung low, with room under it for its open chords)."""
    if palette.get("low"):
        return loop.nearest(62.0 if fam.role in house.CALM_ROLES else 60.0)
    return loop.nearest(69.0)


def write_hook(fam: house.Family, take: int, palette: dict, unlike: tuple = ()) -> Hook:
    """A take's hook, its answer and its development, and the two eight-bar phrases made of them. `unlike` are hooks of
    the family's earlier takes: a take's statement is never one of theirs."""
    loop = Loop(fam)
    rng = stream(fam, take, "hook")
    kind = kind_of(fam, palette, rng)
    centre = centre_of(fam, palette, loop, kind)
    if kind == "riff":
        made = _riff(rng, loop, centre, unlike)
    elif kind == "sung":
        made = _sung(rng, loop, centre, unlike)
    else:
        made = _hard(rng, loop, centre, kind, unlike)
    return _phrased(made, loop, "%s/%d" % (fam.name, take))


def made_of(fam: house.Family, take: int, statement: list, kind: str, way: str, centre: int) -> Hook:
    """A take's hook made of a statement written already (an old song's own hook, put right by the rule: studio.rework),
    two bars over the loop's first: its answer, its development and its two phrases made of it as `write_hook` makes them
    of a statement of its own (a sung hook's or a riff's answer and development as a sung hook's, `kind` and `way` saying
    how it is played and said over other chords; a hard song's as a hard riff's), and held to the rule the same way."""
    loop = Loop(fam)
    rhythm = tuple((at, length) for at, length, _, _ in statement)
    made = Hook(kind, 2, way, centre, accents(statement), [], [], rhythm=rhythm)
    if kind in HARD_WAYS:
        made.answer, made.development = _hard_answers(made, loop, MANNERS[kind])
    else:
        rng = stream(fam, take, "hook")
        made.answer = _answer_sung(rng, made, loop)
        made.development = _develop_sung(rng, made, loop)
    return _phrased(made, loop, "%s/%d" % (fam.name, take))


def _phrased(made: Hook, loop: Loop, name: str) -> Hook:
    """A hook with its two phrases (`phrases`), every statement of them held to the rule: an error where one breaks it."""
    made.first, made.second = phrases(made, loop)
    for half in (made.first, made.second):
        for start in range(0, PHRASE, made.bars):
            said = [note for note in half if start * BAR <= note[0] < (start + made.bars) * BAR]
            moved = [(note[0] - start * BAR,) + tuple(note[1:]) for note in said]
            wrong = faults(moved, loop.chords(start, made.bars), loop, span=MANNERS.get(made.kind, SUNG).span + 2,
                           repeats=MANNERS.get(made.kind, SUNG).repeats + (1 if made.kind != "sung" else 0))
            if wrong:
                raise ValueError("%s: the hook's statement over bars %d-%d breaks the rule: %s" % (name, start, start + made.bars - 1, "; ".join(wrong[:3])))
    return made


def _sung(rng: random.Random, loop: Loop, centre: int, unlike: tuple) -> Hook:
    """A sung hook: a call and a landing (two bars), or over a loop that changes chord every bar, in some takes, four bars
    (the call, its landing, the call again and a landing); the most catchy of what comes out."""
    four = loop.slot == 1 and rng.random() < 0.35
    bars = 4 if four else 2
    chords = loop.chords(0, bars)
    low, high = centre - 5, centre + 5
    tried: list[tuple[float, list, tuple]] = []
    calls = list(CALLS)
    rng.shuffle(calls)
    for call in calls[:4]:
        for land in [echo(call)] + rng.sample(LANDS, 2):
            rhythm = call + tuple((at + BAR, length) for at, length in land)
            if four:
                rhythm = rhythm + tuple((at + 2 * BAR, length) for at, length in call) + tuple((at + 3 * BAR, length) for at, length in rng.choice(LANDS))
            shape = SHAPES[rng.choice(sorted(SHAPES))]
            target = lambda index, shape=shape, rhythm=rhythm: centre + shape(rhythm[index][0] / (bars * BAR))       # noqa: E731
            for steps in walk(rng, rhythm, chords, loop, low, high, target, SUNG, tries=60):
                line = [(at, length, step, 0.8) for (at, length), step in zip(rhythm, steps)]
                if faults(line, chords, loop, span=SUNG.span, repeats=SUNG.repeats) or any(same(line, each.statement) for each in unlike):
                    continue
                tried.append((catchy(line, loop, chords, SUNG, centre) + rng.random() * 0.25, line, rhythm))
    if not tried:
        raise ValueError("No sung hook came out over %s" % (chords,))
    tried.sort(key=lambda each: each[0])
    # The most catchy, unless its development cannot reach its high point (`_develop_sung`): then the next that can.
    first = None
    for _, line, rhythm in tried:
        line = accents(line)
        way = rng.choice(("held", "sequence"))
        hook = Hook("sung", bars, way, centre, line, [], [], rhythm=rhythm)
        hook.answer = _answer_sung(rng, hook, loop)
        hook.development = _develop_sung(rng, hook, loop)
        if max(note[2] for note in hook.development) >= max(note[2] for note in hook.statement):
            hook.reached = hook.reached or first is not None
            return hook
        first = first or hook
    return first


def echo(call: tuple) -> tuple:
    """A landing that answers a call in its own rhythm: the call's notes up to the bar's half, and the last of them held to
    an eighth before the bar's end."""
    kept = [list(each) for each in call if each[0] < BAR // 2]
    if not kept:
        return LANDS[0]
    kept[-1][1] = BAR - 2 - kept[-1][0]
    return tuple(tuple(each) for each in kept)


def same(a: list, b: list) -> bool:
    return [(note[0], note[1], note[2]) for note in a] == [(note[0], note[1], note[2]) for note in b]


def accents(line: list) -> list:
    """How hard each note of a hook is: a note on the beat leaned on, one off the beat held over the next leaned on more
    (the syncopation is the hook), a note in passing lighter, the high point the hardest."""
    top = max(note[2] for note in line)
    out = []
    for at, length, step, _ in line:
        loud = 0.78
        if at % 4 == 0:
            loud += 0.06
        if at % 4 and (at % 4) + length > 4:
            loud += 0.1                                           # held over the beat: the syncopation
        if length <= 1:
            loud -= 0.08
        if step == top:
            loud += 0.06
        out.append((at, length, step, round(min(loud, 1.0), 3)))
    return out


def _half(hook: Hook) -> int:
    return hook.bars * BAR // 2


def _answer_sung(rng: random.Random, hook: Hook, loop: Loop) -> list:
    """The answer: the hook's first half over the bars the answer is said on, and a second half that comes down to a long
    note on the root of its chord (or its third or fifth, where the root cannot be reached by the rule). Where no such line
    comes out, the hook over those bars with its last note moved to the nearest of those and held."""
    bars = hook.bars
    at_bar = PHRASE - bars
    chords = loop.chords(at_bar, bars)
    said = fit(hook, hook.statement, loop, at_bar)
    first = [note for note in said if note[0] < _half(hook)]
    rhythm = tuple((note[0], note[1]) for note in first) + tuple((at, length) for at, length in hook.rhythm if at >= _half(hook))
    # The last note is long: it is home.
    end_at, end_length = rhythm[-1]
    rhythm = rhythm[:-1] + ((end_at, max(end_length, bars * BAR - 2 - end_at)),)
    last_chord = chords[-1]
    roomy = Manner("answer", SUNG.moves, SUNG.repeats, SUNG.leaps + 1, SUNG.span + 2, SUNG.pull)
    for wanted in ((0,), (0, 2), (0, 2, 4)):
        lines = walk(rng, rhythm, chords, loop, hook.centre - 7, hook.centre + 5, lambda index: hook.centre - 1.5 * index / len(rhythm), roomy,
                     before=tuple(note[2] for note in first), last=lambda step, wanted=wanted: (step - last_chord[0]) % 7 in wanted, tries=200)
        good = [steps for steps in lines if not faults([(at, length, step, 0.8) for (at, length), step in zip(rhythm, steps)], chords, loop,
                                                      span=SUNG.span + 2, repeats=SUNG.repeats)]
        if good:
            good.sort(key=lambda steps: (abs(steps[-1] - steps[len(first) - 1]) > 4, steps[-1] > hook.centre, rng.random()))
            return accents([(at, length, step, 0.8) for (at, length), step in zip(rhythm, good[0])])
    # The plain answer: the hook itself over those bars, its last note set on the nearest root, third or fifth and held.
    at, length, step, loud = said[-1]
    for target in sorted((each for each in range(step - 4, step + 5) if (each - last_chord[0]) % 7 in (0, 2, 4)),
                         key=lambda each: ((each - last_chord[0]) % 7 != 0, abs(each - step))):
        line = said[:-1] + [(at, max(length, bars * BAR - 2 - at), target, loud)]
        if not faults(line, chords, loop, span=SUNG.span + 2, repeats=SUNG.repeats):
            return accents(line)
    return said


def _develop_sung(rng: random.Random, hook: Hook, loop: Loop) -> list:
    """The development: the hook's call, and then the call again a third higher (or a fourth, or a step), its last note
    held: a sequence that climbs to a high point over the hook's own (`_climbing`). It never stays under the hook's high
    point: where what climbs would (the call, said over the bars the development is said on, lies lower than the hook's
    own), it is made again to reach it (`_reaching`)."""
    made = _climbing(rng, hook, loop)
    top = max(note[2] for note in hook.statement)
    if max(note[2] for note in made) >= top:
        return made
    reached = _reaching(hook, loop, top)
    if reached is None:
        return made
    hook.reached = True
    return reached


def _reaching(hook: Hook, loop: Loop, top: int) -> list | None:
    """A development that reaches the hook's high point (`top`, a step of the scale), where the one that climbs does not
    (2026-12-10: Hammerfall II's stood two steps under it, its call lying low over the chords of the development's bars):
    the call again a third higher (or a fourth, a step, a fifth), its high point the hook's own; else the hook's first
    half kept and its second, the landing, lifted a third (a fourth, a step, a fifth), its last note held. The line is put
    right as a whole, or else with the half it keeps left as it was said and only what is lifted put right. The high
    point is in what is lifted, and the line keeps the rule. None where neither does."""
    bars = hook.bars
    at_bar = PHRASE - 2 * bars if bars == 2 else 0
    chords = loop.chords(at_bar, bars)
    said = fit(hook, hook.statement, loop, at_bar)
    lifted_bar = bars - 1
    call = [note for note in said if (lifted_bar - 1) * BAR <= note[0] < lifted_bar * BAR]
    kept = [note for note in said if note[0] < lifted_bar * BAR]
    landing = [note for note in said if note[0] >= lifted_bar * BAR]
    span = SUNG.span + 2
    for second, later in ((call, BAR), (landing, 0)):
        if not second:
            continue
        for lift in (2, 3, 1, 4):
            again = [(at + later, length, step + lift, loud) for at, length, step, loud in second]
            at, length, step, loud = again[-1]
            again[-1] = (at, max(length, (lifted_bar + 1) * BAR - 2 - at), step, loud)
            whole = mend(kept + again, chords, loop)
            lifted = mend(again, chords, loop)
            for made in (whole, kept + lifted if lifted is not None else None):
                if made is None or faults(made, chords, loop, span=span, repeats=SUNG.repeats):
                    continue
                if max(note[2] for note in made) >= top and max(note[2] for note in made[len(kept):]) == max(note[2] for note in made):
                    return accents(made)
    return None


def _climbing(rng: random.Random, hook: Hook, loop: Loop) -> list:
    """The development as it climbs (see `_develop_sung`). A four-bar hook's second call is the one lifted."""
    bars = hook.bars
    at_bar = PHRASE - 2 * bars if bars == 2 else 0
    chords = loop.chords(at_bar, bars)
    said = fit(hook, hook.statement, loop, at_bar)
    top = max(note[2] for note in hook.statement)
    lifted_bar = bars - 1
    call = [note for note in said if (lifted_bar - 1) * BAR <= note[0] < lifted_bar * BAR]
    kept = [note for note in said if note[0] < lifted_bar * BAR]
    span = SUNG.span + 2
    for lift in (2, 3, 1, 4):
        again = [(at + BAR, length, step + lift, loud) for at, length, step, loud in call]
        at, length, step, loud = again[-1]
        again[-1] = (at, max(length, (lifted_bar + 1) * BAR - 2 - at), step, loud)
        made = mend(kept + again, chords, loop)
        if made is None or faults(made, chords, loop, span=span, repeats=SUNG.repeats):
            continue
        if max(note[2] for note in made) > top and max(note[2] for note in made[len(kept):]) == max(note[2] for note in made):
            return accents(made)
    # Where no lift comes out under the rule, the second call is found with its rhythm, as near as can be a third over the first.
    rhythm = tuple((note[0], note[1]) for note in kept) + tuple((at + BAR, length) for at, length, _, _ in call)
    goal = [note[2] for note in kept] + [note[2] + 2 for note in call]
    roomy = Manner("development", SUNG.moves, SUNG.repeats, SUNG.leaps + 1, SUNG.span + 2, SUNG.pull)
    lines = walk(rng, rhythm, chords, loop, min(goal) - 3, max(goal) + 3, lambda index: goal[index], roomy, before=tuple(note[2] for note in kept), tries=240)
    good = [steps for steps in lines if not faults([(at, length, step, 0.8) for (at, length), step in zip(rhythm, steps)], chords, loop, span=span, repeats=SUNG.repeats)]
    if good:
        good.sort(key=lambda steps: (-max(steps), sum(abs(a - b) for a, b in zip(steps, goal)), rng.random()))
        return accents([(at, length, step, 0.8) for (at, length), step in zip(rhythm, good[0])])
    # The plainest development: the hook over those bars, its last note lifted to the next note of its chord and held.
    at, length, step, loud = said[-1]
    chord = chords[min(at // BAR, len(chords) - 1)]
    for target in [each for each in range(step + 1, step + 6) if loop.on(chord, each)]:
        line = said[:-1] + [(at, max(length, bars * BAR - 2 - at), target, loud)]
        if not faults(line, chords, loop, span=span, repeats=SUNG.repeats):
            return accents(line)
    return said


# A riff's cells: notes of the chord counted from its root (0 the root, 1 its third, 2 its fifth, 3 the octave, 4 the
# tenth), three or four of them, no note twice running, reaching at least a fifth, beginning and ending on others.
def _cells(rng: random.Random) -> list[tuple[int, ...]]:
    out = []
    for size in (3, 4):
        for _ in range(60):
            cell = tuple(rng.randrange(5) for _ in range(size))
            if len(set(cell)) >= 3 and max(cell) - min(cell) >= 2 and all(a != b for a, b in zip(cell, cell[1:])) and cell[0] != cell[-1] \
                    and max(cell) - min(cell) <= 3:
                out.append(cell)
    return sorted(set(out))


def chord_steps(loop: Loop, chord: tuple[int, str], around: int) -> list[int]:
    """A chord's notes as steps, from a fourth under `around` to an octave and a fourth over it, lowest first."""
    return [step for step in range(around - 4, around + 11) if loop.on(chord, step)]


def spell(loop: Loop, cell: tuple, rhythm, chords: list, base: int) -> list:
    """A riff's cell said over its rhythm on each bar's chord, counted up from the chord's note nearest `base`."""
    out = []
    for index, (at, length) in enumerate(rhythm):
        chord = chords[min(at // BAR, len(chords) - 1)]
        notes = chord_steps(loop, chord, base - 2)
        start = min(range(len(notes)), key=lambda each: (abs(notes[each] - base), notes[each]))
        start = max(min(start, len(notes) - 1 - max(cell)), 0)
        out.append((at, length, notes[min(start + cell[index % len(cell)], len(notes) - 1)], 0.8))
    return out


def _riff(rng: random.Random, loop: Loop, centre: int, unlike: tuple) -> Hook:
    """A riff: a cell of the chord's notes said over a syncopated bar again and again for two bars, its last strokes a held
    note; the most catchy of a few cells and bars."""
    chords = loop.chords(0, 2)
    tried = []
    cells = _cells(rng)
    rng.shuffle(cells)
    bars = list(RIFF_BARS)
    rng.shuffle(bars)
    base = centre - 2
    for bar in bars:
        ending = rng.choice(RIFF_ENDS)
        rhythm = bar + tuple((at + BAR, length) for at, length in ending)
        for cell in cells[:12]:
            line = spell(loop, cell, rhythm, chords, base)
            if faults(line, chords, loop, span=HAMMERED.span + 1, repeats=2) or any(same(line, each.statement) for each in unlike):
                continue
            # (A cell that jumps from its root to its octave on a sixteenth is a spike, not a hook.)
            jumps = sum(1 for a, b in zip(cell, cell[1:] + cell[:1]) if abs(a - b) >= 3)
            cost = catchy(line, loop, chords, SUNG) + 0.2 * abs(len(cell) - 3) + 0.3 * jumps + rng.random() * 0.3
            tried.append((cost, line, rhythm, cell))
        if tried:
            break
    if not tried:
        raise ValueError("No riff came out over %s" % (chords,))
    tried.sort(key=lambda each: each[0])
    _, line, rhythm, cell = tried[0]
    hook = Hook("riff", 2, "spelt", centre, accents(line), [], [], cell=cell, rhythm=rhythm)
    # The answer: the cell turned round in its second bar, coming down to the root, held.
    answer_chords = loop.chords(PHRASE - 2, 2)
    first = spell(loop, cell, tuple(each for each in rhythm if each[0] < BAR), answer_chords, base)
    down = tuple(sorted(set(cell), reverse=True))
    ending = ((0, 2), (3, 2), (6, 8)) if len(down) >= 3 else ((0, 2), (3, 11))
    land = spell(loop, down + (0,), tuple((at + BAR, length) for at, length in ending), answer_chords, base)
    root = loop.root_near(answer_chords[1], land[-1][2])
    land[-1] = (land[-1][0], land[-1][1], root, 0.8)
    hook.answer = accents(first + land) if not faults(first + land, answer_chords, loop, span=9, repeats=2) else fit(hook, hook.statement, loop, PHRASE - 2)
    # The development: the cell begun a note of the chord higher, so that the riff climbs where it had turned.
    lifted = tuple(each + 1 for each in cell)
    develop_chords = loop.chords(PHRASE - 4, 2)
    made = spell(loop, lifted, rhythm, develop_chords, base)
    hook.development = accents(made) if not faults(made, develop_chords, loop, span=HAMMERED.span + 2, repeats=2) \
        else fit(hook, hook.statement, loop, PHRASE - 4)
    return hook


def _hard(rng: random.Random, loop: Loop, centre: int, way: str, unlike: tuple) -> Hook:
    """A hard song's riff in its family's way: its rhythm from the way's table, its steps found under the rule, staying
    near the root of each bar's chord (one note hammered, its turns a step, a fifth or an octave away); the most catchy."""
    chords = loop.chords(0, 2)
    manner = MANNERS[way]
    tried = []
    for _ in range(14):
        rhythm = within_bars(hard_rhythm(rng, way))
        if len(rhythm) < 3:
            continue
        # The riff stands on each bar's root between E flat 3 and D4: low, as a hard song's riff is, its middle under E4.
        roots = [loop.root_between(chords[min(at // BAR, 1)], 51, 62) for at, _ in rhythm]
        pedal = rng.choice((0, 0, 0, 4)) if way != "glide" else 0
        # (The note hammered, the root or its fifth, is the one between E flat 3 and D4.)
        roots = [loop.root_between(chords[min(at // BAR, 1)], 51 - (loop.pitch(chords[min(at // BAR, 1)][0] + pedal) - loop.pitch(chords[min(at // BAR, 1)][0])),
                                   62 - (loop.pitch(chords[min(at // BAR, 1)][0] + pedal) - loop.pitch(chords[min(at // BAR, 1)][0]))) for at, _ in rhythm]
        target = lambda index, roots=roots, pedal=pedal: roots[index] + pedal       # noqa: E731
        for steps in walk(rng, rhythm, chords, loop, centre - 6, centre + 6, target, manner, tries=40):
            line = [(at, length, step, 0.8) for (at, length), step in zip(rhythm, steps)]
            if faults(line, chords, loop, span=manner.span, repeats=manner.repeats) or any(same(line, each.statement) for each in unlike):
                continue
            counted = sorted((steps.count(each) for each in set(steps)), reverse=True)
            # One note hammered (more of the riff on it than on all the others) and at least two others to turn to; and the
            # riff low, its middle under E4 (a hard song's riff stands low down).
            middle = sum(loop.pitch(step) * length for step, (_, length) in zip(steps, rhythm)) / sum(length for _, length in rhythm)
            cost = catchy(line, loop, chords, manner) + (0.0 if way not in ("hammer", "line") or counted[0] * 2 > len(steps) else 0.8) \
                + (0.0 if len(counted) >= 3 else 0.6) + 0.5 * max(middle - 61.0, 0.0) + rng.random() * 0.3
            tried.append((cost, line, rhythm))
    if not tried:
        raise ValueError("No %s riff came out over %s" % (way, chords))
    tried.sort(key=lambda each: each[0])
    _, line, rhythm = tried[0]
    hook = Hook(way, 2, "root", centre, accents(line), [], [], rhythm=rhythm)
    hook.answer, hook.development = _hard_answers(hook, loop, manner)
    return hook


def _hard_answers(hook: Hook, loop: Loop, manner: Manner) -> tuple[list, list]:
    """A hard song's riff's answer and development (`_hard`)."""
    # The answer: its first bar over the answer's bars, and the second with its last half bar left out, the breath before
    # the riff comes round, its last stroke on the root.
    answer_chords = loop.chords(PHRASE - 2, 2)
    said = fit(hook, hook.statement, loop, PHRASE - 2)
    kept = [note for note in said if note[0] < BAR + BAR // 2]
    if kept and kept[-1][0] >= BAR:
        at, length, step, loud = kept[-1]
        kept[-1] = (at, min(length, BAR + BAR // 2 - at), loop.root_near(answer_chords[min(at // BAR, 1)], step), loud)
    answer = kept if not faults(kept, answer_chords, loop, span=manner.span + 2, repeats=manner.repeats + 1) else said
    # The development: the second bar a fourth (or a third) higher, steps over the roots there.
    develop_chords = loop.chords(PHRASE - 4, 2)
    said = fit(hook, hook.statement, loop, PHRASE - 4)
    for lift in (3, 2, 4):
        moved = [note if note[0] < BAR else (note[0], note[1], note[2] + lift, note[3]) for note in said]
        fixed = mend(moved, develop_chords, loop)
        if fixed is not None and not faults(fixed, develop_chords, loop, span=manner.span + 2, repeats=manner.repeats + 1):
            return answer, fixed
    return answer, said


# ---------------------------------------------------------------------------------------------------------------------
# A statement over other chords, and the phrases
# ---------------------------------------------------------------------------------------------------------------------
def mend(line: list, chords: list, loop: Loop) -> list | None:
    """A line put right note by note for `chords`: a note that must be on its chord and is not moved to the nearest note of
    the chord (the way the line was going where two are as near); a note off the chord that no longer passes or turns made
    a note of the chord too. None where an awkward interval is left."""
    out = list(line)
    for index, (at, length, step, loud) in enumerate(out):
        chord = chords[min(at // BAR, len(chords) - 1)]
        if loop.on(chord, step):
            continue
        ons = [loop.on(chords[min(note[0] // BAR, len(chords) - 1)], note[2]) for note in out]
        if not strong(at, length) and figure(out, ons, index):
            continue
        before = out[index - 1][2] if index else step
        options = sorted((each for each in range(step - 3, step + 4) if loop.on(chord, each)),
                         key=lambda each: (abs(each - step), (each - step) * (step - before) < 0))
        out[index] = (at, length, options[0], loud)
    for index in range(1, len(out)):
        if out[index][0] - (out[index - 1][0] + out[index - 1][1]) < 4 and awkward(loop, out[index - 1][2], out[index][2]):
            return None
    return out


def fit(hook: Hook, line: list, loop: Loop, at_bar: int, own_bar: int = 0) -> list:
    """A statement of the hook (or of what is made of it, written over the bars from `own_bar`) said over the bars from
    `at_bar` of a phrase: as it is where the chords are its own. Else a riff's cell is spelt on those chords; any other
    line is held where it is, or moved with the root (a sequence), whichever keeps more of its own notes once it is put
    right where the rule asks (`mend`), the take's own way (`Hook.way`) where the two keep as many; and where both leave a
    fault, it is found again with its rhythm and its shape (`walk`)."""
    bars = (max(note[0] + note[1] for note in line) + BAR - 1) // BAR
    chords = loop.chords(at_bar, bars)
    if chords == loop.chords(own_bar, bars):
        return list(line)
    manner = MANNERS.get(hook.kind, SUNG)
    span, repeats = manner.span + 2, manner.repeats + (1 if hook.kind != "sung" else 0)
    if hook.way == "spelt":
        made = spell(loop, hook.cell, tuple((note[0], note[1]) for note in line), chords, hook.centre - 2)
        made = [(at, length, step, note[3]) for (at, length, step, _), note in zip(made, line)]
        if not faults(made, chords, loop, span=span, repeats=repeats):
            return made
    tried = []
    for rank, way in enumerate(("held", "sequence") if hook.way == "held" else ("sequence", "held")):
        own, there = loop.chord(own_bar)[0], chords[0][0]
        shift = 0 if way == "held" else min((there - own + 7 * octave for octave in (-1, 0, 1)), key=abs)
        moved = [(at, length, step + shift, loud) for at, length, step, loud in line]
        made = mend(moved, chords, loop)
        if made is not None and not faults(made, chords, loop, span=span, repeats=repeats):
            changed = sum(1 for a, b in zip(moved, made) if a[2] != b[2])
            tried.append((changed, rank, made))
    if tried:
        return min(tried, key=lambda each: (each[0], each[1]))[2]
    # Found again: the same rhythm, each note as near as the rule lets it to where the statement had it.
    rng = random.Random("house/fit/%s/%d" % (",".join("%d%s" % chord for chord in chords), len(line)))
    rhythm = tuple((note[0], note[1]) for note in line)
    goal = [note[2] for note in line]
    moves = {**manner.moves, 0: 0.6, 1: 0.0, 2: 0.3, 3: 0.8, 4: 0.9, 5: 1.6, 7: 1.4}
    for loose in (0, 2, 4):
        lines = walk(rng, rhythm, chords, loop, min(goal) - 3 - loose, max(goal) + 3 + loose, lambda index: goal[index],
                     Manner("fit", moves, max(manner.repeats, 2), 2, manner.span + 2, 1.6), tries=120)
        good = [steps for steps in lines if not faults([(at, length, step, 0.8) for (at, length), step in zip(rhythm, steps)], chords, loop, span=span, repeats=repeats)]
        if good:
            good.sort(key=lambda steps: sum(abs(a - b) for a, b in zip(steps, goal)))
            return [(at, length, step, note[3]) for (at, length), step, note in zip(rhythm, good[0], line)]
    raise ValueError("The hook could not be said over %s" % (chords,))


def phrases(hook: Hook, loop: Loop) -> tuple[list, list]:
    """The two eight-bar phrases of a song (see the module's account): what each statement is, said over its own bars."""
    if hook.bars == 2:
        orders = (((0, "statement"), (2, "statement"), (4, "statement"), (6, "answer")),
                  ((0, "statement"), (2, "statement"), (4, "development"), (6, "answer")))
    else:
        orders = (((0, "statement"), (4, "answer")), ((0, "development"), (4, "answer")))
    out = []
    for order in orders:
        notes = []
        for at_bar, what in order:
            line = getattr(hook, what)
            # The answer and the development were written over their own bars; the statement over the loop's first.
            own = {"statement": 0, "answer": PHRASE - hook.bars, "development": PHRASE - 2 * hook.bars if hook.bars == 2 else 0}[what]
            said = fit(hook, line, loop, at_bar, own_bar=own)
            notes += [(at + at_bar * BAR, length, step, loud) for at, length, step, loud in said]
        out.append(notes)
    return out[0], out[1]
