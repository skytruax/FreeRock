"""A House take written whole: its players, its arc over the family's sections, every layer laid bar by bar, and what the
desk is handed (`Song.heard`: the same `club.Heard` the old writer's notes were taken down as).

THE PLAYERS (`Song.cast`) are chosen from the act's own instruments (club.ACTS; House's own, from the palette): the big
lead of the drops, the soft lead of the themes, the breakdowns and the rises, the second synth that joins the drops (an
octave over the hook, or under it where over would pass C6), the chords' instrument (stabs, or an arpeggio where the hook
is sung and the instrument is not a stab), the bass and the pad. Every line is written in its player's range, whole: a
lead's phrase is moved by whole octaves where its player does not reach it (a statement at a time before a phrase is moved
two octaves; a statement no octave holds is not played), the chords and the pad are voiced inside the instrument's reach;
nothing is folded afterwards (`club.reached` leaves every note where it is, and a dub chord has its third as written).
Where an act's soft voice sings in the bass's own register (a contrabass flute, under E3), the chords keep their own
register over it, as strings over a cello's tune: there is no room under it.

THE ARC (`Song.plan`) is one curve over the family's own sections, rising to one moment, the last drop:

    open       the groove set: the kick and the hats, the bass from the half, filtered
    theme      the build: one layer more every eight bars (the backbeat first, then the chords, the hook in the soft voice
               and the pad, in an order of the take's own), the filters opening
    rise       a breakdown before the drop (no kick: the pad, the hook, the chords filtered, a held bass), then the build:
               a roll and a riser, the bass in eighths on the root, the chords rolling into the drop, the last beat left
               empty; a hard song's: the floor tom on the beat and half a bar of nothing
    moment     the drop: everything; the second synth joins at its half (from its second eight bars in a later drop),
               the second percussion and, in the last, a ride; a long drop drops out for a bar before its last eight
    theme      the breakdown (the second theme): no kick, the pad and the hook's development alone, the arpeggio coming in
               at its half, the bass held under its last bars
    close      the layers leave in the reverse of the order they came in, the kick last
A fight does not break down: its second theme is the floor (the kick, the bass, the hats and the hook's development). A
calm song (an inn, a camp, a night) has no roll, no riser that blares, no second synth over its tune and no ride, and its
pad comes first and leaves last. A theme that leads straight into a drop (the forms with no rise) builds over its last
bars as a rise does.

Something is added, taken away or changed at least every eight bars: the layers come and go on the eights, the kick
leaves the last beat of each eighth bar for a fill (from the half bar every sixteenth), the hats turn to their other figure
every second sixteen bars, the bass to its second figure at a long part's half and a run into each ninth bar, the
arpeggio turns its way every eight bars.

PLAYING. How hard a note is follows the section's energy (`Bar.energy`) and the part's role; the hook swells through each
statement to its high point and through each phrase to its third statement; the drums lean on the off-beat; the pad
swells through each phrase. How bright a part is (its low-pass at the desk) opens across a build and a rise, stands open
at a drop, is shut in a breakdown and closes through the close.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass, field

from .... import forever
from ... import club, house
from ...orchestra import INSTRUMENTS
from . import groove as section_groove
from . import harmony, material
from .material import BAR, PHRASE

EDITION = 1
NAME = "compose"
# How much is going on through each part of the story, from its first bar to its last (0 to 1), by the kind of song.
ARCS = {
    "walk": {"open": (0.25, 0.4), "build": (0.45, 0.72), "groove": (0.6, 0.75), "breakdown": (0.3, 0.45), "breath": (0.35, 0.42),
             "floor": (0.62, 0.7), "rise down": (0.38, 0.42), "rise": (0.5, 0.97), "drop": (0.76, 0.82), "last": (0.92, 1.0), "close": (0.72, 0.15)},
    "storm": {"open": (0.4, 0.55), "build": (0.6, 0.78), "groove": (0.66, 0.8), "breakdown": (0.34, 0.48), "breath": (0.38, 0.45),
              "floor": (0.66, 0.74), "rise down": (0.42, 0.46), "rise": (0.55, 0.98), "drop": (0.77, 0.83), "last": (0.94, 1.0), "close": (0.8, 0.3)},
    "fight": {"open": (0.6, 0.75), "build": (0.74, 0.85), "groove": (0.76, 0.86), "breakdown": (0.5, 0.6), "breath": (0.5, 0.55),
              "floor": (0.66, 0.74), "rise down": (0.6, 0.62), "rise": (0.6, 1.0), "drop": (0.78, 0.84), "last": (0.95, 1.0), "close": (0.86, 0.5)},
    "calm": {"open": (0.2, 0.34), "build": (0.38, 0.55), "groove": (0.45, 0.58), "breakdown": (0.28, 0.38), "breath": (0.3, 0.36),
             "floor": (0.4, 0.5), "rise down": (0.34, 0.38), "rise": (0.42, 0.62), "drop": (0.58, 0.64), "last": (0.72, 0.8), "close": (0.55, 0.12)},
}
# The layers, by channel.
CHANNEL = {"big": "lead", "soft": "lead", "late": "lead", "stabs": "rhythm", "arp": "rhythm", "bass": "bass", "pad": "texture"}
DRUM_LAYERS = ("kick", "back", "hats", "open", "perc1", "perc2", "ride")
# How loud each part plays where it is loudest, as the old writer's levels (the desk sets every voice against the others of
# its channel by these, and rides each four bars by them).
LEVEL = {"big": 0.62, "soft": 0.44, "late": 0.4, "stabs": 0.2, "arp": 0.22, "bass": 0.5, "pad": 0.2}
# What a last drop is given, in turn, where the arc as the sheet carries it would not rise to it (`arc_faults`, club.write
# asks): 1, the hats open (the open hat on the off-beat, which a calm song's drops are not given); 2, both of the place's
# percussion figures through it as well, where the drops take turns with them; 3, the chords' other voice comes in too
# (stabs over the arpeggio). Nothing is taken out of a drop before it.
# (2026-12-10: a calm song's drops carry the same layers, so its last drop stood no more than a fiftieth over its first, or
# under it, in 21 of 132 takes of inns and camps read and one of 77 nights'; and a drop before the last has a block of turned
# hats the last never has, where Pressure Drop's busiest eight bars were.)
LIFTS = ("", "the hats open", "the hats open and both percussion figures stay",
         "the hats open, both percussion figures stay and the chords' other voice comes in")
STAB_LIKE = ("stab", "brass", "piano", "keys", "pluck", "string", "marimba", "harp", "oud", "bell", "glass")
ARP_LIKE = ("pluck", "harp", "bell", "glass", "marimba", "string", "oud", "keys", "piano", "stab", "brass")
PAD_FLOOR = {False: 48, True: 40}               # the pad's lowest note: C3, a hard song's drone from E2
STAB_FLOOR = {False: 52, True: 43}              # the stabs': E3; a hard song's, a root and its fifth under its riff, from G2 (on a figure off the bass's)
TOP_LEAD = 93                                   # no lead note over A6
LATE_TOP = 84                                   # ...and the second synth's octave over the hook no higher than C6 (else it goes under)
BASS_TUNE = 52                                  # a tune's note under E3 is in the bass's own register: the chords keep theirs (`Song.ceiling`)


@dataclass
class Bar:
    """One bar of a song as the arrangement has it."""
    at: int                                     # the bar of the song
    story: str                                  # its part of the story (forever.STORY)
    part: str                                   # what the arrangement makes of it: open, build, groove, rise, drop, breakdown, breath, floor, close
    inside: int                                 # the bar of its section
    count: int                                  # its section's bars
    first: int                                  # its section's first bar
    energy: float
    half: str                                   # which of the hook's phrases this half of the song says
    layers: set = field(default_factory=set)
    drop: int = -1                              # which drop it is in, counted from 0
    last_drop: bool = False
    building: float = -1.0                      # how far through a build into a drop (0 to 1), or -1 outside one
    dropped_out: bool = False                   # a long drop's bar of silence before its last eight
    hats: str = "groove"                        # the hats' figure: tick, groove, drop, turned
    bass: str = "first"                         # the bass's way: first, second, held, eighths

    @property
    def fill(self) -> bool:
        """The last bar of each eight of a groove, and of a section of four (a build's last bar has its own way into the
        drop: its breath)."""
        return (self.inside % 8 == 7 or (self.inside == self.count - 1 and self.count % 8)) and self.building < 0


def arc_faults(parts: dict, form: list[dict]) -> list[str]:
    """Where a sheet's arc does not rise to one moment, the last drop (an empty list where it does). How much is going on in
    each bar is read off the parts as the sheet carries them (`parts`: by channel, each part's notes with their start and
    length in beats and how loud; each drum its own part): over every part, the loudest note sounding in that bar. The
    eight bars with the most going on are in the last drop; the last drop has more going on than the first (by a
    fiftieth); the first theme less than the first drop; a breakdown less than six tenths of the last drop."""
    bars = sum(int(section["bars"]) for section in form)
    level = [0.0] * bars
    for channel, voices in parts.items():
        for voice in voices.values():
            loudest: dict[int, float] = {}
            for note in voice.notes:
                first = int(note.start // 4.0)
                last = first if channel == "drums" else int((note.start + max(note.length, 0.01) - 1e-6) // 4.0)
                for bar in range(first, min(last, bars - 1) + 1):
                    loudest[bar] = max(loudest.get(bar, 0.0), note.loud)
            for bar, loud in loudest.items():
                level[bar] += loud
    drops = [section for section in form if section["story"] == "moment"]
    if not drops or bars < 8:
        return []
    mean = lambda section: sum(level[section["first"]:section["first"] + section["bars"]]) / section["bars"]      # noqa: E731
    out = []
    _, at = max((sum(level[k:k + 8]), k) for k in range(bars - 7))
    last = drops[-1]
    if not last["first"] <= at + 4 < last["first"] + last["bars"]:
        out.append("busiest: bars %d to %d, not in the last drop (%d to %d)" % (at + 1, at + 8, last["first"] + 1, last["first"] + last["bars"]))
    if len(drops) > 1 and not mean(last) >= 1.02 * mean(drops[0]):
        out.append("last drop: %.3f against the first's %.3f" % (mean(last), mean(drops[0])))
    theme = next((section for section in form if section["story"] == "theme"), None)
    if theme is not None and not mean(theme) < mean(drops[0]):
        out.append("theme: the first %.3f against the first drop's %.3f" % (mean(theme), mean(drops[0])))
    for section in form:
        if section.get("breakdown") and not mean(section) < 0.6 * mean(last):
            out.append("breakdown at bar %d: %.3f against the last drop's %.3f" % (section["first"] + 1, mean(section), mean(last)))
    return out


_HOOKS: dict[tuple[str, int], material.Hook] = {}


def palette_of(fam: house.Family) -> dict:
    return house.grim(house.PALETTES[fam.palette]) if fam.name in house.GRIM else house.PALETTES[fam.palette]


def hook_of(fam: house.Family, take: int) -> material.Hook:
    """A take's hook (kept, since a later take of the family is written unlike every earlier one)."""
    key = (fam.name, take)
    if key not in _HOOKS:
        unlike = tuple(hook_of(fam, each) for each in range(1, take))
        _HOOKS[key] = material.write_hook(fam, take, palette_of(fam), unlike)
    return _HOOKS[key]


