"""What goes under a tune, as material: a band's riff, an orchestra's figure, and the bass line written with the kick drum.

All of it is drawn once for a take and then said over whatever chord each bar has, as a tune in sequence is. Nothing here
knows an instrument: the riff is semitones over the key note, the figures and the bass are steps of the scale.

THE RIFF (`Riff`, Knight Rock's heavy bands) is one or two bars of power chords on each bar's root, struck with space
between them, the way a 1970s riff band plays (`HITS`: where a chord is struck and how long it rings; a dot is air), with
a push (the next bar's chord struck on the last eighth before it) in some, and a lick at its end: a few single notes of
the key's own pentatonic, its blue note passing between the fourth and the fifth, running into the next bar's root. Under
a theme the band plays it `plain`: only its strokes on the beat, so that the tune has room.

A FIGURE (`Figure`) is an orchestra's accompaniment, or a light band's, in the character's manner (`FIGURES`): the march's
tread, the waltz's lilt (`oompah`), a lament's slow pulse (`toll`, `pulse`), the forest's broken chords (`arp`), the
smith's `hammer`, the rider's `gallop`, a melodic `pattern`, a `strum`. Each is a bar of notes counted on the chord (0 its
root, 1 its third, 2 its fifth, 3 the octave...), so it changes with the harmony and keeps its shape. Where the tune is busy
it is played `plain` too: its strokes on the beat.

THE BASS (`bass_bar`) has the root on the bar's first beat; its other strokes are where the kick strikes (`kicks`), on the
fifth and the octave; and its last stroke before a new chord is a step from that chord's root (or its fifth), leading
into it. Where the band plays the riff, the bass plays the riff's rhythm on the roots.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from ..theory import Chord, Key

EPS = 1e-6

# A bar of a riff, in eighths of a 4/4 bar: X a chord struck, - it rings on, x a short stroke (muted after half an eighth's
# ring), . air. Each riff is a first bar and a second, the second's end left for a lick (L) or a push (P: the next bar's
# chord on the last eighth). From the riffs of the time: a stroke, air, the off-beat stab, the chord let ring.
HITS = (
    ("X--x..X-", "X--x..LL"), ("X-.X-.X.", "X-.X-.LL"), ("X...X-x.", "X...X-.P"), ("X-x.X-..", "X-x.LLLL"),
    ("X..X..X.", "X..X..LL"), ("X-.x.xX-", "X-.x.x.P"), ("X---x.x.", "X---LLLL"), ("X.x.X---", "X.x.X-.P"),
    ("X-..X..x", "X-..X.LL"), ("X--.x-x.", "X--.LLLL"),
)
# Licks: how a lick runs down the key's pentatonic into the next bar's root, as places on that ladder counted from the
# note over the root it lands by (0) upwards; "b" is the blue note between the fourth and the fifth where it falls.
LICKS = {2: ((1, 0), (2, 0)), 4: ((3, 2, 1, 0), (2, 1, 2, 0), (3, "b", 1, 0), (1, 0, 1, 0))}


@dataclass(frozen=True)
class Riff:
    """A riff of one or two bars: each bar's strokes (where, how long, what: "chord", "stab", "push" or a lick's note,
    given as semitones over the key note), and whether its lick runs on into the next bar's root; `lift`, how far over the
    guitar's lowest octave its chords are struck (12: an octave up the neck, a second theme's riff over a higher tune)."""
    bars: tuple[tuple[tuple[float, float, str, int], ...], ...]
    lift: int = 0

    def bar(self, index: int) -> tuple[tuple[float, float, str, int], ...]:
        return self.bars[index % len(self.bars)]

    def beat_strokes(self) -> tuple[frozenset[float], ...]:
        """Where each bar strikes on the beat: what the band plays of it under a theme (`plain`)."""
        return tuple(frozenset(at for at, _, kind, _ in bar if kind != "lick" and abs(at - round(at)) < EPS) for bar in self.bars)


def pentatonic(key: Key) -> dict[str, int]:
    """The key's own pentatonic, as semitones over its key note, and its blue note: the minor pentatonic in the minor, the
    dorian and the phrygian (all three have its notes); in the phrygian dominant its own (key note, flat second, third,
    fifth, flat sixth)."""
    if key.mode == "phrygian dominant":
        return {"1": 0, "2": 1, "4": 4, "5": 7, "6": 8, "b": 6}
    return {"1": 0, "2": 3, "4": 5, "5": 7, "6": 10, "b": 6}


def riff(rng: random.Random, key: Key, two: bool = True) -> Riff:
    """A take's riff: one of the HITS drawn, and a lick (LICKS) for the air its second bar leaves. A lick's notes are
    stored as places on the pentatonic ladder over the next bar's root (`lick_notes` lays them when the root is known)."""
    first, second = rng.choice(HITS)
    if not two:
        second = first.replace("L", ".").replace("P", ".")
    return Riff(tuple(laid_out(rng, pattern) for pattern in (first, second)))


