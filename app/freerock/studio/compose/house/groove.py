"""The groove, written as one: the kick (the family's own), the backbeat, the hats and the percussion, and the bass line
written against the kick.

THE KICK is the family's pattern (`house.KICKS`): every take keeps it, as the family's changes are kept. It is turned at
the end of a phrase (its last beat, or its last half bar, left out before the next eight bars) so that it is never the
same bar for more than eight.

THE BACKBEAT is a clap (or a snare, a rim, a snap where the place asks for one) on two and four, or on three where the
kick goes at half time. THE HATS breathe with the section: eighths soft in an opening, the open hat on the off-beat
joining as a groove builds, the sixteenths only at a drop, nothing in a breakdown; each a little harder on the off-beat
than on the beat, and a figure of their own at the end of every eight bars. THE PERCUSSION is one figure of the place's
and, at the drops, its second; they come in one at a time as the arrangement says.

THE BASS never strikes where the kick does: its notes are on the off-beats and the sixteenths between the kick's strokes,
in the lowest octave of a bass (G1 to F sharp 2; a hard song's from E1), held up to the next kick at the most. It plays
the root of each bar's chord, with the octave and the fifth where its figure has them, and where the next bar has another
root its last note leads into it by step (or from the fifth under it): the bass moves with the changes and approaches each
one. Each take has a figure of its own (its place's way: off the beat, rolling, driving, syncopated, three-three-two, long,
dub) and a second one for the second half of a long part, so that the bass turns.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from ... import house
from .material import Loop

BAR = 16
# A bar of a bass figure, written for a kick on the four beats: (sixteenth, how long, what: R the root, O its octave, F
# its fifth). None of its strokes is on a beat; the long ones begin after the kick and are held to the next.
FIGURES = {
    "offbeat": ((2, 2, "R"), (6, 2, "R"), (10, 2, "R"), (14, 2, "R")),
    "offbeat_oct": ((2, 2, "R"), (6, 2, "O"), (10, 2, "R"), (14, 2, "O")),
    "rolling": ((1, 1, "R"), (2, 1, "R"), (3, 1, "R"), (5, 1, "R"), (6, 1, "O"), (7, 1, "R"), (9, 1, "R"), (10, 1, "R"), (11, 1, "F"),
                (13, 1, "R"), (14, 1, "O"), (15, 1, "R")),
    "driving": ((2, 1, "R"), (3, 1, "R"), (6, 1, "R"), (7, 1, "R"), (10, 1, "R"), (11, 1, "R"), (14, 1, "R"), (15, 1, "O")),
    "synco": ((2, 1, "R"), (3, 3, "R"), (7, 1, "O"), (10, 3, "R"), (14, 2, "F")),
    "tresillo": ((3, 3, "R"), (6, 2, "R"), (11, 3, "F"), (14, 2, "R")),
    "long": ((2, 10, "R"), (14, 2, "R")),
    "dub": ((2, 5, "R"), (10, 2, "F"), (14, 2, "R")),
}
# Which figure turns into which for the second half of a long part, where the place has no second of its own.
TURNS = {"offbeat": "offbeat_oct", "offbeat_oct": "synco", "rolling": "driving", "driving": "rolling", "synco": "tresillo",
         "tresillo": "synco", "long": "dub", "dub": "long"}


def against(figure: tuple, kick: tuple) -> tuple:
    """A figure laid against a kick that is not four on the floor: a stroke that falls where the kick does goes a
    sixteenth later (or is left out where that is taken or is a kick's too); nothing is held over the kick's next stroke."""
    taken = set(kick)
    out = []
    for step, length, what in figure:
        if step in taken:
            step += 1
            if step in taken or step >= BAR:
                continue
        if any(each[0] == step for each in out):
            continue                                              # (a stroke moved onto the next one's sixteenth: one of them)
        out.append([step, length, what])
    out.sort()
    for index, note in enumerate(out):
        nexts = [each for each in sorted(taken) if each > note[0]] + [BAR]
        until = min(nexts[0], out[index + 1][0] if index + 1 < len(out) else BAR)
        note[1] = max(min(note[1], until - note[0]), 1)
    return tuple(tuple(note) for note in out)


@dataclass
class Groove:
    """A take's groove: the kick, its backbeat, hats, percussion and fill, and its bass's two figures."""
    kick: tuple                       # sixteenths of the bar
    back: tuple                       # the backbeat's sounds
    back_steps: tuple                 # where it strikes
    hats: str                         # house.HATS
    turned: str                       # ...and its other figure
    perc: tuple                       # the place's percussion, the first figure first
    fill: str                         # "snare", "toms" or "roll"
    bass: tuple                       # the bass figure, against the kick
    bass_two: tuple                   # ...and its second
    bass_style: str
    floor: int                        # the lowest root of the bass


def groove(fam: house.Family, take: int, palette: dict, rng: random.Random) -> Groove:
    """A take's groove, drawn for it."""
    kick = house.KICKS[fam.groove]
    calm = fam.role in house.CALM_ROLES
    if calm or fam.groove in ("half", "none"):
        back = rng.choice((("rim",), ("clap",)) if palette.get("grim") or palette.get("low") else (("snap",), ("rim",), ("clap",)))
    else:
        back = rng.choice((("clap",), ("clap",), ("clap", "snare"), ("snare2",)))
    back_steps = (8,) if fam.groove in ("half", "none") else (4, 12)
    hats = rng.choice(palette["hats"])
    turned = house.HAT_TURNS.get(hats, "off")
    perc = list(palette["perc"])
    rng.shuffle(perc)
    fill = rng.choice(("snare", "toms", "roll"))
    styles = list(palette["bass_style"])
    style = rng.choice(styles)
    other = next((each for each in styles if each != style), TURNS.get(style, style))
    first, second = FIGURES[style], FIGURES[other if other in FIGURES else TURNS[style]]
    if kick != (0, 4, 8, 12):
        first, second = against(first, kick), against(second, kick)
    floor = 28 if palette.get("low") else 31
    return Groove(kick, back, back_steps, hats, turned, tuple(perc), fill, first, second, style, floor)


def bass_root(loop: Loop, chord: tuple[int, str], floor: int) -> int:
    """A chord's root in the bass's lowest octave (from `floor`)."""
    pitch = loop.changes.pitch(chord[0], 2)
    while pitch < floor:
        pitch += 12
    while pitch >= floor + 12:
        pitch -= 12
    return pitch


def bass_bar(loop: Loop, figure: tuple, chord: tuple[int, str], after: tuple[int, str] | None, floor: int,
             kick_on: bool = True, kick: tuple = (0, 4, 8, 12)) -> list[tuple[int, int, int, str]]:
    """One bar of the bass, as (sixteenth, how long, MIDI note, what): the figure on the chord's root, and where the next
    bar has another root, its last stroke (from the eleventh sixteenth on) a step from that root on the side it comes from,
    or the fifth under it, leading in. `kick_on` False: the kick is out, and the figure may begin on the beat."""
    root = bass_root(loop, chord, floor)
    fifth = root + (loop.changes.pitch(chord[0] + 4, 2) - loop.changes.pitch(chord[0], 2)) % 12
    out = []
    for step, length, what in figure:
        pitch = root + 12 if what == "O" else fifth if what == "F" else root
        out.append((step, length, pitch, what))
    if after is not None and after[0] % 7 != chord[0] % 7 and out and out[-1][0] >= 10:
        target = bass_root(loop, after, floor)
        here = out[-1][2]
        # A step into the next root from the side the line comes from (the scale's own step), else the fifth under it.
        under = loop.changes.pitch(after[0] - 1, 2)
        over = loop.changes.pitch(after[0] + 1, 2)
        options = []
        for each in (under, over):
            while each < floor - 2:
                each += 12
            while each > floor + 14:
                each -= 12
            if abs(each - target) <= 2 and each != target:
                options.append(each)
        lower_fifth = target - 7
        if lower_fifth >= floor - 3:
            options.append(lower_fifth)
        if options:
            lead = min(options, key=lambda each: (abs(each - here), each))
            step, length, _, _ = out[-1]
            out[-1] = (step, length, lead, "A")
    if not kick_on:
        return out
    taken = set(kick)
    return [note for note in out if note[0] not in taken]


def hat_bar(figure: str, sixteenths: bool) -> list[tuple[str, int, float]]:
    """A bar of a hat figure (house.HATS) as (sound, sixteenth, how hard); the sixteenths between the eighths only where
    `sixteenths` (a drop)."""
    out = []
    for sound, steps in house.HATS[figure].items():
        for step, loud in steps:
            if figure == "sixteenths" and sound == "hat" and step % 2 and not sixteenths:
                continue
            out.append((sound, step, loud))
    return sorted(out, key=lambda each: (each[1], each[0]))


def perc_bar(name: str, bar: int) -> list[tuple[str, int, float]]:
    """A bar of one of the place's percussion figures (house.PERCUSSION), as (sound, sixteenth, how hard); a figure that
    comes only every so many bars (house.EVERY) comes on the last of them."""
    every = house.EVERY.get(name, 1)
    if bar % every != every - 1:
        return []
    return [(sound, step, loud) for step, sound, loud in house.PERCUSSION[name]]