class Song:
    """One House take written whole. What club's desk reads of it is what it read of the old writer's `house.Take`:
    `sections`, `broken`, `seed`, `changes`, `meta()`, `frames`, `kick`, `hammered`, and its notes as `heard()`. `hook`:
    the take's hook where it is given (an old song's own, reworked: studio.rework); else the composer writes it."""

    def __init__(self, fam: house.Family, take: int, hook: material.Hook | None = None, lift: int = 0):
        self.family, self.take = fam, take
        self.lift = lift                    # what the last drop is given that the drops before it lack (LIFTS)
        self.palette = palette_of(fam)
        self.loop = material.Loop(fam)
        self.changes = self.loop.changes
        self.seed = fam.seed * 7 + take
        self.kick = house.KICKS[fam.groove]
        self.calm = fam.role in house.CALM_ROLES
        self.fight = fam.hard
        self.low = bool(self.palette.get("low"))
        self.kind = "calm" if self.calm else "fight" if self.fight else "storm" if fam.role == "storm" else "walk"
        self.sections: list[tuple[str, int, int]] = []
        first = 0
        for story, count in fam.story:
            self.sections.append((story, first, count))
            first += count
        self.bars = first
        themes = [at for story, at, _ in self.sections if story == "theme"]
        self.breakdowns = frozenset(themes[1:2]) if len(themes) > 1 and not self.fight else frozenset()
        self.breaths = frozenset(themes[2:3]) if fam.form == "thrice" and not self.fight else frozenset()
        self.step_s = 60.0 / fam.bpm / 4.0
        self.frames = int(round(self.bars * house.RATE * 240.0 / fam.bpm)) + int(round(house.POST_S * house.RATE))
        self.scene = None
        self.act = club.act_of(fam, take)
        self.hook = hook if hook is not None else hook_of(fam, take)
        self.groove = section_groove.groove(fam, take, self.palette, material.stream(fam, take, "groove"))
        self.notes: dict[tuple[str, str, str], list] = defaultdict(list)
        self.hits: list[tuple[str, str, float, float, float]] = []
        self.airs: list = []
        self.cast()
        self.plan()
        self.write()

    # --- what club's desk reads ------------------------------------------------------------------------------------------
    @property
    def hammered(self) -> bool:
        """The desk plays this writer's lead strokes nearly even (club.HAMMERED): their accents are written here."""
        return True

    def broken(self, story: str, first: int) -> bool:
        """Whether a section is a breakdown: the second theme (and a third wave's breath), with no kick."""
        return story == "theme" and (first in self.breakdowns or first in self.breaths)

    def meta(self) -> dict:
        with house.at(self.family.bpm):
            return house.meta_of(self.family, self.take, self.sections, self.seed)

    def heard(self) -> club.Heard:
        """Every note and stroke of the take as the desk takes them down (`club.Heard`): notes by (channel, the writer's
        table, its sound) as (seconds, seconds long, MIDI note, how loud, pan, how bright), the strokes, and the air."""
        heard = club.Heard()
        for key, notes in sorted(self.notes.items()):
            heard.notes[key] = sorted(notes)
        heard.hits = sorted(self.hits, key=lambda hit: (hit[2], hit[0]))
        heard.airs = sorted(self.airs, key=lambda air: air.at)
        return heard

    # --- the players -------------------------------------------------------------------------------------------------------
    def cast(self) -> None:
        """Who plays what: the writer's names for each part (the desk's tables, club.PLAYED), and what each is played by in
        this take's act (club.played), with the instrument's range where it has one."""
        fam, palette = self.family, self.palette
        rng = material.stream(fam, self.take, "players")
        kind = self.hook.kind
        if kind == "riff":
            big, soft = rng.choice(("saw", "super")), rng.choice(("pluck", "glass"))
        else:
            names = list(palette["lead"])
            chosen = names[rng.randrange(len(names))]
            gentle = names[(names.index(chosen) + 1) % len(names)]
            weight = house.LEAD_WEIGHT
            big, soft = (chosen, gentle) if weight.get(chosen, 1) >= weight.get(gentle, 1) else (gentle, chosen)
        late = "super" if big != "super" else "saw"
        if soft in (big, late):
            soft = next(each for each in ("hollow", "pluck", "glass", "whistle", "keys") if each not in (big, late))
        self.names = {"big": ("lead", big), "soft": ("lead", soft)}
        if not self.calm:
            self.names["late"] = ("lead", late)
        styles = palette["keys_style"]
        keys = list(palette["keys"])
        # The chords' instrument plays stabs or an arpeggio, not both: an arpeggio where the hook is sung, the place has
        # one and the instrument is not a stab; stabs under a riff (which is an arpeggio of its own), under a low tune (the
        # arpeggio would be down in the bass), where the place has only stabs, and on a stab.
        self.dub = "dub" in styles and rng.random() < 0.5
        stab = min(keys, key=lambda each: (STAB_LIKE.index(each) if each in STAB_LIKE else 99, rng.random()))
        arp = min((each for each in keys if each != stab or len(keys) == 1), key=lambda each: (ARP_LIKE.index(each) if each in ARP_LIKE else 99, rng.random()))
        arp_played = club.played("keys", arp, self.act, self.seed)
        self.has_arp = kind == "sung" and not self.low and any(style in ("arp", "broken", "strum") for style in styles) and "stab" not in arp_played
        self.has_stabs = not self.has_arp
        if self.has_stabs:
            self.names["stabs"] = ("keys", stab)
        if self.has_arp:
            self.names["arp"] = ("keys", arp)
        basses = [each for each in palette["bass"] if not (self.act and each == "sub")] or ["saw"]
        self.names["bass"] = ("bass", rng.choice(basses))
        self.names["pad"] = ("pad", rng.choice(list(palette["pad"])))
        # The chords' other voice, for a last drop given it (LIFTS): stabs where the take has an arpeggio. (Where it has
        # stabs it has no arpeggio to bring in: that is when the arpeggio's rule above refuses one.)
        self.other_keys = ""
        if self.lift >= 3 and self.has_arp:
            self.names["stabs"], self.other_keys = ("keys", stab), "stabs"
        self.players: dict[str, str] = {}
        self.reach: dict[str, tuple[int, int]] = {}
        for layer, (table, sound) in self.names.items():
            part = layer if layer in ("big", "soft", "late") else ""
            written = club.played(table, sound, self.act, self.seed, part)
            self.players[layer] = written
            inst = INSTRUMENTS.get(written)
            self.reach[layer] = (inst.low, inst.high) if inst is not None else (0, 127)
        # The third of an open chord where its instrument is a dub chord's (club.THIRDS: it rings out of the key without one).
        self.thirds = self.players.get("stabs") in club.THIRDS
        self.arp_way = rng.choice(harmony.ARPS)
        self.arp_way_two = rng.choice([each for each in harmony.ARPS if each != self.arp_way])
        self.arp_every = 2 if "broken" in styles and not ("arp" in styles and rng.random() < 0.5) else 1
        self.roll = rng.choice(("snare", "clap", "crack"))
        self.climb = rng.random() < 0.66 and not self.low
        # The order the layers of the build come in after the backbeat.
        self.order = rng.choice((("keys", "soft", "pad"), ("keys", "pad", "soft"), ("pad", "keys", "soft")))

    # --- the arc --------------------------------------------------------------------------------------------------------------
    def plan(self) -> None:
        """Every bar's part, energy and layers (see the module's account)."""
        fam = self.family
        arc = ARCS[self.kind]
        drops = [at for story, at, _ in self.sections if story == "moment"]
        second_from = min(self.breakdowns) if self.breakdowns else (drops[-1] + next(count for story, at, count in self.sections if at == drops[-1]) // 2
                                                                     if len(drops) == 1 else drops[-1])
        themes = [at for story, at, _ in self.sections if story == "theme"]
        self.entered: list[str] = []                       # the order the layers came in, for the close to reverse
        out: list[Bar] = []
        for index, (story, first, count) in enumerate(self.sections):
            after = self.sections[index + 1][0] if index + 1 < len(self.sections) else ""
            if story == "open":
                part = "open"
            elif story == "theme":
                part = "breakdown" if first in self.breakdowns else "breath" if first in self.breaths else "floor" if self.fight and first != themes[0] \
                    else "build" if first == themes[0] else "groove"
            elif story == "rise":
                part = "rise"
            elif story == "moment":
                part = "drop"
            else:
                part = "close"
            for inside in range(count):
                along = inside / max(count - 1, 1)
                bar = Bar(first + inside, story, part, inside, count, first, 0.0, "second" if first + inside >= second_from else "first")
                if part == "drop":
                    bar.drop = drops.index(first)
                    bar.last_drop = first == drops[-1]
                    low, high = arc["last" if bar.last_drop else "drop"]
                    if len(drops) > 2 and 0 < bar.drop < len(drops) - 1:
                        low, high = (arc["drop"][1], (arc["drop"][1] + arc["last"][0]) / 2.0)
                    bar.energy = low + (high - low) * along
                    bar.dropped_out = count >= 32 and inside == count - 9 and not self.calm
                elif part == "rise":
                    down = self.down_bars(count)
                    if inside < down:
                        low, high = arc["rise down"]
                        bar.energy = low + (high - low) * inside / max(down, 1)
                    else:
                        low, high = arc["rise"]
                        bar.building = (inside - down) / max(count - down, 1)
                        bar.energy = low + (high - low) * bar.building ** 1.6
                else:
                    low, high = arc[part]
                    bar.energy = low + (high - low) * along
                # A theme that leads straight into a drop builds over its last bars, as a rise does.
                if story == "theme" and after == "moment" and count >= 8 and inside >= count - 4:
                    bar.building = (inside - (count - 4)) / 4.0
                out.append(bar)
        self.plan_bars = out
        self.layers()

    def down_bars(self, count: int) -> int:
        """How many of a rise's first bars are a breakdown before its build: half of a rise of eight bars or more; none of
        a hard song's, whose rise is the floor tom coming nearer all the way (it does not give its riff away to a breakdown)."""
        if self.low and not self.calm:
            return 0
        return count // 2 if count >= 8 else 0

    def layers(self) -> None:
        """Which layers play in every bar (see the module's account)."""
        has = {"kick": bool(self.kick), "keys": self.has_stabs or self.has_arp}
        perc = self.groove.perc
        ride = "ride" not in perc and not self.calm
        bars = self.plan_bars
        entered: list[str] = []

        def enter(*names: str) -> None:
            for name in names:
                if name not in entered:
                    entered.append(name)
        for bar in bars:
            layers: set[str] = set()
            part, inside, count = bar.part, bar.inside, bar.count
            block = inside // 8
            if part == "open":
                if self.calm:
                    layers |= {"pad"}
                    if inside >= count // 2:
                        layers |= {"keys"}
                    enter("pad", "keys")
                else:
                    layers |= {"kick", "hats"}
                    if inside >= (count // 2 if count >= 8 else 0):
                        layers.add("bass")
                    enter("kick", "hats", "bass")
                bar.hats = "tick"
            elif part in ("build", "groove"):
                if self.calm:
                    order = ("hats", "bass", "soft", "kick")
                    blocks = max((count + 7) // 8, 1)
                    present = {"pad", "keys"} | set(order[:max(1, round((block + 1) * len(order) / blocks))])
                    if part == "groove":
                        present = {"pad", "keys", "hats", "bass", "soft", "kick"}
                    layers |= present | {"back"} if "kick" in present else present
                    if block >= 1 or part == "groove":
                        layers.add("perc1")
                    enter(*[each for each in order if each in present], "back", "perc1")
                    bar.hats = "groove"
                else:
                    sequence = [("back",), (self.order[0],), (self.order[1],), (self.order[2], "perc1", "open")]
                    blocks = max((count + 7) // 8, 1)
                    if part == "groove":
                        steps = sequence
                    elif blocks >= len(sequence):
                        steps = sequence[:block + 1]
                    else:
                        # Fewer eights than entries: they come in more than one at a time, all of them by the last eight.
                        share = math.ceil(len(sequence) * (block + 1) / blocks)
                        steps = sequence[:share]
                    layers |= {"kick", "hats", "bass"}
                    for step in steps:
                        layers |= set(step)
                        enter(*step)
                    bar.hats = "groove"
                    if (part == "groove" and block >= 1) or (part == "build" and block >= 4):
                        layers.add("perc2")
                    bar.bass = "second" if inside >= count // 2 and count >= 16 else "first"
            elif part == "rise":
                down = self.down_bars(count)
                if inside < down:
                    layers |= {"pad", "soft", "keys"} | ({"kick", "hats"} if self.fight else set())
                    layers.add("bass")
                    bar.bass = "held" if not self.fight else "first"
                    bar.hats = "tick"
                else:
                    layers |= {"pad", "soft", "keys", "bass"}
                    if self.calm:
                        bar.bass = "held"
                    else:
                        layers.add("hats")
                        bar.hats = "tick"
                        bar.bass = "eighths"
                        if self.fight and bar.building < 0.5:
                            layers.add("kick")
            elif part == "drop":
                layers |= {"kick", "back", "hats", "perc1", "bass", "pad", "keys", "big"}
                if not self.calm:
                    layers.add("open")
                later = bar.drop > 0
                turn = (block + (1 if later else 0)) % 3
                layers.discard("perc1")
                if turn != 2:
                    layers.add("perc1")
                if turn != 0:
                    layers.add("perc2")
                if "late" in self.names and (inside >= (8 if later else count // 2)):
                    layers.add("late")
                if ride and bar.last_drop and inside >= count // 2:
                    layers.add("ride")
                if bar.last_drop and self.lift >= 1:
                    layers.add("open")                       # the hats open (the off-beat open hat a calm drop is not given)
                if bar.last_drop and self.lift >= 2:
                    layers |= {"perc1", "perc2"}             # both of the place's figures, not turning
                if bar.last_drop and self.lift >= 3:
                    layers.add("other keys")                 # the chords' other voice comes in
                bar.hats = "turned" if (inside // 16) % 2 == 1 and not bar.last_drop else "drop"
                bar.bass = "second" if (count >= 16 and inside >= count // 2) else "first"
                if bar.dropped_out:
                    layers = {"back", "hats"}
            elif part == "breakdown":
                layers |= {"pad", "soft"}
                if inside >= (8 if count >= 16 else count // 2):
                    layers.add("keys")
                if count >= 16 and inside >= count - 8:
                    layers.add("bass")
                    bar.bass = "held"
                if count >= 16 and inside >= count - 4:
                    layers.add("hats")
                    bar.hats = "tick"
            elif part == "breath":
                layers |= {"pad", "soft"} | ({"keys"} if inside >= count // 2 else set())
            elif part == "floor":
                layers |= {"kick", "back", "hats", "perc1", "bass", "soft"}
                bar.hats = "turned" if block % 2 else "groove"
                bar.bass = "second"
            bar.layers = {each for each in layers if has.get(each, True)}
        self.entered = entered
        # The close: what played as the last drop ended (but the drop's own voices) leaves in the reverse of the order it
        # came in, the kick last; the soft voice says the hook's answer as the close begins.
        last_drop = max((bar for bar in bars if bar.part == "drop"), key=lambda bar: bar.at, default=None)
        ending = (last_drop.layers if last_drop else set()) - {"big", "late", "ride", "perc2", "open"}
        for story, first, count in self.sections:
            if story != "close":
                continue
            present = [each for each in reversed(entered) if each in ending or each in ("pad", "soft", "keys")]
            present = [each for each in present if has.get(each, True)]
            leaving = {}
            for number, name in enumerate(present):
                leaving[name] = max(1, round((number + 1) * count / (len(present) + 0.5)))
            if "kick" in leaving and not self.calm:
                leaving["kick"] = count - 1
            for inside in range(count):
                bar = bars[first + inside]
                bar.layers = {name for name, until in leaving.items() if inside < until}
                if "soft" in bar.layers and inside >= 4:
                    bar.layers.discard("soft")
                bar.hats = "tick" if inside >= count // 2 else "groove"
                bar.bass = "first" if "kick" in bar.layers else "held"

    # --- writing ----------------------------------------------------------------------------------------------------------
    def at_s(self, sixteenth: float) -> float:
        """When a sixteenth of the song sounds, in seconds: the off sixteenths come late by the family's swing."""
        late = self.family.swing * self.step_s if float(sixteenth).is_integer() and int(sixteenth) % 2 == 1 else 0.0
        return sixteenth * self.step_s + late

    def put(self, layer: str, sixteenth: float, length: float, pitch: int, level: float, bright: float, pan: float = 0.0) -> None:
        table, sound = self.names[layer]
        low, high = self.reach[layer]
        if not low <= pitch <= high:
            raise ValueError("%s/%d: the %s (%s) cannot play %d (%d to %d): a line was not written in its range" % (
                self.family.name, self.take, layer, self.players[layer], pitch, low, high))
        self.notes[(CHANNEL[layer], table, sound)].append((self.at_s(sixteenth), length * self.step_s, float(pitch), level, pan, min(max(bright, 0.05), 1.0)))

    def strike(self, drum: str, sixteenth: float, level: float, pan: float = 0.0, rng: random.Random | None = None) -> None:
        when = self.at_s(sixteenth)
        if rng is not None and drum not in club.KICKS:
            when += rng.gauss(0.0, 0.0015)
            level *= 1.0 + rng.gauss(0.0, 0.03)
        self.hits.append((drum, self.family.kit, max(when, 0.0), max(level, 0.01), pan))

    def write(self) -> None:
        self.write_leads()
        self.write_drums()
        self.write_bass()
        self.write_pad()
        self.write_keys()
        self.write_airs()

    # --- the hook ---------------------------------------------------------------------------------------------------------
    def write_leads(self) -> None:
        """The hook's phrases, by whichever lead plays each bar: the soft voice outside the drops, the big one in them, the
        second synth an octave over it (under it where it would go over C6 or out of its player's reach) where it joins.
        Each phrase is moved by whole octaves into its player's reach, whole (a statement at a time where it must)."""
        hook = self.hook
        written: dict[str, list] = defaultdict(list)            # layer -> (sixteenth, length, step, loud, bright, energy)
        for bar in self.plan_bars:
            for layer in ("soft", "big", "late"):
                if layer not in bar.layers or layer not in self.names:
                    continue
                phrase = hook.phrase(bar.half)
                start = (bar.first + (bar.inside // PHRASE) * PHRASE) * BAR
                for at, length, step, loud in phrase:
                    if at // BAR != bar.inside % PHRASE:
                        continue
                    if bar.building >= 0 and bar.inside == bar.count - 1 and at % BAR + length > (8 if self.low else 12):
                        continue                                 # the breath before the drop
                    if bar.part == "close":
                        continue
                    written[layer].append((start + at, length, step, loud, bar))
                if bar.part == "close" and layer == "soft" and bar.inside == 0:
                    answer = material.fit(hook, hook.answer, self.loop, 0, own_bar=PHRASE - hook.bars)
                    for at, length, step, loud in answer:
                        if at // BAR < bar.count:
                            written[layer].append((bar.at * BAR + at, length, step, loud, self.plan_bars[bar.at + at // BAR]))
        for layer, notes in written.items():
            if not notes:
                continue
            # Each phrase (the eight bars of a section it is said in) in the octave its player holds it whole in: the one it
            # was written in (an octave over it for the second synth) where it can, else the nearest to the phrase before.
            low, high = self.reach[layer]
            high = min(high, TOP_LEAD if layer != "late" else LATE_TOP)
            base = 12 if layer == "late" else 0
            phrases: dict[tuple[int, int], list] = defaultdict(list)
            for note in notes:
                bar = note[4]
                phrases[(bar.first, bar.inside // PHRASE)].append(note)
            shifts: dict[int, int] = {}                      # the shift of each note, by where it begins
            before = base
            for key in sorted(phrases):
                # A phrase is moved whole, within an octave of where it was written; where it cannot be, a statement at a
                # time; and only then further (a contrabass flute's tune two octaves down rather than its statements one).
                whole = hook.bars * BAR
                statements = [[note for note in phrases[key] if note[0] // whole == each] for each in sorted({note[0] // whole for note in phrases[key]})]
                if self.fits(phrases[key], low, high, base, 12):
                    groups = [phrases[key]]
                elif all(self.fits(group, low, high, base, 12) for group in statements):
                    groups = statements
                elif self.fits(phrases[key], low, high, base, 48):
                    groups = [phrases[key]]
                else:
                    groups = statements
                for group in groups:
                    pitches = [self.loop.pitch(step) for _, _, step, _, _ in group]
                    options = sorted((base + 12 * octave for octave in range(-3, 4) if layer != "late" or base + 12 * octave != 0),
                                     key=lambda shift: (abs(shift - before), abs(shift - base), shift < base))
                    shift = next((each for each in options if low <= min(pitches) + each and max(pitches) + each <= high), None)
                    if shift is None:
                        continue                                 # a statement no octave of its player holds is not played
                    for note in group:
                        shifts[note[0]] = shift
                    before = shift
            peak_of = {}
            for at, length, step, loud, bar in notes:
                if at not in shifts:
                    continue
                pitch = self.loop.pitch(step) + shifts[at]
                statement = at // (hook.bars * BAR)
                if statement not in peak_of:
                    said = [each for each in notes if each[0] // (hook.bars * BAR) == statement]
                    peak_of[statement] = max(said, key=lambda each: (each[2], -each[0]))[0]
                peak = peak_of[statement]
                # The hook swells to its high point and eases after it; a phrase swells to its third statement.
                toward = 0.9 + 0.1 * min(max(1.0 - (peak - at) / (hook.bars * BAR), 0.0), 1.0) if at <= peak else 1.0 - 0.06 * min((at - peak) / 8.0, 1.0)
                place = ((at // BAR) % PHRASE) // max(hook.bars, 1)
                phrase_swell = (0.94, 0.97, 1.0, 0.95)[min(place, 3)] if hook.bars == 2 else (0.96, 1.0)[min(place, 1)]
                level = LEVEL[layer] * (0.7 + 0.3 * bar.energy) * loud * toward * phrase_swell
                bright = {"soft": 0.42 + 0.3 * bar.energy, "big": 1.0, "late": 0.95}[layer]
                if bar.part in ("breakdown", "breath"):
                    bright = 0.4 + 0.2 * bar.inside / max(bar.count - 1, 1)
                elif bar.building >= 0:
                    bright = 0.45 + 0.55 * bar.building
                tight = length if length >= 6 else length * 0.95
                self.put(layer, at, tight, pitch, level, bright)
        # Where the hook sounds, for the chords and the pad to keep under it: (sixteenth, length, MIDI note) of the soft
        # voice and the big one.
        self.sounding = [note for layer in ("soft", "big") if layer in self.names for note in self.notes_at(layer)]
        lows = [pitch for _, _, pitch in self.notes_at("big") if pitch >= BASS_TUNE] or [pitch for _, _, pitch in self.sounding if pitch >= BASS_TUNE]
        self.room = (min(lows) - 1) if lows else (64 if not self.low else 52)

    def fits(self, notes: list, low: int, high: int, base: int = 0, most: int = 48) -> bool:
        """Whether a whole octave no further than `most` from `base` holds these notes of a line inside a player's reach."""
        pitches = [self.loop.pitch(note[2]) for note in notes]
        return any(low <= min(pitches) + shift and max(pitches) + shift <= high for shift in range(base - most, base + most + 1, 12))

    def notes_at(self, layer: str) -> list[tuple[float, float, int]]:
        """A lead part's notes as (sixteenth, length, MIDI note), from what was put down (swing taken off)."""
        table, sound = self.names[layer]
        out = []
        for when, length, pitch, *_ in self.notes.get((CHANNEL[layer], table, sound), []):
            at = round(when / self.step_s)
            out.append((float(at), length / self.step_s, int(pitch)))
        return out

    def ceiling(self, start: float, end: float, rest: int | None = None) -> int:
        """The highest a chord may reach from one sixteenth to another: under the hook where it sounds, else `rest` (by
        default under where the drops' hook lies at its lowest). A tune sung in the bass's own register (under E3: an act
        whose soft voice is a contrabass flute) has the chords over it, as strings over a cello's tune: there is no room
        under it."""
        under = [pitch for at, length, pitch in self.sounding if at < end and at + length > start and pitch >= BASS_TUNE]
        return min(under) - 1 if under else (self.room if rest is None else rest)

    # --- the drums ---------------------------------------------------------------------------------------------------------
    def write_drums(self) -> None:
        groove, rng = self.groove, material.stream(self.family, self.take, "drums")
        back_level = {"snap": 0.5, "rim": 0.5}
        for bar in self.plan_bars:
            base = bar.at * BAR
            energy = bar.energy
            layers = bar.layers
            fill = bar.fill and bar.part in ("open", "build", "groove", "drop", "floor", "close")
            sixteenths_ok = bar.part == "drop"
            # The kick: the family's, its last beat left for the fill at the end of each eight, its half bar at each sixteen.
            if "kick" in layers:
                # (A kick with nothing in the bar's last beat, a half time's or a break's, turns from the half bar.)
                cut = 8 if bar.inside % 16 == 15 or not any(step >= 12 for step in groove.kick) else 12
                for step in groove.kick:
                    if fill and step >= cut:
                        continue
                    if bar.building >= 0 and bar.inside == bar.count - 1 and step >= 8:
                        continue
                    self.strike("punch" if self.fight else "kick", base + step, 0.92 if step else 0.95)
            if "back" in layers:
                cut = 12 if any(step >= 12 for step in groove.back_steps) else 8
                for step in groove.back_steps:
                    for sound in groove.back:
                        if fill and step >= cut:
                            continue                         # (the fill has the last beat; a half time's backbeat, its half bar)
                        if bar.building >= 0 and bar.inside == bar.count - 1 and step >= 8:
                            continue                         # (the breath before the drop)
                        self.strike(sound, base + step, back_level.get(sound, 0.56) * (0.85 + 0.15 * energy), rng=rng)
                if fill:
                    self.fill_bar(base, bar, rng)
            if "hats" in layers:
                figure = {"tick": None, "groove": groove.hats, "drop": groove.hats, "turned": groove.turned}[bar.hats]
                if figure is None:
                    strokes = [("hat", step, 0.8 if step % 4 == 2 else 0.5) for step in range(0, 16, 2)]
                else:
                    strokes = section_groove.hat_bar(figure, sixteenths_ok)
                for sound, step, loud in strokes:
                    if fill and step >= 8:
                        continue                             # the hats leave the fill's half bar, and lift into the next eight
                    if bar.building >= 0 and bar.inside == bar.count - 1 and step >= 12:
                        continue
                    grow = (0.25 + 0.75 * bar.building) if bar.building >= 0 else (0.3 + 0.7 * energy)
                    self.strike(sound, base + step, 0.27 * loud * grow, 0.18 if sound == "hat" else -0.12, rng=rng)
                if fill and not any(sound == "open" and step == 14 for sound, step, _ in strokes):
                    self.strike("open", base + 14, 0.27 * 0.7 * (0.3 + 0.7 * energy), -0.12, rng=rng)
            if "open" in layers and "open" not in house.HATS[groove.hats if bar.hats != "turned" else groove.turned]:
                for step in (2, 6, 10, 14):
                    if fill and step >= 8:
                        continue
                    self.strike("open", base + step, 0.2 * (0.4 + 0.6 * energy), -0.12, rng=rng)
            for layer, name, pan, share in (("perc1", groove.perc[0], -0.35, 0.34), ("perc2", groove.perc[1 % len(groove.perc)], 0.4, 0.3)):
                if layer not in layers:
                    continue
                strokes = section_groove.perc_bar(name, bar.inside)
                if fill:
                    # The turn: each drum of the figure leaves the bar's half; one with nothing there leaves its last stroke.
                    kept = []
                    for sound in sorted({each[0] for each in strokes}):
                        mine = [each for each in strokes if each[0] == sound]
                        early = [each for each in mine if each[1] < 8]
                        kept += early if len(early) < len(mine) else early[:-1]
                    strokes = sorted(kept, key=lambda each: each[1])
                for sound, step, loud in strokes:
                    self.strike(sound, base + step, share * (0.6 + 0.4 * energy) * loud, pan, rng=rng)
            if "ride" in layers:
                for step in (0, 4, 8, 12):
                    if not (fill and step >= 8):
                        self.strike("ride", base + step, 0.2 if step % 8 == 0 else 0.16, 0.3, rng=rng)
            # Crashes: where a build or a drop begins, every sixteen bars of a drop, and where a drop lands again.
            if bar.part == "drop" and bar.inside % 16 == 0:
                self.strike("crash", base, 0.5 if bar.inside == 0 else 0.34, -0.2 if bar.inside == 0 else 0.25)
            if bar.part == "drop" and bar.inside and bar.inside == bar.count - 8 and bar.count >= 32 and not self.calm:
                self.strike("crash", base, 0.5, 0.25)
            if bar.part in ("build", "groove", "floor") and bar.inside == 0:
                self.strike("crash", base, 0.32, -0.2)
            if bar.dropped_out:
                for index, step in enumerate((12, 13, 14, 15)):
                    self.strike("snare", base + step, 0.3 + 0.1 * index, rng=rng)
            if bar.building >= 0 and not self.calm:
                self.roll_bar(base, bar, rng)
            elif bar.building >= 0 and self.calm:
                # A calm song's build is a shaker stirring, no roll.
                stir = "maracas" if not (self.palette.get("grim") or self.low) else "rim"
                for step in range(0, 16, 2 if bar.building < 0.5 else 1):
                    if bar.inside == bar.count - 1 and step >= 12:
                        continue
                    self.strike(stir, base + step, (0.08 + 0.14 * bar.building) * (1.0 if step % 4 == 2 else 0.7), -0.3, rng=rng)

    def fill_bar(self, base: int, bar: Bar, rng: random.Random) -> None:
        """The fill at the end of an eight: a snare's run, three toms, or the backbeat rolled through the last beat."""
        way = self.groove.fill
        if way == "snare":
            for index, step in enumerate((12, 13, 14, 15)):
                self.strike("snare", base + step, 0.3 + 0.1 * index, rng=rng)
        elif way == "toms":
            for step, sound, pan in ((10, "tom_high", -0.4), (12, "tom_mid", 0.0), (14, "tom_low", 0.4)):
                self.strike(sound, base + step, 0.5, pan, rng=rng)
        else:
            sound = self.groove.back[0]
            for index, step in enumerate((13, 14, 15)):
                self.strike(sound, base + step, 0.3 + 0.08 * index, rng=rng)

    def roll_bar(self, base: int, bar: Bar, rng: random.Random) -> None:
        """A build's roll: slow, then twice as fast, then twice again, climbing, its last beat left empty (the breath before
        the drop); a hard song's is the floor tom on the beat coming nearer, its last half bar empty."""
        last = bar.inside == bar.count - 1
        if self.low:
            for step in (0, 4, 8, 12):
                if not (last and step >= 8):
                    self.strike("tom_low", base + step, 0.16 + 0.34 * bar.building, 0.0, rng=rng)
            return
        for half_step in range(32):
            step = half_step / 2.0
            along = bar.building
            every = 4.0 if along < 0.25 else 2.0 if along < 0.5 else 1.0 if along < 0.84 else 0.5
            if step % every or (last and step >= 12):
                continue
            self.strike(self.roll, base + step, 0.12 + 0.5 * along ** 1.4, 0.0, rng=rng)

    # --- the bass -----------------------------------------------------------------------------------------------------------
    def write_bass(self) -> None:
        groove = self.groove
        low, high = self.reach["bass"]
        for bar in self.plan_bars:
            if "bass" not in bar.layers:
                continue
            chord = self.loop.chord(bar.inside)
            after = self.loop.chord(bar.inside + 1) if bar.inside + 1 < bar.count else None
            base = bar.at * BAR
            energy = bar.energy
            if bar.part == "open":
                bright = 0.2 + 0.25 * bar.inside / max(bar.count - 1, 1)
            elif bar.part in ("build", "groove"):
                bright = 0.45 + 0.3 * bar.inside / max(bar.count - 1, 1)
            elif bar.part == "drop":
                bright = 1.0 if bar.inside % 16 != 15 else 0.8
            elif bar.building >= 0:
                bright = 0.3 + 0.65 * bar.building
            elif bar.part == "close":
                bright = 0.8 - 0.5 * bar.inside / max(bar.count - 1, 1)
            else:
                bright = 0.35
            if bar.bass == "held":
                # One long note to a chord, far down, under everything (8 to 10 dB under the groove).
                if bar.inside % self.loop.slot == 0 or bar.inside == 0 or bar.part == "close":
                    length = min(self.loop.slot - bar.inside % self.loop.slot, bar.count - bar.inside) * BAR - 1
                    pitch = section_groove.bass_root(self.loop, chord, groove.floor)
                    self.put("bass", base, length, self.fit_bass(pitch, low, high), LEVEL["bass"] * 0.32 * (0.5 + energy), 0.35)
                continue
            if bar.bass == "eighths":
                # The build: eighths on the root of the chord the drop begins on, opening up (no kick under them now).
                target = self.loop.chord(0)
                pitch = self.fit_bass(section_groove.bass_root(self.loop, target, groove.floor), low, high)
                steps = range(0, 16, 2) if "kick" not in bar.layers else [step for step in range(1, 16, 2) if step not in self.groove.kick]
                for step in steps:
                    if bar.inside == bar.count - 1 and step >= 12:
                        continue
                    self.put("bass", base + step, 1.5 if step % 2 == 0 else 0.9, pitch, LEVEL["bass"] * (0.5 + 0.5 * bar.building), bright)
                continue
            figure = groove.bass_two if bar.bass == "second" else groove.bass
            kick_on = "kick" in bar.layers
            notes = section_groove.bass_bar(self.loop, figure, chord, after, groove.floor, kick_on, groove.kick)
            fill = bar.fill and bar.part in ("build", "groove", "drop", "floor")
            for number, (step, length, pitch, what) in enumerate(notes):
                if bar.building >= 0 and bar.inside == bar.count - 1 and step >= 12:
                    continue
                if fill and step >= 12:
                    # The turn into the ninth bar: the last strokes on the fifth over the root (from the fifth, its octave).
                    root = section_groove.bass_root(self.loop, chord, groove.floor)
                    fifth = root + (self.loop.changes.pitch(chord[0] + 4, 2) - self.loop.changes.pitch(chord[0], 2)) % 12
                    pitch = fifth if pitch % 12 != fifth % 12 else root + 12
                accent = 1.0 if step % 4 == 2 else 0.9 if step % 2 == 0 else 0.86
                self.put("bass", base + step, max(length - 0.15, 0.5), self.fit_bass(pitch, low, high), LEVEL["bass"] * accent * (0.85 + 0.15 * energy), bright)

    def fit_bass(self, pitch: int, low: int, high: int) -> int:
        """A bass note in its player's reach: an octave or the fifth under the top of a short-necked bass (iron bass) is
        brought back to the root's octave, as the line is written (its pops and its fifths over the root)."""
        while pitch > high:
            pitch -= 12
        while pitch < low:
            pitch += 12
        return pitch

    # --- the pad ------------------------------------------------------------------------------------------------------------
    def write_pad(self) -> None:
        floor = max(PAD_FLOOR[self.low], self.reach["pad"][0])
        voiced: list[int] | None = None
        slot = self.loop.slot
        spread = "open" if self.low else "close"
        for bar in self.plan_bars:
            if "pad" not in bar.layers:
                continue
            starts = bar.inside % slot == 0 or bar.inside == 0 or "pad" not in self.plan_bars[bar.at - 1].layers
            if not starts:
                continue
            span = 1
            while span < slot - bar.inside % slot and bar.inside + span < bar.count and "pad" in self.plan_bars[bar.at + span].layers:
                span += 1
            start, end = bar.at * BAR, (bar.at + span) * BAR
            cap = min(self.ceiling(start, end + 1), self.reach["pad"][1])       # (to the end of its tie into the next chord)
            chord = self.loop.chord(bar.inside)
            notes = harmony.voicing(self.loop, chord, floor, cap, voiced, 4 if not self.low else 3, spread)
            if not notes and self.low:
                notes = harmony.voicing(self.loop, chord, max(floor - 12, self.reach["pad"][0], 28), cap, voiced, 2, "open")
            if not notes:
                # Room for one note only (a player that does not reach under a low tune): the root, or its fifth, held as a drone.
                tones = harmony.tones_of(self.loop, chord, "open")[:2]
                held = [pitch for pitch in range(cap, floor - 1, -1) if pitch % 12 in tones][:1]
                if not held:
                    continue
                notes = held
            voiced = notes
            phrase = (bar.inside % PHRASE) / PHRASE
            level = LEVEL["pad"] * (0.55 + 0.45 * bar.energy) * (0.88 + 0.12 * phrase)
            bright = {"open": 0.25, "build": 0.4 + 0.15 * bar.inside / max(bar.count - 1, 1), "groove": 0.5, "drop": 0.92, "breakdown": 0.22 + 0.2 * bar.inside / max(bar.count - 1, 1),
                      "breath": 0.3, "floor": 0.45, "close": 0.75 - 0.45 * bar.inside / max(bar.count - 1, 1), "rise": 0.45}.get(bar.part, 0.5)
            if bar.building >= 0:
                bright = 0.45 + 0.5 * bar.building
            for index, pitch in enumerate(notes):
                self.put("pad", start, span * BAR + 1.0, pitch, level, bright, pan=(index - (len(notes) - 1) / 2.0) * 0.2)

    # --- the chords: stabs and the arpeggio ---------------------------------------------------------------------------------
    def write_keys(self) -> None:
        rng = material.stream(self.family, self.take, "keys")
        onsets = {int(at) % BAR for at, _, _ in self.sounding}
        figure = harmony.stab_figure(rng, onsets, {step for step, _, _ in self.groove.bass})
        if self.dub:
            figure = ((3, 3), (10, 2)) if rng.random() < 0.5 else ((6, 3), (14, 2))
        voiced: list[int] | None = None
        turn = 0
        floor = max(STAB_FLOOR[self.low], self.reach["stabs"][0]) if "stabs" in self.names else 0
        spread = "open" if self.low else "close"
        for bar in self.plan_bars:
            if "keys" not in bar.layers:
                continue
            base = bar.at * BAR
            chord = self.loop.chord(bar.inside)
            last = bar.building >= 0 and bar.inside == bar.count - 1
            energy = bar.energy
            if bar.part in ("open",):
                bright = 0.12 + 0.33 * bar.inside / max(bar.count - 1, 1)
            elif bar.part in ("build", "groove"):
                bright = 0.4 + 0.3 * bar.inside / max(bar.count - 1, 1)
            elif bar.part == "drop":
                bright = 1.0 if bar.inside % 16 != 15 else 0.8
            elif bar.part in ("breakdown", "breath"):
                bright = 0.25 + 0.15 * bar.inside / max(bar.count - 1, 1)
            elif bar.part == "close":
                bright = 0.85 - 0.6 * bar.inside / max(bar.count - 1, 1)
            else:
                bright = 0.4
            if bar.building >= 0:
                bright = 0.4 + 0.6 * bar.building ** 2
            # Stabs where the act has them; in a breakdown, a breath and a calm song's open, the arpeggio where there is one.
            use_arp = "arp" in self.names
            use_stabs = "stabs" in self.names and (self.other_keys != "stabs" or "other keys" in bar.layers)
            if use_stabs:
                strokes = figure
                if bar.building >= 0 and bar.count - bar.inside <= 2 and not self.calm and not self.low:
                    strokes = tuple((step, 0.9) for step in range(0, 16, 1 if bar.inside == bar.count - 1 else 2))     # the chords roll into the drop
                thin = bar.part == "build" and bar.inside < 8
                cut = 12 if any(step >= 12 for step, _ in strokes) else 8
                if bar.fill and self.low and not self.calm and bar.building < 0:
                    # A hard song's stabs answer the half bar its riff leaves out at the end of each eight: chords on its eighths.
                    strokes = tuple(each for each in strokes if each[0] < 8) + ((8, 1), (10, 1), (12, 1.5), (14, 1))
                for number, (step, length) in enumerate(strokes):
                    at = base + step
                    if thin and number % 2:
                        continue
                    if last and step >= 12:
                        continue
                    if bar.fill and step >= cut and not (self.low and not self.calm and step >= 8):
                        continue                                  # (the turn at the end of an eight; a hard song's stabs answer the riff's breath there)
                    # (Where a hard song's riff rests, its stabs answer it in their own register, up to C4.)
                    cap = min(self.ceiling(at, at + max(length, 1), max(self.room, 60) if self.low else None), self.reach["stabs"][1])
                    notes = harmony.voicing(self.loop, chord, floor, cap, voiced, 3, spread, self.thirds)
                    if len(notes) < 2:
                        continue
                    voiced = notes
                    hard = LEVEL["stabs"] * (0.35 + 0.65 * energy) * (1.0 if number == 0 else 0.84)
                    if bar.building >= 0 and bar.count - bar.inside <= 2:
                        hard *= (0.62 if last else 0.8) * (0.75 + 0.25 * step / 15.0)
                    for index, pitch in enumerate(notes):
                        self.put("stabs", at, length * 0.9, pitch, hard, bright, pan=(index - 1) * 0.28)
            if use_arp:
                # Its own band, the octave under the hook's lowest note, so that it never has to be cut to stay under the
                # hook: a steady figure that answers the hook by how hard it plays, softer under the hook's notes and
                # leaning out in its rests.
                way = self.arp_way if (bar.inside // 8) % 2 == 0 else self.arp_way_two
                top = min(self.ceiling(base, base + BAR), self.reach["arp"][1])
                arp_base = max(top - 14, self.reach["arp"][0], 48 if not self.low else 40)
                every = self.arp_every if bar.part not in ("breakdown", "breath", "open") else 2
                for step, length, pitch in harmony.arp_notes(self.loop, chord, arp_base, way, every, turn, top):
                    at = base + step
                    if last and step >= 12:
                        continue
                    if bar.fill and step >= 12:
                        continue
                    sounding = any(note[0] <= at < note[0] + note[1] for note in self.sounding)
                    loud = LEVEL["arp"] * (0.4 + 0.6 * energy) * (1.0 if not sounding else 0.78) * (1.0 if step % 4 == 0 else 0.88)
                    self.put("arp", at, length * 0.85, pitch, loud, bright, pan=0.35 * math.sin((turn + step) * 1.3))
                turn += 16 // every

    # --- the air ------------------------------------------------------------------------------------------------------------
    def write_airs(self) -> None:
        """The risers into each drop, the drop's thud and the air falling away from it, the small sweeps that turn a part,
        and the place's weather in the open, the close and a long rise (all through a storm): as the old writer had them."""
        fam = self.family
        gentle = 0.4 if self.calm else 1.0
        bar_s = 16 * self.step_s
        Air = house.Air
        for story, first, count in self.sections:
            start = first * bar_s
            builds = [bar for bar in self.plan_bars[first:first + count] if bar.building >= 0]
            if builds:
                length = len(builds) * bar_s
                end = (first + count) * bar_s
                out_top = 3600.0 if self.low else 9000.0
                self.airs.append(Air("sweep", end - length, length, 1.1 * gentle, 250.0, out_top, True, seed=self.seed + 1 + first))
                if self.climb and not self.calm:
                    self.airs.append(Air("climb", end - length, length, 0.16 * gentle, 600.0, 5600.0, True, pitch=self.changes.pitch(0, 4)))
            if story == "moment":
                self.airs.append(Air("thud", start, 2.5, 0.5 * gentle))
                self.airs.append(Air("sweep", start, 2 * bar_s, 0.7 * gentle, 400.0, 9000.0, False, seed=self.seed + 2 + first))
                gap = next((bar.inside for bar in self.plan_bars[first:first + count] if bar.dropped_out), None)
                if gap is not None:
                    self.airs.append(Air("sweep", (first + gap) * bar_s, bar_s, 0.8, 300.0, 8000.0, True, seed=self.seed + 5 + first))
                    self.airs.append(Air("thud", (first + gap + 1) * bar_s, 2.5, 0.5))
            if story in ("theme", "close") and not fam.hard and first > 0:
                self.airs.append(Air("sweep", start, bar_s, 0.35, 500.0, 6000.0, False, seed=self.seed + 3 + first))
                self.airs.append(Air("sweep", start - 2 * bar_s, 2 * bar_s, 0.3, 300.0, 5000.0, True, seed=self.seed + 4 + first))
            if self.palette["atmos"] and (story in ("open", "close") or (story == "rise" and count >= 16) or fam.role == "storm"):
                seconds = count * bar_s if story != "rise" else count * bar_s / 2
                level = 0.3 if fam.role != "storm" else (0.4 if story in ("open", "rise", "close") else 0.25)
                self.airs.append(Air(self.palette["atmos"], start, seconds + 2.0, level, fade=1.5, seed=self.seed + 9 + first))