def laid_out(rng: random.Random, pattern: str) -> tuple[tuple[float, float, str, int], ...]:
    """A bar of HITS as strokes, its lick (LICKS) drawn for the air it leaves."""
    strokes: list[tuple[float, float, str, int]] = []
    lick_at = [index for index, mark in enumerate(pattern) if mark == "L"]
    lick = list(rng.choice(LICKS[len(lick_at)])) if lick_at else []
    for index, mark in enumerate(pattern):
        at = index * 0.5
        if mark in "Xx":
            ring = 1
            while index + ring < len(pattern) and pattern[index + ring] == "-":
                ring += 1
            strokes.append((at, 0.5 * ring if mark == "X" else 0.3, "chord" if mark == "X" else "stab", 0))
        elif mark == "P":
            strokes.append((at, 0.5, "push", 0))
        elif mark == "L":
            place = lick[lick_at.index(index)]
            strokes.append((at, 0.4 if place == "b" else 0.5, "lick", -1 if place == "b" else int(place)))
    return tuple(strokes)


def second_riff(rng: random.Random, first: Riff, busier: bool, higher: bool) -> Riff:
    """The second theme's riff, made of the first's material so that the band's two themes differ as their tunes do: another
    of HITS, whose strokes on the beat (what the band plays under a theme) are not the first's, busier under a broad
    second theme (`busier`) and sparer under a busy one; another lick for its air; and struck an octave up the neck where
    the second theme lies over the first (`higher`), as a band answers a riff higher up. Where no other riff has the beat
    strokes asked for, the nearest of the others."""
    plain_first = first.beat_strokes()
    count_first = sum(len(each) for each in plain_first)
    options = []
    for pair in HITS:
        strokes = tuple(frozenset(index * 0.5 for index, mark in enumerate(pattern) if mark in "Xx" and index % 2 == 0) for pattern in pair)
        if strokes == plain_first:
            continue
        count = sum(len(each) for each in strokes)
        options.append((0 if (count > count_first) == busier and count != count_first else 1, pair))
    best = min(rank for rank, _ in options)
    pair = rng.choice([pair for rank, pair in options if rank == best])
    return Riff(tuple(laid_out(rng, pattern) for pattern in pair), lift=12 if higher else 0)


def lick_note(key: Key, after: Chord, place: int, before: int | None = None) -> int:
    """A lick's note, as semitones over the key note: `place` notes up the key's pentatonic from the one just over the
    next bar's root (-1: the blue note, between the notes `before` it and after it where that is the fourth and the
    fifth, else the note before it again)."""
    scale = pentatonic(key)
    ladder = sorted({value + 12 * octave for octave in (0, 1, 2) for name, value in scale.items() if name != "b"})
    root = key.scale[after.root % 7] + 12
    over = [note for note in ladder if note > root]
    if place >= 0:
        return over[min(place, len(over) - 1)]
    if before is not None and (before - scale["4"]) % 12 == 0:
        return before + 1                                # the fourth, the blue note a semitone over it, the fifth's place under
    return before if before is not None else over[0]


def power(key: Key, chord: Chord) -> tuple[int, ...]:
    """A power chord on a chord's root, as semitones over the key note: the root, its fifth and the octave; where the
    scale's fifth over that root is diminished, the root and its octave alone (the band never plays out of the key)."""
    root = key.scale[chord.root % 7]
    fifth = key.scale[(chord.root + 4) % 7] + (12 if (chord.root + 4) % 7 < chord.root % 7 else 0)
    return (root, root + 12) if fifth - root == 6 else (root, fifth, root + 12)


def plain(strokes, beats: float) -> list:
    """Strokes played plain, under a theme: those on a beat only, each ringing to the next beat at most."""
    return [(at, min(length, 1.0), kind, value) for at, length, kind, value in strokes if abs(at - round(at)) < EPS and kind != "lick"]


# ---------------------------------------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------------------------------------
# Each figure: by metre, bars of (beat, length, notes counted on the chord: 0 its root, 1 its third, 2 its fifth, 3 the
# octave, -1 the fifth under the root...). The figure is one of these, drawn for the take.
_ARP = {"4/4": (((0, .5, 0), (.5, .5, 2), (1, .5, 3), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 4), (3, .5, 3), (3.5, .5, 2)),
                ((0, .5, 0), (.5, .5, 2), (1, .5, 4), (1.5, .5, 2), (2, .5, 3), (2.5, .5, 2), (3, .5, 4), (3.5, .5, 2)),
                ((0, 1, 0), (1, .5, 2), (1.5, .5, 3), (2, 1, 4), (3, .5, 3), (3.5, .5, 2))),
        "3/4": (((0, .5, 0), (.5, .5, 2), (1, .5, 3), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2)),
                ((0, 1, 0), (1, .5, 2), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2))),
        "6/8": (((0, .5, 0), (.5, .5, 2), (1, .5, 3), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2)),
                ((0, .5, 0), (.5, .5, 2), (1, .5, 4), (1.5, .5, 3), (2, .5, 2), (2.5, .5, 1)))}
