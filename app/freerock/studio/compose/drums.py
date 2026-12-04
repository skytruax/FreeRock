"""The rhythm section: the character's grooves (orchestra.GROOVES, the data the old writer had: which drum plays where in a
bar, under a theme and at a moment), laid with the form by rules of this composer's own.

- A groove is a set of layers, each (a stroke, where in the bar it falls, how hard, and every how many bars). Under a
  theme its theme layers play; at a moment, and in the second half of a rise, its moment layers. How hard every stroke is
  follows the section's energy.
- The kick: the layer of the bass drum ("boom") says where it strikes, and the bass strikes there too (`Bar.kicks`, which
  the bass line is written on). Where a band plays its riff, the kick takes the riff's strokes on the beat instead.
- A phrase's last bar (every four bars, or eight) ends on a fill of the groove's roll into the next; a section that begins
  strongly begins with the crash (or the groove's hit); a rise ends on a roll; the moments have the kick on every bar
  (and in heavy music on the half bar too).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..orchestra import GROOVES, INSTRUMENTS, KITS
from ..theory import Chord, Key

EPS = 1e-6
LOW = ("boom", "great drum", "taiko", "deep")         # the low drums, of which there is one at a time


def spots(where: str, beats: float, metre: str, band: bool = False) -> list[tuple[float, float]]:
    """The moments in a bar a groove's layer names, each with how strongly it is struck (a word of GROOVES' own)."""
    group = {"4/4": (0.0, 2.0), "3/4": (0.0,), "6/8": (0.0, 1.5)}[metre]
    pulse = 0.5 if metre == "6/8" else 1.0
    simple = pulse == 1.0
    count = int(round(beats / pulse))
    pulses = [index * pulse for index in range(count)]
    if where == "down":
        return [(0.0, 1.0)]
    if where == "groups":
        return [(start, 1.0 if start == 0 else 0.85) for start in group]
    if where == "pulses":
        return [(each, 1.0 if each in group else 0.7) for each in pulses]
    if where == "back":
        if simple:
            return [(each, 1.0) for each in pulses if int(each) % 2 == 1] if count != 3 else [(1.0, 0.9), (2.0, 1.0)]
        return [(start, 1.0) for start in group[1:]]
    if where == "offs":
        return [(each, 0.8) for each in pulses if each not in group]
    if where == "halves":
        return [(index * pulse / 2, 1.0 if index % 2 == 0 and index * pulse / 2 in group else 0.75 if index % 2 == 0 else 0.55)
                for index in range(count * 2)]
    if where == "ands":
        return [(each + pulse / 2, 0.8) for each in pulses]
    if where == "gallop":
        if simple:
            return [(each + off, loud) for each in pulses for off, loud in ((0.0, 1.0), (0.5, 0.6), (0.75, 0.7))]
        return [(start + off, loud) for start in group for off, loud in ((0.0, 1.0), (1.0, 0.7))]
    if where == "last":
        return [(beats - pulse, 0.8)]
    if where == "kick":
        return [(0.0, 1.0), (2.0, 0.9)] if simple and count == 4 else [(start, 1.0 if start == 0 else 0.9) for start in group]
    if where == "kick busy":
        if simple and count == 4:
            return [(0.0, 1.0), (1.5, 0.7), (2.0, 0.95), (3.5, 0.6)]
        return [(start, 1.0 if start == 0 else 0.9) for start in group] + [(beats - pulse, 0.6)]
    if where == "three":
        return [(0.0, 1.0), (1.5, 0.85), (3.0, 0.9)] if simple and count == 4 else [(start, 1.0 if start == 0 else 0.85) for start in group]
    if where == "mid":
        return [(group[1] if len(group) > 1 else pulse * (count // 2), 0.9)]
    raise ValueError("No such place in the bar: %r" % where)


@dataclass
class Stroke:
    sound: str          # a stroke of the kit (KITS) or a drum of its own ("timpani", "great drum", "church bell"...)
    at: float           # in beats from the bar's start
    loud: float


@dataclass
class Bar:
    """What the drums play in one bar, and where the kick strikes (the bass strikes there too)."""
    strokes: list[Stroke] = field(default_factory=list)
    kicks: list[float] = field(default_factory=list)


def layers(groove: dict, moment: bool) -> list[tuple]:
    return list(groove["moment" if moment else "theme"])


def bar_of(groove: dict, moment: bool, bar: int, beats: float, metre: str, energy: float, band: bool, heavy: bool,
           riff_kicks: list[float] | None = None, keep_time: bool = True) -> Bar:
    """One bar of a groove at an energy: its theme's or its moment's layers (each every so many bars), every stroke as hard
    as the energy says; the kick (the "boom" layer) where the layer puts it, or on the riff's strokes on the beat where
    the band plays its riff; at a moment in heavy music on the half bar as well."""
    out = Bar()
    scale = 0.55 + 0.6 * energy
    for layer in layers(groove, moment):
        sound, where, loud = layer[0], layer[1], layer[2]
        if len(layer) > 3 and bar % layer[3]:
            continue
        if sound == "boom":
            continue                                       # (the kick is laid below, with the bass)
        if not keep_time and sound in ("hat", "hat open", "ride", "tamb", "shake", "jingle", "tick"):
            continue
        for on, weight in spots(where, beats, metre, band):
            out.strokes.append(Stroke(sound, on, min(loud * weight * scale, 1.0)))
    booms = [layer for layer in layers(groove, moment) if layer[0] == "boom" and not (len(layer) > 3 and bar % layer[3])]
    if riff_kicks is not None:
        kicks = sorted({0.0} | {at for at in riff_kicks if abs(at - round(at)) < EPS and int(round(at)) % 2 == 0})
    elif booms:
        kicks = sorted({on for layer in booms for on, _ in spots(layer[1], beats, metre, band)})
    else:
        kicks = []
    if moment and kicks is not None:
        kicks = sorted(set(kicks) | {0.0} | ({beats / 2.0} if heavy and metre == "4/4" else set()))
    loud = max((layer[2] for layer in booms), default=0.8)
    for at in kicks:
        out.strokes.append(Stroke("boom", at, min(loud * (1.0 if at == 0.0 else 0.85) * scale, 1.0)))
    out.kicks = kicks
    return out


def fill(groove: dict, beats: float, metre: str, energy: float, count: int = 0) -> list[Stroke]:
    """A fill of the groove's roll (or what it names to fill with) on the last beat of a bar, growing into the next."""
    sound = groove.get("fill", groove["roll"])
    if not sound:
        return []
    count = count or (4 if metre != "6/8" else 3)
    step = 0.25 if metre != "6/8" else 0.5
    return [Stroke(sound, beats - (count - index) * step, min((0.4 + 0.12 * index) * (0.6 + 0.6 * energy), 1.0)) for index in range(count)]


