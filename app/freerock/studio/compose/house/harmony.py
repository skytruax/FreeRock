"""The harmony under the hook: the pad, the chord stabs, and an arpeggio that answers the hook.

Everything that holds the harmony lies under the hook while the hook sounds: a chord's top note is under the lowest note
the hook has while the chord is held (`ceiling`), and where there is no room under it for the chord, the chord is fewer
notes, or rests. The chords move as little as they can from one to the next (`voicing`).

THE PAD holds each chord of the loop for as long as the loop holds it, three or four notes in close position (a hard
song's: the root, its fifth and its octave, a drone), in the middle of a keyboard (C3 up; a hard song's from A2).

THE STABS strike the chord on a figure of their own, off the beat (`STABS`): of a few drawn for the take, the one that
shares fewest strokes with the bass's figure (two parts on one rhythm), then with the hook's. A hard song's stabs are a
root and its fifth with no third, low, except where the instrument is a dub chord's, which has its third (`club.THIRDS`).

THE ARPEGGIO is the chord's notes, up, down, up and down, or round a pedal, in sixteenths (or eighths), from a fifth or so
under the hook's middle. It answers the hook: it plays its figure where the hook rests and is quiet under it, never strikes
with it, and while the hook holds a note nothing of it goes over that note.
"""
from __future__ import annotations

import random

from ... import house
from .material import BAR, Loop

# Where chords are struck in a bar: (sixteenth, how long). Off the beat, as a house record's stabs are.
STABS = (
    ((2, 1), (6, 1), (10, 1), (14, 1)),
    ((2, 2), (6, 2), (10, 2), (14, 2)),
    ((3, 2), (6, 2), (11, 2), (14, 2)),
    ((2, 2), (5, 2), (10, 2), (13, 2)),
    ((3, 1), (6, 2), (11, 1), (14, 2)),
    ((6, 2), (14, 2)),
    ((2, 1), (7, 2), (10, 1), (15, 1)),
)
ARPS = ("up", "down", "updown", "pedal")


def tones_of(loop: Loop, chord: tuple[int, str], spread: str, third: bool = False) -> list[int]:
    """A chord's pitch classes, the root first: its colour's notes, or for an open chord the root and its fifth (and its
    third where `third`)."""
    root = loop.changes.pitch(chord[0], 0) % 12
    if spread == "open":
        steps = (0, 4) + ((2,) if third else ())
    elif third:
        # A dub chord is its triad: the desk finds a chord's root by the fifth over it, and the fifth inside a minor ninth
        # (C and G in F minor nine) would be taken for the root and the chord "given" a third it has (club.with_thirds).
        steps = tuple(step for step in house.COLOURS[chord[1]] if step in (0, 1, 2, 3, 4))
    else:
        steps = house.COLOURS[chord[1]]
    out = [root]
    for step in steps:
        pc = loop.changes.pitch(chord[0] + step, 0) % 12
        if pc not in out:
            out.append(pc)
    return out


def voicing(loop: Loop, chord: tuple[int, str], low: int, cap: int, before: list[int] | None, size: int, spread: str = "close",
            third: bool = False) -> list[int]:
    """A chord's notes between `low` and `cap` (MIDI, both in), `size` of them (fewer where the room is short, none where it
    has no room for two), laid out to move as little as can be from the chord before, and keeping the chord's third where
    it has fewer notes than the chord (`third`: always, as two notes if it must). Close: each note the chord's next over the
    one under it, the bottom note doubled at the octave where the chord has fewer notes than `size`. Open: the root at the
    bottom, its fifth and its octave over it (and its third, where `third`)."""
    pcs = tones_of(loop, chord, spread, third)
    # The chord's third (or what stands for it), which a voicing of fewer notes than the chord has keeps: F, A flat and B
    # flat are not B flat minor seventh.
    third_pc = loop.changes.pitch(chord[0] + house.COLOURS[chord[1]][1], 0) % 12 if spread != "open" or third else None
    best, least = [], 1e9
    for count in range(size, 1, -1):
        for bottom in range(low, min(low + 12, cap + 1)):
            if bottom % 12 not in pcs or (spread == "open" and bottom % 12 != pcs[0]):
                continue
            notes = [bottom]
            pitch = bottom
            while len(notes) < count:
                pitch += 1
                if pitch > cap:
                    break
                if pitch % 12 in pcs and (pitch % 12 not in [each % 12 for each in notes] or len({each % 12 for each in notes}) == len(pcs)):
                    notes.append(pitch)
            if len(notes) < count:
                continue
            if before:
                cost = sum(min(abs(note - old) for old in before) for note in notes) / len(notes) + 0.3 * abs(notes[-1] - before[-1])
            else:
                cost = abs(sum(notes) / len(notes) - (low + min(cap, low + 19)) / 2.0)
            missing = third_pc is not None and third_pc not in {note % 12 for note in notes}
            if missing and third:
                continue                                          # (a dub chord keeps its third, as two notes if it must)
            if missing and count >= 3:
                cost += 12.0
            if cost < least:
                best, least = notes, cost
        if best:
            return best
    return []


def ceiling(hook: list, start: int, end: int, default: int) -> int:
    """The highest a chord may reach from sixteenth `start` to `end` of a phrase: a semitone under the lowest note of the
    hook sounding then (`hook`: (at, length, MIDI note) in the phrase's sixteenths), or `default` where it rests."""
    under = [pitch for at, length, pitch in hook if at < end and at + length > start]
    return min(under) - 1 if under else default


def stab_figure(rng: random.Random, onsets: set[int], bass: set[int]) -> tuple:
    """The stabs' bar: of four figures drawn, the one whose strokes fall least on the bass's (`bass`, sixteenths of its
    figure: two parts on one rhythm), then least on the hook's own (`onsets`, sixteenths of a bar where the hook begins
    notes over its phrase)."""
    drawn = rng.sample(STABS, 4)

    def cost(figure: tuple) -> tuple:
        mine = {at for at, _ in figure}
        return (len(mine & bass) / len(mine | bass), sum(1 for at in mine if at in onsets), drawn.index(figure))
    return min(drawn, key=cost)


def arp_notes(loop: Loop, chord: tuple[int, str], base: int, way: str, every: int, turn: int, top: int) -> list[tuple[int, int, int]]:
    """A bar of the arpeggio on a chord: (sixteenth, how long, MIDI note), its pool the chord's notes from `base` up an
    octave and a half (none over `top`), said `way`, a note every `every` sixteenths; `turn` carries the figure on from the
    bar before, so that it runs across the bar line."""
    pcs = tones_of(loop, chord, "close")
    pool = [pitch for pitch in range(base, min(base + 19, top + 1)) if pitch % 12 in pcs][:6]
    if len(pool) < 2:
        return []
    out = []
    for number, step in enumerate(range(0, BAR, every)):
        at = number + turn
        if way == "up":
            pitch = pool[at % len(pool)]
        elif way == "down":
            pitch = pool[-1 - at % len(pool)]
        elif way == "updown":
            wave = at % (2 * len(pool) - 2)
            pitch = pool[wave if wave < len(pool) else 2 * len(pool) - 2 - wave]
        elif way == "pedal":
            pitch = pool[-1] if at % 2 else pool[(at // 2) % (len(pool) - 1)]
        else:
            pitch = pool[(at * 2) % len(pool)]
        out.append((step, every, pitch))
    return out