_TOLL = {"4/4": (((0, 2, 0), (2, 2, 2)), ((0, 4, 0), (0, 4, 3)), ((0, 1.5, 0), (1.5, 2.5, 2))),
         "3/4": (((0, 3, 0), (0, 3, 2)), ((0, 2, 0), (2, 1, 2))),
         "6/8": (((0, 1.5, 0), (1.5, 1.5, 2)), ((0, 3, 0), (0, 3, 3)))}
_PULSE = {"4/4": (tuple((beat, .9, note) for beat in (0, 1, 2, 3) for note in (1, 2)), tuple((beat * .5, .45, note) for beat in range(8) for note in (1, 2))),
          "3/4": (tuple((beat, .9, note) for beat in (0, 1, 2) for note in (1, 2)),),
          "6/8": (tuple((beat * .5, .45, note) for beat in range(6) for note in (1, 2)), tuple((beat, 1.4, note) for beat in (0, 1.5) for note in (1, 2, 3)))}
_HAMMER = {"4/4": (tuple((beat * .5, .45, 2) for beat in range(8)), tuple((beat * .5, .45, 2 if beat % 3 else 3) for beat in range(8))),
           "3/4": (tuple((beat * .5, .45, 2) for beat in range(6)),),
           "6/8": (tuple((beat * .5, .45, 2 if beat % 3 else 3) for beat in range(6)),)}
_GALLOP = {"4/4": (tuple((beat + off, size, 2 if off else 0) for beat in (0, 1, 2, 3) for off, size in ((0, .5), (.5, .25), (.75, .25))),
                   tuple((beat + off, size, 2) for beat in (0, 2) for off, size in ((0, 1), (1, .5), (1.5, .5)))),
           "3/4": (tuple((beat + off, size, 2 if off else 0) for beat in (0, 1, 2) for off, size in ((0, .5), (.5, .25), (.75, .25))),),
           "6/8": (tuple((group + off, size, 2 if off else 0) for group in (0, 1.5) for off, size in ((0, 1), (1, .5))),)}
_STRUM = {"4/4": (tuple((at, length, note) for at, length in ((0, 1), (1, .5), (1.5, 1), (2.5, .5), (3, 1)) for note in (0, 1, 2, 3)),
                  tuple((at, length, note) for at, length in ((0, 1.5), (1.5, 1), (2.5, .5), (3, 1)) for note in (0, 1, 2, 3))),
          "3/4": (tuple((at, length, note) for at, length in ((0, 1), (1, .5), (1.5, .5), (2, 1)) for note in (0, 1, 2, 3)),),
          "6/8": (tuple((at, length, note) for at, length in ((0, 1), (1, .5), (1.5, 1), (2.5, .5)) for note in (0, 1, 2, 3)),)}
_OOMPAH = {"4/4": (((0, 1, -1), (1, .9, 1), (1, .9, 2), (2, 1, -2), (3, .9, 1), (3, .9, 2)),),
           "3/4": (((0, 1, -1), (1, .9, 1), (1, .9, 2), (2, .9, 1), (2, .9, 2)),),
           "6/8": (((0, 1, -1), (1, .5, 1), (1, .5, 2), (1.5, 1, -2), (2.5, .5, 1), (2.5, .5, 2)),)}
_ROCK = {"4/4": (tuple((at, length, note) for at, length in ((0, 1.5), (1.5, 1), (2.5, 1.5)) for note in (0, 2, 3)),),
         "3/4": (tuple((at, length, note) for at, length in ((0, 1.5), (1.5, 1.5)) for note in (0, 2, 3)),),
         "6/8": (tuple((at, length, note) for at, length in ((0, 1.5), (1.5, 1.5)) for note in (0, 2, 3)),)}
FIGURES = {"arp": _ARP, "toll": _TOLL, "pulse": _PULSE, "hammer": _HAMMER, "gallop": _GALLOP, "strum": _STRUM, "oompah": _OOMPAH,
           "rock": _ROCK}
RIFF_FIGURES = ("riff", "chug", "low riff")


@dataclass(frozen=True)
class Figure:
    """An accompaniment figure: what it is (FIGURES, or "pattern"), and its bar of (beat, length, note counted on the
    chord), where "pattern" counts in steps of the scale over the chord's root and the others in notes of the chord."""
    kind: str
    bar: tuple[tuple[float, float, int], ...]
    steps: bool = False                                  # its notes are steps of the scale over the root, not notes of the chord


