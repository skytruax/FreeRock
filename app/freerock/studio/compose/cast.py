"""Who plays what in a take: chosen after the tunes are written, for these tunes, from the character's own palette.

The players are the ones who will be heard. Where the family is a band's or a company's (`orchestra.band_of`), every name
the palette has is first turned into the instrument that band or company plays it on (`orchestra.sounded`; a band's song
of a character written for the house's sings on the band's own singers and strums on its own strummers), and the choice is
made among those, with their own ranges: nothing is swapped in after the writing, and no note is ever moved into an
instrument's range by itself.

- The tune's singer (`Player`) is one whose range holds the whole theme, a step in from either end, in one octave, with the
  middle of the theme nearest the middle of where its tunes sit (`fit`). The first theme's is drawn from the character's
  leads, the second theme's from the others (its other leads, those who answer under at the moment, the strong voices,
  the pads that can sing), and it sits where the second theme was written to: under the first, or over it.
- A double plays the same tune at the unison or an octave away, whole, in its own range.
- The counter-line's player is in the tenor, under the singer; the harmony is the character's pad; the figure is played by
  one of its plucked or struck voices; the bass by one of its basses; the drums are its kit and its own pitched drums.
- The valley's drone is held by the pad's player, or else by another of the palette's pads or basses, or by the player
  of a line under a tune: one that holds a note as long as it is written, the bowed strings, organs and voices first,
  and never a reed (`orchestra.REEDS`).
- Every choice between players that fit is a draw of the take's own (`stream(fam, take, "cast")`): two takes of a family
  differ because their tunes differ and their draws differ, not by turns of the take's number.
"""
from __future__ import annotations

import random
import statistics
from dataclasses import dataclass

from .. import muse, sounds
from ..orchestra import (INSTRUMENTS, NEARER, REEDS, SETS, SINGERS, SINGS, STRUMMED, STRUMS, SUNG, Family, Instrument,
                         band_of, borrowed, sounded)
from ..theory import Key

# The players a line of the tenor is given to, by preference, where the character's palette has them.
TENOR = ("celli", "cello", "horns", "violas", "viola", "bassoon", "english horn", "clarinet", "trombone", "euphonium",
         "bass clarinet", "tenor sax", "bari sax", "alto sax", "bass flute", "rock organ", "organ", "accordion", "line horns",
         "line euphonium", "choir", "oohs", "full choir", "fuzz viola", "erhu")
# Where a name no range is set down for stands (a band's own sound for an instrument of the house's).
STANDS_FOR = {"clean guitar": "guitar"}
# Plucked, though set down as held (orchestra.INSTRUMENTS): not for the valley's drone.
PLUCKED = ("fretless",)
# Who holds a drone best: the bowed strings, the organs and the voices (a bow or a bellows holds a note as long as it is
# written; a breath does not); the brass and the winds after them.
DRONING = ("celli", "cello", "basses", "violas", "viola", "violins", "violin", "strings", "tremolo", "organ", "choir", "oohs",
           "voice", "pad")


def playable(name: str) -> bool:
    """Whether something is set down to play an instrument (the studio's own sounds, or MuseScore's)."""
    return name.startswith("kit ") or name in sounds.SOUNDS or name in muse.PARTS


def reach(played: str, written: str) -> Instrument:
    """Where an instrument sounds well: its own range, or that of the instrument it plays for."""
    for name in (played, STANDS_FOR.get(played, ""), written, STANDS_FOR.get(written, "")):
        if name in INSTRUMENTS:
            return INSTRUMENTS[name]
    raise KeyError("No range is set down for %r (played for %r)" % (played, written))


@dataclass
class Player:
    """One player of a take: the name the palette has, what plays it, where it sounds well, and the key note (a pitch) it
    counts its line's steps from, where it plays a line."""
    role: str
    written: str
    played: str
    inst: Instrument
    base: int | None = None

    @property
    def name(self) -> str:
        return self.played


def fit(steps: list[int], key: Key, inst: Instrument, margin: int = 1, want: float | None = None) -> int | None:
    """The key note (a pitch) to count a line's steps from on an instrument: of the octaves in which every note of it lies
    in the instrument's range, `margin` semitones in from either end, the one whose middle is nearest the instrument's home
    (or `want`, a pitch the line's middle is wanted near). None where no octave holds the line whole."""
    if not steps:
        return None
    best, least = None, 99.0
    for octave in range(1, 9):
        base = key.tonic + 12 * octave
        pitches = [key.pitch(step, base) for step in steps]
        if min(pitches) < inst.low + margin or max(pitches) > inst.high - margin:
            continue
        middle = statistics.median(pitches)
        cost = abs(middle - (inst.home if want is None else want))
        if cost < least:
            best, least = base, cost
    return best