def roll(groove: dict, beats: float, bars: int, bar: int, energy: float) -> list[Stroke]:
    """The roll at a rise's end: the groove's roll in sixteenths over its last bars, growing."""
    sound = groove["roll"]
    if not sound:
        return []
    step = 0.25
    count = int(round(beats / step))
    out = []
    for index in range(count):
        done = (bar * count + index) / max(bars * count, 1)
        out.append(Stroke(sound, index * step, min((0.25 + 0.65 * done) * (0.6 + 0.4 * energy), 1.0)))
    return out


def pitch_of(sound: str, key: Key, chord: Chord) -> int:
    """The note a drum of its own is struck on: a pair of kettledrums tuned to the key note and the fourth under it plays
    whichever of the two is in the chord (else the chord's root); any other pitched drum the chord's root, near its home."""
    inst = INSTRUMENTS[sound]
    if sound == "timpani":
        notes = {step % 7 for step in chord.steps}
        step = 0 if 0 in notes else -3 if 4 in notes else chord.root
        pitch = key.pitch(step, inst.home)
    else:
        pitch = key.pitch(chord.root, inst.home)
    while pitch > inst.high:
        pitch -= 12
    while pitch < inst.low:
        pitch += 12
    return pitch


def kit_note(kit: str, sound: str) -> int | None:
    """The note a stroke is written on in a kit (KITS), or None where the kit has no such stroke."""
    return KITS.get(kit[4:] if kit.startswith("kit ") else kit, {}).get(sound)


def groove_of(name: str) -> dict:
    return GROOVES[name]