def figure(rng: random.Random, kind: str, metre: str) -> Figure:
    """A take's figure of a kind: one of that kind's bars drawn; a "pattern" made afresh, a bar of broken chord with a
    passing note in it, on the pulse."""
    if kind == "pattern":
        pulse = 0.5
        count = int(round({"4/4": 4.0, "3/4": 3.0, "6/8": 3.0}[metre] / pulse))
        ladder = [0, 2, 4, 7, 4, 2]
        start = rng.randrange(len(ladder))
        notes, at = [], 0.0
        for index in range(count):
            step = ladder[(start + index) % len(ladder)]
            if index % 4 == 3 and index + 1 < count:
                nxt = ladder[(start + index + 1) % len(ladder)]
                step = nxt + (1 if nxt < step else -1)      # a passing note into the next
            notes.append((at, pulse * 0.95, step))
            at += pulse
        return Figure(kind, tuple(notes), steps=True)
    table = FIGURES.get(kind, _ARP)
    return Figure(kind if kind in FIGURES else "arp", rng.choice(table[metre]))


def chord_note(chord: Chord, index: int) -> int:
    """The `index`th note of a chord counted from its root (0 the root, 1 its third, 2 its fifth, 3 the octave; -1 the
    fifth under the root, -2 the third under it), as a step of the scale."""
    notes = list(chord.steps[:3])
    octave, within = divmod(index, len(notes))
    return notes[within] + 7 * octave


def figure_bar(fig: Figure, chord: Chord, thin: bool = False) -> list[tuple[float, float, int]]:
    """A figure's notes over a chord, as (beat, length, step); `thin` plays it plain, its strokes on the beat only."""
    out = []
    for at, length, note in fig.bar:
        if thin and abs(at - round(at)) > EPS:
            continue
        step = chord.root + note if fig.steps else chord_note(chord, note)
        out.append((at, length if not thin else max(length, min(1.0, length * 2)), step))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The bass and the kick
# ---------------------------------------------------------------------------------------------------------------------
def kicks(where: str, beats: float, metre: str) -> list[float]:
    """Where the kick strikes in a bar, by how hard the music goes: "down" the bar's first beat; "two" the first and the
    middle (each group's first, in six-eight); "rock" one and three; "drive" one, the and of two, three, the and of four;
    "pump" every beat."""
    middle = {"4/4": 2.0, "3/4": 2.0, "6/8": 1.5}[metre]
    if where == "down":
        return [0.0]
    if where == "two":
        return [0.0, middle] if metre != "3/4" else [0.0]
    if where == "rock":
        return [0.0, 2.0] if metre == "4/4" else [0.0, middle]
    if where == "drive":
        return [0.0, 1.5, 2.0, 3.5] if metre == "4/4" else [0.0, 1.0, 1.5, 2.5] if metre == "6/8" else [0.0, 1.5, 2.0]
    if where == "pump":
        return [float(beat) for beat in range(int(beats))] if metre != "6/8" else [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
    raise ValueError("No such kick: %r" % where)


def bass_bar(chord: Chord, after: Chord | None, onsets: list[float], beats: float, way: str = "root") -> list[tuple[float, float, int]]:
    """The bass for one bar, as (beat, length, step over the key note, an octave down from the key's own register): the
    root on the bar's first beat; on the other `onsets` the root, the fifth or the octave (`way`: "root" the root only,
    "fifths" the fifth on the middle stroke, "octaves" root and octave in turn); and where the next bar has another chord,
    its last stroke a step from that chord's root, or its fifth, leading into it. Each note rings to the next."""
    root = chord.root
    out = []
    strokes = sorted(set(onsets) | {0.0})
    if after is not None and after.root % 7 != root % 7 and beats - strokes[-1] > 1.0 + EPS:
        strokes.append(beats - (0.5 if beats - strokes[-1] < 2.0 - EPS else 1.0))      # (the approach is short: a beat, or half)
    for index, at in enumerate(strokes):
        end = strokes[index + 1] if index + 1 < len(strokes) else beats
        step = root
        if at > EPS:
            if way == "fifths" and abs(at - beats / 2) < 0.6:
                step = root + 4 if root + 4 <= 6 else root - 3
            elif way == "octaves" and index % 2 == 1:
                step = root + 7
        last = index == len(strokes) - 1 and at > EPS
        if last and after is not None and after.root % 7 != root % 7:
            target = after.root
            near = min((target - 7, target, target + 7), key=lambda each: abs(each - root))
            step = near + (1 if near < root else -1)        # a step into the next root, from the side it comes from
        out.append((at, end - at, step))
    return out