class Cast:
    """Who plays what in a take (see the module's account)."""

    def __init__(self, fam: Family, take: int, made, rng: random.Random):
        self.fam, self.take, self.ch = fam, take, fam.character
        ch, key = self.ch, fam.key
        self.band = band_of(fam, take)
        self.lent = bool(self.band) and self.band in STRUMS and borrowed(fam)
        self.lent_as: dict[tuple[str, str], str] = {}     # (what each borrowed name is played by in this take: `played`)
        self.rng = rng
        first, second = made.first, made.second
        steps = {"first": [note[2] for note in first.notes], "second": [note[2] for note in second.notes]}
        heavy_band = ch.band and made.riff is not None
        # --- the singers ----------------------------------------------------------------------------------------------
        leads = self.voices(ch.leads, "lead") + (self.voices(("lead guitar",), "lead") if heavy_band else [])
        others = self.voices(tuple(ch.leads) + tuple(ch.under) + tuple(ch.strong) + tuple(pad for pad in ch.pads if pad in SINGERS), "lead")
        self.tune: dict[str, Player] = {}
        # (Over a band's riff a singer whose tune sits over middle C is far likelier: under it, the tune is inside the riff.)
        def over_riff(each: Player) -> float:
            if not heavy_band:
                return 1.0
            base = fit(steps["first"], key, each.inst)
            return 3.0 if base is not None and statistics.median(key.pitch(step, base) for step in steps["first"]) >= 60 else 1.0
        singer = self.choose(leads, steps["first"], key, weights=lambda index, each: (2.0 if index == 0 else 1.0) * over_riff(each)) \
            or self.choose(others, steps["first"], key) or self.choose(others, steps["first"], key, margin=0)
        if singer is None:
            raise ValueError("%s %d: nobody in the palette holds the first theme (%s) whole" % (fam.name, take, ", ".join(ch.leads)))
        self.tune["first"] = singer
        a_middle = statistics.median(key.pitch(step, singer.base) for step in steps["first"])
        lower = material_middle(second) < material_middle(first)
        rest = [each for each in others if each.played != singer.played] or others
        # The second theme where it was written: its middle under the first's (or over it), counted from the same key note.
        base_b = singer.base
        want_b = statistics.median(key.pitch(step, base_b) for step in steps["second"])
        second_singer = None
        for margin in (1, 0):
            pool = []
            for each in rest:
                base = fit(steps["second"], key, each.inst, margin, want=want_b)
                if base is None:
                    continue
                b_middle = statistics.median(key.pitch(step, base) for step in steps["second"])
                if (b_middle <= a_middle - 3) if lower else (b_middle >= a_middle + 3):
                    pool.append(Player("tune", each.written, each.played, each.inst, base))
            if pool:
                second_singer = rng.choice(pool)
                break
        if second_singer is None:
            second_singer = self.choose(rest, steps["second"], key) or self.choose(rest, steps["second"], key, margin=0) or singer
        self.tune["second"] = second_singer
        # --- the harmony first (the line under a tune is not played by the instrument that holds the chords) --------------
        pads = self.voices(ch.pads, "texture")
        sung_by = {self.tune["first"].played, self.tune["second"].played}
        pads = [each for each in pads if each.played not in sung_by] or pads      # (a tune is not sung by the instrument holding its chords)
        self.pad = rng.choice(pads) if pads else None
        self.pad_way = rng.choice(ch.pad_ways)
        # --- doubles and counter-lines ----------------------------------------------------------------------------------
        strong = self.voices(tuple(ch.strong) + tuple(ch.leads), "lead")
        self.double: dict[str, Player | None] = {}
        self.counter: dict[str, Player | None] = {}
        for whose, theme_steps in steps.items():
            sung = self.tune[whose]
            options = []
            for each in strong:
                if each.played == sung.played:
                    continue
                for octave in ((-1, 1, 0) if sung.inst.home >= 64 else (1, -1, 0)):
                    base = sung.base + 12 * octave
                    pitches = [key.pitch(step, base) for step in theme_steps]
                    if each.inst.low + 1 <= min(pitches) and max(pitches) <= each.inst.high - 1:
                        options.append(Player("double", each.written, each.played, each.inst, base))
                        break
            self.double[whose] = rng.choice(options) if options else None
            under = [step for _, _, step, _ in made.under[whose]]
            tenors = self.voices(tuple(name for name in TENOR if name in set(ch.under) | set(ch.strong) | set(ch.leads) | set(ch.pads)
                                       | set(ch.basses)) + tuple(ch.under), "lead")
            tenors = [each for each in tenors if each.played not in (sung.played, getattr(self.double[whose], "played", ""),
                                                                     getattr(self.pad, "played", ""))]
            pool = []
            for each in tenors:
                for base in (sung.base, sung.base - 12):
                    pitches = [key.pitch(step, base) for step in under]
                    if under and each.inst.low + 1 <= min(pitches) and max(pitches) <= each.inst.high - 1:
                        pool.append(Player("counter", each.written, each.played, each.inst, base))
                        break
            self.counter[whose] = rng.choice(pool) if pool else None
        # --- figure, riff, bass, drums -----------------------------------------------------------------------------------
        plucks = self.voices(ch.plucks, "rhythm")
        self.figure = rng.choice(plucks) if plucks else None
        self.riff = self.voice("rhythm guitar", "rhythm") if heavy_band else None
        self.single = self.voice("single guitar", "rhythm") if heavy_band else None
        self.lead_guitar = self.voice("lead guitar", "lead") if ch.band else None
        # (A bass is played by an instrument that reaches the bass's register: where a company plays a plucked bass of the
        # palette on its kalimba or its lyre, the company's own basses' part plays the bass instead.)
        basses = [each for each in self.voices(ch.basses, "bass") if each.inst.low <= 45] \
            or [each for each in self.voices(("basses", "basses slow", "acoustic bass"), "bass") if each.inst.low <= 45]
        if not basses:
            raise ValueError("%s %d: nothing in the palette (%s) reaches the bass's register" % (fam.name, take, ", ".join(ch.basses)))
        self.bass = rng.choice(basses)
        self.kit = sounded(self.band, "kit " + ch.kit)
        self.drums = [each for each in ch.drums if playable(each)]
        # --- the valley's drone (arrange.Song.drone) -----------------------------------------------------------------------
        # Who may hold it: the pad's player, the palette's other pads, its basses, the players of the lines under the tunes;
        # the bowed strings, the organs and the voices first (DRONING). Each one holds a note as long as it is written and
        # is not a reed (2026-11-18, King's Oath's valley: a drone held on the english horn whined over the soft tune,
        # orchestra.REEDS), nor a plucked bass (the fretless is set down as held, but it is the picked bass's own Muse part,
        # and its note dies away). The one humming the valley does not hold it (`arrange.Song.drone`). (No draw: the rest
        # of the cast is as it was.)
        holders = ([self.pad] if self.pad is not None else []) + self.voices(ch.pads, "texture") + self.voices(ch.basses, "texture") \
            + [each for each in (self.counter["first"], self.counter["second"]) if each is not None]
        self.drones: list[Player] = []
        for each in holders:
            if each.inst.held and each.played not in REEDS + PLUCKED and each.played not in {other.played for other in self.drones}:
                self.drones.append(Player("drone", each.written, each.played, each.inst))
        self.drones.sort(key=lambda each: not any(word in each.played for word in DRONING))

    # --- names into players -------------------------------------------------------------------------------------------
    def played(self, written: str, channel: str) -> str:
        """What plays a name of the palette in this take (`sounded`; a borrowed song's singers and strummers the band's
        own, drawn once for the take on a generator of the name's own: every reading of the name is played by the same
        instrument). (2026-12-09: drawn on the cast's generator at every reading, a borrowed name came out as more than one
        instrument in one take, in 56 of 111 borrowed takes sampled, and each reading moved the cast's later draws.)"""
        if self.lent and ((channel == "lead" and written in SUNG) or (channel == "rhythm" and written in STRUMMED)):
            if (written, channel) not in self.lent_as:
                draw = random.Random("compose/lent %s %s/%d/%d" % (channel, written, self.fam.seed, self.take))
                self.lent_as[(written, channel)] = draw.choice(SINGS[self.band] if channel == "lead" else STRUMS[self.band])
            return self.lent_as[(written, channel)]
        if written == "guitar" and self.ch.band and self.band and "clean guitar" in SETS.get(self.band, {}):
            return SETS[self.band]["clean guitar"]          # (a band's plain guitar is its clean electric one: build.write)
        return sounded(self.band, written)

    def voice(self, written: str, channel: str) -> Player | None:
        played = self.played(written, channel)
        if not playable(played):
            return None
        return Player(channel, written, played, reach(played, written))

    def voices(self, names, channel: str) -> list[Player]:
        """The players of some names of the palette, each once (by what plays it), in the palette's order."""
        out, seen = [], set()
        for written in names:
            made = self.voice(written, channel)
            if made is not None and made.played not in seen:
                seen.add(made.played)
                out.append(made)
        return out

    def choose(self, players: list[Player], steps: list[int], key: Key, margin: int = 1, weights=None) -> Player | None:
        """A player that holds a line whole (`fit`), drawn among those that do (by `weights`, given each one's place and
        itself, where some are to be likelier)."""
        pool = []
        for index, each in enumerate(players):
            base = fit(steps, key, each.inst, margin)
            if base is not None:
                pool.append((weights(index, each) if weights else 1.0, Player(each.role, each.written, each.played, each.inst, base)))
        if not pool:
            return None
        return self.rng.choices([player for _, player in pool], [weight for weight, _ in pool])[0]

    def gain(self, played: str) -> float:
        """How much nearer a player soft by nature stands where it plays for a band or a company (orchestra.NEARER)."""
        return NEARER.get(played, 0.0) if self.band else 0.0


def material_middle(theme) -> float:
    total = sum(note[1] for note in theme.notes)
    return sum(note[2] * note[1] for note in theme.notes) / total
