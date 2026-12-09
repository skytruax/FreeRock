"""A take written whole: its material, then its form, then its orchestration."""
from __future__ import annotations

import random

from ..orchestra import Family
from ..theory import Chord
from . import accompany, material


def stream(fam: Family, take: int, what: str) -> random.Random:
    """A generator of the composer's own for one thing it decides: the same family, take and name always draw the same."""
    return random.Random("compose/%s/%d/%d" % (what, fam.seed, take))


class Material:
    """What a take has before any instrument is chosen: its two themes and the line under each."""

    def __init__(self, fam: Family, take: int):
        self.fam, self.take = fam, take
        character, key = fam.character, fam.key
        self.scale = key.scale
        self.unit = 1 if fam.period == 8 else 2
        self.figures = {whose: next(section.chords for section in fam.sections if section.whose == whose)[:fam.period]
                        for whose in ("first", "second")}
        self.chords: dict[str, list[Chord]] = {whose: [key.chord(figure) for figure in figures] for whose, figures in self.figures.items()}
        # The first theme is the busy one where the character is busy, and the second the broad one; or the other way about.
        dense = character.busy >= 0.5
        rng = stream(fam, take, "first theme")
        # Where the first theme lies about its key note: over it, coming home down onto it; or, in some takes, under the
        # octave, coming home up onto that with its high point over it.
        up = rng.choice((0.15, 0.35, 0.6))
        unlike = tuple(earlier_motif(fam, each) for each in range(1, take))
        self.first = material.theme(rng, self.chords["first"], self.scale, fam.metre, fam.beats, self.unit, fam.bpm, dense,
                                    up, rng.randint(1, 4), unlike=unlike)
        # The second theme lies in another register (a fourth to a sixth under the first, or over it), begins on another
        # degree, is broad where the first is busy, and comes home on the rhythm the first drove home on.
        rng = stream(fam, take, "second theme")
        lower = rng.random() < 0.6
        near = self.first.start - rng.randint(3, 5) if lower else self.first.start + rng.randint(3, 4)
        shares = {kind: self.first.rhythms[kind] for kind in ("drive", "approach") if kind in self.first.rhythms}
        second = material.theme(rng, self.chords["second"], self.scale, fam.metre, fam.beats, self.unit, fam.bpm, not dense,
                                0.15 if lower else 0.5, near, avoid=self.first.start, shares=shares, contrast=self.first.motif)
        # ...and lies where it was meant to: its middle a fourth to a sixth under the first's, or a third to a fifth over it,
        # in whichever octave comes nearest that while lying at least a third away from the first and within an octave and
        # a third of it.
        mid, aim = material.middle(self.first), material.middle(self.first) + (-rng.randint(3, 5) if lower else rng.randint(2, 4))
        shifts = [count for count in range(-3, 4) if 2.5 <= abs(material.middle(second) + 7 * count - mid) <= 9.5]
        shift = min(shifts, key=lambda count: abs(material.middle(second) + 7 * count - aim))
        self.second = material.octaves(second, shift)
        self.lower = lower
        self.under = {"first": material.counter(self.first, self.chords["first"], self.scale, fam.metre),
                      "second": material.counter(self.second, self.chords["second"], self.scale, fam.metre)}
        # The accompaniment's own identity: a heavy band's riff; or the figure of the character's manner under each theme,
        # another under the second where the character has two.
        rng = stream(fam, take, "accompaniment")
        kinds = list(character.figures)
        self.riff = accompany.riff(rng, key) if character.band and any(kind in accompany.RIFF_FIGURES for kind in kinds) else None
        # The second theme's own riff, of the first's material (on a generator of its own, so that nothing else drawn here
        # moves): busier under a broad second theme, sparer under a busy one, an octave up where that theme lies higher.
        self.riffs = {"first": self.riff, "second": accompany.second_riff(stream(fam, take, "second riff"), self.riff, busier=dense,
                                                                          higher=not lower) if self.riff else None}
        plain_kinds = [kind for kind in kinds if kind not in accompany.RIFF_FIGURES] or ["strum" if character.band else "arp"]
        rng.shuffle(plain_kinds)
        self.figure = {"first": accompany.figure(rng, plain_kinds[0], fam.metre),
                       "second": accompany.figure(rng, plain_kinds[1 % len(plain_kinds)], fam.metre)}
        if self.figure["second"] == self.figure["first"]:
            self.figure["second"] = accompany.figure(rng, "toll" if plain_kinds[0] != "toll" else "pulse", fam.metre)
        # How the bass goes under each theme: the busier theme over a busier bass, and where the band plays its riff, on it.
        ways = ["root", "fifths", "octaves"]
        rng.shuffle(ways)
        self.bass_way = {"first": ways[0], "second": ways[1]}

    def theme(self, whose: str) -> material.Theme:
        return self.first if whose == "first" else self.second


_MOTIFS: dict[tuple[str, int, int], material.Motif] = {}


def earlier_motif(fam: Family, take: int) -> material.Motif:
    """The first theme's motif of an earlier take of the family: a take's motif is never one of those."""
    key = (fam.name, fam.seed, take)
    if key not in _MOTIFS:
        _MOTIFS[key] = Material(fam, take).first.motif
    return _MOTIFS[key]
