"""The orchestra's writer: original music for the Warcraft style, written as notes.

A track is a story of about eight minutes, told in two waves and nine parts. It opens (a drone,
a fragment of the first theme on one instrument); states its first theme; states a second
theme, which begins away from home, has another singer and another figure under it; builds
(the accompaniment quickens, fragments of the first theme climb, the drums roll in); and
arrives: the first theme with most of the band. Then the valley, one of the themes on a single
instrument over very little. From there the climb, longer than the build, made of both
themes; the summit, the first theme with everyone playing and the second sung underneath it,
sometimes lifted into a higher key; and the close. How big the summit is depends on what the
track is for: a village dance comes to a merry tutti of fiddles and tambourine, a march through
the mountains to horns and timpani. A fight does not wait to begin and its valley is only a
breath (a band's fight breaks down in it: the riff stops, the clean guitar sings, and the band
comes back in before the climb); a night piece keeps the whole arc under its breath.

The drums. A fight has war drums nearly all the way (an ensemble of big drums, with an
ostinato of the take's own), and heavy music for walking has them from each rise to the moment
it comes to; frame drums have the quieter drive, and in lighter music of the desert, the
jungle and the highlands they are all there is. An arrival is marked: for the last beat or two
before it the tune rests and the accompaniment stops striking, while the drums roll and a
cymbal swells; then a deep stroke lands on its first beat, and at the summit of the heaviest
pieces a gong. Music for the night, the inn and the depths has none of this.

The player knows five words for where a piece stands in a story (open, theme, rise, moment,
close). A long story uses three of them more than once: both themes and the valley are
"theme", the build and the climb "rise", the arrival and the summit "moment".

What is written first is a FAMILY: the kind of place and moment it is for (its character), its
key, tempo and metre, and its changes, the chord under every bar of the story. Then TAKES: each
take is the whole story over those changes, written afresh from its own seed, with its own two
themes, its own accompaniment figures, bass line and drums, and its own choice of instruments
from the character's palette. Since every take of a family follows the same chords bar for
bar, the player can put the drums of one with the tune of another.

Nothing here is copied from anywhere. The tunes are built the way tunes are: a motif of a bar,
answered, repeated a step higher, and brought home; long notes on the notes of the chord, steps
between them; the highest note late in the phrase.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field, replace

from .score import Note, Voice
from .theory import MODES, Chord, Key, Line, tones, voiced

# ---------------------------------------------------------------------------------------------
# The instruments the writers name, and where each one sounds well (what plays each: sounds.py)
# ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Instrument:
    low: int
    high: int
    home: int                  # the middle of where its tunes sit
    held: bool = True          # it sustains for as long as the note is written (a bow, a breath); a plucked one does not
    level: float = 1.0         # a taste: this one a little under (or over) the others whatever it measures (the desk's taste)
    early: float = 0.0         # seconds it is played ahead, for instruments that speak slowly
    wired: bool = False        # an electric guitar: a twin tune a third above is written for it in a band


I = Instrument
INSTRUMENTS = {
    "flute": I(60, 96, 79), "piccolo": I(74, 103, 90, level=0.8), "oboe": I(58, 89, 72),
    "english horn": I(52, 81, 65), "clarinet": I(50, 89, 67), "bassoon": I(34, 70, 50),
    "recorder": I(60, 93, 77), "pan flute": I(60, 93, 76), "shakuhachi": I(55, 86, 70),
    "whistle": I(72, 98, 84, level=0.8), "ocarina": I(60, 91, 76),
    "trumpet": I(55, 82, 70), "trombone": I(40, 70, 55), "tuba": I(28, 55, 40),
    "horns": I(41, 74, 58), "brass": I(48, 82, 62, level=0.9),
    "violin": I(55, 96, 74), "viola": I(48, 84, 62), "cello": I(36, 74, 52),
    "violins": I(55, 96, 74, early=0.02), "violins slow": I(55, 96, 74, early=0.08),
    "violas": I(48, 84, 62, early=0.02), "celli": I(36, 72, 50, early=0.02),
    "celli slow": I(36, 72, 50, early=0.08), "basses": I(28, 52, 38, early=0.03),
    "basses slow": I(28, 52, 38, early=0.08),
    "strings": I(36, 96, 64, early=0.02), "strings slow": I(36, 96, 64, early=0.08),
    "tremolo": I(36, 96, 64, early=0.03), "pizzicato": I(36, 91, 62, held=False),
    "celli pizz": I(36, 72, 50, held=False), "basses pizz": I(28, 52, 38, held=False),
    "harp": I(31, 96, 64, held=False), "celesta": I(60, 105, 84, held=False),
    "glock": I(72, 105, 88, held=False, level=0.7), "music box": I(60, 96, 79, held=False),
    "vibes": I(53, 89, 70, held=False), "marimba": I(45, 96, 65, held=False),
    "xylophone": I(65, 105, 84, held=False, level=0.8), "bells": I(55, 84, 69, held=False),
    "church bell": I(48, 72, 60, held=False), "dulcimer": I(55, 91, 70, held=False),
    "organ": I(36, 91, 60, level=0.8), "harpsichord": I(36, 89, 65, held=False),
    "accordion": I(53, 89, 69, level=0.8), "guitar": I(40, 84, 60, held=False),
    "steel guitar": I(40, 84, 62, held=False), "mandolin": I(55, 91, 72, held=False),
    "twelve string": I(40, 84, 62, held=False), "sitar": I(48, 84, 64, held=False),
    "koto": I(48, 91, 67, held=False), "kalimba": I(60, 96, 76, held=False),
    # (The pipe drone, the english horn that holds a pad's drone, down to its own lowest E3, 2026-11-18: from B-flat 3, the
    # old bagpipe's range, a valley's drone written on A2 and E3 was pushed up to A4 and E4 and held there twenty-four bars,
    # a reed whining over a soft guitar at -35 against the tune's -44, "sometimes when one synth stays in when youre
    # sitting its whiny". Its home note, which casts who sings what, is as it was.)
    "banjo": I(48, 84, 64, held=False), "bagpipe": I(61, 83, 72, level=0.7), "pipe drone": I(52, 82, 70, level=0.7),
    "fiddle": I(55, 96, 74), "shenai": I(58, 86, 70, level=0.8),
    "choir": I(48, 81, 64, early=0.05), "oohs": I(48, 84, 65, early=0.05),
    "timpani": I(36, 57, 45, held=False), "taiko": I(36, 60, 45, held=False),
    "great drum": I(36, 60, 43, held=False), "melodic tom": I(36, 72, 48, held=False),
    "acoustic bass": I(28, 60, 40, held=False),
    # The band: Muse Guitars' electric guitars (heavy, lead and clean), its bass, an organ.
    "rhythm guitar": I(40, 76, 50, held=False, wired=True), "muted guitar": I(40, 72, 47, held=False, wired=True),
    "single guitar": I(40, 76, 50, held=False, wired=True),     # one of the two riff guitars, alone: a heavy band's opening riff
    "lead guitar": I(52, 86, 67, wired=True), "picked bass": I(28, 55, 38, held=False),
    "rock organ": I(36, 84, 60, level=0.8), "harmonica": I(60, 84, 72),
    "fretless": I(28, 60, 40),
    # Colours added for variety (2026-11-16, played: "need more variety in warcraft"). Muse Sounds plays all of these.
    "piano": I(33, 100, 64, held=False), "bass flute": I(48, 84, 62), "bass clarinet": I(38, 77, 55),
    # (Handbells carry far more than the glockenspiel at the same written strength: at 0.85 a frost night's rise, its
    # tune on handbells, came out louder than its moment on the glockenspiel, 2026-11-17, night.)
    "handbells": I(60, 93, 74, held=False, level=0.6),
    # (Muse's euphonium under C3 was found to sound an octave up and 18 dB soft, played alone: it is kept above it.)
    "euphonium": I(48, 72, 58),
    # The rest of what Muse Sounds has (2026-11-17, night: "revisit it see if you left good ones out"), each heard played
    # alone first: the two low winds at the written pitch, every note.
    "contrabassoon": I(22, 50, 34, level=1.6), "contrabass flute": I(36, 62, 48, level=1.6),
    "eb clarinet": I(62, 91, 76), "full choir": I(43, 81, 62, early=0.05),
    "handchimes": I(60, 96, 74, held=False), "dream piano": I(36, 96, 64, held=False),
    # The bands' other sounds (2026-11-23: "all the knight rock songs sound like the same song", "too much of the same instrument sounds"):
    # Muse's saxophones, electric pianos and saloon piano, and its clean guitars through the studio's own amplifier (sounds.AMPS).
    "soprano sax": I(56, 87, 72), "alto sax": I(49, 80, 65), "tenor sax": I(44, 76, 60), "bari sax": I(36, 69, 52),
    "rhodes": I(36, 92, 62, held=False), "wurly": I(40, 88, 62, held=False), "upright piano": I(33, 100, 60, held=False),
    "twang guitar": I(40, 84, 60, held=False, level=0.9), "chime guitar": I(40, 84, 62, held=False, level=0.9),
    "crunch guitar": I(40, 76, 50, held=False, wired=True), "fuzz guitar": I(40, 76, 50, held=False, wired=True),
    "sweet lead": I(52, 86, 67, wired=True), "fuzz lead": I(52, 86, 64, wired=True),
    "riff celli": I(36, 76, 50, held=False), "fuzz viola": I(48, 86, 62, wired=True),
    "stomp tuba": I(28, 55, 40), "torn organ": I(36, 84, 50, held=False), "fuzz wurly": I(40, 88, 55, held=False),
    "fuzz bass": I(28, 60, 38, held=False), "round bass": I(28, 60, 38, held=False),
    # Found on 2026-11-24 ("find more instruments!"; studio.programs, and sounds.RECORDED's last).
    "erhu": I(62, 81, 71), "lyre": I(64, 84, 73, held=False), "growl sax": I(37, 67, 50), "subtone sax": I(37, 67, 51), "saxcordion": I(57, 91, 68, level=0.8),
    "war tuba": I(28, 58, 40), "bass voice": I(38, 58, 48), "archtop guitar": I(40, 84, 60, held=False), "guitar banjo": I(39, 75, 57, held=False),
    "tagelharpa": I(40, 58, 48, held=False), "hollow guitar": I(40, 76, 50, held=False, wired=True), "hollow muted": I(40, 72, 47, held=False, wired=True),
    # (A saxophone's riff no higher than G3: its recordings blown hardest scoop from 90 to 185 cents under from G sharp 3 up, and a short stroke never arrives: 2026-11-24, club.strokes_off.)
    "hollow lead": I(52, 84, 66, wired=True), "riff harpa": I(38, 64, 46, held=False), "riff sax": I(37, 55, 46, held=False), "upright bass": I(28, 60, 40, held=False), "wash bass": I(28, 52, 38, held=False),
    "bar vibes": I(53, 89, 70, held=False), "front mandolin": I(55, 91, 72, held=False), "riff trombones": I(40, 70, 55), "riff bassoons": I(34, 70, 50),
    "line tuba": I(28, 55, 40), "line euphonium": I(48, 72, 60), "line horns": I(41, 74, 60), "torn sax": I(37, 67, 52), "wired erhu": I(62, 81, 71, wired=True),
    "growly bass": I(28, 60, 38, held=False), "torn bass": I(28, 47, 38, held=False), "driven bass": I(28, 60, 38, held=False),
    "heart lead": I(36, 88, 62), "heart pluck": I(36, 88, 62, held=False), "heart stab": I(36, 88, 60, held=False), "heart pad": I(36, 88, 60), "iron bass": I(28, 47, 36, held=False),
    # The big drums and what marks an arrival, found by name alone. A war drum's or a frame
    # drum's pitch is its size: 36 is the
    # biggest war drum, 45 the lowest frame drum. The others have one note each.
    "war drums": I(36, 47, 41, held=False), "frame drums": I(45, 57, 50, held=False),
    "boom": I(36, 36, 36, held=False), "gong": I(48, 48, 48, held=False),
    "swell": I(49, 49, 49, held=False), "anvil": I(60, 60, 60, held=False),
    # Played by Muse Percussion on drum staves (studio.muse.PERCUSSION): the pitch is the drum. The level is what each
    # needed beside the rest, measured played alone at one strength (2026-11-17, night): the taikos are by far the loudest.
    "taikos": I(86, 87, 87, held=False, level=0.4), "tam-tam": I(52, 52, 52, held=False, level=1.2),
    # (The mark tree was at 2.0 at first: a night piece's drums, nearly all mark tree, came out 14 dB bright.)
    "mark tree": I(84, 84, 84, held=False, level=1.0), "field drum": I(37, 38, 38, held=False),
    "field drum roll": I(38, 38, 38, held=False, level=1.3), "cymbal roll": I(57, 57, 57, held=False, level=1.5),
    "piatti": I(57, 57, 57, held=False, level=0.5), "concert drum roll": I(36, 36, 36, held=False, level=1.3),
}

# Percussion: a kit's strokes by name, as the note each is written on.
_STROKES = {"shake": 82, "jingle": 83, "castanet": 85, "tick": 75, "high": 60, "low": 61, "deep": 87, "mute": 86,
            "conga": 63, "conga low": 64, "block": 76, "block low": 77, "guiro": 73, "bell": 53,
            "hat": 42, "hat open": 46, "ride": 51, "tom": 45, "tom low": 41, "tom high": 48, "cowbell": 56}
KITS = {
    "orchestra": dict(_STROKES, boom=36, snare=38, crash=59, crash2=57, tamb=54, ting=81, clack=39),
    "march": dict(_STROKES, boom=36, snare=40, crash=57, crash2=59, tamb=54, ting=81, clack=37),
    "folk": dict(_STROKES, boom=36, snare=37, crash=55, crash2=49, tamb=54, ting=81, clack=39),
    "hands": dict(_STROKES, boom=64, snare=63, crash=55, crash2=49, tamb=54, ting=80, clack=62, shake=70, jingle=69),
    "wood": dict(_STROKES, boom=87, snare=77, crash=55, crash2=49, tamb=69, ting=76, clack=75),
    "rock": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    # (Big Rusty Drums, with sticks, with brushes and with mallets: the same strokes on the same notes as the rock kit's.)
    "rusty": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    "brushed": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    "mallets": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    # (the same three held to the house's kit, 2026-11-24: sounds.KIT_GAINS; and with the brushes a snare is swept)
    "sticks": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    "felt": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    "swept": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37, swish=84),
    "room": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    # (the Muldjord kit, found on 2026-11-24: a death metal record's Tama, its microphones mixed; held to the house's kit as those are)
    # (five bobobo drums of Ghana, found the same day, for a company's hands)
    "bobobo": dict(_STROKES, boom=64, snare=63, crash=55, crash2=49, tamb=54, ting=80, clack=62, shake=70, jingle=69),
    "metal": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    # (three more of the same day's, 23:10: a Boston shop's jazz kit, the same heard through a worn vintage microphone, and a kit whose every drum is a snare, the kick too)
    "club": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    "lofi": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
    "unruly": dict(_STROKES, boom=36, snare=38, crash=49, crash2=57, tamb=54, ting=81, clack=37),
}
# A snare of its own for each band (2026-11-24: fourteen bands shared three kits, and a band is told by its drummer too): fifteen snares of Frankensnare's, each in the kit its band
# had, struck on the same notes (what plays them: sounds.SNARES).
OWN_SNARES = {"sticks": ("birch", "maple", "steel", "mahogany", "shell", "mystery", "aluminium", "ash", "sapele"), "felt": ("poplar", "thud", "ziggurat", "flyer", "wrenches", "alder")}
KITS.update({"%s %s" % (kit, snare): dict(KITS[kit]) for kit, snares in OWN_SNARES.items() for snare in snares})


# ---------------------------------------------------------------------------------------------
# Characters: the kinds of track there are
# ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Character:
    name: str
    kinds: tuple[str, ...]             # the kinds of place it is for
    role: str = "wander"
    light: bool = False
    serves: tuple[int, ...] = (0, 1)
    modes: tuple[str, ...] = ("minor",)
    bpm: tuple[int, int] = (80, 92)
    metres: tuple[str, ...] = ("4/4",)
    busy: float = 0.5                  # how many notes its tunes have
    weight: float = 0.8                # how big its moment is: 0.5 a handful of players, 1 everyone
    leads: tuple[str, ...] = ("oboe", "flute")             # who states the theme
    strong: tuple[str, ...] = ("violins", "trumpet")       # who carries it at the moment
    under: tuple[str, ...] = ("horns",)                    # who answers underneath at the moment
    pads: tuple[str, ...] = ("strings slow",)
    pad_ways: tuple[str, ...] = ("pad",)                   # pad | tremolo | arp | drone
    plucks: tuple[str, ...] = ("pizzicato", "harp")
    figures: tuple[str, ...] = ("pulse", "arp")            # the accompaniment's figure
    basses: tuple[str, ...] = ("celli", "basses")
    kit: str = "orchestra"
    drums: tuple[str, ...] = ("timpani",)                  # pitched drums that join in
    grooves: tuple[str, ...] = ("stately",)
    hall: tuple[float, float] = (2.3, 0.24)                # how long the room rings, and how much of it
    lift: float = 0.3                                      # how likely the moment is to be in a higher key
    titles: tuple[tuple[str, ...], tuple[str, ...]] = (("Old",), ("Road",))
    style: str = "warcraft"                                # the style whose bucket its tracks are for
    band: bool = False                                     # a band, not an orchestra: riffs, a kit, the bass in eighths
    # (2026-11-23, evening: "make them gritty and darker": the first round's new songs no darker to the ear than those before them.)
    dark: bool = False                                     # nothing sparkles over its summit (no piccolo, no glockenspiel)
    # (2026-11-23, night: of Warcraft's ten new songs of the first round and ten old ones nine opened at -36 to -43 LUFS, under hearing in the town or
    # the inn they are for, where the others open at -28 to -34.)
    opens: bool = False                                    # its opening and its valley are played louder (OPENS): they are heard
    # (2026-11-23, night: the third round's first writing, dark in its key and its instruments, sang its tunes at the top of them: a clarinet's
    # middle A5, a viola's and a bass flute's D5, a fiddle's D6.)
    low: bool = False                                      # whoever sings its tunes over A4 sings them an octave down (LOW_TOP)
    # (2026-11-23, evening, played: "all the knight rock songs sound like the same song", "too much of the same instrument sounds".)
    sounds: str = ""                                       # whose instruments its band has (BANDS); "": the house band's
    form: str = ""                                         # the shape of its songs (FORMS); "": the story in nine parts
    opening: str = ""                                      # who opens a band's song: "" the guitars on their riff; "drums" or "bass" alone, the riff at the half
    turns: bool = False                                    # its long moments turn, every one of them (Take.dig_turn)
    # (2026-11-24, 22:00: two of the burn form's four songs had 62 and 76% of their tune's bars heard before, the library's middle 46: the form says its first
    # theme at three strengths, and it was the same two statements every time.)
    grows: bool = False                                    # its themes are told another way each time they come back (`retold`)
    # (2026-11-26, afternoon: the songs made in five and in seven rest, never liked: the house band's songs are 95 in 100 in four and none in five or seven, and the
    # judges read round thirteen's 5/4 ones lowest. Two written again in four read 0.3 to 0.4 higher on the same band.)
    even: bool = False                                     # its family is written in an even metre whatever it drew (EVEN_OF; Knight Rock's in four)


C = Character
KINDS_ALL = ("pastoral", "highland", "haunted", "desert", "jungle", "infernal", "regal", "mystic", "marsh", "coast", "frozen")
CHARACTERS = (
    # --- pastoral ---------------------------------------------------------------------------
    C("village dance", ("pastoral",), light=True, modes=("major", "mixolydian"), bpm=(150, 168), metres=("6/8",), busy=0.75,
      weight=0.6, leads=("fiddle", "whistle", "eb clarinet"), strong=("fiddle", "flute"), under=("clarinet",),
      pads=("accordion", "strings"), pad_ways=("drone", "pad"), plucks=("steel guitar", "mandolin", "pizzicato"),
      figures=("strum", "oompah"), basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("jig", "claps"),
      hall=(1.4, 0.16), lift=0.2,
      titles=(("Harvest", "Maypole", "Barley", "Haystack", "Market Day", "Cider", "Goose Fair", "Sheepfold"),
              ("Reel", "Jig", "Round", "Dance", "Hop", "Fling"))),
    C("morning fields", ("pastoral",), light=True, modes=("major", "lydian"), bpm=(72, 86), busy=0.45, weight=0.6,
      leads=("flute", "oboe", "clarinet"), strong=("violins", "flute"), under=("horns", "celli"),
      pads=("strings slow", "violins slow"), pad_ways=("pad", "arp"), plucks=("harp", "pizzicato"), figures=("arp", "rock"),
      basses=("celli", "basses pizz"), kit="folk", drums=(), grooves=("sparkle",), lift=0.25,
      titles=(("Morning", "Dew", "Lark", "Meadow", "Orchard", "Millpond", "First Light", "Clover"),
              ("Song", "Air", "Fields", "Lane", "Idyll", "Pastoral"))),
    C("riverside waltz", ("pastoral",), light=True, modes=("major", "mixolydian"), bpm=(104, 126), metres=("3/4",), busy=0.5,
      weight=0.65, leads=("clarinet", "violin", "oboe"), strong=("violins", "flute"), under=("celli",),
      pads=("strings", "strings slow"), pad_ways=("pad",), plucks=("pizzicato", "harp", "guitar"), figures=("oompah",),
      basses=("basses pizz", "celli pizz"), kit="folk", drums=(), grooves=("waltz",), lift=0.25,
      titles=(("Riverside", "Willow", "Ferryman's", "Mill", "Swan", "Bridge", "Lantern", "Sunday"),
              ("Waltz", "Turn", "Promenade", "Drift"))),
    C("long road home", ("pastoral",), modes=("dorian", "mixolydian"), bpm=(84, 98), busy=0.5, weight=0.85,
      leads=("english horn", "clarinet", "violin"), strong=("violins", "horns"), under=("celli", "trombone"),
      pads=("strings", "strings slow"), plucks=("pizzicato", "harp"), figures=("pulse", "arp"), basses=("celli", "basses"),
      kit="orchestra", drums=("timpani",), grooves=("stately", "march"),
      titles=(("Long", "Dusty", "Homeward", "Weathered", "Far", "Old"), ("Road", "Miles", "Hills", "Furrows", "Fences", "Way"))),
    # --- highland ---------------------------------------------------------------------------
    C("highland reel", ("highland",), light=True, modes=("mixolydian", "dorian"), bpm=(104, 118), busy=0.8, weight=0.65,
      leads=("whistle", "fiddle", "bagpipe"), strong=("fiddle", "whistle"), under=("accordion",),
      pads=("pipe drone", "strings"), pad_ways=("drone",), plucks=("steel guitar", "mandolin"), figures=("strum", "pulse"),
      basses=("acoustic bass", "celli pizz"), kit="march", drums=(), grooves=("reel", "march"), hall=(1.5, 0.17), lift=0.2,
      titles=(("Heather", "Cairn", "Tarn", "Piper's", "Snowmelt", "Shepherd's", "Windy", "Stag"),
              ("Reel", "Strathspey", "Jig", "Step", "Fling"))),
    C("snowfall", ("highland", "frozen"), light=True, modes=("major", "lydian", "dorian"), bpm=(66, 80), metres=("3/4", "4/4"), busy=0.35,
      weight=0.55, leads=("flute", "celesta", "clarinet"), strong=("violins slow", "flute"), under=("horns",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harp", "celesta", "glock"), figures=("arp", "rock"),
      basses=("celli slow", "basses pizz"), kit="folk", drums=(), grooves=("sleigh", "sparkle"), hall=(2.8, 0.3), lift=0.2,
      titles=(("First", "Quiet", "Falling", "White", "Still", "Lantern"), ("Snow", "Frost", "Drifts", "Pines", "Hearth", "Morning"))),
    C("mountain pass", ("highland", "frozen"), modes=("dorian", "minor", "mixolydian"), bpm=(76, 92), busy=0.45, weight=1.0,
      leads=("horns", "english horn", "trumpet"), strong=("trumpet", "violins"), under=("horns", "trombone"),
      pads=("strings", "tremolo"), pad_ways=("pad", "tremolo"), plucks=("strings", "pizzicato"), figures=("pulse", "gallop"),
      basses=("celli", "basses"), kit="march", drums=("timpani",), grooves=("march", "stately"), lift=0.45,
      titles=(("High", "Iron", "Eagle", "Storm", "Granite", "Wind-Cut"), ("Pass", "Ridge", "Summit", "Watch", "Crossing", "Stair"))),
    C("moorland ride", ("highland",), modes=("dorian", "mixolydian"), bpm=(132, 150), metres=("6/8",), busy=0.65, weight=0.9,
      leads=("fiddle", "horns", "whistle"), strong=("violins", "trumpet"), under=("horns",), pads=("strings",),
      plucks=("strings", "steel guitar"), figures=("gallop", "pulse"), basses=("celli", "basses"), kit="march",
      drums=("timpani",), grooves=("ride",), lift=0.35,
      titles=(("Moorland", "Hard", "Border", "Gale", "Night", "Courier's"), ("Ride", "Gallop", "Chase", "Run", "Charge"))),
    # --- haunted ----------------------------------------------------------------------------
    C("requiem", ("haunted",), modes=("minor",), bpm=(60, 72), busy=0.3, weight=1.0,
      leads=("english horn", "cello", "oohs"), strong=("violins", "choir"), under=("horns", "trombone"),
      pads=("tremolo", "organ", "strings slow"), pad_ways=("tremolo", "pad"), plucks=("bells", "harpsichord"),
      figures=("toll", "arp"), basses=("basses slow", "celli slow"), kit="orchestra", drums=("timpani", "great drum"),
      grooves=("dirge",), hall=(3.2, 0.34), lift=0.3,
      titles=(("Grave", "Ashen", "Hollow", "Widow's", "Last", "Cold"), ("Requiem", "Vigil", "Procession", "Bell", "Lament", "Vespers"))),
    C("music box", ("haunted",), light=True, modes=("minor", "dorian"), bpm=(88, 104), metres=("3/4",), busy=0.5, weight=0.5,
      leads=("music box", "celesta", "clarinet"), strong=("celesta", "violins slow"), under=("cello",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harpsichord", "pizzicato", "harp"), figures=("oompah", "arp"),
      basses=("celli pizz", "basses pizz"), kit="folk", drums=(), grooves=("tick",), hall=(2.6, 0.3), lift=0.15,
      titles=(("Broken", "Dusty", "Forgotten", "Moth-Eaten", "Porcelain", "Attic"), ("Music Box", "Waltz", "Lullaby", "Nursery", "Doll"))),
    C("danse macabre", ("haunted",), modes=("minor",), bpm=(138, 156), metres=("6/8",), busy=0.7, weight=0.85,
      leads=("fiddle", "clarinet", "oboe"), strong=("violins", "xylophone"), under=("bassoon", "trombone"),
      pads=("tremolo", "strings"), pad_ways=("tremolo",), plucks=("pizzicato", "harpsichord", "xylophone"),
      figures=("oompah", "pulse"), basses=("celli pizz", "bassoon"), kit="orchestra", drums=("timpani",), grooves=("bones",),
      hall=(2.4, 0.26), lift=0.35,
      titles=(("Midnight", "Bone", "Gallows", "Crooked", "Lantern", "Thirteenth"), ("Dance", "Jig", "Revel", "Round", "Caper"))),
    C("moonlit graves", ("haunted",), light=True, modes=("minor", "dorian"), bpm=(64, 78), busy=0.35, weight=0.55,
      leads=("oboe", "flute", "viola"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("strings slow", "oohs"), pad_ways=("pad", "arp"), plucks=("harp", "celesta"), figures=("arp", "rock"),
      basses=("celli slow", "basses pizz"), kit="folk", drums=(), grooves=("sparkle",), hall=(3.0, 0.32), lift=0.15,
      titles=(("Moonlit", "Pale", "Quiet", "Silver", "Sleeping", "Gentle"), ("Graves", "Yew", "Chapel", "Mist", "Epitaph", "Hour"))),
    # --- desert -----------------------------------------------------------------------------
    C("caravan", ("desert",), light=True, modes=("phrygian dominant", "mixolydian"), bpm=(96, 110), busy=0.65, weight=0.65,
      leads=("shenai", "oboe", "guitar"), strong=("shenai", "violins"), under=("english horn",),
      pads=("strings", "strings slow"), pad_ways=("drone",), plucks=("dulcimer", "guitar", "koto"), figures=("pulse", "strum"),
      basses=("fretless", "celli pizz"), kit="hands", drums=(), grooves=("caravan", "darbuka"), hall=(1.6, 0.18), lift=0.2,
      titles=(("Caravan", "Spice", "Oasis", "Camel", "Bazaar", "Date Palm"), ("Trail", "Song", "Market", "Dance", "Road", "Bells"))),
    C("mirage", ("desert",), light=True, modes=("phrygian dominant", "dorian"), bpm=(66, 80), busy=0.4, weight=0.5,
      leads=("pan flute", "english horn", "guitar"), strong=("violins slow", "pan flute"), under=("celli",),
      pads=("strings slow",), pad_ways=("drone", "pad"), plucks=("guitar", "sitar", "harp"), figures=("arp", "rock"),
      basses=("fretless", "celli slow"), kit="hands", drums=(), grooves=("heat",), hall=(2.4, 0.26), lift=0.15,
      titles=(("Mirage", "Noon", "Still", "Shimmering", "Salt", "White"), ("Dunes", "Well", "Haze", "Flats", "Shade", "Sky"))),
    C("sun anvil", ("desert",), modes=("phrygian", "phrygian dominant"), bpm=(72, 86), busy=0.45, weight=0.95,
      leads=("english horn", "shenai", "trumpet"), strong=("brass", "violins"), under=("trombone", "horns"),
      pads=("strings", "tremolo"), pad_ways=("drone", "tremolo"), plucks=("strings", "dulcimer"), figures=("pulse", "gallop"),
      basses=("basses", "celli"), kit="hands", drums=("taiko", "timpani"), grooves=("war camp",), lift=0.4,
      titles=(("Sun", "Scorpion", "Red Rock", "Vulture", "Burning", "Dust"), ("Anvil", "Throne", "Canyon", "March", "Gate", "Storm"))),
    C("sandstorm ride", ("desert",), modes=("phrygian dominant", "minor"), bpm=(120, 134), metres=("7/8", "4/4"), busy=0.7,
      weight=0.9, leads=("shenai", "fiddle", "oboe"), strong=("violins", "trumpet"), under=("horns",), pads=("strings",),
      pad_ways=("drone", "pad"), plucks=("dulcimer", "strings", "guitar"), figures=("pulse", "gallop"),
      basses=("celli", "fretless"), kit="hands", drums=("taiko",), grooves=("darbuka", "war camp"), lift=0.35,
      titles=(("Sandstorm", "Raider's", "Jackal", "Mesa", "Red Wind", "Nomad"), ("Ride", "Run", "Dance", "Chase", "Whirl"))),
    # --- jungle -----------------------------------------------------------------------------
    C("canopy", ("jungle",), light=True, modes=("major", "dorian", "mixolydian"), bpm=(100, 116), busy=0.7, weight=0.6,
      leads=("pan flute", "ocarina", "marimba"), strong=("marimba", "flute"), under=("clarinet",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("marimba", "kalimba", "xylophone"), figures=("pattern", "arp"),
      basses=("acoustic bass", "melodic tom"), kit="wood", drums=(), grooves=("canopy", "rain"), hall=(1.8, 0.2), lift=0.2,
      titles=(("Canopy", "Parrot", "Vine", "Monkey", "Orchid", "Waterfall"), ("Song", "Dance", "Trail", "Morning", "Chatter", "Swing"))),
    C("river spirits", ("jungle", "marsh"), light=True, modes=("dorian", "lydian"), bpm=(70, 84), busy=0.4, weight=0.5,
      leads=("shakuhachi", "pan flute", "kalimba"), strong=("shakuhachi", "vibes"), under=("celli",),
      pads=("oohs", "strings slow"), pad_ways=("pad", "arp"), plucks=("kalimba", "harp", "vibes"), figures=("arp", "rock"),
      basses=("fretless", "celli slow"), kit="wood", drums=(), grooves=("rain",), hall=(2.6, 0.28), lift=0.15,
      titles=(("River", "Firefly", "Mist", "Lotus", "Hidden", "Green"), ("Spirits", "Pool", "Shrine", "Dream", "Shallows", "Hollow"))),
    C("prowl", ("jungle",), modes=("minor", "phrygian"), bpm=(126, 144), metres=("6/8",), busy=0.55, weight=0.9,
      leads=("bassoon", "english horn", "shakuhachi"), strong=("horns", "violins"), under=("trombone",),
      pads=("tremolo", "strings"), pad_ways=("tremolo", "drone"), plucks=("marimba", "strings", "xylophone"),
      figures=("pattern", "pulse"), basses=("basses pizz", "melodic tom"), kit="wood", drums=("taiko",), grooves=("hunt",),
      lift=0.35,
      titles=(("Panther", "Raptor", "Fang", "Shadow", "Stalker's", "Tall Grass"), ("Prowl", "Hunt", "Trail", "Drums", "Eyes"))),
    C("swamp fever", ("jungle", "haunted", "marsh"), modes=("minor", "dorian"), bpm=(76, 90), busy=0.45, weight=0.8,
      leads=("clarinet", "bassoon", "fiddle"), strong=("violins", "clarinet"), under=("trombone",),
      pads=("strings slow", "tremolo"), pad_ways=("pad", "tremolo"), plucks=("banjo", "pizzicato", "marimba"),
      figures=("rock", "pulse"), basses=("acoustic bass", "basses pizz"), kit="wood", drums=(), grooves=("bog",),
      hall=(2.2, 0.24), lift=0.25,
      titles=(("Swamp", "Mire", "Croaking", "Black Water", "Witch's", "Mosquito"), ("Fever", "Blues", "Crossing", "Lantern", "Song"))),
    # --- infernal ---------------------------------------------------------------------------
    C("the forge", ("infernal",), modes=("minor", "phrygian"), bpm=(96, 112), busy=0.5, weight=1.0,
      leads=("trombone", "horns", "trumpet"), strong=("brass", "violins"), under=("trombone", "tuba"),
      pads=("tremolo", "strings"), pad_ways=("tremolo", "pad"), plucks=("strings", "bells"), figures=("hammer", "gallop"),
      basses=("basses", "tuba"), kit="orchestra", drums=("taiko", "timpani"), grooves=("anvil",), lift=0.4,
      titles=(("Great", "Black", "Molten", "Iron", "Deep", "Cinder"), ("Forge", "Hammer", "Bellows", "Furnace", "Anvil", "Foundry"))),
    C("ash march", ("infernal",), modes=("minor", "phrygian"), bpm=(84, 96), metres=("4/4", "5/4"), busy=0.4, weight=1.0,
      leads=("horns", "english horn", "trombone"), strong=("trumpet", "choir"), under=("trombone", "horns"),
      pads=("strings", "choir"), pad_ways=("pad", "tremolo"), plucks=("strings",), figures=("pulse", "hammer"),
      basses=("basses", "celli"), kit="orchestra", drums=("timpani", "great drum"), grooves=("march", "dirge"), lift=0.45,
      titles=(("Ash", "Ember", "Scorched", "Black Banner", "Smoke", "Ruin"), ("March", "Legion", "Column", "Road", "Host", "Advance"))),
    C("embers", ("infernal",), light=True, modes=("dorian", "minor"), bpm=(64, 78), busy=0.35, weight=0.5,
      leads=("cello", "english horn", "clarinet"), strong=("violins slow", "horns"), under=("celli",),
      pads=("strings slow",), pad_ways=("pad", "arp"), plucks=("harp", "guitar"), figures=("arp", "rock"),
      basses=("celli slow", "basses pizz"), kit="folk", drums=(), grooves=("sparkle",), hall=(2.6, 0.28), lift=0.15,
      titles=(("Banked", "Dying", "Warm", "Smith's", "Quiet", "Last"), ("Embers", "Coals", "Glow", "Rest", "Hearthstone"))),
    C("lava fields", ("infernal",), modes=("phrygian", "minor"), bpm=(120, 136), busy=0.6, weight=0.95,
      leads=("trumpet", "horns", "oboe"), strong=("brass", "violins"), under=("trombone",), pads=("tremolo",),
      pad_ways=("tremolo",), plucks=("strings", "xylophone"), figures=("gallop", "hammer"), basses=("celli", "basses"),
      kit="orchestra", drums=("taiko", "timpani"), grooves=("anvil", "ride"), lift=0.4,
      titles=(("Lava", "Firewalker's", "Obsidian", "Sulphur", "Red River", "Magma"), ("Fields", "Run", "Crossing", "Dance", "Fury"))),
    # --- regal ------------------------------------------------------------------------------
    C("court dance", ("regal",), light=True, modes=("major", "mixolydian"), bpm=(104, 118), metres=("3/4", "4/4"), busy=0.6,
      weight=0.65, leads=("oboe", "recorder", "violin"), strong=("violins", "oboe"), under=("celli", "bassoon"),
      pads=("strings",), pad_ways=("pad",), plucks=("harpsichord", "pizzicato", "guitar"), figures=("arp", "oompah"),
      basses=("celli", "bassoon"), kit="folk", drums=(), grooves=("courtly",), hall=(1.9, 0.2), lift=0.2,
      titles=(("Courtly", "Queen's", "Garland", "Chancellor's", "Ribbon", "Banquet"), ("Dance", "Minuet", "Galliard", "Pavane", "Air"))),
    C("coronation", ("regal",), modes=("major", "lydian"), bpm=(72, 84), busy=0.4, weight=1.0,
      leads=("horns", "trumpet", "oboe"), strong=("trumpet", "violins"), under=("horns", "trombone"),
      pads=("strings", "brass"), pad_ways=("pad",), plucks=("strings", "harp"), figures=("pulse", "arp"),
      basses=("celli", "basses"), kit="orchestra", drums=("timpani",), grooves=("stately", "march"), lift=0.5,
      titles=(("Coronation", "Crown", "King's", "Banner", "Golden", "Throne"), ("Hymn", "Anthem", "Processional", "Hall", "Oath", "Dawn"))),
    C("city gates", ("regal",), modes=("mixolydian", "major", "dorian"), bpm=(100, 110), busy=0.6, weight=0.9,
      leads=("trumpet", "clarinet", "fiddle"), strong=("trumpet", "violins"), under=("horns",), pads=("strings",),
      plucks=("strings", "pizzicato"), figures=("pulse", "gallop"), basses=("celli", "tuba"), kit="march", drums=("timpani",),
      grooves=("march",), lift=0.4,
      titles=(("City", "Guard's", "Market", "Herald's", "Stone", "Bell Tower"), ("Gates", "Parade", "March", "Square", "Walls", "Watch"))),
    C("cathedral", ("regal", "haunted"), light=True, modes=("dorian", "major", "minor"), bpm=(62, 74), busy=0.3, weight=0.7,
      leads=("oohs", "oboe", "organ"), strong=("choir", "violins slow"), under=("horns",), pads=("organ", "strings slow"),
      pad_ways=("pad",), plucks=("harp", "bells"), figures=("toll", "arp"), basses=("basses slow", "organ"), kit="orchestra",
      drums=(), grooves=("sparkle",), hall=(3.4, 0.36), lift=0.25,
      titles=(("Cathedral", "Vaulted", "Candle", "Stained Glass", "Morning", "Quiet"), ("Light", "Hymn", "Prayer", "Nave", "Choir", "Bells"))),
    # --- mystic -----------------------------------------------------------------------------
    C("moonwell", ("mystic",), light=True, modes=("lydian", "dorian"), bpm=(60, 76), metres=("3/4", "4/4"), busy=0.35,
      weight=0.55, leads=("flute", "ocarina", "oohs"), strong=("violins slow", "flute"), under=("celli",),
      pads=("oohs", "strings slow"), pad_ways=("pad", "arp"), plucks=("harp", "celesta", "vibes"), figures=("arp", "rock"),
      basses=("celli slow", "harp"), kit="folk", drums=(), grooves=("sparkle",), hall=(3.2, 0.34), lift=0.2,
      titles=(("Moonwell", "Starlit", "Silver", "Dreaming", "Elder", "Whispering"), ("Waters", "Glade", "Song", "Boughs", "Vigil", "Light"))),
    C("fireflies", ("mystic",), light=True, modes=("major", "lydian", "mixolydian"), bpm=(92, 108), busy=0.65, weight=0.55,
      leads=("kalimba", "celesta", "flute"), strong=("glock", "flute"), under=("clarinet",), pads=("oohs", "strings slow"),
      pad_ways=("pad",), plucks=("kalimba", "vibes", "harp"), figures=("pattern", "arp"), basses=("fretless", "celli pizz"),
      kit="folk", drums=(), grooves=("sparkle", "tick"), hall=(2.4, 0.26), lift=0.2,
      titles=(("Firefly", "Wisp", "Dewdrop", "Twilight", "Sprite", "Lantern Moth"), ("Dance", "Games", "Flight", "Chase", "Glimmer"))),
    C("ancient ruins", ("mystic",), modes=("minor", "phrygian", "dorian"), bpm=(62, 76), busy=0.35, weight=0.95,
      leads=("english horn", "cello", "oohs"), strong=("violins", "choir"), under=("horns", "trombone"),
      pads=("strings slow", "choir"), pad_ways=("pad", "tremolo"), plucks=("harp", "bells"), figures=("toll", "arp"),
      basses=("basses slow", "celli slow"), kit="orchestra", drums=("timpani", "great drum"), grooves=("dirge", "stately"),
      hall=(3.4, 0.36), lift=0.4,
      titles=(("Sunken", "Elder", "Fallen", "Titan's", "Nameless", "Drowned"), ("Ruins", "Colonnade", "Empire", "Stones", "Halls", "Crown"))),
    C("twilight forest", ("mystic",), modes=("dorian", "minor"), bpm=(84, 98), metres=("6/8", "4/4"), busy=0.5, weight=0.8,
      leads=("clarinet", "viola", "flute"), strong=("violins", "horns"), under=("celli",), pads=("strings", "oohs"),
      pad_ways=("pad", "arp"), plucks=("harp", "pizzicato", "vibes"), figures=("arp", "pulse"), basses=("celli", "basses pizz"),
      kit="folk", drums=("timpani",), grooves=("stately", "sparkle"), hall=(2.6, 0.28), lift=0.3,
      titles=(("Twilight", "Violet", "Owl", "Thornwood", "Dusk", "Antlered"), ("Forest", "Path", "Sentinels", "Hunt", "Canopy", "Song"))),
    # --- the kinds of moment that are not walking about -------------------------------------------
    C("lullaby", ("pastoral", "highland", "regal"), role="night", light=True, modes=("major", "lydian"), bpm=(58, 70),
      metres=("3/4", "4/4"), busy=0.3, weight=0.4, leads=("flute", "clarinet", "celesta"), strong=("violins slow", "flute"),
      under=("celli",), pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harp", "dream piano", "celesta"), figures=("arp", "rock"),
      basses=("celli slow",), kit="folk", drums=(), grooves=("none",), hall=(3.0, 0.32), lift=0.0,
      titles=(("Night", "Sleeping", "Starry", "Shuttered", "Candle", "Crescent"), ("Lullaby", "Watch", "Fields", "Windows", "Hour", "Nocturne"))),
    C("nocturne", ("haunted", "mystic", "jungle"), role="night", modes=("minor", "dorian"), bpm=(56, 68), busy=0.3, weight=0.45,
      leads=("english horn", "viola", "oohs"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("strings slow", "tremolo"), pad_ways=("pad", "tremolo"), plucks=("celesta", "harp", "vibes"), figures=("arp", "toll"),
      basses=("basses slow",), kit="folk", drums=(), grooves=("none",), hall=(3.4, 0.36), lift=0.0,
      titles=(("Owl", "Moonless", "Black", "Whispering", "Cold", "Watchful"), ("Nocturne", "Hours", "Woods", "Vigil", "Night", "Dark"))),
    C("desert night", ("desert", "infernal"), role="night", light=True, modes=("phrygian dominant", "dorian"), bpm=(58, 70),
      busy=0.3, weight=0.4, leads=("pan flute", "guitar", "english horn"), strong=("violins slow", "pan flute"), under=("celli",),
      pads=("strings slow",), pad_ways=("drone",), plucks=("guitar", "harp"), figures=("arp", "rock"), basses=("fretless",),
      kit="hands", drums=(), grooves=("none",), hall=(2.8, 0.3), lift=0.0,
      titles=(("Cold", "Thousand", "Jackal", "Silent", "Blue"), ("Stars", "Sands", "Campfire", "Night", "Dunes"))),
    C("tavern", ("pastoral", "regal", "highland"), role="ember", light=True, modes=("major", "mixolydian", "dorian"), bpm=(112, 126),
      busy=0.75, weight=0.6, leads=("fiddle", "accordion", "recorder"), strong=("fiddle", "accordion"), under=("clarinet",),
      pads=("accordion",), pad_ways=("drone", "pad"), plucks=("steel guitar", "mandolin", "banjo"), figures=("strum", "oompah"),
      basses=("acoustic bass",), kit="folk", drums=(), grooves=("claps", "reel"), hall=(1.1, 0.12), lift=0.2,
      titles=(("Full Tankard", "Innkeeper's", "Warm Hearth", "Crooked Stool", "Last Round", "Travellers'"),
              ("Reel", "Song", "Stomp", "Rest", "Fancy"))),
    C("hearth", ("haunted", "mystic", "jungle", "infernal", "desert", "marsh", "frozen"), role="ember", light=True, modes=("dorian", "major"), bpm=(66, 80),
      metres=("3/4", "4/4"), busy=0.4, weight=0.4, leads=("guitar", "clarinet", "cello"), strong=("violin", "flute"), under=("cello",),
      pads=("strings slow",), pad_ways=("pad",), plucks=("guitar", "harp"), figures=("arp", "rock"), basses=("acoustic bass", "celli pizz"),
      kit="folk", drums=(), grooves=("none",), hall=(1.4, 0.15), lift=0.0,
      titles=(("Hearth", "Kettle", "Dry Boots", "Safe", "Shuttered", "Stranger's"), ("Rest", "Fire", "Corner", "Welcome", "Evening"))),
    C("cavern", KINDS_ALL, role="depths",
      modes=("minor", "phrygian"), bpm=(56, 68), busy=0.25, weight=0.6, leads=("bassoon", "english horn", "cello"),
      strong=("horns", "violins slow"), under=("trombone",), pads=("basses slow", "tremolo"), pad_ways=("drone", "tremolo"),
      plucks=("harp", "vibes", "kalimba"), figures=("toll", "rock"), basses=("basses slow",), kit="wood",
      drums=("great drum",), grooves=("drip",), hall=(4.2, 0.45), lift=0.0,
      titles=(("Deep", "Dripping", "Lightless", "Echoing", "Buried", "Cold"), ("Cavern", "Tunnels", "Dark", "Roots", "Hollow", "Stone"))),
    C("crystal cave", KINDS_ALL, role="depths", light=True, modes=("lydian", "dorian"), bpm=(60, 72), busy=0.35, weight=0.45,
      leads=("celesta", "vibes", "flute"), strong=("glock", "violins slow"), under=("celli",), pads=("oohs", "strings slow"),
      pad_ways=("pad", "arp"), plucks=("vibes", "harp", "kalimba"), figures=("arp", "toll"), basses=("celli slow", "contrabass flute"), kit="wood",
      drums=(), grooves=("drip",), hall=(4.2, 0.45), lift=0.0,
      titles=(("Crystal", "Glowing", "Glimmering", "Underground", "Blue"), ("Cave", "Lake", "Grotto", "Veins", "Pool"))),
    C("tempest", KINDS_ALL, role="storm", serves=(1, 2), modes=("minor", "phrygian"), bpm=(126, 142), busy=0.6, weight=1.0,
      leads=("horns", "trumpet", "violins"), strong=("violins", "brass"), under=("trombone", "horns"), pads=("tremolo",),
      pad_ways=("tremolo",), plucks=("strings",), figures=("gallop", "hammer"), basses=("celli", "basses"), kit="orchestra",
      drums=("timpani", "great drum"), grooves=("thunder",), lift=0.4,
      titles=(("Black", "Howling", "Breaking", "Thunder", "Lashing", "Wild"), ("Tempest", "Squall", "Gale", "Skies", "Rain", "Storm"))),
    C("skirmish", ("pastoral", "highland", "regal", "mystic"), role="battle", serves=(2,), modes=("minor", "dorian"), bpm=(138, 154),
      busy=0.65, weight=1.0, leads=("trumpet", "horns", "violins"), strong=("trumpet", "violins"), under=("horns", "trombone"),
      pads=("tremolo", "strings"), pad_ways=("tremolo", "pad"), plucks=("strings",), figures=("gallop", "hammer"),
      basses=("celli", "basses"), kit="march", drums=("timpani",), grooves=("battle",), lift=0.45,
      titles=(("Drawn", "Crossed", "Sudden", "Border", "Bandit", "Road"), ("Steel", "Swords", "Skirmish", "Ambush", "Clash", "Fray"))),
    C("warband", ("desert", "jungle", "infernal", "coast"), role="battle", serves=(2,), modes=("phrygian", "minor", "phrygian dominant"),
      bpm=(132, 148), metres=("4/4", "6/8"), busy=0.6, weight=1.0, leads=("trombone", "shenai", "horns"), strong=("brass", "violins"),
      under=("trombone", "tuba"), pads=("tremolo",), pad_ways=("tremolo", "drone"), plucks=("strings", "marimba"),
      figures=("hammer", "gallop"), basses=("basses", "tuba"), kit="hands", drums=("taiko", "timpani"), grooves=("war drums",),
      lift=0.4,
      titles=(("Blood", "War", "Spear", "Tusk", "Red", "Raider's"), ("Drums", "Band", "Charge", "Fury", "Howl", "Tide"))),
    C("unquiet dead", ("haunted", "frozen"), role="battle", serves=(2,), modes=("minor",), bpm=(136, 150), metres=("6/8", "4/4"), busy=0.6,
      weight=1.0, leads=("violins", "trombone", "xylophone"), strong=("violins", "choir"), under=("trombone", "horns"),
      pads=("tremolo", "organ"), pad_ways=("tremolo",), plucks=("strings", "xylophone", "harpsichord"), figures=("gallop", "hammer"),
      basses=("celli", "basses"), kit="orchestra", drums=("timpani", "great drum"), grooves=("battle", "bones"), lift=0.4,
      titles=(("Unquiet", "Risen", "Shambling", "Grave", "Rattling", "Cursed"), ("Dead", "Host", "Swarm", "Onslaught", "Legion"))),
    C("titan", KINDS_ALL, role="boss", serves=(2,), modes=("minor", "phrygian"), bpm=(92, 106), metres=("4/4", "5/4"), busy=0.45,
      weight=1.0, leads=("trombone", "horns", "choir"), strong=("brass", "choir"), under=("trombone", "tuba"),
      pads=("choir", "organ", "tremolo"), pad_ways=("pad", "tremolo"), plucks=("strings", "bells"), figures=("hammer", "pulse"),
      basses=("basses", "tuba"), kit="orchestra", drums=("taiko", "timpani", "great drum"), grooves=("colossus",),
      hall=(3.0, 0.3), lift=0.5,
      titles=(("Titan", "World-Breaker", "Dread", "Colossus", "Final", "Ancient"), ("Wakes", "Rising", "Judgement", "Wrath", "Reckoning"))),
    # --- more colours (added after the first forty-four: new ones go at the end, so that the ---
    # --- families already written keep the numbers they were written from) ----------------------
    C("sea shanty", ("pastoral", "mystic", "coast"), light=True, modes=("major", "mixolydian", "dorian"), bpm=(132, 150), metres=("6/8",),
      busy=0.65, weight=0.6, leads=("accordion", "fiddle", "whistle"), strong=("fiddle", "accordion"), under=("clarinet",),
      pads=("accordion", "strings"), pad_ways=("drone", "pad"), plucks=("steel guitar", "banjo", "mandolin"),
      figures=("strum", "oompah"), basses=("acoustic bass",), kit="folk", drums=(), grooves=("claps", "jig"), hall=(1.3, 0.14),
      lift=0.25,
      titles=(("Harbour", "Windlass", "Fair Wind", "Gull", "Tidewater", "Deckhand's"), ("Shanty", "Roll", "Reel", "Homecoming", "Song"))),
    C("elven hymn", ("mystic",), light=True, modes=("lydian", "major"), bpm=(56, 68), busy=0.3, weight=0.6,
      leads=("oohs", "flute", "harp"), strong=("oohs", "violins slow"), under=("celli",), pads=("oohs", "strings slow"),
      pad_ways=("pad",), plucks=("harp", "glock", "celesta"), figures=("arp", "toll"), basses=("celli slow", "harp"),
      kit="folk", drums=(), grooves=("sparkle",), hall=(3.6, 0.38), lift=0.3,
      titles=(("Evensong", "Silverleaf", "Starwell", "Dawn Tree", "Moon Priestess", "Elder Grove"), ("Hymn", "Blessing", "Chant", "Canticle"))),
    C("dwarven hall", ("highland", "regal", "frozen"), modes=("dorian", "mixolydian", "minor"), bpm=(92, 108), metres=("3/4", "4/4"), busy=0.5,
      weight=0.95, leads=("horns", "trombone", "bassoon"), strong=("brass", "horns"), under=("tuba", "trombone"),
      pads=("brass", "strings"), pad_ways=("pad", "drone"), plucks=("strings", "bells"), figures=("hammer", "oompah"),
      basses=("tuba", "basses"), kit="orchestra", drums=("timpani", "great drum"), grooves=("anvil", "stately"), hall=(2.8, 0.3),
      lift=0.4,
      titles=(("Thane's", "Deep Hall", "Stout", "Hammerfall", "Stone Father", "Keg"), ("Hall", "Toast", "Oath", "Stomp", "Hearth"))),
    C("plague wind", ("haunted",), modes=("phrygian", "minor"), bpm=(58, 70), metres=("4/4", "5/4"), busy=0.3, weight=0.9,
      leads=("english horn", "viola", "oohs"), strong=("choir", "violins"), under=("trombone", "bassoon"),
      pads=("tremolo", "choir"), pad_ways=("tremolo", "drone"), plucks=("harpsichord", "church bell", "bells"),
      figures=("toll", "rock"), basses=("basses slow",), kit="orchestra", drums=("great drum",), grooves=("dirge", "drip"),
      hall=(3.6, 0.38), lift=0.25,
      titles=(("Plague", "Withered", "Sorrow", "Empty", "Blight", "Carrion"), ("Wind", "Fields", "Village", "Harvest", "Bell", "Road"))),
    C("oasis dance", ("desert",), light=True, modes=("phrygian dominant", "mixolydian", "dorian"), bpm=(118, 132), metres=("7/8",),
      busy=0.7, weight=0.6, leads=("shenai", "guitar", "pan flute"), strong=("shenai", "dulcimer"), under=("english horn",),
      pads=("strings",), pad_ways=("drone",), plucks=("dulcimer", "koto", "guitar"), figures=("pattern", "pulse"),
      basses=("fretless",), kit="hands", drums=(), grooves=("darbuka", "caravan"), hall=(1.5, 0.16), lift=0.2,
      titles=(("Oasis", "Palm Wine", "Fig", "Water Seller's", "Tent", "Dancing Girl's"), ("Dance", "Feast", "Whirl", "Night", "Bells"))),
    C("troll drums", ("jungle",), modes=("minor", "dorian"), bpm=(104, 120), metres=("5/4", "7/8"), busy=0.55, weight=0.9,
      leads=("pan flute", "bassoon", "marimba"), strong=("horns", "marimba"), under=("trombone",), pads=("tremolo", "strings"),
      pad_ways=("drone", "tremolo"), plucks=("marimba", "xylophone", "kalimba"), figures=("pattern", "pulse"),
      basses=("melodic tom", "basses pizz"), kit="wood", drums=("taiko",), grooves=("hunt", "canopy"), lift=0.3,
      titles=(("Voodoo", "Bonfire", "Spirit Mask", "Tusk", "Loa", "Headhunter's"), ("Drums", "Circle", "Rite", "Chant", "Night"))),
    C("frost giant", ("highland", "frozen"), modes=("minor", "phrygian"), bpm=(60, 72), busy=0.3, weight=1.0,
      leads=("trombone", "horns", "english horn"), strong=("brass", "violins"), under=("tuba", "trombone"),
      pads=("tremolo", "strings slow"), pad_ways=("tremolo", "pad"), plucks=("strings", "bells"), figures=("toll", "hammer"),
      basses=("basses slow", "tuba"), kit="orchestra", drums=("great drum", "timpani"), grooves=("dirge", "colossus"),
      hall=(3.4, 0.36), lift=0.4,
      titles=(("Frost", "Glacier", "White", "Winter King's", "Frozen", "Avalanche"), ("Giant", "Throne", "Wastes", "March", "Tomb"))),
    C("pilgrim road", ("pastoral", "regal"), light=True, modes=("major", "mixolydian"), bpm=(88, 100), busy=0.55, weight=0.6,
      leads=("clarinet", "guitar", "recorder"), strong=("violins", "clarinet"), under=("bassoon",), pads=("strings",),
      pad_ways=("pad",), plucks=("guitar", "pizzicato", "twelve string"), figures=("rock", "arp"),
      basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("claps", "courtly"), hall=(1.6, 0.17), lift=0.25,
      titles=(("Pilgrim", "Peddler's", "Easy", "Milestone", "Sunlit", "Crossroads"), ("Road", "Walk", "Ramble", "Whistle", "Miles"))),
    C("forge song", ("infernal", "regal"), light=True, modes=("dorian", "mixolydian"), bpm=(96, 110), busy=0.6, weight=0.65,
      leads=("bassoon", "clarinet", "horns"), strong=("clarinet", "horns"), under=("trombone",), pads=("strings", "accordion"),
      pad_ways=("pad", "drone"), plucks=("pizzicato", "marimba", "strings"), figures=("pulse", "pattern"),
      basses=("acoustic bass", "bassoon"), kit="orchestra", drums=(), grooves=("anvil",), hall=(1.8, 0.2), lift=0.25,
      titles=(("Smith's", "Bellows", "Apprentice", "Tongs", "Whetstone", "Quench"), ("Song", "Work", "Rhythm", "Shift", "Whistle"))),
    C("bazaar", ("desert", "regal"), light=True, modes=("phrygian dominant", "major", "mixolydian"), bpm=(120, 136), busy=0.75, weight=0.6,
      leads=("mandolin", "shenai", "oboe"), strong=("mandolin", "violins"), under=("clarinet",), pads=("strings",),
      pad_ways=("drone", "pad"), plucks=("dulcimer", "guitar", "banjo"), figures=("strum", "pattern"),
      basses=("acoustic bass", "fretless"), kit="hands", drums=(), grooves=("caravan", "claps"), hall=(1.4, 0.15), lift=0.25,
      titles=(("Bazaar", "Haggler's", "Brass Lamp", "Silk", "Coin", "Street Juggler's"), ("Bustle", "Song", "Morning", "Dance", "Trade"))),
    C("drowned bell", ("mystic", "haunted", "marsh", "coast"), modes=("minor", "dorian"), bpm=(60, 72), metres=("3/4", "4/4"), busy=0.3, weight=0.85,
      leads=("oohs", "cello", "english horn"), strong=("choir", "violins slow"), under=("horns",), pads=("strings slow", "oohs"),
      pad_ways=("pad", "tremolo"), plucks=("church bell", "harp", "vibes"), figures=("toll", "arp"), basses=("basses slow",),
      kit="orchestra", drums=("great drum",), grooves=("drip", "dirge"), hall=(3.8, 0.4), lift=0.3,
      titles=(("Drowned", "Tidal", "Lost", "Sunken", "Mist", "Wrecker's"), ("Bell", "Shore", "Fleet", "Chapel", "Watch", "Lament"))),
    C("drinking song", ("highland", "regal", "pastoral", "frozen"), role="ember", light=True, modes=("major", "mixolydian"), bpm=(132, 150),
      metres=("3/4",), busy=0.6, weight=0.6, leads=("accordion", "fiddle", "clarinet"), strong=("accordion", "fiddle"),
      under=("bassoon",), pads=("accordion",), pad_ways=("pad",), plucks=("steel guitar", "banjo"), figures=("oompah",),
      basses=("acoustic bass", "tuba"), kit="folk", drums=(), grooves=("waltz", "claps"), hall=(1.1, 0.12), lift=0.25,
      titles=(("One More", "Brewer's", "Raised Mug", "Barmaid's", "Foaming"), ("Round", "Waltz", "Chorus", "Toast", "Sway"))),
    C("wild hunt", ("mystic", "jungle", "highland", "marsh"), role="battle", serves=(2,), modes=("dorian", "minor"), bpm=(140, 156),
      metres=("6/8",), busy=0.65, weight=1.0, leads=("horns", "violins", "oboe"), strong=("horns", "violins"),
      under=("trombone",), pads=("tremolo", "strings"), pad_ways=("tremolo",), plucks=("strings", "xylophone"),
      figures=("gallop", "pulse"), basses=("celli", "basses"), kit="orchestra", drums=("timpani", "taiko"),
      grooves=("ride", "battle"), lift=0.45,
      titles=(("Wild", "Antlered", "Moonlit", "Baying", "Thorn"), ("Hunt", "Chase", "Pack", "Riders", "Horn"))),
    C("blizzard", ("highland", "mystic", "frozen"), role="storm", serves=(1, 2), modes=("minor", "dorian"), bpm=(118, 132), busy=0.55,
      weight=0.95, leads=("violins", "horns", "piccolo"), strong=("violins", "horns"), under=("trombone",), pads=("tremolo",),
      pad_ways=("tremolo",), plucks=("strings", "glock"), figures=("gallop", "arp"), basses=("celli", "basses"),
      kit="orchestra", drums=("timpani", "great drum"), grooves=("thunder", "sleigh"), lift=0.35,
      titles=(("White", "Blinding", "North", "Howling", "Driving"), ("Blizzard", "Squall", "Wall", "Gale", "Whiteout"))),
    # --- Knight Rock: a band, not an orchestra ------------------------------------------------------
    # Heavy riff guitars, a lead guitar (two of them in thirds at the moment), the
    # bass on the root in steady eighths, a plain hard-hitting kit, and under it a drone as of a
    # hurdy-gurdy. The light ones are the same band unplugged: strummed strings, fiddle and whistle.
    C("open road", ("pastoral", "highland", "coast"), light=True, style="knight", band=True, modes=("mixolydian", "major"), bpm=(112, 126),
      busy=0.65, weight=0.65, leads=("fiddle", "harmonica", "whistle"), strong=("fiddle", "whistle"), under=(),
      pads=("accordion", "rock organ"), pad_ways=("drone", "pad"), plucks=("steel guitar", "twelve string", "mandolin"),
      figures=("strum",), basses=("picked bass",), kit="rock", drums=(), grooves=("tavern rock", "rock"), hall=(1.2, 0.13),
      lift=0.3, titles=(("Open", "Sunny", "Wagon", "Milestone", "Free", "Homeward"), ("Road", "Miles", "Wheels", "Ramble", "Highway"))),
    C("banner ride", ("pastoral", "regal", "highland"), style="knight", band=True, modes=("mixolydian", "dorian"), bpm=(118, 132),
      busy=0.6, weight=0.95, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "pipe drone"),
      pad_ways=("drone",), plucks=("rhythm guitar",), figures=("riff",), basses=("picked bass",), kit="rock", drums=(),
      grooves=("rock", "rock ride"), hall=(1.3, 0.14), lift=0.4,
      titles=(("Banner", "Lionheart", "Steel", "Charger", "King's", "Shield"), ("Ride", "Knights", "Oath", "Thunder", "Vanguard"))),
    C("black chapel", ("haunted",), style="knight", band=True, modes=("minor", "phrygian"), bpm=(76, 88), busy=0.45, weight=1.0,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "organ"), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar",), figures=("riff",), basses=("picked bass",), kit="rock", drums=("church bell",),
      grooves=("half rock",), hall=(2.2, 0.22), lift=0.3,
      titles=(("Black", "Grave", "Midnight", "Raven", "Witching", "Cursed"), ("Chapel", "Sabbath", "Bell", "Mass", "Riders", "Hour"))),
    C("lantern walk", ("haunted", "mystic", "marsh"), light=True, style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 96), busy=0.5,
      weight=0.55, leads=("harmonica", "fiddle", "whistle"), strong=("fiddle", "harmonica"), under=(),
      pads=("rock organ", "strings slow"), pad_ways=("pad",), plucks=("twelve string", "guitar"), figures=("arp", "rock"),
      basses=("picked bass",), kit="room", drums=(), grooves=("brushes",), hall=(1.8, 0.2), lift=0.2,
      titles=(("Lantern", "Foggy", "Crossroads", "Lonesome", "Pale Moon", "Owl"), ("Walk", "Blues", "Ballad", "Road", "Waltz"))),
    C("sand rider", ("desert", "infernal"), style="knight", band=True, modes=("phrygian dominant", "phrygian"), bpm=(120, 134),
      busy=0.6, weight=0.95, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "shenai"),
      pad_ways=("drone",), plucks=("rhythm guitar",), figures=("riff", "chug"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("desert rock", "rock ride"), hall=(1.3, 0.14), lift=0.35,
      titles=(("Sand", "Scorpion", "Mirage", "Red Sun", "Dune", "Cobra"), ("Rider", "Run", "Kings", "Fever", "Strike"))),
    C("oasis shuffle", ("desert", "jungle"), light=True, style="knight", band=True, modes=("mixolydian", "dorian"), bpm=(138, 156),
      metres=("6/8",), busy=0.65, weight=0.6, leads=("mandolin", "whistle", "fiddle"), strong=("mandolin", "fiddle"), under=(),
      pads=("accordion", "rock organ"), pad_ways=("drone", "pad"), plucks=("steel guitar", "banjo"), figures=("strum", "oompah"),
      basses=("picked bass",), kit="room", drums=(), grooves=("shuffle",), hall=(1.2, 0.13), lift=0.25,
      titles=(("Oasis", "Palm", "Lazy River", "Monkey", "Coconut", "Shade Tree"), ("Shuffle", "Swing", "Jig", "Stroll", "Sway"))),
    C("jungle stomp", ("jungle", "marsh"), style="knight", band=True, modes=("minor", "dorian"), bpm=(100, 112), busy=0.55, weight=0.9,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "pan flute"), pad_ways=("drone",),
      plucks=("rhythm guitar",), figures=("riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",),
      grooves=("tom rock",), hall=(1.4, 0.15), lift=0.3,
      titles=(("Jungle", "Tiger", "Vine", "Headhunter", "Gorilla", "Thunder Lizard"), ("Stomp", "Boogie", "Drums", "Crawl", "Fever"))),
    C("forge anthem", ("infernal", "regal"), style="knight", band=True, modes=("minor", "dorian"), bpm=(96, 108), busy=0.5, weight=1.0,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "pipe drone"), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar",), figures=("riff", "hammer"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("anvil rock",), hall=(1.6, 0.17), lift=0.4,
      titles=(("Forge", "Anvil", "Hammer", "Molten", "Ironclad", "Blacksmith's"), ("Anthem", "Thunder", "Law", "Fire", "Hymn"))),
    C("moon glade", ("mystic",), light=True, style="knight", band=True, modes=("lydian", "dorian"), bpm=(80, 92), busy=0.45, weight=0.5,
      leads=("whistle", "ocarina", "harmonica"), strong=("whistle", "fiddle"), under=(), pads=("strings slow", "oohs"),
      pad_ways=("pad",), plucks=("guitar", "twelve string", "harp"), figures=("arp",), basses=("picked bass", "fretless"),
      kit="room", drums=(), grooves=("brushes",), hall=(2.2, 0.24), lift=0.2,
      titles=(("Moon", "Silver", "Starlight", "Willow", "Dreaming", "Fae"), ("Glade", "Ballad", "Serenade", "Waters", "Lullaby"))),
    C("mountain stomp", ("highland", "frozen"), style="knight", band=True, modes=("dorian", "mixolydian"), bpm=(100, 110), busy=0.5, weight=0.95,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("pipe drone", "rock organ"), pad_ways=("drone",),
      plucks=("rhythm guitar",), figures=("riff",), basses=("picked bass",), kit="rock", drums=(), grooves=("half rock", "anvil rock"),
      hall=(1.5, 0.16), lift=0.35,
      titles=(("Mountain", "Stonefist", "Avalanche", "Iron Boot", "Highland", "Ram"), ("Stomp", "March", "Thunder", "Clan", "Pride"))),
    C("tavern rock", KINDS_ALL, role="ember", light=True, style="knight", band=True, modes=("major", "mixolydian"), bpm=(126, 140),
      busy=0.7, weight=0.6, leads=("fiddle", "harmonica", "accordion"), strong=("fiddle", "accordion"), under=(), pads=("accordion",),
      pad_ways=("drone", "pad"), plucks=("steel guitar", "banjo", "mandolin"), figures=("strum",), basses=("picked bass",),
      kit="rock", drums=(), grooves=("tavern rock",), hall=(1.0, 0.11), lift=0.25,
      titles=(("Barrel", "Rowdy", "Last Call", "Full House", "Table-Top", "Landlord's"), ("Rock", "Stomp", "Boogie", "Singalong", "Round"))),
    C("storm rider", KINDS_ALL, role="storm", serves=(1, 2), style="knight", band=True, modes=("minor", "dorian"), bpm=(138, 150),
      busy=0.6, weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar",), figures=("chug", "riff"), basses=("picked bass",), kit="rock", drums=(), grooves=("rock ride",),
      hall=(1.4, 0.15), lift=0.4,
      titles=(("Storm", "Lightning", "Thunder", "Rain", "Black Cloud", "Tempest"), ("Rider", "Runner", "Road", "Chaser", "Rock"))),
    C("battle cry", ("pastoral", "highland", "regal", "mystic"), role="battle", serves=(2,), style="knight", band=True,
      modes=("minor", "dorian"), bpm=(150, 164), busy=0.6, weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(),
      pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar",), figures=("chug", "riff"), basses=("picked bass",),
      kit="rock", drums=(), grooves=("rock ride", "rock"), hall=(1.2, 0.13), lift=0.4,
      titles=(("Battle", "Sword", "Charge", "Steel", "Fury", "Lance"), ("Cry", "Storm", "Song", "Breaker", "Dance"))),
    C("war machine", ("haunted", "desert", "jungle", "infernal"), role="battle", serves=(2,), style="knight", band=True,
      modes=("phrygian", "minor"), bpm=(140, 156), busy=0.55, weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(),
      pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar",), figures=("chug",), basses=("picked bass",), kit="rock",
      drums=("taiko",), grooves=("tom rock", "rock ride"), hall=(1.2, 0.13), lift=0.4,
      titles=(("War", "Siege", "Skull", "Juggernaut", "Blood", "Wrecking"), ("Machine", "Engine", "Crusher", "Hammer", "March"))),
    C("dragon", KINDS_ALL, role="boss", serves=(2,), style="knight", band=True, modes=("minor", "phrygian"), bpm=(92, 104), busy=0.45,
      weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("choir", "rock organ"), pad_ways=("pad",),
      plucks=("rhythm guitar",), figures=("riff", "hammer"), basses=("picked bass",), kit="rock", drums=("church bell", "taiko"),
      grooves=("half rock",), hall=(2.0, 0.2), lift=0.5,
      titles=(("Dragon", "Tyrant", "Doom", "Overlord", "Wyrm", "Last"), ("Fire", "Throne", "Slayer", "Awakens", "Stand"))),
    C("night watch", KINDS_ALL, role="night", light=True, style="knight", band=True, modes=("dorian", "minor"), bpm=(66, 78), busy=0.4,
      weight=0.45, leads=("harmonica", "whistle", "fiddle"), strong=("harmonica", "fiddle"), under=(), pads=("strings slow",),
      pad_ways=("pad",), plucks=("guitar", "twelve string"), figures=("arp", "rock"), basses=("picked bass",), kit="room", drums=(),
      grooves=("none", "brushes"), hall=(2.0, 0.22), lift=0.0,
      titles=(("Night", "Campfire", "Sentry's", "Starless", "Low Moon"), ("Watch", "Ballad", "Blues", "Embers", "Song"))),
    C("deep mine", KINDS_ALL, role="depths", style="knight", band=True, modes=("minor", "phrygian"), bpm=(80, 92), busy=0.4, weight=0.7,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar",),
      figures=("riff",), basses=("picked bass",), kit="rock", drums=(), grooves=("anvil rock",), hall=(3.4, 0.38), lift=0.0,
      titles=(("Deep", "Pickaxe", "Shaft", "Lamp-Lit", "Cave-In"), ("Mine", "Blues", "Echo", "Dig", "Shift"))),
    # --- more Warcraft colours (2026-11-16, played: "need more variety in warcraft"). The heavy music for walking ------
    # --- about was the thinnest: a dark wood had three pieces of its own. New voices: a piano, a bass flute, a bass ------
    # --- clarinet, handbells and a euphonium. ------------------------------------------------------------------------
    C("shadowed wood", ("haunted", "pastoral"), modes=("dorian", "minor"), bpm=(72, 84), metres=("4/4", "6/8"), busy=0.4, weight=0.85,
      leads=("bass flute", "clarinet", "viola"), strong=("violins", "horns"), under=("bass clarinet",),
      pads=("strings slow", "oohs"), pad_ways=("pad", "drone"), plucks=("harp", "celesta", "pizzicato"), figures=("arp", "toll"),
      basses=("celli slow", "basses pizz"), kit="folk", drums=("great drum",), grooves=("rain", "dirge"), hall=(2.8, 0.3), lift=0.25,
      titles=(("Shadowed", "Gloomwood", "Thornbriar", "Ravenhollow", "Bleak", "Grey Bark"), ("Wood", "Thicket", "Path", "Boughs", "Glen", "Deeps"))),
    C("fallen farmstead", ("pastoral", "haunted"), modes=("minor", "dorian"), bpm=(84, 96), metres=("3/4", "4/4"), busy=0.45, weight=0.8,
      leads=("english horn", "cello", "fiddle"), strong=("violins", "horns"), under=("celli",), pads=("strings", "strings slow"),
      pad_ways=("pad", "tremolo"), plucks=("guitar", "harp", "pizzicato"), figures=("rock", "arp"), basses=("celli", "basses pizz"),
      kit="folk", drums=("timpani",), grooves=("waltz", "stately"), hall=(2.2, 0.24), lift=0.3,
      titles=(("Burned", "Empty", "Fallow", "Abandoned", "Last", "Weedgrown"), ("Farmstead", "Furrows", "Barn", "Homestead", "Acre", "Fields"))),
    C("border keep", ("pastoral", "regal", "highland"), modes=("mixolydian", "dorian", "major"), bpm=(100, 112), busy=0.55, weight=0.9,
      leads=("horns", "fiddle", "trumpet"), strong=("trumpet", "violins"), under=("euphonium", "trombone"), pads=("strings", "brass"),
      pad_ways=("pad",), plucks=("strings", "pizzicato", "harp"), figures=("pulse", "gallop"), basses=("celli", "basses"), kit="march",
      drums=("timpani",), grooves=("march", "reel"), hall=(2.0, 0.22), lift=0.45,
      titles=(("Border", "Watchtower", "Westbrook", "Sentinel", "Stonewall", "Bridgeguard"), ("Keep", "Patrol", "Garrison", "Muster", "Post", "Rampart"))),
    C("rain on the roof", ("pastoral", "highland"), light=True, modes=("major", "lydian", "dorian"), bpm=(70, 84), metres=("4/4", "3/4"),
      busy=0.45, weight=0.5, leads=("piano", "oboe", "clarinet"), strong=("violins slow", "piano"), under=("cello",), pads=("strings slow",),
      pad_ways=("pad",), plucks=("piano", "harp"), figures=("arp", "rock"), basses=("celli slow", "basses pizz"), kit="folk", drums=(),
      grooves=("rain", "tick"), hall=(2.4, 0.26), lift=0.2,
      titles=(("Rainy", "Window", "Puddle", "Drizzle", "Grey Morning", "Thatch"), ("Lane", "Song", "Hours", "Roof", "Afternoon", "Pane"))),
    C("forsaken parlour", ("haunted", "regal"), modes=("minor",), bpm=(66, 78), metres=("3/4", "4/4"), busy=0.4, weight=0.8,
      leads=("piano", "cello", "violin"), strong=("violins", "piano"), under=("celli",), pads=("tremolo", "strings slow"),
      pad_ways=("tremolo", "pad"), plucks=("piano", "harpsichord", "celesta"), figures=("arp", "toll"), basses=("celli", "basses slow"),
      kit="orchestra", drums=("timpani",), grooves=("tick", "dirge"), hall=(2.8, 0.3), lift=0.25,
      titles=(("Forsaken", "Dust-Sheet", "Candlelit", "Cracked", "Shuttered", "Widow's"), ("Parlour", "Manor", "Ballroom", "Portrait", "Nocturne", "Stair"))),
    C("witch hollow", ("haunted", "jungle", "marsh"), modes=("phrygian", "minor"), bpm=(96, 110), metres=("5/4", "7/8", "6/8"), busy=0.55, weight=0.8,
      leads=("bass clarinet", "oboe", "fiddle"), strong=("violins", "clarinet"), under=("bassoon",), pads=("tremolo", "oohs"),
      pad_ways=("tremolo", "drone"), plucks=("harpsichord", "pizzicato", "marimba"), figures=("pattern", "oompah"),
      basses=("basses pizz", "bassoon"), kit="wood", drums=(), grooves=("bones", "bog"), hall=(2.2, 0.24), lift=0.3,
      titles=(("Witch", "Hag's", "Toadstool", "Cauldron", "Black Cat", "Hex"), ("Hollow", "Brew", "Hut", "Circle", "Charm", "Ring"))),
    C("spirit grove", ("mystic", "pastoral"), light=True, modes=("lydian", "major"), bpm=(76, 88), metres=("3/4", "6/8"), busy=0.4, weight=0.5,
      leads=("pan flute", "handbells", "flute"), strong=("handbells", "violins slow"), under=("celli", "clarinet"), pads=("oohs", "strings slow"),
      pad_ways=("pad",), plucks=("handbells", "celesta", "harp"), figures=("arp", "pattern"), basses=("celli slow", "celli pizz"),
      kit="folk", drums=(), grooves=("sparkle", "waltz"), hall=(3.0, 0.32), lift=0.2,
      titles=(("Spirit", "Dawnpetal", "Feather", "Wishing", "Sunlit", "Bright"), ("Grove", "Bells", "Spring", "Clearing", "Ring", "Glade"))),
    C("barrow kings", ("highland", "haunted", "frozen"), modes=("minor", "dorian", "phrygian"), bpm=(60, 72), busy=0.3, weight=1.0,
      leads=("euphonium", "cello", "english horn"), strong=("brass", "choir"), under=("tuba", "trombone"), pads=("strings slow", "choir"),
      pad_ways=("drone", "pad"), plucks=("harp", "church bell"), figures=("toll", "arp"), basses=("basses slow", "tuba"), kit="orchestra",
      drums=("great drum", "timpani"), grooves=("dirge", "stately"), hall=(3.2, 0.34), lift=0.35,
      titles=(("Barrow", "Cairn", "Old King's", "Stone Crown", "Long Sleep", "Howe"), ("Kings", "Mound", "Tomb", "Vigil", "Rest", "Lords"))),
    C("cliffside wind", ("highland", "pastoral", "coast"), modes=("dorian", "mixolydian", "minor"), bpm=(108, 122), metres=("6/8",), busy=0.5, weight=0.9,
      leads=("horns", "english horn", "violin"), strong=("violins", "horns"), under=("celli", "trombone"), pads=("strings", "tremolo"),
      pad_ways=("pad", "tremolo"), plucks=("harp", "strings"), figures=("arp", "gallop"), basses=("celli", "basses"), kit="march",
      drums=("timpani",), grooves=("ride", "stately"), hall=(2.6, 0.28), lift=0.45,
      titles=(("Cliffside", "Windswept", "Seawall", "Gull's", "Salt", "Highcliff"), ("Wind", "Heights", "Reach", "Edge", "Bluff", "Lookout"))),
    C("dark ritual", ("infernal", "haunted"), modes=("phrygian", "minor"), bpm=(88, 100), metres=("4/4", "5/4"), busy=0.4, weight=1.0,
      leads=("choir", "trombone", "bass clarinet"), strong=("choir", "brass"), under=("trombone", "tuba"), pads=("organ", "choir"),
      pad_ways=("drone", "pad"), plucks=("strings", "bells"), figures=("hammer", "toll"), basses=("basses", "tuba"), kit="orchestra",
      drums=("taiko", "great drum"), grooves=("war camp", "dirge"), hall=(3.0, 0.32), lift=0.4,
      titles=(("Dark", "Blood", "Shadow", "Cinder", "Black Candle", "Bone"), ("Ritual", "Rite", "Summoning", "Altar", "Pact", "Covenant"))),
    C("savanna", ("desert", "jungle"), light=True, modes=("major", "mixolydian", "dorian"), bpm=(96, 110), metres=("6/8", "4/4"), busy=0.6,
      weight=0.55, leads=("flute", "kalimba", "marimba"), strong=("marimba", "flute"), under=("clarinet",), pads=("strings", "oohs"),
      pad_ways=("pad", "drone"), plucks=("kalimba", "marimba", "guitar"), figures=("pattern", "arp"), basses=("acoustic bass", "fretless"),
      kit="hands", drums=(), grooves=("canopy", "caravan"), hall=(1.8, 0.2), lift=0.2,
      titles=(("Savanna", "Golden", "Acacia", "Grassland", "Zebra", "Long Grass"), ("Morning", "Plains", "Run", "Horizon", "Herd", "Waterhole"))),
    C("temple steps", ("regal", "mystic"), modes=("lydian", "major", "dorian"), bpm=(66, 78), busy=0.35, weight=0.95,
      leads=("choir", "horns", "oboe"), strong=("choir", "trumpet"), under=("horns", "trombone"), pads=("organ", "strings slow"),
      pad_ways=("pad",), plucks=("harp", "handbells"), figures=("toll", "arp"), basses=("basses slow", "organ"), kit="orchestra",
      drums=("timpani",), grooves=("stately", "sparkle"), hall=(3.4, 0.36), lift=0.4,
      titles=(("Temple", "Sunlit", "Marble", "High Altar", "Golden", "Dawnward"), ("Steps", "Light", "Procession", "Spire", "Dawn", "Sanctum"))),
    C("night market", ("regal", "desert"), light=True, modes=("dorian", "mixolydian", "phrygian dominant"), bpm=(100, 114),
      metres=("6/8", "4/4"), busy=0.65, weight=0.55, leads=("clarinet", "mandolin", "violin"), strong=("violin", "clarinet"),
      under=("bassoon",), pads=("strings", "accordion"), pad_ways=("pad", "drone"), plucks=("guitar", "mandolin", "pizzicato"),
      figures=("strum", "oompah"), basses=("acoustic bass", "celli pizz"), kit="hands", drums=(), grooves=("claps", "caravan"),
      hall=(1.6, 0.17), lift=0.25,
      titles=(("Lamplit", "Moonlit", "Back Alley", "Spice", "Lantern", "Late"), ("Market", "Stalls", "Square", "Street", "Crowd", "Lanes"))),
    C("high pasture", ("highland", "pastoral"), light=True, modes=("mixolydian", "major", "dorian"), bpm=(88, 100), metres=("6/8", "3/4"),
      busy=0.55, weight=0.6, leads=("whistle", "oboe", "fiddle"), strong=("violins", "whistle"), under=("horns", "celli"),
      pads=("strings slow", "strings"), pad_ways=("pad", "drone"), plucks=("harp", "steel guitar", "mandolin"), figures=("arp", "strum"),
      basses=("celli pizz", "acoustic bass"), kit="folk", drums=(), grooves=("jig", "sleigh"), hall=(2.0, 0.22), lift=0.3,
      titles=(("High", "Shepherd's", "Cloudy", "Bluebell", "Thistle", "Lark's"), ("Pasture", "Downs", "Slopes", "Fold", "Air", "Hills"))),
    # --- the open country, where most of an evening is spent (2026-11-16: "been hearing the same thing over and ---
    # --- over"): each with a lead the country's other light music does not have. ------------------------------------
    C("orchard morning", ("pastoral",), light=True, modes=("major", "mixolydian"), bpm=(96, 108), metres=("4/4", "6/8"), busy=0.65,
      weight=0.55, leads=("oboe", "bassoon", "flute"), strong=("violins", "oboe"), under=("bassoon", "celli"), pads=("strings", "strings slow"),
      pad_ways=("pad",), plucks=("pizzicato", "marimba", "harp"), figures=("pattern", "oompah"), basses=("basses pizz", "bassoon"),
      kit="folk", drums=(), grooves=("tick", "claps"), hall=(1.8, 0.2), lift=0.25,
      titles=(("Orchard", "Apple", "Cherry", "Hedgerow", "Bumblebee", "Picnic"), ("Morning", "Scherzo", "Caper", "Errand", "Romp", "Trot"))),
    C("sunset hills", ("pastoral", "highland"), light=True, modes=("major", "lydian", "mixolydian"), bpm=(66, 78), metres=("3/4", "4/4"),
      busy=0.35, weight=0.6, leads=("horns", "english horn", "violin"), strong=("violins slow", "horns"), under=("celli",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harp", "guitar"), figures=("arp", "rock"), basses=("celli slow", "basses pizz"),
      kit="folk", drums=(), grooves=("waltz",), hall=(2.6, 0.28), lift=0.35,
      titles=(("Sunset", "Amber", "Evening", "Long Shadow", "Homeward", "Golden"), ("Hills", "Vale", "Rise", "Glow", "Light", "Slope"))),
    C("lakeside reverie", ("pastoral", "mystic"), light=True, modes=("lydian", "major", "dorian"), bpm=(60, 72), metres=("4/4", "3/4"),
      busy=0.3, weight=0.5, leads=("piano", "flute", "cello"), strong=("violins slow", "flute"), under=("celli", "clarinet"),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harp", "piano", "guitar"), figures=("arp", "rock"),
      basses=("celli slow", "basses pizz"), kit="folk", drums=(), grooves=("sparkle", "rain"), hall=(3.0, 0.32), lift=0.2,
      titles=(("Lakeside", "Still Water", "Reed", "Heron", "Mirror", "Lily Pad"), ("Reverie", "Dream", "Hour", "Mere", "Ripples", "Shallows"))),
    C("harvest home", ("pastoral",), light=True, modes=("major", "mixolydian"), bpm=(100, 112), metres=("3/4", "6/8"), busy=0.6, weight=0.65,
      leads=("violin", "eb clarinet", "whistle"), strong=("violins", "horns"), under=("celli", "bassoon"), pads=("strings",), pad_ways=("pad",),
      plucks=("harp", "guitar", "pizzicato"), figures=("arp", "oompah"), basses=("celli pizz", "basses pizz"), kit="folk", drums=("timpani",),
      grooves=("waltz", "jig"), hall=(2.0, 0.22), lift=0.45,
      titles=(("Harvest", "Sheaf", "Hayrick", "Lammas", "Gleaner's", "Bonfire"), ("Home", "Feast", "Supper", "Round", "Thanks", "Ring"))),
    # --- caves and inns: a cave had two pieces, one light and one heavy, so every light cave played the same one ----
    C("glowworm grotto", ("mystic", "jungle", "pastoral", "marsh"), role="depths", light=True, modes=("lydian", "dorian"), bpm=(60, 72),
      metres=("3/4", "4/4"), busy=0.3, weight=0.45, leads=("celesta", "bass flute", "vibes"), strong=("vibes", "oohs"), under=("celli",),
      pads=("oohs", "strings slow"), pad_ways=("pad",), plucks=("harp", "vibes", "celesta"), figures=("arp", "toll"),
      basses=("celli slow", "contrabass flute", "basses pizz"), kit="wood", drums=(), grooves=("drip",), hall=(4.0, 0.42), lift=0.0,
      titles=(("Glowworm", "Lantern", "Starry", "Hidden", "Firefly"), ("Grotto", "Hollow", "Cave", "Chamber", "Den"))),
    C("old mine", ("highland", "infernal", "regal"), role="depths", modes=("minor", "dorian", "phrygian"), bpm=(72, 84), busy=0.35, weight=0.7,
      leads=("bass clarinet", "euphonium", "english horn"), strong=("horns", "violins slow"), under=("trombone",),
      pads=("basses slow", "strings slow"), pad_ways=("drone", "pad"), plucks=("pizzicato", "marimba"), figures=("toll", "pulse"),
      basses=("basses pizz", "tuba"), kit="wood", drums=("great drum",), grooves=("drip", "anvil"), hall=(3.6, 0.38), lift=0.0,
      titles=(("Old", "Lamplit", "Collapsed", "Silver", "Copper", "Abandoned"), ("Mine", "Seam", "Shaft", "Gallery", "Lode", "Workings"))),
    C("crypt", ("haunted", "regal"), role="depths", modes=("minor", "phrygian"), bpm=(56, 66), busy=0.25, weight=0.65,
      leads=("oohs", "cello", "bass flute"), strong=("choir", "violins slow"), under=("celli",), pads=("organ", "tremolo"),
      pad_ways=("drone", "tremolo"), plucks=("church bell", "harp", "celesta"), figures=("toll", "arp"), basses=("basses slow",),
      kit="orchestra", drums=("great drum",), grooves=("drip", "dirge"), hall=(4.2, 0.45), lift=0.0,
      titles=(("Silent", "Sealed", "Dust", "Bone", "Candle", "Forgotten"), ("Crypt", "Ossuary", "Vault", "Tomb", "Catacomb", "Undercroft"))),
    C("fireside", ("pastoral", "highland", "regal", "frozen"), role="ember", light=True, modes=("major", "dorian", "mixolydian"), bpm=(76, 88),
      metres=("3/4", "6/8"), busy=0.45, weight=0.45, leads=("piano", "fiddle", "clarinet"), strong=("fiddle", "piano"), under=("cello",),
      pads=("strings slow", "accordion"), pad_ways=("pad",), plucks=("guitar", "harp"), figures=("arp", "rock"),
      basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("waltz", "tick"), hall=(1.2, 0.13), lift=0.0,
      titles=(("Fireside", "Crackling", "Snug", "Mulled", "Pipe Smoke", "Chimney"), ("Tune", "Corner", "Waltz", "Rest", "Evening", "Glow"))),
    # --- more caves, inns and bosses (2026-11-16, played: "more different cave and special encounter pieces like inns ---
    # --- and caves"): a cave of each kind of place, an inn of each, and bosses other than the titan. -------------------
    C("frozen cavern", ("highland", "mystic", "frozen"), role="depths", light=True, modes=("lydian", "dorian"), bpm=(56, 68), metres=("3/4", "4/4"),
      busy=0.3, weight=0.45, leads=("celesta", "flute", "handbells"), strong=("glock", "violins slow"), under=("celli",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("celesta", "harp", "pizzicato"), figures=("arp", "toll"),
      basses=("celli slow", "basses pizz"), kit="wood", drums=(), grooves=("drip",), hall=(4.4, 0.46), lift=0.0,
      titles=(("Frozen", "Icebound", "Rime", "Glittering", "Blue Ice", "Hoarfrost"), ("Cavern", "Grotto", "Halls", "Vault", "Deep", "Hollow"))),
    C("spider den", ("haunted", "jungle", "marsh"), role="depths", modes=("phrygian", "minor"), bpm=(64, 76), metres=("4/4", "5/4"), busy=0.35,
      weight=0.7, leads=("bass clarinet", "viola", "bassoon"), strong=("violins", "horns"), under=("bassoon",), pads=("tremolo", "basses slow"),
      pad_ways=("tremolo", "drone"), plucks=("pizzicato", "harpsichord", "marimba"), figures=("pattern", "toll"),
      basses=("basses pizz", "bassoon"), kit="wood", drums=("great drum",), grooves=("drip", "bog"), hall=(3.6, 0.38), lift=0.0,
      titles=(("Silken", "Webbed", "Venom", "Brood", "Eight-Eyed", "Skittering"), ("Den", "Nest", "Lair", "Tunnels", "Burrow", "Hollow"))),
    C("lava tube", ("infernal", "desert"), role="depths", modes=("phrygian", "minor"), bpm=(66, 78), busy=0.3, weight=0.8,
      leads=("trombone", "bass clarinet", "english horn"), strong=("brass", "choir"), under=("tuba",), pads=("tremolo", "basses slow"),
      pad_ways=("drone", "tremolo"), plucks=("strings", "bells"), figures=("toll", "hammer"), basses=("basses slow", "tuba"),
      kit="orchestra", drums=("taiko", "great drum"), grooves=("drip", "anvil"), hall=(3.8, 0.4), lift=0.0,
      titles=(("Lava", "Smouldering", "Molten", "Sulphur", "Glowing", "Scorched"), ("Tube", "Vent", "Chasm", "Flow", "Throat", "Deep"))),
    C("sea grotto", ("pastoral", "mystic", "jungle", "coast"), role="depths", light=True, modes=("dorian", "lydian", "mixolydian"), bpm=(60, 72),
      metres=("6/8", "3/4"), busy=0.35, weight=0.45, leads=("flute", "harp", "oohs"), strong=("oohs", "violins slow"), under=("celli",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harp", "vibes", "guitar"), figures=("arp", "rock"),
      basses=("celli slow", "basses pizz"), kit="wood", drums=(), grooves=("drip", "rain"), hall=(4.0, 0.42), lift=0.0,
      titles=(("Sea", "Tidal", "Shell", "Pearl", "Smuggler's", "Echoing"), ("Grotto", "Cave", "Cove", "Arch", "Pool", "Hollow"))),
    C("kobold tunnels", ("pastoral", "highland"), role="depths", light=True, modes=("mixolydian", "dorian"), bpm=(92, 104),
      metres=("4/4", "5/4"), busy=0.55, weight=0.5, leads=("bassoon", "clarinet", "oboe"), strong=("bassoon", "marimba"), under=("tuba",),
      pads=("strings",), pad_ways=("pad",), plucks=("marimba", "pizzicato", "xylophone"), figures=("pattern", "oompah"),
      basses=("basses pizz", "tuba"), kit="wood", drums=(), grooves=("tick", "drip"), hall=(3.0, 0.32), lift=0.0,
      titles=(("Candlelit", "Kobold", "Rickety", "Tallow", "Muddy", "Crooked"), ("Tunnels", "Diggings", "Warren", "Burrow", "Holes", "Mine"))),
    C("bandit hideout", ("desert", "jungle", "pastoral"), role="depths", modes=("phrygian dominant", "dorian", "minor"), bpm=(84, 96),
      busy=0.45, weight=0.65, leads=("shenai", "bass clarinet", "guitar"), strong=("violins", "shenai"), under=("bassoon",),
      pads=("strings", "basses slow"), pad_ways=("drone",), plucks=("dulcimer", "guitar", "pizzicato"), figures=("pulse", "pattern"),
      basses=("fretless", "basses pizz"), kit="hands", drums=(), grooves=("darbuka", "heat"), hall=(3.2, 0.34), lift=0.0,
      titles=(("Bandit", "Outlaw", "Thieves'", "Smuggler", "Hidden", "Masked"), ("Hideout", "Cache", "Lair", "Den", "Stash", "Hole"))),
    C("elven rest", ("mystic", "pastoral"), role="ember", light=True, modes=("lydian", "dorian"), bpm=(60, 72), metres=("3/4", "4/4"),
      busy=0.35, weight=0.4, leads=("harp", "flute", "oohs"), strong=("flute", "violins slow"), under=("celli",), pads=("strings slow", "oohs"),
      pad_ways=("pad",), plucks=("harp", "celesta"), figures=("arp", "rock"), basses=("celli slow", "celli pizz"), kit="folk", drums=(),
      grooves=("sparkle",), hall=(2.4, 0.26), lift=0.0,
      titles=(("Moonlit", "Starleaf", "Silvered", "Quiet", "Willow", "Dreaming"), ("Rest", "Bower", "Haven", "Lodge", "Respite", "Hearth"))),
    C("caravanserai", ("desert", "jungle", "infernal"), role="ember", light=True, modes=("phrygian dominant", "dorian", "mixolydian"),
      bpm=(72, 86), metres=("4/4", "7/8"), busy=0.45, weight=0.45, leads=("shenai", "guitar", "pan flute"), strong=("dulcimer", "violin"),
      under=("cello",), pads=("strings slow",), pad_ways=("drone",), plucks=("dulcimer", "guitar", "harp"), figures=("arp", "pattern"),
      basses=("fretless", "celli pizz"), kit="hands", drums=(), grooves=("heat", "caravan"), hall=(1.6, 0.17), lift=0.0,
      titles=(("Caravanserai", "Lamp-Lit", "Cool", "Courtyard", "Fountain", "Spice Merchant's"), ("Rest", "Evening", "Rug", "Tea", "Shade", "Welcome"))),
    C("lamplit inn", ("haunted", "regal", "marsh"), role="ember", light=True, modes=("minor", "dorian"), bpm=(66, 78), metres=("3/4", "4/4"),
      busy=0.4, weight=0.45, leads=("cello", "clarinet", "piano"), strong=("violin", "piano"), under=("cello",), pads=("strings slow", "organ"),
      pad_ways=("pad",), plucks=("piano", "harp", "celesta"), figures=("arp", "rock"), basses=("acoustic bass", "celli pizz"), kit="folk",
      drums=(), grooves=("tick", "waltz"), hall=(1.4, 0.15), lift=0.0,
      titles=(("Shuttered", "Raven's", "Candlewick", "Last Lamp", "Bolted Door", "Lamplit"), ("Inn", "Room", "Parlour", "Rest", "Waltz", "Vigil"))),
    C("harbour saloon", ("pastoral", "desert", "jungle", "coast"), role="ember", light=True, modes=("major", "mixolydian"), bpm=(104, 118),
      busy=0.7, weight=0.55, leads=("piano", "clarinet", "trumpet"), strong=("piano", "clarinet"), under=("tuba",), pads=("accordion", "strings"),
      pad_ways=("pad",), plucks=("piano", "guitar", "pizzicato"), figures=("oompah", "strum"), basses=("tuba", "acoustic bass"), kit="folk",
      drums=(), grooves=("claps", "tick"), hall=(1.2, 0.13), lift=0.25,
      titles=(("Harbour", "Dockside", "Rum Barrel", "Bilge Rat", "Card Sharp's", "Saltwater"), ("Saloon", "Rag", "Stomp", "Shuffle", "Jig", "Two-Step"))),
    C("dread lord", ("haunted", "infernal"), role="boss", serves=(2,), modes=("phrygian", "minor"), bpm=(84, 96), metres=("4/4", "5/4"),
      busy=0.45, weight=1.0, leads=("choir", "trombone", "violins"), strong=("choir", "brass"), under=("trombone", "tuba"),
      pads=("organ", "tremolo"), pad_ways=("pad", "tremolo"), plucks=("strings", "church bell"), figures=("hammer", "gallop"),
      basses=("basses", "tuba"), kit="orchestra", drums=("great drum", "timpani", "taiko"), grooves=("colossus", "battle"),
      hall=(3.2, 0.32), lift=0.5,
      titles=(("Dread", "Shadow", "Bone", "Black", "Undying", "Plague"), ("Lord", "Throne", "Sovereign", "Master", "Tyrant", "Crown"))),
    C("wild king", ("jungle", "desert", "highland", "pastoral"), role="boss", serves=(2,), modes=("minor", "dorian", "phrygian dominant"),
      bpm=(96, 110), metres=("4/4", "6/8"), busy=0.5, weight=1.0, leads=("horns", "trombone", "shenai"), strong=("brass", "violins"),
      under=("trombone", "tuba"), pads=("tremolo", "strings"), pad_ways=("tremolo", "drone"), plucks=("strings", "marimba"),
      figures=("gallop", "hammer"), basses=("basses", "tuba"), kit="hands", drums=("taiko", "timpani"), grooves=("war drums", "hunt"),
      hall=(2.6, 0.28), lift=0.5,
      titles=(("Wild", "Beast", "Savage", "Primal", "Fang", "Thunder"), ("King", "Chieftain", "Brute", "Alpha", "Warlord", "Lord"))),
    # --- a town's streets and a battleground (2026-11-16, played: "like whenever in an alliance base should be a ------
    # --- family of songs", "or in a battleground, a family"). The town's songs are one family of heraldry: brass and ---
    # --- strings over a courtly march, in every kind of country; the battleground's, war drums from end to end. --------
    C("alliance town", KINDS_ALL, role="town", light=True, modes=("major", "mixolydian", "lydian"), bpm=(96, 108), metres=("4/4", "3/4"),
      busy=0.55, weight=0.7, leads=("trumpet", "horns", "violin"), strong=("trumpet", "violins"), under=("horns", "celli"),
      pads=("strings", "brass"), pad_ways=("pad",), plucks=("harp", "pizzicato", "glock"), figures=("arp", "pulse"),
      basses=("celli pizz", "basses pizz"), kit="march", drums=("timpani",), grooves=("courtly", "march"), hall=(2.2, 0.24), lift=0.35,
      titles=(("Lion's", "Banner", "Bell Tower", "Gatehouse", "Herald's", "Crown"), ("Square", "Gate", "Town", "Welcome", "Muster", "Hall"))),
    C("town square", KINDS_ALL, role="town", light=True, modes=("major", "mixolydian"), bpm=(100, 112), metres=("6/8", "4/4"), busy=0.65,
      weight=0.55, leads=("fiddle", "flute", "clarinet"), strong=("fiddle", "flute"), under=("bassoon",), pads=("accordion", "strings"),
      pad_ways=("pad",), plucks=("guitar", "mandolin", "harp"), figures=("strum", "oompah"), basses=("acoustic bass", "celli pizz"),
      kit="folk", drums=(), grooves=("claps", "jig"), hall=(1.6, 0.17), lift=0.25,
      titles=(("Fountain", "Cobbled", "Lantern Post", "Well", "Baker's", "Cooper's"), ("Square", "Lane", "Morning", "Bustle", "Errand", "Corner"))),
    C("battleground", KINDS_ALL, role="battleground", serves=(0, 1, 2), modes=("minor", "dorian"), bpm=(132, 148), metres=("4/4", "6/8"),
      busy=0.6, weight=1.0, leads=("horns", "trumpet", "violins"), strong=("brass", "violins"), under=("trombone", "horns"),
      pads=("tremolo", "strings"), pad_ways=("tremolo", "pad"), plucks=("strings", "pizzicato"), figures=("gallop", "hammer"),
      basses=("celli", "basses"), kit="march", drums=("timpani", "taiko"), grooves=("battle", "ride"), hall=(2.0, 0.22), lift=0.45,
      titles=(("Rallying", "Banner", "Flag", "Contested", "Front Line", "Standard"), ("Charge", "Clash", "Struggle", "Rally", "Field", "Line"))),
    C("siege line", KINDS_ALL, role="battleground", serves=(0, 1, 2), modes=("phrygian", "minor"), bpm=(120, 132), busy=0.5, weight=1.0,
      leads=("trombone", "choir", "horns"), strong=("brass", "choir"), under=("tuba", "trombone"), pads=("choir", "tremolo"),
      pad_ways=("pad", "tremolo"), plucks=("strings", "bells"), figures=("hammer", "pulse"), basses=("basses", "tuba"), kit="orchestra",
      drums=("taiko", "great drum", "timpani"), grooves=("war drums", "colossus"), hall=(2.4, 0.26), lift=0.5,
      titles=(("Iron", "Siege", "Burning", "Last", "Broken", "Thundering"), ("Line", "Wall", "Bridge", "Ramparts", "Stand", "Breach"))),
    # --- the gaps in every kind of place, by setting and by light (2026-11-16, the night's loop: "make sure by tomorroow ---
    # --- morning we have granularity in locations on all the kinds"). Each fills a cell of kind x setting x light that ---
    # --- had nothing, or darkens a kind that had only bright music. ------------------------------------------------------
    C("frozen lake", ("highland", "mystic", "frozen"), light=True, modes=("lydian", "major", "dorian"), bpm=(66, 78), metres=("3/4",), busy=0.4,
      weight=0.5, leads=("celesta", "flute", "violin"), strong=("violins slow", "glock"), under=("celli",), pads=("strings slow", "oohs"),
      pad_ways=("pad",), plucks=("harp", "celesta", "pizzicato"), figures=("arp", "rock"), basses=("celli slow", "basses pizz"), kit="folk",
      drums=(), grooves=("sleigh", "sparkle"), hall=(3.0, 0.32), lift=0.25,
      titles=(("Frozen", "Moonlit", "Glass", "Still", "Skater's", "Silver"), ("Lake", "Mere", "Ice", "Waltz", "Shallows", "Tarn"))),
    C("snowbound pines", ("highland", "haunted", "frozen"), modes=("minor", "dorian"), bpm=(84, 96), metres=("6/8", "4/4"), busy=0.45, weight=0.85,
      leads=("horns", "english horn", "cello"), strong=("violins", "horns"), under=("trombone", "celli"), pads=("tremolo", "strings slow"),
      pad_ways=("tremolo", "pad"), plucks=("harp", "pizzicato"), figures=("arp", "gallop"), basses=("celli", "basses"), kit="march",
      drums=("timpani",), grooves=("ride", "dirge"), hall=(3.0, 0.32), lift=0.35,
      titles=(("Snowbound", "Wolf", "Black", "Deep", "Howling", "Hunter's"), ("Pines", "Forest", "Timber", "Woods", "Night", "Trail"))),
    C("misty lake", ("haunted", "mystic", "marsh"), light=True, modes=("dorian", "minor"), bpm=(60, 72), metres=("3/4", "4/4"), busy=0.3, weight=0.45,
      leads=("bass flute", "harp", "oohs"), strong=("oohs", "violins slow"), under=("celli",), pads=("strings slow", "oohs"), pad_ways=("pad",),
      plucks=("harp", "celesta", "vibes"), figures=("arp", "rock"), basses=("celli slow", "basses pizz"), kit="folk", drums=(),
      grooves=("drip", "sparkle"), hall=(3.4, 0.36), lift=0.15,
      titles=(("Misty", "Grey", "Veiled", "Drifting", "Pale", "Hushed"), ("Lake", "Water", "Shore", "Reeds", "Mere", "Fog"))),
    C("wisp wood", ("haunted", "pastoral"), light=True, modes=("dorian", "minor"), bpm=(80, 92), metres=("3/4", "6/8"), busy=0.45, weight=0.5,
      leads=("celesta", "clarinet", "viola"), strong=("violins slow", "celesta"), under=("bassoon",), pads=("strings slow", "oohs"),
      pad_ways=("pad",), plucks=("pizzicato", "harpsichord", "harp"), figures=("arp", "oompah"), basses=("celli pizz", "basses pizz"),
      kit="folk", drums=(), grooves=("tick", "sparkle"), hall=(2.8, 0.3), lift=0.2,
      titles=(("Wisp", "Lantern", "Glimmer", "Will-o'", "Faerie", "Twinkling"), ("Wood", "Path", "Lights", "Dance", "Thicket", "Ring"))),
    C("dark road", ("haunted", "pastoral"), modes=("minor", "phrygian"), bpm=(72, 84), busy=0.35, weight=0.85,
      leads=("bass clarinet", "english horn", "cello"), strong=("violins", "horns"), under=("trombone",), pads=("tremolo", "strings slow"),
      pad_ways=("tremolo", "drone"), plucks=("pizzicato", "church bell"), figures=("pulse", "toll"), basses=("basses", "celli"),
      kit="orchestra", drums=("timpani", "great drum"), grooves=("dirge", "march"), hall=(2.8, 0.3), lift=0.3,
      titles=(("Dark", "Gallows", "Crow's", "Old Corpse", "Lonely", "Wagon-Rut"), ("Road", "Way", "Mile", "Track", "Lane", "Crossing"))),
    C("buried tomb", ("desert", "haunted"), modes=("phrygian dominant", "phrygian"), bpm=(60, 72), busy=0.3, weight=0.9,
      leads=("shenai", "choir", "english horn"), strong=("choir", "brass"), under=("trombone", "tuba"), pads=("tremolo", "choir"),
      pad_ways=("drone", "tremolo"), plucks=("dulcimer", "harp", "bells"), figures=("toll", "pulse"), basses=("basses slow", "tuba"),
      kit="hands", drums=("great drum", "taiko"), grooves=("heat", "war camp"), hall=(3.6, 0.38), lift=0.3,
      titles=(("Buried", "Sand-Choked", "Pharaoh's", "Sealed", "Scarab", "Sunken"), ("Tomb", "Kings", "Necropolis", "Dynasty", "Vault", "Sphinx"))),
    C("desert shrine", ("desert", "mystic"), light=True, modes=("dorian", "phrygian dominant", "lydian"), bpm=(66, 78), busy=0.35, weight=0.5,
      leads=("pan flute", "guitar", "handbells"), strong=("pan flute", "violins slow"), under=("cello",), pads=("strings slow", "oohs"),
      pad_ways=("drone", "pad"), plucks=("guitar", "dulcimer", "handbells"), figures=("arp", "pattern"), basses=("fretless", "celli pizz"),
      kit="hands", drums=(), grooves=("heat", "sparkle"), hall=(3.0, 0.32), lift=0.2,
      titles=(("Sun", "Moon", "Pilgrim's", "Lamp", "Wind", "Star"), ("Shrine", "Altar", "Prayer", "Pillar", "Well", "Stone"))),
    C("jungle cliffs", ("jungle", "highland"), modes=("dorian", "minor"), bpm=(96, 108), metres=("6/8", "4/4"), busy=0.5, weight=0.9,
      leads=("horns", "pan flute", "violin"), strong=("violins", "horns"), under=("trombone",), pads=("strings", "tremolo"), pad_ways=("pad", "tremolo"),
      plucks=("marimba", "harp", "strings"), figures=("pattern", "gallop"), basses=("celli", "basses"), kit="wood", drums=("taiko", "timpani"),
      grooves=("hunt", "canopy"), hall=(2.6, 0.28), lift=0.45,
      titles=(("Vine", "Mist", "Eagle", "Waterfall", "Sky", "Jaguar"), ("Cliffs", "Heights", "Crag", "Ledge", "Ridge", "Falls"))),
    C("jungle camp", ("jungle", "pastoral"), light=True, modes=("mixolydian", "major", "dorian"), bpm=(100, 112), metres=("4/4", "6/8"), busy=0.65,
      weight=0.55, leads=("kalimba", "flute", "marimba"), strong=("marimba", "flute"), under=("clarinet",), pads=("strings", "oohs"), pad_ways=("pad",),
      plucks=("kalimba", "guitar", "marimba"), figures=("pattern", "strum"), basses=("acoustic bass", "fretless"), kit="wood", drums=(),
      grooves=("canopy", "claps"), hall=(1.8, 0.2), lift=0.2,
      titles=(("Expedition", "Explorer's", "Bamboo", "Hammock", "Riverboat", "Base"), ("Camp", "Outpost", "Landing", "Stockade", "Post", "Clearing"))),
    C("jungle temple", ("jungle", "mystic"), modes=("phrygian", "dorian", "minor"), bpm=(80, 92), metres=("4/4", "5/4"), busy=0.4, weight=0.95,
      leads=("choir", "shakuhachi", "trombone"), strong=("choir", "brass"), under=("trombone", "tuba"), pads=("choir", "tremolo"),
      pad_ways=("drone", "pad"), plucks=("marimba", "bells", "harp"), figures=("toll", "pattern"), basses=("basses slow", "melodic tom"),
      kit="wood", drums=("taiko", "great drum"), grooves=("hunt", "dirge"), hall=(3.4, 0.36), lift=0.4,
      titles=(("Serpent", "Sunken", "Idol", "Moss-Grown", "Jaguar", "Feathered"), ("Temple", "Ziggurat", "Altar", "Steps", "Pyramid", "Sanctum"))),
    C("volcano peak", ("infernal", "highland"), modes=("phrygian", "minor"), bpm=(88, 100), busy=0.45, weight=1.0,
      leads=("trombone", "horns", "choir"), strong=("brass", "choir"), under=("tuba", "trombone"), pads=("tremolo", "choir"), pad_ways=("tremolo", "drone"),
      plucks=("strings", "bells"), figures=("hammer", "gallop"), basses=("basses", "tuba"), kit="orchestra", drums=("taiko", "timpani", "great drum"),
      grooves=("anvil", "colossus"), hall=(3.0, 0.32), lift=0.45,
      titles=(("Smoking", "Fire", "Cinder", "Ashfall", "Burning", "Black"), ("Peak", "Summit", "Crater", "Mountain", "Caldera", "Crown"))),
    C("harbour town", ("regal", "pastoral", "coast"), light=True, modes=("major", "mixolydian", "lydian"), bpm=(104, 116), metres=("6/8", "4/4"), busy=0.6,
      weight=0.65, leads=("flute", "violin", "trumpet"), strong=("violins", "flute"), under=("horns", "celli"), pads=("strings",), pad_ways=("pad",),
      plucks=("harp", "pizzicato", "guitar"), figures=("arp", "oompah"), basses=("celli pizz", "basses pizz"), kit="march", drums=("timpani",),
      grooves=("courtly", "jig"), hall=(2.2, 0.24), lift=0.35,
      titles=(("Harbour", "Lighthouse", "Seagate", "Admiral's", "Mariner's", "Pier"), ("Town", "Watch", "Promenade", "Quay", "Morning", "Sails"))),
    C("royal gardens", ("regal", "pastoral"), light=True, modes=("major", "lydian"), bpm=(80, 92), metres=("3/4",), busy=0.5, weight=0.5,
      leads=("flute", "oboe", "harpsichord"), strong=("violins slow", "flute"), under=("celli",), pads=("strings slow",), pad_ways=("pad",),
      plucks=("harpsichord", "harp", "pizzicato"), figures=("arp", "oompah"), basses=("celli pizz", "basses pizz"), kit="folk", drums=(),
      grooves=("courtly", "sparkle"), hall=(2.0, 0.22), lift=0.2,
      titles=(("Royal", "Rose", "Fountain", "Topiary", "Queen's", "Summer"), ("Gardens", "Walk", "Arbour", "Terrace", "Parterre", "Hedge"))),
    C("shadow glade", ("mystic", "haunted"), modes=("phrygian", "minor"), bpm=(64, 76), metres=("4/4", "3/4"), busy=0.3, weight=0.85,
      leads=("bass flute", "oohs", "cello"), strong=("choir", "violins slow"), under=("bass clarinet",), pads=("tremolo", "oohs"),
      pad_ways=("tremolo", "drone"), plucks=("harp", "celesta", "vibes"), figures=("toll", "arp"), basses=("basses slow", "celli slow"),
      kit="folk", drums=("great drum",), grooves=("drip", "dirge"), hall=(3.6, 0.38), lift=0.25,
      titles=(("Shadow", "Withered", "Blighted", "Moonless", "Thorned", "Hollow"), ("Glade", "Grove", "Boughs", "Circle", "Clearing", "Wood"))),
    C("moon peak", ("mystic", "highland", "frozen"), light=True, modes=("lydian", "dorian"), bpm=(64, 76), metres=("4/4", "3/4"), busy=0.35, weight=0.55,
      leads=("handbells", "flute", "oohs"), strong=("violins slow", "handbells"), under=("horns",), pads=("oohs", "strings slow"), pad_ways=("pad",),
      plucks=("harp", "handbells", "celesta"), figures=("arp", "toll"), basses=("celli slow", "basses pizz"), kit="folk", drums=(),
      grooves=("sparkle",), hall=(3.4, 0.36), lift=0.3,
      titles=(("Moon", "Star", "Silver", "Owl", "Cloud", "Wind"), ("Peak", "Summit", "Spire", "Heights", "Overlook", "Crest"))),
    C("flooded mill", ("pastoral", "haunted", "marsh"), modes=("minor", "dorian"), bpm=(72, 84), metres=("3/4", "4/4"), busy=0.4, weight=0.8,
      leads=("cello", "english horn", "piano"), strong=("violins", "piano"), under=("celli",), pads=("strings slow", "tremolo"),
      pad_ways=("pad", "tremolo"), plucks=("harp", "piano", "pizzicato"), figures=("arp", "rock"), basses=("celli", "basses pizz"),
      kit="folk", drums=("timpani",), grooves=("rain", "waltz"), hall=(2.6, 0.28), lift=0.3,
      titles=(("Flooded", "Drowned", "Silted", "Broken", "Weir", "Rain-Swollen"), ("Mill", "Wheel", "Sluice", "Millrace", "Pond", "Dam"))),
    C("stone circle", ("highland", "pastoral"), modes=("dorian", "mixolydian", "minor"), bpm=(76, 88), metres=("4/4", "6/8"), busy=0.4, weight=0.75,
      leads=("english horn", "bagpipe", "viola"), strong=("violins", "horns"), under=("celli",), pads=("strings slow", "oohs"), pad_ways=("drone", "pad"),
      plucks=("harp", "pizzicato"), figures=("arp", "toll"), basses=("celli slow", "basses"), kit="march", drums=("great drum",),
      grooves=("dirge", "stately"), hall=(3.2, 0.34), lift=0.3,
      titles=(("Standing", "Old", "Ring", "Sentinel", "Weathered", "Solstice"), ("Stones", "Circle", "Henge", "Menhirs", "Watchers", "Dolmen"))),
    # --- the night (2026-11-16, played: "night should feel like night"): night out of doors is a place of its own now, --
    # --- and had three pieces. One for each kind of place and its ground, quiet, slow and far off. -----------------------
    C("starlit meadow", ("pastoral", "highland"), role="night", light=True, modes=("lydian", "major"), bpm=(56, 68), metres=("3/4", "4/4"),
      busy=0.3, weight=0.4, leads=("flute", "celesta", "clarinet"), strong=("violins slow", "flute"), under=("celli",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("harp", "dream piano", "celesta"), figures=("arp", "rock"), basses=("celli slow",),
      kit="folk", drums=(), grooves=("none", "sparkle"), hall=(3.2, 0.34), lift=0.0,
      titles=(("Starlit", "Dew-Wet", "Sleeping", "Moonbright", "Silver", "Hushed"), ("Meadow", "Fields", "Furrows", "Hay", "Pasture", "Grass"))),
    C("owl wood", ("pastoral", "haunted", "mystic", "marsh"), role="night", light=True, modes=("dorian", "minor"), bpm=(58, 70), metres=("3/4", "4/4"),
      busy=0.3, weight=0.4, leads=("clarinet", "bass flute", "viola"), strong=("violins slow", "clarinet"), under=("celli",),
      pads=("oohs", "strings slow"), pad_ways=("pad",), plucks=("harp", "pizzicato"), figures=("arp", "toll"), basses=("celli slow", "basses pizz"),
      kit="folk", drums=(), grooves=("none", "tick"), hall=(3.4, 0.36), lift=0.0,
      titles=(("Owl", "Moth", "Badger's", "Hollow Oak", "Night", "Bramble"), ("Wood", "Hollow", "Thicket", "Copse", "Boughs", "Path"))),
    C("moonlit shore", ("pastoral", "mystic", "jungle", "coast"), role="night", light=True, modes=("lydian", "dorian"), bpm=(56, 68), metres=("6/8", "3/4"),
      busy=0.3, weight=0.4, leads=("harp", "flute", "oohs"), strong=("oohs", "violins slow"), under=("celli",), pads=("strings slow", "oohs"),
      pad_ways=("pad",), plucks=("harp", "handchimes", "vibes"), figures=("arp", "rock"), basses=("celli slow",), kit="folk", drums=(),
      grooves=("none", "sparkle"), hall=(3.6, 0.38), lift=0.0,
      titles=(("Moonlit", "Low Tide", "Silver", "Sleeping", "Night", "Gentle"), ("Shore", "Sands", "Tide", "Harbour", "Waves", "Cove"))),
    C("village asleep", ("pastoral", "regal", "highland"), role="night", light=True, modes=("major", "dorian"), bpm=(60, 72), metres=("3/4",),
      busy=0.35, weight=0.4, leads=("music box", "celesta", "cello"), strong=("violins slow", "celesta"), under=("cello",),
      pads=("strings slow",), pad_ways=("pad",), plucks=("harp", "dream piano", "celesta"), figures=("oompah", "arp"), basses=("celli pizz",),
      kit="folk", drums=(), grooves=("tick", "none"), hall=(2.6, 0.28), lift=0.0,
      titles=(("Shuttered", "Lamp-Out", "Chimney", "Cradle", "Sleeping", "Curfew"), ("Village", "Rooftops", "Lane", "Bells", "Windows", "Square"))),
    C("frost night", ("highland", "mystic", "frozen"), role="night", light=True, modes=("lydian", "dorian"), bpm=(54, 66), metres=("4/4", "3/4"),
      busy=0.3, weight=0.4, leads=("celesta", "flute", "handbells"), strong=("violins slow", "glock"), under=("celli",),
      pads=("strings slow", "oohs"), pad_ways=("pad",), plucks=("celesta", "handchimes", "harp"), figures=("arp", "toll"), basses=("celli slow",),
      kit="folk", drums=(), grooves=("none", "sparkle"), hall=(3.8, 0.4), lift=0.0,
      titles=(("Frost", "Star", "Northern", "Crystal", "Snow-Lit", "Aurora"), ("Night", "Sky", "Peaks", "Hush", "Lights", "Silence"))),
    C("jungle night", ("jungle", "mystic", "marsh"), role="night", modes=("dorian", "minor"), bpm=(64, 76), busy=0.35, weight=0.5,
      leads=("pan flute", "bass flute", "marimba"), strong=("marimba", "oohs"), under=("celli",), pads=("oohs", "strings slow"),
      pad_ways=("pad", "drone"), plucks=("marimba", "kalimba", "vibes"), figures=("pattern", "arp"), basses=("celli slow", "basses pizz"),
      kit="wood", drums=(), grooves=("rain", "none"), hall=(3.0, 0.32), lift=0.0,
      titles=(("Firefly", "Frog", "Cricket", "Black Water", "Glowing", "Humid"), ("Night", "Chorus", "Dark", "Hours", "Swamp", "Canopy"))),
    C("grave watch", ("haunted", "regal"), role="night", modes=("minor", "phrygian"), bpm=(54, 64), busy=0.25, weight=0.5,
      leads=("cello", "oohs", "english horn"), strong=("violins slow", "oohs"), under=("celli",), pads=("strings slow", "organ"),
      pad_ways=("pad", "drone"), plucks=("church bell", "harp"), figures=("toll", "arp"), basses=("basses slow",), kit="orchestra",
      drums=(), grooves=("none", "drip"), hall=(4.0, 0.42), lift=0.0,
      titles=(("Grave", "Sexton's", "Lych-Gate", "Yew", "Midnight", "Mourner's"), ("Watch", "Vigil", "Hour", "Bell", "Lantern", "Candle"))),
    C("ember night", ("infernal", "desert"), role="night", modes=("phrygian", "minor"), bpm=(56, 68), busy=0.25, weight=0.5,
      leads=("bass clarinet", "euphonium", "english horn"), strong=("horns", "violins slow"), under=("trombone",), pads=("strings slow", "tremolo"),
      pad_ways=("drone", "pad"), plucks=("harp", "bells"), figures=("toll", "arp"), basses=("basses slow", "tuba"), kit="orchestra",
      drums=(), grooves=("none", "drip"), hall=(3.4, 0.36), lift=0.0,
      titles=(("Cooling", "Ember", "Ashen", "Smouldering", "Banked", "Red"), ("Night", "Forge", "Glow", "Embers", "Hours", "Coals"))),
    C("moon choir", ("mystic", "regal"), role="night", light=True, modes=("lydian", "dorian"), bpm=(54, 64), busy=0.3, weight=0.45,
      leads=("handbells", "oohs", "flute"), strong=("oohs", "violins slow"), under=("celli",), pads=("oohs", "strings slow"), pad_ways=("pad",),
      plucks=("handbells", "handchimes", "harp"), figures=("arp", "toll"), basses=("celli slow",), kit="folk", drums=(),
      grooves=("sparkle", "none"), hall=(4.0, 0.42), lift=0.0,
      titles=(("Moon", "Elune's", "Silver", "Starlight", "Veiled", "Dreaming"), ("Choir", "Vespers", "Chant", "Song", "Canticle", "Prayer"))),
    # --- camping (2026-11-17: "camping should get its own tunes"): a long wait in one spot out of doors, for a spawn, a --
    # --- rare or a friend. Patient music: a single line over a drone, a slow tick under it, never a climb to a crash. ---
    C("watchfire", ("pastoral", "highland", "regal", "coast"), role="camp", light=True, modes=("dorian", "mixolydian", "major"), bpm=(60, 72),
      metres=("3/4", "6/8", "4/4"), busy=0.3, weight=0.4, leads=("flute", "guitar", "english horn"), strong=("violins slow", "horns"),
      under=("celli",), pads=("strings slow", "oohs"), pad_ways=("drone", "pad"), plucks=("guitar", "harp"), figures=("arp", "rock"),
      basses=("celli slow", "basses pizz"), kit="folk", drums=(), grooves=("tick", "none"), hall=(2.2, 0.26), lift=0.0,
      titles=(("Watchfire", "Patient", "Lantern", "Long", "Quiet", "Woodsmoke"), ("Watch", "Vigil", "Wait", "Camp", "Hours", "Fire"))),
    C("still hunt", ("jungle", "desert", "mystic"), role="camp", modes=("dorian", "phrygian dominant", "minor"), bpm=(64, 76),
      metres=("4/4", "5/4"), busy=0.35, weight=0.55, leads=("bass flute", "shenai", "marimba"), strong=("violins slow", "oohs"),
      under=("bassoon",), pads=("strings slow", "basses slow"), pad_ways=("drone",), plucks=("marimba", "dulcimer", "harp"),
      figures=("pattern", "pulse"), basses=("basses pizz", "fretless"), kit="hands", drums=(), grooves=("heat", "canopy"), hall=(2.6, 0.3),
      lift=0.0, titles=(("Still", "Patient", "Hidden", "Crouching", "Watchful", "Silent"), ("Hunt", "Blind", "Wait", "Watch", "Lair", "Ambush"))),
    C("uneasy vigil", ("haunted", "infernal"), role="camp", modes=("minor", "phrygian"), bpm=(56, 66), metres=("4/4", "3/4"), busy=0.25,
      weight=0.6, leads=("cello", "bass clarinet", "oohs"), strong=("choir", "violins slow"), under=("celli",), pads=("tremolo", "organ"),
      pad_ways=("drone", "tremolo"), plucks=("harp", "celesta", "church bell"), figures=("toll", "arp"), basses=("basses slow",),
      kit="orchestra", drums=(), grooves=("dirge", "drip"), hall=(3.2, 0.34), lift=0.0,
      titles=(("Uneasy", "Sleepless", "Wary", "Cold", "Ashen", "Hollow"), ("Vigil", "Watch", "Wait", "Hours", "Camp", "Night"))),
    C("campfire", KINDS_ALL, role="camp", light=True, style="knight", band=True, modes=("mixolydian", "dorian", "major"), bpm=(84, 100),
      busy=0.45, weight=0.4, leads=("harmonica", "steel guitar", "fiddle"), strong=("harmonica", "fiddle"), under=(), pads=("accordion",),
      pad_ways=("drone", "pad"), plucks=("guitar", "mandolin", "banjo"), figures=("strum",), basses=("picked bass",), kit="rock", drums=(),
      grooves=("brushes",), hall=(1.4, 0.15), lift=0.0,
      titles=(("Campfire", "Starlit", "Bedroll", "Woodsmoke", "Coffee Pot", "Saddle"), ("Blues", "Strum", "Jam", "Song", "Ballad", "Ramble"))),
    # --- more camps (2026-11-17, afternoon: "we want lots of options of inns camping, caves dungeons and just a not -------
    # --- repetative experienxe"; a camp is heard at every sit-down to eat and drink): a second camp for each sort of -----
    # --- country, with winds, plucks and a ground of its own. Named after every other family, so none is given another title.
    # (The marsh's demo, written with a pad as well as a drone, had 13 to 17 players at once where the other camps have 9 to
    # 13: a four-part string pad. A camp is a line over a drone, so these hold a drone only, of one voice: a hum, a cello,
    # the basses or an organ.)
    C("shepherds rest", ("pastoral", "highland", "regal"), role="camp", light=True, modes=("major", "lydian", "mixolydian"),
      bpm=(58, 70), metres=("3/4", "6/8"), busy=0.3, weight=0.35, leads=("whistle", "recorder", "clarinet"),
      strong=("violins slow", "oohs"), under=("violas",), pads=("oohs", "celli slow"), pad_ways=("drone",),
      plucks=("dulcimer", "harp", "twelve string"), figures=("arp",), basses=("celli slow", "basses pizz"), kit="folk", drums=(),
      grooves=("none", "tick"), hall=(2.4, 0.26), lift=0.0,
      titles=(("Shepherd's", "Hillside", "Folded", "Evening", "Dusk", "Lamb's"), ("Rest", "Star", "Pipe", "Fold", "Hour", "Hush"))),
    C("fen fire", ("jungle", "mystic", "haunted", "marsh"), role="camp", modes=("dorian", "lydian"), bpm=(60, 72), metres=("6/8", "4/4"),
      busy=0.3, weight=0.4, leads=("ocarina", "shakuhachi", "pan flute"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("oohs", "basses slow"), pad_ways=("drone",), plucks=("kalimba", "harp", "celesta"), figures=("arp", "pattern"),
      basses=("fretless", "celli slow"), kit="wood", drums=(), grooves=("drip", "bog"), hall=(2.8, 0.32), lift=0.0,
      titles=(("Fen", "Marsh", "Reed", "Mire", "Wisp", "Heron"), ("Fire", "Lights", "Rest", "Hush", "Glow", "Dusk"))),
    C("oasis embers", ("desert", "infernal"), role="camp", light=True, modes=("phrygian dominant", "dorian"), bpm=(62, 74),
      metres=("4/4", "6/8"), busy=0.3, weight=0.45, leads=("english horn", "clarinet", "sitar"), strong=("violins slow", "oohs"),
      under=("bassoon",), pads=("celli slow", "oohs"), pad_ways=("drone",), plucks=("dulcimer", "harp", "twelve string"),
      figures=("pattern", "arp"), basses=("basses pizz", "fretless"), kit="hands", drums=(), grooves=("heat", "none"),
      hall=(2.2, 0.24), lift=0.0,
      titles=(("Oasis", "Ember", "Dune", "Starlit", "Coal", "Palm"), ("Embers", "Rest", "Coals", "Night", "Hours", "Shade"))),
    C("crows rest", ("haunted", "highland", "frozen"), role="camp", modes=("minor", "dorian"), bpm=(54, 66), metres=("3/4", "4/4"),
      busy=0.25, weight=0.45, leads=("violin", "clarinet", "english horn"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("organ", "basses slow"), pad_ways=("drone",), plucks=("music box", "harp", "celesta"),
      figures=("toll", "arp"), basses=("basses slow", "celli slow"), kit="orchestra", drums=(), grooves=("drip", "none"),
      hall=(3.0, 0.32), lift=0.0,
      titles=(("Crow's", "Lantern", "Grey", "Lonely", "Mist", "Tolling"), ("Rest", "Watch", "Hour", "Light", "Wait", "Heath"))),
    # --- more dungeon bosses (the same afternoon): the kinds of place whose dungeons had only the titan's music. A drowned ---
    # --- horror for the water and the old forests (Blackfathom), a fallen crusader for the halls and the cloisters. ------
    C("deep tide", ("mystic", "jungle", "marsh", "coast"), role="boss", serves=(2,), modes=("dorian", "phrygian"), bpm=(88, 100), metres=("6/8", "4/4"),
      busy=0.45, weight=1.0, leads=("horns", "full choir", "trombone"), strong=("brass", "full choir"), under=("trombone", "tuba"),
      pads=("choir", "tremolo"), pad_ways=("tremolo", "pad"), plucks=("strings", "harp"), figures=("gallop", "hammer"),
      basses=("basses", "contrabassoon"), kit="orchestra", drums=("taiko", "great drum"), grooves=("colossus", "thunder"),
      hall=(3.4, 0.34), lift=0.5,
      titles=(("Abyssal", "Drowned", "Tidal", "Leviathan", "Sunken", "Brine"), ("Tide", "Maw", "Herald", "Horror", "Queen", "Deep"))),
    C("fallen crusade", ("regal", "haunted"), role="boss", serves=(2,), modes=("minor", "phrygian"), bpm=(100, 112), metres=("4/4",),
      busy=0.5, weight=1.0, leads=("trumpet", "choir", "horns"), strong=("brass", "choir"), under=("trombone", "tuba"),
      pads=("organ", "choir"), pad_ways=("pad", "tremolo"), plucks=("strings", "church bell"), figures=("hammer", "gallop"),
      basses=("basses", "tuba"), kit="march", drums=("timpani", "church bell"), grooves=("march", "battle"),
      hall=(3.0, 0.3), lift=0.5,
      titles=(("Crimson", "Fallen", "Zealot", "Scarlet", "Iron", "Penitent"), ("Crusade", "Inquisitor", "Commander", "Paladin", "Warden", "Judge"))),
    # --- the new kinds of place (2026-11-17, evening: "tonight make more types or categories of places and thus the tracks --
    # --- that match them"): music to walk about the marshes, the sea coasts and the snowfields, light and heavy, and a night
    # --- by the sea. Each kind's own colours: the marsh's low reeds, dulcimer and croaking guiro in a slow sway; the coast's
    # --- whistle, fiddle and concertina in a rolling six-eight; the snow's celesta, harp and sleigh bells, and its bare brass.
    C("bog lights", ("marsh", "jungle"), light=True, modes=("dorian", "lydian", "mixolydian"), bpm=(72, 86), metres=("6/8", "4/4"),
      busy=0.45, weight=0.5, leads=("clarinet", "bass flute", "ocarina"), strong=("violins slow", "oohs"), under=("bassoon",),
      # (A pad of one voice, 17:55 the same evening: the first take, with a four-part string pad, opened with nine players and
      # swung only 11 dB, where the light jungle's river spirits open with six and swing 16. A marsh opens on a mist and a reed.)
      pads=("oohs", "celli slow"), pad_ways=("drone", "pad"), plucks=("dulcimer", "kalimba", "harp"), figures=("arp", "pattern"),
      basses=("fretless", "celli pizz"), kit="wood", drums=(), grooves=("bog", "drip"), hall=(2.6, 0.3), lift=0.2,
      titles=(("Bog", "Peat", "Reed", "Heron's", "Frog", "Lantern"), ("Lights", "Glimmer", "Wander", "Song", "Dance", "Lanterns"))),
    C("grey fen", ("marsh", "haunted"), modes=("dorian", "minor", "phrygian"), bpm=(70, 84), metres=("6/8", "4/4"), busy=0.4, weight=0.85,
      leads=("bass clarinet", "english horn", "cello"), strong=("violins", "horns"), under=("celli",), pads=("tremolo", "strings slow"),
      pad_ways=("tremolo", "drone"), plucks=("harp", "dulcimer"), figures=("pulse", "arp"), basses=("basses", "celli slow"), kit="wood",
      drums=("great drum",), grooves=("bog", "drip"), hall=(2.8, 0.3), lift=0.25,
      titles=(("Grey", "Sunken", "Weeping", "Sodden", "Mire", "Bitter"), ("Fen", "Causeway", "Reach", "Mere", "Fenland", "Water"))),
    C("sea breeze", ("coast", "pastoral"), light=True, modes=("mixolydian", "major", "dorian"), bpm=(104, 120), metres=("6/8",),
      busy=0.6, weight=0.6, leads=("whistle", "fiddle", "flute"), strong=("violins", "horns"), under=("celli",),
      pads=("accordion", "strings slow"), pad_ways=("pad", "drone"), plucks=("harp", "guitar", "mandolin"), figures=("arp", "strum"),
      basses=("celli pizz", "basses pizz"), kit="folk", drums=(), grooves=("jig", "sparkle"), hall=(2.0, 0.22), lift=0.3,
      titles=(("Salt", "Gull's", "Spray", "Morning", "Bright", "Sailor's"), ("Breeze", "Jig", "Wind", "Air", "Hornpipe", "Tide"))),
    C("salt road", ("coast", "highland"), modes=("dorian", "minor", "mixolydian"), bpm=(84, 98), metres=("6/8", "4/4"), busy=0.5,
      weight=0.9, leads=("horns", "english horn", "violins"), strong=("brass", "violins"), under=("trombone", "celli"),
      pads=("strings slow", "tremolo"), pad_ways=("pad", "tremolo"), plucks=("harp", "pizzicato"), figures=("pulse", "gallop"),
      basses=("celli", "basses"), kit="orchestra", drums=("timpani",), grooves=("stately", "tick"), hall=(2.6, 0.28), lift=0.4,
      titles=(("Storm", "Cliff", "Wrecker's", "Grey", "Seawall", "Headland"), ("Road", "Watch", "Crossing", "Reach", "Coast", "Light"))),
    C("lighthouse", ("coast", "mystic"), role="night", light=True, modes=("lydian", "dorian"), bpm=(56, 68), metres=("3/4", "6/8"),
      busy=0.3, weight=0.4, leads=("flute", "english horn", "violin"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("oohs", "celli slow"), pad_ways=("drone",), plucks=("harp", "celesta"), figures=("arp",), basses=("celli slow", "basses slow"),
      kit="folk", drums=(), grooves=("none", "tick"), hall=(2.6, 0.3), lift=0.0,
      titles=(("Lighthouse", "Beacon", "Keeper's", "Tideless", "Lamp", "Harbour"), ("Night", "Lullaby", "Vigil", "Hours", "Glow", "Dream"))),
    C("ice fields", ("frozen", "highland"), light=True, modes=("lydian", "major", "dorian"), bpm=(66, 80), metres=("3/4", "4/4"),
      busy=0.4, weight=0.5, leads=("flute", "clarinet", "oboe"), strong=("violins slow", "horns"), under=("violas",),
      pads=("strings slow", "oohs"), pad_ways=("pad", "drone"), plucks=("celesta", "harp", "pizzicato"), figures=("arp",),
      basses=("celli pizz", "basses slow"), kit="folk", drums=(), grooves=("sleigh", "none"), hall=(3.0, 0.32), lift=0.2,
      titles=(("Hoarfrost", "Glittering", "Snowlit", "Starry", "Crystal", "White"), ("Fields", "Waltz", "Drift", "Hush", "Morning", "Glitter"))),
    C("white waste", ("frozen", "haunted"), modes=("minor", "phrygian", "dorian"), bpm=(60, 74), metres=("4/4", "3/4"), busy=0.35,
      weight=0.95, leads=("horns", "cello", "english horn"), strong=("brass", "choir"), under=("trombone", "tuba"), pads=("tremolo", "choir"),
      pad_ways=("tremolo", "drone"), plucks=("harp", "strings"), figures=("pulse", "toll"), basses=("basses", "contrabassoon"),
      kit="orchestra", drums=("timpani", "great drum"), grooves=("dirge", "stately"), hall=(3.4, 0.34), lift=0.3,
      titles=(("Howling", "Bitter", "Endless", "Pale", "Frozen", "Silent"), ("Waste", "Expanse", "Silence", "Wind", "March", "Tundra"))),
    # --- and music of their own for every moment there ("it only matters if those new categories have different families of
    # --- songs", the same evening): the marsh's night, inn, cave, camp and boss; the coast's inn, cave, camp, boss and storm;
    # --- the snow's night, inn, cave, camp, boss and storm.
    C("frog chorus", ("marsh", "jungle"), role="night", light=True, modes=("dorian", "lydian"), bpm=(56, 68), metres=("6/8", "4/4"),
      busy=0.3, weight=0.4, leads=("bass flute", "clarinet", "ocarina"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("oohs", "basses slow"), pad_ways=("drone",), plucks=("kalimba", "harp"), figures=("arp", "pattern"),
      basses=("fretless", "celli slow"), kit="wood", drums=(), grooves=("bog", "none"), hall=(2.8, 0.32), lift=0.0,
      titles=(("Frog", "Firefly", "Bullfrog", "Moonlit", "Cattail", "Croaking"), ("Chorus", "Night", "Serenade", "Hours", "Hush", "Song"))),
    C("bog inn", ("marsh", "haunted"), role="ember", light=True, modes=("dorian", "mixolydian", "minor"), bpm=(86, 100),
      metres=("6/8", "3/4"), busy=0.5, weight=0.45, leads=("accordion", "fiddle", "clarinet"), strong=("fiddle", "accordion"),
      under=("celli",), pads=("accordion", "celli slow"), pad_ways=("pad", "drone"), plucks=("banjo", "guitar", "dulcimer"),
      figures=("strum", "arp"), basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("waltz", "tick"),
      hall=(1.5, 0.18), lift=0.15,
      titles=(("Mudlark", "Peatsmoke", "Sodden", "Lamplit", "Reedcutter", "Stilt"), ("Inn", "Taproom", "Supper", "Hearth", "Table", "Evening"))),
    C("drowned grotto", ("marsh", "mystic"), role="depths", modes=("dorian", "phrygian", "minor"), bpm=(60, 72), metres=("4/4", "6/8"),
      busy=0.3, weight=0.6, leads=("bass clarinet", "shakuhachi", "oohs"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("oohs", "basses slow"), pad_ways=("drone",), plucks=("harp", "kalimba"), figures=("arp", "pattern"),
      basses=("basses slow", "fretless"), kit="wood", drums=(), grooves=("drip", "none"), hall=(4.0, 0.42), lift=0.0,
      titles=(("Drowned", "Sunken", "Weed-Choked", "Dripping", "Mossy", "Silted"), ("Grotto", "Hollow", "Cellar", "Burrow", "Vault", "Depths"))),
    C("reed fire", ("marsh", "pastoral"), role="camp", light=True, modes=("mixolydian", "dorian"), bpm=(62, 74), metres=("6/8", "3/4"),
      busy=0.3, weight=0.35, leads=("pan flute", "clarinet", "whistle"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("oohs", "celli slow"), pad_ways=("drone",), plucks=("dulcimer", "harp"), figures=("arp",), basses=("celli slow", "basses pizz"),
      kit="wood", drums=(), grooves=("drip", "none"), hall=(2.4, 0.26), lift=0.0,
      titles=(("Reed", "Rushlight", "Punt", "Willow", "Marsh", "Peat"), ("Fire", "Camp", "Glow", "Rest", "Embers", "Smoke"))),
    C("bog beast", ("marsh", "jungle"), role="boss", serves=(2,), modes=("phrygian", "minor", "dorian"), bpm=(84, 96), metres=("6/8", "4/4"),
      busy=0.45, weight=1.0, leads=("trombone", "full choir", "horns"), strong=("brass", "full choir"), under=("trombone", "tuba"),
      pads=("tremolo", "choir"), pad_ways=("tremolo", "pad"), plucks=("strings", "harp"), figures=("gallop", "hammer"),
      basses=("basses", "contrabassoon"), kit="orchestra", drums=("taiko", "great drum"), grooves=("colossus", "battle"),
      hall=(3.0, 0.3), lift=0.5,
      titles=(("Bog", "Mire", "Swamp", "Rotting", "Sunken", "Fen"), ("Beast", "Hydra", "Horror", "King", "Wyrm", "Maw"))),
    C("sailors rest", ("coast", "pastoral"), role="ember", light=True, modes=("major", "mixolydian", "dorian"), bpm=(110, 126),
      metres=("6/8",), busy=0.6, weight=0.45, leads=("fiddle", "whistle", "accordion"), strong=("fiddle", "accordion"), under=("celli",),
      pads=("accordion", "celli slow"), pad_ways=("pad", "drone"), plucks=("guitar", "mandolin", "harp"), figures=("strum", "arp"),
      basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("jig", "reel"), hall=(1.5, 0.16), lift=0.2,
      titles=(("Sailors", "Bosun's", "Mariner's", "Anchor", "Salty", "Quayside"), ("Rest", "Hornpipe", "Taproom", "Shanty", "Round", "Reel"))),
    C("tide cave", ("coast", "mystic"), role="depths", modes=("dorian", "lydian", "minor"), bpm=(58, 70), metres=("6/8", "4/4"),
      busy=0.3, weight=0.55, leads=("english horn", "flute", "oohs"), strong=("violins slow", "oohs"), under=("celli",),
      pads=("oohs", "basses slow"), pad_ways=("drone",), plucks=("harp", "celesta"), figures=("arp",), basses=("basses slow", "celli slow"),
      kit="folk", drums=(), grooves=("drip", "none"), hall=(3.8, 0.4), lift=0.0,
      titles=(("Tide", "Echoing", "Barnacle", "Wreck", "Low-Tide", "Seaglass"), ("Cave", "Cove", "Hollow", "Cellar", "Grotto", "Run"))),
    C("driftwood fire", ("coast", "pastoral"), role="camp", light=True, modes=("mixolydian", "major", "dorian"), bpm=(64, 76),
      metres=("6/8", "4/4"), busy=0.3, weight=0.35, leads=("whistle", "guitar", "english horn"), strong=("violins slow", "oohs"),
      under=("celli",), pads=("oohs", "celli slow"), pad_ways=("drone",), plucks=("guitar", "harp"), figures=("arp",),
      basses=("celli slow", "basses pizz"), kit="folk", drums=(), grooves=("none", "tick"), hall=(2.2, 0.24), lift=0.0,
      titles=(("Driftwood", "Beach", "Shell", "Dune-Grass", "Tidewrack", "Starlit"), ("Fire", "Camp", "Embers", "Watch", "Rest", "Glow"))),
    C("sea king", ("coast", "haunted"), role="boss", serves=(2,), modes=("minor", "phrygian", "dorian"), bpm=(100, 112), metres=("6/8", "4/4"),
      busy=0.5, weight=1.0, leads=("horns", "trombone", "full choir"), strong=("brass", "full choir"), under=("trombone", "tuba"),
      pads=("tremolo", "organ"), pad_ways=("tremolo", "pad"), plucks=("strings", "harp"), figures=("gallop", "hammer"),
      basses=("basses", "tuba"), kit="orchestra", drums=("timpani", "taiko"), grooves=("battle", "colossus"), hall=(2.8, 0.28), lift=0.5,
      titles=(("Pirate", "Drowned", "Corsair", "Kraken", "Black-Sail", "Reef"), ("King", "Captain", "Admiral", "Queen", "Reaver", "Lord"))),
    C("sea storm", ("coast", "highland"), role="storm", serves=(1, 2), modes=("minor", "dorian"), bpm=(126, 140), metres=("6/8", "4/4"),
      busy=0.6, weight=1.0, leads=("horns", "violins", "trumpet"), strong=("brass", "violins"), under=("trombone", "celli"),
      pads=("tremolo", "strings"), pad_ways=("tremolo",), plucks=("strings", "harp"), figures=("gallop", "hammer"), basses=("celli", "basses"),
      kit="orchestra", drums=("timpani", "great drum"), grooves=("thunder",), hall=(2.6, 0.3), lift=0.4,
      titles=(("Gale", "Squall", "Breaker", "Rogue", "Thundering", "Spindrift"), ("Swell", "Surge", "Breakers", "Seas", "Gale", "Waves"))),
    C("aurora", ("frozen", "mystic"), role="night", light=True, modes=("lydian", "major"), bpm=(52, 64), metres=("3/4", "4/4"), busy=0.3,
      weight=0.4, leads=("flute", "violin", "oohs"), strong=("violins slow", "oohs"), under=("celli",), pads=("oohs", "celli slow"),
      pad_ways=("drone",), plucks=("celesta", "harp", "pizzicato"), figures=("arp",), basses=("celli slow", "basses slow"), kit="folk", drums=(),
      grooves=("none", "tick"), hall=(3.4, 0.36), lift=0.0,
      titles=(("Aurora", "Northern", "Shimmering", "Polar", "Starfall", "Arctic"), ("Lights", "Veil", "Night", "Ribbon", "Glow", "Dream"))),
    C("mead hall", ("frozen", "highland"), role="ember", light=True, modes=("mixolydian", "dorian", "major"), bpm=(100, 116),
      metres=("3/4", "6/8"), busy=0.55, weight=0.5, leads=("fiddle", "accordion", "whistle"), strong=("fiddle", "horns"), under=("celli",),
      pads=("accordion", "celli slow"), pad_ways=("pad", "drone"), plucks=("guitar", "harp", "mandolin"), figures=("strum", "arp"),
      basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("waltz", "reel"), hall=(1.8, 0.2), lift=0.2,
      titles=(("Mead", "Snowed-In", "Thane's", "Frostbeard", "Honeyed", "Longhouse"), ("Hall", "Toast", "Feast", "Waltz", "Round", "Cup"))),
    C("ice cave", ("frozen", "mystic"), role="depths", light=True, modes=("lydian", "dorian"), bpm=(54, 66), metres=("3/4", "4/4"),
      busy=0.3, weight=0.45, leads=("flute", "oboe", "oohs"), strong=("violins slow", "oohs"), under=("violas",), pads=("oohs", "basses slow"),
      pad_ways=("drone",), plucks=("celesta", "harp", "pizzicato"), figures=("arp",), basses=("celli slow", "basses slow"), kit="folk", drums=(),
      grooves=("drip", "none"), hall=(4.4, 0.45), lift=0.0,
      titles=(("Glass", "Blue", "Icicle", "Hoarfrost", "Rimed", "Sapphire"), ("Cave", "Hollow", "Halls", "Vault", "Chamber", "Grotto"))),
    C("frost camp", ("frozen", "highland"), role="camp", modes=("dorian", "minor", "lydian"), bpm=(58, 70), metres=("3/4", "4/4"), busy=0.25,
      weight=0.4, leads=("english horn", "flute", "clarinet"), strong=("violins slow", "oohs"), under=("celli",), pads=("celli slow", "oohs"),
      pad_ways=("drone",), plucks=("harp", "guitar", "celesta"), figures=("arp",), basses=("celli slow", "basses slow"), kit="folk", drums=(),
      grooves=("none", "tick"), hall=(2.8, 0.3), lift=0.0,
      titles=(("Snowbound", "Frostbitten", "Windbreak", "Huddled", "Long", "Lee-Side"), ("Camp", "Night", "Watch", "Wait", "Fire", "Shelter"))),
    C("frost wyrm", ("frozen", "haunted"), role="boss", serves=(2,), modes=("minor", "phrygian"), bpm=(88, 100), metres=("4/4", "3/4"),
      busy=0.45, weight=1.0, leads=("horns", "full choir", "trombone"), strong=("brass", "full choir"), under=("trombone", "tuba"),
      pads=("choir", "tremolo"), pad_ways=("tremolo", "pad"), plucks=("strings", "bells"), figures=("hammer", "gallop"),
      basses=("basses", "contrabassoon"), kit="orchestra", drums=("timpani", "great drum"), grooves=("colossus", "battle"),
      hall=(3.6, 0.36), lift=0.5,
      titles=(("Frost", "Rime", "Glacial", "Winter", "Ice-Bound", "Bone-White"), ("Wyrm", "Tyrant", "Lich", "Giant", "Queen", "Fang"))),
    C("whiteout", ("frozen", "highland"), role="storm", serves=(1, 2), modes=("minor", "dorian"), bpm=(118, 132), metres=("4/4", "6/8"),
      busy=0.55, weight=1.0, leads=("horns", "violins", "flute"), strong=("brass", "violins"), under=("trombone", "celli"),
      pads=("tremolo", "strings"), pad_ways=("tremolo",), plucks=("strings", "glock"), figures=("gallop", "pulse"), basses=("celli", "basses"),
      kit="orchestra", drums=("timpani",), grooves=("thunder", "sleigh"), hall=(3.0, 0.32), lift=0.3,
      titles=(("Howling", "Blinding", "Driving", "Bitter", "Whirling", "Northern"), ("Gale", "Storm", "Drift", "Squall", "Wind", "Whiteout"))),
    # --- Knight Rock's own music to walk the new kinds of place to ("make sure all genres got the updates around new place --
    # --- categories", the same evening): a swamp boogie of slide and harmonica, a rocking shanty, a riff hammered on a drone.
    C("bayou boogie", ("marsh", "jungle"), light=True, style="knight", band=True, modes=("mixolydian", "dorian", "minor"), bpm=(96, 110),
      # (The lead guitar alone has the tune, as in every band piece: shared with a harmonica it was carried out of its range
      # at the moments. The harmonica holds the chords instead, as a blues harp does.)
      busy=0.55, weight=0.7, leads=("lead guitar",), strong=("lead guitar",), under=(),
      pads=("harmonica", "rock organ"), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "steel guitar"), figures=("riff", "chug"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("half rock", "tom rock"), hall=(1.4, 0.15), lift=0.0,
      # (No key change at its moment: a swamp blues stays home, and lifted, its lead's licks went over the guitar's top.)
      titles=(("Bayou", "Gator", "Muddy", "Catfish", "Moonshine", "Cottonmouth"), ("Boogie", "Shuffle", "Crawl", "Blues", "Strut", "Swagger"))),
    C("sea dog", ("coast", "pastoral"), light=True, style="knight", band=True, modes=("mixolydian", "dorian", "major"), bpm=(120, 136),
      metres=("6/8", "4/4"), busy=0.6, weight=0.7, leads=("lead guitar", "fiddle", "whistle"), strong=("lead guitar", "fiddle"), under=(),
      pads=("accordion", "rock organ"), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "twelve string", "mandolin"),
      figures=("strum", "riff"), basses=("picked bass",), kit="rock", drums=(), grooves=("rock", "tavern rock"), hall=(1.3, 0.14), lift=0.3,
      titles=(("Sea", "Bilge", "Rum", "Anchor", "Scurvy", "Barnacle"), ("Dog", "Rocker", "Runner", "Riot", "Rollers", "Raiders"))),
    C("frost hammer", ("frozen", "highland"), style="knight", band=True, modes=("minor", "dorian", "phrygian"), bpm=(108, 120), busy=0.5,
      weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "oohs"), pad_ways=("drone",),
      plucks=("rhythm guitar",), figures=("riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",),
      grooves=("half rock", "tom rock"), hall=(1.8, 0.2), lift=0.35,
      titles=(("Frost", "Ice", "Winter", "Rime", "Glacier", "Northern"), ("Hammer", "Giant", "Riders", "Anthem", "Wall", "Fist"))),
    # --- More of Knight Rock's walking music for the hills and the fields ("feel like i hear the same knight rock one over and --
    # --- over", 2026-11-17, played in Loch Modan: the band had two light tracks there, of one character). Pads, not drones:
    # --- a drone held through a quiet stretch was the whine of the same evening.
    C("hill country", ("highland", "pastoral", "frozen"), light=True, style="knight", band=True, modes=("mixolydian", "major", "dorian"),
      bpm=(108, 122), busy=0.6, weight=0.6, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",),
      pad_ways=("pad",), plucks=("twelve string", "mandolin", "rhythm guitar"), figures=("strum", "riff"), basses=("picked bass",),
      kit="rock", drums=(), grooves=("rock", "half rock"), hall=(1.3, 0.14), lift=0.3,
      titles=(("Hill", "Granite", "Kinsman's", "Ridge", "Stonecutter's", "Thane's"), ("Country", "Stride", "Ballad", "Lane", "Rover", "Homestead"))),
    C("harvest boogie", ("pastoral", "coast", "regal"), light=True, style="knight", band=True, modes=("major", "mixolydian"),
      bpm=(126, 140), busy=0.65, weight=0.6, leads=("fiddle", "lead guitar"), strong=("lead guitar", "fiddle"), under=(),
      pads=("rock organ", "accordion"), pad_ways=("pad",), plucks=("banjo", "steel guitar", "twelve string"), figures=("strum",),
      basses=("picked bass",), kit="rock", drums=(), grooves=("tavern rock", "rock"), hall=(1.2, 0.13), lift=0.3,
      titles=(("Harvest", "Haystack", "Barnyard", "Market", "Millpond", "Hayride"), ("Boogie", "Shuffle", "Jamboree", "Stomp", "Day", "Run"))),
    C("iron vow", ("highland", "pastoral", "regal"), style="knight", band=True, modes=("dorian", "minor", "mixolydian"), bpm=(96, 110),
      busy=0.5, weight=0.9, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("pad",),
      plucks=("rhythm guitar",), figures=("riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",),
      grooves=("half rock", "rock ride"), hall=(1.6, 0.18), lift=0.35,
      titles=(("Iron", "Oathsworn", "Thunderhead", "Anvil", "Clansman's", "Bastion"), ("Vow", "March", "Gate", "Drum", "Hold", "Creed"))),
    C("free company", ("pastoral", "regal", "highland"), style="knight", band=True, modes=("mixolydian", "dorian"), bpm=(124, 138),
      busy=0.6, weight=0.85, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("pad", "drone"),
      plucks=("rhythm guitar", "twelve string"), figures=("riff", "strum"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("rock", "rock ride"), hall=(1.3, 0.14), lift=0.4,
      titles=(("Free", "Sellsword", "Roving", "Hired", "Wandering", "Mercenary"), ("Company", "Blades", "Riders", "Band", "Lances", "Banners"))),
    # --- Knight Rock's moments, each of which had one character for every kind of place (2026-11-18, night: an inn, a camp, a --
    # --- cave, the night or a storm now changes the song, and the round of what has been heard would go round two tunes). --
    # --- Pads, not drones, in the quiet parts; the tune to one instrument where a second would carry it out of range. --
    C("barroom blues", KINDS_ALL, role="ember", light=True, style="knight", band=True, modes=("mixolydian", "dorian"), bpm=(92, 104),
      busy=0.5, weight=0.55, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("harmonica", "rock organ"), pad_ways=("pad",),
      plucks=("rhythm guitar", "steel guitar"), figures=("riff", "strum"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("half rock", "tavern rock"), hall=(1.1, 0.12), lift=0.0,
      titles=(("Barroom", "Whiskey", "Sawdust", "Lantern", "Last Round", "Back Room"), ("Blues", "Shuffle", "Boogie", "Swing", "Groove", "Slow-Down"))),
    C("dwarf hall", ("highland", "frozen", "regal"), role="ember", style="knight", band=True, modes=("dorian", "mixolydian"), bpm=(112, 124),
      busy=0.6, weight=0.7, leads=("fiddle",), strong=("fiddle",), under=(), pads=("accordion", "rock organ"), pad_ways=("pad",),
      plucks=("rhythm guitar", "mandolin"), figures=("strum", "riff"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("tavern rock", "anvil rock"), hall=(1.6, 0.18), lift=0.25,
      titles=(("Alehouse", "Stonehall", "Tankard", "Hearthfire", "Mead-Bench", "Keg"), ("Stomp", "Roar", "Chorus", "Rumble", "Clamour", "Brawl"))),
    C("road camp", KINDS_ALL, role="camp", light=True, style="knight", band=True, modes=("major", "mixolydian", "dorian"), bpm=(76, 90),
      busy=0.4, weight=0.4, leads=("steel guitar", "fiddle"), strong=("fiddle",), under=(), pads=("strings slow",), pad_ways=("pad",),
      plucks=("twelve string", "guitar"), figures=("strum", "arp"), basses=("picked bass",), kit="room", drums=(),
      grooves=("brushes", "none"), hall=(1.8, 0.2), lift=0.0,
      titles=(("Wayside", "Riverbank", "Moonrise", "Long Night", "Hillside", "Drover's"), ("Camp", "Rest", "Waltz", "Lullaby", "Halt", "Hearth"))),
    C("glow cave", KINDS_ALL, role="depths", light=True, style="knight", band=True, modes=("dorian", "lydian"), bpm=(72, 84), busy=0.35,
      weight=0.5, leads=("steel guitar", "fiddle"), strong=("fiddle",), under=(), pads=("strings slow", "rock organ"), pad_ways=("pad",),
      plucks=("twelve string", "guitar"), figures=("arp",), basses=("picked bass",), kit="room", drums=(), grooves=("brushes",),
      hall=(3.8, 0.42), lift=0.0,
      titles=(("Glimmer", "Crystal", "Dripstone", "Echo", "Glowworm", "Silver"), ("Cave", "Grotto", "Hollow", "Vein", "Chamber", "Seam"))),
    C("low tunnel", KINDS_ALL, role="depths", style="knight", band=True, modes=("phrygian", "minor"), bpm=(70, 82), busy=0.4, weight=0.85,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("pad",), plucks=("rhythm guitar",),
      figures=("chug", "riff"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("half rock", "tom rock"),
      hall=(3.6, 0.4), lift=0.0,
      titles=(("Low", "Black", "Bedrock", "Lightless", "Hollow", "Rockfall"), ("Tunnel", "Crawl", "Delve", "Rumble", "Below", "Deeps"))),
    C("midnight ride", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 96), busy=0.45, weight=0.6,
      leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "strings slow"), pad_ways=("pad",),
      plucks=("twelve string", "rhythm guitar"), figures=("arp", "riff"), basses=("picked bass",), kit="room", drums=(),
      grooves=("brushes", "half rock"), hall=(2.2, 0.24), lift=0.0,
      titles=(("Midnight", "Moonless", "Owl-Light", "Shadow", "Silver Moon", "Dark Lane"), ("Ride", "Rider", "Prowl", "Run", "Patrol", "Vigil"))),
    C("downpour run", KINDS_ALL, role="storm", serves=(1, 2), style="knight", band=True, modes=("minor", "mixolydian"), bpm=(128, 142),
      busy=0.65, weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("pad",),
      plucks=("rhythm guitar",), figures=("chug", "riff"), basses=("picked bass",), kit="rock", drums=("taiko",),
      grooves=("rock", "tom rock"), hall=(1.6, 0.17), lift=0.4,
      titles=(("Thunder", "Downpour", "Gale", "Hailstone", "Iron Sky", "Flood"), ("Run", "March", "Riot", "Charge", "Gallop", "Surge"))),
    # --- Warcraft's storms, which had music of their own only in the hills, the snow, the coast and the mystic places (the
    # --- same night: a storm setting in now changes the song, and fields, jungles, haunted woods heard only "anywhere"'s).
    C("field storm", ("pastoral", "regal", "coast"), role="storm", serves=(1, 2), modes=("minor", "dorian"), bpm=(120, 136),
      metres=("4/4", "6/8"), busy=0.6, weight=1.0, leads=("horns", "violins", "trumpet"), strong=("brass", "violins"),
      under=("trombone", "celli"), pads=("tremolo", "strings"), pad_ways=("tremolo",), plucks=("strings",), figures=("gallop", "pulse"),
      basses=("celli", "basses"), kit="orchestra", drums=("timpani",), grooves=("thunder",), hall=(2.8, 0.3), lift=0.3,
      titles=(("Rolling", "Darkening", "Sudden", "Windblown", "Iron-Grey", "Harvest"), ("Storm", "Thunder", "Squall", "Downpour", "Rain", "Gale"))),
    C("monsoon", ("jungle", "marsh", "desert"), role="storm", serves=(1, 2), modes=("phrygian", "minor"), bpm=(112, 128),
      busy=0.6, weight=1.0, leads=("horns", "violins", "trombone"), strong=("brass", "violins"), under=("trombone", "celli"),
      pads=("tremolo", "strings"), pad_ways=("tremolo",), plucks=("strings", "marimba"), figures=("hammer", "gallop"),
      basses=("celli", "basses"), kit="orchestra", drums=("timpani", "great drum"), grooves=("thunder",), hall=(3.0, 0.32), lift=0.35,
      titles=(("Monsoon", "Drowning", "Warm", "Torrent", "Steaming", "Green"), ("Rains", "Deluge", "Thunder", "Flood", "Squall", "Season"))),
    C("witch storm", ("haunted", "infernal", "mystic"), role="storm", serves=(1, 2), modes=("minor", "phrygian"), bpm=(104, 120),
      busy=0.55, weight=1.0, leads=("horns", "trombone", "violins"), strong=("brass", "violins"), under=("trombone", "tuba"),
      pads=("choir", "tremolo"), pad_ways=("tremolo", "pad"), plucks=("strings",), figures=("hammer", "gallop"),
      basses=("basses", "contrabassoon"), kit="orchestra", drums=("timpani", "great drum"), grooves=("thunder",), hall=(3.4, 0.36), lift=0.4,
      titles=(("Witch", "Grave", "Howling", "Raven", "Bone", "Shrieking"), ("Storm", "Gale", "Tempest", "Squall", "Night", "Thunder"))),
    # --- Knight Rock's towns, a second boss and a battleground (2026-11-18: "then focus on some knight rock for the rest of --
    # --- the day"; the band had none for a town, Stormwind and Ironforge among them, one boss and no battleground). -------
    C("market square", KINDS_ALL, role="town", light=True, serves=(0, 1), style="knight", band=True, modes=("mixolydian", "major"),
      bpm=(104, 116), busy=0.6, weight=0.55, leads=("fiddle", "lead guitar"), strong=("fiddle",), under=(), pads=("accordion", "rock organ"),
      pad_ways=("pad",), plucks=("rhythm guitar", "mandolin", "twelve string"), figures=("strum", "riff"), basses=("picked bass",),
      kit="rock", drums=(), grooves=("shuffle", "tavern rock"), hall=(1.4, 0.15), lift=0.25,
      titles=(("Market", "Cobblestone", "Guildhall", "Fountain", "Merchant's", "Bell Tower"), ("Square", "Shuffle", "Strut", "Day", "Row", "Crossing"))),
    C("royal march", ("regal", "pastoral", "highland", "infernal"), role="town", serves=(0, 1), style="knight", band=True,
      modes=("major", "mixolydian", "dorian"), bpm=(92, 104), busy=0.5, weight=0.85, leads=("lead guitar",), strong=("lead guitar",),
      under=(), pads=("rock organ", "choir"), pad_ways=("pad",), plucks=("rhythm guitar", "twelve string"), figures=("riff", "hammer"),
      basses=("picked bass",), kit="rock", drums=("church bell",), grooves=("half rock", "anvil rock"), hall=(1.9, 0.2), lift=0.35,
      titles=(("King's", "Throne", "Lion's", "Iron", "High", "Banner"), ("March", "Hall", "Gate", "Anthem", "Parade", "Crown"))),
    C("warlord", ("desert", "jungle", "infernal", "haunted"), role="boss", serves=(2,), style="knight", band=True, modes=("phrygian", "minor"),
      bpm=(132, 144), busy=0.55, weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ",),
      pad_ways=("drone",), plucks=("rhythm guitar",), figures=("chug", "riff"), basses=("picked bass",), kit="rock", drums=("taiko",),
      grooves=("tom rock", "rock ride"), hall=(1.4, 0.15), lift=0.5,
      titles=(("Warlord", "Bloodfang", "Skullcrusher", "Chieftain", "Ironjaw", "Ravager"), ("Throne", "Reckoning", "Fury", "Last Stand", "Den", "Pit"))),
    C("banner war", KINDS_ALL, role="battleground", serves=(0, 1, 2), style="knight", band=True, modes=("minor", "dorian"), bpm=(136, 150),
      busy=0.6, weight=1.0, leads=("lead guitar",), strong=("lead guitar",), under=(), pads=("rock organ", "choir"), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar",), figures=("riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("rock ride", "tom rock"),
      hall=(1.6, 0.17), lift=0.45,
      titles=(("Warsong", "Banner", "Flag", "Front Line", "Blood", "Bridge"), ("War", "Charge", "Rally", "Run", "Raid", "Clash"))),
    # --- gritty and dark (2026-11-23: "we want to not hear the same music much, thats why 8tb make more options in all genres,
    # --- make them gritty and darker", "make sure to switch up the instruments from song to song so theres variety"). The
    # --- storms, towns, inns and camps were where the same songs came round (Knight Rock's storms and towns 3.5 times each, its
    # --- inns and camps 2.7; Warcraft's towns 4.8 times, from four songs). Each leads and strums with instruments the band's and
    # --- the orchestra's other songs seldom lead with; nearly all the band's had a lead guitar over a rhythm guitar and an organ.
    C("black squall", KINDS_ALL, role="storm", serves=(1, 2), style="knight", band=True, modes=("minor", "phrygian"), bpm=(134, 148),
      busy=0.55, weight=1.0, leads=("fiddle",), strong=("fiddle",), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("muted guitar",), figures=("chug", "hammer"), basses=("picked bass",), kit="rock", drums=("taiko", "great drum"),
      grooves=("tom rock", "rock ride"), hall=(1.6, 0.18), lift=0.0,
      titles=(("Wrack", "Iron", "Howling", "Pitch-Black", "Drowned", "Wreck"), ("Squall", "Front", "Maelstrom", "Undertow", "Gale", "Surge"))),
    C("hail of iron", KINDS_ALL, role="storm", serves=(1, 2), style="knight", band=True, modes=("minor", "dorian"), bpm=(98, 110),
      busy=0.45, weight=1.0, leads=("rock organ",), strong=("fiddle",), under=(), pads=("strings slow",), pad_ways=("tremolo", "pad"),
      plucks=("single guitar",), figures=("riff",), basses=("fretless",), kit="rock", drums=("timpani",), grooves=("half rock", "anvil rock"),
      hall=(2.0, 0.22), lift=0.3,
      titles=(("Iron", "Anvil", "Forge", "Grim", "Cinder", "Widow"), ("Hail", "Deluge", "Barrage", "Hammering", "Downfall", "Burden"))),
    C("gallows row", KINDS_ALL, role="town", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 96),
      busy=0.45, weight=0.85, leads=("mandolin",), strong=("fiddle",), under=(), pads=("choir",), pad_ways=("drone",),
      plucks=("banjo", "muted guitar"), figures=("riff", "hammer"), basses=("picked bass",), kit="rock", drums=("church bell",),
      grooves=("half rock", "anvil rock"), hall=(1.8, 0.2), lift=0.2,
      titles=(("Gallows", "Ashen", "Old Iron", "Soot", "Chained", "Grim"), ("Row", "Gate", "Yard", "Street", "Scaffold", "Toll"))),
    C("cutpurse alley", KINDS_ALL, role="town", serves=(0, 1), style="knight", band=True, modes=("dorian", "minor"), bpm=(100, 114),
      busy=0.6, weight=0.6, leads=("fiddle", "whistle"), strong=("fiddle",), under=(), pads=("accordion",), pad_ways=("drone",),
      plucks=("twelve string", "mandolin"), figures=("strum", "riff"), basses=("acoustic bass",), kit="folk", drums=(),
      grooves=("shuffle",), hall=(1.1, 0.12), lift=0.15,
      titles=(("Cutpurse", "Crooked", "Backstreet", "Narrow", "Sewer", "Pickpocket"), ("Alley", "Lane", "Jig", "Shuffle", "Mile", "Steps"))),
    C("cutthroat tavern", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(88, 102), busy=0.5,
      weight=0.6, leads=("steel guitar",), strong=("steel guitar",), under=(), pads=("rock organ",), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar", "muted guitar"), figures=("riff", "strum"), basses=("fretless",), kit="rock", drums=(),
      grooves=("half rock", "shuffle"), hall=(0.9, 0.1), lift=0.0,
      titles=(("Cutthroat", "Broken Bottle", "Knife-Edge", "Grimy", "Back-Table", "Black Candle"), ("Tavern", "Round", "Shanty", "Blues", "Dice", "Brawl"))),
    C("last drink", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(62, 74), busy=0.3,
      weight=0.4, leads=("whistle",), strong=("fiddle",), under=(), pads=("strings slow",), pad_ways=("drone",),
      plucks=("guitar", "banjo"), figures=("arp", "strum"), basses=("acoustic bass",), kit="room", drums=(), grooves=("brushes", "none"),
      hall=(1.6, 0.18), lift=0.0,
      titles=(("Last", "Widow's", "Empty", "Sorrow", "Cold Grave", "Bitter"), ("Drink", "Lament", "Glass", "Wake", "Dirge", "Toast"))),
    C("wolf watch", KINDS_ALL, role="camp", style="knight", band=True, modes=("minor", "dorian"), bpm=(60, 74), busy=0.3,
      weight=0.45, leads=("steel guitar",), strong=("fiddle",), under=(), pads=("pipe drone",), pad_ways=("drone",),
      plucks=("steel guitar", "guitar"), figures=("arp", "strum"), basses=("picked bass",), kit="room", drums=("frame drums",),
      grooves=("brushes", "none"), hall=(2.0, 0.22), lift=0.0,
      titles=(("Wolf", "Graveside", "Owl-Eye", "Dead Fire", "Crow", "Bone"), ("Watch", "Vigil", "Moon", "Halt", "Lament", "Circle"))),
    C("mercenary fire", KINDS_ALL, role="camp", style="knight", band=True, modes=("dorian", "minor"), bpm=(80, 94), busy=0.45,
      weight=0.5, leads=("fiddle",), strong=("whistle",), under=(), pads=("accordion",), pad_ways=("pad",),
      plucks=("twelve string",), figures=("strum", "riff"), basses=("picked bass",), kit="rock", drums=(), grooves=("half rock", "brushes"),
      hall=(1.4, 0.16), lift=0.0,
      titles=(("Mercenary", "Hard Coin", "Soldier's", "Battle-Scarred", "Sellsword", "Dented"), ("Fire", "Halt", "Ballad", "Supper", "Oath", "Song"))),
    # (Warcraft: a dark town of its own, two storms, an inn and two camps; none but town and camp had any dark music to spare.)
    C("ruined quarter", ("haunted", "infernal", "marsh", "regal"), role="town", modes=("minor", "phrygian"), bpm=(54, 66), metres=("4/4", "3/4"),
      busy=0.35, weight=0.8, leads=("english horn", "cello"), strong=("cello", "horns"), under=("trombone", "bassoon"),
      pads=("strings slow", "choir"), pad_ways=("tremolo", "drone"), plucks=("dulcimer", "harp"), figures=("toll", "pulse"),
      basses=("basses slow", "contrabassoon"), kit="orchestra", drums=("timpani",), grooves=("dirge", "tick"), hall=(3.2, 0.34), lift=0.15,
      titles=(("Ruined", "Plague", "Shuttered", "Forsworn", "Gutted", "Pale"), ("Quarter", "Ward", "Bridge", "Parish", "Docks", "Gate"))),
    C("occupied city", ("regal", "pastoral", "highland", "infernal"), role="town", modes=("minor", "dorian"), bpm=(76, 88), metres=("4/4",),
      busy=0.4, weight=0.95, leads=("euphonium", "horns"), strong=("trombone", "brass"), under=("bass clarinet", "tuba"),
      pads=("brass", "strings"), pad_ways=("pad", "drone"), plucks=("pizzicato", "dulcimer"), figures=("hammer", "pulse"),
      basses=("basses", "contrabassoon"), kit="march", drums=("timpani", "great drum"), grooves=("march", "anvil"), hall=(2.6, 0.28), lift=0.2,
      titles=(("Occupied", "Iron", "Martial", "Curfew", "Ramparts", "Conquered"), ("City", "Parade", "Watch", "Bastion", "Bridge", "Decree"))),
    C("plague gale", ("haunted", "marsh", "coast"), role="storm", serves=(1, 2), modes=("phrygian", "minor"), bpm=(112, 126), metres=("4/4", "6/8"),
      busy=0.5, weight=1.0, leads=("bass clarinet", "trombone"), strong=("trombone", "tuba"), under=("contrabassoon",),
      pads=("choir", "strings"), pad_ways=("tremolo", "drone"), plucks=("strings", "harp"), figures=("gallop", "hammer"),
      basses=("contrabassoon", "basses"), kit="orchestra", drums=("timpani", "taiko", "war drums"), grooves=("thunder", "war drums"), hall=(3.4, 0.36), lift=0.3,
      titles=(("Plague", "Mire", "Rot", "Carrion", "Foul", "Blight"), ("Gale", "Wind", "Storm", "Tide", "Squall", "Rain"))),
    C("cinder storm", ("infernal", "desert", "highland"), role="storm", serves=(1, 2), modes=("phrygian", "minor"), bpm=(124, 138), metres=("4/4",),
      busy=0.55, weight=1.0, leads=("brass", "trombone"), strong=("brass", "full choir"), under=("tuba", "horns"),
      pads=("tremolo", "brass"), pad_ways=("tremolo", "pad"), plucks=("strings", "pizzicato"), figures=("hammer", "gallop"),
      basses=("tuba", "basses"), kit="orchestra", drums=("great drum", "timpani"), grooves=("anvil", "colossus"), hall=(3.0, 0.32), lift=0.35,
      titles=(("Cinder", "Ember", "Ashfall", "Magma", "Furnace", "Scorched"), ("Storm", "Fury", "Deluge", "Rage", "Tempest", "March"))),
    C("condemned inn", ("haunted", "regal", "infernal"), role="ember", modes=("minor", "dorian"), bpm=(58, 70), metres=("3/4", "4/4"),
      busy=0.35, weight=0.5, leads=("bassoon", "viola"), strong=("viola", "bass clarinet"), under=("celli",), pads=("strings slow", "accordion"),
      pad_ways=("drone", "pad"), plucks=("harpsichord", "dulcimer"), figures=("arp", "toll"), basses=("celli slow", "basses slow"),
      kit="orchestra", drums=("timpani",), grooves=("tick", "dirge"), hall=(2.0, 0.24), lift=0.1,
      titles=(("Condemned", "Mouldering", "Barred", "Rot-Beam", "Cracked", "Dour"), ("Inn", "Parlour", "Hearth", "Cellar", "Stair", "Landing"))),
    C("bivouac of bone", ("infernal", "desert", "haunted", "frozen"), role="camp", modes=("phrygian", "minor"), bpm=(54, 66), metres=("4/4", "3/4"),
      busy=0.25, weight=0.55, leads=("shakuhachi", "english horn"), strong=("cello", "oohs"), under=("bass clarinet",), pads=("tremolo", "oohs"),
      pad_ways=("drone",), plucks=("sitar", "dulcimer", "kalimba"), figures=("toll", "arp"), basses=("basses slow", "contrabassoon"),
      kit="orchestra", drums=("frame drums", "boom"), grooves=("dirge", "drip"), hall=(3.0, 0.32), lift=0.0,
      titles=(("Bone", "Smoke", "Ashen", "Scorpion", "Raider's", "Dry Grave"), ("Bivouac", "Tent", "Watch", "Circle", "Hollow", "Vigil"))),
    # --- 2026-11-23, evening, the second round of the cycle: dark in sound and not only in key. The first round's six Knight Rock songs, every one in minor,
    # --- dorian or phrygian (58 in 100 of those before them were), came out no darker to the ear: the brightness of the whole mix 2,080 Hz against
    # --- 2,051, their tunes sung at a fiddle's and a whistle's height. These are led low: the cello, the trombone, the bass clarinet, the
    # --- horns, the viola and the euphonium, over muted and riffing guitars, and in Warcraft the bass clarinet, the viola, the bassoon,
    # --- the bass flute and the horns in the places with the least dark music (the coast, the mystic lands, the infernal ones, the nights).
    C("black procession", ("haunted", "infernal", "regal"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(88, 100), busy=0.45,
      weight=0.95, leads=("cello",), strong=("lead guitar",), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("muted guitar", "single guitar"), figures=("chug", "riff"), basses=("picked bass",), kit="rock", drums=("timpani",),
      grooves=("half rock", "anvil rock"), hall=(2.0, 0.22), lift=0.2,
      titles=(("Obsidian", "Requiem", "Vulture", "Basalt", "Sepulchre", "Cortege"), ("Procession", "Colossus", "Elegy", "Walk", "Crown", "Hymn"))),
    C("wreckers reef", ("coast", "frozen"), style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 96), metres=("4/4", "6/8"), busy=0.5,
      weight=0.85, leads=("horns",), strong=("fiddle",), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("banjo", "muted guitar"),
      figures=("riff", "hammer"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("half rock", "shuffle"), hall=(2.2, 0.24),
      lift=0.2, titles=(("Wreckers'", "Black Sand", "Salt-Rot", "Smugglers'", "Drowned Bell", "Low Tide"), ("Reef", "Cove", "Signal", "Haul", "Reckoning", "Shore"))),
    C("leech mire", ("marsh", "jungle"), style="knight", band=True, modes=("dorian", "minor"), bpm=(76, 88), busy=0.5, weight=0.7,
      leads=("bass clarinet",), strong=("lead guitar",), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("banjo", "steel guitar"),
      figures=("strum", "riff"), basses=("fretless",), kit="rock", drums=(), grooves=("half rock", "shuffle"), hall=(1.3, 0.14), lift=0.1,
      titles=(("Leech", "Gator", "Quagmire", "Mudfoot", "Gallows Tree", "Stagnant"), ("Mire", "Slide", "Hollow", "Crawl", "Bayou", "Sump"))),
    C("usurpers hall", ("regal", "infernal"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(70, 80), busy=0.4, weight=0.95,
      leads=("trombone",), strong=("lead guitar",), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("single guitar", "muted guitar"),
      figures=("riff", "hammer"), basses=("fretless",), kit="rock", drums=("timpani", "church bell"), grooves=("half rock", "anvil rock"),
      hall=(2.4, 0.26), lift=0.25, titles=(("Usurper's", "Tyrant's", "Poisoned", "Crownless", "Gilded Rot", "Regicide"), ("Hall", "Court", "Decree", "Banquet", "Throne", "Levy"))),
    C("bone wood", ("mystic", "haunted"), style="knight", band=True, modes=("minor", "dorian"), bpm=(86, 98), busy=0.45, weight=0.6,
      leads=("viola",), strong=("fiddle",), under=(), pads=("strings slow",), pad_ways=("tremolo", "drone"), plucks=("twelve string", "mandolin"),
      figures=("arp", "strum"), basses=("acoustic bass",), kit="room", drums=("frame drums",), grooves=("brushes", "half rock"), hall=(2.2, 0.24),
      lift=0.1, titles=(("Bone", "Raven", "Moss-Grown", "Bramble", "Withered", "Blind"), ("Wood", "Grove", "Hex", "Briar", "Path", "Ring"))),
    C("iron column", ("highland", "frozen", "pastoral"), style="knight", band=True, modes=("minor", "dorian"), bpm=(94, 106), busy=0.45,
      weight=0.9, leads=("euphonium",), strong=("lead guitar",), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("muted guitar", "rhythm guitar"), figures=("hammer", "riff"), basses=("picked bass",), kit="rock", drums=("great drum",),
      grooves=("anvil rock", "half rock"), hall=(1.9, 0.2), lift=0.2,
      titles=(("Iron", "Frostbit", "Conscript", "Ragged", "Grim", "Hard"), ("Column", "Drill", "Muster", "Trudge", "Levy", "Advance"))),
    C("ashen pilgrim", ("infernal", "desert"), modes=("phrygian", "minor"), bpm=(58, 70), busy=0.35, weight=0.8, leads=("bass clarinet", "cello"),
      strong=("cello", "choir"), under=("trombone", "bassoon"), pads=("strings slow", "choir"), pad_ways=("drone", "tremolo"),
      plucks=("dulcimer", "harp"), figures=("toll", "pulse"), basses=("basses slow", "contrabassoon"), kit="orchestra", drums=("timpani",),
      grooves=("dirge",), hall=(3.0, 0.32), dark=True, lift=0.15,
      titles=(("Ashen", "Penitent", "Scorched", "Soot", "Unshriven", "Bitter"), ("Pilgrim", "Mile", "Psalm", "Desert", "Wander", "Shrine"))),
    C("shadow council", ("mystic", "regal", "haunted"), modes=("phrygian", "minor"), bpm=(62, 74), busy=0.35, weight=0.9,
      leads=("horns", "euphonium"), strong=("brass", "full choir"), under=("tuba", "bassoon"), pads=("choir", "strings slow"), pad_ways=("drone",),
      plucks=("harp", "handbells"), figures=("pulse", "toll"), basses=("basses", "contrabassoon"), kit="orchestra", drums=("timpani",),
      grooves=("dirge", "march"), hall=(3.4, 0.36), dark=True, lift=0.25,
      titles=(("Shadow", "Veiled", "Whispering", "Unseen", "Ninth", "Masked"), ("Council", "Conclave", "Accord", "Circle", "Edict", "Vigil"))),
    C("hungering wood", ("jungle", "marsh"), modes=("minor", "phrygian"), bpm=(76, 88), busy=0.45, weight=0.75, leads=("bassoon", "bass flute"),
      strong=("bass clarinet", "horns"), under=("contrabassoon",), pads=("tremolo", "oohs"), pad_ways=("tremolo", "drone"),
      plucks=("kalimba", "pizzicato"), figures=("pulse", "gallop"), basses=("contrabassoon", "basses pizz"), kit="hands", drums=("taiko", "frame drums"),
      grooves=("canopy", "bones"), hall=(2.4, 0.26), dark=True, lift=0.1,
      titles=(("Hungering", "Strangler", "Venom", "Serpent", "Rotting", "Overgrown"), ("Wood", "Vines", "Canopy", "Stalk", "Maw", "Trail"))),
    C("black keel", ("coast", "frozen"), modes=("minor", "dorian"), bpm=(60, 72), metres=("6/8", "3/4"), busy=0.4, weight=0.8,
      leads=("horns", "viola"), strong=("trombone", "choir"), under=("celli", "tuba"), pads=("strings slow", "choir"), pad_ways=("tremolo", "pad"),
      plucks=("harp", "pizzicato"), figures=("rock", "toll"), basses=("basses", "celli"), kit="orchestra", drums=("great drum", "timpani"),
      grooves=("dirge", "march"), hall=(3.0, 0.32), dark=True, lift=0.2,
      titles=(("Black", "Salted", "Rime", "Grey", "Leviathan's", "Hull-Split"), ("Keel", "Swell", "Wake", "Anchor", "Deep", "Passage"))),
    C("widows walk", ("pastoral", "haunted", "coast"), modes=("minor", "dorian"), bpm=(84, 96), metres=("3/4",), busy=0.45, weight=0.6,
      leads=("viola", "bassoon"), strong=("viola", "english horn"), under=("celli",), pads=("strings slow", "accordion"), pad_ways=("pad", "drone"),
      plucks=("harpsichord", "harp"), figures=("arp", "oompah"), basses=("celli", "acoustic bass"), kit="orchestra", drums=("timpani",),
      grooves=("tick", "waltz"), hall=(2.4, 0.26), dark=True, lift=0.1,
      titles=(("Widow's", "Lantern", "Last", "Fog", "Grey-Veil", "Unlit"), ("Walk", "Window", "Waltz", "Porch", "Tide", "Vigil"))),
    C("grave hours", KINDS_ALL, role="night", modes=("minor", "phrygian"), bpm=(50, 62), busy=0.2, weight=0.5, leads=("bass flute", "cello"),
      strong=("cello", "oohs"), under=("bass clarinet",), pads=("strings slow", "oohs"), pad_ways=("drone", "tremolo"), plucks=("harp", "kalimba"),
      figures=("toll", "arp"), basses=("basses slow", "contrabassoon"), kit="orchestra", drums=("timpani",), grooves=("none", "drip"),
      hall=(3.2, 0.34), dark=True, lift=0.0,
      titles=(("Grave", "Third", "Owl", "Dead", "Moonless", "Silent"), ("Hours", "Watch", "Vigil", "Candle", "Hush", "Toll"))),
    # --- 2026-11-23, night, the third round: the towns, the inns, the camps and the storms, where the same songs come round most (Knight
    # --- Rock's towns 3.1 times a song, its storms 2.8, its inns 2.5, its camps 2.2; Warcraft's towns 1.9, from ten songs). Led by what
    # --- no song of the band's led with (the clarinet low, the english horn, the church organ, the bass flute, the trombone and the
    # --- cello in a tavern or by a fire; of 383 songs 250 were led by a lead guitar), each in a band's own sounds (BANDS), over drums of their own (the stomp, the
    # --- train, the march to the gallows, the low toms). A light one's tune has a body and its bass is the fretless (handbook 8.7).
    C("rogues quarter", KINDS_ALL, role="town", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(92, 104), busy=0.55,
      weight=0.7, leads=("clarinet",), strong=("fiddle",), under=(), pads=("pipe drone",), pad_ways=("drone", "pad"),
      plucks=("banjo", "muted guitar"), figures=("strum", "low riff"), basses=("fretless",), kit="rock", drums=(),
      grooves=("swamp stomp", "shuffle"), hall=(1.2, 0.13), lift=0.1, low=True, sounds="tweed",
      titles=(("Rogue's", "Blackjack", "Lockpick", "Footpad", "Stiletto", "Loaded Dice"), ("Quarter", "Bargain", "Errand", "Corner", "Debt", "Swagger"))),
    C("headsmans square", KINDS_ALL, role="town", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(78, 90), busy=0.4,
      weight=0.9, leads=("english horn",), strong=("lead guitar",), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("single guitar", "muted guitar"), figures=("low riff", "hammer"), basses=("picked bass",), kit="rock", drums=("church bell",),
      grooves=("gallows march", "anvil rock"), hall=(2.1, 0.23), lift=0.15, low=True, sounds="doom",
      titles=(("Headsman's", "Gibbet", "Pillory", "Axe-Day", "Hooded", "Sentence"), ("Square", "Crowd", "March", "Morning", "Drum", "Block"))),
    C("cathedral ward", KINDS_ALL, role="town", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(84, 96), busy=0.45,
      weight=0.95, leads=("organ",), strong=("lead guitar",), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar", "single guitar"), figures=("hammer", "low riff"), basses=("picked bass",), kit="rock", drums=("timpani", "church bell"),
      grooves=("black toms", "half rock"), hall=(2.6, 0.28), lift=0.2, low=True, sounds="stoner",
      titles=(("Basilica", "Black Spire", "Crypt", "Censer", "Reliquary", "Gargoyle"), ("Ward", "Steps", "Vespers", "Toll", "Nave", "Buttress"))),
    C("last orders", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(64, 76), busy=0.35,
      weight=0.5, leads=("viola",), strong=("viola", "fiddle"), under=(), pads=("oohs",), pad_ways=("drone",),
      plucks=("upright piano", "guitar"), figures=("pulse", "arp"), basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"),
      hall=(1.4, 0.16), lift=0.0, low=True, sounds="lounge",
      titles=(("Closing", "Low-Lamp", "Tallow", "Guttering", "Unpaid", "Drained"), ("Orders", "Hour", "Ledger", "Cup", "Settle", "Candle"))),
    C("smoke den", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(72, 84), busy=0.45,
      weight=0.55, leads=("tenor sax",), strong=("tenor sax",), under=(), pads=("oohs",), pad_ways=("drone",),
      plucks=("rhodes",), figures=("pulse", "arp"), basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"),
      hall=(1.1, 0.12), lift=0.0, low=True, sounds="lounge",
      titles=(("Smoke", "Back-Stair", "Resin", "Velvet", "Dim", "Moth-Eaten"), ("Den", "Blues", "Curtain", "Parlour", "Hand", "Whisper"))),
    C("pit fighters", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(94, 106), busy=0.55,
      weight=0.75, leads=("trombone",), strong=("trombone", "fiddle"), under=(), pads=("choir",), pad_ways=("drone",),
      plucks=("upright piano", "banjo"), figures=("low riff", "strum"), basses=("fretless",), kit="rock", drums=("great drum",),
      grooves=("swamp stomp", "half rock"), hall=(1.0, 0.11), lift=0.1, low=True, sounds="chop",
      titles=(("Pit", "Bare-Knuckle", "Bruiser's", "Blood-Wager", "Broken-Nose", "Cellar"), ("Purse", "Bout", "Stomp", "Odds", "Ring", "Wager"))),
    C("whetstone fire", KINDS_ALL, role="camp", style="knight", band=True, modes=("dorian", "minor"), bpm=(70, 82), busy=0.35,
      weight=0.55, leads=("cello",), strong=("cello", "fiddle"), under=(), pads=("oohs",), pad_ways=("drone",),
      plucks=("twang guitar", "steel guitar"), figures=("arp", "strum"), basses=("fretless",), kit="room", drums=("frame drums",),
      grooves=("brushes", "train"), hall=(1.7, 0.18), lift=0.0, low=True, sounds="twang",
      titles=(("Whetstone", "Notched-Blade", "Bandaged", "Picket-Line", "Forager's", "Cold Iron"), ("Embers", "Rest", "Story", "Rations", "Dusk", "Muster"))),
    C("deserters camp", KINDS_ALL, role="camp", style="knight", band=True, modes=("minor", "phrygian"), bpm=(56, 68), busy=0.3,
      weight=0.45, leads=("bass flute",), strong=("viola",), under=(), pads=("pipe drone",), pad_ways=("drone",),
      plucks=("twang guitar", "banjo"), figures=("arp", "strum"), basses=("fretless",), kit="room", drums=("frame drums",), grooves=("none", "brushes"),
      hall=(2.2, 0.24), lift=0.0, low=True, sounds="twang",
      titles=(("Deserter's", "Cold", "Hidden", "Traitor's", "No-Flag", "Thicket"), ("Camp", "Ditch", "Hush", "Fog", "Bedroll", "Shiver"))),
    C("leaden sky", KINDS_ALL, role="storm", serves=(1, 2), style="knight", band=True, modes=("minor", "phrygian"), bpm=(118, 132), busy=0.5,
      weight=1.0, leads=("horns",), strong=("horns", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("single guitar", "muted guitar"), figures=("chug", "low riff"), basses=("picked bass",), kit="rock", drums=("taiko", "timpani"),
      grooves=("black toms", "rock ride"), hall=(2.0, 0.22), lift=0.2, low=True, sounds="doom",
      titles=(("Leaden", "Blackwater", "Sky-Split", "Ravening", "Grinding", "Towering"), ("Sky", "Fury", "Onslaught", "Havoc", "Flood", "Roar"))),
    C("drowning ride", KINDS_ALL, role="storm", serves=(1, 2), style="knight", band=True, modes=("minor", "dorian"), bpm=(140, 152), busy=0.55,
      weight=1.0, leads=("cello",), strong=("fiddle",), under=(), pads=("rock organ",), pad_ways=("tremolo", "pad"),
      plucks=("muted guitar",), figures=("low riff", "chug"), basses=("fretless",), kit="rock", drums=("great drum",), grooves=("train", "rock ride"),
      hall=(1.7, 0.18), lift=0.1, low=True, sounds="chop",
      titles=(("Drowning", "Hoofbeat", "Lashing", "Headlong", "Rain-Black", "Night-Rain"), ("Ride", "Gallop", "Chase", "Flight", "Road", "Pursuit"))),
    # (Warcraft's third round: three towns, two camps and two inns, and the walks with the least dark music, led by the low winds and brass.)
    C("beggars court", ("regal", "haunted", "pastoral", "highland"), role="town", modes=("minor", "dorian"), bpm=(66, 78), metres=("3/4", "4/4"),
      busy=0.4, weight=0.6, leads=("bassoon", "viola"), strong=("viola", "horns"), under=("celli", "bass clarinet"),
      pads=("strings slow", "accordion"), pad_ways=("drone", "pad"), plucks=("harpsichord", "pizzicato"), figures=("oompah", "toll"),
      basses=("celli", "basses"), kit="orchestra", drums=("timpani",), grooves=("tick", "dirge"), hall=(2.2, 0.26), dark=True, opens=True, lift=0.1, low=True,
      titles=(("Beggar's", "Threadbare", "Rat-Catcher's", "Hungry", "Pauper's", "Lame"), ("Court", "Steps", "Alms", "Arcade", "Bell", "Supper"))),
    C("smelter ward", ("highland", "infernal", "desert"), role="town", modes=("phrygian", "minor"), bpm=(84, 96), busy=0.45, weight=0.95,
      leads=("trombone", "horns"), strong=("brass", "trombone"), under=("tuba", "contrabassoon"), pads=("brass", "tremolo"),
      pad_ways=("drone", "pad"), plucks=("strings", "pizzicato"), figures=("hammer", "pulse"), basses=("basses", "celli"), kit="march",
      drums=("timpani", "great drum"), grooves=("anvil", "march"), hall=(2.6, 0.28), dark=True, opens=True, lift=0.2, low=True,
      titles=(("Smelter", "Slag", "Chimney", "Bellows", "Pig-Iron", "Sootfall"), ("Ward", "Shift", "Gate", "Row", "Stacks", "Toll"))),
    C("sunken harbour", ("coast", "marsh", "frozen"), role="town", modes=("minor", "dorian"), bpm=(62, 74), metres=("6/8", "3/4"), busy=0.4,
      weight=0.75, leads=("bass clarinet", "cello"), strong=("horns", "cello"), under=("tuba", "celli"), pads=("strings slow", "choir"),
      pad_ways=("tremolo", "drone"), plucks=("dulcimer", "harp"), figures=("rock", "toll"), basses=("basses slow", "celli"), kit="orchestra",
      drums=("timpani", "great drum"), grooves=("dirge", "tick"), hall=(2.8, 0.3), dark=True, opens=True, lift=0.15, low=True,
      titles=(("Sunken", "Rope-Burnt", "Tar", "Wharf", "Salt-Eaten", "Fogbound"), ("Harbour", "Quay", "Mooring", "Tally", "Pier", "Customs"))),
    C("warband halt", ("infernal", "highland", "desert", "jungle"), role="camp", modes=("minor", "phrygian"), bpm=(60, 72), busy=0.3, weight=0.6,
      leads=("horns", "bass flute"), strong=("horns", "cello"), under=("bass clarinet",), pads=("oohs", "celli slow"), pad_ways=("drone",),
      plucks=("dulcimer", "pizzicato"), figures=("toll", "pulse"), basses=("basses slow", "celli slow"), kit="orchestra",
      drums=("frame drums", "boom"), grooves=("dirge", "drip"), hall=(2.6, 0.28), dark=True, opens=True, lift=0.0, low=True,
      titles=(("Warband", "Spear-Circle", "Reaver's", "Tusk", "Blooded", "Standard-Bearer's"), ("Halt", "Smoke", "Count", "Oath", "Rest", "Stones"))),
    C("gravediggers rest", ("haunted", "pastoral", "marsh", "mystic"), role="camp", modes=("minor", "dorian"), bpm=(54, 66), metres=("3/4", "4/4"),
      busy=0.3, weight=0.5, leads=("cello", "bassoon"), strong=("viola", "cello"), under=("bass clarinet",), pads=("celli slow", "oohs"),
      pad_ways=("drone", "tremolo"), plucks=("harp", "pizzicato"), figures=("arp", "toll"), basses=("celli slow", "basses slow"), kit="folk",
      drums=("timpani",), grooves=("tick", "drip"), hall=(2.4, 0.26), dark=True, opens=True, lift=0.0, low=True,
      titles=(("Gravedigger's", "Shovel", "Spade", "Loam", "Headstone", "Yew"), ("Rest", "Lantern", "Pause", "Hollow", "Hearth", "Supper"))),
    C("black tap", KINDS_ALL, role="ember", modes=("dorian", "minor"), bpm=(70, 84), metres=("3/4", "4/4"), busy=0.45, weight=0.55,
      leads=("viola", "bass clarinet"), strong=("viola", "clarinet"), under=("celli",), pads=("accordion", "strings slow"),
      pad_ways=("drone", "pad"), plucks=("piano", "guitar"), figures=("oompah", "strum"), basses=("acoustic bass", "celli pizz"), kit="folk",
      drums=(), grooves=("tick", "waltz"), hall=(1.6, 0.18), dark=True, opens=True, lift=0.0, low=True,
      titles=(("Dregs", "Bitter-Root", "Blind-Cask", "Sawdust", "Nine-Penny", "Stale"), ("Measure", "Tap", "Barrel", "Round", "Reckoning", "Keg"))),
    C("confessors table", ("regal", "haunted", "mystic", "infernal"), role="ember", modes=("minor", "phrygian"), bpm=(52, 64), busy=0.3, weight=0.5,
      leads=("cello", "bassoon"), strong=("choir", "cello"), under=("bass clarinet",), pads=("organ", "oohs"), pad_ways=("drone", "pad"),
      plucks=("harp", "harpsichord"), figures=("toll", "arp"), basses=("basses slow", "celli slow"), kit="orchestra", drums=("timpani",),
      grooves=("none", "dirge"), hall=(3.2, 0.34), dark=True, opens=True, lift=0.0, low=True,
      titles=(("Confessor's", "Wax-Sealed", "Hushed", "Kneeling", "Tithe", "Ash-Cross"), ("Table", "Cup", "Bench", "Silence", "Alcove", "Grace"))),
    C("marrow road", ("haunted", "infernal"), modes=("minor", "phrygian"), bpm=(72, 84), busy=0.4, weight=0.9, leads=("trombone", "cello"),
      strong=("trombone", "full choir"), under=("tuba", "bassoon"), pads=("choir", "strings slow"), pad_ways=("drone", "tremolo"),
      plucks=("pizzicato", "harp"), figures=("pulse", "toll"), basses=("basses", "celli"), kit="march", drums=("timpani", "great drum"),
      grooves=("dirge", "march"), hall=(3.0, 0.32), dark=True, opens=True, lift=0.2, low=True,
      titles=(("Marrow", "Charnel", "Catacomb", "Skull", "Rattlebone", "Dust"), ("Road", "Mile", "Gate", "Column", "Way", "Vault"))),
    C("kelp chapel", ("coast", "marsh", "frozen"), modes=("minor", "dorian"), bpm=(60, 72), metres=("6/8", "4/4"), busy=0.35, weight=0.75,
      leads=("viola", "bass clarinet"), strong=("full choir", "horns"), under=("celli", "tuba"), pads=("strings slow", "tremolo"),
      pad_ways=("tremolo", "drone"), plucks=("harp", "pizzicato"), figures=("rock", "toll"), basses=("basses slow", "celli"), kit="orchestra",
      drums=("timpani",), grooves=("dirge", "tick"), hall=(3.2, 0.34), dark=True, opens=True, lift=0.15, low=True,
      titles=(("Kelp", "Siren-Grey", "Undertow", "Brine", "Barnacle", "Ebb-Tide"), ("Chapel", "Choir", "Strand", "Hymn", "Shallows", "Cloister"))),
    C("hoarfrost host", ("frozen", "highland"), modes=("minor", "phrygian"), bpm=(70, 82), busy=0.4, weight=0.85, leads=("horns", "bass clarinet"),
      strong=("brass", "horns"), under=("tuba", "contrabassoon"), pads=("tremolo", "choir"), pad_ways=("tremolo", "drone"),
      plucks=("pizzicato", "strings"), figures=("pulse", "gallop"), basses=("basses", "celli"), kit="orchestra",
      drums=("timpani", "taiko"), grooves=("dirge", "march"), hall=(3.0, 0.32), dark=True, opens=True, lift=0.2, low=True,
      titles=(("Revenant", "Ice-Locked", "Barrow", "Winter-Dead", "Glacial", "Rimebound"), ("Host", "Trail", "Crown", "Wind", "Cairn", "Vanguard"))),
    # --- 2026-11-23, night, the fourth round: Knight Rock's nights (two characters behind them all), its caves (three) and the country with the
    # --- fewest heavy walks (the coast, the desert and the mystic lands one each, the marsh two): what comes round is one sound in other keys. Led by
    # --- the bass clarinet, the cello, the horns, the bassoon, the english horn, the trombone, the mandolin, the viola, the bass flute and the clarinet.
    C("graveyard shift", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "dorian"), bpm=(66, 78), busy=0.4, weight=0.5,
      leads=("bari sax",), strong=("alto sax",), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("vibes", "rhodes"),
      figures=("arp", "toll"), basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.8, 0.2), lift=0.0, low=True, sounds="lounge",
      titles=(("Graveyard", "Lamplight", "Watchman's", "Ragged", "Blackout", "Last Bell"), ("Shift", "Beat", "Prowl", "Corner", "Smoke", "Mile"))),
    C("black heath", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "phrygian"), bpm=(58, 70), busy=0.3, weight=0.6,
      leads=("cello",), strong=("viola",), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("chime guitar", "steel guitar"),
      figures=("arp", "strum"), basses=("fretless",), kit="room", drums=("frame drums",), grooves=("none", "brushes"), hall=(2.4, 0.26), lift=0.0, low=True, sounds="lounge",
      titles=(("Heath", "Moorland", "Gibbous", "Ember-Eyed", "Barrow-Lit", "Hunted"), ("Moon", "Hour", "Silence", "Wind", "Trail", "Howl"))),
    C("watch on the wall", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "dorian"), bpm=(76, 88), busy=0.4, weight=0.85,
      leads=("horns",), strong=("horns", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("muted guitar", "single guitar"),
      figures=("low riff", "toll"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("gallows march", "half rock"), hall=(2.2, 0.24),
      lift=0.1, low=True, sounds="tweed",
      titles=(("Rampart", "Torchless", "Siege-Night", "Sentinel", "Wakeful", "Battlement"), ("Watch", "Cold", "Relief", "Oath", "Fire", "Stand"))),
    C("drowned shaft", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(78, 90), busy=0.4, weight=0.85,
      leads=("bassoon",), strong=("lead guitar",), under=(), pads=("choir",), pad_ways=("drone",), plucks=("muted guitar", "single guitar"),
      figures=("chug", "low riff"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("black toms", "half rock"), hall=(2.8, 0.3),
      lift=0.0, low=True, sounds="doom",
      titles=(("Drowned", "Collapsed", "Flooded", "Choked", "Sunless", "Bottomless"), ("Shaft", "Gallery", "Adit", "Winze", "Seam", "Level"))),
    C("spider vault", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(64, 76), busy=0.35, weight=0.5,
      leads=("english horn",), strong=("viola",), under=(), pads=("choir",), pad_ways=("drone",), plucks=("harpsichord", "chime guitar"),
      figures=("arp", "pulse"), basses=("fretless",), kit="room", drums=("frame drums",), grooves=("none", "brushes"), hall=(2.8, 0.3), lift=0.0, low=True, sounds="lounge",
      titles=(("Spider", "Cobweb", "Silk-Hung", "Pale-Eyed", "Crawling", "Cocoon"), ("Vault", "Niche", "Thread", "Larder", "Stair", "Brood"))),
    C("echo forge", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(90, 102), busy=0.45, weight=0.9,
      leads=("trombone",), strong=("trombone", "lead guitar"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("single guitar", "rhythm guitar"),
      figures=("hammer", "low riff"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("anvil rock", "gallows march"), hall=(2.4, 0.26),
      lift=0.1, low=True, sounds="chop",
      titles=(("Echo", "Cold-Anvil", "Deep-Fire", "Slag-Pit", "Iron-Lung", "Undermined"), ("Forge", "Hammer", "Furnace", "Bellows", "Ingot", "Crucible"))),
    C("press gang", ("coast", "marsh"), style="knight", band=True, modes=("minor", "dorian"), bpm=(96, 108), busy=0.55, weight=0.85,
      leads=("mandolin",), strong=("fiddle", "mandolin"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "banjo"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "half rock"), hall=(1.6, 0.17),
      lift=0.15, low=True, sounds="shanty",
      titles=(("Press-Gang", "Cutlass", "Bilge", "Mutineer's", "Keel-Scarred", "Rum-Soaked"), ("Haul", "Shove", "Stomp", "Ballast", "Cudgel", "Muster"))),
    C("bone caravan", ("desert", "infernal"), style="knight", band=True, modes=("phrygian dominant", "phrygian"), bpm=(84, 96), busy=0.45, weight=0.9,
      leads=("viola",), strong=("lead guitar",), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("muted guitar", "twelve string"),
      figures=("low riff", "strum"), basses=("fretless",), kit="rock", drums=("taiko",), grooves=("desert rock", "black toms"), hall=(1.9, 0.2), lift=0.2,
      low=True, sounds="twang",
      titles=(("Bone", "Vulture-Fed", "Sunstruck", "Dry-Throat", "Salt-Cracked", "Mirage-Mad"), ("Caravan", "Crossing", "Waterless", "March", "Waste", "Mile"))),
    C("hollow moon", ("mystic", "haunted"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(68, 78), busy=0.35, weight=0.85,
      leads=("bass flute",), strong=("viola", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("single guitar", "muted guitar"),
      figures=("low riff", "toll"), basses=("fretless",), kit="rock", drums=("timpani",), grooves=("half rock", "black toms"), hall=(2.6, 0.28), lift=0.2,
      low=True, sounds="stoner",
      titles=(("Hollow", "Waning", "Runeless", "Veil-Torn", "Sleepwalker's", "Blind Seer's"), ("Moon", "Covenant", "Scrying", "Ritual", "Omen", "Well"))),
    C("fever swamp", ("marsh", "jungle"), style="knight", band=True, modes=("dorian", "minor"), bpm=(80, 92), busy=0.5, weight=0.85,
      leads=("clarinet",), strong=("lead guitar", "clarinet"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("banjo", "rhythm guitar"),
      figures=("low riff", "strum"), basses=("fretless",), kit="rock", drums=(), grooves=("swamp stomp", "shuffle"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="tweed",
      titles=(("Fever", "Croc-Tooth", "Witch-Doctor", "Sinking", "Mosquito", "Rot-Root"), ("Swamp", "Boil", "Cure", "Crossing", "Stomp", "Delta"))),
    # --- 2026-11-23, night, the fifth round ("all the knight rock songs sound like the same song"): songs of other shapes (FORMS) and other metres, each
    # --- in a band of its own sounds. Of the band's characters before it all but three were in four, and every song told the one story.
    C("blackwater waltz", ("marsh", "coast"), style="knight", band=True, modes=("minor", "dorian"), bpm=(116, 130), metres=("3/4",), busy=0.5, weight=0.85,
      leads=("viola",), strong=("viola", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("swamp stomp", "half rock"), hall=(1.8, 0.19),
      lift=0.1, low=True, sounds="cellos", form="verses", opening="bass",
      titles=(("Blackwater", "Undertow", "Silt-Deep", "Ferryman's", "Weir", "Drifting"), ("Waltz", "Turning", "Toll", "Reel", "Ring", "Spiral"))),
    C("gallows jig", ("haunted", "highland"), style="knight", band=True, modes=("minor", "dorian"), bpm=(132, 146), metres=("6/8",), busy=0.6, weight=0.85,
      leads=("clarinet",), strong=("fiddle", "mandolin"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "banjo"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "gallows march"), hall=(1.6, 0.17),
      lift=0.2, low=True, sounds="shanty", form="riff", opening="drums",
      titles=(("Rope's-End", "Scaffold", "Cut-Down", "Tyburn", "Crow-Pecked", "Long-Drop"), ("Jig", "Caper", "Kick", "Swing", "Fling", "Hornpipe"))),
    C("crooked mile", ("pastoral", "highland"), style="knight", band=True, modes=("dorian", "minor"), bpm=(126, 140), metres=("7/8",), busy=0.55, weight=0.85,
      leads=("alto sax",), strong=("alto sax", "lead guitar"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("single guitar", "rhythm guitar"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=(), grooves=("rock", "half rock"), hall=(1.3, 0.14), lift=0.2, low=True,
      sounds="chop", form="riff", opening="bass",
      titles=(("Crooked", "Seven-League", "Limping", "Switchback", "Odd-Footed", "Bandit's"), ("Mile", "Stride", "Run", "Shortcut", "Furlong", "Trot"))),
    C("five black kings", ("regal", "highland"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(98, 110), metres=("5/4",), busy=0.4, weight=0.95,
      leads=("horns",), strong=("horns", "choir"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "toll"), basses=("picked bass",), kit="rock", drums=("timpani", "great drum"), grooves=("gallows march", "half rock"),
      hall=(2.8, 0.3), lift=0.15, low=True, sounds="cathedral", form="verses",
      titles=(("Five Kings'", "Broken-Crown", "Throne-Breaker's", "Black Synod", "Deposed", "Kingless"), ("Procession", "Anathema", "Interdict", "Conclave", "Vigil", "Edict"))),
    C("high noon cairn", ("desert", "pastoral"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(98, 110), busy=0.4, weight=0.85,
      leads=("trumpet",), strong=("trumpet", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("twang guitar", "guitar"),
      figures=("arp", "strum"), basses=("picked bass",), kit="room", drums=("church bell",), grooves=("train", "gallows march"), hall=(2.2, 0.24),
      lift=0.2, low=True, sounds="twang", form="burn",
      titles=(("High Noon", "Buzzard", "Dust-Choked", "Stranger's", "Dead-Eye", "Nameless"), ("Cairn", "Reckoning", "Standoff", "Widow", "Draw", "Grave"))),
    C("hearse shuffle", ("haunted", "regal"), style="knight", band=True, modes=("dorian", "minor"), bpm=(88, 100), metres=("6/8",), busy=0.5, weight=0.7,
      leads=("tenor sax",), strong=("tenor sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "steel guitar"),
      figures=("riff", "strum"), basses=("fretless",), kit="room", drums=(), grooves=("shuffle", "brushes"), hall=(1.2, 0.13), lift=0.1, low=True,
      sounds="saloon", form="jam", opening="drums",
      titles=(("Hearse", "Undertaker's", "Casket", "Black-Crepe", "Sexton's", "Pallbearer"), ("Shuffle", "Blues", "Two-Step", "Slow Drag", "Wake", "Roll"))),
    C("engine of ruin", ("infernal", "desert"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(106, 118), busy=0.45, weight=1.0,
      leads=("trombone",), strong=("trombone", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("rock ride", "anvil rock"), hall=(1.5, 0.16), lift=0.2,
      low=True, sounds="stoner", form="riff", opening="drums",
      titles=(("Engine", "Cinder-Fed", "Siege-Furnace", "Molten", "Pitch-Black", "Slagheap"), ("of Ruin", "Ignition", "Piston", "Grinder", "Overload", "Scorch"))),
    C("glass tide", ("mystic", "coast"), style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), busy=0.35, weight=0.85,
      leads=("bass flute",), strong=("viola", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone", "pad"), plucks=("chime guitar", "vibes"),
      figures=("arp", "pulse"), basses=("fretless",), kit="room", drums=("timpani",), grooves=("black toms", "half rock"), hall=(3.0, 0.32), lift=0.2,
      low=True, sounds="lounge", form="burn",
      titles=(("Glass", "Moonlit", "Slow-Breaking", "Salt-Lit", "Distant", "Pale-Sea"), ("Tide", "Signal", "Horizon", "Afterglow", "Current", "Static"))),
    C("blood gallop", KINDS_ALL, role="battle", serves=(2,), style="knight", band=True, modes=("minor", "phrygian"), bpm=(182, 198), metres=("6/8",), busy=0.55,
      weight=1.0, leads=("horns",), strong=("lead guitar", "horns"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"),
      plucks=("rhythm guitar", "muted guitar"), figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",),
      grooves=("gallows march", "black toms"), hall=(1.3, 0.14), lift=0.3, low=True, sounds="tweed", form="riff",
      titles=(("Blood", "Hooves-Down", "Breakneck", "Flank", "No-Quarter", "Red-Spur"), ("Gallop", "Onrush", "Havoc", "Cutdown", "Melee", "Trample"))),
    C("colossal tread", KINDS_ALL, role="boss", serves=(2,), style="knight", band=True, modes=("phrygian", "minor"), bpm=(100, 112), metres=("5/4",), busy=0.45,
      weight=1.0, leads=("trombone",), strong=("lead guitar", "trombone"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"),
      plucks=("rhythm guitar", "muted guitar"), figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("great drum", "taiko"),
      grooves=("half rock", "tom rock"), hall=(2.2, 0.23), lift=0.3, low=True, sounds="doom",
      titles=(("Colossal", "Mountain-Breaker's", "Titanfall", "World-Cracking", "Goliath", "Monolith"), ("Tread", "Wrath", "Footfall", "Collapse", "Heave", "Verdict"))),
    # --- 2026-11-23, night, the sixth round: Knight Rock's towns, storms, inns and camps, where its songs still come round most (3.4, 2.9, 2.7 and 2.5 times
    # --- each), in other shapes and metres and in bands whose riffs are an organ's, an electric piano's, a harpsichord's and a marimba's.
    C("alchemists row", ("regal", "mystic", "haunted", "pastoral"), role="town", style="knight", band=True, modes=("minor", "dorian"), bpm=(92, 104),
      metres=("5/4",), busy=0.45, weight=0.85, leads=("english horn",), strong=("clarinet", "english horn"), under=(), pads=("oohs",), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar", "single guitar"), figures=("low riff", "strum"), basses=("fretless",), kit="room", drums=(),
      grooves=("half rock", "brushes"), hall=(1.8, 0.2), lift=0.1, low=True, sounds="grit", form="verses", turns=True,
      titles=(("Alchemist's", "Mercury", "Retort", "Quicksilver", "Vitriol", "Leaden"), ("Row", "Still", "Formula", "Fume", "Tincture", "Balance"))),
    C("bonemongers", ("haunted", "marsh", "jungle", "desert"), role="town", style="knight", band=True, modes=("minor", "phrygian"), bpm=(112, 126),
      metres=("3/4",), busy=0.5, weight=0.85, leads=("bari sax",), strong=("trombone", "bari sax"), under=(), pads=("pipe drone",), pad_ways=("drone",),
      plucks=("single guitar", "rhythm guitar"), figures=("low riff", "pulse"), basses=("picked bass",), kit="rock", drums=("great drum",),
      grooves=("swamp stomp", "gallows march"), hall=(1.5, 0.16), lift=0.1, low=True, sounds="bones", form="riff", opening="drums", turns=True,
      titles=(("Bonemonger's", "Knucklebone", "Rag-and-Bone", "Ossuary", "Marrow-Cart", "Teeth-Seller's"), ("Pitch", "Barrow", "Haggle", "Stall", "Auction", "Waltz"))),
    C("iron market", ("highland", "desert", "infernal", "frozen"), role="town", style="knight", band=True, modes=("dorian", "minor"), bpm=(100, 112), busy=0.5,
      weight=0.95, leads=("trombone",), strong=("trombone", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"),
      plucks=("rhythm guitar", "single guitar"), figures=("low riff", "riff"), basses=("picked bass",), kit="rock", drums=("timpani",),
      grooves=("anvil rock", "rock"), hall=(1.6, 0.17), lift=0.15, low=True, sounds="hammond", form="riff", opening="bass", turns=True,
      titles=(("Iron", "Copper-Weight", "Nailmaker's", "Tinker's", "Whetted", "Chainlink"), ("Market", "Scales", "Counter", "Bargain", "Levy", "Wagon"))),
    C("thunderhead", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(168, 184), metres=("6/8",), busy=0.55, weight=1.0,
      leads=("viola",), strong=("lead guitar", "viola"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "muted guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("gallows march", "black toms"), hall=(2.0, 0.22),
      lift=0.3, low=True, sounds="hammond", form="riff", turns=True,
      titles=(("Thunderhead", "Sky-Riven", "Anvil-Cloud", "Stormglass", "Gale-Torn", "Forked"), ("Front", "Surge", "Bolt", "Downburst", "Rumble", "Wall"))),
    C("black hail", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(132, 146), metres=("7/8",), busy=0.5, weight=1.0,
      leads=("cello",), strong=("cello", "lead guitar"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("half rock", "gallows march"), hall=(2.2, 0.24),
      lift=0.25, low=True, sounds="cellos", form="verses", turns=True,
      titles=(("Black", "Ice-Shot", "Splintered", "Sleet-Blind", "Bitter", "Roof-Breaking"), ("Hail", "Volley", "Battery", "Pelting", "Siege", "Salvo"))),
    C("jesters cellar", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(120, 132), metres=("3/4",), busy=0.55, weight=0.7,
      leads=("clarinet",), strong=("fiddle", "clarinet"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"),
      figures=("riff", "arp"), basses=("fretless",), kit="room", drums=(), grooves=("shuffle", "brushes"), hall=(1.2, 0.13), lift=0.0, low=True,
      sounds="baroque", form="jam", opening="drums", turns=True,
      titles=(("Jester's", "Motley", "Bell-Capped", "Fool's", "Cracked-Mask", "Lord Misrule's"), ("Cellar", "Riddle", "Round", "Galliard", "Revel", "Wager"))),
    C("gin alley", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(96, 108), metres=("5/4",), busy=0.5, weight=0.65,
      leads=("alto sax",), strong=("alto sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "vibes"), figures=("riff", "arp"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.1, 0.12), lift=0.0, low=True, sounds="grit", form="jam", turns=True,
      titles=(("Gin", "Juniper", "Back-Alley", "Penny-Dreadful", "Bathtub", "Blue-Ruin"), ("Alley", "Gutter", "Nightcap", "Slur", "Measure", "Haze"))),
    C("outriders fire", KINDS_ALL, role="camp", style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 96), metres=("3/4",), busy=0.4, weight=0.65,
      leads=("mandolin",), strong=("viola", "mandolin"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("twang guitar", "guitar"), figures=("arp", "strum"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "none"), hall=(1.9, 0.21), lift=0.0, low=True, sounds="twang", form="burn",
      titles=(("Outrider's", "Saddle-Sore", "Border-Scout's", "Spur-Lit", "Wind-Burnt", "Picket"), ("Fire", "Halter", "Ration", "Bedroll", "Watch", "Coals"))),
    C("bone fire", ("haunted", "jungle", "marsh", "desert", "infernal"), role="camp", style="knight", band=True, modes=("minor", "phrygian"), bpm=(108, 120),
      metres=("6/8",), busy=0.45, weight=0.8, leads=("bass flute",), strong=("viola", "bass flute"), under=(), pads=("pipe drone",), pad_ways=("drone",),
      plucks=("single guitar", "rhythm guitar"), figures=("low riff", "arp"), basses=("fretless",), kit="rock", drums=("great drum",),
      grooves=("swamp stomp", "gallows march"), hall=(1.7, 0.19), lift=0.0, low=True, sounds="bones", form="verses", opening="drums", turns=True,
      titles=(("Bone", "Witch-Doctor's", "Smoke-Eater's", "Ancestor", "Painted", "Feathered"), ("Fire", "Circle", "Rattle", "Offering", "Chant", "Ember"))),
    C("wardens lantern", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "dorian"), bpm=(88, 100), metres=("3/4",), busy=0.4, weight=0.6,
      leads=("english horn",), strong=("cello", "english horn"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"),
      figures=("arp", "toll"), basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "none"), hall=(2.2, 0.24), lift=0.0, low=True,
      sounds="baroque", form="burn",
      titles=(("Warden's", "Moth-Lit", "Hollow-Eyed", "Shuttered", "Keyholder's", "Thirteenth"), ("Lantern", "Round", "Hour", "Corridor", "Pace", "Key"))),
    # (Warcraft's fifth round: three inns, where one song of fifty-one was heavy, three towns, a night and three walks, in the shapes and the metres.)
    C("cardsharps den", KINDS_ALL, role="ember", modes=("dorian", "minor"), bpm=(96, 108), metres=("5/4",), busy=0.5, weight=0.75,
      leads=("clarinet", "bass clarinet"), strong=("clarinet", "horns"), under=("celli",), pads=("oohs", "celli slow"), pad_ways=("drone", "pad"),
      plucks=("piano", "vibes"), figures=("pulse", "oompah"), basses=("acoustic bass", "celli pizz"), kit="folk", drums=(), grooves=("tick", "claps"),
      hall=(1.4, 0.16), dark=True, opens=True, lift=0.0, low=True, form="verses",
      titles=(("Cardsharp's", "Marked-Deck", "Loaded-Dice", "Sleeve-Ace", "Bluffer's", "Cold-Hand"), ("Den", "Deal", "Wager", "Cut", "Tell", "Stake"))),
    C("wake house", ("haunted", "regal", "pastoral", "marsh"), role="ember", modes=("minor", "dorian"), bpm=(100, 112), metres=("3/4",), busy=0.45, weight=0.7,
      leads=("cello", "viola"), strong=("viola", "euphonium"), under=("bass clarinet",), pads=("oohs", "strings slow"), pad_ways=("drone", "pad"),
      plucks=("piano", "harp"), figures=("oompah", "arp"), basses=("acoustic bass", "celli"), kit="folk", drums=(), grooves=("waltz", "tick"),
      hall=(1.8, 0.2), dark=True, opens=True, lift=0.0, low=True, form="burn",
      titles=(("Wake", "Shrouded", "Coffin-Side", "Keening", "Candle-End", "Widower's"), ("House", "Toast", "Pour", "Circle", "Cup", "Benediction"))),
    C("mutineers hold", ("coast", "frozen", "highland", "infernal"), role="ember", modes=("phrygian", "minor"), bpm=(116, 128), metres=("7/8",), busy=0.5,
      weight=0.8, leads=("bassoon", "trombone"), strong=("trombone", "horns"), under=("tuba",), pads=("celli slow", "choir"), pad_ways=("drone",),
      plucks=("pizzicato", "dulcimer"), figures=("pattern", "pulse"), basses=("basses pizz", "celli"), kit="wood", drums=("taiko",),
      grooves=("bones", "hunt"), hall=(1.6, 0.18), dark=True, opens=True, lift=0.0, low=True, form="verses",
      titles=(("Mutineer's", "Bilge-Rat", "Black-Spot", "Keelhauled", "Castaway's", "Brig"), ("Hold", "Grog", "Dice", "Whisper", "Plank", "Oath"))),
    C("quarantine gate", ("regal", "haunted", "pastoral", "marsh"), role="town", modes=("minor", "phrygian"), bpm=(88, 100), metres=("5/4",), busy=0.4,
      weight=0.8, leads=("viola", "english horn"), strong=("horns", "cello"), under=("celli", "bass clarinet"), pads=("strings slow", "tremolo"),
      pad_ways=("tremolo", "drone"), plucks=("pizzicato", "harpsichord"), figures=("pulse", "toll"), basses=("celli", "basses"), kit="march",
      drums=("timpani",), grooves=("tick", "dirge"), hall=(2.4, 0.27), dark=True, opens=True, lift=0.15, low=True, form="burn",
      titles=(("Quarantine", "Fever-Flag", "Barred", "Lime-Pit", "Leper's", "Sealed"), ("Gate", "Cordon", "Curfew", "Ward", "Handcart", "Register"))),
    C("wreckage quay", ("coast", "frozen"), role="town", modes=("dorian", "minor"), bpm=(124, 136), metres=("6/8",), busy=0.55, weight=0.85,
      leads=("bass clarinet", "horns"), strong=("horns", "trombone"), under=("tuba", "celli"), pads=("celli slow", "choir"), pad_ways=("drone", "pad"),
      plucks=("dulcimer", "pizzicato"), figures=("rock", "pulse"), basses=("basses", "celli"), kit="wood", drums=("great drum",),
      grooves=("hunt", "claps"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.15, low=True, form="verses",
      titles=(("Wreckage", "Gull-Picked", "Drift-Timber", "Salvager's", "Barnacled", "Spar"), ("Quay", "Haul", "Auction", "Windlass", "Dockside", "Reckoning"))),
    C("ash ward", ("infernal", "desert", "jungle"), role="town", modes=("phrygian", "minor"), bpm=(108, 120), metres=("7/8",), busy=0.5,
      weight=0.9, leads=("english horn", "trombone"), strong=("brass", "horns"), under=("tuba", "bassoon"), pads=("choir", "basses slow"),
      pad_ways=("drone", "tremolo"), plucks=("strings", "marimba"), figures=("pattern", "hammer"), basses=("basses", "celli"), kit="hands",
      drums=("taiko", "timpani"), grooves=("war camp", "darbuka"), hall=(2.2, 0.24), dark=True, opens=True, lift=0.2, low=True, form="verses",
      titles=(("Ash", "Brazier", "Obsidian-Gate", "Smoke-Veiled", "Coal-Eyed", "Sulphur"), ("Ward", "Bazaar", "Tribute", "Muster", "Conclave", "Barter"))),
    C("last redoubt", ("highland", "regal", "frozen"), modes=("minor", "phrygian"), bpm=(84, 96), busy=0.45, weight=1.0, leads=("horns", "cello"),
      strong=("brass", "full choir"), under=("trombone", "tuba"), pads=("strings slow", "choir"), pad_ways=("drone", "tremolo"),
      plucks=("pizzicato", "strings"), figures=("pulse", "gallop"), basses=("basses", "celli"), kit="march", drums=("timpani", "great drum"),
      grooves=("march", "battle"), hall=(2.8, 0.3), dark=True, opens=True, lift=0.2, low=True, form="burn",
      titles=(("Last", "Forlorn", "Unrelieved", "Broken-Wall", "Starved-Out", "Rearguard"), ("Redoubt", "Hope", "Bastion", "Sortie", "Breach", "Muster"))),
    C("tide of teeth", ("coast", "marsh", "jungle"), modes=("phrygian", "minor"), bpm=(98, 110), metres=("5/4",), busy=0.45, weight=0.9,
      leads=("bassoon", "bass flute"), strong=("trombone", "horns"), under=("tuba", "bass clarinet"), pads=("tremolo", "celli slow"),
      pad_ways=("tremolo", "drone"), plucks=("marimba", "pizzicato"), figures=("pattern", "pulse"), basses=("basses", "celli"), kit="wood",
      drums=("taiko",), grooves=("hunt", "bog"), hall=(2.4, 0.26), dark=True, opens=True, lift=0.2, low=True, form="verses",
      titles=(("Teeth", "Razor-Reef", "Shark-Fin", "Moray", "Blood-Chum", "Deep-Jaw"), ("Tide", "Shoal", "Frenzy", "Undertow", "Drag", "Circle"))),
    C("burnt orchard", ("pastoral", "haunted"), modes=("minor", "dorian"), bpm=(92, 104), metres=("3/4",), busy=0.4, weight=0.8, leads=("viola", "clarinet"),
      strong=("cello", "horns"), under=("bass clarinet", "celli"), pads=("strings slow", "oohs"), pad_ways=("drone", "tremolo"),
      plucks=("harp", "pizzicato"), figures=("arp", "toll"), basses=("celli", "basses"), kit="orchestra", drums=("timpani",), grooves=("dirge", "tick"),
      hall=(2.6, 0.28), dark=True, opens=True, lift=0.15, low=True, form="burn",
      titles=(("Burnt", "Cinder-Bough", "Blackthorn", "Wormwood", "Salted", "Windfall"), ("Orchard", "Acre", "Furrow", "Harvest", "Hedge", "Threshing"))),
    C("hour of wolves", KINDS_ALL, role="night", modes=("minor", "phrygian"), bpm=(76, 88), metres=("5/4",), busy=0.35, weight=0.6,
      leads=("bass flute", "viola"), strong=("viola", "horns"), under=("bass clarinet",), pads=("celli slow", "oohs"), pad_ways=("drone", "tremolo"),
      plucks=("harp", "pizzicato"), figures=("arp", "toll"), basses=("celli slow", "basses slow"), kit="folk", drums=("timpani",), grooves=("none", "drip"),
      hall=(3.0, 0.33), dark=True, opens=True, lift=0.0, low=True, form="verses",
      titles=(("Wolf", "Yellow-Eyed", "Howling", "Pack", "Scentless", "Gaunt"), ("Hour", "Vigil", "Silence", "Trail", "Frost", "Circle"))),
    # --- 2026-11-24, night, the seventh round: Knight Rock's towns, storms, inns, camps and caves, heard 2.1 to 3.0 times each still, and the walks with the fewest; by the bands that have had a song or
    # --- two (the garage's hollow guitars, the skald's torn harp, the brawl's saxophones, the saloon's piano, a church organ, a harpsichord, a marimba), in odd metres, every theme told another way each
    # --- time it comes back (grows).
    C("tanners yard", ("pastoral", "highland", "coast", "marsh"), role="town", style="knight", band=True, modes=("minor", "dorian"), bpm=(120, 132),
      metres=("3/4",), busy=0.5, weight=0.85, leads=("subtone sax",), strong=("lead guitar", "subtone sax"), under=(), pads=("rock organ",), pad_ways=("drone",),
      plucks=("rhythm guitar", "single guitar"), figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("great drum",),
      grooves=("swamp stomp", "tom rock"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="garage", form="riff", opening="bass", turns=True, grows=True,
      titles=(("Tanner's", "Hide-Scraper's", "Vat", "Flayer's", "Curing", "Rawhide"), ("Yard", "Reek", "Trestle", "Scrape", "Pickle", "Wash"))),
    C("knife guild", ("regal", "haunted", "mystic"), role="town", style="knight", band=True, modes=("minor", "phrygian"), bpm=(126, 138), metres=("7/8",),
      busy=0.5, weight=0.85, leads=("viola",), strong=("lead guitar", "viola"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "arp"), basses=("picked bass",), kit="room", drums=("timpani",), grooves=("half rock", "gallows march"), hall=(1.8, 0.2), lift=0.1,
      low=True, sounds="baroque", form="verses", turns=True, grows=True,
      titles=(("Knife-Guild", "Poisoner's", "Whispered", "Oath-Bound", "Silk-Gloved", "Two-Faced"), ("Contract", "Parlour", "Pact", "Mark", "Ledger", "Antidote"))),
    C("coal exchange", ("infernal", "desert", "highland", "frozen"), role="town", style="knight", band=True, modes=("minor", "dorian"), bpm=(92, 104), busy=0.45,
      weight=0.95, leads=("trombone",), strong=("lead guitar", "trombone"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "riff"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "half rock"), hall=(1.5, 0.16), lift=0.15,
      low=True, sounds="brawl", form="riff", opening="drums", turns=True, grows=True,
      titles=(("Pit-Head", "Black-Lung", "Slag-Town", "Shift-Bell", "Company-Store", "Colliers'"), ("Exchange", "Whistle", "Strike", "Wages", "Picket", "Lockout"))),
    C("rainmakers drum", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(140, 152), metres=("5/4",), busy=0.5, weight=1.0,
      leads=("euphonium",), strong=("lead guitar", "euphonium"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "muted guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("black toms", "gallows march"), hall=(2.2, 0.24), lift=0.25,
      low=True, sounds="skald", form="riff", opening="drums", turns=True, grows=True,
      titles=(("Rain-Maker's", "Flood-Called", "Levee-Breaking", "Torrent", "Cloud-Seer's", "Drenched"), ("Drum", "Curse", "Summons", "Dance", "Deluge", "Bargain"))),
    C("squall line", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(152, 166), busy=0.55, weight=1.0,
      leads=("tenor sax",), strong=("tenor sax", "lead guitar"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "muted guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("train", "tom rock"), hall=(1.8, 0.2), lift=0.25, low=True,
      sounds="garage", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Squall-Line", "Whitecap", "Gale-Force", "Cyclone", "Falling-Glass", "Lee-Shore"), ("Wail", "Breaker", "Sprint", "Siren", "Scream", "Riptide"))),
    C("back stairs", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), metres=("7/8",), busy=0.55, weight=0.65,
      leads=("clarinet",), strong=("clarinet", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "vibes"), figures=("riff", "arp"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.1, 0.12), lift=0.0, low=True, sounds="saloon", form="jam", turns=True, grows=True,
      titles=(("Back-Stairs", "Scullery", "Lock-In", "Barrel-Room", "Tallow-End", "Chalked-Up"), ("Session", "Groove", "Tab", "Argument", "Tumble", "Last Round"))),
    C("drovers rest", ("pastoral", "highland", "desert", "jungle"), role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(88, 98), metres=("6/8",), busy=0.45,
      weight=0.6, leads=("cello",), strong=("cello", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("twang guitar", "guitar"), figures=("arp", "strum"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "shuffle"), hall=(1.6, 0.18), lift=0.0, low=True, sounds="twang", form="verses", grows=True,
      titles=(("Drover's", "Trail-Worn", "Cattle-Thief's", "Dry-Creek", "Long-Haul", "Branding"), ("Rest", "Stew", "Tally", "Blanket", "Bottle", "Lament"))),
    C("scavengers camp", KINDS_ALL, role="camp", style="knight", band=True, modes=("minor", "phrygian"), bpm=(84, 94), metres=("5/4",), busy=0.4, weight=0.75,
      leads=("euphonium",), strong=("viola", "euphonium"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("single guitar", "guitar"), figures=("arp", "toll"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "gallows march"), hall=(2.0, 0.22), lift=0.0, low=True, sounds="skald", form="burn",
      turns=True, grows=True,
      titles=(("Scavenger's", "Carrion", "Picked-Clean", "Boot-Stealer's", "After-Battle", "Crow-Shared"), ("Camp", "Pickings", "Share", "Haul", "Fire", "Reckoning"))),
    C("bone mill", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(82, 94), metres=("3/4",), busy=0.4, weight=0.85,
      leads=("bari sax",), strong=("lead guitar", "bari sax"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("muted guitar", "single guitar"), figures=("chug", "low riff"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("black toms", "half rock"), hall=(2.8, 0.3), lift=0.0, low=True, sounds="bones", form="riff",
      opening="drums", turns=True, grows=True,
      titles=(("Bone-Mill", "Grinding", "Skull-Paved", "Deep-Quarried", "Meal-Dust", "Millstone"), ("Wheel", "Hopper", "Chute", "Sluice", "Race", "Grist"))),
    C("tithe collectors", ("regal", "pastoral"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(100, 112), busy=0.45, weight=0.95, leads=("trombone",),
      strong=("trombone", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "toll"),
      basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("gallows march", "half rock"), hall=(2.6, 0.28), lift=0.15, low=True, sounds="cathedral",
      form="riff", turns=True, grows=True,
      titles=(("Tithe", "Toll-Road", "Bailiff's", "Writ-Bearer's", "Seized", "Tax-Day"), ("Collector", "Knock", "Distraint", "Summons", "Levy-Drum", "Foreclosure"))),
    C("smugglers run", ("coast", "marsh"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(134, 146), busy=0.55, weight=0.9, leads=("trumpet",),
      strong=("trumpet", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "arp"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("train", "tom rock"), hall=(1.6, 0.18), lift=0.2, low=True, sounds="garage", form="riff", opening="drums",
      turns=True, grows=True,
      titles=(("Smuggler's", "False-Light", "Contraband", "Customs-Man's", "Sunken-Cask", "Muffled-Oar"), ("Run", "Cove", "Drop", "Chase", "Cargo", "Getaway"))),
    C("avalanche", ("highland", "frozen"), style="knight", band=True, modes=("minor", "dorian"), bpm=(112, 124), metres=("7/8",), busy=0.5, weight=1.0, leads=("horns",),
      strong=("horns", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "riff"),
      basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("rock ride", "swamp stomp"), hall=(1.8, 0.2), lift=0.2, low=True, sounds="brawl", form="riff",
      opening="bass", turns=True, grows=True,
      titles=(("Avalanche", "Ice-Axe", "Ridge-Runner's", "Scree", "Snow-Blind", "Rope-Parted"), ("Roar", "Plunge", "Slide", "Debris", "Cornice", "Aftershock"))),
    C("glass furnace", ("desert", "infernal"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(104, 116), metres=("3/4",), busy=0.4, weight=0.85,
      leads=("english horn",), strong=("viola", "english horn"), under=(), pads=("oohs",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "arp"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("desert rock", "half rock"), hall=(2.2, 0.24), lift=0.2, low=True,
      sounds="grit", form="burn", turns=True, grows=True,
      titles=(("Glass-Furnace", "Shimmering", "Kiln-Born", "Sun-Forged", "Cracked-Lens", "Fused-Sand"), ("Vision", "Breath", "Crucible-Song", "Haze", "Heat-Song", "Burn"))),
    # (Warcraft's seventh: three towns, two storms, a camp, an inn and six walks, each a company's of its own, in the shapes and the metres.)
    C("salt market", ("desert", "coast", "marsh"), role="town", modes=("phrygian", "minor"), bpm=(96, 108), metres=("5/4",), busy=0.45, weight=0.8,
      leads=("english horn", "bass clarinet"), strong=("horns", "cello"), under=("celli", "bassoon"), pads=("strings slow", "tremolo"), pad_ways=("drone", "tremolo"),
      plucks=("dulcimer", "guitar"), figures=("pattern", "pulse"), basses=("celli", "basses"), kit="hands", drums=("taiko",), grooves=("darbuka", "caravan"),
      hall=(2.0, 0.22), dark=True, opens=True, lift=0.15, low=True, sounds="caravan", form="verses", grows=True,
      titles=(("Salt", "Brine-Pan", "Weigh-Master's", "Crusted", "White-Cart", "Evaporation"), ("Market", "Rake", "Measure", "Haggling", "Caravanserai", "Duty"))),
    C("debtors prison", ("regal", "haunted", "pastoral"), role="town", modes=("minor", "dorian"), bpm=(96, 108), metres=("3/4",), busy=0.4, weight=0.75,
      leads=("viola", "clarinet"), strong=("cello", "viola"), under=("bass clarinet",), pads=("strings slow", "oohs"), pad_ways=("drone", "tremolo"),
      plucks=("pizzicato", "piano"), figures=("pulse", "toll"), basses=("celli", "basses"), kit="folk", drums=("timpani",), grooves=("tick", "dirge"),
      hall=(1.8, 0.2), dark=True, opens=True, lift=0.15, low=True, sounds="quartet", form="burn", grows=True,
      titles=(("Debtor's", "Barred-Window", "Pawned", "Turnkey's", "Hollow-Purse", "Promissory"), ("Prison", "Plea", "Arrears", "Waltz", "Interest", "Visitor"))),
    C("foundry gate", ("highland", "infernal", "frozen"), role="town", modes=("minor", "phrygian"), bpm=(100, 112), busy=0.5, weight=0.95,
      leads=("horns", "trombone"), strong=("brass", "horns"), under=("tuba", "trombone"), pads=("choir", "basses slow"), pad_ways=("drone", "tremolo"),
      plucks=("dulcimer", "strings"), figures=("hammer", "pulse"), basses=("basses", "celli"), kit="march", drums=("timpani", "great drum"), grooves=("anvil", "march"),
      hall=(2.2, 0.24), dark=True, opens=True, lift=0.2, low=True, sounds="iron brass", form="verses", grows=True,
      titles=(("Foundry-Gate", "Ingot", "Casting-Floor", "Crane", "Riveter's", "Bellows-Boy's"), ("Muster", "Pour", "Gantry", "Shift", "Tapping", "Parade"))),
    C("drowned bells", ("marsh", "coast", "mystic"), role="storm", modes=("minor", "phrygian"), bpm=(150, 164), metres=("6/8",), busy=0.5, weight=1.0,
      leads=("bass flute", "viola"), strong=("horns", "full choir"), under=("trombone", "tuba"), pads=("tremolo", "choir"), pad_ways=("tremolo", "drone"),
      plucks=("bells", "pizzicato"), figures=("gallop", "pattern"), basses=("basses", "celli"), kit="orchestra", drums=("timpani",), grooves=("hunt", "battle"),
      hall=(2.8, 0.3), dark=True, opens=True, lift=0.25, low=True, sounds="crypt", form="verses", grows=True,
      titles=(("Drowned-Bell", "Steeple-Deep", "Tolling", "Surf-Buried", "Sexton-Tide", "Flooded-Nave"), ("Tempest", "Peal", "Warning", "Surge", "Knell", "Breach"))),
    C("sand wall", ("desert", "infernal", "jungle"), role="storm", modes=("phrygian", "minor"), bpm=(132, 144), metres=("7/8",), busy=0.5, weight=1.0,
      leads=("horns", "bassoon"), strong=("brass", "horns"), under=("tuba", "trombone"), pads=("choir", "tremolo"), pad_ways=("tremolo", "drone"),
      plucks=("marimba", "strings"), figures=("pattern", "gallop"), basses=("basses", "celli"), kit="hands", drums=("taiko", "great drum"), grooves=("war camp", "darbuka"),
      hall=(2.2, 0.24), dark=True, opens=True, lift=0.25, low=True, sounds="horde", form="verses", grows=True,
      titles=(("Sand-Wall", "Sky-Eating", "Flensing", "Scouring", "Dune-Walker's", "Simoom"), ("Advance", "Stampede", "Choke", "Rampart", "Onslaught", "Blindness"))),
    C("poachers fire", ("pastoral", "highland", "jungle"), role="camp", modes=("dorian", "minor"), bpm=(82, 94), metres=("5/4",), busy=0.4, weight=0.55,
      leads=("viola", "bass clarinet"), strong=("viola", "cello"), under=("bassoon",), pads=("strings slow",), pad_ways=("drone", "pad"), plucks=("guitar", "harp"),
      figures=("arp", "rock"), basses=("celli pizz", "acoustic bass"), kit="hands", drums=("frame drums",), grooves=("bones", "none"), hall=(2.0, 0.23), dark=True,
      opens=True, lift=0.0, low=True, sounds="consort", form="burn", grows=True,
      titles=(("Poacher's", "Snare-Set", "Gamekeeper's", "Night-Netted", "Blooded", "Hushed"), ("Fire", "Share", "Wire", "Moonrise", "Supper", "Oath"))),
    C("gallows ale", KINDS_ALL, role="ember", modes=("dorian", "minor"), bpm=(116, 128), metres=("7/8",), busy=0.5, weight=0.75, leads=("clarinet", "bassoon"),
      strong=("clarinet", "horns"), under=("tuba",), pads=("oohs", "celli slow"), pad_ways=("drone", "pad"), plucks=("piano", "dulcimer"), figures=("oompah", "pulse"),
      basses=("acoustic bass", "basses pizz"), kit="wood", drums=(), grooves=("claps", "tick"), hall=(1.4, 0.16), dark=True, opens=True, lift=0.0, low=True, sounds="carnival",
      form="verses", grows=True,
      titles=(("Gallows-Ale", "Hangman's", "Last-Wish", "Blindfold", "Crowd-Pleaser's", "Rope-Maker's"), ("Pour", "Round", "Jest", "Toast", "Stagger", "Encore"))),
    C("mourning court", ("regal", "frozen"), modes=("minor",), bpm=(88, 100), metres=("3/4",), busy=0.4, weight=0.8, leads=("english horn", "cello"),
      strong=("violins", "horns"), under=("bass clarinet", "celli"), pads=("strings slow", "oohs"), pad_ways=("drone", "tremolo"), plucks=("harp", "harpsichord"),
      figures=("toll", "arp"), basses=("celli", "basses"), kit="folk", drums=("timpani",), grooves=("dirge", "tick"), hall=(2.6, 0.28), dark=True, opens=True,
      lift=0.15, low=True, sounds="silk", form="burn", grows=True,
      titles=(("Mourning", "Black-Veiled", "Empty-Throne", "Half-Mast", "Dowager's", "Embalmer's"), ("Court", "Procession", "Audience", "Ring", "Corridor", "Veil"))),
    C("leech road", ("marsh", "haunted"), modes=("phrygian", "minor"), bpm=(88, 100), metres=("5/4",), busy=0.45, weight=0.85, leads=("bassoon", "bass clarinet"),
      strong=("horns", "clarinet"), under=("tuba", "bassoon"), pads=("tremolo", "celli slow"), pad_ways=("tremolo", "drone"), plucks=("marimba", "pizzicato"),
      figures=("pattern", "pulse"), basses=("basses", "celli"), kit="wood", drums=("great drum",), grooves=("bog", "bones"), hall=(2.2, 0.25), dark=True, opens=True,
      lift=0.2, low=True, sounds="winds", form="verses", grows=True,
      titles=(("Leech", "Ague-Ridden", "Plank-Road", "Bloated", "Sucking-Mud", "Fen-Doctor's"), ("Road", "Wade", "Jar", "Toll", "Crossing", "Remedy"))),
    C("wreckers light", ("coast",), modes=("minor", "dorian"), bpm=(104, 116), metres=("6/8",), busy=0.5, weight=0.9, leads=("horns", "viola"),
      strong=("horns", "full choir"), under=("euphonium", "trombone"), pads=("choir", "strings slow"), pad_ways=("drone", "pad"), plucks=("dulcimer", "mandolin"),
      figures=("rock", "gallop"), basses=("basses", "celli"), kit="folk", drums=("great drum",), grooves=("hunt", "claps"), hall=(2.2, 0.25), dark=True, opens=True,
      lift=0.2, low=True, sounds="mead hall", form="verses", grows=True,
      titles=(("Wrecker's", "Cliff-Fire", "Lured", "Foundering", "Cold-Harbour", "Rock-Torn"), ("Light", "Lie", "Plunder", "Reef", "Chorus", "Watch"))),
    C("blind oracle", ("mystic", "regal"), modes=("phrygian", "minor"), bpm=(88, 100), metres=("7/8",), busy=0.4, weight=0.8, leads=("cello", "english horn"),
      strong=("choir", "cello"), under=("full choir",), pads=("organ", "oohs"), pad_ways=("drone", "pad"), plucks=("handbells", "harp"), figures=("toll", "pattern"),
      basses=("basses", "celli"), kit="orchestra", drums=("timpani",), grooves=("dirge", "stately"), hall=(3.0, 0.33), dark=True, opens=True, lift=0.15, low=True,
      sounds="monastery", form="burn", grows=True,
      titles=(("Blind", "Third-Eye", "Entranced", "Smoke-Drunk", "Veiled-Seer's", "Foretold"), ("Oracle", "Answer", "Rite", "Tongue", "Prophecy", "Cavern"))),
    C("black harvest", ("pastoral", "haunted"), modes=("minor", "dorian"), bpm=(108, 120), metres=("6/8",), busy=0.5, weight=0.85, leads=("viola", "horns"),
      strong=("violins", "horns"), under=("euphonium", "celli"), pads=("pipe drone", "strings slow"), pad_ways=("drone",), plucks=("mandolin", "pizzicato"),
      figures=("rock", "strum"), basses=("acoustic bass", "celli"), kit="folk", drums=("great drum",), grooves=("claps", "hunt"), hall=(1.8, 0.2), dark=True, opens=True,
      lift=0.2, low=True, sounds="highland", form="verses", grows=True,
      titles=(("Black-Harvest", "Blighted", "Sickle", "Scythe-Song", "Rotting-Sheaf", "Reaper-Moon"), ("Reel", "Gathering", "Threshing-Song", "Famine", "Barn", "Tithe-Dance"))),
    C("vulture court", ("desert", "infernal"), modes=("phrygian", "minor"), bpm=(96, 108), metres=("5/4",), busy=0.4, weight=0.85,
      leads=("bass flute", "cello"), strong=("horns", "cello"), under=("bass clarinet", "celli"), pads=("tremolo", "oohs"), pad_ways=("drone", "tremolo"),
      plucks=("vibes", "kalimba"), figures=("pattern", "toll"), basses=("basses slow", "celli"), kit="hands", drums=("taiko", "timpani"), grooves=("darbuka", "heat"),
      hall=(2.4, 0.27), dark=True, opens=True, lift=0.15, low=True, sounds="bronze", form="burn", grows=True,
      titles=(("Vulture", "Bone-Throned", "Sun-Judged", "Circling", "Thirst-King's", "Bleached-Robe"), ("Court", "Verdict", "Feast", "Spiral", "Tribunal", "Wake"))),
    # --- 2026-11-25, the eighth round: three bands of their own (the noir, the jug, the drumline), each heard by the same music first: a town, a walk and a night; a walk, a fight and a camp; a town, a
    # --- battleground and a walk.
    C("rain alley", ("regal", "haunted", "mystic"), role="town", style="knight", band=True, modes=("minor", "dorian"), bpm=(92, 104), busy=0.45, weight=0.7,
      leads=("subtone sax",), strong=("subtone sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "vibes"),
      figures=("riff", "arp"), basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="noir", form="verses",
      grows=True,
      titles=(("Rain-Alley", "Neon-Ghost", "Trench-Coat", "Cigarette", "Wet-Cobble", "Doorway"), ("Stakeout", "Tail", "Alibi", "Double-Cross", "Payoff", "Frame-Up"))),
    C("informers walk", ("regal", "coast", "marsh"), style="knight", band=True, modes=("dorian", "minor"), bpm=(112, 124), metres=("5/4",), busy=0.5, weight=0.75,
      leads=("clarinet",), strong=("clarinet", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "arp"),
      basses=("fretless",), kit="room", drums=(), grooves=("shuffle", "brushes"), hall=(1.3, 0.14), lift=0.15, low=True, sounds="noir", form="jam", opening="bass", turns=True, grows=True,
      titles=(("Informer's", "Stool-Pigeon", "Night-Train", "Dockside-Fog", "Two-Timer's", "Snitch"), ("Walk", "Whisper", "Getaway", "Angle", "Shadow-Step", "Meet"))),
    C("blood feud", KINDS_ALL, role="battle", serves=(2,), style="knight", band=True, modes=("minor", "dorian"), bpm=(160, 174), busy=0.6, weight=1.0,
      leads=("fiddle",), strong=("lead guitar", "accordion"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "chug"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("train", "gallows march"), hall=(1.2, 0.13), lift=0.25, low=True, sounds="jug", form="riff", grows=True,
      titles=(("Blood-Feud", "Shotgun", "Kinfolk's", "Grudge", "Family-Plot", "Buckshot"), ("Reckoning", "Hoedown", "Ambush-Reel", "Vendetta", "Breakneck", "Eye for an Eye"))),
    C("executioners parade", ("regal", "infernal", "desert"), role="town", style="knight", band=True, modes=("minor", "phrygian"), bpm=(96, 108), busy=0.45, weight=0.95,
      leads=("euphonium",), strong=("lead guitar", "euphonium"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "toll"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("gallows march", "half rock"), hall=(2.0, 0.22), lift=0.15, low=True,
      sounds="drumline", form="riff", opening="drums", turns=True, grows=True,
      titles=(("Executioner's", "Block-and-Axe", "Public-Holiday", "Drummed-Out", "Sentence-Day", "Hooded"), ("Parade", "Cadence", "March-Past", "Verdict-Drum", "Procession-Beat", "Salute"))),
    C("last tram", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "dorian"), bpm=(92, 104), metres=("3/4",), busy=0.4, weight=0.6,
      leads=("english horn",), strong=("english horn", "cello"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "vibes"), figures=("arp", "toll"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "none"), hall=(1.8, 0.2), lift=0.0, low=True, sounds="noir", form="burn", grows=True,
      titles=(("Last-Tram", "Street-Lamp", "Empty-Platform", "Insomniac's", "Four-in-the-Morning", "Shuttered-Bar"), ("Waltz", "Transfer", "Reflection", "Passenger", "Echo", "Depot"))),
    C("moonshine hollow", ("highland", "pastoral"), style="knight", band=True, modes=("dorian", "minor"), bpm=(124, 136), metres=("6/8",), busy=0.6, weight=0.85,
      leads=("accordion",), strong=("lead guitar", "accordion"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "train"), hall=(1.4, 0.15), lift=0.15, low=True, sounds="jug",
      form="riff", opening="drums", turns=True, grows=True,
      titles=(("Moonshine", "Copper-Still", "Revenuer's", "Blind-Tiger", "Corn-Liquor", "Holler"), ("Hollow", "Breakdown", "Still-Song", "Jug", "Raid", "Hundred-Proof"))),
    C("graveside picking", ("haunted", "highland", "marsh"), role="camp", style="knight", band=True, modes=("minor", "dorian"), bpm=(100, 112), metres=("3/4",), busy=0.45, weight=0.65,
      leads=("viola",), strong=("viola", "lead guitar"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"), figures=("arp", "strum"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "shuffle"), hall=(1.8, 0.2), lift=0.0, low=True, sounds="jug", form="burn", grows=True,
      titles=(("Graveside", "Pine-Box", "Hill-Burial", "Lonesome-Pine", "Old-Testament", "Coffin-Nail"), ("Picking", "Lament", "Hymn", "Dirt-Song", "Vigil", "Homecoming"))),
    C("forlorn charge", KINDS_ALL, role="battleground", serves=(0, 1, 2), style="knight", band=True, modes=("minor", "phrygian"), bpm=(136, 148), metres=("6/8",), busy=0.5, weight=1.0,
      leads=("trumpet",), strong=("lead guitar", "trumpet"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "chug"),
      basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("gallows march", "black toms"), hall=(1.5, 0.16), lift=0.25, low=True, sounds="drumline", form="riff", opening="drums",
      turns=True, grows=True,
      titles=(("Forlorn-Hope", "Bugle", "Colours-Down", "Bayonet", "Broken-Square", "Last-Cartridge"), ("Charge", "Advance", "Rally-Drum", "Onset", "Stand-Fast", "Bombardment"))),
    C("black regiment", ("highland", "regal", "frozen"), style="knight", band=True, modes=("minor", "dorian"), bpm=(104, 116), metres=("6/8",), busy=0.5, weight=0.9,
      leads=("trombone",), strong=("lead guitar", "trombone"), under=(), pads=("full choir",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "riff"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("gallows march", "swamp stomp"), hall=(1.9, 0.21), lift=0.2, low=True,
      sounds="drumline", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Black-Regiment", "Conscript's", "Standard-Bearer's", "Ration-Cart", "Sapper's", "Veteran's"), ("Step", "Route-March", "Bivouac-Song", "Roll-Call", "Column", "Retreat-Beat"))),
    # --- 2026-11-25, the ninth round: the bands that stand furthest from the house's (tools/sameness.py: the house band's 126 songs are alike by 0.80; a song of the harpsichord's, the marimba's, the saxophones',
    # --- the torn harp's or the church organ's by 0.68 to 0.71 to them), where Knight Rock is heard most per song: inns, storms, caves, a town, a camp, a walk on the coast and one in the fields.
    C("skittle alley", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(108, 120), metres=("5/4",), busy=0.55, weight=0.65,
      leads=("viola",), strong=("clarinet", "viola"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "vibes"), figures=("riff", "arp"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.2, 0.13), lift=0.0, low=True, sounds="bones", form="jam", turns=True, grows=True,
      titles=(("Skittle-Alley", "Loaded-Dice", "Knucklebone", "Cellar-Rat's", "Three-Fingered", "Marked-Card"), ("Wager", "Side-Bet", "Last Throw", "Sweepings", "Stake", "Sharper"))),
    C("masked supper", ("regal", "mystic", "haunted", "frozen"), role="ember", style="knight", band=True, modes=("minor", "phrygian"), bpm=(96, 106), metres=("3/4",), busy=0.45, weight=0.6,
      leads=("oboe",), strong=("oboe", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"), figures=("arp", "riff"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "shuffle"), hall=(1.5, 0.16), lift=0.0, low=True, sounds="baroque", form="verses", grows=True,
      titles=(("Masquerade", "Candle-Snuffer's", "Velvet-Gloved", "Poison-Ring", "Mirror-Hall", "Powdered"), ("Supper", "Unmasking", "Quarrel", "Toast", "Carriage", "Curtsey"))),
    C("steeple lightning", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(138, 150), busy=0.5, weight=1.0,
      leads=("trombone",), strong=("lead guitar", "trombone"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "muted guitar"),
      figures=("low riff", "toll"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("gallows march", "tom rock"), hall=(2.6, 0.28), lift=0.25, low=True,
      sounds="cathedral", form="riff", opening="drums", turns=True, grows=True,
      titles=(("Steeple-Struck", "Weathercock", "Bell-Rope", "Slate-Shattering", "Gargoyle", "Spire"), ("Tempest", "Peal", "Spout", "Crack", "Alarum", "Collapse"))),
    C("hull breach", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(146, 158), metres=("7/8",), busy=0.5, weight=1.0,
      leads=("english horn",), strong=("lead guitar", "english horn"), under=(), pads=("choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "muted guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("black toms", "train"), hall=(1.8, 0.2), lift=0.25, low=True,
      sounds="cellos", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Hull-Breach", "Mast-Snapping", "Bilge-Black", "Rogue-Wave", "Keelson", "Pump-Manning"), ("Surge", "Wallow", "Broadside", "Founder", "Lurch", "Distress"))),
    C("drowned nave", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(74, 84), metres=("3/4",), busy=0.4, weight=0.8,
      leads=("horns",), strong=("horns", "english horn"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "harp"), figures=("toll", "arp"),
      basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("half rock", "gallows march"), hall=(3.2, 0.34), lift=0.0, low=True, sounds="cathedral", form="burn",
      grows=True,
      titles=(("Drowned-Nave", "Stalactite", "Flooded-Crypt", "Choirless", "Sunken-Altar", "Black-Font"), ("Litany", "Echo-Chant", "Miserere", "Descent", "Antiphon", "Offering"))),
    C("clockwork deep", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(104, 116), metres=("7/8",), busy=0.5, weight=0.85,
      leads=("clarinet",), strong=("lead guitar", "bari sax"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "arp"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("black toms", "swamp stomp"), hall=(2.2, 0.24), lift=0.0, low=True,
      sounds="bones", form="riff", opening="drums", turns=True, grows=True,
      titles=(("Clockwork", "Escapement", "Brass-Cog", "Winding-Key", "Tumbler", "Mainspring"), ("Vault", "Ratchet", "Gallery", "Pendulum", "Trap", "Strike"))),
    C("auction block", ("regal", "pastoral", "coast", "desert"), role="town", style="knight", band=True, modes=("minor", "dorian"), bpm=(100, 112), busy=0.5, weight=0.8,
      leads=("tenor sax",), strong=("tenor sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("riff", "low riff"), basses=("picked bass",), kit="rock", drums=(), grooves=("swamp stomp", "shuffle"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="saloon",
      form="verses", opening="bass", turns=True, grows=True,
      titles=(("Auction-Block", "Pawnbroker's", "Stolen-Goods", "Hammer-Falls", "Bidder's", "Bankrupt"), ("Gavel", "Lot", "Reserve", "Swindle", "Tally-Up", "Receipt"))),
    C("prizefighters fire", KINDS_ALL, role="camp", style="knight", band=True, modes=("dorian", "minor"), bpm=(96, 106), metres=("6/8",), busy=0.5, weight=0.75,
      leads=("tenor sax",), strong=("trumpet", "tenor sax"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("single guitar", "vibes"), figures=("riff", "arp"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("shuffle", "brushes"), hall=(1.6, 0.18), lift=0.0, low=True, sounds="brawl", form="jam", grows=True,
      titles=(("Prizefighter's", "Bare-Knuckle", "Split-Lip", "Corner-Man's", "Cauliflower", "Purse-Money"), ("Fire", "Liniment", "Shadow-Boxing", "Stool", "Long Count", "Wager-Song"))),
    C("burnt harvest", ("pastoral",), style="knight", band=True, modes=("minor", "dorian"), bpm=(100, 112), metres=("6/8",), busy=0.5, weight=0.85,
      leads=("erhu",), strong=("lead guitar", "euphonium"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "half rock"), hall=(1.8, 0.2), lift=0.15, low=True,
      sounds="skald", form="verses", opening="bass", turns=True, grows=True,
      titles=(("Burnt-Harvest", "Ashen-Field", "Straw-King's", "Crow-Sown", "Widow's-Acre", "Scythe"), ("Reaping", "Gleaning", "Furrow", "Threshing", "Sowing", "Stubble"))),
    C("harbour chain", ("coast",), style="knight", band=True, modes=("dorian", "minor"), bpm=(112, 124), busy=0.5, weight=0.9, leads=("alto sax",),
      strong=("alto sax", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "riff"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("swamp stomp", "train"), hall=(1.5, 0.16), lift=0.2, low=True, sounds="hammond", form="riff", opening="drums",
      turns=True, grows=True,
      titles=(("Harbour-Chain", "Dredger's", "Bollard", "Salt-Rot", "Ropewalk", "Stevedore's"), ("Haul", "Rust", "Winch", "Tideway", "Moorings", "Undertow"))),
    # ...and Warcraft's: its towns, heard 2.3 times each from fifteen songs, its inns, its camps, a storm and a walk in the cities, by the companies in turn.
    C("ship breakers", ("coast", "highland", "frozen"), role="town", modes=("minor", "dorian"), bpm=(100, 112), metres=("6/8",), busy=0.5, weight=0.9,
      leads=("horns", "viola"), strong=("horns", "full choir"), under=("euphonium", "trombone"), pads=("choir", "pipe drone"), pad_ways=("drone",), plucks=("mandolin", "dulcimer"),
      figures=("rock", "strum"), basses=("basses", "celli"), kit="folk", drums=("great drum",), grooves=("hunt", "claps"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.15,
      low=True, sounds="mead hall", form="verses", grows=True,
      titles=(("Ship-Breaker's", "Tar-Barrel", "Keel-Laying", "Oar-Worn", "Longhouse", "Rune-Cut"), ("Yard", "Slipway", "Gathering", "Feud", "Moot", "Pyre"))),
    C("plague cloister", ("haunted", "regal", "marsh"), role="town", modes=("phrygian", "minor"), bpm=(84, 96), metres=("5/4",), busy=0.4, weight=0.75,
      leads=("english horn", "cello"), strong=("choir", "horns"), under=("full choir",), pads=("organ", "oohs"), pad_ways=("drone", "pad"), plucks=("handbells", "harp"),
      figures=("toll", "pattern"), basses=("basses", "celli"), kit="orchestra", drums=("timpani",), grooves=("dirge", "tick"), hall=(2.6, 0.3), dark=True, opens=True, lift=0.1,
      low=True, sounds="monastery", form="burn", grows=True,
      titles=(("Plague-Cloister", "Shuttered", "Bell-Muffled", "Almoner's", "Quarantined", "Ashen-Habit"), ("Vespers", "Infirmary", "Gate", "Bread-Line", "Penance", "Vigil"))),
    C("kings graves", ("regal",), modes=("minor", "dorian"), bpm=(86, 98), metres=("3/4",), busy=0.4, weight=0.8, leads=("viola", "bass clarinet"),
      strong=("horns", "viola"), under=("bassoon", "celli"), pads=("strings slow", "oohs"), pad_ways=("drone", "tremolo"), plucks=("harpsichord", "harp"), figures=("toll", "arp"),
      basses=("celli", "basses"), kit="hands", drums=("timpani",), grooves=("stately", "dirge"), hall=(2.4, 0.26), dark=True, opens=True, lift=0.15, low=True, sounds="consort",
      form="burn", grows=True,
      titles=(("King's-Grave", "Marble", "Effigy", "Sceptre", "Lion-Carved", "Iron-Crowned"), ("Walk", "Vault", "Homage", "Epitaph", "Colonnade", "Stair"))),
    C("lampblack lane", ("mystic", "haunted", "infernal"), role="town", modes=("minor", "dorian"), bpm=(92, 104), metres=("7/8",), busy=0.45, weight=0.75,
      leads=("bass flute", "clarinet"), strong=("horns", "cello"), under=("bass clarinet", "celli"), pads=("tremolo", "oohs"), pad_ways=("drone", "tremolo"), plucks=("celesta", "harp"),
      figures=("pattern", "arp"), basses=("celli", "basses"), kit="wood", drums=("frame drums",), grooves=("bones", "tick"), hall=(2.0, 0.23), dark=True, opens=True, lift=0.1,
      low=True, sounds="crypt", form="verses", grows=True,
      titles=(("Lampblack", "Inkwell", "Soot-Fingered", "Candle-Maker's", "Smudged", "Mirrorless"), ("Lane", "Scriptorium", "Apprentice", "Errand", "Inventory", "Curfew"))),
    C("singing bowl", ("mystic", "desert", "infernal"), role="ember", modes=("phrygian", "dorian"), bpm=(84, 96), metres=("5/4",), busy=0.4, weight=0.6,
      leads=("bass flute", "cello"), strong=("cello", "english horn"), under=("bass clarinet",), pads=("oohs",), pad_ways=("drone",), plucks=("vibes", "kalimba"),
      figures=("pattern", "toll"), basses=("basses slow", "celli"), kit="hands", drums=("frame drums",), grooves=("darbuka", "none"), hall=(2.0, 0.24), dark=True, opens=True,
      lift=0.0, low=True, sounds="bronze", form="burn", grows=True,
      titles=(("Singing-Bowl", "Copper-Cup", "Incense", "Low-Cushion", "Smoke-Ring", "Brass-Lamp"), ("Tea-House", "Repose", "Fable", "Water-Pipe", "Stillness", "Guest"))),
    C("silk tent", ("mystic", "desert", "regal"), role="camp", modes=("dorian", "minor"), bpm=(80, 90), metres=("3/4",), busy=0.4, weight=0.55,
      leads=("cello", "clarinet"), strong=("violins", "viola"), under=("bass clarinet",), pads=("oohs", "strings slow"), pad_ways=("drone", "pad"), plucks=("harp", "guitar"),
      figures=("arp", "rock"), basses=("celli pizz", "acoustic bass"), kit="hands", drums=("frame drums",), grooves=("none", "caravan"), hall=(2.2, 0.25), dark=True, opens=True,
      lift=0.0, low=True, sounds="silk", form="burn", grows=True,
      titles=(("Silk-Tent", "Courier's", "Far-Travelled", "Unrolled-Rug", "Merchant-Spy's", "Jasmine"), ("Night", "Parley", "Memory", "Cushion", "Departure", "Letter"))),
    C("reed cutters rest", ("marsh", "jungle", "coast"), role="ember", modes=("dorian", "minor"), bpm=(96, 108), metres=("3/4",), busy=0.45, weight=0.6,
      leads=("clarinet", "bass flute"), strong=("clarinet", "english horn"), under=("bassoon",), pads=("oohs", "celli slow"), pad_ways=("drone", "pad"), plucks=("guitar", "marimba"),
      figures=("arp", "rock"), basses=("celli pizz", "acoustic bass"), kit="wood", drums=(), grooves=("claps", "tick"), hall=(1.5, 0.17), dark=True, opens=True, lift=0.0, low=True,
      sounds="winds", form="verses", grows=True,
      titles=(("Reed-Cutter's", "Eel-Pot", "Punt-Pole", "Damp-Hearth", "Heron-Grey", "Bulrush"), ("Rest", "Broth", "Rumour", "Draught", "Settle", "Lantern"))),
    C("thunder battery", ("regal", "highland", "infernal"), role="storm", modes=("minor", "phrygian"), bpm=(138, 150), metres=("5/4",), busy=0.5, weight=1.0,
      leads=("horns", "trombone"), strong=("brass", "horns"), under=("tuba", "trombone"), pads=("choir", "tremolo"), pad_ways=("tremolo", "drone"), plucks=("bells", "strings"),
      figures=("hammer", "gallop"), basses=("basses", "celli"), kit="march", drums=("timpani", "great drum"), grooves=("battle", "march"), hall=(2.4, 0.26), dark=True, opens=True,
      lift=0.25, low=True, sounds="iron brass", form="verses", grows=True,
      titles=(("Thunder-Battery", "Powder-Smoke", "Breech", "Howitzer", "Bombardier's", "Grape-Shot"), ("Barrage", "Recoil", "Volley", "Range", "Fuse", "Counterfire"))),
    C("drum vigil", ("infernal", "desert", "jungle"), role="camp", modes=("minor", "phrygian"), bpm=(88, 100), metres=("7/8",), busy=0.45, weight=0.8,
      leads=("horns", "bassoon"), strong=("trombone", "horns"), under=("tuba", "trombone"), pads=("choir",), pad_ways=("drone",), plucks=("marimba", "pizzicato"),
      figures=("pattern", "pulse"), basses=("basses", "celli"), kit="hands", drums=("taiko",), grooves=("war camp", "bones"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.0,
      low=True, sounds="horde", form="verses", grows=True,
      titles=(("Drum-Vigil", "Blood-Painted", "Totem", "Chieftain's", "Ember-Eyed", "Tusk-Ringed"), ("Council", "Chant", "Boast", "Stamping", "Omen", "Night-Dance"))),
    C("side show", ("haunted", "regal", "marsh"), role="town", modes=("minor", "phrygian"), bpm=(108, 120), metres=("3/4",), busy=0.5, weight=0.8,
      leads=("clarinet", "bassoon"), strong=("horns", "clarinet"), under=("tuba",), pads=("oohs", "strings slow"), pad_ways=("drone", "tremolo"), plucks=("dulcimer", "xylophone"),
      figures=("oompah", "pulse"), basses=("acoustic bass", "basses pizz"), kit="wood", drums=("timpani",), grooves=("claps", "tick"), hall=(1.8, 0.2), dark=True, opens=True,
      lift=0.1, low=True, sounds="carnival", form="verses", grows=True,
      titles=(("Side-Show", "Barker's", "Two-Headed", "Sawdust", "Ticket-Booth", "Fortune-Teller's"), ("Parade", "Curtain", "Cage", "Trick", "Midway", "Last Show"))),
    # --- 2026-11-25, the eleventh round: the bands and the companies with the fewest songs of their own, where the music is heard most per song (inns, towns, storms, camps and caves), and the dark nights Warcraft owed.
    C("fish quay", ("coast", "marsh", "frozen"), role="town", style="knight", band=True, modes=("minor", "dorian"), bpm=(104, 116), metres=("6/8",), busy=0.55, weight=0.8,
      leads=("accordion",), strong=("fiddle", "accordion"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "banjo"), figures=("low riff", "strum"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "half rock"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="shanty", form="verses",
      opening="bass", turns=True, grows=True,
      titles=(("Fish-Quay", "Gutting-Knife", "Herring-Barrel", "Scale-Slick", "Gull-Fouled", "Net-Loft"), ("Market", "Haggle", "Slab", "Weighing", "Dawn-Shift", "Barter"))),
    C("coopers cellar", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), metres=("7/8",), busy=0.5, weight=0.65,
      leads=("clarinet",), strong=("clarinet", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"), figures=("riff", "arp"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.1, 0.12), lift=0.0, low=True, sounds="garage", form="jam", turns=True, grows=True,
      titles=(("Cooper's", "Stave", "Hoop-Iron", "Sawdust-Floor", "Cask-Strength", "Bung-Hammer"), ("Cellar", "Round", "Tap", "Leak", "Vintage", "Dregs"))),
    C("dust bowl", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(144, 156), metres=("6/8",), busy=0.55, weight=1.0,
      leads=("viola",), strong=("lead guitar", "viola"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "strum"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("train", "swamp stomp"), hall=(1.5, 0.17), lift=0.25, low=True, sounds="jug", form="riff", opening="drums",
      turns=True, grows=True,
      titles=(("Dust-Bowl", "Twister", "Barn-Flattening", "Hail-Struck", "Storm-Cellar", "Windmill"), ("Blow", "Whirl", "Scramble", "Ruin", "Rattle", "Uproot"))),
    C("sewer chase", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(112, 124), metres=("5/4",), busy=0.5, weight=0.8,
      leads=("trumpet",), strong=("lead guitar", "trumpet"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "vibes"), figures=("riff", "low riff"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(2.4, 0.26), lift=0.0, low=True, sounds="noir", form="riff", opening="bass", turns=True,
      grows=True,
      titles=(("Sewer", "Manhole", "Storm-Drain", "Rat-King's", "Under-Street", "Sluice-Gate"), ("Chase", "Footsteps", "Flashlight", "Dead-End", "Drip", "Ladder"))),
    C("prospectors camp", ("desert", "highland", "infernal", "frozen"), role="camp", style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 94), metres=("3/4",), busy=0.4,
      weight=0.6, leads=("trombone",), strong=("trombone", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"), figures=("strum", "arp"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("brushes", "shuffle"), hall=(1.8, 0.2), lift=0.0, low=True, sounds="grit", form="burn", grows=True,
      titles=(("Prospector's", "Fool's-Gold", "Pan-Handler's", "Claim-Jumper", "Mule-Team", "Played-Out"), ("Camp", "Sluice", "Stake", "Fever", "Nugget", "Bust"))),
    C("revival tent", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), metres=("6/8",), busy=0.5, weight=0.65,
      leads=("tenor sax",), strong=("tenor sax", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "guitar"), figures=("riff", "strum"),
      basses=("fretless",), kit="room", drums=(), grooves=("shuffle", "brushes"), hall=(1.3, 0.14), lift=0.0, low=True, sounds="hammond", form="jam", turns=True, grows=True,
      titles=(("Revival-Tent", "Snake-Handler's", "Tithe-Plate", "Testifying", "Brimstone", "Wading-River"), ("Shout", "Altar-Call", "Moan", "Witness", "Amen", "Healing"))),
    C("runaway wagon", ("highland", "desert"), style="knight", band=True, modes=("minor", "dorian"), bpm=(140, 152), busy=0.55, weight=0.9, leads=("fiddle",),
      strong=("lead guitar", "fiddle"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("riff", "low riff"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("train", "shuffle"), hall=(1.4, 0.15), lift=0.2, low=True, sounds="saloon", form="riff", opening="drums", turns=True,
      grows=True,
      titles=(("Runaway", "Brake-Shoe", "Wagon-Tongue", "Axle-Grease", "Mule-Skinner's", "Splinter"), ("Wagon", "Gradient", "Gallop", "Wheel", "Reins", "Smash"))),
    C("bear pit", ("highland", "frozen", "pastoral"), role="town", style="knight", band=True, modes=("minor", "phrygian"), bpm=(88, 100), metres=("5/4",), busy=0.45, weight=0.95,
      leads=("euphonium",), strong=("lead guitar", "euphonium"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("low riff", "strum"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("swamp stomp", "black toms"), hall=(1.8, 0.2), lift=0.15, low=True,
      sounds="skald", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Bear-Pit", "Chained", "Mead-Drunk", "Axe-Thrower's", "Wager-Ring", "Torn-Pelt"), ("Baiting", "Roar", "Holmgang", "Brawl-Song", "Toss", "Trophy"))),
    C("sleeping giant", ("mystic", "highland"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(72, 82), metres=("3/4",), busy=0.35, weight=0.9, leads=("horns",),
      strong=("lead guitar", "horns"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("single guitar", "muted guitar"), figures=("low riff", "toll"),
      basses=("fretless",), kit="rock", drums=("timpani",), grooves=("half rock", "black toms"), hall=(2.6, 0.28), lift=0.2, low=True, sounds="stoner", form="burn", grows=True,
      titles=(("Sleeping-Giant", "Bedrock", "Moss-Shouldered", "Stone-Eyed", "Buried-Titan", "Slow-Blooded"), ("Breath", "Stir", "Dream", "Turning", "Groan", "Shoulder"))),
    C("powder magazine", KINDS_ALL, role="storm", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(138, 150), metres=("7/8",), busy=0.5, weight=1.0,
      leads=("trombone",), strong=("lead guitar", "trombone"), under=(), pads=("full choir",), pad_ways=("tremolo", "drone"), plucks=("rhythm guitar", "muted guitar"),
      figures=("low riff", "chug"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("black toms", "gallows march"), hall=(1.9, 0.21), lift=0.25, low=True,
      sounds="drumline", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Powder-Magazine", "Fuse-Lit", "Keg-Rolling", "Grenadier's", "Spark-Struck", "Casemate"), ("Blast", "Alarm", "Rush", "Fallout", "Drill", "Countdown"))),
    # ...and Warcraft's.
    C("waterless march", ("desert",), modes=("phrygian", "minor"), bpm=(92, 104), metres=("7/8",), busy=0.45, weight=0.85, leads=("english horn", "cello"),
      strong=("shenai", "viola"), under=("bass clarinet",), pads=("pipe drone", "oohs"), pad_ways=("drone",), plucks=("sitar", "dulcimer"), figures=("pattern", "pulse"),
      basses=("celli", "basses"), kit="hands", drums=("frame drums",), grooves=("caravan", "darbuka"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.15, low=True,
      sounds="caravan", form="verses", grows=True,
      titles=(("Waterless", "Cracked-Lip", "Dry-Well", "Bone-Dry", "Salt-Blind", "Empty-Skin"), ("March", "Horizon", "Ration", "Crossing", "Delirium", "Cairn"))),
    C("fever caravanserai", ("desert", "mystic", "infernal"), role="ember", modes=("phrygian", "dorian"), bpm=(88, 98), metres=("5/4",), busy=0.4, weight=0.55,
      leads=("viola", "bass clarinet"), strong=("english horn", "cello"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("koto", "guitar"),
      figures=("arp", "pattern"), basses=("celli pizz", "acoustic bass"), kit="hands", drums=("frame drums",), grooves=("darbuka", "none"), hall=(1.7, 0.19), dark=True, opens=True,
      lift=0.0, low=True, sounds="caravan", form="burn", grows=True,
      titles=(("Fever", "Quarantine", "Shuttered-Court", "Smoke-Stained", "Moth-Eaten", "Brazier"), ("Caravanserai", "Couch", "Debt", "Whisper", "Bargain", "Curtain"))),
    C("clan feud", ("highland", "pastoral", "frozen"), role="town", modes=("minor", "dorian"), bpm=(108, 120), metres=("6/8",), busy=0.5, weight=0.85, leads=("viola", "accordion"),
      strong=("fiddle", "euphonium"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("mandolin", "twelve string"), figures=("strum", "rock"),
      basses=("acoustic bass", "celli"), kit="folk", drums=("great drum",), grooves=("claps", "hunt"), hall=(1.7, 0.19), dark=True, opens=True, lift=0.15, low=True,
      sounds="highland", form="verses", grows=True,
      titles=(("Clan-Feud", "Cattle-Thief's", "Burnt-Byre", "Blood-Price", "Boundary-Stone", "Oath-Breaker's"), ("Moot", "Reckoning", "Parley", "Grudge", "Fine", "Summons"))),
    C("peat wake", ("highland", "marsh", "coast"), role="camp", modes=("minor", "dorian"), bpm=(84, 94), metres=("3/4",), busy=0.4, weight=0.55, leads=("cello", "accordion"),
      strong=("viola", "cello"), under=("euphonium",), pads=("pipe drone",), pad_ways=("drone",), plucks=("guitar", "mandolin"), figures=("arp", "rock"),
      basses=("acoustic bass", "celli pizz"), kit="folk", drums=("frame drums",), grooves=("none", "claps"), hall=(1.8, 0.21), dark=True, opens=True, lift=0.0, low=True,
      sounds="highland", form="burn", grows=True,
      titles=(("Peat-Wake", "Turf-Smoke", "Bog-Oak", "Keener's", "Wet-Plaid", "Corbie"), ("Wake", "Lament", "Vigil", "Cup", "Barrow", "Ash"))),
    C("widows parlour", ("regal", "haunted", "pastoral"), role="ember", modes=("minor", "phrygian"), bpm=(92, 102), metres=("3/4",), busy=0.45, weight=0.55,
      leads=("viola", "cello"), strong=("violin", "cello"), under=("bass clarinet",), pads=("strings slow",), pad_ways=("drone", "pad"), plucks=("piano", "harp"),
      figures=("arp", "rock"), basses=("celli pizz", "acoustic bass"), kit="folk", drums=(), grooves=("none", "tick"), hall=(1.5, 0.17), dark=True, opens=True, lift=0.0, low=True,
      sounds="quartet", form="verses", grows=True,
      titles=(("Widow's", "Black-Crepe", "Stopped-Clock", "Unplayed-Piano", "Locket", "Mourning-Card"), ("Parlour", "Waltz", "Portrait", "Visitor", "Inheritance", "Veil"))),
    C("sleepless ward", ("regal", "haunted", "mystic", "pastoral"), role="night", modes=("minor", "phrygian"), bpm=(72, 82), metres=("5/4",), busy=0.35, weight=0.5,
      leads=("clarinet", "cello"), strong=("viola", "violin"), under=("bass clarinet",), pads=("tremolo",), pad_ways=("tremolo", "drone"), plucks=("piano", "celesta"),
      figures=("pattern", "toll"), basses=("celli", "acoustic bass"), kit="folk", drums=(), grooves=("none", "tick"), hall=(2.0, 0.24), dark=True, opens=True, lift=0.0, low=True,
      sounds="quartet", form="burn", grows=True,
      titles=(("Sleepless", "Ether", "White-Sheet", "Night-Nurse's", "Draught", "Candle-Stub"), ("Ward", "Round", "Corridor", "Fever-Chart", "Window", "Hour"))),
    C("war chiefs gate", ("infernal", "desert", "jungle"), role="town", modes=("minor", "phrygian"), bpm=(96, 108), metres=("5/4",), busy=0.5, weight=0.95,
      leads=("horns", "trombone"), strong=("brass", "horns"), under=("tuba", "trombone"), pads=("choir",), pad_ways=("drone",), plucks=("marimba", "pizzicato"),
      figures=("hammer", "pattern"), basses=("basses", "celli"), kit="hands", drums=("taiko",), grooves=("war camp", "bones"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.15,
      low=True, sounds="horde", form="verses", grows=True,
      titles=(("War-Chief's", "Skull-Post", "Iron-Tusk", "Tribute", "Banner-Hung", "Sharpened-Stake"), ("Gate", "Muster", "Boast", "Judgement", "Forge-Song", "Feast"))),
    C("reef gale", ("marsh", "coast", "jungle"), role="storm", modes=("minor", "dorian"), bpm=(132, 144), metres=("7/8",), busy=0.5, weight=0.95, leads=("english horn", "clarinet"),
      strong=("horns", "clarinet"), under=("bassoon", "bass clarinet"), pads=("tremolo", "oohs"), pad_ways=("tremolo", "drone"), plucks=("marimba", "xylophone"),
      figures=("pulse", "gallop"), basses=("basses", "celli"), kit="wood", drums=("timpani",), grooves=("hunt", "claps"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.25, low=True,
      sounds="winds", form="verses", grows=True,
      titles=(("Reef-Gale", "Waterspout", "Palm-Snapping", "Riptide", "Hull-Down", "Spindrift"), ("Break", "Churn", "Squall", "Landfall", "Heave", "Wrack"))),
    C("bell foundry", ("infernal", "highland", "regal"), role="depths", modes=("phrygian", "minor"), bpm=(80, 90), metres=("5/4",), busy=0.4, weight=0.8, leads=("cello", "bass flute"),
      strong=("horns", "cello"), under=("bass clarinet",), pads=("oohs", "choir"), pad_ways=("drone",), plucks=("handbells", "vibes"), figures=("toll", "pattern"),
      basses=("basses slow", "celli"), kit="hands", drums=("timpani",), grooves=("dirge", "none"), hall=(3.0, 0.32), dark=True, opens=True, lift=0.0, low=True, sounds="bronze",
      form="burn", grows=True,
      titles=(("Bell-Foundry", "Crucible", "Clapperless", "Slag-Mould", "Bronze-Skinned", "Cracked-Bell"), ("Pour", "Casting", "Cooling", "Vault", "Tuning", "Flaw"))),
    C("hunters moon", ("pastoral", "highland", "frozen", "coast"), role="night", modes=("minor", "dorian"), bpm=(80, 90), metres=("6/8",), busy=0.4, weight=0.5,
      leads=("viola", "bassoon"), strong=("english horn", "cello"), under=("bassoon",), pads=("pipe drone",), pad_ways=("drone",), plucks=("guitar", "harpsichord"),
      figures=("arp", "pattern"), basses=("celli pizz", "basses pizz"), kit="hands", drums=("frame drums",), grooves=("none", "caravan"), hall=(1.9, 0.22), dark=True, opens=True,
      lift=0.0, low=True, sounds="consort", form="burn", grows=True,
      titles=(("Hunter's-Moon", "Snare-Wire", "Fox-Eyed", "Frost-Bitten", "Owl-Pellet", "Antler"), ("Stalk", "Hide", "Track", "Breath", "Clearing", "Scent"))),
    # --- 2026-11-25, the twelfth round. Knight Rock: of its 82 dark characters 46 play the low riff first, 59 are in minor first, 34 keep time on the brushes or the stomp, and no one had led with a
    # bass clarinet or a steel guitar: the bands with the fewest songs, each a moment it had none for, on the patterns no dark song had (the tavern's, the toms', the anvil's, the desert's, the ride).
    C("stokers mess", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(96, 108), metres=("3/4",), busy=0.5, weight=0.65,
      leads=("bass clarinet",), strong=("bass clarinet", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "upright piano"), figures=("riff", "strum"),
      basses=("fretless",), kit="room", drums=(), grooves=("tavern rock", "shuffle"), hall=(1.2, 0.13), lift=0.0, low=True, sounds="brawl", form="verses", turns=True, grows=True,
      titles=(("Stoker's", "Clinker", "Coal-Trimmer's", "Ash-Pit", "Boiler-Scale", "Black-Gang"), ("Mess", "Ration", "Tot", "Dice", "Watch-Below", "Grog"))),
    C("stilt market", ("jungle", "marsh", "coast"), role="town", style="knight", band=True, modes=("phrygian", "minor"), bpm=(100, 112), metres=("5/4",), busy=0.5, weight=0.85,
      leads=("subtone sax",), strong=("lead guitar", "subtone sax"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("riff", "low riff"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("desert rock", "swamp stomp"), hall=(1.5, 0.16), lift=0.1, low=True, sounds="cellos", form="riff", opening="bass",
      turns=True, grows=True,
      titles=(("Stilt-Market", "Mud-Lark's", "Eel-Skin", "Black-Mangrove", "Rot-Plank", "Tide-Rat"), ("Trade", "Wade", "Poling", "Stall", "Catch", "Toll"))),
    C("lee shore", ("coast", "marsh", "frozen", "highland", "pastoral"), role="storm", serves=(0, 1), style="knight", band=True, modes=("minor", "dorian"), bpm=(150, 164), metres=("3/4",),
      busy=0.55, weight=1.0, leads=("fiddle",), strong=("lead guitar", "fiddle"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"),
      figures=("chug", "low riff"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("rock ride", "train"), hall=(1.5, 0.17), lift=0.25, low=True, sounds="shanty",
      form="riff", opening="drums", turns=True, grows=True,
      titles=(("Lee-Bound", "Dragging-Anchor", "Close-Reefed", "Breaker-Line", "Split-Topsail", "Wreck-Light"), ("Gale", "Broach", "Grounding", "Surge", "Rollers", "Strike"))),
    C("oubliette", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(76, 88), metres=("6/8",), busy=0.4, weight=0.75,
      leads=("bass flute",), strong=("lead guitar", "bass flute"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "muted guitar"), figures=("toll", "arp"),
      basses=("fretless",), kit="room", drums=("timpani",), grooves=("drip", "black toms"), hall=(2.8, 0.3), lift=0.0, low=True, sounds="baroque", form="burn", grows=True,
      titles=(("Oubliette", "Forgotten-Cell", "Trapdoor", "Rust-Shackle", "Scratched-Tally", "Daylight-Starved"), ("Drop", "Count", "Echo", "Rations", "Seep", "Hatch"))),
    C("flagellants row", ("haunted", "infernal", "mystic", "desert"), role="town", style="knight", band=True, modes=("phrygian", "minor"), bpm=(84, 96), metres=("6/8",), busy=0.45,
      weight=0.95, leads=("bassoon",), strong=("lead guitar", "bassoon"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"),
      figures=("hammer", "low riff"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("tom rock", "gallows march"), hall=(2.2, 0.24), lift=0.1, low=True,
      sounds="cathedral", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Flagellant's", "Hair-Shirt", "Knotted-Cord", "Scourge-Knot", "Barefoot", "Ash-Marked"), ("Row", "Procession", "Litany", "Station", "Passing", "Cross"))),
    C("strikers picket", ("regal", "pastoral", "coast", "frozen"), role="camp", style="knight", band=True, modes=("dorian", "minor"), bpm=(88, 98), metres=("7/8",), busy=0.4, weight=0.6,
      leads=("steel guitar",), strong=("steel guitar", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("strum", "arp"),
      basses=("fretless",), kit="room", drums=("frame drums",), grooves=("shuffle", "brushes"), hall=(1.8, 0.2), lift=0.0, low=True, sounds="chop", form="burn", grows=True,
      titles=(("Striker's", "Lock-Out", "Oil-Drum", "Scab-Watch", "Short-Pay", "Works-Gate"), ("Vigil", "Chorus", "Stand", "Shift", "Night", "Ballot"))),
    C("ratcatchers arms", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(66, 76), metres=("6/8",), busy=0.45, weight=0.7,
      leads=("bari sax",), strong=("bari sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("pulse", "riff"),
      basses=("fretless",), kit="room", drums=(), grooves=("half rock", "brushes"), hall=(1.4, 0.15), lift=0.0, low=True, sounds="doom", form="burn", grows=True,
      titles=(("Ratcatcher's", "Terrier", "Poison-Bait", "Tail-Bounty", "Flea-Bitten", "Gutter-Run"), ("Arms", "Pint", "Tally", "Wager", "Toast", "Slate"))),
    C("levee break", ("pastoral", "marsh", "jungle", "coast", "highland"), role="storm", serves=(0, 1), style="knight", band=True, modes=("dorian", "minor"), bpm=(136, 148), metres=("5/4",),
      busy=0.55, weight=1.0, leads=("alto sax",), strong=("lead guitar", "alto sax"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"),
      figures=("riff", "chug"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("train", "rock"), hall=(1.5, 0.17), lift=0.25, low=True, sounds="tweed", form="verses",
      opening="drums", turns=True, grows=True,
      titles=(("Levee-Break", "Sandbag", "High-Water", "Flood-Stage", "Washed-Out", "Mud-Line"), ("Rush", "Crest", "Breach", "Torrent", "Swell", "Run"))),
    C("charcoal burners", ("pastoral", "highland"), style="knight", band=True, modes=("dorian", "minor"), bpm=(118, 130), metres=("7/8",), busy=0.5, weight=0.85, leads=("cello",),
      strong=("lead guitar", "euphonium"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("riff", "low riff"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("rock ride", "shuffle"), hall=(1.5, 0.16), lift=0.15, low=True, sounds="bones", form="jam", opening="bass", turns=True,
      grows=True,
      titles=(("Charcoal-Burner's", "Kiln-Smoke", "Coppice", "Soot-Faced", "Billhook", "Turf-Clamp"), ("Round", "Track", "Clearing", "Haul", "Stack", "Watch"))),
    C("beak doctors", ("regal", "coast", "haunted"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(100, 112), metres=("5/4",), busy=0.5, weight=0.9, leads=("trumpet",),
      strong=("lead guitar", "trumpet"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"), figures=("pulse", "riff"),
      basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("anvil rock", "half rock"), hall=(1.8, 0.2), lift=0.15, low=True, sounds="grit", form="verses", turns=True,
      grows=True,
      titles=(("Beak-Doctor's", "Vinegar-Sponge", "Waxed-Coat", "Red-Cross-Door", "Pomander", "Lancet"), ("Rounds", "Call", "Fumigation", "Tolling", "Bell", "Cart"))),
    # ...and Warcraft's: of its 53 dark characters one was a cave's, three the night's and four a storm's; the six companies with two songs have a third, and four more a fourth. What the writer names is
    # sung by the company's own (company_table): the carnival's euphonium and clarinet, the crypt's bass clarinet over a music box, the iron brass alone, the mead hall's viola over a lyre.
    C("torn canvas", ("pastoral", "haunted", "regal"), role="storm", modes=("minor", "phrygian"), bpm=(150, 164), metres=("3/4",), busy=0.5, weight=0.95, leads=("bassoon", "english horn"),
      strong=("horns", "bassoon"), under=("trombone",), pads=("tremolo", "oohs"), pad_ways=("tremolo", "drone"), plucks=("marimba", "dulcimer"), figures=("oompah", "gallop"),
      basses=("basses", "celli"), kit="wood", drums=("timpani",), grooves=("thunder", "ride"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.25, low=True, sounds="carnival",
      form="verses", grows=True,
      titles=(("Torn-Canvas", "Guy-Rope", "Blown-Lantern", "Ring-Master's", "Sawdust-Whirl", "Collapsed-Tent"), ("Waltz", "Stampede", "Squall", "Panic", "Uproar", "Flight"))),
    C("ossuary stair", ("haunted", "mystic", "marsh", "frozen"), role="depths", modes=("phrygian", "minor"), bpm=(72, 82), metres=("7/8",), busy=0.35, weight=0.75,
      leads=("english horn", "cello"), strong=("horns", "bassoon"), under=("trombone",), pads=("choir", "organ"), pad_ways=("drone",), plucks=("celesta", "harp"), figures=("toll", "arp"),
      basses=("celli", "basses slow"), kit="orchestra", drums=("timpani",), grooves=("drip", "dirge"), hall=(3.2, 0.34), dark=True, opens=True, lift=0.0, low=True, sounds="crypt",
      form="burn", grows=True,
      titles=(("Catacomb-Step", "Skull-Niche", "Femur-Stack", "Jawbone-Row", "Lime-Washed", "Bone-Sorter's"), ("Stair", "Descent", "Count", "Draught", "Lamp", "Landing"))),
    C("sappers trench", ("highland", "infernal", "regal", "frozen"), role="camp", modes=("minor", "dorian"), bpm=(66, 76), metres=("6/8",), busy=0.35, weight=0.55,
      leads=("english horn", "cello"), strong=("viola", "english horn"), under=("bassoon",), pads=("choir",), pad_ways=("drone",), plucks=("dulcimer", "harp"), figures=("arp", "toll"),
      basses=("celli", "basses slow"), kit="march", drums=("great drum",), grooves=("tick", "dirge"), hall=(1.8, 0.2), dark=True, opens=True, lift=0.0, low=True, sounds="iron brass",
      form="burn", grows=True,
      titles=(("Sap-Head", "Gabion", "Mine-Gallery", "Fascine", "Counter-Scarp", "Powder-Monkey's"), ("Trench", "Watch", "Rest", "Brew", "Relief", "Dig"))),
    C("whalers hall", ("coast", "frozen", "highland"), role="ember", modes=("dorian", "minor"), bpm=(88, 98), metres=("6/8",), busy=0.45, weight=0.55, leads=("english horn", "clarinet"),
      strong=("horns", "viola"), under=("bassoon",), pads=("pipe drone",), pad_ways=("drone",), plucks=("guitar", "harp"), figures=("rock", "arp"),
      basses=("celli", "acoustic bass"), kit="folk", drums=("frame drums",), grooves=("claps", "none"), hall=(1.6, 0.18), dark=True, opens=True, lift=0.0, low=True, sounds="mead hall",
      form="verses", grows=True,
      titles=(("Whaler's", "Flensing-Knife", "Try-Pot", "Blubber-Smoke", "Harpoon-Rack", "Pack-Ice"), ("Hall", "Share", "Boast", "Yarn", "Lay", "Dole"))),
    C("night office", ("regal", "haunted", "highland", "frozen", "mystic"), role="night", modes=("phrygian", "minor"), bpm=(66, 76), metres=("3/4",), busy=0.3, weight=0.5,
      leads=("english horn", "cello"), strong=("choir", "cello"), under=("bassoon",), pads=("organ",), pad_ways=("drone",), plucks=("bells", "handbells"), figures=("toll", "arp"),
      basses=("basses slow", "celli"), kit="orchestra", drums=(), grooves=("none", "tick"), hall=(3.0, 0.32), dark=True, opens=True, lift=0.0, low=True, sounds="monastery",
      form="burn", grows=True,
      titles=(("Night-Office", "Matins", "Cold-Stall", "Rush-Light", "Cowled", "Vigil-Lamp"), ("Chant", "Bell", "Hour", "Psalm", "Silence", "Watch"))),
    C("dyers quarter", ("desert", "mystic", "regal", "jungle"), role="town", modes=("phrygian", "dorian"), bpm=(100, 112), metres=("7/8",), busy=0.5, weight=0.75,
      leads=("bass clarinet", "english horn"), strong=("violin", "english horn"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("sitar", "harp"),
      figures=("pattern", "pulse"), basses=("celli", "acoustic bass"), kit="hands", drums=("frame drums",), grooves=("bones", "darbuka"), hall=(1.8, 0.2), dark=True, opens=True, lift=0.1,
      low=True, sounds="silk", form="verses", grows=True,
      titles=(("Dyer's", "Indigo-Vat", "Madder-Root", "Stained-Hand", "Mordant", "Drying-Loft"), ("Quarter", "Steep", "Rinse", "Guild", "Bolt", "Stench"))),
    C("beast pens", ("infernal", "desert", "jungle"), role="depths", modes=("phrygian", "minor"), bpm=(76, 88), busy=0.4, weight=0.85, leads=("cello", "bassoon"),
      strong=("viola", "cello"), under=("bassoon",), pads=("pipe drone",), pad_ways=("drone",), plucks=("dulcimer", "marimba"), figures=("hammer", "pattern"),
      basses=("basses", "celli"), kit="hands", drums=("taiko",), grooves=("war drums", "dirge"), hall=(2.6, 0.28), dark=True, opens=True, lift=0.0, low=True, sounds="horde",
      form="verses", grows=True,
      titles=(("Beast-Pen", "Goad", "Feeding-Chute", "Chain-Ring", "Blood-Sand", "Cage-Row"), ("Growl", "Pacing", "Gate", "Keeper", "Meat", "Straw"))),
    C("moor gale", ("highland", "frozen", "pastoral"), role="storm", modes=("dorian", "minor"), bpm=(144, 158), metres=("6/8",), busy=0.55, weight=0.95, leads=("english horn", "bassoon"),
      strong=("fiddle", "english horn"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("mandolin", "pizzicato"), figures=("gallop", "strum"),
      basses=("celli", "acoustic bass"), kit="folk", drums=("great drum",), grooves=("reel", "thunder"), hall=(1.9, 0.21), dark=True, opens=True, lift=0.25, low=True, sounds="highland",
      form="verses", grows=True,
      titles=(("Moor-Gale", "Heather-Flattening", "Sleet-Driven", "Cairn-Howl", "Peat-Hag", "Burn-in-Spate"), ("Reel", "Drive", "Lash", "Crossing", "Shelter", "Fury"))),
    C("lamplighters round", ("regal", "coast", "pastoral"), modes=("minor", "dorian"), bpm=(96, 108), metres=("7/8",), busy=0.45, weight=0.7, leads=("bassoon", "clarinet"),
      strong=("violin", "clarinet"), under=("cello",), pads=("strings slow",), pad_ways=("drone", "pad"), plucks=("harp", "piano"), figures=("pattern", "pulse"),
      basses=("celli", "acoustic bass"), kit="folk", drums=(), grooves=("tick", "none"), hall=(1.7, 0.19), dark=True, opens=True, lift=0.1, low=True, sounds="quartet", form="verses",
      grows=True,
      titles=(("Lamplighter's", "Wick-Trimmer", "Gas-Jet", "Ladder-Shouldered", "Fog-Lamp", "Last-Lit"), ("Round", "Street", "Dusk", "Corner", "Climb", "Flame"))),
    C("ferrymans landing", ("marsh", "jungle", "coast"), role="town", modes=("minor", "phrygian"), bpm=(88, 100), busy=0.5, weight=0.8, leads=("bassoon", "clarinet"),
      strong=("horns", "bassoon"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("kalimba", "marimba"), figures=("rock", "pattern"),
      basses=("basses", "celli"), kit="wood", drums=("great drum",), grooves=("bog", "claps"), hall=(1.7, 0.19), dark=True, opens=True, lift=0.1, low=True, sounds="winds", form="verses",
      grows=True,
      titles=(("Ferry-Chain", "Tow-Rope", "Mud-Bank", "Coin-on-the-Eye", "Sounding-Pole", "Low-Water"), ("Landing", "Fare", "Bell", "Queue", "Mooring", "Passage"))),
    # --- 2026-11-25, the thirteenth round. Knight Rock: an inn's, a town's and a storm's songs come round most (2.0 to 2.4 times a song), the night has five dark characters and the mystic and haunted walks
    # the fewest songs; of 92 dark characters one each was led by an oboe, a bass clarinet and a steel guitar, two by an accordion, a bassoon and a mandolin, three by a subtone saxophone; eleven bands have four.
    # Ten of those bands, each a moment or a walk it had none for, in a metre it had not, on the grooves the dark songs have least (tavern rock, tom rock, desert rock, the shuffle).
    C("tinkers camp", KINDS_ALL, role="camp", style="knight", band=True, modes=("dorian", "minor"), bpm=(62, 72), metres=("6/8",), busy=0.4, weight=0.6,
      leads=("accordion",), strong=("accordion", "lead guitar"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("strum", "arp"),
      basses=("fretless",), kit="room", drums=(), grooves=("shuffle", "brushes"), hall=(1.6, 0.18), lift=0.0, low=True, sounds="garage", form="burn", grows=True,
      titles=(("Tin-Mender's", "Solder-Smoke", "Patched-Kettle", "Hedge-Camp", "Tin-Snip", "Pedlar's-Pack"), ("Fire", "Mend", "Halt", "Bargain", "Supper", "Embers"))),
    C("customs house", ("coast", "marsh", "jungle", "desert"), role="town", style="knight", band=True, modes=("phrygian", "minor"), bpm=(96, 108), metres=("5/4",), busy=0.5, weight=0.9,
      leads=("bass clarinet",), strong=("lead guitar", "bass clarinet"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"),
      figures=("hammer", "low riff"), basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("tom rock", "gallows march"), hall=(1.8, 0.2), lift=0.1, low=True,
      sounds="hammond", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Customs-House", "Tide-Waiter's", "Bonded-Store", "Excise", "Seized-Cargo", "Tally-Clerk's"), ("Stamp", "Levy", "Queue", "Ledger", "Seal", "Duty"))),
    C("hog market", ("pastoral", "marsh", "jungle", "highland"), role="town", style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), metres=("7/8",), busy=0.5, weight=0.8,
      leads=("mandolin",), strong=("lead guitar", "mandolin"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("strum", "riff"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("tavern rock", "shuffle"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="jug", form="verses", turns=True, grows=True,
      titles=(("Hog-Market", "Stockman's", "Sow-and-Litter", "Sale-Ring", "Mud-to-the-Axle", "Swill-Trough"), ("Morning", "Haggle", "Squeal", "Reel", "Bidding", "Day"))),
    C("blind tiger", KINDS_ALL, role="ember", style="knight", band=True, modes=("minor", "dorian"), bpm=(58, 68), metres=("6/8",), busy=0.45, weight=0.6,
      leads=("alto sax",), strong=("alto sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("riff", "pulse"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "shuffle"), hall=(1.3, 0.14), lift=0.0, low=True, sounds="noir", form="jam", grows=True,
      titles=(("Blind-Pig", "Speakeasy", "Peephole", "Password", "Bathtub-Gin", "Back-Booth"), ("Blues", "Slow-Drag", "Nightcap", "Tab", "Hush", "Last-Set"))),
    C("swampers hour", KINDS_ALL, role="night", style="knight", band=True, modes=("minor", "dorian"), bpm=(60, 70), metres=("5/4",), busy=0.3, weight=0.5,
      leads=("subtone sax",), strong=("subtone sax", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("arp", "pulse"),
      basses=("fretless",), kit="room", drums=(), grooves=("none", "brushes"), hall=(2.0, 0.22), lift=0.0, low=True, sounds="saloon", form="burn", grows=True,
      titles=(("Swamper's", "Chairs-Up", "Sawdust-Swept", "Lamp-Turned-Low", "Empty-Glass", "Locked-Till"), ("Hour", "Tune", "Lullaby", "Quiet", "Reverie", "Watch"))),
    C("rune road", ("mystic", "frozen", "highland"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(108, 120), metres=("3/4",), busy=0.5, weight=0.85, leads=("oboe",),
      strong=("lead guitar", "oboe"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "toll"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("half rock", "black toms"), hall=(1.9, 0.21), lift=0.15, low=True, sounds="skald", form="verses", turns=True,
      grows=True,
      titles=(("Rune-Road", "Standing-Stone", "Carved-Warning", "Seer's-Path", "Raven-Marked", "Barrow-Line"), ("March", "Reading", "Omen", "Crossing", "Verse", "Wandering"))),
    C("sirocco", ("desert", "infernal", "regal", "coast"), role="storm", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(140, 152), metres=("7/8",), busy=0.55,
      weight=1.0, leads=("trumpet",), strong=("lead guitar", "trumpet"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"),
      figures=("chug", "low riff"), basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("desert rock", "train"), hall=(1.5, 0.17), lift=0.25, low=True, sounds="stoner",
      form="riff", opening="drums", turns=True, grows=True,
      titles=(("Sirocco", "Red-Wind", "Grit-Blind", "Dune-Crest", "Scoured", "Tent-Ripping"), ("Charge", "Howl", "Wall", "Scour", "Front", "Rage"))),
    C("crimp house", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(88, 98), metres=("5/4",), busy=0.5, weight=0.7,
      leads=("bassoon",), strong=("bassoon", "lead guitar"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"), figures=("riff", "strum"),
      basses=("fretless",), kit="room", drums=(), grooves=("half rock", "tavern rock"), hall=(1.3, 0.14), lift=0.0, low=True, sounds="shanty", form="verses", turns=True, grows=True,
      titles=(("Crimp-House", "Shanghaied", "Drugged-Ale", "Boarding-Master's", "Advance-Note", "Cellar-Hatch"), ("Round", "Chorus", "Bargain", "Toast", "Stomp", "Night"))),
    C("flooded archive", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("minor", "phrygian"), bpm=(72, 84), metres=("6/8",), busy=0.4, weight=0.85,
      leads=("euphonium",), strong=("lead guitar", "euphonium"), under=(), pads=("choir",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "muted guitar"), figures=("chug", "toll"),
      basses=("picked bass",), kit="rock", drums=("timpani",), grooves=("black toms", "drip"), hall=(2.8, 0.3), lift=0.0, low=True, sounds="cellos", form="riff", turns=True, grows=True,
      titles=(("Flooded-Archive", "Waterlogged", "Ink-Run", "Drowned-Shelf", "Mildew-Bound", "Floating-Page"), ("Depths", "Wade", "Index", "Silence", "Current", "Seep"))),
    C("slow cortege", ("haunted", "regal", "marsh"), style="knight", band=True, modes=("minor", "dorian"), bpm=(84, 96), metres=("5/4",), busy=0.45, weight=0.9, leads=("clarinet",),
      strong=("lead guitar", "clarinet"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"), figures=("low riff", "pulse"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("gallows march", "half rock"), hall=(1.9, 0.21), lift=0.1, low=True, sounds="drumline", form="verses",
      opening="bass", turns=True, grows=True,
      titles=(("Slow-Cortege", "Black-Plume", "Plumed-Horse", "Muffled-Drum", "Crepe-Band", "Pallbearer's"), ("Dirge", "Step", "Procession", "Mile", "Passing", "Return"))),
    # ...and Warcraft's: a town, a camp, an inn and a storm come round most and it has few of the night; nine companies have three dark songs. Each has a fourth (the bronze two), sung by players of its
    # own that had not led for it (company_table): the bronze's bass flute and ocarina, its handbells in a storm; the caravan's shakuhachi; the carnival's violin over a bassoon; the consort's english horn
    # and recorder; the crypt's bass flute; the iron brass's horns over a tuba; the mead hall's bagpipe; the monastery's choir, humming; the silk's erhu.
    C("gong smiths", ("mystic", "jungle", "desert", "infernal"), role="town", modes=("phrygian", "minor"), bpm=(92, 104), metres=("6/8",), busy=0.5, weight=0.75, leads=("clarinet", "oboe"),
      strong=("horns", "cello"), under=("cello",), pads=("oohs",), pad_ways=("drone",), plucks=("marimba", "harp"), figures=("pattern", "hammer"),
      basses=("basses", "celli"), kit="hands", drums=("great drum",), grooves=("anvil", "darbuka"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.1, low=True, sounds="bronze",
      form="verses", grows=True,
      titles=(("Gong-Smith's", "Hammered-Bronze", "Tuning-Mallet", "Bell-Metal", "Quench-Trough", "Sounding-Yard"), ("Street", "Trade", "Strike", "Guild", "Din", "Morning"))),
    C("cold stars", ("desert", "mystic", "jungle"), role="night", modes=("phrygian", "minor"), bpm=(60, 70), metres=("6/8",), busy=0.3, weight=0.5, leads=("recorder", "cello"),
      strong=("recorder", "viola"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("sitar", "harp"), figures=("arp", "toll"),
      basses=("celli", "basses slow"), kit="hands", drums=(), grooves=("none", "darbuka"), hall=(2.6, 0.28), dark=True, opens=True, lift=0.0, low=True, sounds="caravan", form="burn",
      grows=True,
      titles=(("Cold-Star", "Dune-Shadow", "Night-March", "Banked-Coals", "Hobbled-Camel", "Wind-Dropped"), ("Vigil", "Silence", "Crossing", "Hour", "Watch", "Reckoning"))),
    C("winter pier", ("coast", "marsh", "pastoral"), modes=("minor", "dorian"), bpm=(92, 104), metres=("5/4",), busy=0.45, weight=0.75, leads=("violin", "cello"),
      strong=("violin", "english horn"), under=("cello",), pads=("strings slow",), pad_ways=("drone", "pad"), plucks=("harp", "piano"), figures=("oompah", "pattern"),
      basses=("celli", "basses"), kit="wood", drums=(), grooves=("claps", "tick"), hall=(1.8, 0.2), dark=True, opens=True, lift=0.1, low=True, sounds="carnival", form="verses",
      grows=True,
      titles=(("Winter-Pier", "Shuttered-Booth", "Peeling-Paint", "Off-Season", "Tarpaulined", "Gull-Haunted"), ("Promenade", "Walk", "Carousel", "Tide", "Echo", "Boardwalk"))),
    C("counting house", ("regal", "coast", "pastoral"), role="town", modes=("dorian", "minor"), bpm=(96, 108), metres=("7/8",), busy=0.5, weight=0.75, leads=("english horn", "recorder"),
      strong=("horns", "cello"), under=("bassoon",), pads=("pipe drone",), pad_ways=("drone",), plucks=("harpsichord", "harp"), figures=("pattern", "pulse"),
      basses=("celli", "basses pizz"), kit="hands", drums=("frame drums",), grooves=("stately", "bones"), hall=(1.7, 0.19), dark=True, opens=True, lift=0.1, low=True, sounds="consort",
      form="verses", grows=True,
      titles=(("Counting-House", "Tally-Stick", "Clipped-Coin", "Usurer's", "Strongbox", "Ink-Stained"), ("Ledger", "Hour", "Reckoning", "Queue", "Scales", "Interest"))),
    C("barrow frost", ("frozen", "haunted", "mystic"), modes=("phrygian", "minor"), bpm=(84, 96), metres=("5/4",), busy=0.4, weight=0.8, leads=("flute", "cello"),
      strong=("horns", "flute"), under=("bassoon",), pads=("choir", "organ"), pad_ways=("drone",), plucks=("handbells", "bells"), figures=("toll", "pattern"),
      basses=("basses", "celli slow"), kit="orchestra", drums=("timpani",), grooves=("dirge", "tick"), hall=(2.8, 0.3), dark=True, opens=True, lift=0.1, low=True, sounds="crypt",
      form="burn", grows=True,
      titles=(("Barrow-Frost", "Rime-Sealed", "Cairn-Ice", "Hoar-Stone", "Frozen-Offering", "Wight-Cold"), ("Path", "Crossing", "Breath", "Round", "Silence", "Mile"))),
    C("garrison mess", ("highland", "regal", "infernal", "frozen"), role="ember", modes=("dorian", "minor"), bpm=(92, 104), metres=("3/4",), busy=0.45, weight=0.6,
      leads=("clarinet", "bassoon"), strong=("horns", "clarinet"), under=("cello",), pads=("strings slow",), pad_ways=("drone",), plucks=("harp", "pizzicato"), figures=("oompah", "arp"),
      basses=("celli", "basses slow"), kit="march", drums=(), grooves=("waltz", "claps"), hall=(1.5, 0.17), dark=True, opens=True, lift=0.0, low=True, sounds="iron brass", form="verses",
      grows=True,
      titles=(("Garrison-Mess", "Off-Duty", "Tin-Plate", "Small-Beer", "Barrack-Room", "Pay-Parade"), ("Song", "Toast", "Round", "Boast", "Supper", "Chorus"))),
    C("white squall", ("frozen", "coast", "highland"), role="storm", modes=("minor", "dorian"), bpm=(146, 160), metres=("5/4",), busy=0.55, weight=0.95, leads=("bagpipe", "bassoon"),
      strong=("horns", "bagpipe"), under=("cello",), pads=("tremolo", "choir"), pad_ways=("tremolo", "drone"), plucks=("mandolin", "harp"), figures=("gallop", "rock"),
      basses=("basses", "celli"), kit="folk", drums=("great drum",), grooves=("thunder", "hunt"), hall=(1.9, 0.21), dark=True, opens=True, lift=0.25, low=True, sounds="mead hall",
      form="verses", grows=True,
      titles=(("White-Squall", "Ice-Rimed", "Sleet-Whipped", "Frozen-Spray", "Hail-on-the-Thatch", "Longship-Lashed"), ("Fury", "Blast", "Onset", "Battering", "Howl", "Night"))),
    C("pilgrims shelter", ("highland", "frozen", "mystic", "haunted"), role="camp", modes=("dorian", "minor"), bpm=(60, 70), metres=("6/8",), busy=0.3, weight=0.5,
      leads=("viola", "flute"), strong=("choir", "cello"), under=("bassoon",), pads=("organ",), pad_ways=("drone",), plucks=("harp", "handbells"), figures=("arp", "toll"),
      basses=("basses slow", "celli"), kit="orchestra", drums=(), grooves=("none", "tick"), hall=(2.6, 0.28), dark=True, opens=True, lift=0.0, low=True, sounds="monastery", form="burn",
      grows=True,
      titles=(("Palmer's", "Hospice", "Staff-and-Scrip", "Blistered", "Shared-Loaf", "Pass-Shelter"), ("Rest", "Fire", "Evensong", "Hymn", "Night", "Thanks"))),
    C("lantern teahouse", ("mystic", "regal", "jungle", "haunted"), role="ember", modes=("dorian", "phrygian"), bpm=(76, 88), metres=("5/4",), busy=0.4, weight=0.55,
      leads=("violin", "clarinet"), strong=("violin", "english horn"), under=("cello",), pads=("strings slow",), pad_ways=("drone",), plucks=("sitar", "koto"), figures=("arp", "pattern"),
      basses=("celli", "acoustic bass"), kit="hands", drums=("frame drums",), grooves=("bones", "none"), hall=(1.6, 0.18), dark=True, opens=True, lift=0.0, low=True, sounds="silk",
      form="verses", grows=True,
      titles=(("Lantern-Teahouse", "Steeped-Leaf", "Paper-Screen", "Low-Table", "Rain-on-Tile", "Clay-Cup"), ("Hour", "Verse", "Pouring", "Gossip", "Quiet", "Evening"))),
    C("monsoon gongs", ("jungle", "mystic", "desert"), role="storm", modes=("phrygian", "minor"), bpm=(140, 152), metres=("7/8",), busy=0.55, weight=0.95, leads=("horns", "cello"),
      strong=("horns", "viola"), under=("cello",), pads=("tremolo",), pad_ways=("tremolo", "drone"), plucks=("marimba", "vibes"), figures=("gallop", "pattern"),
      basses=("basses", "celli"), kit="hands", drums=("taiko",), grooves=("thunder", "war camp"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.25, low=True, sounds="bronze",
      form="verses", grows=True,
      titles=(("Cloud-Wall", "Rain-Gong", "Burst-Cloud", "Flooded-Terrace", "Leaf-Lashing", "Thunder-Bronze"), ("Onset", "Deluge", "Tumult", "Torrent", "Charge", "Hour"))),
    # --- 2026-11-26, the fourteenth round. Knight Rock: an inn's, a town's, a storm's and a cave's songs come round most (2.0 to 2.3 times a song), then the pastoral, the regal, the coast's, the highland
    # and the desert walks and a camp's. Ten bands, none with more than five dark songs (a band has six at the most: the desk's test), seven of them the thirteenth round's unused, each a moment or a walk
    # it had none for, in a metre it had not. Of 102 dark characters none was led by a recorder, a flute, a shenai, an ocarina, a soprano saxophone, a violin, a growling saxophone, a bagpipe or a
    # shakuhachi, and one by a steel guitar: these ten are.
    C("sextons snug", KINDS_ALL, role="ember", style="knight", band=True, modes=("dorian", "minor"), bpm=(84, 94), metres=("7/8",), busy=0.45, weight=0.65,
      leads=("recorder",), strong=("recorder", "lead guitar"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("pulse", "riff"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "tavern rock"), hall=(1.5, 0.17), lift=0.0, low=True, sounds="cathedral", form="verses", turns=True, grows=True,
      titles=(("Verger's", "Vestry-Door", "Bell-Ringers'", "Pew-Rent", "Snuffer's", "Alms-Box"), ("Snug", "Pint", "Round", "Nightcap", "Supper", "Gossip"))),
    C("pawnbrokers row", ("regal", "coast", "infernal", "desert"), role="town", style="knight", band=True, modes=("dorian", "minor"), bpm=(96, 108), metres=("6/8",), busy=0.5, weight=0.85,
      leads=("flute",), strong=("lead guitar", "flute"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"), figures=("hammer", "riff"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("tavern rock", "rock"), hall=(1.4, 0.15), lift=0.1, low=True, sounds="chop", form="verses", opening="drums", turns=True, grows=True,
      titles=(("Uncle's", "Three-Balls", "Unredeemed", "Pledge-Ticket", "Hock-Shop", "Fence's"), ("Row", "Bargain", "Window", "Counter", "Trade", "Morning"))),
    C("cloudburst riot", ("jungle", "desert", "marsh", "coast"), role="storm", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(138, 150), metres=("5/4",), busy=0.55,
      weight=1.0, leads=("shenai",), strong=("lead guitar", "shenai"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"),
      figures=("chug", "low riff"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("train", "rock ride"), hall=(1.5, 0.17), lift=0.25, low=True, sounds="brawl",
      form="verses", opening="drums", turns=True, grows=True,
      titles=(("Cloudburst", "Gutter-Flood", "Tin-Roof-Drumming", "Awning-Torn", "Spout-Roar", "Soaked-Banner"), ("Riot", "Rush", "Surge", "Scatter", "Brawl", "Hour"))),
    C("sump gallery", KINDS_ALL, role="depths", serves=(0, 1), style="knight", band=True, modes=("phrygian", "minor"), bpm=(76, 88), metres=("7/8",), busy=0.4, weight=0.8,
      leads=("ocarina",), strong=("lead guitar", "ocarina"), under=(), pads=("oohs",), pad_ways=("drone", "pad"), plucks=("rhythm guitar", "muted guitar"), figures=("chug", "toll"),
      basses=("fretless",), kit="room", drums=("timpani",), grooves=("drip", "black toms"), hall=(2.8, 0.3), lift=0.0, low=True, sounds="grit", form="riff", turns=True, grows=True,
      titles=(("Sump-Gallery", "Seep-Water", "Winze", "Flooded-Level", "Tallow-Dip", "Dripping-Stope"), ("Descent", "Echo", "Wade", "Shift", "Dark", "Crawl"))),
    C("scarecrow lane", ("pastoral", "marsh", "highland"), style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), metres=("3/4",), busy=0.5, weight=0.85,
      leads=("steel guitar",), strong=("lead guitar", "steel guitar"), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("riff", "strum"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("rock", "tavern rock"), hall=(1.5, 0.17), lift=0.1, low=True, sounds="tweed", form="jam", turns=True, grows=True,
      titles=(("Scarecrow", "Stubble-Row", "Rook-Black", "Lapwing", "Hedge-Gap", "Turnip-Lantern"), ("Lane", "Waltz", "Furlong", "Mile", "Dusk", "Trudge"))),
    C("wreckers cove", ("coast", "marsh", "jungle", "frozen"), role="camp", style="knight", band=True, modes=("minor", "dorian"), bpm=(64, 74), metres=("7/8",), busy=0.4, weight=0.55,
      leads=("soprano sax",), strong=("lead guitar", "soprano sax"), under=(), pads=("oohs",), pad_ways=("drone",), plucks=("single guitar", "muted guitar"), figures=("arp", "strum"),
      basses=("fretless",), kit="room", drums=(), grooves=("brushes", "none"), hall=(1.8, 0.2), lift=0.0, low=True, sounds="noir", form="burn", turns=True, grows=True,
      titles=(("Wreckers'-Cove", "Lure-Lantern", "Salvage-Fire", "Tide-Line", "Driftwood-Blaze", "Kegs-Ashore"), ("Fire", "Watch", "Share", "Halt", "Night", "Embers"))),
    C("ravens masque", ("regal", "haunted", "mystic"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(96, 108), metres=("5/4",), busy=0.5, weight=0.85,
      leads=("violin",), strong=("lead guitar", "violin"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"), figures=("low riff", "hammer"),
      basses=("picked bass",), kit="room", drums=("timpani",), grooves=("gallows march", "half rock"), hall=(1.9, 0.21), lift=0.1, low=True, sounds="baroque", form="riff", opening="bass",
      turns=True, grows=True,
      titles=(("Ravens'-Masque", "Black-Domino", "Unmasking", "Powdered-Wig", "Poisoned-Cup", "Hired-Blade"), ("Entrance", "Pavane", "Intrigue", "Measure", "Midnight", "Promenade"))),
    C("undertow", ("coast", "marsh", "jungle"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(120, 132), metres=("5/4",), busy=0.55, weight=0.9,
      leads=("growl sax",), strong=("lead guitar", "growl sax"), under=(), pads=("choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "chug"),
      basses=("picked bass",), kit="rock", drums=(), grooves=("rock ride", "train"), hall=(1.6, 0.18), lift=0.15, low=True, sounds="stoner", form="verses", opening="drums", turns=True,
      grows=True,
      titles=(("Backwash", "Cross-Sea", "Black-Breaker", "Shingle-Drag", "Wrack-Line", "Foghorn"), ("Run", "Pull", "Chase", "Shore", "Reckoning", "Swell"))),
    C("gibbet hill", ("highland", "frozen", "haunted"), style="knight", band=True, modes=("dorian", "minor"), bpm=(88, 100), metres=("3/4",), busy=0.45, weight=0.95,
      leads=("bagpipe",), strong=("lead guitar", "bagpipe"), under=(), pads=("pipe drone",), pad_ways=("drone",), plucks=("rhythm guitar", "muted guitar"), figures=("low riff", "toll"),
      basses=("picked bass",), kit="rock", drums=("great drum",), grooves=("tom rock", "gallows march"), hall=(2.0, 0.22), lift=0.1, low=True, sounds="doom", form="verses",
      opening="bass", turns=True, grows=True,
      titles=(("Gibbet-Hill", "Chain-Creak", "Crow-Road", "Hanging-Stone", "Wind-Gnawed", "Cairn-Top"), ("Climb", "Lament", "March", "Piping", "Summons", "Mile"))),
    C("salt pan", ("desert", "infernal", "coast"), style="knight", band=True, modes=("phrygian", "minor"), bpm=(92, 104), metres=("4/4",), busy=0.4, weight=0.85,
      leads=("shakuhachi",), strong=("lead guitar", "shakuhachi"), under=(), pads=("full choir",), pad_ways=("drone",), plucks=("rhythm guitar", "single guitar"), figures=("low riff", "pulse"),
      basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("desert rock", "half rock"), hall=(2.0, 0.22), lift=0.0, low=True, sounds="skald", form="burn", turns=True,
      grows=True,
      titles=(("Salt-Pan", "Heat-Shimmer", "Bleached-Rib", "Cracked-Flat", "Brine-Crust", "Mirage-Line"), ("Crossing", "Trek", "Glare", "Thirst", "Noon", "Haul"))),
    # ...and Warcraft's: a town, a camp and an inn come round most, then the haunted, the marsh, the regal, the mystic, the coast's and the pastoral walks and a storm. Ten of the twelve companies that have
    # four dark songs, each a place it had none for (the mead hall's town is its first inland of the ice), in a metre it had not, sung by a player of its own that had not led for it (company_table):
    # the mead hall's euphonium, the caravan's cello over a shenai, the crypt's ocarina, the carnival's little clarinet, the horde's pan flute, the monastery's full choir, the iron brass's trumpet,
    # the silk's clarinet, the highland's fiddle, the winds' oboe.
    C("sealers town", ("frozen", "highland", "coast"), role="town", modes=("dorian", "minor"), bpm=(96, 108), metres=("7/8",), busy=0.5, weight=0.8, leads=("viola", "bassoon"),
      strong=("horns", "bagpipe"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("harp", "mandolin"), figures=("pattern", "hammer"),
      basses=("basses", "celli"), kit="folk", drums=("great drum",), grooves=("anvil", "bones"), hall=(1.8, 0.2), dark=True, opens=True, lift=0.1, low=True, sounds="mead hall",
      form="verses", grows=True,
      titles=(("Sealer's", "Floe-Locked", "Oil-Cask", "Frozen-Slip", "Flensing-Yard", "Skin-Boat"), ("Harbour", "Morning", "Trade", "Street", "Tally", "Thaw"))),
    C("caravan halt", ("desert", "mystic", "jungle", "infernal"), role="camp", modes=("phrygian", "minor"), bpm=(60, 70), metres=("3/4",), busy=0.3, weight=0.5, leads=("cello", "oboe"),
      strong=("cello", "viola"), under=("bassoon",), pads=("pipe drone",), pad_ways=("drone",), plucks=("sitar", "guitar"), figures=("arp", "pulse"),
      basses=("celli pizz", "basses slow"), kit="hands", drums=(), grooves=("none", "darbuka"), hall=(2.4, 0.26), dark=True, opens=True, lift=0.0, low=True, sounds="caravan", form="burn",
      grows=True,
      titles=(("Caravan-Halt", "Unloaded-Bale", "Hobble-Rope", "Dung-Fire", "Well-Rope", "Tethered-String"), ("Rest", "Fire", "Tale", "Night", "Supper", "Watch"))),
    C("sin eaters supper", ("haunted", "mystic", "marsh", "frozen", "infernal"), role="ember", modes=("minor", "phrygian"), bpm=(84, 96), metres=("3/4",), busy=0.4, weight=0.55,
      leads=("recorder", "cello"), strong=("clarinet", "cello"), under=("bassoon",), pads=("organ",), pad_ways=("drone",), plucks=("celesta", "harp"), figures=("arp", "toll"),
      basses=("celli pizz", "basses slow"), kit="orchestra", drums=(), grooves=("waltz", "tick"), hall=(1.8, 0.2), dark=True, opens=True, lift=0.0, low=True, sounds="crypt",
      form="verses", grows=True,
      titles=(("Sin-Eater's", "Corpse-Bread", "Salt-on-the-Breast", "Wake-House", "Sixpence-Paid", "Passing-Bell"), ("Supper", "Table", "Portion", "Hour", "Grace", "Cup"))),
    C("ghost train", ("haunted", "marsh", "pastoral"), modes=("minor", "phrygian"), bpm=(104, 116), metres=("6/8",), busy=0.5, weight=0.85, leads=("oboe", "trombone"),
      strong=("violin", "clarinet"), under=("cello",), pads=("tremolo", "oohs"), pad_ways=("tremolo", "drone"), plucks=("piano", "harp"), figures=("gallop", "pattern"),
      basses=("basses", "celli"), kit="wood", drums=("timpani",), grooves=("hunt", "claps"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.15, low=True, sounds="carnival",
      form="burn", grows=True,
      titles=(("Ghost-Train", "Dark-Ride", "Painted-Skull", "Cobweb-Car", "Sprung-Coffin", "Rattling-Track"), ("Round", "Circuit", "Tunnel", "Lurch", "Scream", "Ride"))),
    C("bog iron road", ("marsh", "jungle", "infernal"), modes=("phrygian", "minor"), bpm=(84, 96), metres=("6/8",), busy=0.45, weight=0.85, leads=("recorder", "bassoon"),
      strong=("viola", "trombone"), under=("cello",), pads=("choir",), pad_ways=("drone",), plucks=("harp", "marimba"), figures=("pulse", "toll"),
      basses=("basses", "celli"), kit="hands", drums=("taiko",), grooves=("bog", "war drums"), hall=(2.0, 0.22), dark=True, opens=True, lift=0.1, low=True, sounds="horde",
      form="burn", grows=True,
      titles=(("Bog-Iron", "Ore-Sledge", "Tusk-Road", "Sunk-Causeway", "Peat-Black", "Mired-Wheel"), ("Haul", "March", "Road", "Tread", "Drag", "Mile"))),
    C("tocsin", ("highland", "frozen", "regal", "haunted"), role="storm", modes=("minor", "phrygian"), bpm=(138, 150), metres=("4/4",), busy=0.55, weight=1.0, leads=("bassoon", "english horn"),
      strong=("choir", "horns"), under=("cello",), pads=("organ", "tremolo"), pad_ways=("tremolo", "drone"), plucks=("bells", "handbells"), figures=("hammer", "gallop"),
      basses=("basses", "celli"), kit="orchestra", drums=("timpani",), grooves=("thunder", "battle"), hall=(2.6, 0.28), dark=True, opens=True, lift=0.25, low=True, sounds="monastery",
      form="verses", grows=True,
      titles=(("Tocsin", "Storm-Bell", "Rope-Burned", "Lightning-Rod", "Slate-Stripped", "Cloister-Flood"), ("Alarm", "Peal", "Onset", "Night", "Fury", "Hour"))),
    C("conquerors avenue", ("regal", "highland", "infernal"), modes=("phrygian", "minor"), bpm=(100, 112), metres=("7/8",), busy=0.5, weight=0.9, leads=("oboe", "trombone"),
      strong=("violin", "viola"), under=("cello",), pads=("strings slow",), pad_ways=("drone",), plucks=("pizzicato", "harp"), figures=("pattern", "pulse"),
      basses=("basses", "celli"), kit="march", drums=("timpani",), grooves=("march", "stately"), hall=(1.9, 0.21), dark=True, opens=True, lift=0.15, low=True, sounds="iron brass",
      form="verses", grows=True,
      titles=(("Conqueror's", "Triumphal-Arch", "Captured-Standard", "Shackled-Train", "Laurel-and-Ash", "Tribute-Cart"), ("Avenue", "Entry", "Parade", "Procession", "Mile", "Return"))),
    C("water clock", ("mystic", "haunted", "jungle"), modes=("dorian", "phrygian"), bpm=(80, 92), metres=("6/8",), busy=0.4, weight=0.8, leads=("clarinet", "cello"),
      strong=("violin", "english horn"), under=("cello",), pads=("oohs", "strings slow"), pad_ways=("drone", "pad"), plucks=("pizzicato", "harp"), figures=("pulse", "toll"),
      basses=("celli", "acoustic bass"), kit="hands", drums=("frame drums",), grooves=("tick", "dirge"), hall=(2.4, 0.26), dark=True, opens=True, lift=0.1, low=True, sounds="silk",
      form="burn", grows=True,
      titles=(("Water-Clock", "Moon-Bridge", "Jade-Stair", "Incense-Hour", "Drip-Measured", "Sleeve-Hidden"), ("Path", "Crossing", "Hour", "Garden", "Passage", "Verse"))),
    C("kelp burners", ("coast", "frozen", "highland"), modes=("dorian", "minor"), bpm=(88, 100), metres=("5/4",), busy=0.45, weight=0.8, leads=("fiddle", "bassoon"),
      strong=("fiddle", "bassoon"), under=("cello",), pads=("pipe drone",), pad_ways=("drone",), plucks=("pizzicato", "mandolin"), figures=("pattern", "toll"),
      basses=("celli", "acoustic bass"), kit="folk", drums=(), grooves=("dirge", "claps"), hall=(1.9, 0.21), dark=True, opens=True, lift=0.1, low=True, sounds="highland",
      form="verses", grows=True,
      titles=(("Kelp-Burner's", "Selkie-Strand", "Tangle-Smoke", "Grey-Shingle", "Ebb-Marked", "Wrack-Gatherer's"), ("Shore", "Walk", "Lament", "Tide", "Reel", "Mile"))),
    C("hop poles", ("pastoral", "highland", "jungle"), modes=("dorian", "minor"), bpm=(84, 96), metres=("6/8",), busy=0.45, weight=0.75, leads=("oboe", "cello"),
      strong=("oboe", "clarinet"), under=("bassoon",), pads=("oohs", "tremolo"), pad_ways=("drone",), plucks=("kalimba", "marimba"), figures=("toll", "pattern"),
      basses=("basses", "celli"), kit="wood", drums=(), grooves=("bones", "claps"), hall=(1.8, 0.2), dark=True, opens=True, lift=0.1, low=True, sounds="winds",
      form="burn", grows=True,
      titles=(("Hop-Pole", "Blighted-Bine", "Oast-Smoke", "Stilt-Walker's", "Stripped-Row", "Tally-Man's"), ("Lane", "Dusk", "Round", "Walk", "Gleaning", "Evening"))),
    # --- 2026-12-04, the fifteenth round, the house band's own. Knight Rock's pastoral walks, its caves and its coast walks had no dark family of the house
    # band's own with room for another take (tools/next_takes.py, ROOM: its latest take passed by 0.15), and every dark character there with a family still to
    # make is a band's (Sky's word first: "the new bands a lot of time just sound random"), most of them in five, seven, three or six. Three of the house band's
    # own, in four, each led by a voice the dark walks and caves have least and the judges read well (the fiddle: Ashen Row 3.71; the steel guitar: Broken
    # Bottle Round 3.36; the accordion: Moonshine Hollow), on the grooves and figures the dark songs have least (the train, the tavern's, the anvil's; the
    # hammer, the pulse, the toll), at a moderate weight.
    C("rust furrow", ("pastoral", "highland"), style="knight", band=True, modes=("dorian", "minor"), bpm=(104, 116), busy=0.55, weight=0.75,
      leads=("fiddle",), strong=("fiddle", "lead guitar"), under=(), pads=("pipe drone", "rock organ"), pad_ways=("drone",),
      plucks=("twelve string", "rhythm guitar"), figures=("strum", "hammer"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("train", "rock ride"), hall=(1.4, 0.15), lift=0.2, dark=True,
      titles=(("Rust", "Fallow", "Crow-Black", "Blighted", "Ashen", "Rook's"), ("Furrow", "Acre", "Hedgerow", "Tithe", "Field", "Plough"))),
    C("tar harbour", ("coast", "marsh"), style="knight", band=True, modes=("minor", "phrygian"), bpm=(96, 108), busy=0.5, weight=0.75,
      leads=("accordion",), strong=("accordion", "fiddle"), under=(), pads=("rock organ",), pad_ways=("drone", "pad"),
      plucks=("muted guitar", "rhythm guitar"), figures=("riff", "pulse"), basses=("picked bass",), kit="rock", drums=(),
      grooves=("tavern rock", "half rock"), hall=(1.6, 0.18), lift=0.15, dark=True,
      titles=(("Tar", "Black Hull", "Gull-Cry", "Bilge", "Rope-Burn", "Salt-Rot"), ("Harbour", "Quay", "Hawser", "Wharf", "Tide", "Moorings"))),
    C("slag pit", KINDS_ALL, role="depths", style="knight", band=True, modes=("phrygian", "minor"), bpm=(72, 84), busy=0.4, weight=0.75,
      leads=("steel guitar",), strong=("steel guitar",), under=(), pads=("rock organ",), pad_ways=("drone",), plucks=("rhythm guitar",),
      figures=("toll", "chug"), basses=("picked bass",), kit="rock", drums=("taiko",), grooves=("anvil rock", "half rock"),
      hall=(3.2, 0.36), lift=0.0, dark=True,
      titles=(("Slag", "Cinder", "Clinker", "Smelt", "Ore-Black", "Dross"), ("Pit", "Seam", "Shaft", "Gallery", "Deep", "Vein"))),
)

METRES = {"4/4": (4.0, (2.0, 2.0)), "3/4": (3.0, (3.0,)), "6/8": (3.0, (1.5, 1.5)), "5/4": (5.0, (3.0, 2.0)),
          "7/8": (3.5, (1.5, 1.0, 1.0))}
# What a family written again in an even metre (Character.even) is in: five and seven go to four, and every other metre stays as drawn (Warcraft's three and
# its six read level with its four in the liked library: 3.10, 2.91 and 2.92 by SongEval's five).
EVEN_OF = {"5/4": "4/4", "7/8": "4/4"}
# Knight Rock's goes to four whatever it drew. (2026-11-26, the same afternoon, before any was played: the liked library's seven Knight Rock songs in 6/8 read 2.79
# to 2.93 by SongEval's five, every one under the lower quartile a new song is held to (3.08), where its 114 in four read 3.21 in the middle; and of the first
# nineteen new band songs the judges read, the five that passed were in four, the two in six and the three in three were not among them. The band's writing in six
# is not its writing in four yet.)
EVEN_OF_KNIGHT = {**EVEN_OF, "3/4": "4/4", "6/8": "4/4"}

# Changes for eight bars of theme, by mode: four chords are two bars each. The last two bars are
# rewritten as the mode's own way home.
THEMES = {
    "major": ("1 5 6 4", "1 4 5 1", "1 6 4 5", "6 4 1 5", "1 3 4 5", "1 4 6 5", "1 5 4 4 1 5 4 5", "1 1 4 4 6 4 5 5", "1 6 2 5"),
    "lydian": ("1 2 1 5", "1 2 6 5", "1 5 2 1", "1 2 5 1", "1 5 6 2", "1 2 1 6"),
    "mixolydian": ("1 7 4 1", "1 5 4 1", "1 7 1 4", "1 4 7 4", "1 7 4 4 1 7 4 1", "1 4 1 7"),
    "dorian": ("1 4 1 7", "1 3 4 1", "1 7 4 1", "1 4 7 1", "1 3 7 4", "1 7 3 4"),
    "minor": ("1 6 3 7", "1 4 6 5+", "1 7 6 7", "1 3 4 6", "1 5 6 4", "1 6 4 5+", "1 1 6 6 4 4 5+ 5+", "1 7 6 5+",
              "1 4 7 3 6 4 5+ 1"),
    "phrygian": ("1 2 1 7", "1 2 3 2", "1 7 6 2", "1 2 6 2", "1 4 2 1"),
    "phrygian dominant": ("1 2 1 7", "1 4 2 1", "1 2 4 2", "1 7 2 1"),
}
# Changes for a second theme: three chords of two bars each, and then the mode's way home. A
# second theme begins away from home, on the mode's other side (the relative key of a minor
# one, the fourth or the sixth of a major one), and uses only chords that are whole in the mode.
SECONDS = {
    "major": ("4 1 2", "6 4 1", "4 6 2", "6 3 4", "2 6 4", "4 1 6", "3 6 4"),
    "lydian": ("5 6 1", "6 5 1", "6 1 5", "5 1 6", "3 6 5"),
    "mixolydian": ("4 1 5", "5 4 1", "4 6 1", "6 4 1", "2 4 1"),
    "dorian": ("3 7 1", "7 3 1", "3 1 7", "5 3 7", "7 1 3"),
    "minor": ("3 7 6", "6 3 7", "6 7 1", "3 6 4", "4 7 3", "7 3 6"),
    "phrygian": ("6 7 1", "3 6 7", "6 3 4", "4 3 6", "7 6 3"),
    "phrygian dominant": ("4 7 1", "7 4 1", "4 1 7", "7 1 4"),
}
RISES = {
    "major": ("4 5 4 5", "6 4 2 5", "4 4 5 5", "2 3 4 5"), "lydian": ("2 2 5 5", "6 2 5 5", "6 5 2 5"),
    "mixolydian": ("4 4 7 7", "5 4 7 7", "4 7 4 7"), "dorian": ("3 4 3 7", "4 4 7 7", "3 4 7 7"),
    "minor": ("6 7 6 5+", "4 4 5+ 5+", "6 6 7 5+", "4 6 7 5+"), "phrygian": ("2 3 2 2", "6 7 2 2", "4 3 2 2"),
    "phrygian dominant": ("4 2 4 2", "7 2 2 2", "4 4 2 2"),
}
HOME = {"major": ("5", "1"), "lydian": ("2", "1"), "mixolydian": ("7", "1"), "dorian": ("4", "1"), "minor": ("5+", "1"),
        "phrygian": ("2", "1"), "phrygian dominant": ("2", "1")}
COLOUR = {"major": "4", "lydian": "2", "mixolydian": "7", "dorian": "4", "minor": "6", "phrygian": "2", "phrygian dominant": "2"}


# ---------------------------------------------------------------------------------------------
# The long story: nine parts in two waves
# ---------------------------------------------------------------------------------------------
# The parts of the story, in order, and the word the player knows each by. The player has five
# words; a long story uses three of them more than once.
PARTS = ("open", "first", "second", "build", "arrival", "valley", "climb", "summit", "close")
WORD = {"open": "open", "first": "theme", "second": "theme", "build": "rise", "arrival": "moment", "valley": "theme",
        "climb": "rise", "summit": "moment", "close": "close"}
THEMATIC = ("first", "second", "arrival", "valley", "summit")      # the parts in which a theme is sung whole
# The styles whose open walks the first theme's changes, slowly, from a bar or two on its key chord to the chord before home;
# the others hold the key chord and stir every fourth bar of the second half (2026-11-20, the judges: Warcraft's opens the
# weakest of its nine parts on TuneJury and on enjoyment, -38 to -40 dB, its pads "one colour" 16 to 18 bars on the meter).
# Tried on five Warcraft takes and left off (2026-11-20, the judges, the open before and after, TuneJury with the brief / with
# none / Audiobox's enjoyment): Heather Fling +0.21 / -0.02 / +0.14, Old Corpse Road +0.06 / +0.22 / +0.93, Fair Wind Shanty
# +0.11 / -0.26 / +0.01, Crooked Round -0.08 / -0.13 / -0.97 (its 32 bars eight a chord, i VII VI V); on average a little up on
# the brief, a little down with none, enjoyment level. The meter heard the pads move. Kept for the ear to decide.
OPEN_WALKS: tuple[str, ...] = ()
FIGHTS = ("battle", "boss", "storm", "battleground")
DANCE_GROOVES = ("jig", "reel", "waltz", "courtly")      # the grooves of dances: no war drums under them
VALLEY_PAD = 0.55      # how far the pad's swell goes under in the valley, where the tune is a single soft player
# (2026-11-20, the study: Midnight Mass II's valley at -29, its church organ 13 dB over the guitar's soft tune; Thunder Lizard
# Stomp II's rock organ 3 to 10 dB over, Throne Parade IV's organ and choir 5 to 9. A held pad written pp, the floor of the
# marks, still stood over a single plucked tune, and a pad's notes at 0.6 put the church organ on its loud stops, which split
# at 0.62.) In a band's valley a pad's swell goes further under (VALLEY_PAD_SOFT), so that MuseScore plays it ppp (muse.MARKS),
# and its notes are struck softer, the organ on its soft stops. The judges: the three Knight takes' valleys up on TuneJury and on
# Audiobox's enjoyment (Midnight Mass II's 0.27 to 1.01, enjoyment 7.08 to 7.54; Throne Parade IV's 0.33 to 0.48, 6.88 to 7.32;
# Thunder Lizard Stomp II's level); Warcraft's Bone Rite I's TuneJury up there (0.19 to 0.54) but its enjoyment down a whole
# point (5.58 to 4.57): an orchestra's valley, whose tune is a single soft player too, keeps its pad as it was.
VALLEY_SOFT = True
VALLEY_PAD_SOFT = 0.35
# The reeds: held alone under a soft tune they whine, and MuseScore's english horn hardly follows its dynamics there (2026-11-18:
# King's Oath's valley drone stood 12.7 dB over the clean guitar's tune at pianissimo as at piano). In the valley the drone goes to
# the other pad, an organ's or the strings', which go down 20 dB there as written.
REEDS = ("pipe drone", "bagpipe", "accordion", "harmonica")
# How long a player of each holds one note before a breath (an accordion's bellows turning), in seconds: a held note
# longer is played as breaths of whole bars (`Take.breathe`). A bagpipe's bag holds its drone on; the organ, the strings
# and the choir's voices take turns, and are not here.
BREATH = {"harmonica": 5.0, "pipe drone": 6.0, "accordion": 9.0}
DELICATE = ("sparkle", "tick", "rain", "drip", "bog", "brushes", "none")      # grooves too fine for war drums under them
LONG = 480.0                   # seconds: about how long a track is
# A band's guitars' effect marks (Take.effects) and an orchestra's (Take._orchestra_marks): new sounds, heard as demos
# before they were used (var/listen/now.html), then "k keep going" (2026-11-18, 14:25).
BAND_PEDALS = True
SOLOS = True             # a band's lead guitar takes a solo at the summit (guitar_solo); False takes it away
# (2026-11-19, 13:15: "most songs should have solos", "and they should be original each time", "i think you need the solos to
# do some flange shit like move a little".)
MOST_SOLOS = True        # whoever leads the band's summit takes the solo, and a summit of a theme and a half has one; False: the
                         # lead guitar alone, where the theme comes round twice
ORIGINAL_SOLOS = True    # each solo draws its own form, its own way through each figure and from ten figures; False: those of 12:05
SOLO_FLANGER = True      # a flanger sweeps slowly under the solo, a little (Take._solo_marks); False: the echo alone
# (2026-11-19, 16:15, the boredom meter on the day's new heavy takes: the rhythm guitar one colour 34 to 50 bars from the
# summit through the close in three of four, the riff played on under the solo as everywhere else.)
SOLO_COMP = True         # under a solo the rhythm guitar comps: the chord on the bar's first beat, muted eighths after, no fills
TURNS_TO_HAT = True      # a band's groove on the ride turns to the hat for its second sixteen bars (Take.cymbal); False: it stays
# Who may take a band's solo, and whether they can sound two notes at once (double stops, octaves, a held note doubled):
SOLOISTS = {"lead guitar": True, "fiddle": True, "mandolin": True, "harmonica": False, "whistle": False}
# ...and in a song sung low (Character.low) whoever else leads its summit ("most songs should have solos"; 2026-11-23, night: of the third and the fourth
# rounds' songs, led by what no band song led with, three in ten had none): two notes at once from the strings, the accordion and the steel
# guitar, one from the winds.
SOLOISTS_LOW = {**SOLOISTS, "viola": True, "cello": True, "accordion": True, "steel guitar": True, "clarinet": False, "trombone": False, "horns": False,
                "soprano sax": False, "alto sax": False, "tenor sax": False, "bari sax": False, "trumpet": False,
                # (2026-11-26, the fourteenth round, led by what no dark band song had been led by: six of its ten first takes had no solo, whoever leads the summit not being one who may take it.)
                "flute": False, "recorder": False, "ocarina": False, "shenai": False, "violin": True, "growl sax": False, "bagpipe": False, "shakuhachi": False}
# (2026-11-21, evening: "You gotta work on your fucking harmonica. Look up John Popper".) A harmonica's solo is a harp player's:
# single notes, as John Popper plays them (it had taken the guitar's double stops: Campfire Ballad's solo two notes a third
# apart on every eighth), its trill the warble between two holes a third apart, and its quick figures flurries of
# thirty-seconds where the song is slow (at most 110 to the minute), the way his runs pour out. False: the guitar's figures.
HARP_FLURRIES = True
# (The same night.) A blues harp is bent: a draw note pulled flat with the throat and let go up onto its pitch, the blue notes of
# the blues (the minor third let go to the major, the flat fifth to the fifth, the flat seventh a whole tone up to the key
# note), and a long note that ends a sentence falling away. The harmonica's solo is bent so (`harp_bends`, its "bend" marks):
# half of its sung notes (an eighth or longer, not the flurries) on the key note, the third or the fifth taken from under
# and let go over 90 ms, and a third of the notes of a beat and a half or more that end a sentence falling a half tone over
# their last eighth. False: the solo played straight, as the guitar's.
HARP_BENDS = True
# (2026-11-19, the study: Lazy River Swing V's fiddle solo sat F5 to C7, Sea Raiders V's C5 to Bb6: a solo climbs an octave and a
# note over where the tune begins, and a fiddle's tune begins high; its reach was the fiddle's whole written range.) The highest
# note a solo sings on, where the written range runs far above it: a fiddle's E6, a mandolin's D6. The lead guitar's D6 and the
# harmonica's C6 are their written tops already. Empty: the written range, as before. (2026-11-21, the study: the whistle's
# solos sang up to its very top, all in its shrill second octave: Silver Glade II A5 to D7, Dreaming Ballad II C#6 to C#7,
# Sunny Wheels I and III E5 to C#7, eight takes.) A whistle's A6: a player keeps the top of a whistle for a note or two.
SOLO_TOP = {"fiddle": 88, "mandolin": 86, "whistle": 93, "viola": 81, "cello": 71, "accordion": 84, "steel guitar": 79, "clarinet": 82,
            "trombone": 67, "horns": 70, "soprano sax": 84, "alto sax": 78, "tenor sax": 74, "bari sax": 67, "trumpet": 78,
            "flute": 84, "recorder": 86, "ocarina": 86, "shenai": 82, "violin": 88, "growl sax": 64, "shakuhachi": 82}
# The figures a solo's middle is made of, three drawn for each solo: Angus Young's and Chuck Berry's (the repeated note, the
# run in threes or fours, the trill, the double stops, the cascade, the pedal lick), the octaves Wes Montgomery and Hendrix
# play a tune in, a figure echoed a step lower each beat, one note picked in threes against the beat, and notes slid into.
SOLO_FIGURES = ("repeat", "sequence", "trill", "stops", "cascade", "pedal", "octaves", "echo", "stutter", "slide")
RIFFY = ("repeat", "sequence", "trill", "cascade")      # (each solo has one of these at least: a riff of quick notes)
RING_SECOND = True       # a heavy band's second theme rings: its rhythm guitar holds each chord (Take.rhythm); False chugs on
SOLO_LIFT = 5.0          # dB the solo stands over the lead's usual level (Take._solo_marks)
CLIMBS = True            # a heavy band's rise climbs where one chord is held long (Take.rhythm, Take.bass); False plays on as it was
LONG_HOLD = 9            # bars of one chord in a rise that make it a long one
OPENS_OUT = True         # a heavy band's drummer opens the hat for the second theme, as its guitars ring (Take.drums)
DIGS_IN = True           # a heavy band's long moment digs in at its half: the bass's octaves, the crash every other bar
# (2026-11-20, the study: Lightning Runner II's rhythm one colour all 32 bars of its arrival, the drums and the bass digging in
# at its half and the guitars playing on as they were.) Each take its own way, as a rise's (`rise_way`): not every song's turn
# the same ("hearing that same guitar riff climb in too many knight songs", 2026-11-19).
HEAVY_DIG_TURNS = True   # ...and its guitars turn for the first half of the dig-in, each take its own way (Take.dig_way)
# (2026-11-21, the judges on Lightning Runner II, its dig-in ringing: level, TuneJury 0.389 to 0.394, enjoyment 7.08 both; the
# meter's run of the rhythm's colour at the arrival 32 bars to 16, the bass's 8 to 3.) The riff up the neck an octave was
# judged on 20 November and left off: a take drawn to go up plays on as written.
DIG_UP = False           # the dig-in's riff goes up the neck an octave over the muted string; False: such a take plays as written
GEARS = True            # an orchestra's long moment goes up a gear every second phrase (Take.geared); False plays it one way
GEAR_BARS = 8            # the phrase a long moment changes on
# (2026-11-19, the study: Sea Raiders V's mandolin, rhythm guitar and muted guitar played the same 160, 78 and 32 notes in every
# eight bars of its 40-bar arrival, the meter's colour unchanged all 40: a heavy band digs in at its half and an orchestra goes
# up a gear, a light band had nothing.)
LIGHT_GEARS = True       # a light band's long arrival goes up a gear every second phrase: its rhythm an octave up (Take.band_geared)
# (2026-11-20, the study: Anchor Dog V's mandolin, rhythm guitar, muted guitar, kit and bass the same 32 bars through its
# summit's fiddle solo and the twin theme after it; Lazy River Sway I's drums one colour 27 bars of its summit.)
# Tried and left off (2026-11-20, the judges, the summit before and after): Anchor Dog V level (TuneJury -0.06 with the brief,
# +0.06 with none, enjoyment +0.06); Lazy River Sway I down (-0.16, -0.46), and with its octave bass kept (LAST_CHORUS no longer
# making a light band's octaves a walk) still down (-0.11, -0.31): its banjo an octave up or the ride is the rest. The meter heard
# the turn (Anchor Dog V's rhythm one colour 38 bars before, 22 after). The light band's summit is still owed its turn.
LIGHT_SUMMIT_TURNS = False  # after a light band's solo its summit comes back harder: the rhythm up a gear, the ride, the bass moving more
# (2026-11-21, the study: a light band's rhythm one colour 20 to 31 bars through its summit after the solo, Whiskey Groove II
# and IV, Ridge Rover III, Sunny Wheels I; the last chorus played harder judged level and down, above.) A blues or a country
# band's way back from a solo: stop-time, the band striking the chord together on the bar's first beat and laying out while
# the tune carries on alone, three bars, then the drummer's fill in the fourth and the band back in on a crash.
# (Left off, the same evening: the judges on Whiskey Groove's sixteen bars from four before the solo's end, TuneJury with the
# band brief 0.79 to 0.38 and with none 1.48 to -0.93, Audiobox's enjoyment 7.44 to 6.76, SongEval level: three bars of the
# tune alone over the band's stabs heard as a hole, not a breath; Midnight Vigil's level, 0.37 to 0.31, enjoyment 7.39 to
# 7.49. Its way is kept, and held in its test.)
STOP_TIME = False        # after a light band's solo its band plays stop-time for STOP_BARS bars (Take.stop_time)
# (2026-11-26, the third way. Solder-Smoke Embers, a camp's song in six-eight at 65: its summit's guitars the same for all 24 bars, 66 seconds: twenty strummed notes a bar on the muted string and six on
# the open one, under a guitar solo sixteen bars long and after it alike. Under a solo a riff band comps (SOLO_COMP); a band that strums played on at full, and nothing in a light band's summit turned: its
# last chorus played harder was judged down, and stop-time heard as a hole.) A light band's summit turns by taking away: under its solo the strummer comps too, the down-strokes on the bar's strong beats
# and every other note of a broken chord; and in the last bar of each eight, but not the summit's last, the band strikes the chord once and lets it ring. The characters that `grows` (the newer ones): the
# others' takes are written as they were.
LIGHT_TURNS = True
STOP_BARS = 4
# (2026-11-20, the study: Lazy River Sway I's banjo, geared after its solo, back at its own register within twelve bars, and
# from a chord spread over 21 semitones: a geared voicing was led apart from the bars before it, about a centre an octave up,
# and each voice moves to the nearest note of the next chord anywhere within 14 semitones of it, so it walked back down.)
# (Off until it is heard on its own, before and after: every demo of 20 November had it in both halves, and Lazy River Sway's
# banjo strumming at the top of its neck, as this makes it in a geared phrase, may be part of what the judges liked less.)
GEARED_SHAPE = False     # a geared bar plays the bar's own chord shape an octave up; False leads the raised voicing on its own
# (2026-11-19, the judges: Knight's valleys scored TuneJury 0.36 with no brief, against 0.9 for its first theme and arrival,
# and Audiobox's enjoyment its lowest there, 6.34: a walking band's drummer stopped for the whole valley, under a single
# player, a pad and held roots.)
VALLEY_KEEPS_TIME = True  # a band's walking valley keeps time softly: the hat on the beat, the bass drum on the bar, the side stick
# A drum pattern one step busier, for a long moment's geared phrases.
BUSIER_STROKES = {"down": "groups", "groups": "pulses", "back": "pulses", "mid": "groups", "offs": "ands", "pulses": "halves",
                  "last": "back", "three": "pulses"}
CYMBALS = ("crash", "crash2", "ting")
OWN_LICKS = True         # each band take answers its riff with fills of its own (Take.fills); False: the one run and walk-up of 11-17
ANGUS = True             # the solo's middle riffs the way Angus Young plays them (guitar_solo); False: the sung solo of 11-18 alone
# (2026-11-19, 23:00: "gimme a better angus", "lets go".) The solo riffs more and longer, as Angus does: its figures only his
# own (the repeated note, the trill, the pedal lick, the cascade, the run in threes, Chuck Berry's double stops; no octaves,
# echo, stutter or slide), four of a sixteen-bar solo's eight sentences, and each riff carried through its second bar a note
# higher, the lick and the lick again before it lands, where it had played one bar and held the second. The tune's call,
# the run, the peak and the way home are still sung. False: the solos of 14:03.
ANGUS_MORE = True
ANGUS_FIGURES = ("repeat", "trill", "pedal", "cascade", "sequence", "stops")
# (2026-11-20, the study: Sand Fever I's solo sat G3 to C5, its peak C5 where it could have been C6. The peak is a note of the
# chord under it, and it was looked for only in the octave under the solo's top: over Sand Fever's flat-two chord the one note
# of the five in that octave was six steps under the top, and everything before the peak is kept under it. 32 of 165 band
# solos peaked lower than they could.)
SOLO_PEAK_NEAR_TOP = True  # the peak is the chord's note nearest the top, up to two steps over it where the guitar reaches
RIFF_MOVES = True        # a band take's riff moves inside the bar, its own way (Take.riff_move); False: one chord struck in rhythm
LEAD_ANSWERS = True      # a band's lead guitar answers its own long notes with a run into its next (Take.sing); False: it holds them
# (2026-11-19, 13:20, the judges on King's Oath: neither the riff's moves nor the lead's answers had taken SongEval down,
# within its noise either way; the answers sung from the theme scored the same or a little over the scale runs. Kept for
# what they are: the song's own idea in its answers, and no chord struck against the note the lead holds.)
ANSWERS_SING_THE_THEME = True    # the lead's answers are the first theme's opening played quick (Take._answered); False: a scale run
MOVES_LISTEN = True      # a riff's move to another chord waits where the lead holds a note a semitone or a tritone from it (Take._rubs)
# (2026-11-23, night: the riff listened to the lead guitar alone. Of the moved chords in 16 songs led by someone else 24 in 100 sounded an eighth
# note's length or more against a singer's note a semitone away (6 in 100 a beat or more), in the 55 led by the guitar 10 in 100 (2), the second singer's.)
MOVES_LISTEN_ALL = True  # ...and where anyone who sings holds one a semitone from it (Take._tune_rubs)
ROCK_ENDING = True       # a heavy band's close ends as a rock band ends (Take.ending); False: it dies away as an orchestra's does
# (2026-11-22, morning: five heavy songs in one night's studies drove the summit's riff on through the close, the rhythm one
# colour 43 to 56 bars: Sand Fever I, Hammer Thunder I, II, IV and V.) A heavy band's close of sixteen bars or more breaks down
# for the four bars before its last eight: the bass alone with its riff over the drummer keeping time (the bass's break, as
# after the valley), the guitars and the lead resting; then the band crashes back in and drives eight bars into the stop, the
# way a rock band lays out before its last chorus. The judges on two closes: up or level on every score, nothing down
# (2026-11-22, close1). False: the close drives from its first bar to the stop.
HEAVY_CLOSE_BREAK = True
# (2026-11-22, morning: three caves in one night's studies came to their arrival no louder than their rise, or under it:
# Glimmering Veins I, Glimmering Cave II, Icebound Halls; one cave in nine and one night in eight of all those studied. The
# rise's tune was on a high flute, the vibes or the celesta joining it, and at the arrival the flute and its partner stopped,
# the tune going to the slow violins and a glockenspiel, softer players than the rise had grown to.) In the calm roles
# (`calm`) the rise's two singers (its soloist and the partner who joined it) sing on through the arrival's first statement,
# doubling the strongest player in their own registers, as a flute doubles the violins in a tutti. False: the arrival from
# the strong players alone. LEFT OFF (2026-11-22, the demos arrive1 and arrive2 on the three caves, the first rise and the
# arrival's first eight bars): the moment came in over its rise in all three (Glimmering Veins -0.4 to +0.6 dB, Glimmering
# Cave II -0.9 to +1.9, Icebound Halls +0.1 to +1.3), but the judges did not agree: TuneJury with the brief and SongEval
# level, Audiobox's enjoyment up on two (+0.19, +0.09), TuneJury with no brief down on the same two (-0.23, -0.31), where
# the high flute doubling the violins was loudest. A switch for every calm piece, for a flaw in one cave in nine: off.
CALM_ARRIVAL_JOINS = False
BASS_SOLO = True         # a heavy band's bass leads it back in after the valley, alone (Take.bass_break); False: the band climbs together
# The bass's riffs for its break, a bar each over the chord's root in semitones, as (beat, beats, interval) in a bar of four.
BASS_RIFFS = (
    ((0.0, 1.0, 0), (1.0, 0.5, 3), (1.5, 0.5, 5), (2.0, 0.5, 6), (2.5, 0.5, 7), (3.0, 1.0, 10)),               # the blues climb
    ((0.0, 0.5, 0), (0.5, 0.5, 12), (1.0, 0.5, 10), (1.5, 0.5, 7), (2.0, 0.5, 0), (2.5, 0.5, 3), (3.0, 1.0, 5)),   # up the octave and down
    ((0.0, 0.75, 0), (0.75, 0.25, 0), (1.0, 0.5, 3), (1.5, 0.5, 0), (2.0, 0.75, 5), (2.75, 0.25, 5), (3.0, 1.0, 7)),   # the shuffle
    ((0.0, 0.5, 0), (0.5, 0.5, 0), (1.0, 0.5, 7), (1.5, 0.5, 0), (2.0, 0.5, 10), (2.5, 0.5, 0), (3.0, 0.5, 12), (3.5, 0.5, 10)),   # the pedal
)
PENTATONIC = (-12, -9, -7, -5, -2, 0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24)   # the minor pentatonic over the riff's root, in semitones
# A riff band's fills (2026-11-19: "hearing that same guitar riff climb in too many knight songs", "cant you study acdc and do
# different licks"). Every band song had answered its riff with the same two runs: the walk up to the fifth (b3, 4, b5, 5) at
# the end of every fourth bar and the blues run down at the end of every second, about 32 times a song, in every song. From
# the lessons on Malcolm's and Angus's playing: fills in the minor pentatonic with the blues note, the major pentatonic mixed
# in where the key is major; double stops; the minor third hammered to the major; chords struck on the offbeat; space, a
# chord left to ring rather than filled; the flat seventh's chord as a turn back to the root. Semitones over the riff's root.
FILL_RUNS = ((10, 7, 5, 3), (12, 10, 7, 5), (7, 5, 3, 0), (15, 12, 10, 7), (5, 3, 0, -2), (12, 7, 10, 5), (7, 6, 5, 3),
             (10, 7, 6, 5), (7, 10, 7, 5), (12, 10, 12, 7), (3, 0, -2, -5), (5, 7, 10, 12))     # mostly falling into the chord
BRIGHT_RUNS = ((9, 7, 4, 2), (12, 9, 7, 4), (4, 2, 0, -3), (7, 9, 7, 4), (9, 12, 9, 7), (2, 4, 7, 9))   # the major pentatonic
CURLS = ((3, 4, 0), (3, 4, 7), (10, 3, 4, 0))                                    # the minor third hammered to the major
DOUBLE_STOPS = (((7, 12), (5, 10)), ((3, 7), (5, 9)), ((5, 9), (3, 7)), ((10, 15), (7, 12)), ((7, 12), (7, 12)), ((5, 10), (3, 7)))
MAJORISH = ("major", "mixolydian", "lydian")
# The figures that are a band's riff on its wired guitars: the bar's chord struck in a rhythm of its own ("riff"), the same with the
# muted string chugging between its chords ("chug"), and one that moves ("low riff").
RIFFS = ("riff", "chug", "low riff")
# A riff that moves (2026-11-23, night: "make them gritty and darker", "make sure to switch up the instruments from song to song so theres
# variety"; every band song's riff was one of six rhythms of one chord, its root, fifth and octave). Four bars of it for each take and
# theme, drawn (Take._moving_riff): every bar's first half the same, the first and third bars ending one way, the second another, the
# fourth turning round into the next. Beats and lengths, the first half's and the second's; steps of the scale over the chord's root, and
# how likely each is (the second only in a phrygian key, where it is the half step).
RIFF_HEADS = (((0.0, 1.0), (1.0, 0.5), (1.5, 0.5)), ((0.0, 1.5), (1.5, 0.5)), ((0.0, 0.5), (0.5, 1.0), (1.5, 0.5)), ((0.0, 1.0), (1.5, 0.5)),
              ((0.0, 0.5), (0.5, 0.5), (1.0, 0.5), (1.5, 0.5)), ((0.0, 2.0),), ((0.0, 0.5), (1.0, 0.5), (1.5, 0.5)))
RIFF_TAILS = (((2.0, 1.0), (3.0, 0.5), (3.5, 0.5)), ((2.0, 0.5), (2.5, 0.5), (3.0, 1.0)), ((2.0, 1.5), (3.5, 0.5)), ((2.0, 1.0), (3.0, 1.0)),
              ((2.5, 0.5), (3.0, 0.5), (3.5, 0.5)), ((2.0, 0.5), (3.0, 0.5), (3.5, 0.5)), ((2.0, 2.0),))
RIFF_STEPS = {0: 3.0, 2: 2.2, 3: 1.6, 4: 1.2, -1: 1.6, 1: 0.3}
# ...and in the other metres (2026-11-23, night: 95 of 100 of the band's songs were in four): a bar's heads, its tails, and the beat the tails begin on.
_RIFF_SIX = (((0.0, 1.0), (1.0, 0.5)), ((0.0, 0.5), (0.5, 0.5), (1.0, 0.5)), ((0.0, 1.5),), ((0.0, 0.5), (1.0, 0.5)))
RIFF_SHAPES: dict[str, tuple[tuple, tuple, float]] = {
    "4/4": (RIFF_HEADS, RIFF_TAILS, 2.0),
    "3/4": ((((0.0, 1.0), (1.0, 0.5), (1.5, 0.5)), ((0.0, 1.5), (1.5, 0.5)), ((0.0, 0.5), (0.5, 0.5), (1.0, 1.0)), ((0.0, 2.0),), ((0.0, 1.0), (1.0, 1.0))),
            (((2.0, 1.0),), ((2.0, 0.5), (2.5, 0.5)), ((2.5, 0.5),)), 2.0),
    "6/8": (_RIFF_SIX, (((1.5, 1.0), (2.5, 0.5)), ((1.5, 0.5), (2.0, 0.5), (2.5, 0.5)), ((1.5, 1.5),), ((2.0, 0.5), (2.5, 0.5))), 1.5),
    "5/4": ((((0.0, 1.0), (1.0, 0.5), (1.5, 0.5), (2.0, 1.0)), ((0.0, 1.5), (1.5, 0.5), (2.0, 1.0)), ((0.0, 0.5), (0.5, 1.0), (1.5, 0.5), (2.0, 0.5), (2.5, 0.5)),
             ((0.0, 2.0), (2.0, 1.0)), ((0.0, 1.0), (1.5, 0.5), (2.0, 0.5), (2.5, 0.5))),
            (((3.0, 1.0), (4.0, 1.0)), ((3.0, 0.5), (3.5, 0.5), (4.0, 1.0)), ((3.0, 1.0), (4.0, 0.5), (4.5, 0.5)), ((3.0, 2.0),)), 3.0),
    "7/8": (_RIFF_SIX, (((1.5, 1.0), (2.5, 1.0)), ((1.5, 0.5), (2.0, 0.5), (2.5, 1.0)), ((1.5, 1.0), (2.5, 0.5), (3.0, 0.5)), ((1.5, 1.5), (3.0, 0.5))), 1.5),
}


def held_runs(symbols: list[str]) -> list[tuple[int, int]]:
    """For each bar of a part, how far it is into the stretch of bars on one chord, and how long that stretch is."""
    out: list[tuple[int, int]] = []
    start = 0
    for index in range(1, len(symbols) + 1):
        if index == len(symbols) or symbols[index] != symbols[start]:
            out += [(into, index - start) for into in range(index - start)]
            start = index
    return out
VIBE_QUIET = 0.55        # a passage this soft or softer is the quiet one, where a clean guitar's broken chords take the vibe
ORCHESTRA_MARKS = True
STRUCK = ("harp", "celesta", "glockenspiel", "bells", "marimba", "music box", "dulcimer", "xylophone", "handbells", "harpsichord",
          "pizzicato")         # what a plucked or struck line is played on: its phrase's last note can hang in an echo
DISTANT = ("strings", "strings slow", "tremolo", "choir", "oohs")      # the pads that go further off in the valley
SHORTEST, LONGEST = 455.0, 505.0
# How the time is shared out. The summit is the longest part and the opening and the close the
# shortest; a fight hardly opens at all.
SHARES = {"open": 0.085, "first": 0.125, "second": 0.12, "build": 0.10, "arrival": 0.115, "valley": 0.10, "climb": 0.125,
          "summit": 0.135, "close": 0.095}
FIGHT_SHARES = {"open": 0.045, "first": 0.135, "second": 0.13, "build": 0.12, "arrival": 0.135, "valley": 0.10, "climb": 0.135,
                "summit": 0.14, "close": 0.06}
MINUTE = 66.0                  # a part in which a theme is sung is kept under this many seconds where it can be


@dataclass
class Section:
    story: str                     # the player's word for it: open, theme, rise, moment or close
    bars: int
    chords: list[str]              # one for each bar
    level: tuple[float, float]     # how hard it is played at its start and at its end, 0 to 1
    lifted: bool = False           # in the higher key
    part: str = ""                 # which part of the long story it is (PARTS)
    like: str = ""                 # which part's writing the band has there (FORMS); in the story its own
    sings: str = ""                # ...and the lead: a part's, or "again", "call", "solo" or "rest" (FORMS)
    whose: str = ""                # whose changes and whose tune: the "first" theme's or the "second"'s; "" where no theme is sung


# The shapes a song can have (Character.form; 2026-11-23, night: "all the knight rock songs sound like the same song"; counted, every one of 402 told the
# one story in nine parts of the same lengths, 455 to 492 s, as loud in each as the others are). A form gives the nine parts other lengths and
# levels and, to a part, another part's writing: whose the band's is, what the lead does, and which theme is sung. A part not named is written as in the story.
#
#   verses   verse, chorus, verse, chorus, a bridge, the rise, the last chorus: the second theme is the chorus
#   riff     the same, loud from its first bar and short: the riff has the verses, the lead calls and the riff answers; its middle breaks down
#   jam      the head, a solo, the bridge, the head, the breakdown, the rise, the last solo and the head
#   burn     one long rise: each part over the one before it, no valley
@dataclass(frozen=True)
class Form:
    long: float                                            # seconds, about
    shares: dict[str, float]
    levels: dict[str, tuple[float, float, float, float]]   # a part's start and end, and what a heavy band's weight adds to each
    parts: dict[str, tuple[str, str, str]]                 # part: (like, sings, whose)
    breaks: bool = False                                   # its valley breaks down on the bass and the drums, as a fight's does


FORMS: dict[str, Form] = {
    "verses": Form(
        long=372.0,
        shares={"open": 0.065, "first": 0.13, "second": 0.115, "build": 0.13, "arrival": 0.12, "valley": 0.095, "climb": 0.1, "summit": 0.165, "close": 0.08},
        levels={"open": (0.26, 0.4, 0.0, 0.0), "first": (0.42, 0.54, 0.0, 0.0), "second": (0.58, 0.62, 0.2, 0.22), "build": (0.46, 0.58, 0.0, 0.0),
                "arrival": (0.62, 0.66, 0.22, 0.24), "valley": (0.26, 0.22, 0.0, 0.0), "climb": (0.36, 0.56, 0.0, 0.4),
                "summit": (0.7, 0.7, 0.3, 0.3), "close": (0.5, 0.14, 0.0, 0.0)},
        parts={"second": ("arrival", "arrival", "second"), "build": ("first", "again", "first"), "arrival": ("arrival", "arrival", "second"),
               "valley": ("valley", "valley", "first"), "summit": ("summit", "summit", "second")}),
    "riff": Form(
        long=312.0,
        shares={"open": 0.055, "first": 0.13, "second": 0.125, "build": 0.13, "arrival": 0.13, "valley": 0.1, "climb": 0.1, "summit": 0.165, "close": 0.065},
        levels={"open": (0.5, 0.58, 0.0, 0.0), "first": (0.5, 0.58, 0.0, 0.0), "second": (0.62, 0.66, 0.22, 0.24), "build": (0.54, 0.62, 0.0, 0.0),
                "arrival": (0.66, 0.7, 0.24, 0.26), "valley": (0.42, 0.5, 0.0, 0.0), "climb": (0.54, 0.66, 0.0, 0.32),
                "summit": (0.72, 0.72, 0.28, 0.28), "close": (0.7, 0.5, 0.1, 0.1)},
        parts={"open": ("open", "rest", ""), "first": ("first", "call", "first"), "second": ("arrival", "arrival", "second"),
               "build": ("first", "call", "first"), "arrival": ("arrival", "arrival", "second"), "valley": ("valley", "valley", "first"),
               "summit": ("summit", "summit", "second")},
        breaks=True),
    "jam": Form(
        long=432.0,
        shares={"open": 0.06, "first": 0.125, "second": 0.13, "build": 0.12, "arrival": 0.12, "valley": 0.095, "climb": 0.105, "summit": 0.175, "close": 0.07},
        levels={"open": (0.3, 0.42, 0.0, 0.0), "first": (0.46, 0.56, 0.0, 0.0), "second": (0.52, 0.64, 0.0, 0.08), "build": (0.5, 0.6, 0.0, 0.0),
                "arrival": (0.6, 0.64, 0.2, 0.22), "valley": (0.32, 0.28, 0.0, 0.0), "climb": (0.4, 0.58, 0.0, 0.4),
                "summit": (0.7, 0.7, 0.3, 0.3), "close": (0.5, 0.16, 0.0, 0.0)},
        parts={"second": ("first", "solo", "first"), "build": ("second", "second", "second"), "valley": ("valley", "valley", "second")},
        breaks=True),
    "burn": Form(
        long=456.0,
        shares={"open": 0.1, "first": 0.115, "second": 0.115, "build": 0.115, "arrival": 0.12, "valley": 0.115, "climb": 0.12, "summit": 0.16, "close": 0.04},
        levels={"open": (0.16, 0.24, 0.0, 0.0), "first": (0.24, 0.32, 0.0, 0.0), "second": (0.34, 0.44, 0.0, 0.0), "build": (0.44, 0.52, 0.0, 0.0),
                "arrival": (0.5, 0.56, 0.06, 0.08), "valley": (0.56, 0.6, 0.1, 0.14), "climb": (0.58, 0.66, 0.1, 0.3),
                "summit": (0.72, 0.72, 0.28, 0.28), "close": (0.36, 0.1, 0.0, 0.0)},
        parts={"first": ("valley", "valley", "first"), "second": ("first", "first", "first"), "build": ("second", "second", "second"),
               "arrival": ("first", "again", "first"), "valley": ("arrival", "arrival", "second")}),
}
FORM_CALM = 0.76                   # a calm role's levels (the night, the inn, the cave, the camp), of a walk's, as the story's are


def told(form: str, part: str, valley: str) -> tuple[str, str, str]:
    """A part of a song of a form: whose writing the band has there, what the lead does, whose theme it is (`Section`)."""
    if form and part in FORMS[form].parts:
        return FORMS[form].parts[part]
    whose = {"first": "first", "second": "second", "arrival": "first", "valley": valley, "summit": "first"}.get(part, "")
    return part, part, whose


@dataclass
class Family:
    name: str
    title: str
    character: Character
    seed: int
    key: Key
    bpm: float
    metre: str
    lift: int                      # semitones the second wave is lifted by; 0 for none
    sections: list[Section] = field(default_factory=list)
    period: int = 8                # bars in one statement of a theme: eight, or sixteen where eight would be over too soon
    valley: str = "second"         # which theme is sung in the valley: the broader of the two

    @property
    def beats(self) -> float:
        return METRES[self.metre][0]

    @property
    def group(self) -> tuple[float, ...]:
        return METRES[self.metre][1]

    @property
    def bars(self) -> int:
        return sum(section.bars for section in self.sections)

    @property
    def seconds(self) -> float:
        return self.bars * self.beats * 60.0 / self.bpm

    def section(self, part: str) -> Section:
        return next(section for section in self.sections if section.part == part)


def _spread(figures: str, bars: int) -> list[str]:
    """A run of chords laid over so many bars, each for as long as the others."""
    chords = figures.split()
    return [chords[min(index * len(chords) // bars, len(chords) - 1)] for index in range(bars)]


def _lengths(bar_s: float, period: int, fight: bool, form: str = "") -> dict[str, int]:
    """How many bars each part of the story has, for a track of about eight minutes (a form's own length: FORMS). A part in
    which a theme is sung is so many statements of it, with room at the end, if need be, for
    its second half once more; the other parts go in fours (in twos where a bar is long)."""
    shares = FORMS[form].shares if form else FIGHT_SHARES if fight else SHARES
    long = FORMS[form].long if form else LONG
    shortest, longest = SHORTEST * long / LONG, LONGEST * long / LONG
    loose = 2 if bar_s >= 3.0 else 4
    themed = [part for part in PARTS if told(form, part, "first")[0] in THEMATIC]
    grid = {part: period // 2 if part in themed else loose for part in PARTS}
    least = {part: period if part in themed else loose for part in PARTS}
    bars = {}
    for part in PARTS:
        count = max(int(shares[part] * long / bar_s / grid[part] + 0.5) * grid[part], least[part])
        if count * bar_s > MINUTE and count - grid[part] >= least[part]:
            count -= grid[part]
        bars[part] = count
    # Then a step at a time until the whole is the right length: whatever is furthest over its
    # share gives a step up, or whatever is furthest under takes one. A part that a step more
    # would carry past the minute is passed over while there is another, and a fight's opening
    # and close are the last to be made longer.
    for _ in range(60):
        whole = sum(bars.values()) * bar_s
        if shortest <= whole <= longest:
            break
        over = {part: bars[part] * bar_s - shares[part] * long for part in PARTS}
        if whole > longest:
            able = [part for part in PARTS if bars[part] - grid[part] >= least[part]]
            part = max(able, key=lambda each: over[each])
            bars[part] -= grid[part]
        else:
            inner = [part for part in PARTS if not (fight and part in ("open", "close"))]
            able = [part for part in inner if (bars[part] + grid[part]) * bar_s <= MINUTE] \
                or [part for part in inner if (bars[part] + grid[part]) * bar_s <= MINUTE + 4.0] or list(PARTS)
            part = min(able, key=lambda each: over[each])
            bars[part] += grid[part]
    return bars


def calm(role: str, busy: float) -> bool:
    """A role played under a murmur (`_levels`): the night, the inn, the cave and the camp; a rowdy inn excepted."""
    return role in ("night", "ember", "depths", "camp") and not (role == "ember" and busy >= 0.6)


def _levels(role: str, heavy: float, busy: float = 0.5) -> dict[str, tuple[float, float]]:
    """How hard each part of the story is played, from its start to its end. The first arrival
    is clearly under the summit, and the valley between them is the quietest the story gets
    once it has begun. A fight is hard from its first bar, and its valley is only a breath; a
    night piece never gets far above a murmur."""
    if role in FIGHTS:
        return {"open": (0.6, 0.72), "first": (0.7, 0.8), "second": (0.66, 0.78), "build": (0.75, 0.95), "arrival": (0.9, 0.9),
                "valley": (0.58, 0.66), "climb": (0.68, 1.0), "summit": (1.0, 1.0), "close": (0.9, 0.65)}
    # (2026-11-16, night: "rewrite all music to be more dynamic". The quiet parts are quieter and the top is as high: an
    # opening and a valley at pianissimo to piano, the summit at fortissimo, a close that dies away.)
    # (A rowdy tavern is not a quiet room: an inn's music busy 0.6 or more is shaped as walking music is, its opening and
    # its middle present and not whispered; the player turns every inn down 4 dB anyway. Found 2026-11-18: a dwarven
    # drinking hall's demo opened at -38 dB and its middle fell to -41.)
    if calm(role, busy):
        top, under = 0.45 + 0.4 * heavy, 0.4 + 0.26 * heavy
        return {"open": (0.14, 0.26), "first": (0.34, 0.44), "second": (0.3, 0.42), "build": (0.36, 0.38 + 0.2 * heavy),
                "arrival": (under, under), "valley": (0.18, 0.16), "climb": (0.26, 0.42 + 0.3 * heavy), "summit": (top, top),
                "close": (0.36, 0.1)}
    # (Walking music a little harder, its quiet parts less faint and a light piece's top higher, the valley still the
    # quietest and the summit the loudest: "go a little harder this is not world of fairy craft", 2026-11-17. It was top
    # 0.6 + 0.4 heavy, under 0.5 + 0.28 heavy, open 0.14 to 0.3, first 0.38 to 0.55, second 0.34 to 0.52, build 0.42 to
    # 0.45 + 0.4 heavy, valley 0.2 to 0.16, climb 0.28 to 0.5 + 0.45 heavy, close 0.45 to 0.1.)
    top, under = 0.68 + 0.32 * heavy, 0.56 + 0.26 * heavy
    return {"open": (0.18, 0.34), "first": (0.42, 0.6), "second": (0.38, 0.56), "build": (0.46, 0.5 + 0.38 * heavy),
            "arrival": (under, under), "valley": (0.24, 0.2), "climb": (0.32, 0.55 + 0.42 * heavy), "summit": (top, top),
            "close": (0.48, 0.12)}


# Whose instruments a band has (Character.sounds; 2026-11-23, evening: of 402 Knight Rock songs two thirds had the same two distorted guitars, all the
# same bass recording, four in five the same kit, over half the same organ). What the band's writer names is played by what stands beside it: the music
# is the writer's, the sound the set's. The house band's, the sound of every song until now, is "".
BANDS: dict[str, dict[str, str]] = {
    "doom": {"rhythm guitar": "doom guitar", "single guitar": "doom guitar", "muted guitar": "doom muted", "picked bass": "fuzz bass", "fretless": "fuzz bass",
             "lead guitar": "fuzz lead", "kit rock": "kit felt poplar", "kit room": "kit felt poplar", "rock organ": "horns", "clean guitar": "chime guitar"},
    "stoner": {"rhythm guitar": "fuzz guitar", "single guitar": "fuzz guitar", "muted guitar": "fuzz muted", "picked bass": "fuzz bass", "fretless": "fuzz bass",
               "lead guitar": "fuzz lead", "kit rock": "kit sticks birch", "kit room": "kit sticks birch", "rock organ": "choir", "clean guitar": "chime guitar"},
    "tweed": {"rhythm guitar": "crunch guitar", "single guitar": "crunch guitar", "muted guitar": "crunch muted", "picked bass": "round bass",
              "fretless": "round bass", "lead guitar": "sweet lead", "kit rock": "kit sticks maple", "kit room": "kit swept"},
    "chop": {"rhythm guitar": "chop guitar", "single guitar": "chop guitar", "muted guitar": "chop muted", "picked bass": "fuzz bass", "fretless": "fuzz bass",
             "lead guitar": "sweet lead", "kit rock": "kit sticks steel", "kit room": "kit sticks steel", "rock organ": "horns", "clean guitar": "wurly"},
    "shanty": {"rhythm guitar": "crunch guitar", "single guitar": "crunch guitar", "muted guitar": "crunch muted", "picked bass": "stomp tuba", "fretless": "stomp tuba",
               "lead guitar": "sweet lead", "kit rock": "kit sticks mahogany", "kit room": "kit sticks mahogany"},
    "twang": {"rhythm guitar": "twang guitar", "single guitar": "twang guitar", "muted guitar": "crunch muted", "picked bass": "round bass",
              "fretless": "round bass", "lead guitar": "sweet lead", "kit rock": "kit sticks shell", "kit room": "kit swept", "rock organ": "oohs",
              "clean guitar": "twang guitar"},
    "lounge": {"rhythm guitar": "chime guitar", "single guitar": "chime guitar", "muted guitar": "crunch muted", "picked bass": "round bass",
               "fretless": "round bass", "lead guitar": "sweet lead", "kit rock": "kit swept", "kit room": "kit swept", "clean guitar": "rhodes",
               "twelve string": "chime guitar"},
    # (the fifth round's: riffs on two cellos through amplifiers, on a church organ and on a saloon's piano)
    "cellos": {"rhythm guitar": "riff celli", "single guitar": "riff celli", "muted guitar": "muted celli", "picked bass": "fuzz bass", "fretless": "fuzz bass",
               "lead guitar": "fuzz viola", "kit rock": "kit felt thud", "kit room": "kit felt thud", "rock organ": "choir", "clean guitar": "cello"},
    "cathedral": {"rhythm guitar": "organ", "single guitar": "organ", "muted guitar": "celli pizz", "picked bass": "fuzz bass", "fretless": "fuzz bass",
                  "lead guitar": "fuzz lead", "kit rock": "kit felt ziggurat", "kit room": "kit felt ziggurat", "rock organ": "choir", "clean guitar": "harpsichord"},
    "saloon": {"rhythm guitar": "upright piano", "single guitar": "upright piano", "muted guitar": "upright piano", "picked bass": "round bass",
               "fretless": "round bass", "lead guitar": "sweet lead", "kit rock": "kit sticks mystery", "kit room": "kit swept", "rock organ": "oohs",
               "clean guitar": "wurly"},
    # (the sixth round's: riffs on an organ and on an electric piano torn by their amplifiers, on a harpsichord, and on a marimba over mallets)
    "hammond": {"rhythm guitar": "torn organ", "single guitar": "torn organ", "muted guitar": "torn organ", "picked bass": "fuzz bass", "fretless": "fuzz bass",
                "lead guitar": "sweet lead", "kit rock": "kit sticks aluminium", "kit room": "kit sticks aluminium", "rock organ": "choir", "clean guitar": "rhodes"},
    "grit": {"rhythm guitar": "fuzz wurly", "single guitar": "fuzz wurly", "muted guitar": "fuzz wurly", "picked bass": "round bass", "fretless": "round bass",
             "lead guitar": "fuzz lead", "kit rock": "kit sticks ash", "kit room": "kit swept", "rock organ": "oohs", "clean guitar": "wurly"},
    "baroque": {"rhythm guitar": "harpsichord", "single guitar": "harpsichord", "muted guitar": "celli pizz", "picked bass": "round bass", "fretless": "round bass",
                "lead guitar": "fuzz viola", "kit rock": "kit felt flyer", "kit room": "kit swept", "rock organ": "choir", "clean guitar": "harpsichord"},
    "bones": {"rhythm guitar": "marimba", "single guitar": "marimba", "muted guitar": "marimba", "picked bass": "round bass", "fretless": "round bass",
              "lead guitar": "clarinet", "kit rock": "kit felt wrenches", "kit room": "kit felt wrenches", "rock organ": "oohs", "clean guitar": "marimba"},
    # (of the instruments found on 2026-11-24, "find more instruments!": two hollow-bodied guitars, one each side; a bowed harp plucked and torn, over a bowed bass; two
    # growling saxophones over a tuba, no guitar in it)
    "garage": {"rhythm guitar": "hollow guitar", "single guitar": "hollow guitar", "muted guitar": "hollow muted", "picked bass": "growly bass", "fretless": "growly bass",
               "lead guitar": "hollow lead", "kit rock": "kit sticks sapele", "kit room": "kit sticks sapele", "rock organ": "wurly", "clean guitar": "archtop guitar"},
    "skald": {"rhythm guitar": "riff harpa", "single guitar": "riff harpa", "muted guitar": "riff harpa", "picked bass": "torn bass", "fretless": "torn bass",
              "lead guitar": "wired erhu", "kit rock": "kit felt alder", "kit room": "kit felt alder", "rock organ": "full choir", "clean guitar": "lyre"},
    "brawl": {"rhythm guitar": "riff sax", "single guitar": "riff sax", "muted guitar": "riff sax", "picked bass": "war tuba", "fretless": "war tuba",
              "lead guitar": "trumpet", "kit rock": "kit metal", "kit room": "kit metal", "rock organ": "brass", "clean guitar": "saxcordion"},
    # (the eighth round's, with the kits that came that day: an archtop and a baritone saxophone over an upright bass and a jazz drummer; a banjo, a fiddle and a plucked double bass over a kit through a worn
    # microphone; a line of trombones and horns over a tuba and drums that are snares, every one)
    "noir": {"rhythm guitar": "archtop guitar", "single guitar": "archtop guitar", "muted guitar": "celli pizz", "picked bass": "upright bass", "fretless": "upright bass",
             "lead guitar": "bari sax", "kit rock": "kit club", "kit room": "kit club", "rock organ": "oohs", "clean guitar": "bar vibes"},
    "jug": {"rhythm guitar": "guitar banjo", "single guitar": "guitar banjo", "muted guitar": "guitar banjo", "picked bass": "wash bass", "fretless": "wash bass",
            "lead guitar": "fiddle", "kit rock": "kit lofi", "kit room": "kit lofi", "rock organ": "accordion", "clean guitar": "front mandolin"},
    "drumline": {"rhythm guitar": "riff trombones", "single guitar": "riff trombones", "muted guitar": "riff bassoons", "picked bass": "line tuba", "fretless": "line tuba",
                 "lead guitar": "line horns", "kit rock": "kit unruly", "kit room": "kit unruly", "rock organ": "full choir", "clean guitar": "line euphonium"},
}
# What strums and who sings in a band that plays a song written for the house's (a cover, or a fresh family's: `borrowed`). (2026-11-24, the bands' test: the same
# inn's song by all fourteen read the same to a decibel, its riff's attack 3.0 to 3.4 and its tune a third under the riff in every one: what a light song strums is a
# steel guitar, a banjo or a mandolin, and what sings it a fiddle or a harmonica, and no band had either.) By turns, as the writer names them: STRUMMED, SUNG.
STRUMMED = ("steel guitar", "banjo", "mandolin", "twelve string", "guitar")
SUNG = ("fiddle", "harmonica", "whistle", "accordion", "mandolin", "steel guitar", "ocarina")
STRUMS: dict[str, tuple[str, ...]] = {
    "doom": ("chime guitar", "bells"), "stoner": ("chime guitar", "wurly"), "tweed": ("crunch guitar", "wurly"), "chop": ("chop guitar", "wurly"), "shanty": ("accordion", "mandolin"),
    "twang": ("twang guitar", "dulcimer"), "lounge": ("rhodes", "vibes"), "cellos": ("celli pizz", "cello"), "cathedral": ("harp", "handbells"), "saloon": ("upright piano", "dulcimer"),
    "hammond": ("wurly", "rhodes"), "grit": ("fuzz wurly", "wurly"), "baroque": ("harpsichord", "celli pizz"), "bones": ("marimba", "kalimba"),
    "garage": ("archtop guitar", "wurly"), "skald": ("lyre", "koto"), "brawl": ("saxcordion", "vibes"),
    "noir": ("archtop guitar", "bar vibes"), "jug": ("guitar banjo", "front mandolin"), "drumline": ("xylophone", "marimba")}
SINGS: dict[str, tuple[str, ...]] = {
    "doom": ("english horn", "cello"), "stoner": ("bass flute", "trombone"), "tweed": ("alto sax", "viola", "clarinet"), "chop": ("tenor sax", "trombone"), "shanty": ("mandolin", "clarinet", "fiddle"),
    "twang": ("trumpet", "viola", "harmonica"), "lounge": ("bari sax", "bass flute", "tenor sax"), "cellos": ("viola", "cello"), "cathedral": ("horns", "english horn"),
    "saloon": ("clarinet", "tenor sax", "fiddle"), "hammond": ("trombone", "alto sax"), "grit": ("bari sax", "english horn"), "baroque": ("recorder", "viola", "oboe"), "bones": ("clarinet", "bass flute", "ocarina"),
    "garage": ("subtone sax", "harmonica"), "skald": ("erhu", "euphonium"), "brawl": ("torn sax", "trumpet"),
    "noir": ("subtone sax", "english horn"), "jug": ("fiddle", "accordion"), "drumline": ("euphonium", "trumpet")}


def borrowed(fam: "Family") -> bool:
    """Whether a band of other sounds plays a song of a character written for the house's."""
    first = next((each for each in CHARACTERS if each.name == fam.character.name), fam.character)
    return first.band and not first.sounds


# How a line written for one instrument is played by another of another range (`given`, `borrow`). (2026-12-04, the audit: "the new arrangements feel
# random and unmusical". Each note outside the new instrument's range went an octave into it by itself, so the notes beside it in the same phrase
# stayed where they were: a tune written B-flat 5, C6, D6 was played B-flat 5, C6, D5. Counted on take 1 of every second planned family a band or a
# company plays, 471 takes: notes side by side moved by different octaves in three steps in a hundred or more of the tune or of the bass in 101 of
# the companies' 221 takes and 23 of the bands' 250; 102,280 such steps inside a phrase, in 1,192 of the 4,962 voices given to another instrument.)
# A line is moved as a player moves one: whole, by octaves; where it does not fit whole, phrase by phrase; and a phrase is broken only where it is
# wider than the instrument, in as few places as it can be (`fitted`).
PHRASE_REST = 0.9          # beats of silence that end a phrase: a beat's rest, less the few hundredths a player is early or late


def fitted(notes: list["Note"], inst: Instrument, low: bool = False) -> list[int]:
    """Each note's pitch on an instrument of another range than the one the line was written for, the line moved by whole octaves and never a
    note by itself where that can be helped. As written, where every note is in the instrument's range. Else the whole line by the octaves that
    leave the fewest notes outside it (of two that leave as few, the nearer to where it was written, then the one whose middle is nearer the
    instrument's home). A phrase (the notes between rests of PHRASE_REST) that still has a note outside is moved whole by octaves of its own,
    the nearest to the line's that hold it; and a phrase wider than the instrument is broken in as few places as it can be, where the line
    itself leaps, the notes between two breaks together (`_unbroken`).

    A bass line (`low`) is kept as near to where it was written as the instrument lets it: moved whole by the fewest octaves that bring its
    middle into the instrument's reach, and a note still outside taken an octave in by itself, as a bass player takes a root the instrument
    does not have an octave up. (2026-12-04, the merge of the mends. Moved by the octaves that leave the fewest notes outside, the carnival's
    contrabassoon line, written B-flat 0 to A1 and given to the euphonium, went up three octaves whole, to B-flat 3 and over, in the bass's
    channel: every phrase of it touched the low B-flat, so moving phrases whole could not keep it down. Two octaves up, with the B-flat and the
    B an octave over that, it lies from C3. A tune keeps the rule above, which keeps its arc whole.)"""
    pitches = [note.pitch for note in notes]
    if all(inst.low <= pitch <= inst.high for pitch in pitches):
        return pitches
    middle = statistics.median(pitches)
    # (Under the first of these octaves every note is below the instrument, over the last every note above it.)
    octaves = range(-((max(pitches) - inst.low) // 12), (inst.high - min(pitches)) // 12 + 1) or range(1)
    order = sorted(range(len(notes)), key=lambda index: (notes[index].start, pitches[index]))
    phrases, sounds_to = [], None
    for index in order:
        if sounds_to is None or notes[index].start - sounds_to >= PHRASE_REST:
            phrases.append([])
        phrases[-1].append(index)
        sounds_to = max(sounds_to or 0.0, notes[index].start + notes[index].length)

    def placed(line: int) -> list[int]:
        """The line moved by `line` octaves, and each phrase still outside the instrument by octaves of its own."""
        out = [pitch + 12 * line for pitch in pitches]
        for phrase in phrases:
            if all(inst.low <= out[index] <= inst.high for index in phrase):
                continue
            for index, by in zip(phrase, _unbroken([pitches[index] for index in phrase], inst, line)):
                out[index] = pitches[index] + 12 * by
        return out

    if low:
        reach = [by for by in octaves if inst.low <= middle + 12 * by <= inst.high]
        line = min(reach, key=lambda by: (abs(by), by)) if reach else min(octaves, key=lambda by: (abs(middle + 12 * by - inst.home), by))
        out = []
        for pitch in pitches:
            moved = pitch + 12 * line
            while moved < inst.low:
                moved += 12
            while moved > inst.high:
                moved -= 12
            out.append(moved)
        return out
    line = min(octaves, key=lambda by: (sum(1 for pitch in pitches if not inst.low <= pitch + 12 * by <= inst.high), abs(by),
                                        abs(middle + 12 * by - inst.home), by))
    return placed(line)


def _unbroken(pitches: list[int], inst: Instrument, line: int) -> list[int]:
    """The octaves each note of a phrase is moved by onto an instrument (`fitted`), in order: every note in its range, the octave changing
    between two notes as seldom as it can (not at all where the phrase fits whole); of the ways to do that, the one whose breaks widen the
    line's own leaps the least (a break falls where the line itself leaps, where the octave turns a fifth up into a fourth down, and not in
    a run of steps, where it turns a second into a seventh); and of those the one with the fewest notes away from the line's octave. (A
    note an instrument of less than an octave has no place for goes to the first octave over its lowest.)"""
    # For each octave the last note may be moved by: the breaks so far, the semitones they widen the line's leaps by, the notes away.
    best: dict[int, tuple[int, int, int]] = {}
    came: list[dict[int, int]] = []
    last = 0
    for pitch in pitches:
        first = -((pitch - inst.low) // 12)                        # the lowest octave that holds it
        step, back = {}, {}
        for by in range(first, max((inst.high - pitch) // 12, first) + 1):
            breaks, wider, away, before = min((cost[0] + (was != by), cost[1] + max(abs(pitch + 12 * by - last - 12 * was) - abs(pitch - last), 0),
                                               cost[2], was) for was, cost in best.items()) if best else (0, 0, 0, by)
            step[by], back[by] = (breaks, wider, away + abs(by - line)), before
        best, last = step, pitch
        came.append(back)
    by = min(best, key=lambda each: (best[each], abs(each - line), each))
    moved = []
    for back in reversed(came):
        moved.append(by)
        by = back[by]
    return moved[::-1]


def borrow(band: str, channel: str, voice: "Voice", place: int = 0) -> None:
    """A borrowed song's strummed and sung parts given to the band's own (STRUMS, SINGS), `place` turning them from song to song; a line
    past the new instrument's range is moved into it whole, by octaves (`fitted`)."""
    if channel == "rhythm" and voice.instrument in STRUMMED:
        voice.instrument = STRUMS[band][(STRUMMED.index(voice.instrument) + place) % len(STRUMS[band])]
    elif channel == "lead" and voice.instrument in SUNG:
        voice.instrument = SINGS[band][(SUNG.index(voice.instrument) + place) % len(SINGS[band])]
    else:
        return
    inst = INSTRUMENTS.get(voice.instrument)
    if inst is not None:
        for note, pitch in zip(voice.notes, fitted(voice.notes, inst)):
            note.pitch = pitch


# Warcraft's companies (2026-11-24: "make sure were using unique bands on all genres"): who plays a song of its, as a band does a rock song. The orchestra of every
# song until now is ""; a company is another set of players altogether: who sings what the writer gives to a high, a middle and a low voice, the four parts the
# strings have, who holds chords, who plucks, and its drums. None is one of Knight Rock's bands or House's acts.
@dataclass(frozen=True)
class Company:
    high: tuple[str, ...]
    middle: tuple[str, ...]
    low: tuple[str, ...]
    bed: tuple[str, str, str, str]          # the violins', the violas', the celli's and the basses' parts
    chord: tuple[str, ...]
    pluck: tuple[str, ...]
    kit: str = ""


COMPANIES: dict[str, Company] = {
    "winds": Company(("oboe", "flute"), ("english horn", "clarinet"), ("bass clarinet", "bassoon"), ("flute", "clarinet", "bassoon", "contrabassoon"), ("oohs",), ("marimba", "kalimba"), "wood"),
    "iron brass": Company(("trumpet",), ("horns", "euphonium"), ("trombone", "tuba"), ("horns", "horns", "trombone", "tuba"), ("brass",), ("dulcimer", "xylophone"), "march"),
    "monastery": Company(("oohs",), ("choir", "english horn"), ("cello", "full choir"), ("oohs", "choir", "choir", "organ"), ("organ",), ("handbells", "bells"), "orchestra"),
    "quartet": Company(("violin",), ("viola", "clarinet"), ("cello", "bass clarinet"), ("violin", "viola", "cello", "acoustic bass"), ("accordion",), ("piano", "dream piano"), "folk"),
    "consort": Company(("recorder",), ("viola", "english horn"), ("cello", "bassoon"), ("recorder", "viola", "cello", "basses pizz"), ("pipe drone",), ("harpsichord", "guitar"), "hands"),
    "bronze": Company(("ocarina", "vibes"), ("bass flute", "handbells"), ("cello", "melodic tom"), ("oohs", "bass flute", "cello", "basses slow"), ("oohs",), ("vibes", "handchimes", "kalimba"), "hands"),
    "caravan": Company(("shenai", "shakuhachi"), ("english horn", "viola"), ("cello", "bass clarinet"), ("shenai", "viola", "cello", "fretless"), ("pipe drone",), ("sitar", "koto"), "hands"),
    "highland": Company(("fiddle", "whistle"), ("accordion", "viola"), ("cello", "euphonium"), ("fiddle", "viola", "cello", "acoustic bass"), ("pipe drone",), ("mandolin", "twelve string"), "folk"),
    "carnival": Company(("eb clarinet", "violin"), ("accordion", "clarinet"), ("bassoon", "euphonium"), ("violin", "clarinet", "bassoon", "tuba"), ("accordion",), ("dulcimer", "xylophone"), "wood"),
    "horde": Company(("shakuhachi", "pan flute"), ("horns", "shenai"), ("trombone", "contrabassoon"), ("full choir", "horns", "trombone", "tuba"), ("full choir",), ("marimba", "melodic tom"), "bobobo"),
    "crypt": Company(("bass flute", "ocarina"), ("oohs", "bass clarinet"), ("cello", "contrabassoon"), ("oohs", "bass flute", "celli slow", "contrabass flute"), ("organ",), ("celesta", "music box"), "orchestra"),
    # (of the instruments found on 2026-11-24: an erhu's and a lyre's, and a pipe's over a tuba with a lyre and a tagelharpa)
    "silk": Company(("erhu",), ("clarinet", "english horn"), ("cello", "bass clarinet"), ("erhu", "viola", "cello", "acoustic bass"), ("oohs",), ("lyre", "koto"), "hands"),
    "mead hall": Company(("bagpipe",), ("euphonium", "viola"), ("war tuba", "bassoon"), ("viola", "viola", "cello", "war tuba"), ("full choir",), ("lyre",), "folk"),
}
# What the writer names, by who it is for in a company.
_SINGS = {"high": ("flute", "piccolo", "oboe", "whistle", "ocarina", "recorder", "pan flute", "violin", "fiddle", "eb clarinet", "shakuhachi", "bagpipe"),
          "middle": ("clarinet", "english horn", "viola", "horns", "trumpet", "oohs", "choir", "shenai", "accordion", "brass", "full choir"),
          "low": ("cello", "bassoon", "trombone", "bass clarinet", "euphonium", "bass flute", "tuba", "contrabassoon", "contrabass flute"),
          "chord": ("strings", "strings slow", "tremolo", "organ", "pipe drone"),
          "pluck": ("harp", "pizzicato", "guitar", "celesta", "dulcimer", "marimba", "bells", "harpsichord", "kalimba", "vibes", "mandolin", "piano", "xylophone", "steel guitar", "banjo",
                    "handbells", "glock", "dream piano", "twelve string", "handchimes", "koto", "sitar", "music box", "celli pizz", "church bell")}
_BED = (("violins", "violins slow"), ("violas",), ("celli", "celli slow"), ("basses", "basses slow", "basses pizz", "acoustic bass", "fretless"))


def company_table(company: Company) -> dict[str, str]:
    """What plays each instrument the writer names, in a company: by turns where it has more than one for a place, so that two singers of the writer's are two here."""
    out: dict[str, str] = {}
    for place, names in _SINGS.items():
        has = getattr(company, place)
        out.update({name: has[index % len(has)] for index, name in enumerate(names)})
    for names, player in zip(_BED, company.bed):
        out.update({name: player for name in names})
    if company.kit:
        out.update({"kit " + kit: "kit " + company.kit for kit in ("orchestra", "march", "folk", "hands", "wood")})
    return out


# The companies that belong to a kind of ground, by turns; a moment that is anywhere's has any.
COMPANY_FOR = {"pastoral": ("quartet", "highland", "mead hall", "consort", "carnival", "winds"), "highland": ("highland", "iron brass", "mead hall", "winds", "monastery"),
               "haunted": ("crypt", "carnival", "monastery", "silk", "quartet"), "desert": ("caravan", "silk", "bronze", "consort", "horde"),
               "jungle": ("horde", "bronze", "silk", "winds", "caravan"), "infernal": ("iron brass", "horde", "caravan", "bronze", "crypt"),
               "regal": ("consort", "iron brass", "silk", "quartet", "monastery"), "mystic": ("bronze", "crypt", "silk", "caravan", "monastery"),
               "marsh": ("winds", "carnival", "horde", "crypt"), "coast": ("highland", "mead hall", "consort", "carnival", "quartet"),
               "frozen": ("quartet", "mead hall", "crypt", "highland", "monastery")}
SETS: dict[str, dict[str, str]] = {**BANDS, **{name: company_table(company) for name, company in COMPANIES.items()}}
# The library's first takes stay as they are; from this take on, a band song of any other character is played by another band than the house's, drawn for
# the take: the same changes, its own tunes, and not the sound of every song before it.
COVERS_FROM = 7
COVER_BANDS = {"heavy": ("doom", "stoner", "tweed", "chop", "twang", "shanty"), "light": ("lounge", "twang", "tweed")}

# A character's families past its third are another song than its first ones (2026-11-24; "all the knight rock songs sound like the same song", "too much of the
# same instrument sounds": forty-six families of the house band's characters were planned and none made, thirty-six of them next in the day's lists). The place,
# the moment and the writer's manner are the character's; the band, who leads, the shape of the song, the groove and the mode are drawn round the table, so
# that no two beside each other share them. Dark, and sung low, as the new characters are.
FRESH_FROM = 3
FRESH_BANDS = {"heavy": ("cellos", "garage", "stoner", "saloon", "skald", "doom", "chop", "cathedral", "brawl", "twang", "hammond", "bones", "shanty", "grit", "tweed", "baroque"),
               "light": ("lounge", "garage", "tweed", "saloon", "skald", "twang", "baroque", "grit", "bones"),
               "fight": ("doom", "brawl", "hammond", "stoner", "skald", "cellos", "tweed", "cathedral", "garage", "shanty")}
FRESH_FORMS = {"wander": ("riff", "verses", "", "jam", "burn"), "town": ("verses", "riff", ""), "storm": ("riff", "verses", ""), "ember": ("jam", "verses", ""),
               "camp": ("burn", "verses", ""), "night": ("burn", ""), "depths": ("", "burn"), "battle": ("riff", ""), "boss": ("", "riff"),
               "battleground": ("riff", "")}
FRESH_FORMS_LIGHT = ("verses", "jam", "burn", "")                  # a light walk's: no riff song without a riff's guitars
FRESH_LEADS = ("trumpet", "viola", "tenor sax", "trombone", "cello", "clarinet", "fiddle", "bari sax", "bass flute", "horns", "english horn", "mandolin", "alto sax",
               "accordion", "bass clarinet")
FRESH_GROOVES = ("swamp stomp", "black toms", "train", "gallows march", "shuffle", "tom rock", "half rock")
FRESH_MODES = ("minor", "dorian", "phrygian")


def fresh(character: Character, number: int) -> Character:
    """A house band's character for its family of this number (from FRESH_FROM on, counted from nought): another band's song. An orchestra's: a company's."""
    if character.sounds or number < FRESH_FROM:
        return character
    if not character.band:
        ground = lambda each: each.kinds[0] if len(each.kinds) < 5 else ""      # noqa: E731
        ours = [each for each in CHARACTERS if each.style == character.style and not each.band and ground(each) == ground(character)]
        names = COMPANY_FOR.get(ground(character), tuple(COMPANIES))
        at = ours.index(character) + (number - FRESH_FROM) * 2
        modes = tuple(each for each in character.modes if each.startswith(FRESH_MODES)) or ("minor", "dorian")
        return replace(character, sounds=names[at % len(names)], modes=modes, dark=True, opens=True, low=True, grows=number > FRESH_FROM)
    fight = character.role in FIGHTS or character.role == "storm"
    kind = "fight" if fight else "light" if character.light or character.weight < 0.7 else "heavy"
    houses = [each for each in CHARACTERS if each.band and not each.sounds]
    at = houses.index(character) + (number - FRESH_FROM) * 5
    beside = [each for each in houses if (each.role in FIGHTS or each.role == "storm") == fight]
    place = beside.index(character) + (number - FRESH_FROM) * 5
    forms = FRESH_FORMS_LIGHT if character.role == "wander" and kind == "light" else FRESH_FORMS[character.role]
    same = [each for each in houses if each.role == character.role and (each.light or each.weight < 0.7) == (kind == "light" or (fight and (each.light or each.weight < 0.7)))]
    turn = same.index(character) if character in same else at
    lead = FRESH_LEADS[at % len(FRESH_LEADS)]
    others = tuple(each for each in character.leads if each != lead)
    groove = FRESH_GROOVES[at % len(FRESH_GROOVES)]
    modes = tuple(each for each in character.modes if each.startswith(FRESH_MODES)) or ("minor", "dorian")
    return replace(character, sounds=FRESH_BANDS[kind][place % len(FRESH_BANDS[kind])], form=forms[(turn + number - FRESH_FROM) % len(forms)],
                   # (take 1's first theme is the second of these; its summit's too in every other song, the guitar's in the rest)
                   leads=(others[0], lead) + others[1:] if others else (lead,), strong=(character.strong[0], lead) if at % 2 else character.strong,
                   grooves=character.grooves if character.role in ("night", "depths") else (character.grooves[0], groove), modes=modes,
                   dark=True, opens=True, low=True, turns=character.weight >= 0.8, grows=number > FRESH_FROM)


def band_of(fam: "Family", take: int) -> str:
    """Whose instruments a take of a family has (BANDS): its character's own band's; another's than the house's from take COVERS_FROM on; or ""."""
    character = fam.character
    if character.sounds or not character.band or take < COVERS_FROM:
        return character.sounds
    kinds = COVER_BANDS["light" if character.light or character.weight < 0.7 else "heavy"]
    return random.Random("band/%d/%d" % (fam.seed, take)).choice(kinds)


def sounded(band: str, instrument: str) -> str:
    """What plays an instrument the writer names, in a band's own sounds (BANDS)."""
    return SETS[band].get(instrument, instrument) if band else instrument


# What a band's own players that no amplifier holds are held by (0 to 1: how far of the way to full strength each note goes), and how much nearer one that is
# soft by nature stands (dB), where it plays for another (2026-11-24, 00:05: Black Spire Ward's church organ had its first theme on its soft stops, seven dB
# under the guitars after eleven of lift; Deposed Interdict's harpsichord the valley's tune at -46 LUFS).
HELD = {"organ": 0.5}
NEARER = {"harpsichord": 8.0, "saxcordion": 6.0}


def held(voice: "Voice") -> None:
    """A band's church organ plays on its full stops (HELD): its soft ones are another instrument, fifteen dB away."""
    hold = HELD.get(voice.instrument, 0.0)
    if hold:
        for note in voice.notes:
            note.loud = min(note.loud + (1.0 - note.loud) * hold, 1.0)


def given(band: str, voice: "Voice", low: bool = False) -> None:
    """Gives a voice to what plays it in a band (`sounded`), a line past that instrument's range moved into it by octaves, whole where it can be
    (`fitted`; the writer wrote for the instrument it names: an organ's top chord is out of the horns' reach). A bass line (`low`, the bass's
    channel) is kept as near to where it was written as the instrument lets it."""
    played = sounded(band, voice.instrument)
    if played == voice.instrument:
        return
    voice.instrument = played
    if played in NEARER:
        voice.settings["gain db"] = voice.settings.get("gain db", 0.0) + NEARER[played]
    inst = INSTRUMENTS.get(played)
    if inst is None or voice.drums:
        return
    for note, pitch in zip(voice.notes, fitted(voice.notes, inst, low=low)):
        note.pitch = pitch


# A low character's singers are brought down an octave where the middle of their notes is here or over it (A4).
LOW_TOP = 69
# How much harder a character that `opens` plays its opening (its start and its end) and its valley than the levels say.
OPENS = {"open": (0.13, 0.11), "valley": (0.07, 0.07)}


def levels_of(character: Character) -> dict[str, tuple[float, float]]:
    """How hard each part of a character's story is played (`_levels`), its opening and its valley lifted where it `opens`."""
    if character.form:
        scale = FORM_CALM if calm(character.role, character.busy) else 1.0
        levels = {part: (min((low + low_more * character.weight) * scale, 1.0), min((high + high_more * character.weight) * scale, 1.0))
                  for part, (low, high, low_more, high_more) in FORMS[character.form].levels.items()}
    else:
        levels = dict(_levels(character.role, character.weight, character.busy))
    if character.opens:
        for part, more in OPENS.items():
            levels[part] = tuple(min(level + up, 1.0) for level, up in zip(levels[part], more))
    return levels


def family(character: Character, seed: int, name: str, title: str) -> Family:
    """Makes up the changes for one family of tracks of a character: the chord under every bar
    of a story of about eight minutes, in two waves.

    It opens; states its first theme; states a second theme that begins away from home; builds
    on the first; arrives (the first theme with most of the band). Then the valley: one of the
    themes on a single instrument over very little. From there the climb, longer than the
    build, ending on a held chord that wants to go home; the summit, the first theme with
    everyone and the second sung underneath it; and the close. Where the family has a lift,
    the second wave (the climb, the summit and the close) is in a higher key."""
    rng = random.Random(seed)
    mode = rng.choice(character.modes)
    key = Key(rng.randrange(12), mode)
    metre = rng.choice(character.metres)
    if character.even:
        # (After the draw, so that the family keeps its key and its tempo: the same song in another metre.)
        metre = (EVEN_OF_KNIGHT if character.style == "knight" else EVEN_OF).get(metre, metre)
    beats = METRES[metre][0]
    bpm = float(rng.randint(*character.bpm))
    bar_s = beats * 60.0 / bpm
    fight = character.role in FIGHTS
    # A theme is eight bars; where eight bars are over in a quarter of a minute it is sixteen:
    # eight that end on a question and eight that answer it.
    period = 8 if 8 * bar_s >= 17.0 else 16
    lengths = _lengths(bar_s, period, fight, character.form)
    away, home = HOME[mode]
    eight = _spread(rng.choice(THEMES[mode]), 8)
    eight[6], eight[7] = away, home
    if eight[3] == "1":
        eight[3] = away                                # the first half ends away from home, so the second can come back
    lift = rng.choice((2, 2, 3)) if rng.random() < character.lift else 0
    one, two, three = rng.choice(SECONDS[mode]).split()
    other = [one, one, two, two, three, three, away, home]
    for _ in range(8):
        # A second theme over the very changes of the first is no second theme (found 2026-11-16: in major, "6 4 1 5"
        # and "6 4 1" come to the same eight bars). It is drawn again; the families that never met this are unchanged.
        # (The player plays a family's takes channel by channel together, so a family's takes must all be made with
        # one set of changes.)
        if other != eight:
            break
        one, two, three = rng.choice(SECONDS[mode]).split()
        other = [one, one, two, two, three, three, away, home]
    rises = list(RISES[mode])
    rng.shuffle(rises)
    # In the valley the broader of the two themes is sung: the second where the first is busy
    # (a second theme is broad where the first is busy, and busy where it is broad).
    valley = "second" if character.busy >= 0.5 else "first"
    if character.form:
        valley = next(whose for like, _, whose in (told(character.form, part, valley) for part in PARTS) if like == "valley")

    def whole(changes: list[str]) -> list[str]:
        """One statement of a theme: its eight bars, or eight that stop on the chord before
        home and then the eight."""
        return list(changes) if period == 8 else changes[:6] + [away, away] + changes

    first, second = whole(eight), whole(other)

    def run(bars: int, changes: list[str]) -> list[str]:
        """A theme's changes as often as they go into so many bars, and then, where there is
        room for half a statement more, its second half again."""
        out: list[str] = []
        while bars - len(out) >= period:
            out += changes
        if bars - len(out) >= period // 2:
            out += changes[period // 2:]
        if len(out) != bars:
            raise ValueError("%d bars is not so many statements of a theme of %d" % (bars, period))
        return out

    colour = COLOUR[mode]
    swing = colour if colour != away else "1"
    opening = ["1"] * lengths["open"]
    if character.style in OPEN_WALKS and lengths["open"] >= 8:
        # The open walks the first theme's changes, slowed to fill it (each bar of the theme one bar of the open, two,
        # three or four, as the open is eight bars long or sixteen, twenty-four or thirty-two), after the key chord for
        # whatever bars are over; it sets out from the key chord whatever the theme's first, and ends on the chord before
        # home, so the first theme comes in at home.
        hold = min(lengths["open"] // 8, 4)
        walk = [chord for chord in ["1"] + eight[1:7] for _ in range(hold)] + [away] * hold
        opening = ["1"] * (lengths["open"] - len(walk)) + walk
    else:
        if lengths["open"] >= 4:
            opening[lengths["open"] // 2] = colour
        for bar in range(lengths["open"] // 2 + 4, lengths["open"] - 1, 4):
            opening[bar] = colour                      # a long opening stirs every fourth bar of its second half
    turn = 1 if bar_s >= 2.4 else 2 if bar_s >= 1.3 else 4
    closing = [colour if (index // turn) % 2 == 0 else "1" for index in range(lengths["close"])]
    for bar in range(max(lengths["close"] - max(turn, 2), 0), lengths["close"]):
        closing[bar] = "1"
    # The climb: a rise of its own for its first half, then two chords swinging to and fro, and
    # at the last the chord before home, held.
    early = lengths["climb"] // 2
    late = lengths["climb"] - early
    hold = min(4 if late >= 8 else 2, late)
    step = 1 if bar_s >= 2.2 else 2
    climbing = _spread(rises[1 % len(rises)], early) + [swing if (index // step) % 2 == 0 else away for index in range(late - hold)] \
        + [away] * hold
    changes = {"open": opening, "first": run(lengths["first"], first), "second": run(lengths["second"], second),
               "build": _spread(rises[0], lengths["build"]), "arrival": run(lengths["arrival"], first),
               "valley": run(lengths["valley"], second if valley == "second" else first), "climb": climbing,
               "summit": run(lengths["summit"], first), "close": closing}
    levels = levels_of(character)
    made = Family(name=name, title=title, character=character, seed=seed, key=key, bpm=bpm, metre=metre, lift=lift,
                  period=period, valley=valley)
    recipes = {part: told(character.form, part, valley) for part in PARTS}
    for part, (like, _, whose) in recipes.items():
        if character.form and part in FORMS[character.form].parts:
            # (A form's part has the changes of what it is written as: a theme's, a rise's, or the opening's.)
            changes[part] = run(lengths[part], second if whose == "second" else first) if like in THEMATIC \
                else _spread(rises[0], lengths[part]) if like == "build" else changes[part]
    made.sections = [Section(WORD[recipes[part][0]], lengths[part], changes[part], levels[part], bool(lift) and part in ("climb", "summit", "close"),
                             part, *recipes[part]) for part in PARTS]
    return made


# ---------------------------------------------------------------------------------------------
# Writing a tune
# ---------------------------------------------------------------------------------------------
_SPLITS = {
    0.5: ((0.5,),),
    1.0: ((1.0,), (0.5, 0.5), (0.75, 0.25)),
    1.5: ((1.5,), (1.0, 0.5), (0.5, 1.0), (0.5, 0.5, 0.5)),
    2.0: ((2.0,), (1.0, 1.0), (1.5, 0.5), (1.0, 0.5, 0.5), (0.5, 0.5, 1.0), (0.75, 0.25, 1.0), (0.5, 0.5, 0.5, 0.5)),
    3.0: ((3.0,), (2.0, 1.0), (1.0, 2.0), (1.5, 1.5), (1.0, 1.0, 1.0), (1.5, 0.5, 1.0), (1.0, 0.5, 0.5, 1.0), (2.0, 0.5, 0.5)),
}
# Where each bar's first note lies between the bottom and the top of a tune: for eight bars
# that come home, and for eight that end on a question. The highest note comes late. A second
# theme begins high and comes down before it climbs, where a first begins in the middle.
_HEIGHTS = {
    "first": ((0.4, 0.5, 0.55, 0.42, 0.6, 0.95, 0.7, 0.3), (0.4, 0.5, 0.55, 0.42, 0.55, 0.72, 0.62, 0.48)),
    "second": ((0.78, 0.64, 0.7, 0.5, 0.56, 0.92, 0.62, 0.3), (0.78, 0.64, 0.7, 0.5, 0.46, 0.6, 0.66, 0.5)),
}


def _cell(rng: random.Random, group: tuple[float, ...], busy: float) -> list[float]:
    """One bar of rhythm for a tune: note lengths that fill the bar, more of them the busier."""
    out: list[float] = []
    for size in group:
        ways = _SPLITS[size]
        wanted = 1.0 + busy * 2.6 * size / 2.0
        weights = [math.exp(-1.3 * abs(len(way) - wanted)) for way in ways]
        out += rng.choices(ways, weights)[0]
    return out


def _shape(rng: random.Random, leap: bool) -> tuple[str, int]:
    """How a motif moves from note to note: what kind of line it is, and for a leap how wide, for thirds which way
    (`_moves` lays it over a bar). (2026-12-04: drawn apart from the bar it is laid over, the draws as they were, so
    that one shape can be laid over the bar as it is written now and over the bar as it was written before.)"""
    kind = rng.choice(("rise", "fall", "arch", "dip", "turn", "leap" if leap else "wave", "wave", "thirds"))
    return kind, rng.choice((2, 3, 4)) if kind == "leap" else rng.choice((1, -1)) if kind == "thirds" else 0


def _moves(shape: tuple[str, int], moves: int) -> list[int]:
    """A shape laid over so many moves from note to note, in scale steps."""
    kind, by = shape
    if kind == "rise":
        return [1] * moves
    if kind == "fall":
        return [-1] * moves
    if kind == "arch":
        return [1 if index < (moves + 1) // 2 else -1 for index in range(moves)]
    if kind == "dip":
        return [-1 if index < (moves + 1) // 2 else 1 for index in range(moves)]
    if kind == "turn":
        return [(1, -1, -1, 1)[index % 4] for index in range(moves)]
    if kind == "leap":
        return ([by] + [-1] * (moves - 1))[:moves]
    if kind == "thirds":
        return [(2 * by, -by)[index % 2] for index in range(moves)]
    return [(1, 1, -1)[index % 3] for index in range(moves)]                  # a wave: two steps on, one back


def _pulse(group: tuple[float, ...] | None) -> float:
    """What the feet tap in a metre, in beats: a quarter note, or in six-eight and seven-eight an eighth (as Take has
    it). A line that does not say its metre is taken to be in quarters."""
    return 0.5 if group and any(size % 1 for size in group) else 1.0


def _held(cell: list[float]) -> list[float]:
    """A bar of rhythm that ends on a longer note: its last two notes drawn into one. (2026-12-04: where the first of
    the two is the sixteenth after a dotted eighth, the note so made began on that sixteenth, a beat and a quarter
    long or more: 7% of first themes had such a note. The dotted eighth goes into it too, and it begins on the beat.)"""
    if len(cell) < 2:
        return cell
    take = 3 if len(cell) > 2 and sum(cell[:-2]) % 0.5 else 2
    return cell[:-take] + [sum(cell[-take:])]


def _leanings(cell: list[float], group: tuple[float, ...]) -> list[list[float]]:
    """The ways a bar of rhythm can lean on its first note, as a second theme's motif does: the long notes first. The
    best way comes first; the others are for a motif that is not to have another tune's rhythm.

    (2026-12-04: the bar's lengths were sorted, longest first, whatever the beat: 32% of second themes in four had a
    note of an eighth or longer begun on an off sixteenth, 20% four or more of them, and 38% of the bars' second
    strong pulses had no note begun on them. Now each group of the metre keeps its own notes and puts its long ones
    first as far as each still begins where a note of its length may: one of a pulse or longer on a pulse, an eighth
    on an eighth, a sixteenth straight after its dotted eighth. Where the groups are of one size the one with the
    longest note comes first; the next way has them in the order they were drawn in.)"""
    pulse = _pulse(group)

    def laid(at: float, left: list[float], before: float) -> list[list[float]]:
        """Every way to lay the notes left from a place in the group on, each where it may begin; the longest first."""
        if not left:
            return [[]]
        ways: list[list[float]] = []
        for length in sorted(set(left), reverse=True):
            dotted = before == 0.75 or length == 0.25
            if dotted and not (before == 0.75 and length == 0.25):
                continue
            if not dotted and at % (pulse if length >= pulse else 0.5):
                continue
            rest = list(left)
            rest.remove(length)
            ways += [[length] + more for more in laid(at + length, rest, length)]
        return ways

    bars: list[list[list[float]]] = [[]]
    at = 0
    for size in group:
        part: list[float] = []
        while at < len(cell) and sum(part) < size - 1e-6:
            part.append(cell[at])
            at += 1
        bars = [bar + [way] for bar in bars for way in laid(0.0, part, 0.0) or [part]]
    ways = []
    for bar in bars:
        for parts in (sorted(bar, key=lambda part: (-max(part), len(part))) if len(set(group)) == 1 else bar, bar):
            way = [length for part in parts for length in part]
            if way not in ways:
                ways.append(way)
    return ways


def _chord_steps(chord: Chord, low: int, high: int) -> list[int]:
    """The scale steps between two of them that are notes of a chord."""
    return [step for step in range(low, high + 1) if step % 7 in {note % 7 for note in chord.steps}]


def theme(rng: random.Random, fam: Family, chords: list[Chord], busy: float, way: str = "first", broad: bool = False,
          unlike: Line | None = None) -> Line:
    """A tune over eight bars of chords, or over sixteen. It is made the way tunes are: a motif
    of two bars; the same motif again at another height, ending away from home; the motif a
    third time, climbing to the tune's highest note; and two bars that bring it home. Each bar
    begins on a note of its chord, and those notes, heard alone, are a line of their own that
    rises over the phrase and falls back.

    Over sixteen bars it is a question and its answer: eight bars that end on a held note away
    from home, then the same four bars again and four new ones that climb higher and come home.

    `way` is "first" for a first theme, which begins in the middle of its range on a note of
    the home chord, or "second" for a second theme, which begins high, comes down before it
    climbs, sits a little lower and leans on the first note of its motif. A `broad` tune has
    the first two notes of its motif, and of the bars that climb, drawn into one long one.
    `unlike` is a tune this one is to be told from: its motif does not have that one's rhythm.

    (2026-12-04, the audit of the tunes, take 1 of all 1,668 families.) A bar's last note was put a step beside the
    next bar's first whatever the chord and however long it was, and only otherwise was a long note put on the chord:
    20% of the notes of a beat or longer in first themes were off their bar's chord (7,239 of 35,720; 13% in second
    themes), each held a second and a half or more in the slow songs, and 57% of the leaps landed off the chord. And
    since that last note was written over, a bar that had another bar's rhythm seldom had its moves: bar 3 had bar 1's
    in 23% of first themes, the same ups and downs in 46%. Now the notes keep the classical rule (the second mend of
    that day, after a first that put every note of a beat or longer on the chord and so made a slow tune in quarters a
    bugle call, leaping between the chord's notes or saying one again): a note longer than a beat, and every note on a
    strong beat (where a group of the metre begins), is a note of its bar's chord; a note of a beat or less on a weak
    beat may be off it only as a passing note, a step between two notes of the chord going one way, or as a
    neighbour, a step away and straight back; and no note comes three times running. A bar still leads into the next:
    a short last note by step where the rule allows, a longer one on the note of the chord that the line reaches and
    leaves most easily (a step from the next bar's first note before a third, a third before the same note; a wide
    way from the bar's line to the next bar is gone in two moves through the chord, not in one leap). And the moves a
    motif makes the first time it is said are the moves it is said with again, wherever the chord and the way into
    the next bar allow; it is laid the way it was drawn or upside down, whichever leads its sayings the nearer into the
    bars that follow them.

    The tune that comes back knows two things a caller cannot tell `varied` and `decorated`: `group`, its metre's
    groups, and `before`, its notes as they were written before that day (see `varied`)."""
    beats, group = fam.beats, fam.group
    if len(chords) not in (8, 16):
        raise ValueError("A tune is eight bars or sixteen, not %d" % len(chords))
    low, high = (-3, 9) if way == "first" else (-4, 8)                # a tenth and a bit, around the key note
    homeward, asking = _HEIGHTS[way]
    start = rng.choice((0, 2, 4))                                 # a first theme's first note: the key note, its third or its fifth
    first, second, third = _cell(rng, group, busy), _cell(rng, group, busy * 0.7), _cell(rng, group, min(busy * 1.2, 1.0))

    def enough(cell: list[float]) -> list[float]:
        """A bar of rhythm for a motif: two notes at the least."""
        for _ in range(6):
            if len(cell) > 1:
                break
            cell = _cell(rng, group, min(busy + 0.3, 1.0))
        return cell

    def motifs(cell: list[float], mended: bool = True) -> list[list[float]]:
        """A bar of rhythm made into a motif, the ways it may be, the best first: a second theme's with its long
        notes first (on the beat; or its lengths sorted whatever the beat, as before 2026-12-04); a broad one's first
        two notes drawn into one."""
        ways = [cell] if way != "second" else _leanings(cell, group) if mended else [sorted(cell, reverse=True)]
        return [[each[0] + each[1]] + each[2:] if broad and len(each) > 2 else each for each in ways]

    first = enough(first)
    told = [length for at, length, _, _ in unlike.notes if at < beats - 1e-6] if unlike is not None else None
    for _ in range(6):
        # (Held against the motif as it was before 2026-12-04, so that a bar is drawn again exactly where one was.)
        if motifs(first, mended=False)[0] != told:
            break
        first = enough(_cell(rng, group, busy))
    sixth = "first" if rng.random() < 0.5 else "third"
    leap = rng.random() < 0.5
    shapes = {"first": _shape(rng, leap), "second": _shape(rng, False), "third": _shape(rng, True)}
    if broad and len(third) > 2:
        third = [third[0] + third[1]] + third[2:]
    # The motif leans the best way that does not give it the other tune's rhythm (its sorted lengths were drawn clear
    # of that rhythm; leaning on the beat can come back to it). The answer ends on a longer note.
    cells = {"first": next((each for each in motifs(first) if each != told), motifs(first)[0]), "second": _held(second), "third": third,
             "end": [beats]}
    order = ("first", "second", "first", "second", "third", sixth, "second", "end")

    def spine_of(eight: list[Chord], heights: tuple[float, ...], home: bool, given: list[int] | None = None) -> list[int]:
        """The note each of eight bars begins on. `given` is the notes the first four bars begin on, where they are
        to be the same as another phrase's."""
        spine: list[int] = list(given or [])
        for bar in range(len(spine), 8):
            choices = _chord_steps(eight[bar], low, high)
            # Three bars do not begin on one note (unless that is the only way home).
            thrice = spine[-1] if len(spine) >= 2 and spine[-1] == spine[-2] else None
            free = [step for step in choices if step != thrice] or choices
            if bar == 0:
                aim = float(start) if way == "first" else low + heights[0] * (high - low)
            else:
                aim = low + heights[bar] * (high - low) + rng.uniform(-1.0, 1.0)
            if bar == 7 and home:
                choices = [step for step in choices if step % 7 == 0] or choices          # home
                aim = min((0, 7), key=lambda step: abs(step - spine[-1]))
            elif bar == 7:
                # A question: the second or the fifth of the scale, or at least not the key note.
                choices = [step for step in free if step % 7 in (1, 4)] or [step for step in free if step % 7] or free
            elif bar == 3:
                choices = [step for step in free if step % 7 in (1, 4)] or free            # the second or the fifth: a question
            else:
                choices = free
            before = spine[-1] if spine else aim
            spine.append(min(choices, key=lambda step: abs(step - aim) + (1.5 if abs(step - before) > 4 else 0.0)
                             + (0.8 if step == before and bar not in (0, 7) else 0.0)))
        return spine

    said: dict[str, list[int]] = {}                 # the moves each motif made the first time it was said
    written: dict[tuple, list[int]] = {}            # the bars written so far, by their place, chord, first note and the next bar's
    # What a move costs where a bar's last note is chosen, by how many steps it is: a step nothing, a third little, the
    # same note again more than a third, and two leaps of a fourth less than one of a seventh (a wide way from the
    # bar's line to the next bar's first note is gone in two moves through the chord, not in one).
    far = {0: 0.8, 1: 0.0, 2: 0.3, 3: 0.9, 4: 1.7, 5: 2.8, 6: 4.2, 7: 3.6}

    strong = [sum(group[:count]) for count in range(len(group))]     # where in a bar a group of the metre begins: its strong beats

    def bound(cell: list[float], index: int) -> bool:
        """Whether a note of a bar must be a note of its chord: one longer than a beat, or one on a strong beat."""
        return cell[index] > 1.0 + 1e-9 or any(abs(sum(cell[:index]) - at) < 1e-6 for at in strong)

    def walked(chord: Chord, cell: list[float], moves: list[int], first: int, sung: list[int], count: int, after: int | None = None
               ) -> list[int]:
        """The first `count` notes of a bar that begins on `first`: each a move on from the one before. A note longer
        than a beat or on a strong beat is a note of the chord. Another that the motif steps off the chord to is kept
        as a passing note or a neighbour where the motif's next move allows: the next note goes on a step the same way
        to a note of the chord where the motif goes on, or straight back where it turns (for the bar's last note the
        next bar's first, `after`, must do one or the other; for the last of `count` notes, where the bar has one more,
        a note of the chord within a third of `after` must, and `pitched` chooses). Any other note sits on the chord.
        `after` is the note the next bar begins on.

        (2026-12-04, the second mend that day.) The first put every note of a beat or longer on the chord: in a slow
        tune in quarters every note was, and the line could only leap between the chord's notes or say one again (the
        Penitent Desert's first bar, B flat D B flat B flat). And a shorter note went wherever the motif sent it: over
        take 1 of every second planned family, 1,736 of the 16,216 notes on the strong beats of first themes were off
        the chord, and 3,997 notes off the chord were neither passing notes nor neighbours (5,723 in second themes).
        Now the classical rule."""
        tones = _chord_steps(chord, low - 1, high + 1)
        steps, then = [first], None             # `then`: where the passing note or the neighbour just written goes
        for index in range(1, count):
            before, move = steps[-1], moves[index - 1]
            want, run = min(max(before + move, low - 1), high + 1), (sung + steps)[-2:]
            if then is not None:
                steps.append(then)
                then = None
                continue
            if want in tones and not (len(run) == 2 and run[0] == run[1] == want) and not (index == len(cell) - 1 and before == want == after):
                steps.append(want)
                continue
            if want not in tones and not bound(cell, index) and abs(want - before) == 1 and before in tones:
                goes = [step for step in (want + move, before) if step in tones]
                if index == len(cell) - 1:
                    goes = [step for step in (want + move, before) if step == after]
                elif index + 1 == count:
                    goes = [step for step in goes if after is not None and abs(after - step) <= 2]
                if index + 1 < count and moves[index]:
                    # Only the way the motif goes: on where it goes on, back where it turns. (Kept the other way too, a
                    # turned-back neighbour where the motif climbs, the line stepped more but bar 3 had bar 1's ups and
                    # downs in 57% of first themes, not 70%: a motif is sung back by its shape.)
                    goes = [step for step in goes if (step != before) == (moves[index] * move > 0)]
                if goes:
                    steps.append(want)
                    if index + 1 < count:
                        ahead = want + moves[index]
                        then = min(goes, key=lambda step: (abs(step - ahead), step == before))
                    continue
            # Otherwise it sits on the chord: the nearest note of it, on rather than back, a third on rather than the
            # note before again, that again rather than a fourth (a note of a beat or less, a fourth rather than the
            # note before again), and never the same note three times running.
            steps.append(min(tones, key=lambda tone: (
                (len(run) == 2 and run[0] == run[1] == tone) or (index == len(cell) - 1 and before == tone == after),
                abs(tone - want) + ((0.5 if cell[index] > 1.0 + 1e-9 else 0.8) if tone == before and move else 0.0) + (0.3 if (tone - want) * move < 0 else 0.0),
                -tone * move)))
        return steps

    def pitched(bar: int, eight: list[Chord], cell: list[float], spine: list[int], sung: list[int]) -> list[int]:
        """The notes of one bar, from the note it begins on. `sung` is the phrase so far."""
        name = order[bar]
        again = name in said
        moves = said[name] if again else _moves(shapes[name], len(cell) - 1) if len(cell) > 1 else []
        if not again and len(cell) >= 3:
            # (2026-12-04) A motif's shape is drawn before anything is known of the bars it is said in: a falling one
            # was laid over a bar whose next begins above it, a rising one where the next begins below. With its long
            # notes kept to the chord and its last note no longer pushed beside the next bar's first, the line then had
            # to leap to get there: 14% of the joins between the bars of first themes were a fourth or wider, and 4% of
            # all their moves a fifth or wider (take 1 of every second planned family, while every note of a beat or
            # longer was put on the chord). So a motif is laid the way it was drawn or upside down (a rise as a fall, an
            # arch as a dip, a leap down for a leap up), whichever leaves its sayings nearer the bars that follow them,
            # and it is said that way each time: 11% and 2%. The shape is drawn as it was; nothing is drawn for this.
            def apart(way: list[int]) -> float:
                """How far the motif, said this way, leaves the line from the bars that follow its sayings. (Rounded,
                so that where the two ways are as far, the way it was drawn is kept however the sum was added up.)"""
                return round(sum(far.get(abs(spine_[other + 1] - walked(eight_[other], cell, way, spine_[other], [], len(cell) - 1, spine_[other + 1])[-1]), 5.0)
                                 for eight_, _, spine_ in halves for other in range(7) if order[other] == name), 6)

            moves = min((moves, [-move for move in moves]), key=apart)
        after = spine[bar + 1] if bar < 7 else None
        long = cell[-1] >= 1.0
        # (An answer begins as its question did: the bars that begin on the question's notes are the question's bars.)
        place = (bar, eight[bar], spine[bar], after)
        if place in written:
            return list(written[place])
        # A bar's last note leads into the next bar: in a bar of three notes or more, and where it is a long one.
        if after is None or len(cell) < 2 or not (long or len(cell) >= 3):
            steps = written[place] = walked(eight[bar], cell, moves, spine[bar], sung, len(cell), after)
            said.setdefault(name, [there - here for here, there in zip(steps, steps[1:])])
            return list(steps)
        steps = written[place] = walked(eight[bar], cell, moves, spine[bar], sung, len(cell) - 1, after)
        before, want, run = steps[-1], steps[-1] + moves[-1], (sung + steps)[-2:]
        # A short one leads in by step, from over the next bar's first note or from under it; or it is the note the
        # motif came to the first time, where that is a third off. A long one is a note of the chord. Off the chord
        # either is only a passing note or a neighbour on its way into the next bar, and one of a beat or less on a
        # weak beat (the classical rule, `walked`); a short one that cannot lead in by step so sits on the chord.
        tones = _chord_steps(eight[bar], low - 1, high + 1)
        free = not bound(cell, len(cell) - 1) and before in tones

        def passes(step: int) -> bool:
            """Whether a last note off the chord is a passing note or a neighbour into the next bar's first note."""
            return free and abs(step - before) == 1 and (after == before or after - step == step - before)

        if before not in tones:
            # (The note before it is a passing note or a neighbour, `walked`: it goes on a step the same way or straight
            # back, to a note that leads into the next bar by a step or a third.)
            ways = [step for step in (2 * before - steps[-2], steps[-2]) if step in tones and abs(after - step) <= 2]
        elif long:
            ways = tones + [step for step in (after + 1, after - 1) if step not in tones and passes(step)]
        else:
            ways = [step for step in (after + 1, after - 1) if step in tones or passes(step)] \
                + ([want] if again and abs(after - want) == 2 and want in tones else [])
            ways = ways or tones
        # The bars that say this motif again in the phrase, where this bar says it first: the note each will have
        # come to before its last, and the note its own next bar begins on.
        later = [] if again else [(walked(eight[other], cell, [there - here for here, there in zip(steps, steps[1:])], spine[other], [],
                                          len(cell) - 1, spine[other + 1])[-1], spine[other + 1], _chord_steps(eight[other], low - 1, high + 1))
                                  for other in range(bar + 1, 7) if order[other] == name]

        def cost(step: int) -> float:
            """What a last note costs: the move into it (the same note again costs double in a bar of two notes,
            whose one move is its motif); the move out of it into the next bar, which weighs a little more; how far
            it is from where the motif was going. A short note off the chord that is leapt to and leapt from costs
            more. And a note costs less where the motif keeps its move: said again here, or to be said again in a
            bar where the same move joins by a step or a third."""
            reach, leave = abs(step - before), abs(after - step)
            keeps = 1.0 if again and step == want else 0.0
            keeps += 0.7 * sum(1 for came, goes, theirs in later if abs(goes - (came + step - before)) in (1, 2)
                               and (not long or came + step - before in theirs))
            thrice = (len(run) == 2 and run[0] == run[1] == step) or before == step == after
            return (50.0 if thrice else 0.0) + (2 * far[0] if not reach and len(cell) == 2 else far.get(reach, 5.0)) \
                + (1.25 if long else 1.5) * far.get(leave, 5.0) + (1.2 if reach > 1 and leave > 1 and step not in tones else 0.0) \
                + 0.2 * abs(step - want) - keeps

        steps.append(min(ways, key=lambda step: (round(cost(step), 6), abs(step - want), -step)))
        said.setdefault(name, [there - here for here, there in zip(steps, steps[1:])])
        return list(steps)

    def pitched_before(bar: int, eight: list[Chord], cell: list[float], spine: list[int], sung: list[int]) -> list[int]:
        """The notes of one bar as they were written before 2026-12-04: for `before` only."""
        moves = _moves(shapes[order[bar]], len(cell) - 1) if len(cell) > 1 else []
        on_chord = {note % 7 for note in eight[bar].steps}
        steps = [spine[bar]]
        for index in range(1, len(cell)):
            step = steps[-1] + moves[index - 1]
            if index == len(cell) - 1 and bar < 7 and len(cell) >= 3:
                step = spine[bar + 1] + (1 if step >= spine[bar + 1] else -1)
            elif cell[index] >= 1.0 and step % 7 not in on_chord:
                step += 1 if (step + 1) % 7 in on_chord else -1
            steps.append(min(max(step, low - 1), high + 1))
        return steps

    def phrase(eight: list[Chord], heights: tuple[float, ...], spine: list[int], rhythm: dict[str, list[float]], pitches
               ) -> list[tuple[float, float, int, float]]:
        """Eight bars' notes over the notes they begin on."""
        notes: list[tuple[float, float, int, float]] = []
        sung: list[int] = []
        for bar in range(8):
            cell, at = rhythm[order[bar]], bar * beats
            steps = pitches(bar, eight, cell, spine, sung)
            for index, (length, step) in enumerate(zip(cell, steps)):
                weight = 0.62 + 0.3 * heights[bar] + (0.08 if index == 0 else 0.0)
                notes.append((at, length if bar < 7 else length * 0.75, step, min(weight, 1.0)))
                at += length
            sung += steps
        return notes

    if len(chords) == 8:
        halves = [(chords, homeward, spine_of(chords, homeward, True))]
    else:
        asked = spine_of(chords[:8], asking, False)
        halves = [(chords[:8], asking, asked), (chords[8:], homeward, spine_of(chords[8:], homeward, True, given=asked[:4]))]

    def whole(rhythm: dict[str, list[float]], pitches, mended: bool, held: int | None = None) -> list[tuple[float, float, int, float]]:
        """The tune, each half over the notes its bars begin on, and tidied (as before 2026-12-04, where it is not `mended`).
        `held` is the note the question ended on as the tune was written before: see below."""
        notes: list[tuple[float, float, int, float]] = []
        for index, (eight, heights, spine) in enumerate(halves):
            more = phrase(eight, heights, spine, rhythm, pitches)
            # (2026-12-04) So too where the bar before the held note is that note alone and the answer begins on it: three of
            # a kind that all begin bars, of which the tidying moved the latest, the answer's first note, and the answer no
            # longer began as the question did (one character's tunes in test_studio's sample once the tunes were mended;
            # the rule before had the same hole). Where the note before the held one does not begin a bar, the tidying
            # moves that one, as it did.
            if index and ((len(more) >= 2 and notes[-1][2] == more[0][2] == more[1][2])
                          or (mended and len(notes) >= 2 and notes[-2][2] == notes[-1][2] == more[0][2]
                              and abs(notes[-2][0] / beats - round(notes[-2][0] / beats)) < 1e-6)):
                # The question's held note is the note the answer begins on twice: three of a kind, and the tidying would move
                # one inside the answer, which is to begin as the question did. The held note moves instead, to the nearest
                # other note of its chord that is not the key note (a question does not end at home). (Found 2026-11-16.)
                at, length, step, weight = notes[-1]
                others = [tone for tone in _chord_steps(chords[7], step - 5, step + 5) if tone != step and tone % 7 != 0]
                if others:
                    notes[-1] = (at, length, min(others, key=lambda tone: (abs(tone - step), tone)), weight)
            if index and mended and held is not None and notes[-1][2] != held and not (notes[-2][2] == held == more[0][2]) \
                    and not (len(more) >= 2 and held == more[0][2] == more[1][2]):
                # (2026-12-04) The question ends on the note it ended on as it was written before (the note of its bar's
                # chord the rule of 2026-11-16 moved it to, or not), where that makes no three of a kind: the line under
                # the tune (`answer`) draws as many times as the note each bar begins on lets it, and so draws as it did.
                notes[-1] = notes[-1][:2] + (held,) + notes[-1][3:]
            notes += [(at + index * 8 * beats, length, step, weight) for at, length, step, weight in more]
        notes = _singable(notes, beats, chords, long=1.0 if mended else None, chordal=mended)
        return kept(notes) if mended else notes

    def kept(notes: list[tuple[float, float, int, float]]) -> list[tuple[float, float, int, float]]:
        """The tune held to the classical rule once it is tidied (2026-12-04): a note off the chord that is bound to it
        (`bound`), or that is neither a passing note nor a neighbour of the notes beside it as they now are (the
        tidying brings a note an octave nearer, or moves one of three alike, and a figure it was in comes apart: 6 of
        the 62,334 notes of take 1 of every second planned family, before this), goes to the nearest note of its chord
        that makes no three of a kind. A note that begins a bar is always one, so the bars' first notes stay as they
        were."""
        steps = [step for _, _, step, _ in notes]
        bars = [min(int(at / beats + 1e-6), len(chords) - 1) for at, _, _, _ in notes]
        on = lambda index: steps[index] % 7 in {tone % 7 for tone in chords[bars[index]].steps}
        for _ in range(4):
            moved = False
            for index, (at, length, step, weight) in enumerate(notes):
                if on(index):
                    continue
                free = length <= 1.0 + 1e-9 and not any(abs(at - bars[index] * beats - start) < 1e-6 for start in strong)
                if free and 0 < index < len(notes) - 1 and on(index - 1) and on(index + 1) and abs(step - steps[index - 1]) == 1 \
                        and steps[index + 1] in (steps[index - 1], 2 * step - steps[index - 1]):
                    continue
                tones = {tone % 7 for tone in chords[bars[index]].steps}
                fits = [tone for tone in range(step - 4, step + 5) if tone % 7 in tones
                        and not any(trio.count(tone) == 3 for trio in (steps[max(index - 2, 0):index] + [tone],
                                                                      steps[max(index - 1, 0):index] + [tone] + steps[index + 1:index + 2],
                                                                      [tone] + steps[index + 1:index + 3]))]
                steps[index] = min(fits or [step], key=lambda tone: (abs(tone - step), tone))
                notes[index] = (at, length, steps[index], weight)
                moved = True
            if not moved:
                break
        return notes

    # The tune as the rule before 2026-12-04 wrote it, from the same draws: bars, shapes and first notes are drawn once
    # and laid out twice. Nothing plays it. `varied` takes from the take's draws what that tune took, so that everything
    # drawn after a tune (the second theme's bars and first notes, the lines under both) is drawn as it was.
    was = {"first": motifs(first, mended=False)[0], "second": second[:-2] + [second[-2] + second[-1]] if len(second) > 1 else second,
           "third": third, "end": [beats]}
    before = whole(was, pitched_before, False)
    tune = Line(whole(cells, pitched, True, held=next((step for at, _, step, _ in before if abs(at - 7 * beats) < 1e-6), None)
                      if len(chords) == 16 else None))
    tune.group, tune.before = group, before
    return tune


def _singable(notes: list[tuple[float, float, int, float]], beats: float, chords: list[Chord],
              widest: int | None = 14, long: float | None = 1.0, chordal: bool = False) -> list[tuple[float, float, int, float]]:
    """A line put right where it is awkward to sing, and a tune never wider than two octaves:
    what is further out than that comes a step back in, and the line is looked over again.
    (A line that goes under a tune may be as wide as it likes: `widest` is None. `long` and `chordal` are `_smoothed`'s.)"""
    for _ in range(4):
        notes = _smoothed(notes, beats, chords, long, chordal)
        steps = [step for _, _, step, _ in notes]
        if widest is None or max(steps) - min(steps) <= widest:
            break
        top = max(steps)
        notes = [(at, length, step - 1 if step == top else step, weight) for at, length, step, weight in notes]
    return notes


def _smoothed(notes: list[tuple[float, float, int, float]], beats: float, chords: list[Chord], long: float | None = 1.0,
              chordal: bool = False) -> list[tuple[float, float, int, float]]:
    """A tune that sits on one note is no tune: where a note comes three times running, one of
    the three (not one that begins a bar, if that can be helped) moves a step aside; one that
    does begin a bar moves to another note of its chord. And no leap is wider than an octave:
    a note further off than that comes an octave nearer.

    (2026-12-04) A note of `long` beats or more is treated as one that begins a bar is: it is the last of the three
    to be moved, and it moves to another note of its chord. The step aside took a long note off the chord whatever
    the writer had done to put it there (in the summit's second tune, which is tidied here after it is fitted to the
    first one's chords, 3.5% of the notes of a beat or longer were off the chord, 1,120 of 31,954). `long` is None for
    the tidying as it was, which `theme` asks for where it writes a tune as it was written before. Where `chordal`,
    every note it moves goes to another note of its chord, so that the tidying leaves no note off the chord that is
    neither a passing note nor a neighbour (`theme`, since the classical rule of 2026-12-04)."""
    def threes(steps: list[int], around: int) -> bool:
        """Whether a note stands in a run of three of the same."""
        return any(steps[at] == steps[at + 1] == steps[at + 2] for at in range(max(around - 2, 0), min(around, len(steps) - 3) + 1))

    for _ in range(4):
        moved = False
        for index in range(len(notes) - 2):
            if not notes[index][2] == notes[index + 1][2] == notes[index + 2][2]:
                continue
            steps = [note[2] for note in notes]
            on_bar = {which: abs(notes[which][0] / beats - round(notes[which][0] / beats)) < 1e-6 for which in (index, index + 1, index + 2)}
            held = {which: long is not None and notes[which][1] >= long for which in (index, index + 1, index + 2)}
            # Which of the three moves: not the tune's last note, not one that begins a bar, not a long
            # one, and the later the better; and it moves the way that does not make another three.
            order = sorted((index, index + 1, index + 2), key=lambda which: (which == len(notes) - 1, on_bar[which], held[which], -which))
            ways = []
            for which in order:
                after = steps[which + 1] if which + 1 < len(steps) else steps[which]
                way = 1 if after > steps[which] or (after == steps[which] and which % 2) else -1
                moves = [way, -way]
                if on_bar[which] or held[which] or chordal:
                    chord = chords[min(int(notes[which][0] / beats + 1e-6), len(chords) - 1)]
                    moves = sorted((tone - steps[which] for tone in _chord_steps(chord, steps[which] - 4, steps[which] + 4)
                                    if tone != steps[which]), key=lambda move: (abs(move), -move * way))
                for by in moves:
                    trial = list(steps)
                    trial[which] += by
                    if not threes(trial, which):
                        ways.append((which, by))
            # ...and, where it can, without making the tune any wider than it is.
            inside = [(which, by) for which, by in ways if min(steps) <= steps[which] + by <= max(steps)]
            which, by = (inside or ways or [(order[0], 1)])[0]
            at, length, step, weight = notes[which]
            notes[which] = (at, length, step + by, weight)
            moved = True
        for index in range(1, len(notes)):
            at, length, step, weight = notes[index]
            while abs(step - notes[index - 1][2]) > 7:
                step += 7 if step < notes[index - 1][2] else -7
            notes[index] = (at, length, step, weight)
        if not moved:
            break
    return notes


def _late(start: float, length: float, grids: tuple[float, ...], least: float, room: float | None = None) -> float | None:
    """Where something added at the end of a note begins: the latest place on a grid (the first of `grids` that has
    one) that leaves `room` beats before the note's end (one step of the grid, where no room is asked for) and
    `least` beats of the note before it. None where there is no such place."""
    for grid in grids:
        at = math.floor((start + length - (room or grid)) / grid + 1e-6) * grid
        if at - start >= least - 1e-6:
            return at
    return None


def varied(rng: random.Random, line: Line) -> Line:
    """A tune the second time round: the leaps filled in with passing notes, here and there a
    turn on a long note.

    (2026-12-04) What is added begins on the metre's pulses. The passing note took the second half of its note and the
    turn the note's last beat, whatever the metre and wherever the note ended: a dotted quarter was cut into two notes
    of three sixteenths, a waltz's dotted half into two dotted quarters, and a tune's last note, which is three
    quarters of its bar, was turned from a sixteenth after the beat. An added note of an eighth or longer began off
    the eighth-note grid in 230 of 295 first themes in six-eight and 195 of 254 in three-four. Now the passing note
    begins on the latest pulse that leaves its note at least as long as it is (an eighth on, where no pulse does),
    and the turn on the latest pulse that leaves it two eighths. The pulse is the tune's metre's (`theme` says it).

    The take's draws: a tune of `theme`'s is varied from draws of its own, made from its notes, while the take's
    generator gives up what the tune took from it as it was written before that day (`before`). So what a take draws
    after a tune it draws as it did. Any other line is varied from the generator it comes with."""
    out = Line()
    notes = line.notes
    pulse = _pulse(getattr(line, "group", None))
    before = getattr(line, "before", None)
    if before is not None:
        for index, (_, length, step, _) in enumerate(before):
            after = before[index + 1][2] if index + 1 < len(before) else step
            if not (length >= 1.0 and abs(after - step) == 2 and rng.random() < 0.7) and length >= 2.0:
                rng.random()
        rng = random.Random("varied %r" % (notes,))
    for index, (start, length, step, weight) in enumerate(notes):
        after = notes[index + 1][2] if index + 1 < len(notes) else step
        passing = _late(start, length, (pulse, 0.5), length / 2) if length >= 1.0 and abs(after - step) == 2 else None
        turn = _late(start, length, (pulse, 0.5), 1.0, room=1.0) if length >= 2.0 else None
        if passing is not None and rng.random() < 0.7:
            out.notes.append((start, passing - start, step, weight))
            out.notes.append((passing, start + length - passing, (step + after) // 2, weight * 0.85))
        elif turn is not None and rng.random() < 0.5:
            out.notes.append((start, turn - start, step, weight))
            out.notes.append((turn, 0.5, step + 1, weight * 0.8))
            out.notes.append((turn + 0.5, start + length - turn - 0.5, step, weight * 0.85))
        else:
            out.notes.append((start, length, step, weight))
    return out


def decorated(rng: random.Random, line: Line) -> Line:
    """A tune the third time round (2026-11-17, night: at the moments the theme and its first variation took turns, so
    that the third time round was the first again, note for note): its notes on the strong beats where they were, and
    between them what a player adds who knows it well: the next note anticipated in the last eighth of a long one, a
    turn round the longest note at its end, and here and there a passing note in a leap of a third.

    (2026-12-04) What is added begins on the metre's pulses, as in `varied`. The turn's four sixteenths were the last
    beat of the longest note wherever that note ended: a tune's last note is three quarters of its bar, so in
    three-four and six-eight the turn began a sixteenth after the beat; the eighth that anticipates began a sixteenth
    before one; and the passing note cut a dotted quarter into two notes of three sixteenths and a dotted eighth into
    two of a sixteenth and a half. Now the turn fills the last whole pulse-to-pulse beat inside its note and its last
    note lasts until the note did; a note is anticipated only where it ends on an eighth and the next begins there;
    and the passing note begins on the latest pulse, eighth or sixteenth that leaves its note at least as long."""
    out = Line()
    notes = line.notes
    pulse = _pulse(getattr(line, "group", None))
    longest = max(range(len(notes)), key=lambda index: notes[index][1]) if notes else -1
    for index, (start, length, step, weight) in enumerate(notes):
        after = notes[index + 1][2] if index + 1 < len(notes) else None
        joined = after is not None and abs(notes[index + 1][0] - start - length) < 1e-6 and not (start + length) % 0.5
        turn = _late(start, length, (pulse,), 0.5, room=1.0) if index == longest and length >= 1.5 else None
        passing = _late(start, length, (pulse, 0.5, 0.25), length / 2) if after is not None and abs(after - step) == 2 and length >= 0.5 else None
        if turn is not None:
            out.notes.append((start, turn - start, step, weight))
            for number, (off, to) in enumerate(((0.0, step + 1), (0.25, step), (0.5, step - 1), (0.75, step))):
                out.notes.append((turn + off, start + length - turn - off if number == 3 else 0.25, to, weight * (0.85 if number == 0 else 0.8)))
        elif joined and after != step and length >= 1.0 and rng.random() < 0.6:
            out.notes.append((start, length - 0.5, step, weight))
            out.notes.append((start + length - 0.5, 0.5, after, weight * 0.8))
        elif passing is not None and rng.random() < 0.5:
            out.notes.append((start, passing - start, step, weight))
            out.notes.append((passing, start + length - passing, (step + after) // 2, weight * 0.85))
        else:
            out.notes.append((start, length, step, weight))
    return out


def answer(rng: random.Random, fam: Family, chords: list[Chord], tune: Line) -> Line:
    """A slower line under a tune: a note or two to the bar, on the chord, moving the other way
    when the tune moves, an octave or so below it."""
    beats = fam.beats
    line, before = Line(), -3
    tops = [next((step for start, _, step, _ in tune.notes if start >= bar * beats - 1e-6), 0) for bar in range(len(chords))]
    for bar, chord in enumerate(chords):
        choices = _chord_steps(chord, -8, 1)
        rising = bar > 0 and tops[bar] > tops[bar - 1]
        aim = before - 1 if rising else before + 1
        choices = [step for step in choices if step % 7 != tops[bar] % 7] or choices
        step = min(choices, key=lambda each: abs(each - aim))
        if beats >= 4.0 and rng.random() < 0.5:
            other = min(choices, key=lambda each: abs(each - (step + rng.choice((-2, 2)))))
            line.notes.append((bar * beats, beats / 2, step, 0.7))
            line.notes.append((bar * beats + beats / 2, beats / 2, other, 0.65))
            before = other
        else:
            line.notes.append((bar * beats, beats, step, 0.7))
            before = step
    return line


def turned(rng: random.Random, line: Line, chords: list[Chord], beats: float, first: int, last: int) -> Line:
    """A tune with the bars from `first` up to `last` told upside down: their rhythm as it was, each bar from another note of its chord (the same one where there is
    no other near) and its steps the other way, its long notes on the chord."""
    out = Line()
    for bar, chord in enumerate(chords):
        notes = line.cut(bar * beats, (bar + 1) * beats).notes
        if not first <= bar < last or not notes:
            out.notes += [(bar * beats + start, length, step, weight) for start, length, step, weight in notes]
            continue
        on_chord = {step % 7 for step in chord.steps}
        near = [step for step in range(notes[0][2] - 4, notes[0][2] + 5) if step % 7 in on_chord and step != notes[0][2]]
        begins = rng.choice(sorted(near, key=lambda step: (abs(step - notes[0][2]), step))[:2]) if near else notes[0][2]
        for start, length, step, weight in notes:
            told = begins - (step - notes[0][2])
            if length >= 1.0 and told % 7 not in on_chord:
                told += 1 if (told + 1) % 7 in on_chord else -1
            out.notes.append((bar * beats + start, length, told, weight))
    out.notes = _singable(out.notes, beats, chords)
    return out


def retold(rng: random.Random, line: Line, again: Line, adorned: Line, chords: list[Chord], beats: float) -> list[Line]:
    """The ways a theme is told, in the order a song that says it again and again goes through them (Character.grows): as it is; its leaps filled; the same question with
    another answer; as a player adds to it who knows it well; another question with the answer it had; that answer's and that player's together. Each comes home as the first does."""
    bars = len(chords)
    answer, question = turned(rng, line, chords, beats, bars // 2, bars - 1), turned(rng, line, chords, beats, 0, bars // 2 - 1)
    return [line, again, answer, adorned, question, decorated(rng, answer)]


def recast(line: Line, chords: list[Chord], beats: float) -> Line:
    """A tune made to fit other chords than the ones it was written over. Bar by bar it is
    moved the least it can be for the bar's first note to be a note of the new chord (never
    more than a step), and a long note left off the chord moves on to it. What comes out has
    the tune's rhythm and its shape, which is what lets a second theme be sung under the
    first when the story comes to its summit."""
    out = Line()
    firsts: list[int] = []                      # the note each bar begins on: not the same one three bars running
    for bar, chord in enumerate(chords):
        notes = line.cut(bar * beats, (bar + 1) * beats).notes
        if not notes:
            continue
        on_chord = {step % 7 for step in chord.steps}
        moves = [move for move in (0, -1, 1, -2, 2, -3, 3) if (notes[0][2] + move) % 7 in on_chord]
        move = next((each for each in moves if not (len(firsts) >= 2 and notes[0][2] + each == firsts[-1] == firsts[-2])), moves[0])
        firsts.append(notes[0][2] + move)
        for start, length, step, weight in notes:
            step += move
            if length >= 1.0 and step % 7 not in on_chord:
                step += 1 if (step + 1) % 7 in on_chord else -1
            out.notes.append((bar * beats + start, length, step, weight))
    out.notes = _singable(out.notes, beats, chords, widest=None)
    return out


# ---------------------------------------------------------------------------------------------
# The drums: what each groove plays in the theme and at the moment
# ---------------------------------------------------------------------------------------------
# A layer is (sound, where in the bar, how loud) and, optionally, every how many bars. A sound is
# a stroke of the kit, or one of the pitched drums and bells, which play the chord's root.
GROOVES = {
    "none": dict(theme=[], moment=[], roll=None, hit=None),
    "sparkle": dict(theme=[("ting", "down", .35, 4)], moment=[("ting", "groups", .4), ("tamb", "offs", .3)], roll="shake", hit="ting"),
    "stately": dict(theme=[("timpani", "down", .45, 2)],
                    moment=[("timpani", "groups", .8), ("boom", "down", .8), ("snare", "back", .45), ("crash", "down", .7, 4)],
                    roll="timpani", hit="crash"),
    "march": dict(theme=[("snare", "pulses", .4), ("snare", "last", .35), ("boom", "down", .55, 2)],
                  moment=[("snare", "gallop", .6), ("boom", "groups", .8), ("crash", "down", .7, 4), ("timpani", "groups", .7)],
                  roll="snare", hit="crash"),
    "jig": dict(theme=[("tamb", "groups", .5), ("tamb", "offs", .3), ("clack", "back", .4)],
                moment=[("tamb", "pulses", .6), ("boom", "groups", .6), ("clack", "back", .6), ("jingle", "halves", .3)],
                roll="tamb", hit="crash"),
    "claps": dict(theme=[("clack", "back", .5), ("shake", "pulses", .3), ("boom", "down", .45)],
                  moment=[("clack", "back", .7), ("boom", "groups", .65), ("tamb", "halves", .45)], roll="tamb", hit="crash"),
    "waltz": dict(theme=[("ting", "down", .3, 2), ("tamb", "offs", .3)],
                  moment=[("boom", "down", .5), ("tamb", "offs", .5), ("ting", "down", .4)], roll="tamb", hit="ting"),
    "reel": dict(theme=[("snare", "halves", .3), ("boom", "down", .5), ("clack", "back", .45)],
                 moment=[("snare", "halves", .5), ("boom", "groups", .7), ("clack", "back", .6), ("tamb", "pulses", .4)],
                 roll="snare", hit="crash"),
    "sleigh": dict(theme=[("jingle", "pulses", .35), ("ting", "down", .3, 2)],
                   moment=[("jingle", "halves", .4), ("ting", "groups", .4), ("tamb", "back", .35)], roll="jingle", hit="ting"),
    "ride": dict(theme=[("snare", "gallop", .35), ("boom", "groups", .5)],
                 moment=[("snare", "gallop", .6), ("boom", "groups", .8), ("timpani", "groups", .7), ("crash", "down", .7, 4)],
                 roll="snare", hit="crash"),
    "dirge": dict(theme=[("great drum", "down", .5, 2), ("timpani", "mid", .3, 4)],
                  moment=[("great drum", "down", .9), ("timpani", "groups", .75), ("crash", "down", .75, 4), ("snare", "last", .4)],
                  roll="timpani", hit="crash"),
    "tick": dict(theme=[("tick", "pulses", .3), ("ting", "down", .25, 4)],
                 moment=[("tick", "pulses", .45), ("tamb", "offs", .3), ("ting", "down", .4, 2)], roll=None, hit="ting"),
    "bones": dict(theme=[("castanet", "offs", .45), ("block", "pulses", .3), ("timpani", "down", .4, 2)],
                  moment=[("castanet", "halves", .5), ("boom", "groups", .7), ("snare", "back", .55), ("timpani", "groups", .7),
                          ("crash", "down", .7, 4)], roll="snare", hit="crash"),
    "caravan": dict(theme=[("deep", "down", .6), ("high", "offs", .4), ("low", "mid", .5), ("jingle", "pulses", .3)],
                    moment=[("deep", "groups", .75), ("high", "halves", .45), ("low", "back", .6), ("tamb", "pulses", .45),
                            ("bell", "down", .4, 2)], roll="high", hit="crash"),
    "darbuka": dict(theme=[("deep", "three", .65), ("high", "ands", .4), ("clack", "back", .45)],
                    moment=[("deep", "three", .8), ("high", "halves", .5), ("clack", "back", .6), ("tamb", "pulses", .45),
                            ("taiko", "down", .7)], roll="high", hit="crash"),
    "heat": dict(theme=[("shake", "pulses", .25), ("deep", "down", .4, 2)],
                 moment=[("shake", "halves", .3), ("deep", "down", .5), ("high", "back", .35)], roll="shake", hit="ting"),
    "war camp": dict(theme=[("deep", "groups", .55), ("mute", "offs", .4)],
                     moment=[("taiko", "groups", .85), ("deep", "three", .75), ("mute", "halves", .5), ("crash", "down", .7, 4),
                             ("timpani", "down", .7)], roll="taiko", hit="crash"),
    "canopy": dict(theme=[("conga", "offs", .45), ("conga low", "groups", .5), ("shake", "halves", .3), ("block", "back", .35)],
                   moment=[("conga", "halves", .5), ("conga low", "groups", .65), ("shake", "halves", .4), ("block", "three", .5),
                           ("deep", "down", .6)], roll="conga", hit="crash"),
    "rain": dict(theme=[("shake", "halves", .22), ("block low", "mid", .3, 2)],
                 moment=[("shake", "halves", .3), ("conga low", "groups", .4), ("block", "back", .35)], roll="shake", hit="ting"),
    "hunt": dict(theme=[("deep", "groups", .55), ("block low", "offs", .4), ("guiro", "mid", .35, 2)],
                 moment=[("taiko", "groups", .8), ("deep", "pulses", .6), ("block", "halves", .45), ("crash", "down", .6, 4)],
                 roll="taiko", hit="crash"),
    "bog": dict(theme=[("guiro", "back", .4), ("block low", "groups", .4), ("shake", "pulses", .25)],
                moment=[("deep", "groups", .6), ("guiro", "back", .5), ("block", "offs", .45), ("shake", "halves", .3)],
                roll="shake", hit="crash"),
    "anvil": dict(theme=[("ting", "back", .7), ("boom", "down", .6), ("taiko", "mid", .5, 2)],
                  moment=[("ting", "back", .9), ("taiko", "pulses", .75), ("boom", "groups", .85), ("snare", "gallop", .5),
                          ("crash", "down", .75, 4), ("timpani", "groups", .7)], roll="taiko", hit="crash"),
    "courtly": dict(theme=[("tamb", "back", .3), ("ting", "down", .25, 4)],
                    moment=[("tamb", "pulses", .4), ("ting", "down", .4, 2), ("boom", "down", .4)], roll="tamb", hit="ting"),
    "thunder": dict(theme=[("great drum", "down", .6, 2), ("timpani", "gallop", .45), ("crash2", "down", .4, 4)],
                    moment=[("great drum", "groups", .9), ("timpani", "gallop", .7), ("snare", "halves", .5), ("crash", "down", .8, 2)],
                    roll="timpani", hit="crash"),
    "battle": dict(theme=[("snare", "gallop", .5), ("boom", "groups", .7), ("timpani", "down", .6)],
                   moment=[("snare", "halves", .6), ("boom", "pulses", .8), ("timpani", "gallop", .75), ("crash", "down", .8, 2)],
                   roll="snare", hit="crash"),
    "war drums": dict(theme=[("taiko", "gallop", .6), ("deep", "groups", .7), ("mute", "offs", .45)],
                      moment=[("taiko", "halves", .75), ("deep", "pulses", .8), ("timpani", "groups", .75), ("crash", "down", .8, 2),
                              ("clack", "back", .5)], roll="taiko", hit="crash"),
    "colossus": dict(theme=[("great drum", "groups", .8), ("taiko", "three", .6), ("church bell", "down", .5, 2)],
                     moment=[("great drum", "groups", .95), ("taiko", "halves", .7), ("timpani", "gallop", .75),
                             ("crash", "down", .85, 2), ("snare", "back", .6), ("church bell", "down", .6)],
                     roll="timpani", hit="crash"),
    # The band's kit.
    "rock": dict(theme=[("boom", "kick", .85), ("snare", "back", .8), ("hat", "halves", .45)],
                 moment=[("boom", "kick busy", .95), ("snare", "back", .95), ("hat open", "pulses", .5), ("crash", "down", .8, 4)],
                 roll="snare", hit="crash"),
    "half rock": dict(theme=[("boom", "down", .9), ("snare", "mid", .85), ("hat", "pulses", .45)],
                      moment=[("boom", "kick busy", .95), ("snare", "mid", .95), ("ride", "pulses", .5), ("crash", "down", .85, 2),
                              ("tom low", "last", .7)], roll="tom", hit="crash"),
    "rock ride": dict(theme=[("boom", "pulses", .8), ("snare", "back", .8), ("hat", "halves", .45)],
                      moment=[("boom", "pulses", .9), ("snare", "back", .95), ("ride", "halves", .5), ("crash", "down", .85, 2)],
                      roll="snare", hit="crash"),
    "tavern rock": dict(theme=[("boom", "kick", .65), ("clack", "back", .6), ("tamb", "halves", .35)],
                        moment=[("boom", "kick busy", .75), ("snare", "back", .7), ("tamb", "halves", .45), ("hat open", "pulses", .35)],
                        roll="tamb", hit="crash"),
    "tom rock": dict(theme=[("boom", "kick", .8), ("tom low", "halves", .5), ("snare", "back", .7)],
                     moment=[("boom", "kick busy", .9), ("tom", "halves", .6), ("tom low", "pulses", .6), ("snare", "back", .9),
                             ("crash", "down", .8, 4)], roll="tom low", hit="crash", fill="snare"),
    "anvil rock": dict(theme=[("boom", "kick", .85), ("snare", "back", .7), ("ting", "back", .8), ("hat", "pulses", .4)],
                       moment=[("boom", "kick busy", .95), ("snare", "back", .9), ("ting", "back", .95), ("hat open", "pulses", .45),
                               ("crash", "down", .8, 4)], roll="snare", hit="crash"),
    "desert rock": dict(theme=[("boom", "kick", .8), ("snare", "back", .75), ("high", "ands", .45), ("jingle", "pulses", .3)],
                        moment=[("boom", "kick busy", .9), ("snare", "back", .9), ("high", "halves", .45), ("hat open", "pulses", .45),
                                ("crash", "down", .8, 4)], roll="high", hit="crash"),
    "brushes": dict(theme=[("clack", "back", .35), ("hat", "pulses", .25)], moment=[("clack", "back", .5), ("hat", "halves", .3),
                    ("boom", "down", .5)], roll=None, hit="ting"),
    # (what a drummer with brushes in hand plays for "brushes": the snare swept on every beat and tapped on the backbeat, 2026-11-24)
    "swept": dict(theme=[("swish", "pulses", .75), ("snare", "back", .6), ("hat", "pulses", .35)],
                  moment=[("swish", "pulses", .85), ("snare", "back", .75), ("hat", "halves", .4), ("boom", "kick", .6)], roll="snare", hit="ting"),
    "shuffle": dict(theme=[("boom", "kick", .7), ("clack", "back", .6), ("hat", "pulses", .4)],
                    moment=[("boom", "kick busy", .8), ("snare", "back", .8), ("hat open", "groups", .45), ("hat", "pulses", .4),
                            ("crash", "down", .7, 4)], roll="snare", hit="crash"),
    # (2026-11-23, night, for the third round's dark songs: of the band's 383 songs all but a handful keep time on the same four figures. The
    # stomp: every beat on the kick with claps on two and four; the train: a snare galloping under the side stick; the march to the
    # gallows: a slow drum corps, the snare's figure under a low tom; the toms low: the low tom's gallop where the hat would be.)
    "swamp stomp": dict(theme=[("boom", "pulses", .75), ("clack", "back", .6), ("shake", "halves", .3)],
                        moment=[("boom", "pulses", .9), ("snare", "back", .9), ("tamb", "pulses", .4), ("hat open", "groups", .45),
                                ("crash", "down", .75, 4)], roll="snare", hit="crash"),
    "train": dict(theme=[("boom", "pulses", .65), ("clack", "gallop", .4), ("tamb", "back", .4)],
                  moment=[("boom", "pulses", .85), ("snare", "gallop", .6), ("hat open", "pulses", .4), ("crash", "down", .75, 4)],
                  roll="snare", hit="crash"),
    "gallows march": dict(theme=[("boom", "groups", .8), ("snare", "gallop", .4), ("tom low", "last", .55)],
                          moment=[("boom", "groups", .95), ("snare", "gallop", .65), ("tom low", "pulses", .55), ("crash", "down", .85, 2)],
                          roll="snare", hit="crash"),
    "black toms": dict(theme=[("boom", "down", .85), ("tom low", "gallop", .5), ("snare", "mid", .75)],
                       moment=[("boom", "kick busy", .95), ("tom low", "gallop", .6), ("tom", "offs", .5), ("snare", "mid", .95),
                               ("crash", "down", .85, 2)], roll="tom low", hit="crash", fill="snare"),
    "drip": dict(theme=[("block", "down", .3, 3), ("great drum", "down", .4, 4)],
                 moment=[("block", "mid", .3, 2), ("great drum", "down", .55, 2), ("tick", "back", .2)], roll=None, hit=None),
}
CHANNELS = ("texture", "lead", "rhythm", "drums", "bass")
# Instruments that are there to hold chords and can carry a tune as well: who a second theme
# may be given to when the leads are all of a kind.
SINGERS = ("rock organ", "organ", "accordion", "choir", "oohs", "harmonica", "bagpipe", "pipe drone", "shenai", "pan flute")
# A section of an orchestra plays one note at a time. A chord for the strings is therefore a
# line for each section, not a block: who takes which note, from the bottom up, by how many
# notes the chord has. (The second violins are the violins again, on a part of their own.)
DESKS = {
    "strings": {2: (("celli", ""), ("violas", "")), 3: (("celli", ""), ("violas", ""), ("violins", "")),
                4: (("celli", ""), ("violas", ""), ("violins", " seconds"), ("violins", ""))},
    "strings slow": {2: (("celli slow", ""), ("violas", "")), 3: (("celli slow", ""), ("violas", ""), ("violins slow", "")),
                     4: (("celli slow", ""), ("violas", ""), ("violins slow", " seconds"), ("violins slow", ""))},
}
# The sorts of ground each character's music was written for (atlas.SETTINGS), finer than its kinds of place (2026-11-16,
# played: "make sure by tomorroow morning we have granularity in locations on all the kinds"). The player prefers, among
# pieces for the same kind of place, those written for the ground the player stands on. Music for a moment (a cave, an
# inn, the night, a storm, a fight, a town) is for the moment, not the ground: it has none.
SETTINGS_OF: dict[str, tuple[str, ...]] = {
    # The gritty and the dark (2026-11-23).
    "black squall": ("road", "heights"), "hail of iron": ("heights", "works"), "gallows row": ("settlement", "graves"),
    "cutpurse alley": ("settlement", "works"), "cutthroat tavern": ("settlement",), "last drink": ("settlement", "graves"),
    "wolf watch": ("woods", "wastes"), "mercenary fire": ("road", "fields"), "ruined quarter": ("ruins", "settlement"),
    "occupied city": ("fort", "settlement"), "plague gale": ("water", "graves"), "cinder storm": ("wastes", "works"),
    "condemned inn": ("settlement", "graves"), "bivouac of bone": ("wastes", "graves"),
    # The second round's, led low (the same evening).
    "black procession": ("graves", "ruins"), "wreckers reef": ("water", "heights"), "leech mire": ("water", "woods"),
    "usurpers hall": ("fort", "ruins"), "bone wood": ("woods", "graves"), "iron column": ("road", "fort"),
    "ashen pilgrim": ("wastes", "sacred"), "shadow council": ("sacred", "ruins"), "hungering wood": ("woods", "water"),
    "black keel": ("water", "wastes"), "widows walk": ("graves", "settlement"), "grave hours": ("graves", "fort"),
    # The third round's (the night of the same day).
    "rogues quarter": ("settlement",), "headsmans square": ("settlement", "fort"), "cathedral ward": ("settlement", "sacred"),
    "last orders": ("settlement",), "smoke den": ("settlement",), "pit fighters": ("settlement", "works"),
    "whetstone fire": ("road", "fort"), "deserters camp": ("woods", "wastes"), "leaden sky": ("heights", "wastes"),
    "drowning ride": ("road", "water"), "beggars court": ("settlement",), "smelter ward": ("works", "settlement"),
    "sunken harbour": ("water", "settlement"), "warband halt": ("wastes", "heights"), "gravediggers rest": ("graves", "fields"),
    "black tap": ("settlement",), "confessors table": ("sacred", "settlement"), "marrow road": ("graves", "road"),
    "kelp chapel": ("water", "sacred"), "hoarfrost host": ("heights", "ruins"),
    # The fourth round's (the same night).
    "graveyard shift": ("graves", "settlement"), "black heath": ("wastes", "woods"), "watch on the wall": ("fort", "heights"),
    "drowned shaft": ("works", "water"), "spider vault": ("woods", "graves"), "echo forge": ("works", "heights"),
    "press gang": ("water", "settlement"), "bone caravan": ("wastes", "road"), "hollow moon": ("sacred", "woods"), "fever swamp": ("water", "woods"),
    # The fifth round's (the same night).
    "blackwater waltz": ("water", "ruins"), "gallows jig": ("graves", "heights"), "crooked mile": ("road", "fields"), "five black kings": ("fort", "ruins"),
    "high noon cairn": ("wastes", "road"), "hearse shuffle": ("graves", "settlement"), "engine of ruin": ("works", "wastes"),
    "glass tide": ("water", "sacred"), "blood gallop": ("fields", "road"), "colossal tread": ("heights", "ruins"),
    "alchemists row": ("settlement", "works"), "bonemongers": ("settlement", "graves"), "iron market": ("settlement", "works"),
    "thunderhead": ("heights", "fields"), "black hail": ("wastes", "heights"), "jesters cellar": ("settlement", "fort"), "gin alley": ("settlement",),
    "outriders fire": ("road", "wastes"), "bone fire": ("woods", "wastes"), "wardens lantern": ("fort", "settlement"),
    "cardsharps den": ("settlement",), "wake house": ("settlement", "graves"), "mutineers hold": ("water", "settlement"),
    "quarantine gate": ("settlement", "fort"), "wreckage quay": ("water", "settlement"), "ash ward": ("settlement", "works"),
    "last redoubt": ("fort", "heights"), "tide of teeth": ("water",), "burnt orchard": ("fields", "ruins"), "hour of wolves": ("woods", "wastes"),
    # The seventh round's (2026-11-24, night).
    "tanners yard": ("settlement", "works"), "knife guild": ("settlement", "fort"), "coal exchange": ("settlement", "works"), "rainmakers drum": ("fields", "wastes"),
    "squall line": ("water", "heights"), "back stairs": ("settlement",), "drovers rest": ("settlement", "road"), "scavengers camp": ("wastes", "graves"),
    "bone mill": ("works", "graves"), "tithe collectors": ("road", "settlement"), "smugglers run": ("water", "road"), "avalanche": ("heights",),
    "glass furnace": ("wastes", "works"), "salt market": ("settlement", "water"), "debtors prison": ("settlement", "fort"), "foundry gate": ("settlement", "works"),
    "drowned bells": ("water", "ruins"), "sand wall": ("wastes",), "poachers fire": ("woods", "fields"), "gallows ale": ("settlement", "graves"),
    "mourning court": ("fort", "settlement"), "leech road": ("water", "road"), "wreckers light": ("water", "heights"), "blind oracle": ("sacred", "ruins"),
    "black harvest": ("fields", "graves"), "vulture court": ("wastes", "ruins"),
    # The eighth round's (2026-11-25).
    "rain alley": ("settlement",), "informers walk": ("settlement", "water"), "last tram": ("settlement", "road"), "moonshine hollow": ("heights", "woods"), "blood feud": ("heights", "fields"),
    "graveside picking": ("graves", "woods"), "executioners parade": ("settlement", "fort"), "forlorn charge": ("fields", "fort"), "black regiment": ("road", "heights"),
    # The ninth round's (the same night).
    "skittle alley": ("settlement",), "masked supper": ("settlement", "fort"), "steeple lightning": ("settlement", "sacred"), "hull breach": ("water", "heights"), "drowned nave": ("water", "ruins"),
    "clockwork deep": ("ruins", "heights"), "auction block": ("settlement",), "prizefighters fire": ("road", "fort"), "burnt harvest": ("fields", "graves"), "harbour chain": ("water", "settlement"),
    "side show": ("settlement",), "ship breakers": ("water", "settlement"), "plague cloister": ("sacred", "settlement"), "lampblack lane": ("settlement", "sacred"),
    "reed cutters rest": ("water", "settlement"), "singing bowl": ("sacred", "settlement"), "drum vigil": ("wastes", "woods"), "silk tent": ("wastes", "road"),
    "thunder battery": ("fort", "heights"), "kings graves": ("graves", "fort"),
    # The eleventh round's (the same day).
    "fish quay": ("water", "settlement"), "coopers cellar": ("settlement",), "dust bowl": ("fields", "wastes"), "sewer chase": ("ruins", "settlement"), "prospectors camp": ("wastes", "heights"),
    "revival tent": ("settlement", "road"), "runaway wagon": ("road", "heights"), "bear pit": ("settlement", "fort"), "sleeping giant": ("heights", "sacred"), "powder magazine": ("fort", "settlement"),
    "waterless march": ("wastes", "road"), "fever caravanserai": ("settlement", "wastes"), "clan feud": ("settlement", "heights"), "peat wake": ("water", "graves"),
    "widows parlour": ("settlement",), "sleepless ward": ("settlement", "graves"), "war chiefs gate": ("fort", "wastes"), "reef gale": ("water", "woods"), "bell foundry": ("works", "ruins"),
    "hunters moon": ("woods", "heights"),
    # The twelfth round's (the same day).
    "stokers mess": ("works", "settlement"), "stilt market": ("water", "settlement"), "lee shore": ("water",), "oubliette": ("ruins", "fort"), "flagellants row": ("settlement", "sacred"),
    "strikers picket": ("works", "settlement"), "ratcatchers arms": ("settlement",), "levee break": ("water", "fields"), "charcoal burners": ("woods", "fields"),
    "beak doctors": ("settlement", "road"),
    "torn canvas": ("fields", "settlement"), "ossuary stair": ("graves", "ruins"), "sappers trench": ("fort", "wastes"), "whalers hall": ("water", "settlement"),
    "night office": ("sacred", "heights"), "dyers quarter": ("settlement", "works"), "beast pens": ("fort", "ruins"), "moor gale": ("heights", "fields"),
    "lamplighters round": ("settlement", "road"), "ferrymans landing": ("water", "settlement"),
    # The thirteenth round's (the same evening).
    "tinkers camp": ("road", "fields"), "customs house": ("water", "settlement"), "hog market": ("settlement", "fields"), "blind tiger": ("settlement",), "swampers hour": ("settlement",),
    "rune road": ("road", "sacred"), "sirocco": ("wastes", "road"), "crimp house": ("water", "settlement"), "flooded archive": ("ruins", "water"), "slow cortege": ("graves", "road"),
    "gong smiths": ("settlement", "works"), "cold stars": ("wastes", "road"), "winter pier": ("water", "settlement"), "counting house": ("settlement", "works"),
    "barrow frost": ("graves", "heights"), "garrison mess": ("fort", "settlement"), "white squall": ("water", "heights"), "pilgrims shelter": ("road", "sacred"),
    "lantern teahouse": ("settlement",), "monsoon gongs": ("woods", "water"),
    # The fourteenth round's (2026-11-26).
    "sextons snug": ("sacred", "settlement"), "pawnbrokers row": ("settlement", "works"), "cloudburst riot": ("settlement", "water"), "sump gallery": ("works", "water"),
    "scarecrow lane": ("fields", "road"), "wreckers cove": ("water", "wastes"), "ravens masque": ("settlement", "fort"), "undertow": ("water", "road"), "gibbet hill": ("heights", "graves"),
    "salt pan": ("wastes", "road"),
    "sealers town": ("water", "settlement"), "caravan halt": ("road", "wastes"), "sin eaters supper": ("settlement", "graves"), "ghost train": ("settlement", "ruins"),
    "bog iron road": ("road", "water"), "tocsin": ("sacred", "heights"), "conquerors avenue": ("settlement", "road"), "water clock": ("sacred", "settlement"), "kelp burners": ("water", "wastes"),
    "hop poles": ("fields", "road"),
    "barroom blues": ("settlement",), "dwarf hall": ("settlement", "heights"), "road camp": ("road", "woods"),
    "midnight ride": ("road",), "downpour run": ("road",), "field storm": ("fields",), "monsoon": ("woods", "water"),
    "witch storm": ("graves", "woods"),
    "hill country": ("heights", "road"), "harvest boogie": ("fields", "settlement"), "iron vow": ("heights",),
    "free company": ("road", "fields"),
    # The rest of Knight Rock's (2026-11-18: "make sure all our new location, song switch, signal stuff, persists across
    # all genres": 23 of its characters had no ground, so the player's preference for the piece written for the ground
    # underfoot never reached them).
    "open road": ("road", "fields"), "banner ride": ("road", "fields"), "black chapel": ("graves", "sacred"),
    "lantern walk": ("woods", "road"), "sand rider": ("wastes", "road"), "oasis shuffle": ("water", "wastes"),
    "jungle stomp": ("woods",), "forge anthem": ("works", "heights"), "moon glade": ("woods", "sacred"),
    "mountain stomp": ("heights",), "tavern rock": ("settlement",), "storm rider": ("road", "heights"),
    "battle cry": ("fields", "fort"), "war machine": ("works", "fort"), "dragon": ("heights", "ruins"),
    "night watch": ("fort", "settlement"), "deep mine": ("works",), "campfire": ("road", "woods"),
    "bayou boogie": ("water", "woods"), "sea dog": ("water",), "frost hammer": ("heights", "works"),
    "glow cave": ("water",), "low tunnel": ("works", "ruins"),
    # ...and the Warcraft characters that had none (the same day): the inns, caves, storms, fights, bosses and towns.
    "tavern": ("settlement",), "hearth": ("settlement",), "cavern": ("heights", "works"), "crystal cave": ("water", "sacred"),
    "tempest": ("fields", "heights"), "skirmish": ("fields", "road"), "warband": ("wastes", "fort"),
    "unquiet dead": ("graves", "ruins"), "titan": ("ruins", "heights"), "wild hunt": ("woods",), "blizzard": ("heights",),
    "dread lord": ("ruins", "graves"), "wild king": ("woods", "ruins"), "alliance town": ("settlement", "fort"),
    "town square": ("settlement",), "battleground": ("fields", "fort"), "siege line": ("fort", "fields"),
    "market square": ("settlement",), "royal march": ("settlement", "fort"), "warlord": ("fort", "ruins"), "banner war": ("fields", "fort"),
    "deep tide": ("water",), "fallen crusade": ("ruins", "sacred"), "bog beast": ("water",), "sea king": ("water",),
    "sea storm": ("water",), "frost wyrm": ("heights", "ruins"), "whiteout": ("heights",),
    "village dance": ("settlement", "fields"), "morning fields": ("fields",), "riverside waltz": ("water", "fields"),
    "long road home": ("road", "fields"), "highland reel": ("heights", "settlement"), "snowfall": ("heights", "woods"),
    "mountain pass": ("heights", "road"), "moorland ride": ("heights", "road"), "requiem": ("graves", "sacred"),
    "music box": ("ruins", "settlement"), "danse macabre": ("graves", "woods"), "moonlit graves": ("graves",),
    "caravan": ("road", "settlement"), "mirage": ("wastes",), "sun anvil": ("wastes", "heights"), "sandstorm ride": ("wastes", "road"),
    "canopy": ("woods",), "river spirits": ("water", "woods"), "prowl": ("woods",), "swamp fever": ("water", "woods"),
    "the forge": ("works",), "ash march": ("wastes", "road"), "embers": ("works", "settlement"), "lava fields": ("wastes",),
    "court dance": ("settlement", "fort"), "coronation": ("fort", "sacred"), "city gates": ("settlement", "fort"),
    "cathedral": ("sacred",), "moonwell": ("sacred", "water", "woods"), "fireflies": ("woods", "water"), "ancient ruins": ("ruins",),
    "twilight forest": ("woods",), "sea shanty": ("water", "settlement"), "elven hymn": ("sacred", "woods"),
    "dwarven hall": ("fort", "works", "heights"), "plague wind": ("fields", "ruins", "graves"), "oasis dance": ("water", "settlement"),
    "troll drums": ("woods", "ruins"), "frost giant": ("heights", "ruins"), "pilgrim road": ("road",), "forge song": ("works", "settlement"),
    "bazaar": ("settlement",), "drowned bell": ("water", "ruins"),
    "shadowed wood": ("woods",), "fallen farmstead": ("fields", "ruins"), "border keep": ("fort", "road"),
    "rain on the roof": ("settlement", "fields"), "forsaken parlour": ("ruins", "settlement"), "witch hollow": ("woods", "water"),
    "spirit grove": ("woods", "sacred"), "barrow kings": ("graves", "heights"), "cliffside wind": ("heights", "water"),
    "dark ritual": ("sacred",), "savanna": ("wastes", "fields"), "temple steps": ("sacred",), "night market": ("settlement",),
    "high pasture": ("heights", "fields"), "orchard morning": ("fields",), "sunset hills": ("heights", "fields"),
    "lakeside reverie": ("water",), "harvest home": ("fields", "settlement"),
    "frozen lake": ("water", "heights"), "snowbound pines": ("woods", "heights"), "misty lake": ("water",), "wisp wood": ("woods",),
    "dark road": ("road",), "buried tomb": ("ruins", "graves", "wastes"), "desert shrine": ("sacred", "wastes"),
    "jungle cliffs": ("heights", "woods", "water"), "jungle camp": ("settlement", "woods"), "jungle temple": ("sacred", "ruins"),
    "volcano peak": ("heights", "wastes"), "harbour town": ("water", "settlement"), "royal gardens": ("fields", "sacred"),
    "shadow glade": ("woods", "sacred"), "moon peak": ("heights", "sacred"), "flooded mill": ("water", "fields", "ruins"),
    "stone circle": ("sacred", "heights", "fields"),
    # The night is a place now ("night should feel like night"), and its music has its ground too.
    "lullaby": ("fields", "settlement"), "nocturne": ("woods", "graves"), "desert night": ("wastes",),
    "starlit meadow": ("fields", "heights"), "owl wood": ("woods",), "moonlit shore": ("water",), "village asleep": ("settlement",),
    "frost night": ("heights", "water"), "jungle night": ("woods", "water"), "grave watch": ("graves", "sacred"),
    "ember night": ("works", "wastes"), "moon choir": ("sacred", "woods"),
    # Caves and inns have their ground too ("Dont forget caves inns pvp ect"): a mine's music in a mine, a crypt's in a crypt.
    "old mine": ("works", "heights"), "kobold tunnels": ("works",), "crypt": ("graves", "sacred"), "sea grotto": ("water",),
    "lava tube": ("wastes", "works"), "bandit hideout": ("ruins", "road"), "frozen cavern": ("heights", "water"),
    "spider den": ("woods", "ruins"), "glowworm grotto": ("water", "woods"),
    "harbour saloon": ("water", "settlement"), "caravanserai": ("road", "wastes"), "lamplit inn": ("settlement", "graves"),
    "elven rest": ("woods", "sacred"), "drinking song": ("heights", "settlement"), "fireside": ("fields", "settlement"),
    # A camp is out of doors, so its ground counts as a walk's does (2026-11-17, with the second camps).
    "watchfire": ("fields", "road"), "still hunt": ("woods", "wastes"), "uneasy vigil": ("graves", "ruins"),
    "shepherds rest": ("fields", "heights"), "fen fire": ("water", "woods"), "oasis embers": ("wastes", "water", "road"),
    "crows rest": ("heights", "graves", "fields"),
    "bog lights": ("water", "woods"), "grey fen": ("water", "ruins"), "sea breeze": ("water", "settlement"), "salt road": ("water", "road", "heights"),
    "lighthouse": ("water",), "ice fields": ("heights", "fields"), "white waste": ("heights", "wastes"),
    "frog chorus": ("water", "woods"), "bog inn": ("water", "settlement"), "drowned grotto": ("water",), "reed fire": ("water", "fields"),
    "sailors rest": ("water", "settlement"), "tide cave": ("water",), "driftwood fire": ("water",), "aurora": ("heights", "fields"),
    "mead hall": ("heights", "settlement"), "ice cave": ("heights", "water"), "frost camp": ("heights",),
    # (2026-12-04, the fifteenth round, the house band's own.)
    "rust furrow": ("fields", "road"), "tar harbour": ("water", "settlement"), "slag pit": ("works",),
}


def settings_of(character: Character) -> tuple[str, ...]:
    return SETTINGS_OF.get(character.name, ())


# A rock band's lead plays the blues: the minor pentatonic of the key over its major chords, as the riff bands of the
# late seventies did (2026-11-16, night: "acdc for knight rock"). A note off it goes to the nearest note on it.
BLUES = (0, 3, 5, 7, 10)


def harp_bends(notes: list[Note], key: Key, bpm: float, seed: int) -> list[tuple[float, float]]:
    """A harmonica solo's bends (HARP_BENDS) as "bend" marks, (beat, semitones off the note), from its notes as played: a
    note let go up onto (from a whole tone under the key note, a half under the major third or the fifth, a quarter under
    a minor third), or a sentence's long last note falling away and set right in the rest after it."""
    rng = random.Random(seed)
    let_go = 0.09 * bpm / 60.0                             # beats: a bend let go over 90 ms
    minor = MODES[key.mode][2] == 3
    under = {0: 2.0, 7: 1.0, 3 if minor else 4: 0.5 if minor else 1.0}
    played = sorted(notes, key=lambda note: note.start)
    out: list[tuple[float, float]] = []
    for index, note in enumerate(played):
        later = played[index + 1].start if index + 1 < len(played) else note.start + note.length + 4.0
        end = note.start + note.length
        by = under.get((note.pitch - key.tonic) % 12)
        if by and note.length >= 0.5 and rng.random() < 0.5:
            # (held in tune up to the note, so that the wheel jumps down in the breath before it, not across the note before)
            out += [(note.start - 0.02, 0.0), (note.start - 0.01, -by), (note.start + min(let_go, note.length / 2), 0.0)]
        elif note.length >= 1.5 and later - end >= 0.5 and rng.random() < 1 / 3:
            back = end + 0.8 * (later - end)                # set right in the rest, when the note has died away
            out += [(end - 0.5, 0.0), (end, -1.0), (back, -1.0), (back + 0.01, 0.0)]
    return out


def guitar_solo(rng: random.Random, tune: Line, bars: int, beats: float, pulse: float, bpm: float, chords: list[Chord],
                mode: str, low: int, high: int, two: bool = True, harp: bool = False) -> Line:
    """A guitar solo over `bars` bars, in scale steps of the key: sung, not shredded. ("i want fucking guitar solos in my
    knight rock, study eddie vedder and pearl jam"; of the first one, all runs and bends under a wah rocked from end to
    end: "all wammy no chill", "thats not a guitar solo thats a solo effect track", "do better", 2026-11-18.)

    The way Mike McCready plays a slow Pearl Jam song ("Yellow Ledbetter", after Hendrix's "Little Wing") and the way a
    singer phrases: sentences of two bars, each ending on a note held over its chord and a breath before the next. Its
    first words are the tune's own opening; they are answered, then carried higher; a held note is now and then doubled a
    third below; the figures grow shorter as it builds, one quick run near the top, the highest note held long, and the
    tune's opening again to come home on the key note. A note on a strong beat is a note of the chord under it. In the
    key's own five notes: the major pentatonic in a major key, the minor in a minor one. `low` and `high` are the lowest
    and highest steps the guitar should go to.

    Whoever leads the band takes it (MOST_SOLOS: a fiddle, a mandolin, a harmonica, a whistle as well as the lead guitar);
    `two` is whether that player can sound two notes at once (a whistle cannot: no double stops, octaves or doubled
    notes). Each solo is its own (ORIGINAL_SOLOS, 2026-11-19: "and they should be original each time"): its figures drawn
    from ten, where they fall among its sentences, and its own way through each figure."""
    bright = MODES[mode][2] == 4 and MODES[mode][1] == 2
    five = (0, 1, 2, 4, 5) if bright else (0, 2, 3, 4, 6)
    span = 2 * beats
    fast = 0.25 if bpm <= (150 if pulse == 1.0 else 120) else 0.5
    # A harp player's flurries (HARP_FLURRIES): its runs and its warbles in thirty-seconds where the song is slow; its tongued
    # notes and its sung sentences as a guitar's.
    quick = 0.125 if harp and HARP_FLURRIES and pulse == 1.0 and bpm <= 110 else fast
    out: list[tuple[float, float, int, float]] = []

    def snap(step: int) -> int:
        for move in (0, -1, 1, -2, 2):
            if (step + move) % 7 in five:
                return step + move
        return step

    def up(step: int, count: int = 1) -> int:
        """The note of the five `count` notes above."""
        for _ in range(count):
            step += 1
            while step % 7 not in five:
                step += 1
        return step

    def down(step: int, count: int = 1) -> int:
        for _ in range(count):
            step -= 1
            while step % 7 not in five:
                step -= 1
        return step

    def chord_at(at: float) -> Chord:
        return chords[min(max(int(at // beats + 1e-6), 0), len(chords) - 1)]

    def tone(step: int, at: float, under: int | None = None) -> int:
        """The note of the chord sounding at `at` nearest to `step`, one of the five where one is (and none over `under`)."""
        held = {each % 7 for each in chord_at(at).steps}
        roof = min(high, under if under is not None else high)
        found = [each for each in range(step - 7, step + 5) if each % 7 in held and low <= each <= roof]
        found = [each for each in found if each % 7 in five] or found
        if not found:
            return snap(min(step, roof))
        return min(found, key=lambda each: (abs(each - step), each))

    def keep(step: int) -> int:
        while step > high:
            step -= 7
        while step < low:
            step += 7
        return step

    def fit(rhythm: list[tuple[float, float]]) -> list[tuple[float, float]]:
        """A rhythm written for two bars of four, laid over two bars of this metre on its eighths."""
        scale = span / 8.0
        laid: list[tuple[float, float]] = []
        for at, length in rhythm:
            on = round(at * scale / 0.5) * 0.5
            if laid and on <= laid[-1][0]:
                continue
            laid.append((on, max(round(length * scale / 0.5) * 0.5, 0.5)))
        for index in range(len(laid) - 1):
            laid[index] = (laid[index][0], min(laid[index][1], laid[index + 1][0] - laid[index][0]))
        return laid

    def put(at: float, rhythm: list[tuple[float, float]], steps: list[int], weight: float, double: bool = False,
            breath: bool = True) -> None:
        """A sentence: its notes legato, its last held to leave a breath before the next. Before the peak nothing goes
        as high as it: a note that would is turned back under it."""
        before = None
        for index, ((on, length), step) in enumerate(zip(rhythm, steps)):
            last = index == len(rhythm) - 1
            if at + on < at_peak - 1e-6 and step > ceiling:
                if last:
                    step = tone(ceiling, at + on, ceiling)       # a held note stays a note of the chord
                else:
                    step = ceiling if before != ceiling else down(ceiling)
            before = step
            if last and breath:
                length = max(span - on - max(beats / 4, 0.5), 0.5)
            accent = 0.06 if (on % beats) < 1e-6 else 0.0
            out.append((at + on, length * (0.98 if last else 0.94), keep(step), min(weight + accent, 1.0)))
            if last and double:
                out.append((at + on, length * 0.98, keep(step) - 2, min(weight, 1.0) * 0.8))

    ordered = sorted(tune.notes)
    motif = [snap(step) for _, _, step, _ in ordered[:4]] or [0, 1, 2]
    while len(motif) < 4:
        motif.append(up(motif[-1]))
    # Where it sits: the octave of the tune's opening from which the solo's top (an octave and a note above it) comes
    # nearest the top of the guitar's neck, where a solo sings; never so high that it begins up there.
    def top_from(start: int) -> int:
        found = up(start, 6)
        while found > high:
            found = down(found)
        return found
    starts = [motif[0] + 7 * octave for octave in range(-3, 4) if low + 1 <= motif[0] + 7 * octave <= high - 6]
    start = max(starts, key=lambda each: (top_from(each), -each)) if starts else keep(motif[0])
    motif = [step + start - motif[0] for step in motif]
    base = motif[0]
    phrases = max(bars // 2, 2)
    middle = ["carry", "double", "build", "run"]
    while len(middle) < phrases - 4:
        middle.insert(2, "carry")
    kinds = (["call", "answer"] + middle[:max(phrases - 4, 0)] + ["peak", "home"]) if phrases >= 4 else ["call", "home"]
    ways = {"repeat": "under", "sequence": "down 3", "trill": 1, "cascade": "down", "pedal": "top", "stops": "up", "echo": 1,
            "stutter": (3, 3, 2), "call": 0}
    if ANGUS and phrases >= 4 and ORIGINAL_SOLOS:
        # (2026-11-19, 13:15: "most songs should have solos", "and they should be original each time".) Three figures drawn
        # from ten, one of them at least a riff of quick notes (the repeated note, the run, the trill, the cascade); where they
        # fall among the sung sentences: after the call and its answer, first of all, between the call and its answer, or
        # with the call carried higher between them; and each figure's own way: the run in threes or in fours, down the five
        # or up it; the trill a step wide or a third; the pedal over its line or under it; the cascade falling or climbing;
        # the double stops climbing or falling; the repeated note against the note under it or over it; the echo a step
        # lower each beat or two; the push 3+3+2 or 3+2+3; and the call's own rhythm.
        if ANGUS_MORE:
            riffs = [kind for kind in ANGUS_FIGURES if two or kind != "stops"]
            rng.shuffle(riffs)
            form = rng.choice(("riff first", "answered"))
        else:
            riffs = [kind for kind in SOLO_FIGURES if two or kind not in ("stops", "octaves")]
            rng.shuffle(riffs)
            if not any(kind in RIFFY for kind in riffs[:3]):
                found = next(index for index, kind in enumerate(riffs) if kind in RIFFY)
                riffs[2], riffs[found] = riffs[found], riffs[2]
            form = rng.choice(("sung", "riff first", "answered", "climbing"))
        ways = {"repeat": rng.choice(("under", "over")), "sequence": rng.choice(("down 3", "down 4", "up 3", "up 4")),
                "trill": rng.choice((1, 2)), "cascade": rng.choice(("down", "up")), "pedal": rng.choice(("top", "bottom")),
                "stops": rng.choice(("up", "down")), "echo": rng.choice((1, 2)), "stutter": rng.choice(((3, 3, 2), (3, 2, 3))),
                "call": rng.randrange(3)}
        if phrases >= 8:
            if ANGUS_MORE:
                # Four of his riffs among the eight sentences, the call before them or between the first two.
                middle = {"riff first": [riffs[0], "call", riffs[1], riffs[2], riffs[3], "run"],
                          "answered": ["call", riffs[0], riffs[1], riffs[2], riffs[3], "run"]}[form]
            else:
                middle = {"sung": ["call", "answer", riffs[0], riffs[1], riffs[2], "run"],
                          "riff first": [riffs[0], "call", riffs[1], "answer", riffs[2], "run"],
                          "answered": ["call", riffs[0], "answer", riffs[1], riffs[2], "run"],
                          "climbing": ["call", riffs[0], "carry", riffs[1], riffs[2], "run"]}[form]
            extra = 4 if ANGUS_MORE else 3
            while len(middle) < phrases - 2:
                middle.insert(len(middle) - 1, riffs[extra % len(riffs)])        # a longer solo draws more of them
                extra += 1
            kinds = middle[:phrases - 2] + ["peak", "home"]
        elif phrases >= 6:
            middle = {"sung": ["call", "answer", riffs[0]], "riff first": [riffs[0], "call", riffs[1]],
                      "answered": ["call", riffs[0], "answer"], "climbing": ["call", riffs[0], "carry"]}[form]
            kinds = middle + ["carry"] * (phrases - 6) + ["run", "peak", "home"]
        else:
            # An eight-bar solo: one figure or two before its peak.
            kinds = {"sung": ["call", riffs[0]], "riff first": [riffs[0], "call"], "answered": [riffs[0], riffs[1]],
                     "climbing": [riffs[0], "carry"]}[form] + ["peak", "home"]
    elif ANGUS and phrases >= 4:
        # (2026-11-19: "couldnt you do more complex riffs in the solo part like angus".) The middle of the solo riffs: two of
        # Angus Young's figures, drawn for this solo (the repeated note, the run down in threes, the trill, Chuck Berry's
        # double stops), a sung sentence between them, and the quick run up to the peak; the call, the peak and the way
        # home are still sung. A short solo trades its answer for one riff.
        riffs = [kind for kind in ("repeat", "sequence", "trill", "stops", "cascade", "pedal") if two or kind != "stops"]
        rng.shuffle(riffs)
        if phrases >= 8:
            # (2026-11-19, 12:05: "angus solo sounds pretty good iterate on those".) Three of his figures in a row, then the
            # run to the peak: the call, the answer, the peak and the way home are still sung.
            middle = [riffs[0], riffs[1], riffs[2], "run"]
            while len(middle) < phrases - 4:
                middle.insert(2, riffs[2 + len(middle) % 2])
            kinds = ["call", "answer"] + middle[:phrases - 4] + ["peak", "home"]
        elif phrases >= 6:
            kinds = ["call", "answer", riffs[0]] + ["carry"] * (phrases - 6) + ["run", "peak", "home"]
        else:
            kinds = ["call", riffs[0], "peak", "home"]
    # The top of the solo: an octave and a note over where it began, as high as the guitar should go.
    top = up(base, 6)
    while top > high:
        top = down(top)
    # The peak is the highest note of the chord under it, and nothing before it goes as high.
    at_peak = kinds.index("peak") * span if "peak" in kinds else 0.0
    held_there = {each % 7 for each in chord_at(at_peak).steps}
    peak_note = max((each for each in range(top - 6, top + 1) if each % 7 in held_there and each % 7 in five), default=top)
    if SOLO_PEAK_NEAR_TOP:
        near = [each for each in range(top - 6, min(top + 2, high) + 1) if each % 7 in held_there and each % 7 in five]
        peak_note = min(near, key=lambda each: (abs(each - top), -each)) if near else top
    ceiling = down(peak_note)
    for index, kind in enumerate(kinds):
        at = index * span
        along = index / max(len(kinds) - 1, 1)
        weight = 0.72 + 0.26 * along
        second = at + beats                                  # the second bar's downbeat
        begun = len(out)                                     # where this sentence's notes begin (ANGUS_MORE, below)
        if kind == "call":
            # The tune's own opening, sung, from the band's stop chord on: its last note held over the chord. (Each solo its
            # own rhythm for it: as the tune has it, from a pickup, or pushed.)
            rhythm = fit(([(0.0, 1.5), (1.5, 0.5), (2.0, 0.5), (2.5, 1.5), (4.0, 3.0)],
                          [(0.5, 0.5), (1.0, 1.0), (2.0, 0.5), (2.5, 1.5), (4.0, 3.0)],
                          [(0.0, 1.0), (1.0, 0.5), (1.5, 1.0), (2.5, 1.5), (4.0, 3.0)])[ways["call"]])
            steps = motif[:len(rhythm) - 1] + [tone(motif[min(3, len(motif) - 1)], second, ceiling)]
            put(at, rhythm, steps, weight)
        elif kind == "answer":
            # The same words again, then turned upwards to another note of the chord.
            rhythm = fit([(0.0, 0.5), (0.5, 0.5), (1.0, 1.0), (2.0, 1.0), (3.0, 1.0), (4.0, 3.0)])
            turn = up(motif[2])
            steps = [motif[0], motif[1], motif[2], turn, motif[2]][:len(rhythm) - 1]
            steps.append(tone(up(turn), second, ceiling))
            put(at, rhythm, steps, weight)
        elif kind == "carry":
            # Carried higher: up the five in eighths, over the top by a note, and down onto the chord.
            start = min(up(base, 1 + index % 2), down(ceiling, 4))
            rhythm = fit([(0.0, 0.5), (0.5, 0.5), (1.0, 0.5), (1.5, 0.5), (2.0, 1.0), (3.0, 1.0), (4.0, 3.0)])
            steps = [start, up(start), up(start, 2), up(start, 3), up(start, 4), up(start, 3)][:len(rhythm) - 1]
            steps.append(tone(up(start, 2), second))
            put(at, rhythm, steps, weight)
        elif kind == "double":
            # A turn about a note, and the held note doubled a third below.
            start = min(up(base, 3), down(ceiling, 1))
            rhythm = fit([(0.5, 0.5), (1.0, 0.5), (1.5, 1.0), (2.5, 0.5), (3.0, 1.0), (4.0, 3.0)])
            steps = [start, up(start), start, down(start), start][:len(rhythm) - 1]
            steps.append(tone(up(start), second))
            put(at, rhythm, steps, weight, double=two)
        elif kind == "build":
            # Two bars of one short figure, the second a note higher each time: da-da-DUM, and on.
            for half in range(2):
                bar_at = at + half * beats
                figure = fit([(0.0, 0.5), (0.5, 0.5), (1.0, 1.5), (2.5, 0.5), (3.0, 0.5), (3.5, 0.5)])
                figure = [(on, length) for on, length in figure if on < beats - 1e-6]
                rise = min(up(base, 3 + half), down(ceiling, 3 - half))
                dum = tone(up(rise, 2), bar_at)
                if dum <= up(rise):
                    dum = up(rise, 2)                            # the long note always a step on, not struck again
                notes = [rise, up(rise), dum, up(rise), up(rise, 2), up(rise, 3)]
                notes = [min(step, ceiling) for step in notes]
                for place in range(1, len(notes)):
                    if notes[place] == notes[place - 1] == ceiling:
                        notes[place] = down(ceiling)          # turned back at the ceiling, not struck again
                for (on, length), step in zip(figure, notes):
                    out.append((bar_at + on, length * 0.94, keep(step), min(weight + (0.06 if on == 0 else 0.0), 1.0)))
        elif kind == "repeat":
            # Angus's repeated note: a high note of the chord picked against the note under it, fast, then held; the second
            # bar a note higher, half as long, and a note of the chord held into the breath.
            over = ways["repeat"] == "over"                     # (against the note over it: from a note further down)

            def other(step: int) -> int:
                # Against the note over it or under it; at the ceiling, under it: never the same note twice over.
                found = min(up(step), ceiling) if over else down(step)
                return found if found != step else down(step)
            high_note = tone(down(ceiling, 2 if over else 1), at, ceiling)
            count = max(int(round((beats - 1.0) / fast)), 2)
            rhythm = [(each * fast, fast) for each in range(count)] + [(count * fast, beats - count * fast)]
            steps = [high_note if each % 2 == 0 else other(high_note) for each in range(count)] + [high_note]
            upper = min(tone(up(high_note), second, ceiling), ceiling)
            if upper == high_note:
                upper = min(up(high_note), ceiling) if up(high_note) <= ceiling else down(high_note)   # it moves, a note on
            again = max(int(round(beats / 2 / fast)), 2)
            rhythm += [(beats + each * fast, fast) for each in range(again)] + [(beats + again * fast, 1.0)]
            steps += [upper if each % 2 == 0 else other(upper) for each in range(again)] + [tone(upper, second + again * fast, ceiling)]
            put(at, rhythm, steps, weight)
        elif kind == "sequence":
            # A run down the five in threes (a note and the two under it, then the same from the note under it), fast for a
            # bar, onto a note of the chord held through the second.
            # (Each solo its own: in threes or in fours, down the five or up it from lower down.)
            group = int(ways["sequence"][-1])
            move = up if ways["sequence"].startswith("up") else down
            head = tone(down(ceiling, 2 * group) if move is up else down(ceiling), at, ceiling)
            count = max(int(round(beats / quick)), group)
            steps = []
            while len(steps) < count:
                steps += [move(head, each) for each in range(group)]
                head = move(head)
            steps = steps[:count]
            rhythm = [(each * quick, quick) for each in range(count)] + [(beats, beats)]
            steps.append(tone(move(steps[-1]), second, ceiling))
            put(at, rhythm, steps, weight)
        elif kind == "trill":
            # A trill, hammered on and pulled off between a note of the chord and the note over it for a bar, then a fall by
            # step onto the chord.
            width = 2 if harp and HARP_FLURRIES else ways["trill"]      # (a step wide, or a third; a harp's warble a third)
            note = tone(down(ceiling, 1 + width), at, ceiling)
            count = max(int(round(beats / quick)), 2)
            rhythm = [(each * quick, quick) for each in range(count)] + [(beats, 0.5), (beats + 0.5, 0.5), (beats + 1.0, 1.0)]
            steps = [note if each % 2 == 0 else min(up(note, width), ceiling) for each in range(count)]
            steps += [down(note), down(note, 2), tone(down(note, 3), second + 1.0, ceiling)]
            put(at, rhythm, steps, weight)
        elif kind == "stops":
            # Double stops, as Chuck Berry played them and Angus plays them: two notes struck together on each beat and
            # off-beat, a note higher every two, then the top pair held with its third under it.
            falling = ways["stops"] == "down"                   # (or from high, falling a note every two)
            under = tone(down(ceiling, 1 if falling else 4), at, ceiling)
            hits = max(int(round(beats / 0.5)), 2)
            for each in range(hits):
                note = down(under, each // 2) if falling else min(up(under, each // 2), ceiling)
                for pair, step in enumerate((note, down(note))):
                    if not (at + each * 0.5 < at_peak and step > ceiling):
                        out.append((at + each * 0.5, 0.42, keep(step), min(weight + (0.06 if each % 2 == 0 else 0.0), 1.0) * (1.0 if pair == 0 else 0.85)))
            last_pair = down(under, hits // 2) if falling else min(up(under, hits // 2), ceiling)
            put(at, [(beats, beats)], [tone(last_pair, second, ceiling)], weight, double=True)
        elif kind == "cascade":
            # Angus's run down from the top in triplets: a note of the chord and the two under it, then the same from the note
            # under it, three to the beat (two in a fast or compound bar) for a bar, onto a note of the chord held.
            step = 1.0 / 3.0 if pulse == 1.0 and bpm <= 150 else 2.0 / 3.0 if pulse == 1.0 else pulse / 2.0
            move = up if ways["cascade"] == "up" else down        # (or climbing to the top from under it)
            head = tone(down(ceiling, 7) if move is up else down(ceiling), at, ceiling)
            count = max(int(round(beats / step)), 3)
            steps = []
            while len(steps) < count:
                steps += [head, move(head), move(head, 2)]
                head = move(head)
            steps = steps[:count]
            rhythm = [(each * step, step) for each in range(count)] + [(beats, beats)]
            steps.append(tone(move(steps[-1]), second, ceiling))
            put(at, rhythm, steps, weight)
        elif kind == "pedal":
            # The pedal lick (Chuck Berry's, and Angus's): a high note of the chord picked again and again, a line falling under
            # it between the picks, fast, for a bar; then the line's last note held.
            count = max(int(round(beats / fast)) // 2 * 2, 2)
            if ways["pedal"] == "top":
                top_note = tone(down(ceiling), at, ceiling)
                steps = [top_note if each % 2 == 0 else down(top_note, 1 + each // 2) for each in range(count)]
                steps.append(tone(down(top_note, 1 + count // 2), second, ceiling))
            else:
                # Under it: a low note of the chord picked again and again, a line climbing over it between the picks.
                bottom = tone(down(ceiling, 7), at, ceiling)
                steps = [bottom if each % 2 == 0 else min(up(bottom, 1 + each // 2), ceiling) for each in range(count)]
                steps.append(tone(min(up(bottom, 1 + count // 2), ceiling), second, ceiling))
            rhythm = [(each * fast, fast) for each in range(count)] + [(beats, beats)]
            put(at, rhythm, steps, weight)
        elif kind == "octaves":
            # The tune's opening in octaves, as Wes Montgomery and Hendrix play a line: each note with the one an octave
            # under it, its last held.
            rhythm = fit([(0.0, 1.0), (1.0, 1.0), (2.0, 0.5), (2.5, 1.5), (4.0, 3.0)])
            line = [min(step, ceiling) for step in motif[:len(rhythm) - 1]] + [tone(motif[1], second, ceiling)]
            begun = len(out)
            put(at, rhythm, line, weight)
            for start_at, length, step, loud in out[begun:]:
                if step - 7 >= low:
                    out.append((start_at, length, step - 7, loud * 0.85))
        elif kind == "echo":
            # A figure of a beat, echoed: quick notes about a note of the chord (on it, under it, on it, over it), the same a
            # step lower each beat (or two), and the last held through the second bar.
            shape = (0, -1, 0, 1) if fast <= 0.25 else (0, -1)
            head = tone(down(ceiling), at, ceiling)
            rhythm, steps = [], []
            count = max(int(beats + 1e-6), 1)
            for beat in range(count):
                centre = down(head, beat * ways["echo"])
                for index, near in enumerate(shape):
                    rhythm.append((beat + index * fast, fast))
                    steps.append(up(centre, near) if near > 0 else down(centre, -near))
            rhythm.append((beats, beats))
            steps.append(tone(down(head, count * ways["echo"]), second, ceiling))
            put(at, rhythm, steps, weight)
        elif kind == "stutter":
            # One note picked in threes against the beat (3+3+2 sixteenths, or 3+2+3: the push rock drives on), every other
            # stroke a note higher, across a bar; then a note of the chord held.
            note = tone(down(ceiling, 2), at, ceiling)
            rhythm, steps, on, stroke = [], [], 0.0, 0
            while on < beats - 1e-6:
                for size in ways["stutter"]:
                    if on >= beats - 1e-6:
                        break
                    rhythm.append((on, min(size * fast, beats - on)))
                    steps.append(note if stroke % 2 == 0 else min(up(note), ceiling))
                    on += size * fast
                    stroke += 1
            rhythm.append((beats, beats))
            steps.append(tone(up(note), second, ceiling))
            put(at, rhythm, steps, weight)
        elif kind == "slide":
            # Two long notes, each slid onto from three notes under it, quick, as a fiddler or a slide guitar comes onto a
            # note: the first a note of the chord, the second higher.
            grace = max(fast / 2, 0.125)
            rhythm, steps = [], []
            for half in range(2):
                goal = tone(down(ceiling, 3 - 2 * half), at + half * beats, ceiling)
                for each in range(3):
                    rhythm.append((half * beats + each * grace, grace))
                    steps.append(down(goal, 3 - each))
                rhythm.append((half * beats + 3 * grace, beats - 3 * grace))
                steps.append(goal)
            put(at, rhythm, steps, weight)
        elif kind == "run":
            # The one quick run, up to a note under the top, held; then down by step onto the chord.
            peak = ceiling
            count = min(int(round(beats / 2 / fast)), 6)
            notes = [down(peak, count - each) for each in range(count)]
            for each, step in enumerate(notes):
                out.append((at + each * fast, fast * 0.95, keep(step), min(weight + 0.04 * each / max(count, 1), 1.0)))
            hold = count * fast
            rhythm = [(hold, beats - hold), (beats, 1.0), (beats + 1.0, 0.5), (beats + 1.5, 0.5)]
            steps = [peak, down(peak), down(peak, 2), tone(down(peak, 3), second + 1.5)]
            put(at, rhythm, steps, weight)
        elif kind == "peak":
            # The top: the highest note of the chord held long, then down by step to the chord.
            peak = peak_note
            rhythm = fit([(0.0, 3.0), (3.0, 0.5), (3.5, 0.5), (4.0, 0.5), (4.5, 0.5), (5.0, 2.0)])
            steps = [peak] + [down(peak, each) for each in range(1, len(rhythm) - 1)]
            steps.append(tone(down(steps[-1]), second + 1.0))
            put(at, rhythm, steps, 1.0)
        else:
            # Home: the tune's opening once more, slower, to the key note held.
            rhythm = fit([(0.0, 1.0), (1.0, 1.0), (2.0, 2.0), (4.0, 3.0)])
            steps = motif[:len(rhythm) - 1]
            home = keep(0) if abs(keep(0) - steps[-1]) <= abs(keep(7) - steps[-1]) else keep(7)
            steps.append(home)
            put(at, rhythm, steps, 0.85)
        if ANGUS_MORE and kind in ANGUS_FIGURES:
            # The lick again, a note higher (ANGUS_MORE): the riff's first bar laid over the first half of its second a note
            # up, no higher than the ceiling before the peak, landing on a note of the chord held a beat, and a breath of a
            # beat before the next sentence (a sentence breathes, as the sung solo of 11-18 does).
            lick = [note for note in out[begun:] if note[0] < second - 1e-6]
            if lick:
                del out[begun:]
                out.extend(lick)
                land = at + span - min(2.0, beats / 2)
                last = None
                for start_at, length, step, loud in lick:
                    on = start_at + beats
                    if on >= land - 1e-6:
                        continue
                    moved = up(step)
                    if on < at_peak - 1e-6 and moved > ceiling:
                        moved = ceiling
                    out.append((on, min(length, land - on), keep(moved), loud))
                    last = moved
                if last is not None:
                    out.append((land, min(2.0, beats / 2) * 0.5, keep(tone(last, land, ceiling)), min(weight + 0.06, 1.0)))
    out.sort()
    return Line(out)


def blues(pitch: int, tonic: int, chord: tuple[int, ...] = ()) -> int:
    """A note of a band's lead guitar bent on to the key's five blues notes (BLUES; "acdc for knight rock", 2026-11-16): a colour between
    the chord's notes, never in place of one. `chord` is the notes of the chord sounding under it, 0 to 11, its root first.

    (2026-12-04, the audit of the writer: every note was bent, whatever the chord, after the line was written. Over takes 1 and 2 of every
    eighth family, 120 band takes: 28.8% of the notes the tune wrote on their chord were moved off it; the notes the guitar's bars begin on
    were off their chord in 26.5%, where the tune's own are in 2.2%, and in phrygian in 31.1%, the key's second and sixth, the roots and
    fifths of its chords, bent to the key note and its fifth. Vulture Colossus: D and A held under the E-flat chord nine beats of twelve.)
    A note of the chord stays. Any other goes to the nearest of the five, the lower first, that is not a semitone over a note of the chord
    nor a tritone over its root; where there is none it stays as written."""
    if pitch % 12 in chord:
        return pitch
    for move in (0, -1, 1, -2, 2):
        bent = pitch + move
        if (bent - tonic) % 12 not in BLUES:
            continue
        if not move or not chord or bent % 12 in chord or ((bent - 1) % 12 not in chord and (bent - chord[0]) % 12 != 6):
            return bent
    return pitch


def third_over(pitch: int, key: Key, chord: Chord) -> int:
    """The note a twin guitar plays over a note of the lead's: a third above it, major or minor, whichever is a note of the chord sounding;
    where neither is, whichever is a note of the key as that chord has it; and of two that are, the one among the key's five blues notes.
    (2026-12-04: the twin was the tune two steps up, bent on its own after, `blues`: a third from the lead on 45.1% of the notes they began
    together, a fourth on 30.9%, a second on 23.9%. It is built on the notes the lead plays.)"""
    sounding = {key.pitch(step % 7, 60, chord) % 12 for step in chord.steps}
    scale = {key.pitch(step, 60, chord) % 12 for step in range(7)}
    return min((pitch + 3, pitch + 4), key=lambda each: (each % 12 not in sounding, each % 12 not in scale, (each - key.tonic) % 12 not in BLUES, each))


# The small percussion: what may join a theme the second time round without crowding it.
SMALL = ("tamb", "shake", "jingle", "ting", "tick", "high", "clack", "conga", "conga low", "block", "block low", "guiro", "hat", "castanet", "bell")
# Who doubles the bass line an octave away, by who has it: the neighbour in the orchestra, played the same way.
PARTNERS = {"basses": "celli", "basses slow": "celli slow", "basses pizz": "celli pizz", "celli": "basses", "celli slow": "basses slow",
            "celli pizz": "basses pizz", "acoustic bass": "celli pizz", "fretless": "celli pizz", "tuba": "basses", "bassoon": "basses pizz"}
# (2026-11-19, the study: Stained Glass Choir's organ played its bass line from A2 to F#4, median A3, a tenor's line, and the
# desk raised it 8.9 dB to its place: 7 dB over the liked stems in the mids and 16 at the top, with nothing under it. A bass
# line is centred on its instrument's home less 5, and the organ's home is middle C and the harp's E4, where they play as a
# pad and a pluck.) No bass line is centred above A2: an organ plays its bass on the pedals, a harp on its low strings.
# None: the instrument's home less 5, as before.
BASS_TOP: int | None = 45
# (2026-11-22, morning: a night's studies of Warcraft's walks, inns and camps: wherever the bass line was plucked it stood 7 to
# 12 dB thin in its middle against the liked stems, never where it was bowed or blown: Raider's Fury's basses, contrabassoon
# and tuba centred at B1 +3.9, Hoarfrost Hush's bowed basses at C#2 -1.0, One More Toast's bowed basses and tuba at C2 +1.5
# where the same song's plucked line at A2 read -5.3.) A plucked bass in an orchestra's piece is played to be heard:
# The fretless no softer than mezzo-forte (FRETLESS_FIRM, its strokes' least strength; MuseScore's fretless played softly, at
# 0.38, is a dark thud: -10 to -12 in all seven takes it played, even centred at C3). None: as written.
# Both LEFT OFF (2026-11-22, the demo pluck1, before and after on four songs): the firmer fretless did not change its tone (its
# octaves within 1 dB on Golden Morning, Coal Hours' darker by share) and the judges stayed level; the pizzicato floor lifted
# the bass 2 to 7 dB from 450 Hz up, Gull's Wind up in every judge (SongEval +0.09 to +0.15), but White Hearth, its line a
# whole octave up, lost its lowest octave (57 Hz -14 dB) and came out down (TuneJury with no brief -0.25 and -0.32): a bass's
# place is low. A fuller pizzicato is owed another way (its doubling, or its sample). (0.55 and 38 were the values tried.)
FRETLESS_FIRM: float | None = None
# ...and a pizzicato line (the basses' and the celli's, and the acoustic bass, which the pizzicato basses play) has its key note
# no lower than D2 (PIZZICATO_FLOOR, by octaves, `bass_tonics`): a low pizzicato is a thud with little over its note (lines
# centred at C#2 to E2 read -7 to -9, at G#2 to A#2 -1.5 to -2.6: Morning Hornpipe in A at E2 -7.2, its second take at G#2
# -2.2). A bowed or blown line keeps its place. None: as a bowed line.
PIZZICATO_FLOOR: int | None = None
PLUCKED = ("basses pizz", "celli pizz", "acoustic bass")


# (2026-11-20, the study: Blood Machine I's bass, in Eb phrygian, played its key note on Eb2 and every other root under it,
# the bII on the low E, E1, a major seventh down where the phrygian half step should be: the key note nearest the bass's
# centre, Eb1, is under the bass's lowest string, and it alone was lifted. And in 18 of Knight's 71 parts that go up a key,
# most of them the climb to the summit, the bass went down about a seventh, its key note again the one nearest the centre:
# Frost Hammer's climb, C# phrygian to E, C#2 to E1.)
BASS_FOLLOWS_KEY = True  # each part's key note for the bass is the one nearest the part before's, in the instrument's range


def bass_tonics(spans: list, inst: "Instrument", centre: int, floor: int = 0) -> list[int]:
    """The bass's key note in each part of a take's story (`Take.spans`): the first nearest the bass's centre, each other the
    one nearest the part before's, so that a key a step up is a step up; moved by octaves into the instrument's range,
    with room for the scale over it (BASS_FOLLOWS_KEY), and never under `floor` (a pizzicato line's, PIZZICATO_FLOOR). Off,
    each is the key note nearest the centre, as it was."""
    out: list[int] = []
    for _, _, key, _ in spans:
        if not BASS_FOLLOWS_KEY:
            out.append(key.home(centre))
            continue
        tonic = key.home(centre if not out else out[-1])
        while tonic < max(inst.low, floor):
            tonic += 12
        while tonic + 11 > inst.high and tonic - 12 >= max(inst.low, floor):
            tonic -= 12
        out.append(tonic)
    return out


# How far over the middle of the bass's doubling (an octave over the bass's own) the lowest note of whoever is given it may lie, in semitones; None: anyone is given it, as until 2026-11-25.
DOUBLES_IN_REACH: int | None = 5


def bass_centre(inst: Instrument) -> int:
    """Where a bass line is centred: its instrument's home less 5, never above BASS_TOP."""
    home = inst.home - 5
    return home if BASS_TOP is None else min(home, BASS_TOP)


# How the bass plays the second time round a theme, by how it played the first.
BUSIER = {"long": "two", "two": "walk", "walk": "two"}
# A light band's bass after its solo, in the last chorus: one step more drive (Take.after_solo); the octaves stay, the most a
# light band's bass drives (2026-11-20, the judges: Lazy River Sway I's shuffle, its octave bass made a walk for the last
# chorus, fell 0.46 on TuneJury with no brief there, where Anchor Dog V's walk made octaves held level).
LAST_CHORUS = {"long": "two", "two": "walk", "walk": "oct"}
# Who doubles a tune an octave above it rather than where the tune is: high woodwinds and bells.
HIGH = ("flute", "piccolo", "whistle", "recorder", "ocarina", "pan flute", "glock", "celesta", "xylophone")
# (2026-11-28, the instrument demo `instrument-1128`, docs/songwriting.md: six held songs whose tune was sung by a low instrument sitting low —
# a trombone, horns, a cello — had it given to a bright one their style plays, in its singing range, and ALL SIX ROSE, +0.22 on SongEval's mean
# on average, +0.23 memorability: the heavy band songs most, +0.34 and +0.36 on their own lead guitars, where the same tunes an octave up on
# the same instruments had moved +0.04, and a second performance alone moves 0.01.) So the first theme is sung by a lead whose home is
# SINGS_OVER or over, where the character has one; one that has none gives it to the first strong voice that is (Warcraft), and Knight Rock
# only in a heavy song, from BRIGHT_HEAVY: a light Knight song keeps its leads as they are, so the lead guitar does not take every tune (11-23:
# "too much of the same instrument sounds"; modelled, it carries 41 in 100 of Knight Rock's tunes this way, 13 before, and every one of the
# heavy songs' is its own band's lead). A character with no singer that high anywhere (the titan, the dwarven hall) is sung as it was.
SINGS_OVER = 67            # G4, the clarinet's and the lead guitar's home: the english horn (65) and all under it are low leads
BRIGHT_HEAVY = 0.85        # the weight from which a Knight Rock character with no high lead has its tune sung by a strong voice
BRIGHT_TUNE = True         # False: the leads take turns as they did before 2026-11-28
# (2026-11-29, the violins demo, `gate-1129`: docs/songwriting.md, "Who carries the tune".) Over every Warcraft song the judges have read, the
# slow ones (90 bpm and under) whose lead has no voice centred over G4 pass 13 of 27, where the slow ones with one pass 129 of 179 (fast songs:
# 22 of 24 and 141 of 170, nothing between them); five such songs held that night and the morning — horns in the middle at G#3 to F#4 over a
# cello, a bass flute, a euphonium, a bass clarinet — had their horns' tune given to the violins at the octave nearest the violins' home
# (`give_tune`, tools/revise.py --swap), and ALL FIVE ROSE, +0.19 to +0.41 on SongEval's mean (+0.33 on average, +0.37 on memorability), four
# of them over the bar. So a slow song of the orchestra's own that the writer leaves with no lead voice that high has its tune, its busiest lead
# voice, given to LOW_SLOW_SINGER when its first draft is written (`lift_low_tune`, build.write): the demo's own move, on the notes as written.
# Only where the horns carry it (LOW_SLOW_FROM): the move was tried on horns, and a cello's slow tune given to the violins did not rise (Tar
# Quay, 28 November), where the violas' in the same songs pass three of six as they are. A company plays its own (not tried); a fast song, and
# a slow one with a voice over G4 (a crown, a flute, a viola up high), keep theirs.
# (2026-12-01, the trombone demo, `revise-1201`.) The trombone's slow tune with nothing over G4 is lifted too: given to the violins, Pig-Iron
# Gate rose +0.30/+0.23 (28 November), Rattlebone Road +0.21/+0.24 and Pig-Iron Ward +0.15/+0.15 (1 December), three of three over the bar;
# they are the only staged songs the move reaches (of 707 Warcraft takes 11 carry their tune on the trombone).
LOW_SLOW_SINGER = {"warcraft": "violins"}
LOW_SLOW_FROM = {"warcraft": ("horns", "trombone")}
LOW_SLOW_BPM = 90.0
LOW_SLOW_VOICE = 20        # a lead voice of fewer notes than this (a fill, a call) is not counted as one that sings over G4
FOLD_SHARE = 0.02          # no more than this share of a tune's notes may need an octave to fit the instrument it is given to


def give_tune(sheet, tag: str, player: str, octaves: int | None = None) -> str:
    """The tune — the sheet's busiest lead voice, which must be `tag` — given to `player`, by whole octaves (`octaves`; by default the shift that
    puts the tune's middle nearest the player's home); the few notes outside the player's range go an octave into it, and a note another voice
    of the player already plays at the same moment, pitch and length is played once. Nothing else changes. Says what it did; refuses (ValueError)
    a voice that is not the busiest, and a shift that would fold more than FOLD_SHARE of the notes into the player's range."""
    key = "%s/%s/%d" % (sheet.style, sheet.family, sheet.take)
    if player not in INSTRUMENTS:
        raise KeyError("%r is not an instrument the orchestra has" % player)
    lead = sheet.parts.get("lead", {})
    sung = [name for name, voice in lead.items() if voice.notes and not name.endswith(" at the moments")]
    if tag not in sung:
        raise ValueError("%s has no lead voice %r that sings (it has %s)" % (key, tag, ", ".join(sorted(sung)) or "none"))
    busiest = max(sung, key=lambda name: len(lead[name].notes))
    if busiest != tag:
        raise ValueError("%s: the busiest lead voice is %r, not %r: the tune is not %r's to give" % (key, busiest, tag, tag))
    voice, inst = lead[tag], INSTRUMENTS[player]
    shift, moved_to, fitted = folded(voice.notes, player, octaves)
    if fitted > FOLD_SHARE * len(voice.notes):
        raise ValueError("%s: %d of %d notes would need an octave to fit %s's %d-%d: not this instrument, or not at %+d octaves"
                         % (key, fitted, len(voice.notes), player, inst.low, inst.high, shift))
    was, pitches = voice.instrument, [note.pitch for note in voice.notes]
    for note, pitch in zip(voice.notes, moved_to):
        note.pitch = pitch
    voice.instrument = player
    # (A note of the same instrument at the same moment, pitch AND length is the same note twice, which the same samples sound twice as loud:
    # it is played once. A held chord's note that begins with a note of the tune is not: it goes on sounding after it, and stays.)
    same = {(round(note.start * 12), note.pitch, round(note.length * 12)) for note in voice.notes}
    once = 0
    for parts in sheet.parts.values():
        for other in parts.values():
            if other is voice or other.instrument != player or not other.notes:
                continue
            keep = [note for note in other.notes if (round(note.start * 12), note.pitch, round(note.length * 12)) not in same]
            once += len(other.notes) - len(keep)
            other.notes[:] = keep
    return "its tune (%s) given from %s, %d-%d, middle %g, to %s, %d-%d, middle %g%s%s" % (
        tag, was, min(pitches), max(pitches), statistics.median(pitches), player, min(moved_to), max(moved_to), statistics.median(moved_to),
        "; %d notes an octave into its range" % fitted if fitted else "", "; %d notes another %s already played with it played once" % (once, player) if once else "")


def folded(notes, player: str, octaves: int | None = None) -> tuple[int, list[int], int]:
    """The octaves a line is moved by to `player` (by default the shift putting its middle nearest the player's home), each note's pitch there
    (the few outside the player's range an octave into it), and how many needed that."""
    inst = INSTRUMENTS[player]
    shift = octaves if octaves is not None else round((inst.home - statistics.median(note.pitch for note in notes)) / 12.0)
    out, fitted = [], 0
    for note in notes:
        pitch = note.pitch + 12 * shift
        while pitch < inst.low:
            pitch += 12
            fitted += 1
        while pitch > inst.high:
            pitch -= 12
            fitted += 1
        out.append(pitch)
    return shift, out, fitted


def lift_low_tune(sheet, fam: "Family", take: int) -> str:
    """Where a slow song of the orchestra's own has no lead voice centred over G4 and its tune is the horns' (LOW_SLOW_FROM), its tune given
    to LOW_SLOW_SINGER (`give_tune`): what was done, or "" where nothing is (another style, a company's take, a fast song, a voice over G4
    already, a tune another instrument carries, a tune that will not fit)."""
    player = LOW_SLOW_SINGER.get(sheet.style) if BRIGHT_TUNE else None
    if player is None or fam.bpm > LOW_SLOW_BPM or band_of(fam, take):
        return ""
    lead = sheet.parts.get("lead", {})
    sung = {name: voice for name, voice in lead.items() if voice.notes and not name.endswith(" at the moments")}
    counted = [voice for voice in sung.values() if len(voice.notes) >= LOW_SLOW_VOICE]
    if not counted or any(statistics.median(note.pitch for note in voice.notes) >= SINGS_OVER for voice in counted):
        return ""
    tag = max(sung, key=lambda name: len(sung[name].notes))
    if sung[tag].instrument not in LOW_SLOW_FROM.get(sheet.style, ()) or folded(sung[tag].notes, player)[2] > FOLD_SHARE * len(sung[tag].notes):
        return ""
    return give_tune(sheet, tag, player)
# (2026-12-03, the fiddle demo `revise-1203`, after "make better music, figure out how".) 99 of the house's 189 judged Knight Rock songs
# share one lead section: the lead guitar's tune, its twin, its solo, the organ and the organ under — "all the knight rock songs sound like
# the same song" (11-23), measured. Four held guitar-led songs had their tune given to a fiddle (`give_tune`, its twin and its solo left the
# guitar's), and none fell: Warlord Fury +0.17/+0.12 (kept, over the bar), Poisoned Throne +0.09, Northern Wall +0.02, Dark Lane Patrol
# -0.03 on SongEval's mean, +0.06/+0.07 on average; over every judged song the fiddle-led pass as often as the guitar-led (79 and 81 in 100)
# and are a little more memorable (3.28 against 3.16). So every other take of a guitar-led family of the house's own has its tune on the
# fiddle as it is first written (`fiddle_turn`, build.write): a family's takes, the songs most alike, alternate their singer, and the
# guitar keeps the riff and the solo. A band plays its own.
GUITAR_TURN = {"knight": ("lead guitar", "fiddle")}


def fiddle_turn(sheet, fam: "Family", take: int) -> str:
    """Where a take of a family of the house's own Knight Rock has its tune, its busiest lead voice, on the lead guitar, every other take (the
    even ones) has the tune given to the fiddle (GUITAR_TURN, `give_tune`): what was done, or "" where nothing is (another style, a band's take,
    an odd take, a tune another instrument carries, a tune that will not fit)."""
    turn = GUITAR_TURN.get(sheet.style) if BRIGHT_TUNE else None
    if turn is None or take % 2 or band_of(fam, take):
        return ""
    sung = {name: voice for name, voice in sheet.parts.get("lead", {}).items() if voice.notes and not name.endswith(" at the moments")}
    if not sung:
        return ""
    tag = max(sung, key=lambda name: len(sung[name].notes))
    if sung[tag].instrument != turn[0] or folded(sung[tag].notes, turn[1])[2] > FOLD_SHARE * len(sung[tag].notes):
        return ""
    return give_tune(sheet, tag, turn[1])
# (2026-11-28, noon: the day's swaps `revise-1128b`, docs/songwriting.md "Who carries the tune".) In Knight Rock a tune on the mandolin reads
# low however high it sits: over every song the judges have read the mandolin's pass 1 of 11, from a middle of C4 to B5, where the fiddle's
# pass 18 of 20; and inside a song, given to the fiddle at its own pitch, Soot Toll's rose +0.19 on SongEval's mean and +0.20 on its
# memorability, where a second performance of one sheet moves 0.01. So in Knight Rock it sings neither theme where the take has another
# singer over G4 — among its leads, or else its first strong voice that sings over and is not one of them: it leaves the leads' order, and
# the second theme (`other`) is not given to it either, unless nobody else can sing it (the writer keeps two singers, and the other has the
# first theme, the one heard most). Where the character has it besides (a strong voice at the moments, a pad) it still plays. A character
# with no other singer that high is sung as it was. (The whistle was in this at noon, on Bitter Dirge's swap, +0.30; the liked songs read the
# same afternoon (`liked-1128`) passed 5 of 9 whistle tunes, open road's 4 of 5 and moon glade's 1 of 4, at any height: the song, not the
# whistle. Bitter Dirge's whistle sat at D6 in the middle.) Warcraft keeps it all.
WEAK_SINGERS = {"knight": ("mandolin", "front mandolin")}
# (2026-11-28, evening: the whistle came back, gated by the song's pace.) Over every Knight Rock whistle tune the judges have read, the slow
# songs (74-86 bpm) pass 2 of 9, both on the bar, and the fast ones (112-123) 5 of 7, the two misses 0.03 short; and the seven slow ones whose
# whistle's tune was given to the fiddle an octave down all rose, +0.15 to +0.40 (Bitter Dirge, and moon glade's six: `revise-1128b`). A
# whistle sustains a slow tune at D6 thin and piercing, where it skips a fast one well: so under SLOW_BPM it is a weak singer like the mandolin.
SLOW_WEAK = {"knight": ("whistle",)}
SLOW_BPM = 100.0
WEAK_TUNE = True           # False: a mandolin, or a slow song's whistle, sings a Knight Rock theme when its turn comes, as before 2026-11-28
# The orchestra's own low drums: what the war drums stand in for while they play.
LOW = ("boom", "great drum", "taiko", "deep")
# A drummer fills with what is not keeping time (2026-11-20, the study: Downpour Surge II's summit the same 19 bars, its groove
# "tom rock", the mid tom on the eighths and the low tom on the beat, and its fill every eight bars four sixteenths of the low
# tom, the drum already playing the beat; the fill vanished into the groove and the summit's phrases went unmarked). On a
# groove of the toms the pickups and fills go on the snare; the long roll up to the summit stays on the low tom, the thunder.
TOM_FILLS_ON_SNARE = True


# ---------------------------------------------------------------------------------------------
# A take: the whole story, written out for the band
# ---------------------------------------------------------------------------------------------
class Take:
    """One take of a family: every part of the story written for every channel.

    A take has two themes of its own over the family's changes. Who sings them, what the
    accompaniment plays under each, how the bass walks and what the drums do are settled once
    (`cast`) and differ from one part of the story to the next, so that eight minutes are
    not one minute eight times: the second theme has another singer, another figure under it,
    another pad and another groove than the first."""

    def __init__(self, fam: Family, take: int):
        self.fam, self.take, self.ch = fam, take, fam.character
        self.rng = random.Random(fam.seed * 9973 + take * 7919 + 5)    # the cast and the lead's: the tunes are drawn first from it
        self._streams: dict[str, random.Random] = {}
        self.beats, self.group = fam.beats, fam.group
        # What the feet tap: a quarter note, or in six-eight and seven-eight an eighth.
        self.pulse = 0.5 if any(size % 1 for size in self.group) else 1.0
        self.starts, at = [], 0.0
        for size in self.group:
            self.starts.append(at)
            at += size
        self.voices: dict[str, dict[str, Voice]] = {channel: {} for channel in CHANNELS}
        self.spans: list[tuple[Section, float, Key, list[Chord]]] = []
        at = 0.0
        for section in fam.sections:
            key = fam.key.lifted(fam.lift) if section.lifted else fam.key
            self.spans.append((section, at, key, [key.chord(figure) for figure in section.chords]))
            at += section.bars * self.beats
        self.total = at
        self.heavy = self.ch.weight >= 0.8
        self.fight = self.ch.role in FIGHTS
        self.breaks = self.fight or bool(self.ch.form and FORMS[self.ch.form].breaks)     # whether its valley breaks down (a band's)
        self.soloed = False             # whether the lead guitar takes a solo at the summit (see lead)
        self.solo_key: Key | None = None    # the key the solo is in (a harmonica's is bent in it: harp_bends)
        self.solo_bars = 0              # how many of the summit's first bars the solo takes
        # The breath before an arrival: for the last beat or two of each rise the tune rests and
        # the accompaniment stops striking, so that the downbeat lands the harder. It is the
        # last beat, or where that would be over too soon to hear, the last two (in six-eight
        # and the odd metres, the last group of the bar).
        beat_s = 60.0 / fam.bpm
        sizes = (1.0, 2.0) if self.pulse == 1.0 else (self.group[-1], self.group[-1] + self.group[-2 if len(self.group) > 1 else -1])
        self.breath = min(next((size for size in sizes if size * beat_s >= 0.45), sizes[-1]), self.beats / 2)
        self.gaps = [(first + section.bars * self.beats - self.breath, first + section.bars * self.beats)
                     for section, first, _, _ in self.spans if section.like in ("build", "climb")]
        if self.ch.form:
            # (In a form a chorus, or whatever comes in as a moment, has the breath before it whatever was played before.)
            self.gaps += [(first - self.breath, first) for section, first, _, _ in self.spans
                          if section.like in ("arrival", "summit") and (first - self.breath, first) not in self.gaps]
        self.cast()
        for write in (self.lead, self.answer, self.sing_low, self.make_room, self.texture, self.lay_out, self.rhythm, self.bass, self.drums,
                      self.war_drums, self.marks, self.breathe, self.effects):
            write()

    def own(self, what: str) -> random.Random:
        """A writer's own generator (2026-11-19, the judges: the rhythm guitar, the bass and the drums drew from the lead's,
        after it, and each instrument's place too as it was first played, so that a change to the close or a part brought in
        anywhere drew every later riff and groove of the take anew, and a change's before and after were two takes). The cast
        and the lead keep the take's; each other writer that draws has its own, the same one however often it is asked for."""
        if what not in self._streams:
            self._streams[what] = random.Random("%s/%d/%d" % (what, self.fam.seed, self.take))
        return self._streams[what]

    def breathing(self, at: float) -> bool:
        """Whether a moment is in the breath before an arrival."""
        return any(first - 1e-6 <= at < last - 1e-6 for first, last in self.gaps)

    # --- the players -----------------------------------------------------------------------
    def cast(self) -> None:
        """Who does what in this take. The leads take turns from take to take; the second theme
        goes to someone who sits well away from the first theme's singer; and each of the pad,
        the accompaniment, the bass and the drums has a way of playing under the first theme
        and another under the second."""
        ch, rng, take = self.ch, self.rng, self.take
        turn = take % len(ch.leads)
        order = ch.leads[turn:] + ch.leads[:turn]
        self.strong = ch.strong[take % len(ch.strong):] + ch.strong[:take % len(ch.strong)]
        # The first theme is sung by a lead that sings over the band (BRIGHT_TUNE): no draw of the take's is spent on it, so every note is
        # as it was and only who sings it changes; the low lead the turn came to first doubles it (octave_of) and may sing the second theme.
        if BRIGHT_TUNE and INSTRUMENTS[order[0]].home < SINGS_OVER:
            over = [name for name in order if INSTRUMENTS[name].home >= SINGS_OVER]
            if not over and (ch.style != "knight" or ch.weight >= BRIGHT_HEAVY):
                over = [name for name in self.strong if name in INSTRUMENTS and INSTRUMENTS[name].home >= SINGS_OVER]
            if over:
                order = (over[0],) + tuple(name for name in order if name != over[0])
        # Nor is it sung by a voice that carries a tune badly in this style (WEAK_TUNE), where another sings over the band.
        weak = WEAK_SINGERS.get(ch.style, ()) if WEAK_TUNE else ()
        if WEAK_TUNE and self.fam.bpm < SLOW_BPM:
            weak = weak + SLOW_WEAK.get(ch.style, ())
        unsung: tuple[str, ...] = ()            # the weak voices taken out of this take's order (none where none was in it)
        if any(name in weak for name in order):
            kept = tuple(name for name in order if name not in weak)
            if not any(INSTRUMENTS[name].home >= SINGS_OVER for name in kept):
                kept = tuple(name for name in self.strong if name in INSTRUMENTS and name not in weak
                             and INSTRUMENTS[name].home >= SINGS_OVER)[:1] + kept
            if any(INSTRUMENTS[name].home >= SINGS_OVER for name in kept):
                order, unsung = kept, tuple(name for name in order if name in weak)     # (else no other singer is that high: as it was)
        self.solo, self.mate, self.third = order[0], order[1 % len(order)], order[2 % len(order)]
        home = INSTRUMENTS[self.solo].home
        pool = [name for name in dict.fromkeys(order[1:] + ch.under + self.strong + tuple(pad for pad in ch.pads if pad in SINGERS))
                if name != self.solo]
        pool = [name for name in pool if name not in unsung] or pool or list(unsung)     # (the second theme has a singer of its own)
        far = [name for name in pool if abs(INSTRUMENTS[name].home - home) >= 5] or pool
        self.other = far[take % len(far)] if far else self.solo
        # In the valley a theme is sung by someone who has not stated it.
        stated = self.solo if self.fam.valley == "first" else self.other
        self.hush = next((name for name in order + (self.other,) if name != stated), stated)
        self.pad, self.pad_b = ch.pads[take % len(ch.pads)], ch.pads[(take + 1) % len(ch.pads)]
        # In the valley there is as little as there can be: broken chords on the harp, slowly, or two notes held.
        self.valley_way = "arp" if "arp" in ch.pad_ways else "drone" if "drone" in ch.pad_ways else "pad"
        spin = rng.randrange(2)
        self.way, self.way_b = ch.pad_ways[(take + spin) % len(ch.pad_ways)], ch.pad_ways[(take + spin + 1) % len(ch.pad_ways)]
        self.pluck, self.pluck_b = ch.plucks[take % len(ch.plucks)], ch.plucks[(take + 1) % len(ch.plucks)]
        spin = rng.randrange(2)
        self.figure, self.figure_b = ch.figures[(take + spin) % len(ch.figures)], ch.figures[(take + spin + 1) % len(ch.figures)]
        ways = ("two", "walk", "oct") if ch.busy >= 0.5 else ("long", "two", "walk")
        self.bass_way = rng.choice(ways)
        if ch.band and self.heavy:
            self.bass_way = "eight"
        self.bass_way_b = rng.choice([way for way in ways if way != self.bass_way])
        spin = rng.randrange(2)
        self.groove = GROOVES[ch.grooves[(take + spin) % len(ch.grooves)]]
        self.groove_b = GROOVES[ch.grooves[(take + spin + 1) % len(ch.grooves)]]
        # (2026-11-24: with brushes in hand "brushes" is the snare swept; the side stick and the hat of it, written for the house's kit, were not heard.)
        self.brushes = sounded(band_of(self.fam, take), "kit " + ch.kit) == "kit swept"
        if self.brushes:
            self.groove, self.groove_b = (GROOVES["swept"] if each is GROOVES["brushes"] else each for each in (self.groove, self.groove_b))
        # Music for wandering is often left unresolved, so that its mood carries into the quiet
        # after it: half the takes end on the fifth of the key, not on the key note. A fight
        # and the music of a great city come home.
        homeward = self.fight or "regal" in ch.kinds or rng.random() < 0.5
        self.rest = 0 if homeward else 4
        # The big drums and what marks an arrival (`war_drums` and `marks`). A fight has war
        # drums nearly all the way, and so has the heavy music for walking from each rise to the
        # moment it comes to. A lighter piece of the desert, the jungle or the highlands has
        # hand drums instead. Music for the night, the inn and the depths has none of this.
        walk = ch.role == "wander"
        hand = len(ch.kinds) < len(KINDS_ALL) and bool(set(ch.kinds) & {"desert", "jungle", "highland"})
        # (2026-11-17, evening, played: "just a bit light and wimpy in general", "dont hear much war drums", "in all genres".
        # Lively walking music of some weight has them too, softer (`soft_war`): not a dance, nor a hymn or a morning.)
        # (And from 21:50 the rhythmic lighter music a little lighter and calmer than that too, so long as its grooves are not
        # all the delicate ones (a music box, fireflies, rain on the roof keep none): "go a little harder this is not world
        # of fairy craft".)
        # (2026-11-18, "i hope you have been working on those war drums", "its okay if some light pieces dont": of the
        # lighter walking music only one take in thirty-five had them; the slower of it, busy from 0.35 (a snowfall, a
        # mirage, a frozen lake, a desert shrine, the ice fields), has them too now. Dances and the most delicate still
        # go without.)
        lively = walk and ((ch.weight >= 0.6 and ch.busy >= 0.55) or (ch.weight >= 0.5 and ch.busy >= 0.35 and not set(ch.grooves) <= set(DELICATE))) \
            and not set(ch.grooves) & set(DANCE_GROOVES)
        self.has_war = self.fight or (walk and self.heavy) or lively
        self.soft_war = self.has_war and not self.fight and not self.heavy
        self.has_frames = not ch.band and (self.has_war or (walk and ch.weight >= 0.6 and hand))
        self.hand = hand                                         # hand drums go under its second theme
        self.forge = (walk or self.fight) and any("anvil" in name for name in ch.grooves)   # the "ting" of its groove is an anvil
        self.embers = self.has_war and not ch.band and not self.forge and len(ch.kinds) < len(KINDS_ALL) and "infernal" in ch.kinds
        self.has_swell = self.fight or (walk and ch.weight >= 0.6)
        self.has_gong = self.has_war and not ch.band and ch.weight >= 0.9
        # The colours of Muse Percussion (2026-11-17, night: "Use more instruments get everything out of muse"): what an
        # orchestra's percussion section adds where the music is grim, light, regal, fiery or a storm.
        kinds = set(ch.kinds) if len(ch.kinds) < len(KINDS_ALL) else set()
        self.tam_tam = not ch.band and ((self.heavy and (bool(kinds & {"haunted", "infernal"}) or ch.role == "boss"))
                                        or (ch.role == "depths" and not ch.light))
        self.tree = not ch.band and (ch.light or "mystic" in kinds) and ch.role not in FIGHTS
        self.soft_roll = not ch.band and not self.has_swell and ch.role in ("wander", "night", "town", "ember", "camp") and ch.weight >= 0.4
        self.field = not ch.band and ch.role in ("wander", "town", "battleground", "battle", "boss") and \
            ("regal" in kinds or ch.role == "battleground" or "march" in ch.grooves)
        self.taikos = not ch.band and self.heavy and (bool(kinds & {"jungle", "infernal", "desert"}) or ch.role in ("battle", "boss", "battleground"))
        self.rumble = not ch.band and ch.role == "storm"
        self.grim = not ch.band and not ch.light and (bool(kinds & {"haunted", "infernal"}) or ch.role in ("boss", "depths"))

    def voice(self, channel: str, name: str, tag: str = "") -> Voice:
        have = self.voices[channel]
        if name + tag not in have:
            # Where it sits is drawn from its own name, so that a part brought in anywhere moves no one else's draws.
            place = random.Random("pan/%d/%d/%s" % (self.fam.seed, self.take, name + tag))
            have[name + tag] = Voice(shift=INSTRUMENTS[name].early, pan=place.uniform(-0.35, 0.35), instrument=name)
        return have[name + tag]

    def kit(self) -> Voice:
        have = self.voices["drums"]
        if "kit" not in have:
            have["kit"] = Voice(drums=True, instrument="kit " + self.ch.kit)
        return have["kit"]

    def put(self, channel: str, name: str, start: float, length: float, pitch: int, loud: float, tag: str = "",
            tied: bool = False) -> None:
        inst = INSTRUMENTS[name]
        if name == "fretless" and FRETLESS_FIRM is not None and not self.ch.band:
            loud = max(loud, FRETLESS_FIRM)                     # the fretless played to be heard (FRETLESS_FIRM)
        while pitch < inst.low:
            pitch += 12
        while pitch > inst.high:
            pitch -= 12
        if inst.held:
            # A bow or a breath needs a moment to speak: no note of theirs is shorter than this.
            # A note ends a little before the next is due; one that is `tied` on (a held chord
            # that goes straight into the next) only a twentieth of a second before.
            length = max(length - 0.05 * self.fam.bpm / 60.0 if tied else length * 0.97, 0.11 * self.fam.bpm / 60.0)
        self.voice(channel, name, tag).add(start, length, pitch, loud)

    def desk(self, name: str, rank: int, count: int) -> tuple[str, str]:
        """Who plays one note of a chord, and on which part: for the strings, the section whose
        line it is (`rank` counts the chord's notes from the bottom, `count` is how many it
        has); for anyone else, the instrument itself."""
        if name not in DESKS:
            return name, ""
        desks = DESKS[name][min(max(count, 2), 4)]
        return desks[min(max(rank, 0), len(desks) - 1)]

    def level(self, section: Section, bar: float) -> float:
        low, high = section.level
        return low + (high - low) * min(max(bar / max(section.bars, 1), 0.0), 1.0)

    @staticmethod
    def hard(level: float, weight: float = 1.0) -> float:
        """How hard a note is struck for how hard the music is being played."""
        return min(max(0.16 + 0.8 * level * weight, 0.05), 1.0)          # pianissimo to fortissimo ("more dynamic")

    def fit(self, line: Line, chords: list[Chord] | Chord, aim: float | None = 0.0, then: int | None = None) -> Line:
        """A bar or two of a tune quoted over other chords than it was written over; `chords` are the bars it is sung over. It is moved
        bodily so that it begins on a note of its first bar's chord, as near to `aim` scale steps away as it can.

        (2026-12-04, the audit of the writer: that was all. Only a fragment's first note was looked at, and its last was written to lead
        into a bar that is not sung here. In the opening, the build, the climb and the close, over takes 1 and 2 of every eighth family,
        418 takes: 35.9% of the notes of a beat or longer were off the chord under them, 10.9% a semitone over one of its notes or a
        tritone over its root, and 59.0% of the fragments ended off their chord.) A later bar of it is moved the least it can be, a step
        at the most under a chord of three notes, for its first note to be a note of the chord under it; a note of a beat or longer
        left off its chord moves on to it, as the tune's own long notes sit on theirs (`theme`), a step or two (`settled`); and its last
        note comes to rest on the chord, on the way to `then`, the note the tune goes on to. `aim` None: it stays where the tune has it,
        every bar of it, and only its long notes and its last are set on their chords (the theme's cadence in the close)."""
        under = [chords] if isinstance(chords, Chord) else list(chords)
        notes = line.notes

        def on(bar: int) -> set[int]:
            return {step % 7 for step in under[min(bar, len(under) - 1)].steps}

        def settled(step: int, chord: set[int], before: int | None, after: int | None, toward: int | None) -> int:
            """A note of a chord for a note that is off it. Where the note led by step into the note after it, one that still does (the
            cadence's last step home: C before D over an E-flat chord goes to the E-flat over the D); else one on the way to `toward`;
            else one within a third that is not the note before it or the note after it again, so that a moved note does not make
            three of a kind; else the nearest, and of two as near the upper."""
            found = [step + move for move in (1, -1, 2, -2, 3, -3) if (step + move) % 7 in chord]
            leads = after is not None and abs(step - after) == 1
            return min(found, key=lambda each: (leads and abs(each - after) != 1, toward is not None and (each - step) * (toward - step) <= 0,
                                                each in (before, after) or abs(each - step) > 2, abs(each - step), each == before, each == after,
                                                -each))

        whole = 0
        if aim is not None:
            moves = [move for move in range(-9, 10) if (notes[0][2] + move) % 7 in on(0)]
            whole = min(moves, key=lambda move: abs(move - aim))
        out: list[tuple[float, float, int, float]] = []
        move, here = whole, 0
        went: dict[int, int] = {}               # where each long note of this bar went: one that comes again goes the same way
        for index, (start, length, step, weight) in enumerate(notes):
            bar = int(start / self.beats + 1e-6)
            chord = on(bar)
            before = out[-1][2] if out else None
            if bar != here:
                here, went = bar, {}
                if aim is not None:
                    move = whole + min((each for each in (0, -1, 1, -2, 2, -3, 3) if (step + whole + each) % 7 in chord),
                                       key=lambda each: (abs(each), step + whole + each == before, each))
            step += move
            if step % 7 not in chord and index == len(notes) - 1:
                step = settled(step, chord, before, None, then + move if then is not None else None)
            elif step % 7 not in chord and length >= 1.0:
                if step not in went:
                    went[step] = settled(step, chord, before, notes[index + 1][2] + move, None)
                step = went[step]
            out.append((start, length, step, weight))
        return Line(out)

    def sing(self, channel: str, name: str, line: Line, at: float, key: Key, chords: list[Chord], first: float,
             loud: float = 1.0, octave: int = 0, tag: str = "", even: float = 0.0, blue: bool | None = None, dry: bool = False) -> list[list[float]]:
        """Gives a line to an instrument, in its register, and says what it was given: (start, length, pitch, loud) for each note.
        `chords` are the bars of the part of the story the line is in, which begins at `first`. `blue`: the line is bent as a band's
        lead guitar bends it (`blues`); left unsaid, a band's lead guitar's is and nobody else's. A solo never is. `dry`: nothing is
        written down, only said."""
        inst = INSTRUMENTS[name]
        def chord_at(beat: float) -> Chord:
            return chords[min(max(int((beat - first) / self.beats + 1e-6), 0), len(chords) - 1)]
        near = inst.home + 12 * octave
        pitches = [key.pitch(step, near, chord_at(at + start)) for start, _, step, _ in line.notes]
        if blue is None:
            blue = bool(self.ch.band) and name == "lead guitar"
        if blue and tag != " solo":
            # (2026-12-04: the bend was made last, on the lead guitar alone, with a guard that left a note unbent where the bend would
            # leave the guitar's range (2026-11-23), so whoever sang the line beside it had other notes: a semitone from the guitar's on
            # 29.9% of the notes they began together at the arrivals and summits, 120 band takes.) The line is bent before it is put in
            # anyone's range, by its notes and its chords alone, so that everyone it is given to has the same notes, octaves apart.
            pitches = [blues(pitch, key.tonic, tuple(key.pitch(step % 7, 60, chord) % 12 for step in chord.steps))
                       for pitch, chord in zip(pitches, (chord_at(at + start) for start, _, _, _ in line.notes))]
        shift = 0
        while max(pitches) + shift > inst.high:
            shift -= 12
        while min(pitches) + shift < inst.low:
            shift += 12
        placed = []
        for (start, length, _, weight), pitch in zip(line.notes, pitches):
            pitch += shift
            # A line wider than the instrument: the notes it cannot reach come an octave in.
            while pitch > inst.high:
                pitch -= 12
            while pitch < inst.low:
                pitch += 12
            # `even`: how far the line keeps its strength from note to note (at the big moments the tune does not dip
            # to mezzo-forte between its accents).
            weight = weight + (1.0 - weight) * even
            placed.append([at + start, length * (0.96 if inst.held else 1.0), pitch, min(weight * loud, 1.0)])
        for start, length, pitch, weight in () if dry else placed:
            self.voice(channel, name, tag).add(start, length, pitch, weight)
        return placed

    def answer(self) -> None:
        """A band's lead guitar answers its own long notes (LEAD_ANSWERS, `_answered`), over its whole part once it is written,
        so that a phrase's held last note can run into the next phrase."""
        if not (LEAD_ANSWERS and self.ch.band):
            return
        voice = self.voices["lead"].get("lead guitar")
        if voice is None or not voice.notes:
            return
        from .score import Note
        ordered = sorted(voice.notes, key=lambda note: (note.start, note.pitch))
        def key_at(at: float) -> Key:
            found = self.spans[0][2]
            for section, first, key, _ in self.spans:
                if first <= at + 1e-6:
                    found = key
            return found
        head = self._theme_head(ordered) if ANSWERS_SING_THE_THEME else None
        placed = self._answered([[note.start, note.length, note.pitch, note.loud] for note in ordered], key_at, INSTRUMENTS["lead guitar"],
                                head)
        voice.notes = [Note(start, length, pitch, loud) for start, length, pitch, loud in placed]

    def sing_low(self) -> None:
        """A character that is `low`: whoever sings its tunes with the middle of their notes at A4 or over (LOW_TOP) sings them an octave
        down, where all but a few of them can be (those stay). A solo, its twin and the wired guitars stay where they are."""
        if not self.ch.low:
            return
        for name, voice in self.voices["lead"].items():
            inst = INSTRUMENTS[voice.instrument]
            if not voice.notes or inst.wired or name.endswith((" solo", " twin")):
                continue
            pitches = sorted(note.pitch for note in voice.notes)
            down = [pitch for pitch in pitches if pitch - 12 >= inst.low]
            if pitches[len(pitches) // 2] < LOW_TOP or len(down) < 0.97 * len(pitches):
                continue
            for note in voice.notes:
                if note.pitch - 12 >= inst.low:
                    note.pitch -= 12

    def _theme_head(self, ordered: list) -> list[int] | None:
        """The first theme's opening on the lead guitar: the pitches of its first four notes (one to an onset), or None where
        the song has no first theme or its lead plays fewer than four notes there."""
        for section, first, _, _ in self.spans:
            if section.sings in ("first", "call"):
                end = first + section.bars * self.beats
                onsets: dict[float, int] = {}
                for note in ordered:
                    if first - 1e-6 <= note.start < end:
                        onsets.setdefault(round(note.start, 4), note.pitch)
                head = [onsets[at] for at in sorted(onsets)][:4]
                return head if len(head) == 4 and len(set(head)) > 1 else None
        return None

    def _answered(self, placed: list, key_at, inst, head: list[int] | None = None) -> list:
        """A band's lead guitar answers its own long notes (2026-11-19: "still need more complex leads and riffs"): where the
        tune holds a note two and a half beats or more and its next phrase begins within two and a half beats of the hold's
        end, the breath between them takes a run into the next phrase's first note, four quick notes of the blues scale
        (the minor pentatonic) climbing or falling to it, ending as that note begins; the held note keeps a beat and a half
        at least. Every other long note, so the tune still sings.

        With the first theme's opening (`head`, ANSWERS_SING_THE_THEME; 2026-11-19, the judges: SongEval's coherence and
        musicality fell with the answers' scale runs, figures that are no part of the song): the run is that opening's shape
        on the same ladder of the blues scale, quick, set so that its last note is the step beside the next phrase's first,
        approached the way the opening's own last move goes. Where it would leap more than a sixth from the held note or
        leave the guitar's range, the scale run is played."""
        fast = 0.25 if self.fam.bpm <= 150 else 0.5
        count = int(round(1.0 / fast))
        out, answered = [], 0
        for index, (start, length, pitch, weight) in enumerate(placed):
            following = placed[index + 1] if index + 1 < len(placed) else None
            if following is None or length < 2.5 or following[0] - (start + length) > 2.5 or following[0] <= start:
                out.append([start, length, pitch, weight])
                continue
            answered += 1
            begin = following[0] - count * fast
            if answered % 2 == 0 or begin < start + 1.5:
                out.append([start, length, pitch, weight])
                continue
            goal = following[2]
            scale = sorted({key_at(start).tonic + 12 * octave + step for octave in range(1, 9) for step in BLUES})
            sung = self._head_run(head, scale, pitch, goal, count) if head else None
            if sung and all(inst.low <= note <= inst.high for note in sung):
                out.append([start, min(length, begin - start - 0.04), pitch, weight])
                for each, note in enumerate(sung):
                    out.append([begin + each * fast, fast * 0.92, note, min(weight * (0.82 + 0.04 * each), 1.0)])
                continue
            if goal >= pitch:
                run = [note for note in scale if pitch < note < goal][-count:]
                while len(run) < count:
                    run.insert(0, max([note for note in scale if note < (run[0] if run else goal)], default=goal - 3))
            else:
                run = [note for note in scale if goal < note < pitch][::-1][-count:]
                while len(run) < count:
                    run.insert(0, min([note for note in scale if note > (run[0] if run else goal)], default=goal + 3))
            if any(note < inst.low or note > inst.high for note in run):
                out.append([start, length, pitch, weight])
                continue
            out.append([start, min(length, begin - start - 0.04), pitch, weight])
            for each, note in enumerate(run):
                out.append([begin + each * fast, fast * 0.92, note, min(weight * (0.82 + 0.04 * each), 1.0)])
        return out

    def _rubs(self, at: float, length: float, shape: tuple) -> bool:
        """Whether the lead guitar sounds a note, across a chord struck at `at` for `length` beats, a semitone or a tritone from
        one of the chord's (MOVES_LISTEN; 2026-11-19, the judges: SongEval's musicality fell with the riff's moves). The rhythm
        guitar is written after the lead, so it can listen: where the tune holds the major third of the I, the IV's chord
        would rub a semitone against it, and the riff stays on the I there."""
        if MOVES_LISTEN_ALL and any(self._tune_rubs(at, length, pitch) for pitch in shape):
            return True
        voice = self.voices["lead"].get("lead guitar")
        if voice is None or not voice.notes:
            return False
        if getattr(self, "_lead_index", None) is None or self._lead_index[0] is not voice.notes:
            ordered = sorted(voice.notes, key=lambda note: note.start)
            self._lead_index = (voice.notes, ordered, [note.start for note in ordered],
                                max((note.length for note in ordered), default=0.0))
        _, ordered, starts, longest = self._lead_index
        import bisect
        for note in ordered[bisect.bisect_left(starts, at - longest):bisect.bisect_left(starts, at + length)]:
            if note.start < at + length and note.start + note.length > at + 0.05:
                if any((note.pitch - pitch) % 12 in (1, 6, 11) for pitch in shape):
                    return True
        return False

    @staticmethod
    def _head_run(head: list[int], scale: list[int], held: int, goal: int, count: int) -> list[int] | None:
        """The first theme's opening as an answer's run (see `_answered`): its last `count` notes' shape in steps of the
        ladder `scale`, set to end on the step beside `goal`, or None where it does not fit. Where the opening climbs and the
        next phrase begins below the held note (or the other way round), the shape is turned upside down: the same figure
        falling into the phrase."""
        place = lambda pitch: min(range(len(scale)), key=lambda index: abs(scale[index] - pitch))
        steps = [place(each) for each in head[-count:]]
        shape = [each - steps[0] for each in steps]
        if len(set(shape)) < 2:
            return None
        if shape[-1] * (goal - held) < 0:
            shape = [-each for each in shape]
        rising = shape[-1] > shape[-2] if shape[-1] != shape[-2] else goal >= held
        last = place(goal) + (-1 if rising else 1)
        indices = [last - shape[-1] + each for each in shape]
        if min(indices) < 0 or max(indices) >= len(scale):
            return None
        run = [scale[index] for index in indices]
        if abs(run[0] - held) > 9 or run[-1] == goal:
            return None
        return run

    def spots(self, where: str) -> list[tuple[float, float]]:
        """The moments in a bar a drum pattern names, each with how strongly it is struck."""
        beats, pulse = self.beats, self.pulse
        starts = self.starts
        simple = pulse == 1.0
        count = int(round(beats / pulse))
        pulses = [index * pulse for index in range(count)]
        if where == "down":
            return [(0.0, 1.0)]
        if where == "groups":
            return [(start, 1.0 if start == 0 else 0.85) for start in starts]
        if where == "pulses":
            return [(each, 1.0 if each in starts else 0.7) for each in pulses]
        if where == "back":
            if simple and count == 5 and self.ch.band:
                return [(1.0, 1.0), (4.0, 1.0)]                     # (a band's five: three and two, the snare on the second and the fifth)
            if simple:
                return [(each, 1.0) for each in pulses if int(each) % 2 == 1] if count != 3 else [(1.0, 0.9), (2.0, 1.0)]
            return [(start, 1.0) for start in starts[1:]]
        if where == "offs":
            return [(each, 0.8) for each in pulses if each not in starts]
        if where == "halves":
            return [(index * pulse / 2, 1.0 if index % 2 == 0 and index * pulse / 2 in starts else 0.75 if index % 2 == 0 else 0.55)
                    for index in range(count * 2)]
        if where == "ands":
            return [(each + pulse / 2, 0.8) for each in pulses]
        if where == "gallop":
            if simple:
                return [(each + off, loud) for each in pulses for off, loud in ((0.0, 1.0), (0.5, 0.6), (0.75, 0.7))]
            return [(start + off, loud) for start in starts for off, loud in ((0.0, 1.0), (1.0, 0.7))]
        if where == "last":
            return [(beats - pulse, 0.8)]
        if where == "kick":                      # a rock kick: the one and the three
            return [(0.0, 1.0), (2.0, 0.9)] if simple and count == 4 else [(start, 1.0 if start == 0 else 0.9) for start in starts]
        if where == "kick busy":                 # ...and a push before the three
            if simple and count == 4:
                return [(0.0, 1.0), (1.5, 0.7), (2.0, 0.95), (3.5, 0.6)]
            return [(start, 1.0 if start == 0 else 0.9) for start in starts] + [(beats - pulse, 0.6)]
        if where == "three":
            return [(0.0, 1.0), (1.5, 0.85), (3.0, 0.9)] if simple and count == 4 else [(start, 1.0 if start == 0 else 0.85) for start in starts]
        if where == "mid":
            return [(starts[1] if len(starts) > 1 else pulse * (count // 2), 0.9)]
        raise ValueError("No such place in the bar: %r" % where)

    # --- the tunes ---------------------------------------------------------------------------
    def lead(self) -> None:
        ch, rng, beats, fam = self.ch, self.rng, self.beats, self.fam
        period = fam.period
        solo, mate, third, other, hush, strong = self.solo, self.mate, self.third, self.other, self.hush, self.strong
        first_chords = next(chords for section, _, _, chords in self.spans if section.whose == "first")[:period]
        second_chords = next(chords for section, _, _, chords in self.spans if section.whose == "second")[:period]
        # The first theme, and the same again with its leaps filled in; a second theme, which is
        # broad where the first is busy and busy where the first is broad; a slower line to go
        # under each; and the second theme made to fit the first one's chords, for the summit.
        tune = theme(rng, fam, first_chords, ch.busy)
        again = varied(rng, tune)
        adorned = decorated(random.Random(fam.seed * 17 + self.take * 3 + 1), tune)    # its own draw: the rest of the take's are as they were
        broad = ch.busy >= 0.5
        tune_b = theme(rng, fam, second_chords, ch.busy * 0.45 if broad else min(ch.busy + 0.55, 1.0), way="second", broad=broad,
                       unlike=tune)
        again_b = varied(rng, tune_b)
        under = answer(rng, fam, first_chords, tune)
        under_b = answer(rng, fam, second_chords, tune_b)
        counter = recast(tune_b, first_chords, beats)
        self.tune, self.second, self.counter = tune, tune_b, counter
        # A moment's singers have the first theme, the second under it; where a form's chorus is the second (FORMS) it is the other way about.
        chorus = {"first": ((tune, again, adorned), under, counter)}
        if ch.form:
            chorus["second"] = ((tune_b, again_b, decorated(random.Random(fam.seed * 17 + self.take * 3 + 2), tune_b)), under_b,
                                recast(tune, second_chords, beats))
        else:
            chorus["second"] = chorus["first"]
        whole, half = period * beats, period // 2 * beats
        # (Character.grows) The next way a theme is told, where the song does so; as each place has it written where it does not.
        own = random.Random(fam.seed * 17 + self.take * 3 + 11)                        # its own draws: the take's are as they were
        ways = {"first": retold(own, tune, again, adorned, first_chords, beats), "second": retold(own, tune_b, again_b, chorus["second"][0][2] if ch.form else decorated(own, tune_b),
                                                                                                 second_chords, beats)} if ch.grows else {}
        said = {"first": 0, "second": 0}

        def next_of(whose: str, as_it_was: Line) -> Line:
            if not ways:
                return as_it_was
            said[whose] += 1
            return ways[whose][(said[whose] - 1) % len(ways[whose])]

        def turns(bars: int) -> list[tuple[int, bool]]:
            """The statements of a theme that a part of the story has room for: the bar each
            begins at, and whether it is the whole theme or only its second half."""
            out, at = [], 0
            while bars - at >= period:
                out.append((at, True))
                at += period
            if bars - at >= period // 2:
                out.append((at, False))
            return out

        def octave_of(second: str, first: str) -> int:
            """Where a second player doubles a tune. In its own register: that is an octave
            off where the two sit far apart (horns under the violins) and the same notes where
            they sit close (a trumpet with the violins). A high woodwind or a bell that sits
            close goes an octave above."""
            return 1 if second in HIGH and INSTRUMENTS[second].home - INSTRUMENTS[first].home < 7 else 0

        def quoted(line: Line, since: int, until: int, under: list[Chord], aim: float | None = 0.0) -> Line:
            """The bars of a tune from `since` up to `until`, set on the chords they are sung over here (`fit`), which is told the note
            the tune goes on to after them."""
            then = next((step for start, _, step, _ in line.notes if start >= until * beats - 1e-6), None)
            return self.fit(line.cut(since * beats, until * beats), under, aim, then)

        def begins(after: Section) -> Line:
            """What the part after a rise sings first, as the arrival and the summit choose it below, and not yet said (`next_of`)."""
            whose = after.whose if ch.form else "first"
            if after.sings == "arrival" and ways:
                return ways[whose][said[whose] % len(ways[whose])]
            return chorus[after.whose or "first"][0][0]

        # (In a calm piece the rise's singers go on with the strongest at the first arrival, CALM_ARRIVAL_JOINS: see the arrival.)
        joiners = [name for name in dict.fromkeys((solo, mate)) if name not in strong[:2]] \
            if CALM_ARRIVAL_JOINS and not ch.band and calm(ch.role, ch.busy) else []

        def landing(name: str, run: Line, goal: int, floor: int, at: float, key: Key, chords: list[Chord], first: float,
                    blue: bool) -> tuple[Line, int] | None:
            """Where a rise's run comes to rest under `goal`, the first note its player sings next, in the player's range and over
            `floor`: the run, or as much of its end as can be, and the octave it is sung at; None where none of it can (`run_up`)."""
            for skip in range(len(run.notes)):
                mine = Line(run.notes[skip:])
                def placed(octave: int, mine: Line = mine) -> list:
                    return self.sing("lead", name, mine, at, key, chords, first, octave=octave, blue=blue, dry=True)
                octave = min((0, -1, 1), key=lambda each: abs(goal - 2 - placed(each)[-1][2]))
                notes = placed(octave)
                if 0 <= goal - notes[-1][2] <= 5 and notes[0][2] >= floor:
                    return mine, octave
            return None

        lowered: list[tuple] = []           # the runs of a low character's singers, read again once every part is written (below)

        for place, (section, first, key, chords) in enumerate(self.spans):
            bars, part = section.bars, section.sings
            sung_first, under_it, counter_to = chorus[section.whose or "first"]

            def sing(name: str, line: Line, bar: float, loud: float, octave: int = 0, tag: str = "", among: tuple[str, ...] = ()) -> list:
                even = 0.55 if part in ("arrival", "summit") and tag != " under" else 0.0
                # (2026-12-04) `among` is whoever sings this line at the same time: where a band's lead guitar is one of them, all of
                # them have the line as the guitar bends it (`Take.sing`), the same notes octaves apart.
                blue = bool(ch.band) and "lead guitar" in (name, *among)
                return self.sing("lead", name, line, first + bar * beats, key, chords, first, loud=loud, octave=octave, tag=tag, even=even,
                                 blue=blue)

            def twin(name: str, sung: list, loud: float) -> None:
                """Twin guitars: over each note the lead was given, a third (`third_over`); the whole statement an octave down, a sixth
                under the lead, where a third over its top would be out of the guitar's range."""
                inst = INSTRUMENTS[name]
                over = [third_over(int(pitch), key, chords[min(max(int((start - first) / beats + 1e-6), 0), len(chords) - 1)])
                        for start, _, pitch, _ in sung]
                down = 12 if max(over) > inst.high else 0
                voice = self.voice("lead", name, " twin")
                for (start, length, _, weight), pitch in zip(sung, over):
                    voice.add(start, length, pitch - down if pitch - down >= inst.low else pitch - down + 12, weight * loud)

            def run_up(players: list[str]) -> None:
                """The last bar of a rise runs up to the note the tune will begin with, and stops short of the bar line: a breath before
                the arrival. (2026-12-04, the audit of the writer: it ran to the first theme's first note and an octave, and stopped a step
                under that: a seventh over the note the tune then began on, in 78.8% of the voices that went on to sing it, takes 1 and 2
                of every eighth family; and 61.1% of its notes of a beat or longer were off the chord.) It stops a step under the first
                note of what the next part sings first (the second theme, where that is the chorus), in the octave whoever sings on will
                sing it in; and where its notes are a beat long it climbs the notes of the bar's chord, not the scale. Whoever does not
                sing on runs where the run always ran.
                (2026-12-04, the same day: moved down an octave for everyone, into the lowest notes of a player's range, the runs broke
                what is done to a part once it is written. Over the same takes, in a low character's song a voice whose tune sits at A4
                or over is sung an octave down where all but a few of its notes can go (`sing_low`): a run's lowest could not, so 27
                voices stayed an octave up through the song, and in 57 of 828 runs of a voice that sings on and 52 of 886 of one that
                does not the run came apart, its first notes an octave over the rest (1 and 2 before). And of the 680 first and second
                takes of the slow Warcraft families of the orchestra's own, 5 had their tune given to the violins otherwise
                (`lift_low_tune`), and 7 others had 14 notes of it, a run's lowest, put an octave out of the line there. Now: 2 voices,
                no run apart, the violins' tunes as they were; a voice that goes on waits for the tune without a run at 17.7% of the
                rises, 14.5% before.)"""
                room = beats - self.breath
                step = min(self.pulse / 2 if fam.bpm < 110 else self.pulse, room / 2)
                count = max(int(round(room / step)), 2)
                after = self.spans[place + 1] if place + 1 < len(self.spans) else None
                tune_next = begins(after[0]) if after is not None else tune
                top = tune_next.notes[0][2]
                rungs = [top - (count - index) for index in range(count)]
                if step >= 1.0:
                    sounding = {note % 7 for note in chords[bars - 1].steps}
                    rungs = [each for each in range(top - 7 * count, top) if each % 7 in sounding][-count:]
                run = Line([(index * step, step, rungs[index], 0.7 + 0.3 * index / count) for index in range(count)])
                among = tuple(players)
                blue = bool(ch.band) and "lead guitar" in among
                at, loud = first + (bars - 1) * beats, self.hard(section.level[1])

                running: list[tuple[str, Line, int]] = []
                for name in players:
                    if after is None or not (name in strong[:2] or (after[0].sings == "arrival" and name in joiners)):
                        # Whoever does not sing on lands on nothing of its own: it runs the whole run where the rise's run always ran,
                        # an octave over the run of whoever sings on, its last note a step under the tune's first note an octave up.
                        running.append((name, run, 1))
                        continue
                    # Where this player's tune will begin: in the octave they sing it in; a light arrival's second player a third above it.
                    nxt, nxt_first, nxt_key, nxt_chords = after
                    above = nxt.sings == "arrival" and ch.light and not ch.band and name in strong[1:2]
                    goal = self.sing("lead", name, tune_next.moved(steps=2) if above else tune_next, nxt_first, nxt_key, nxt_chords, nxt_first,
                                     octave=octave_of(name, strong[0]) if name != strong[0] else 0, blue=blue, dry=True)[0][2]
                    # A player whose range ends over the run's first notes joins it where it can, and one that has no note of it
                    # under where its tune begins waits for the tune. Nor does the run go into the lowest minor third of the player's
                    # range, where quick notes speak late and dull.
                    inst = INSTRUMENTS[name]
                    found = landing(name, run, goal, inst.low + 3, at, key, chords, first, blue)
                    if found is not None:
                        running.append((name, *found))
                        if ch.low and not inst.wired:
                            lowered.append((name, run, goal, at, key, chords, first, blue, loud))
                # (Where nobody can, they all run as the run is written: a rise does not end on a silent bar.)
                for name, mine, octave in running or [(name, run, 0) for name in players]:
                    sing(name, mine, bars - 1, loud, octave=octave, among=among)

            if part == "open":
                # A hint of the first theme: its first two bars, alone, and again from someone else.
                at = min(1, bars - 1)
                sing(solo, quoted(tune, 0, min(2, bars - at), chords[at:at + 2]), at, self.hard(section.level[0], 0.9))
                if bars >= 6:
                    at = bars // 2 + 1
                    sing(mate, quoted(tune, 0, 2, chords[at:at + 2], aim=rng.choice((-3, 2, 4))), at,
                         self.hard(self.level(section, at), 0.85))
                if bars >= 14:
                    at = bars * 3 // 4 + 1
                    sing(third, quoted(tune, 0, 2, chords[at:at + 2], aim=rng.choice((-2, 3))), at,
                         self.hard(section.level[1], 0.85))
            elif part == "rest":
                pass                                               # (the riff has it)
            elif part == "call":
                # A riff song's verse: the lead calls two bars of the theme, and leaves two for the riff to answer; the second time round the other
                # player does.
                for index, (bar, full) in enumerate(turns(bars)):
                    caller, line = ((solo, tune), (mate, again))[index % 2] if section.part == "first" else ((mate, again), (solo, adorned))[index % 2]
                    line = next_of("first", line)
                    loud = self.hard(self.level(section, bar + period // 2))
                    begin = 0 if full else period // 2
                    for phrase in range(begin, period, 4):
                        sing(caller, line.cut(phrase * beats, (phrase + 2) * beats), bar + phrase - begin, loud)
            elif part == "solo":
                # A jam's first solo, over the head's changes: whoever can of those who do not take the last one.
                able = SOLOISTS_LOW if ch.low else SOLOISTS
                player = next((name for name in (mate, other, third, solo) if name in able and name != strong[0]), None) \
                    or next((name for name in (*strong, solo) if name in able), None)
                if player is None:
                    for bar, full in turns(bars):
                        sing(mate, again if full else again.cut(half, whole), bar, self.hard(self.level(section, bar + period // 2)))
                else:
                    own = random.Random(fam.seed * 31 + self.take * 7 + 6)
                    inst = INSTRUMENTS[player]
                    top = min(inst.high, SOLO_TOP.get(player, inst.high))
                    reach = [step for step in range(-14, 22) if inst.low + 2 <= key.pitch(step, inst.home) <= top]
                    length = min(bars, 16 if period <= 8 else period)
                    for bar in range(0, bars - length + 1, length):
                        mine = [chords[min(bar + each, len(chords) - 1)] for each in range(length)]
                        sing(player, guitar_solo(own, tune, length, beats, self.pulse, fam.bpm, mine, key.mode, min(reach), max(reach),
                                                 two=able.get(player, True), harp=player == "harmonica"),
                             bar, self.hard(self.level(section, bar + length // 2)), tag=" solo")
                        self.solo_key = key
            elif part in ("first", "again"):
                # The first theme: stated, then again by another with its leaps filled in, then
                # by a third, then by two together. What room is left is its second half once more.
                # (A form's second verse, "again", sets out where the first left off.)
                for index, (bar, full) in enumerate(turns(bars), start=1 if part == "again" else 0):
                    loud = self.hard(self.level(section, bar + period // 2))
                    told = next_of("first", again if not full or index % 4 == 1 else tune)
                    if not full:
                        sing(third if third != solo else mate, told.cut(half, whole), bar, loud * 0.9)
                    elif index % 4 == 0:
                        sing(solo, told, bar, loud)
                    elif index % 4 == 1:
                        sing(mate, told, bar, loud)
                    elif index % 4 == 2:
                        # A conversation: the question from one player, the answer from another (2026-11-17, night: in the
                        # orchestral scores studied, who is playing changes every two bars or so; here it changed only
                        # from one statement of a theme to the next).
                        answering = solo if solo != third else mate
                        sing(third, told.cut(0, half), bar, loud)
                        sing(answering, told.cut(half, whole), bar + period // 2, loud)
                    else:
                        sing(solo, told, bar, loud, among=(mate,))
                        sing(mate, told if ways else again, bar, loud * 0.9, octave=1 if mate != solo else -1, among=(solo,))
                    if full and index >= 1 and not ch.band and ch.under:
                        # From its second statement the theme has a slower line under it (2026-11-16, played: "not
                        # enough instruments in each track"): it is stated alone once, then the band fills in.
                        below = ch.under[index % len(ch.under)]
                        if below not in (solo, mate, third):
                            sing(below, under, bar, loud * 0.7, tag=" under")
            elif part == "second":
                # The second theme, from someone who sits well away from the first one's singer;
                # the second time another has it and the first singer goes underneath.
                partner = next((name for name in (mate, third, solo) if name != other), other)
                for index, (bar, full) in enumerate(turns(bars)):
                    loud = self.hard(self.level(section, bar + period // 2), 0.95)
                    told = next_of("second", again_b if full and index % 3 == 1 else tune_b)
                    if not full:
                        sing(other, told.cut(half, whole), bar, loud * 0.9)
                    elif index % 3 == 0:
                        sing(other, told, bar, loud)
                    elif index % 3 == 1:
                        sing(partner, told, bar, loud)
                        if INSTRUMENTS[other].held and other != partner:
                            sing(other, under_b, bar, loud * 0.7, tag=" under")
                    else:
                        sing(other, told, bar, loud, among=(partner,))
                        sing(partner, told if ways else again_b, bar, loud * 0.9, octave=1 if partner != other else -1, among=(other,))
                    already = index % 3 == 1 and INSTRUMENTS[other].held and other != partner
                    if full and index >= 1 and not already and not ch.band and ch.under:
                        below = ch.under[(index + 1) % len(ch.under)]
                        if below not in (other, partner):
                            sing(below, under_b, bar, loud * 0.7, tag=" under")
            elif part == "build":
                # The first theme's first bar and its second, turn about, each time a little
                # higher; more players as it goes, and closer together.
                bar, count, players = 0, 0, [solo]
                while bar < bars - 1:
                    along = bar / bars
                    which = count % 2 if along < 0.6 else 0
                    piece = quoted(tune, which, which + 1, chords[bar:bar + 1], aim=round(along * 6) - 2)
                    for name in players:
                        sing(name, piece, bar, self.hard(self.level(section, bar), 0.95), among=tuple(players))
                    if along >= 0.4 and mate not in players:
                        players.append(mate)
                    if along >= 0.7 and strong[0] not in players:
                        players.append(strong[0])
                    bar += 2 if along < 0.5 else 1
                    count += 1
                run_up(players)
            elif part == "arrival":
                # The first arrival: the first theme from whoever is strongest, a second strong
                # player joining for the second time round, and a slower line underneath; in a calm
                # piece the rise's singers on with the strongest the first time (CALM_ARRIVAL_JOINS, `joiners`).
                for index, (bar, full) in enumerate(turns(bars)):
                    use = next_of(section.whose if ch.form else "first", sung_first[index % 3 if full else 0])
                    use = use if full else use.cut(half, whole)
                    loud = self.hard(section.level[0])
                    second = len(strong) > 1 and full and (index >= 1 or ch.weight >= 0.9 or not ch.band)
                    sing(strong[0], use, bar, loud, among=strong[1:2] if second else ())
                    for name in (joiners if index == 0 else ()):
                        sing(name, use, bar, loud * 0.8, octave=octave_of(name, strong[0]))
                    if second:
                        # (In light music the second player has the tune a third above, not the same notes.)
                        sing(strong[1], use.moved(steps=2) if ch.light and not ch.band else use, bar, loud * 0.92,
                             octave=octave_of(strong[1], strong[0]), among=strong[:1])
                    if ch.under and full:
                        sing(ch.under[0], under_it, bar, loud * 0.75, tag=" under")
            elif part == "valley":
                # The valley: one of the themes from a single player who has not stated it, and
                # where there is time, again from another.
                sung, sung_again = (tune, again) if section.whose == "first" else (tune_b, again_b)
                echo = next((name for name in (mate, third, other, solo) if name != hush), hush)
                # (A band's valley is quiet only if its tune is: a distorted guitar is as loud played softly. In a heavy
                # band's the clean guitar has it and answers itself; in a lighter band's it stands in for the distorted
                # lead only. Measured on the night of 2026-11-17: the heavy band's pieces went from 8 dB between their
                # quietest and loudest parts to 17 to 20.)
                if ch.band and self.heavy:
                    hush = echo = "guitar"
                elif ch.band:
                    hush, echo = ("guitar" if name == "lead guitar" else name for name in (hush, echo))
                for index, (bar, full) in enumerate(turns(bars)):
                    loud = self.hard(self.level(section, bar + period // 2), 0.9)
                    told = next_of(section.whose, sung_again if full and index % 2 else sung)
                    if not full:
                        sing(hush, told.cut(half, whole), bar, loud * 0.9)
                    elif index % 2 == 0:
                        sing(hush, told, bar, loud)
                    else:
                        sing(echo, told, bar, loud * 0.95)
            elif part == "climb":
                # The climb. First the second theme's opening, handed from one player to another
                # and back; then the first theme's first bar, higher each time and closer
                # together, the strong players coming in one by one.
                pair = [other, next((name for name in (mate, solo, third) if name != other), other)]
                turn, bar, count = bars // 3, 0, 0
                while bar + 2 <= turn:
                    piece = quoted(tune_b, 0, 2, chords[bar:bar + 2], aim=round(4 * bar / max(turn, 1)) - 3)
                    sing(pair[count % 2], piece, bar, self.hard(self.level(section, bar), 0.9))
                    bar += 2
                    count += 1
                bar, count, players = turn, 0, [solo]
                while bar < bars - 1:
                    along = bar / bars
                    which = count % 2 if along < 0.75 else 0
                    piece = quoted(tune, which, which + 1, chords[bar:bar + 1], aim=round((along - 0.33) * 9) - 2)
                    for name in players:
                        sing(name, piece, bar, self.hard(self.level(section, bar), 0.95), among=tuple(players))
                    if along >= 0.5 and mate not in players:
                        players.append(mate)
                    if along >= 0.66 and strong[0] not in players:
                        players.append(strong[0])
                    if along >= 0.85 and strong[-1] not in players:
                        players.append(strong[-1])
                    bar += 2 if along < 0.66 else 1
                    count += 1
                run_up(players)
            elif part == "summit":
                # The summit: the first theme from everyone strong, and underneath it the
                # second theme, made to fit these chords. Where the theme comes round more
                # than once, the first time has only the slower line under it, so that the
                # two themes together are the last thing to arrive.
                stated = turns(bars)
                whole_turns = sum(1 for _, full in stated if full)
                several = whole_turns > 1
                below = ch.under or ((other,) if other not in strong else ())
                soloist = ch.band and strong[0] == "lead guitar" and several and SOLOS
                solo_turns = 1
                if MOST_SOLOS:
                    # (2026-11-19, 13:15: "most songs should have solos".) Whoever leads the band's summit takes it, the fiddle,
                    # the mandolin, the harmonica or the whistle as well as the lead guitar; and a summit of the theme and half
                    # of it again has room for one, the half after it. Where the theme is eight bars and the summit states it
                    # three times or more, the solo takes two of them: sixteen bars, as a solo wants.
                    soloists = SOLOISTS_LOW if ch.low else SOLOISTS
                    soloist = ch.band and strong[0] in soloists and whole_turns >= 1 and len(stated) > 1 and SOLOS
                    if period <= 8 and whole_turns >= 3 and stated[1][1]:
                        solo_turns = 2
                for index, (bar, full) in enumerate(stated):
                    use = sung_first[index % 3] if full else sung_first[0].cut(half, whole)
                    loud = self.hard(section.level[0])
                    if soloist and 0 < index < solo_turns:
                        continue                                  # (the solo's second eight bars)
                    if soloist and index == 0 and full:
                        # The guitar solo: the summit's first time round is the lead's alone over the band, and the theme
                        # comes back after it, the twin guitars with it. On a voice of its own, so that it has its own
                        # colour (an echo, no pedal) and keeps the five notes of the key it is written in.
                        own = random.Random(fam.seed * 31 + self.take * 7 + 5)          # its own draws: the take's are as they were
                        player = INSTRUMENTS[strong[0]]
                        solo_top = min(player.high, SOLO_TOP.get(strong[0], player.high))     # where a solo sings (SOLO_TOP)
                        reach = [step for step in range(-14, 22) if player.low + 2 <= key.pitch(step, player.home) <= solo_top]
                        length = period * solo_turns
                        mine = [chords[min(bar + each, len(chords) - 1)] for each in range(length)]
                        sing(strong[0], guitar_solo(own, tune, length, beats, self.pulse, fam.bpm, mine, key.mode, min(reach), max(reach),
                                                    two=SOLOISTS_LOW.get(strong[0], True), harp=strong[0] == "harmonica"),
                             bar, loud, tag=" solo")
                        self.soloed = True
                        self.solo_bars = bar + length
                        self.solo_key = key
                        continue
                    sung = sing(strong[0], use, bar, loud, among=strong[1:2])
                    if len(strong) > 1:
                        sing(strong[1], use, bar, loud * 0.95, octave=octave_of(strong[1], strong[0]), among=strong[:1])
                    if full:
                        both = index >= 1 or not several
                        for name in below:
                            sing(name, counter_to if both else under_it, bar, loud * (0.85 if both else 0.8), tag=" under")
                    if ch.band and INSTRUMENTS[strong[0]].wired:
                        # Twin guitars: the tune again a third above it, on the notes the lead was given (`twin`).
                        twin(strong[0], sung, 0.8)
                    if not ch.band and not ch.dark and full and (index % 2 == 1 or not several):
                        top = "piccolo" if self.heavy else "glock"
                        sing(top, use, bar, loud * 0.6, octave=1 if self.heavy else 0)
            else:
                # The close: the first theme's opening once more, a memory of the second, the
                # first theme's last two bars, and the key note held.
                if bars >= 6:
                    sing(mate, quoted(tune, 0, 2, chords[0:2]), 0, self.hard(section.level[0], 0.8))
                if bars >= 12:
                    at = bars // 2 - 1
                    sing(other, quoted(tune_b, 0, 2, chords[at:at + 2], aim=-2), at, self.hard(self.level(section, at), 0.8))
                # (2026-12-04, the audit of the writer: the cadence was moved bodily to begin on a note of the close's chord, `fit`, and
                # the note it comes home on moved with it: held three beats a step from the key note, its seventh or its second, in 46.2%
                # of takes 1 and 2 of every eighth family, and off the chord under it in 55.3%; where the close holds its colour chord two
                # bars before the key chord, the key note itself fell on the colour chord.) The cadence stays where the theme has it, and
                # begins in the fourth bar from the end, as it did, where the bar after that is the key chord's, and a bar later where
                # the key chord comes only then: the theme's last note, the key note, is sung over the key chord. In the bar before it
                # only a note of a beat or longer that is off the close's chord moves, on to it (`fit`).
                home = max(bars - 4, 0)
                if bars >= 4 and chords[home + 1].root % 7 and not chords[home + 2].root % 7:
                    home += 1
                sing(solo, quoted(tune, period - 2, period, chords[home:home + 2], aim=None), home,
                     self.hard(self.level(section, home), 0.85))
                if bars >= 3:
                    # The last note, held from the bar after the cadence to half a bar past the end: the key note, or where the take
                    # leaves the story open, its fifth.
                    since = min(home + 2, bars - 1)
                    last = Line([(0.0, (bars - since) * beats + beats * 0.5, self.rest, 0.6)])
                    sing(solo, last, since, self.hard(section.level[1], 0.9))

        # (2026-12-04) In a low character's song a voice whose tune sits at A4 or over is sung an octave down once the take is written,
        # where all but a few of its notes can go (`sing_low`). A run that comes to rest under that voice's tune goes down with it, all
        # of it, or not at all: where sing_low will move the voice, or would but for its runs, a run whose notes cannot all go down out
        # of the lowest minor third is sung again over that, as much of its end as can be, or the player waits for the tune. (Its
        # lowest notes left behind, the run came apart, its first notes an octave over the rest; where they were more than a few, the
        # whole voice stayed an octave up through the song.)
        def moves(pitches: list[int], inst: Instrument) -> bool:
            """Whether sing_low moves a voice of these notes an octave down, as it reads them."""
            pitches = sorted(pitches)
            return bool(pitches) and pitches[len(pitches) // 2] >= LOW_TOP and sum(pitch - 12 >= inst.low for pitch in pitches) >= 0.97 * len(pitches)

        for name, run, goal, at, key, chords, first, blue, loud in lowered:
            voice, inst = self.voices["lead"][name], INSTRUMENTS[name]
            ran = [entry[3] for entry in lowered if entry[0] == name]        # (when each of its runs begins)
            rest = [note.pitch for note in voice.notes if not any(when - 1e-6 <= note.start < when + beats - 1e-6 for when in ran)]
            mine = [note for note in voice.notes if at - 1e-6 <= note.start < at + beats - 1e-6]
            if not (moves([note.pitch for note in voice.notes], inst) or moves(rest, inst)) or all(note.pitch - 12 >= inst.low + 3 for note in mine):
                continue                                                    # (the run stays with the voice, wherever it is sung)
            voice.notes = [note for note in voice.notes if not at - 1e-6 <= note.start < at + beats - 1e-6]
            found = landing(name, run, goal, inst.low + 15, at, key, chords, first, blue)
            if found is not None:
                self.sing("lead", name, found[0], at, key, chords, first, loud=loud, octave=found[1], blue=blue)

    # --- the pad -----------------------------------------------------------------------------
    def texture(self) -> None:
        ch, beats = self.ch, self.beats
        # (A light piece's pad sits three semitones up, warmer than the five it had: "go a little harder this is not world
        # of fairy craft", 2026-11-17, played: light pads high and airy were half of the fairy sound.)
        lift = 3 if ch.light else 0
        # Under a second theme that is sung high the pad sits low, and the other way about.
        second_centre = 55 if INSTRUMENTS[self.other].home >= 64 else 62
        before: list[int] | None = None
        for section, first, key, chords in self.spans:
            part, bars = section.like, section.bars
            pad, way = (self.pad_b, self.way_b) if part in ("second", "valley") else (self.pad, self.way)
            if part == "valley" and pad in REEDS and self.pad not in REEDS:
                pad = self.pad                         # a reed does not hold the valley's drone (REEDS)
            if part == "valley" and (not self.breaks or ch.band):
                way = self.valley_way                  # (a band's fight breaks down in its valley too: see `drums`)
            name = "tremolo" if way == "tremolo" and part in ("open", "build", "climb") else pad
            count = {"open": 2, "first": 3, "second": 3, "build": 4, "arrival": 4, "valley": 2, "climb": 4, "summit": 4, "close": 3}[part]
            centre = {"open": 53, "first": 58, "second": second_centre, "build": 60, "arrival": 62, "valley": 56, "climb": 61,
                      "summit": 62, "close": 56}[part] + lift
            arp = way == "arp" and part in ("open", "first", "second", "valley", "close")
            drone = way == "drone" and part not in ("arrival", "summit")
            held: dict[int, tuple[float, int]] = {}                # which player: (since when, what pitch)
            inner = random.Random(self.fam.seed * 11 + self.take * 101 + PARTS.index(part) * 7)
            moving = {"open": 0.5, "first": 0.6, "second": 0.6, "build": 0.4, "arrival": 0.3, "valley": 0.7, "climb": 0.4,
                      "summit": 0.25, "close": 0.7}[part]
            hold_over = self.starts[1] if len(self.starts) > 1 else beats / 2
            fill = beats - self.starts[-1] if len(self.starts) > 1 else beats / 2
            # (For the strings a player is a section: each of them has one line of the chord.)
            who = [self.desk(name, player, count) for player in range(count)]
            swells = [self.voice("texture", player, tag) for player, tag in dict.fromkeys(who)]
            for bar, chord in enumerate(chords):
                at, level = first + bar * beats, self.level(section, bar)
                if drone:
                    root = key.pitch(0, centre - 7)
                    notes = [root, root + 7] + ([root + 12] if count > 2 else [])
                else:
                    notes = voiced(key, chord, before if before and len(before) == count else None, count, centre)
                    before = notes
                # (In the valley the pad is under the tune. Its swell never went below 0.3 while the tune went down to the
                # valley's pianissimo, so a band's drone stood 9 to 11 dB over everything else there, a bagpipe and an
                # organ held all but alone: "sometimes when one synth stays in when youre sitting its whiny and annoying
                # mix better", 2026-11-17, played.)
                soft = VALLEY_SOFT and part == "valley" and self.ch.band        # (a band's valley: VALLEY_SOFT)
                under = (VALLEY_PAD_SOFT if soft else VALLEY_PAD) if part == "valley" else 1.0
                held_hard = 0.4 if soft else 0.55                               # (struck softer in a band's valley)
                for swell in swells:
                    swell.swells.append((at, (0.3 + 0.62 * level) * under))
                    swell.swells.append((at + beats * 0.5, (0.3 + 0.62 * min(level + 0.05, 1.0)) * under))
                if arp:
                    # Broken chords on the harp: up through the chord and down again.
                    ladder = notes + [notes[0] + 12] + notes[::-1][:-1]
                    step = (self.pulse / 2 if self.pulse == 1.0 else self.pulse) * (2 if part == "valley" else 1)
                    for index in range(int(round(beats / step))):
                        self.put("texture", "harp", at + index * step, step * 2, ladder[index % len(ladder)],
                                 self.hard(level, 0.75 if index else 0.9))
                    continue
                # (2026-11-17, night: in the scores studied an inner voice holds one note through a bar one time in
                # fourteen; this pad held every note until the chord took it away.) One of the players that has to move
                # does it as an orchestra's inner voice does: a step down is held over into the bar and let fall (a
                # suspension), a third is filled with the note between at the end of the bar (a passing note).
                movers = [player for player, pitch in enumerate(notes) if player in held and held[player][1] != pitch
                          and (1 <= held[player][1] - pitch <= 2 or 3 <= abs(held[player][1] - pitch) <= 4)]
                mover = movers[int(inner.random() * len(movers))] if movers and inner.random() < moving else None
                if not drone and len(notes) > 2 and all(player in held and held[player][1] == pitch for player, pitch in enumerate(notes)) \
                        and inner.random() < moving * 0.6:
                    # The same chord again: one of the upper players goes over to another of its notes halfway through the bar.
                    player = 1 + int(inner.random() * (len(notes) - 1))
                    others = [p for p in tones(key, chord, notes[player] - 5, notes[player] + 5) if p != notes[player] and p not in notes]
                    if others:
                        since, was = held[player]
                        moved = min(others, key=lambda p: abs(p - was))
                        self.put("texture", who[player][0], since, at + hold_over - since, was, self.hard(held_hard, 1.0), tag=who[player][1], tied=True)
                        held[player] = (at + hold_over, moved)
                        notes = notes[:player] + [moved] + notes[player + 1:]
                        before = notes
                for player, pitch in enumerate(notes):
                    if player in held and held[player][1] == pitch:
                        continue                                    # the same note again: it is held over the bar line
                    begins = at
                    if player in held:
                        since, was = held[player]
                        ends = at
                        if player == mover and 1 <= was - pitch <= 2:
                            ends = begins = at + hold_over          # held into the new chord, then down a step
                        elif player == mover:
                            passing = [p for p in sorted({key.pitch(step, was, chord) + octave for step in range(7) for octave in (-12, 0, 12)})
                                       if min(was, pitch) < p < max(was, pitch)]
                            if passing:
                                ends = at - fill
                                self.put("texture", who[player][0], ends, fill, passing[len(passing) // 2], self.hard(0.5, 1.0),
                                         tag=who[player][1], tied=True)
                        self.put("texture", who[player][0], since, ends - since, was, self.hard(held_hard, 1.0), tag=who[player][1], tied=True)
                    held[player] = (begins, pitch)
            end = first + bars * beats
            for player, (since, was) in held.items():
                self.put("texture", who[player][0], since, end - since, was, self.hard(held_hard, 1.0), tag=who[player][1], tied=True)
            for swell in swells:
                swell.swells.append((end - 0.01, 0.3 + 0.62 * section.level[1]))
            if part in ("arrival", "summit") and self.heavy and not ch.band:
                # Most of the band at the first arrival: two lines an octave above the pad.
                # Everyone at the summit: voices too, where the palette has them. The two lines
                # are the first and second violins, unless the violins are busy (they have the
                # tune, or the pad is theirs already): then a flute and an oboe hold them.
                busy = "violins" in self.strong or name in DESKS
                above = (("oboe", ""), ("flute", "")) if busy else (("violins", " seconds"), ("violins", ""))
                for bar, chord in enumerate(chords):
                    at = first + bar * beats
                    # In a long moment's geared phrase (`geared`) the horns take the two lines, an octave lower: a warm call
                    # the second time round, a colour of its own. (Raised instead, an octave or a fifth, the violins put 8 to
                    # 13 dB on the texture's top from 5 to 10 kHz in those bars, Withered Circle's: too bright for the room.)
                    horns = GEARS and self.geared(part, bars, bar)
                    players = (("horns", ""), ("horns", " seconds")) if horns else above
                    for (player, tag), pitch in zip(players, voiced(key, chord, None, 2, centre + (2 if horns else 14))):
                        self.put("texture", player, at, beats, pitch, self.hard(0.8 if part == "summit" else 0.65), tag=tag)
                    if part == "summit" and "choir" in ch.pads + ch.strong:
                        for pitch in voiced(key, chord, None, 3, 62):
                            self.put("texture", "choir", at, beats, pitch, self.hard(0.75), tag=" tutti")

    # --- the accompaniment -------------------------------------------------------------------
    def rhythm(self) -> None:
        ch, rng, beats, pulse, starts = self.ch, self.own("rhythm"), self.beats, self.pulse, self.starts
        half = pulse / 2 if pulse == 1.0 else pulse
        slots = int(round(beats / half))

        def riff() -> list[tuple[float, float]]:
            """A riff of its own: where in the bar the chords fall and how long each rings."""
            if beats == 4.0:
                return list(rng.choice((
                    ((0.0, 1.5), (1.5, 1.0), (2.5, 1.5)), ((0.0, 0.75), (2.0, 0.75), (3.0, 0.5), (3.5, 0.5)),
                    ((0.0, 2.0), (2.5, 0.5), (3.0, 1.0)), ((0.0, 0.5), (0.5, 0.5), (1.5, 1.0), (2.5, 1.5)),
                    ((0.0, 1.0), (1.0, 0.5), (2.0, 1.0), (3.5, 0.5)), ((0.0, 3.0), (3.0, 0.5), (3.5, 0.5)))))
            if beats == 3.0 and pulse == 0.5:
                return list(rng.choice((((0.0, 1.0), (1.5, 1.0)), ((0.0, 1.5), (1.5, 0.5), (2.0, 1.0)), ((0.0, 0.5), (1.0, 0.5), (1.5, 1.5)))))
            return [(start, size * 0.8) for start, size in zip(starts, self.group)]

        def pattern() -> list[int | None]:
            """A pattern of its own: which note of the chord falls on which half beat."""
            walk, out = rng.randrange(3), []
            for slot in range(slots):
                walk = (walk + rng.choice((-1, 1, 1, 2))) % 4
                out.append(walk if slot == 0 or rng.random() < 0.68 else None)
            return out

        # Where a heavy band comes in behind its opening guitar: at the end of the opening.
        self.band_in = next(first + section.bars * beats for section, first, _, _ in self.spans if section.part == "open")
        # One riff and one pattern for the first theme and what is made of it, and another for
        # the second: a take that has only one figure to its name still plays two things.
        self.riff, riff_b = riff(), riff()
        if ch.band:
            self.fills = self._fills()
            # (2026-11-19: "still need more complex leads and riffs".) How this take's riff moves inside the bar, the way a
            # riff band's rhythm guitar does, on a generator of its own: it rocks up to the fourth's chord over the root, it
            # drops to the flat seventh's at the bar's end, it pedals the low root between its chords, or it pushes a stab
            # on the last off-beat. One move for the whole take, so the riff is the song's own.
            self.riff_move = random.Random(self.fam.seed * 7919 + self.take * 104729 + 41).choice(("rock", "drop", "pedal", "push"))
        for _ in range(8):
            if riff_b != self.riff:
                break
            riff_b = riff()
        pattern_a, pattern_b = pattern(), pattern()
        # The riff that moves, one for each theme, and what it played in each bar (the bar's beat: where each note begins, and how many
        # semitones over the chord's root it is), for a heavy band's bass to go with.
        self.moving = [self._moving_riff(0), self._moving_riff(1)] if ch.band and "low riff" in ch.figures else []
        self.riffed: dict[float, list[tuple[float, int]]] = {}

        def pluck(name: str, rank: int, at: float, length: float, pitch: int, loud: float, short: bool = False) -> None:
            """One note of the figure: `rank` is which note of the chord it is, from the bottom.
            Where the strings play the figure each section has its own note of the chord; and a
            `short` note from a bow is kept short enough to be a short stroke of it, not a long
            one cut off."""
            if self.breathing(at):
                return                                          # the breath before an arrival
            who, tag = self.desk(name, rank, 3)
            if short and INSTRUMENTS[who].held:
                length = min(length, 0.2 * self.fam.bpm / 60.0)
            self.put("rhythm", who, at, length, pitch, loud, tag=tag)

        # Each layer's last chord (by its instrument and how far it is raised), so that it moves to the next smoothly.
        leading: dict[tuple[str, int], list[int]] = {}

        def layer(name: str, figure: str, second: bool, raised: int, gain: float, key: Key, chord: Chord, bar: int, bar_at: float,
                  level: float, density: float, rings: bool = False, up: int = 0, ending: bool = False, comp: bool = False) -> None:
            """One bar of an accompaniment's figure on one instrument. `rings`: the riff's chord is struck once and held
            through the bar, without the chugs. `up`: the riff's power chords and licks so many semitones higher on the neck
            (the muted string chugs on where it was)."""
            inst = INSTRUMENTS[name]
            if GEARED_SHAPE and raised >= 12:
                # A geared bar is the chord shape the bar would have had, an octave up the neck (`geared`, `band_geared`): led
                # from the last bar that was not geared, which it leaves where it was; a note past the instrument's top stays.
                base = raised % 12
                notes = voiced(key, chord, leading.get((name, base)), 3, inst.home - 4 + base)
                notes = sorted(pitch + raised - base if pitch + raised - base <= inst.high else pitch for pitch in notes)
            else:
                notes = voiced(key, chord, leading.get((name, raised)), 3, inst.home - 4 + raised)
                leading[(name, raised)] = notes
            ladder = notes + [notes[0] + 12]
            loud = self.hard(level, 0.8) * gain
            thin = density < 0.45 or (comp and figure in ("strum", "arp"))          # (under a solo a strummer comps: LIGHT_TURNS)
            if figure == "pulse":
                step = half if density >= 0.5 else pulse
                if density > 0.85 and pulse == 1.0 and self.fam.bpm <= 112:
                    step = 0.25
                for index in range(int(round(beats / step))):
                    on = index * step
                    strong = on in starts
                    for rank in ((0, 2) if strong or index % 2 == 0 else (1,)):
                        pluck(name, rank, bar_at + on, step * 0.45, notes[rank], loud * (1.0 if strong else 0.72), short=True)
            elif figure == "arp":
                for index in range(slots):
                    if thin and index % 2:
                        continue
                    order = (0, 1, 2, 3, 2, 1) if not second else (0, 2, 1, 3, 1, 2)
                    pluck(name, order[index % 6], bar_at + index * half, half * 1.6, ladder[order[index % 6]],
                          loud * (1.0 if index * half in starts else 0.75))
            elif figure == "strum":
                for index in range(slots):
                    on = index * half
                    down = on in starts
                    if not down and (thin or index % 2 == 0 and pulse == 1.0 and density < 0.8):
                        continue
                    for string, rank in enumerate((0, 1, 2, 3) if down else (3, 2, 1)):
                        pluck(name, rank, bar_at + on + string * 0.012, half * 0.9, ladder[rank], loud * (0.95 if down else 0.6))
            elif figure == "oompah":
                for index in range(int(round(beats / pulse))):
                    on = index * pulse
                    if on in starts:
                        continue
                    for rank in (1, 2, 3):
                        pluck(name, rank, bar_at + on, pulse * 0.5, ladder[rank], loud * 0.8, short=True)
            elif figure == "rock":
                order = (0, 2, 1, 2) if not second else (0, 1, 2, 1)
                for index in range(int(round(beats / pulse))):
                    if thin and index % 2:
                        continue
                    pluck(name, order[index % 4], bar_at + index * pulse, pulse * 1.5, ladder[order[index % 4]], loud * 0.8)
            elif figure == "toll":
                if bar % 2 == 0 or density > 0.8:
                    pluck(name, 3, bar_at, beats, notes[0] + 12, loud)
                    pluck(name, 2, bar_at + (starts[1] if len(starts) > 1 else beats / 2), beats / 2, notes[2], loud * 0.6)
            elif figure == "gallop":
                for on, weight in self.spots("gallop" if not thin else "groups"):
                    pluck(name, 0 if weight >= 1.0 else 1, bar_at + on, 0.22, notes[0] if weight >= 1.0 else notes[1], loud * weight,
                          short=True)
                    if weight >= 1.0:
                        pluck(name, 2, bar_at + on, 0.22, notes[2], loud * 0.85, short=True)
            elif figure == "hammer":
                for on, weight in self.spots("three"):
                    for rank, pitch in enumerate(notes):
                        pluck(name, rank, bar_at + on, half * 0.6, pitch, loud * weight, short=True)
                if not thin:
                    # Underneath, the lowest note an octave down: from the basses where the strings are hammering.
                    low = "basses" if name in DESKS else name
                    for on, weight in self.spots("halves"):
                        pluck(low, 0, bar_at + on, half * 0.4, notes[0] - 12, loud * 0.5 * weight, short=True)
            elif figure == "low riff" and self.moving and not rings and not comp:
                # A riff that moves: two-note chords and single notes on steps of the scale over the chord's root, one shape over every
                # chord, the muted string on the eighths between where the band is full. Its long notes keep off the tune's.
                low = INSTRUMENTS["rhythm guitar"].low
                root = key.pitch(chord.root, 45)
                root += 12 if root < low else -12 if root > 52 else 0
                alone = ch.band and self.heavy and bar_at < self.band_in
                guitar = "single guitar" if alone else "rhythm guitar"
                struck = []
                for on, length, step, blue in self.moving[1 if second else 0][bar % 4]:
                    if self.breathing(bar_at + on):
                        continue
                    pitch = root + key.pitch(chord.root + step, 60, chord) - key.pitch(chord.root, 60, chord) + (1 if blue else 0)
                    pitch += 12 if pitch < low else 0
                    if pitch != root and length >= 1.0 and self._tune_rubs(bar_at + on, length, pitch):
                        pitch = root
                    shape = (pitch, pitch + 7, pitch + 12) if pitch == root else (pitch, pitch + 12) if blue else (pitch, pitch + 7)
                    for each in shape:
                        self.put("rhythm", guitar, bar_at + on, length * 0.92, each + up, loud * (1.0 if on in starts else 0.9))
                    struck.append(on)
                    self.riffed.setdefault(round(bar_at, 4), []).append((on, pitch - root))
                if density > 0.85 and not thin and not alone:
                    for slot in range(slots):
                        on = slot * half
                        if any(abs(on - at) < 1e-6 for at in struck) or self.breathing(bar_at + on):
                            continue
                        self.put("rhythm", "muted guitar", bar_at + on, 0.2, root, loud * (0.75 if on in starts else 0.6))
                        self.put("rhythm", "muted guitar", bar_at + on, 0.2, root + 7, loud * 0.5)
            elif figure in RIFFS:
                # A riff: power chords with room between them, and the muted string chugging
                # where the chords are not. Root, fifth and octave: the third is left to the tune.
                root = key.pitch(chord.root, 45)
                root += 12 if root < 40 else -12 if root > 52 else 0
                chug = root                                    # the muted string, where the riff was
                root += up
                power = (root, root + 7, root + 12)
                hits: list[tuple[float, float | None]] = [(0.0, beats)] if rings else list(riff_b if second else self.riff)
                if comp:
                    # Under a solo the rhythm guitar comps (SOLO_COMP): the chord struck on the bar's first beat and left to
                    # ring half the bar, the muted string chugging the eighths after it, no fills: the solo has the room.
                    hits = [(0.0, beats / 2)] + [(index * half, None) for index in range(slots) if index * half >= beats / 2 - 1e-6]
                elif not rings and (density > 0.85 or figure == "chug"):
                    hits = hits + [(on, None) for on in [index * half for index in range(slots)]
                                   if not any(abs(on - at) < 1e-6 for at, _ in hits)]
                if ch.band and bar % 2 == 1 and not thin and not ending and not comp:
                    # The riff answers its chords (2026-11-17, night: "acdc for knight rock"; the band's guitars struck the
                    # same chords in every bar): at the end of the second bar of each four, and with a turn at the end of the
                    # fourth, the take's own fills (`fills`, OWN_LICKS), two turns taking it in turns.
                    if OWN_LICKS:
                        fill = self.fills[0] if bar % 4 == 1 else self.fills[1 + (bar // 4) % 2]
                    else:
                        fill = ("run", (10, 7, 5, 3)) if bar % 4 == 1 else ("run", (3, 5, 6, 7))
                    lick_guitar = "single guitar" if ch.band and self.heavy and bar_at < self.band_in else "rhythm guitar"
                    hits = self._fill(fill, hits, bar_at, root, loud, lick_guitar, half)
                # (2026-11-17, night: the heavy band's pieces swung 8 dB from their quietest to their loudest, the orchestra's
                # 18; distorted guitars hardly grow softer when played softly. A riff band opens on one guitar alone, and the
                # second guitar, the chugs and the band come in together with the first theme.)
                alone = ch.band and self.heavy and bar_at < self.band_in
                guitar = "single guitar" if alone else "rhythm guitar"
                move = getattr(self, "riff_move", None) if RIFF_MOVES and ch.band and not rings and not thin else None
                chords_struck = [hit for hit in hits if hit[1] is not None]
                if move == "push" and chords_struck and beats >= 3.0:
                    # A stab on the last off-beat, the muted string out of its way: the riff leans into the next bar.
                    late = beats - half
                    if not any(abs(on - late) < 1e-6 and length is not None for on, length in hits) and late > max(on for on, _ in chords_struck):
                        hits = [hit for hit in hits if abs(hit[0] - late) > 1e-6] + [(late, half)]
                shaped = []
                for on, length in hits:
                    shape = power
                    if length is not None and move == "rock" and len(chords_struck) >= 2 and beats - 2.0 <= on < beats - 0.5 \
                            and (on, length) != chords_struck[0]:
                        shape = (root + 5, root + 12, root + 17)       # the fourth's chord over the root (I to IV and back)
                    elif length is not None and move == "drop" and on >= beats - 1.0 and (on, length) != chords_struck[0] \
                            and root - 2 >= INSTRUMENTS["rhythm guitar"].low:
                        shape = (root - 2, root + 5, root + 10)        # the flat seventh's chord into the next bar
                    if shape is not power and MOVES_LISTEN and self._rubs(bar_at + on, length * 0.92, shape):
                        shape = power                                  # the singer holds a note the move would rub against
                    shaped.append((on, length, shape))
                for on, length, shape in sorted(shaped, key=lambda hit: hit[0]):
                    if self.breathing(bar_at + on):
                        continue
                    if length is None:
                        if thin or alone:
                            continue
                        if move == "pedal":
                            # The low root alone, palm-muted, on every eighth between the chords: the pedal under the riff.
                            self.put("rhythm", "muted guitar", bar_at + on, 0.22, chug, loud * (0.8 if on in starts else 0.68))
                            continue
                        self.put("rhythm", "muted guitar", bar_at + on, 0.2, chug, loud * (0.75 if on in starts else 0.6))
                        self.put("rhythm", "muted guitar", bar_at + on, 0.2, chug + 7, loud * 0.5)
                    else:
                        for pitch in shape:
                            self.put("rhythm", guitar, bar_at + on, length * 0.92, pitch, loud * (1.0 if on in starts else 0.9))
                if move == "pedal" and not alone and not any(length is None for _, length in hits):
                    # Where the riff had no chugs (a thin or a light theme), the pedal fills the gaps between its chords.
                    struck = sorted(on for on, length in hits if length is not None)
                    for slot in range(slots):
                        on = slot * half
                        if any(abs(on - at) < 1e-6 for at in struck) or any(at < on < at + 0.9 * half for at in struck):
                            continue
                        if not self.breathing(bar_at + on):
                            self.put("rhythm", "muted guitar", bar_at + on, 0.22, chug, loud * 0.62)
            elif figure == "stoptime":
                # A stop (STOP_TIME): the chord struck short on the bar's first beat, and nothing after it.
                for rank, pitch in enumerate(notes):
                    pluck(name, rank, bar_at, beats * 0.25, pitch, loud, short=True)
            elif figure == "pattern":
                for slot, which in enumerate(pattern_b if second else pattern_a):
                    if which is None or (thin and slot % 2):
                        continue
                    pluck(name, which, bar_at + slot * half, half * 1.2, ladder[which], loud * (1.0 if slot * half in starts else 0.75))
            else:
                raise ValueError("No such figure: %r" % figure)

        def fuller(part: str, bar: int, along: float) -> bool:
            """Where the other theme's figure plays as well: at the moments, from the second statement of
            each theme, and through the second half of each rise. (2026-11-16, played: "not enough
            instruments in each track".)"""
            return part in ("arrival", "summit") or (part in ("first", "second") and bar >= self.fam.period) \
                or (part in ("build", "climb") and along >= 0.5)

        soloed = [note for name, voice in self.voices["lead"].items() if name.endswith(" solo") for note in voice.notes]
        for section, first, key, chords in self.spans:
            part, bars = section.like, section.bars
            runs = held_runs(section.chords)
            here = [note for note in soloed if first - 1e-6 <= note.start < first + bars * beats - 1e-6]      # (a solo is within one part)
            solo_from = min((note.start for note in here), default=None)
            solo_to = max((note.start + note.length for note in here), default=None)
            for bar, chord in enumerate(chords):
                level, along = self.level(section, bar), bar / bars
                second = part in ("second", "valley") or (part == "climb" and along < 0.5)
                if ch.form and section.whose:
                    second = section.whose == "second"               # (a form's chorus has the second theme's figure: FORMS)
                name, figure = (self.pluck_b, self.figure_b) if second else (self.pluck, self.figure)
                density = {"open": 0.15, "first": 0.5, "second": 0.45, "build": 0.5 + 0.5 * along, "arrival": 0.9,
                           "valley": 0.5 if self.breaks else 0.2, "climb": 0.35 + 0.65 * along, "summit": 1.0,
                           "close": 0.4 * (1.0 - along)}[part]
                if self.bass_break(part, bars, bar):
                    continue                                     # the guitars rest while the bass leads the band back in
                if self.stop_time(part, bars, bar):
                    # Stop-time after a light band's solo (STOP_TIME): the chord together on the first beat, the second figure
                    # and the muted string resting, the tune alone after it.
                    layer(name, "stoptime", second, 0, 1.0, key, chord, bar, first + bar * beats, max(level, 0.7), 1.0)
                    continue
                end = self.ending(part, bars, bar)
                if end == "drive":
                    density, level = 0.8, max(level, 0.6)        # the riff goes on through a band's close
                elif end is not None:
                    density, level = 0.9, max(level, 0.8)        # the ending's chords, struck hard
                # (A band's fight rests its riff through the first half of its valley: see `drums`.)
                bare = part == "open" or (part == "valley" and (not self.breaks or (ch.band and along < 0.5)))
                if bare and not ch.band and (figure not in ("toll", "rock", "arp") or bar % 2 == 1 or bar == 0):
                    continue
                if ch.band and part == "open":
                    density = 0.3                              # a band opens on its riff alone
                    if ch.opening and bar < bars // 2:
                        continue                               # (the drums or the bass have its first half: Character.opening)
                if bare and part == "valley" and (ch.band or self.valley_way == "arp"):
                    continue                                   # ...and in the valley its guitars rest; so does whoever would play against the harp
                if density < 0.12:
                    continue
                # Where the second theme has the same figure on the same instrument as the first,
                # it is at least played a fourth higher.
                raised = 5 if second and (self.pluck_b, self.figure_b) == (self.pluck, self.figure) else 0
                if self.geared(part, bars, bar) or self.band_geared(part, bars, bar):
                    raised += 12                               # a long moment's geared phrase: the figure an octave up (`geared`)
                bar_at = first + bar * beats
                if ch.band and self.heavy and part in ("arrival", "summit") and bar == 0:
                    # The band's arrival: one chord struck together on the downbeat and left to ring through the bar,
                    # then the riff (a rock band's stop: the room it leaves is what makes the next bar hit).
                    root = key.pitch(chord.root, 45)
                    root += 12 if root < 40 else -12 if root > 52 else 0
                    for pitch in (root, root + 7, root + 12):
                        self.put("rhythm", "rhythm guitar", bar_at, beats * 0.95, pitch, self.hard(level, 0.9))
                    continue
                # A heavy band's second theme rings (2026-11-18, the boredom meter: a heavy band's rhythm guitar had one colour
                # through both its themes, 42 to 64 bars, a riff and then a strum or a chug, all one distorted sound): its
                # chords are struck once and held under the second theme's singer, the way a '70s band opens out for its
                # other tune, and the riff comes back with the rise.
                rings = (RING_SECOND and ch.band and self.heavy and part == "second") or end in ("stop", "ring", "last")
                # A light band's summit breathes at the end of each eight (LIGHT_TURNS): the chord once, left to ring.
                light = LIGHT_TURNS and ch.band and ch.grows and not self.heavy
                breath = light and part == "summit" and bars >= 16 and bar % 8 == 7 and bar != bars - 1
                rings = rings or breath
                # A heavy band's long rise climbs (2026-11-19, the boredom meter: in a fight's 36-bar build the rhythm guitar
                # played one riff 17 bars over one chord, Lightning Runner's): where a chord is held nine bars or more, its second
                # half has the riff an octave up the neck, over the muted string still chugging low, and the next chord
                # brings it down again; the arrival comes in on the low riff, the way a riff band climbs and lands.
                into, run = runs[bar]
                climbing = self.climbs(part, run, into)
                # (A light band's geared phrase takes its riff up the neck the same way, the muted string chugging where it was:
                # a riff's register is its own, so the raise above does not reach it. `band_geared`.)
                geared_band = self.band_geared(part, bars, bar)
                played = "riff" if rings else "chug" if climbing and self.rise_way == "drive" and figure == "riff" else figure
                comping = SOLO_COMP and ch.band and solo_from is not None and (played in RIFFS or (light and played in ("strum", "arp"))) and not rings \
                    and solo_from - 1e-6 <= bar_at < solo_to - beats / 2
                # (A heavy band's long moment turns its guitars at its dig-in, out of the solo's way: `dig_turn`.)
                turn = None if comping else self.dig_turn(part, bars, bar)
                if turn == "ring" and played in RIFFS:
                    rings, played = True, "riff"
                if turn == "swap":
                    second = not second
                    name, played = (self.pluck_b, self.figure_b) if second else (self.pluck, self.figure)
                layer(name, played, second, raised, 0.85 if comping else 1.0, key, chord, bar, bar_at, level, density, rings=rings,
                      up=12 if ((climbing and self.rise_way == "climb") or geared_band or turn == "up") and figure in RIFFS
                      and not rings else 0,
                      ending=end in ("stop", "ring", "last"), comp=comping)
                # (A band's riff guitars are the band's whole accompaniment; the unplugged band takes the second figure too.)
                if not (ch.band and self.heavy) and fuller(part, bar, along) and not breath:
                    # The other figure, on its own instrument (another of the palette's, where both themes have the
                    # same one), an octave up where the two would sit on each other, a little under the first.
                    with_name, with_figure = (self.pluck, self.figure) if second else (self.pluck_b, self.figure_b)
                    if with_name == name:
                        with_name = ch.plucks[(self.take + 2) % len(ch.plucks)]
                    if with_name != name or with_figure != figure:
                        apart = abs(INSTRUMENTS[with_name].home - INSTRUMENTS[name].home)
                        up = 12 if (with_name == name or apart < 7 or geared_band) else 0
                        # (A riff keeps its own register and goes up the neck only by `up`: in a geared phrase a riff that
                        # is the second figure goes up too, 2026-11-19, Kinsman's Ballad VI's rhythm guitar 53 all through.)
                        layer(with_name, with_figure, not second, up, 0.72, key, chord, bar, bar_at, level, max(density, 0.5),
                              up=12 if geared_band and with_figure in RIFFS else 0, comp=comping and light and with_figure in ("strum", "arp"))
                if part in ("arrival", "summit") and self.heavy and not ch.band:
                    # The brass marks the chord: on the bar at the first arrival, on every strong beat
                    # at the summit. A line each for the trombones, the horns and the trumpets;
                    # until then the heavy brass has rested, so that it means something.
                    for on in (starts if part == "summit" else starts[:1]):
                        for player, pitch in zip(("trombone", "horns", "trumpet"), voiced(key, chord, None, 3, 58)):
                            self.put("rhythm", player, bar_at + on, pulse * 0.8, pitch, self.hard(level, 0.85), tag=" stabs")

    # --- the bass ----------------------------------------------------------------------------
    def line(self, part: str, key: Key, chords: list[Chord], home: int) -> list[int]:
        """The bass's note for each bar of a part of the story: the chord's root or, between the
        bars that open and close a phrase, its third (and now and then its fifth), whichever
        makes the line move by step. (2026-11-17, night: measured against 72 movements of
        Beethoven, Brahms, Bruckner, Schubert, Haydn and Bach, a real bass repeats its note one
        time in four and moves by step two times in five; this bass repeated its note one time
        in two and sat on the root nine times in ten.) At the big moments of heavy music the
        root, where the whole low end is together."""
        period = self.fam.period
        rng = random.Random(self.fam.seed * 7 + self.take * 131 + PARTS.index(part) * 17 + len(chords))
        rooted = part in ("open",) or (self.heavy and part in ("arrival", "summit"))
        out: list[int] = []
        for bar, chord in enumerate(chords):
            root = key.pitch(chord.root, home)
            if rooted or not out or bar % period in (0, period - 1) or bar == len(chords) - 1:
                pitch = root if not out else min((root - 12, root, root + 12), key=lambda p: abs(p - out[-1]) + (0.5 if p < home - 9 or p > home + 8 else 0))
                out.append(pitch)
                continue
            candidates = [(chord.root, 0.0), (chord.steps[1] if len(chord.steps) > 1 else chord.root, 0.8)]
            if len(chord.steps) > 2:
                candidates.append((chord.steps[2], 2.2))
            best, cost = None, 1e9
            for step, penalty in candidates:
                tone = key.pitch(step % 7, home, chord)
                for pitch in (tone - 12, tone, tone + 12):
                    if pitch < home - 9 or pitch > home + 8:
                        continue
                    move = abs(pitch - out[-1])
                    mine = penalty + {0: 1.6, 1: 0.0, 2: 0.0, 3: 0.7, 4: 0.7, 5: 1.0, 6: 3.0, 7: 1.5}.get(move, 2.5) + 0.3 * rng.random()
                    if mine < cost:
                        best, cost = pitch, mine
            out.append(best if best is not None else root)
        return out

    def between(self, key: Key, chord: Chord, here: int, there: int) -> int:
        """A note to go from one bass note to the next on the way: the note of the scale between
        them if they are a third apart; the chord's other note a third or a fourth off if they
        are a step apart or the same; a note of the chord between them if they are further."""
        scale = sorted({key.pitch(step, here, chord) + octave for step in range(7) for octave in (-12, 0, 12)})
        gap = there - here
        if 3 <= abs(gap) <= 4:
            inside = [p for p in scale if min(here, there) < p < max(here, there)]
            if inside:
                return inside[len(inside) // 2]
        if abs(gap) >= 5:
            inside = [p for p in tones(key, chord, min(here, there) + 1, max(here, there) - 1)]
            if inside:
                return inside[len(inside) // 2]
        # A step or the same note: away by a third, on the side the line is not going, then back by step.
        away = [p for p in tones(key, chord, here - 5, here + 5) if 3 <= abs(p - here) <= 5 and (gap == 0 or (p - here) * gap < 0)]
        return away[0] if away else here

    def bass(self) -> None:
        ch, beats, pulse, starts = self.ch, self.beats, self.pulse, self.starts
        name = ch.basses[self.take % len(ch.basses)]
        inst = INSTRUMENTS[name]
        centre = bass_centre(inst)
        one, two = self.bass_way, self.bass_way_b
        drive = "eight" if ch.band and self.heavy else "pulse"
        # (2026-11-16, played: "not enough instruments in each track".) Where the music grows, the bass line is
        # doubled an octave away by its neighbour in the orchestra: from each theme's second statement, through the
        # second half of each rise, and at the moments (where a heavy piece's tutti has the low end, that is enough).
        partner = None if ch.band else PARTNERS.get(name)
        if partner is not None and DOUBLES_IN_REACH:
            # (2026-11-25, Whaler's Dole and six songs before it: a company's plucked player given the plucked celli's doubling, a lyre whose lowest note is E4, a xylophone, a kalimba, played the bass's line two
            # and three octaves up in the bass's channel, 22 dB over the liked stems at 7 kHz. The line is doubled by someone who can play it where it is written, an octave over the bass, or by no one.)
            player = INSTRUMENTS.get(sounded(band_of(self.fam, self.take), partner))
            if player is not None and player.low > centre + 12 + DOUBLES_IN_REACH:
                partner = None
        doubled = False

        def low(at: float, length: float, pitch: int, loud: float) -> None:
            if not self.breathing(at):                          # no new note in the breath before an arrival
                self.put("bass", name, at, length, pitch, loud)
                if doubled and partner:
                    self.put("bass", partner, at, length, pitch + (12 if INSTRUMENTS[partner].home > inst.home else -12), loud * 0.8,
                             tag=" doubled")
        floor = PIZZICATO_FLOOR if PIZZICATO_FLOOR is not None and name in PLUCKED and not ch.band else 0
        tonics, middle = bass_tonics(self.spans, inst, centre, floor), centre
        for index_of, (section, first, key, chords) in enumerate(self.spans):
            part, bars = section.like, section.bars
            runs = held_runs(section.chords)
            ahead = self.spans[index_of + 1] if index_of + 1 < len(self.spans) else None
            # Each part's line centred an octave over where its key note would have put it, or under, as `bass_tonics` moved
            # that key note: whole octaves, so the line keeps its shape around it (most parts are not moved at all).
            centre = middle + tonics[index_of] - key.home(middle)
            ahead_centre = middle + tonics[index_of + 1] - ahead[2].home(middle) if ahead is not None else centre
            # A band's bass keeps to the root, as the riff bands do; an orchestra's moves through the chords.
            line = [key.pitch(chord.root, centre) for chord in chords] if ch.band else self.line(part, key, chords, centre)
            for bar, chord in enumerate(chords):
                level, bar_at, along = self.level(section, bar), first + bar * beats, bar / bars
                doubled = (part in ("first", "second") and bar >= self.fam.period) or (part in ("build", "climb") and along >= 0.5) \
                    or (part in ("arrival", "summit") and not self.heavy)
                root = key.pitch(chord.root, centre)
                here = line[bar]
                loud = self.hard(level, 0.9)
                after = chords[bar + 1] if bar + 1 < bars else chord
                there = line[bar + 1] if bar + 1 < bars else key.pitch(after.root, centre)
                if ch.band and self.heavy and part in ("arrival", "summit") and bar == 0:
                    low(bar_at, beats * 0.95, root, loud)                 # the stop: one note with the chord, left to ring
                    continue
                if part == "open" and ch.opening == "bass" and self.moving:
                    # The bass opens the song on the riff, alone, and goes on with it under the guitars (Character.opening).
                    for on, length, step, blue in self.moving[0][bar % 4]:
                        pitch = root + key.pitch(chord.root + step, 60, chord) - key.pitch(chord.root, 60, chord) + (1 if blue else 0)
                        pitch += 12 if pitch < inst.low else -12 if pitch > inst.high else 0
                        low(bar_at + on, length * 0.92, pitch, self.hard(max(level, 0.5), 0.9))
                    continue
                if part == "open":
                    if self.heavy or bar >= bars // 2:
                        # The key note, held; but in a long opening it goes with the chord where the harmony leaves home and
                        # comes back with it (2026-11-18, the boredom meter: Gull's Edge's basses held one note 27 bars of
                        # a 28-bar opening, under its flat-seventh chords as well).
                        held = key.pitch(0, centre)
                        if (bars >= 16 or ch.style in OPEN_WALKS) and chord.root % 7 != 0:
                            held = root                    # (and in an open that walks the first theme's changes: OPEN_WALKS)
                        self.put("bass", name, bar_at, beats, held, loud * 0.8)
                    continue
                # One way of playing for the first theme and what is made of it, another for the
                # second; long notes where the story is quiet; and at the top of the climb the
                # root over and over, driving at the summit.
                fight_valley = "long" if ch.band and along < 0.5 else two          # a band's fight: held roots under its breakdown
                way = {"first": one, "second": two, "build": one, "arrival": one, "valley": fight_valley if self.breaks else "long",
                       "climb": two if along < 0.5 else drive, "summit": one, "close": "long"}[part]
                if self.after_solo(part, bar):
                    way = LAST_CHORUS.get(way, way)          # a light band's last chorus: its bass moves more (LIGHT_SUMMIT_TURNS)
                if self.stop_time(part, bars, bar):
                    low(bar_at, beats * 0.25, root, self.hard(max(level, 0.7), 0.9))   # a stop: the root with the band's chord
                    continue
                if self.bass_break(part, bars, bar):
                    self._bass_solo_bar(key, chord, chords, bar, bars, bar_at, root, inst, low, level, part=part)
                    continue
                end = self.ending(part, bars, bar)
                if end == "drive":
                    way, loud = drive, self.hard(max(level, 0.6), 0.9)      # a band's close keeps driving
                elif end is not None:
                    low(bar_at, beats * 0.95, root, self.hard(max(level, 0.8), 0.9))      # the root under the ending's chord
                    continue
                if part in ("first", "second") and bar >= self.fam.period and not ch.band:
                    way = BUSIER.get(way, way)          # the second time round a theme the bass moves more, as it does in the scores
                if way == "long":
                    low(bar_at, beats, here, loud)
                    if self.grim and part == "valley":
                        self.put("bass", "contrabassoon", bar_at, beats, here - 12, loud * 0.85)     # an octave under, the deepest wind there is
                elif way == "two":
                    # The bar's note, and on the way to the next: a passing note, or the chord's other note.
                    for index, on in enumerate(starts):
                        length = (starts[index + 1] if index + 1 < len(starts) else beats) - on
                        pitch = here if index == 0 else self.between(key, chord, here, there) if index == len(starts) - 1 else self.between(key, chord, here, here)
                        low(bar_at + on, length, pitch, loud * (1.0 if index == 0 else 0.85))
                elif way == "walk":
                    # The bar's note, then notes of the chord or the scale on the way, and the last
                    # note of the bar a step of the scale from the next bar's note.
                    toward = there
                    scale = sorted({key.pitch(step, toward, chord) + octave for step in range(7) for octave in (-12, 0, 12)})
                    side = [p for p in scale if 1 <= abs(p - toward) <= 2]
                    near = min(side, key=lambda p: (abs(p - here) if p != here else 99)) if side else toward
                    walked = here
                    for index, on in enumerate(starts):
                        length = (starts[index + 1] if index + 1 < len(starts) else beats) - on
                        if index:
                            walked = self.between(key, chord, walked, near)
                        low(bar_at + on, length - (pulse if index == len(starts) - 1 else 0.0), walked, loud if index == 0 else loud * 0.9)
                    low(bar_at + beats - pulse, pulse, near, loud * 0.8)
                elif way == "eight":
                    step = 0.5
                    count = int(round(beats / step))
                    toward = key.pitch(after.root, centre)
                    toward += 12 if toward < root - 6 else -12 if toward > root + 6 else 0
                    # A heavy band's long rise climbs (2026-11-19, the boredom meter: Warlord Fury's bass played one note 17
                    # bars through its build): through the second half of a chord held nine bars or more the bass pumps its
                    # octaves, and in its last bar it runs by step, two eighths a note, into the next bar's note (the
                    # arrival's, at the end of the rise): up from under it where the music goes up, down from over it where
                    # the chords step down (or where there is no room under it).
                    into, run = runs[bar]
                    climbs = self.climbs(part, run, into)
                    # (And through the second half of a heavy band's long moment the octaves are pumped too: `digs_in`.)
                    pumps = climbs or self.digs_in(part, bars, bar)
                    stair: list[int] = []
                    if climbs and self.rise_way == "climb" and into == run - 1:
                        goal = key.pitch(after.root, centre) if bar + 1 < bars else \
                            ahead[2].pitch(ahead[3][0].root, ahead_centre) if ahead is not None else root
                        scale = sorted({key.pitch(degree, goal, chord) + octave for degree in range(7) for octave in (-12, 0, 12)})
                        pairs = count // 2
                        under = [p for p in scale if p < goal][-pairs:]
                        over = [p for p in scale if p > goal][:pairs][::-1]
                        rising = goal >= root and under and under[0] >= inst.low
                        falling = over and over[0] <= inst.high
                        run_in = under if rising else over if falling else (under if under and under[0] >= inst.low else [])
                        stair = [p for p in run_in for _ in (0, 1)]
                        stair = [root] * (count - len(stair)) + stair if stair else []
                    # (The octave pumped: the root and the octave over it, or where that is past the bass's top, the octave
                    # under it and the root.)
                    pumped = root if root + 12 <= inst.high else root - 12 if root - 12 >= inst.low else None
                    bar_at_riff = self.riffed.get(round(bar_at, 4), [])
                    for index in range(count):
                        on = index * step
                        pitch = root
                        if stair:
                            pitch = stair[index]
                        elif pumps and pumped is not None:
                            pitch = pumped + (12 if index % 2 == 1 else 0)
                        elif bar_at_riff:
                            # The riff that moves has the bass with it, in eighths: the note of it that sounds on each.
                            pitch = root + next((move for begins, move in reversed(bar_at_riff) if begins <= on + 1e-6), 0)
                            pitch += -12 if pitch > inst.high else 12 if pitch < inst.low else 0
                        elif index == count - 1 and toward != root and bar + 1 < bars:
                            # Into a new chord the last eighth is a step away from its root (2026-11-17, night: the band's bass
                            # played one note 85% of the time; the riff bands' bass players lead into each change like this).
                            pitch = toward + (1 if toward < root else -1) * (1 if abs(toward - root) <= 2 else 2)
                        low(bar_at + on, step * 0.85, pitch, loud * (1.0 if on in starts else 0.8))
                elif way == "pulse":
                    for index in range(int(round(beats / pulse))):
                        on = index * pulse
                        low(bar_at + on, pulse * 0.85, root, loud * (1.0 if on in starts else 0.8))
                else:
                    step = pulse
                    for index in range(int(round(beats / step))):
                        low(bar_at + index * step, step * 0.8, here + (12 if index % 2 else 0), loud * (1.0 if index % 2 == 0 else 0.75))
                if part in ("arrival", "summit") and self.heavy and not ch.band:
                    # The low end at the big moments: the celli and the basses an octave apart,
                    # whichever of them has the bass line; and at the summit the low brass with
                    # them, where the palette has it: the tuba on the bass's note, the trombones
                    # an octave above. Nothing is left open between the bass and the chords.
                    weight = self.hard(level, 0.8)
                    upper = key.pitch(chord.root, INSTRUMENTS["celli"].home - 5)        # where the celli have the bass
                    lower = upper - 12                                                  # and the basses under them
                    # (Bowed, whatever plays the bass line: a summit with only plucked basses under it has no floor.)
                    if name not in ("celli", "celli slow"):
                        self.put("bass", "celli", bar_at, beats, upper, weight, tag=" tutti")
                    if name not in ("basses", "basses slow"):
                        self.put("bass", "basses", bar_at, beats, lower, weight, tag=" tutti")
                    if self.grim and part == "summit":
                        self.put("bass", "contrabassoon", bar_at, beats, lower, weight * 0.9, tag=" tutti")
                    if part == "summit":
                        if "tuba" in ch.basses + ch.under and name != "tuba":
                            self.put("bass", "tuba", bar_at, beats, lower, weight, tag=" tutti")
                        if "trombone" in ch.under + ch.leads:
                            self.put("bass", "trombone", bar_at, beats, upper, weight * 0.9, tag=" tutti")

    # --- the drums ---------------------------------------------------------------------------
    def strike(self, sound: str, at: float, loud: float, chord: Chord, key: Key) -> None:
        if sound == "ting" and self.forge:
            self.put("drums", "anvil", at, 0.5, 60, loud)        # in a forge the bright stroke is an anvil
        elif sound in (strokes := KITS["swept"] if self.brushes else KITS[self.ch.kit]):
            # A stroke of the kit. (The kit's "boom" is its bass drum; the deep stroke that marks
            # an arrival is an instrument of the same name, and is written by `marks`.)
            self.kit().add(at, 0.25, strokes[sound], loud)
        elif sound == "timpani":
            # A pair of kettledrums is tuned to the key note and the fourth below it. They play
            # whichever of the two is in the chord, and the chord's own root only where neither is.
            notes = {step % 7 for step in chord.steps}
            step = 0 if 0 in notes else -3 if 4 in notes else chord.root
            self.put("drums", sound, at, 0.5, key.pitch(step, INSTRUMENTS[sound].home), loud)
        else:
            inst = INSTRUMENTS[sound]
            self.put("drums", sound, at, 0.5, key.pitch(chord.root, inst.home), loud)

    def _moving_riff(self, which: int) -> list[list[tuple[float, float, int, bool]]]:
        """Four bars of a riff that moves (the figure "low riff"), each bar's notes (the beat, the length, the step of the scale over the
        chord's root, whether it is the blues note a semitone over that step). Every bar begins alike; the first and third end one
        way, the second another, and the fourth turns round by step. Drawn on a generator of its own."""
        own = random.Random("low riff/%d/%d/%d" % (self.fam.seed, self.take, which))
        phrygian = self.fam.key.mode.startswith("phrygian")
        pool = {**RIFF_STEPS, 1: 1.6} if phrygian else RIFF_STEPS

        def walked(rhythm, last: int, lands: int | None = None) -> tuple[list, int]:
            out = []
            for index, (on, length) in enumerate(rhythm):
                if on == 0.0:
                    step = 0
                elif lands is not None and index == len(rhythm) - 1:
                    step = lands
                else:
                    near = {each: weight for each, weight in pool.items() if abs(each - last) <= 3 and (each != last or each == 0)}
                    step = own.choices(list(near), weights=list(near.values()))[0]
                out.append((on, length, step))
                last = step
            return out, last

        heads, all_tails, tail_at = RIFF_SHAPES[self.fam.metre]
        head, last = walked(own.choice(heads), 0)
        tails = own.sample(all_tails, 2)
        one, _ = walked(tails[0], last, lands=own.choice((-1, 2, 1 if phrygian else -1)))
        two, _ = walked(tails[1], last, lands=own.choice((3, 4, 2)))
        run = (4, 3, 2, 1 if phrygian else -1) if own.random() < 0.7 else (-1, 0, 2, 3)
        run = run[-min(int(round((self.beats - tail_at) / 0.5)), len(run)):]
        turn = [(tail_at + 0.5 * index, 0.5, step) for index, step in enumerate(run)]
        blue, hole = own.random() < 0.45, own.random() < 0.4

        def marked(notes: list) -> list[tuple[float, float, int, bool]]:
            """The half bar as it is played: the fourth on its way to the third or the fifth the blues note, the long notes cut short
            where the riff has holes in it."""
            return [(on, length * 0.5 if hole and length >= 1.0 else length, step,
                     blue and step == 3 and length <= 0.5 and index + 1 < len(notes) and notes[index + 1][2] in (2, 4))
                    for index, (on, length, step) in enumerate(notes)]

        head, one, two, turn = marked(head), marked(one), marked(two), marked(turn)
        return [head + one, head + two, head + one, head + turn]

    def _tune_rubs(self, at: float, length: float, pitch: int) -> bool:
        """Whether a singer sounds a note a semitone from a riff's note struck at `at` for `length` beats, an eighth note's length of it
        or more together (0.4 of a beat: a sung eighth is let go a little early); whoever sings, where `_rubs` heard the lead guitar."""
        import bisect
        if getattr(self, "_sung", None) is None:
            notes = sorted((note.start, note.start + note.length, note.pitch) for name, voice in self.voices["lead"].items()
                           if not name.endswith(" under") for note in voice.notes)
            self._sung = (notes, [each[0] for each in notes], max((each[1] - each[0] for each in notes), default=0.0))
        notes, starts, longest = self._sung
        for start, end, other in notes[bisect.bisect_left(starts, at - longest):bisect.bisect_left(starts, at + length)]:
            if min(end, at + length) - max(start, at) >= 0.4 and (other - pitch) % 12 in (1, 11):
                return True
        return False

    def _fills(self) -> tuple:
        """A band take's own fills (OWN_LICKS): what answers the riff at the end of the second bar of each four, and two turns
        for the end of the fourth, used in turn. Drawn on a generator of its own, so the writing's other draws do not move."""
        own = random.Random(self.fam.seed * 7919 + self.take * 104729 + 31)
        bright = self.fam.key.mode in MAJORISH

        def one(kinds: dict[str, float]) -> tuple:
            kind = own.choices(list(kinds), weights=list(kinds.values()))[0]
            if kind == "run":
                return kind, own.choice(FILL_RUNS)
            if kind == "bright":
                return "run", own.choice(BRIGHT_RUNS)
            if kind == "curl":
                return kind, own.choice(CURLS)
            if kind == "stops":
                return kind, own.choice(DOUBLE_STOPS)
            return kind, None
        answer = one({"run": 0.3, "stops": 0.2, "stabs": 0.2, "ring": 0.3})
        turns = {"run": 0.3 if bright else 0.4, "turn chord": 0.2, "stops": 0.15, "curl": 0.15, "stabs": 0.1}
        if bright:
            turns["bright"] = 0.1
        first = one(turns)
        # The second turn is a variation of the first (2026-11-19, the judges: SongEval's coherence fell 0.08 and 0.11 on both
        # songs given their own fills, when their two turns were drawn apart): the same run a step of the scale away, the
        # other curl, the double stops the other way round, the turn chord answered by stabs.
        return answer, first, self._varied(first)

    @staticmethod
    def _varied(fill: tuple) -> tuple:
        kind, what = fill
        if kind == "run":
            def shift(semitones: int, steps: int) -> int:
                nearest = min(range(len(PENTATONIC)), key=lambda index: abs(PENTATONIC[index] - semitones))
                return PENTATONIC[min(max(nearest + steps, 0), len(PENTATONIC) - 1)]
            for steps in (-1, 1):
                moved = tuple(shift(each, steps) for each in what)
                if moved != what and min(moved) >= -12 and max(moved) <= 22:
                    return ("run", moved)
            return ("run", tuple(reversed(what)))
        if kind == "curl":
            return ("curl", next(each for each in CURLS if each != what))
        if kind == "stops":
            return ("stops", tuple(reversed(what)))
        if kind == "turn chord":
            return ("stabs", None)
        return ("turn chord", None)

    def _fill(self, fill: tuple, hits: list, bar_at: float, root: int, loud: float, guitar: str, half: float) -> list:
        """One fill at the end of a bar of the riff (see `_fills`); returns the riff's chords that are left before it.

        - a run or a curl: single notes picked to the bar line, sixteenths (eighths when it is fast);
        - double stops, or the riff's chord, struck on the last two offbeats;
        - the turn chord: the flat seventh's power chord on the last beat, back to the root on the next bar;
        - ring: no fill; the last chord struck before the last beat rings to the bar line."""
        beats = self.beats
        kind, what = fill
        cut = lambda begin: [(on, None if length is None else min(length, begin - on)) for on, length in hits if on < begin - 1e-6]

        def play(at: float, length: float, pitches, strength: float) -> None:
            if not self.breathing(bar_at + at):
                for pitch in pitches:
                    self.put("rhythm", guitar, bar_at + at, length, root + pitch, loud * strength)
        if kind in ("run", "curl"):
            span = 1.0 if beats >= 4.0 else self.group[-1]
            step = 0.25 if self.fam.bpm <= 150 else 0.5
            count = int(round(span / step))
            notes = list(what)[-count:] if count < len(what) else list(what)
            begin = beats - len(notes) * step
            for index, above in enumerate(notes):
                play(begin + index * step, step * 0.9, (above,), 0.95 if index == 0 else 0.85)
            return cut(begin)
        if kind in ("stops", "stabs"):
            offs = [beats - 3 * half, beats - half]
            shapes = what if kind == "stops" else ((0, 7, 12), (0, 7, 12))
            for at, shape in zip(offs, shapes):
                play(at, half * 0.75, shape, 0.9)
            return cut(offs[0])
        if kind == "turn chord":
            begin = beats - min(1.0, beats / 3)
            low = -2 if root - 2 >= INSTRUMENTS["rhythm guitar"].low else 10
            turn = (low, low + 7, low + 12)
            if MOVES_LISTEN_ALL and self._rubs(bar_at + begin, (beats - begin) * 0.92, tuple(root + each for each in turn)):
                turn = (0, 7, 12)                            # the tune sounds a note it would rub against: the bar's own chord
            play(begin, (beats - begin) * 0.92, turn, 0.95)
            return cut(begin)
        # ring: the chords struck before the last beat are kept, the last of them held to the bar line, the chugs after it gone
        until = beats - 1.0
        kept = [(on, length) for on, length in hits if on < until - 1e-6]
        struck = [index for index, (on, length) in enumerate(kept) if length is not None]
        if struck:
            on, _ = kept[struck[-1]]
            kept = kept[:struck[-1]] + [(on, beats - on)]
        return kept

    @property
    def rise_way(self) -> str:
        """How this take plays a long hold in a heavy band's rise (see `climbs`): it climbs (the riff an octave up the neck, the
        bass's octaves and a run into the next chord), it drives (the muted string on every eighth under the riff, the bass's
        octaves), or it plays on as written. Drawn on a generator of its own (2026-11-19: "hearing that same guitar riff climb in
        too many knight songs": the climb is one way among three, not every song's)."""
        if not hasattr(self, "_rise_way"):
            self._rise_way = random.Random(self.fam.seed * 7919 + self.take * 104729 + 37).choice(("climb", "drive", "plain"))
        return self._rise_way

    def break_span(self, part: str, bars: int) -> tuple[int, int] | None:
        """Where a heavy band's bass break falls in a part of the story, (its first bar, how many bars), or None: the first
        four bars of the climb (eight in a climb of twenty-four bars or more, BASS_SOLO), and in a close of sixteen bars or
        more the four bars before its last eight (HEAVY_CLOSE_BREAK), the band back in for the drive into its rock ending."""
        if not (self.ch.band and self.heavy):
            return None
        if BASS_SOLO and part == "climb":
            return 0, (8 if bars >= 24 else 4)
        if HEAVY_CLOSE_BREAK and ROCK_ENDING and part == "close" and bars >= 16:
            return bars - 12, 4
        return None

    def bass_break(self, part: str, bars: int, bar: int) -> bool:
        """Whether a bar is in a heavy band's bass break (BASS_SOLO, 2026-11-19: "do bass solos too"; `break_span`): the bass
        alone, the drummer keeping time lightly, the guitars and the lead resting; then the band comes in."""
        span = self.break_span(part, bars)
        return span is not None and span[0] <= bar < span[0] + span[1]

    def _bass_solo_bar(self, key: Key, chord: Chord, chords: list, bar: int, bars: int, bar_at: float, root: int, inst, low, level: float,
                       part: str = "climb") -> None:
        """A bar of the bass's break (`bass_break`): the take's riff over the chord's root (BASS_RIFFS, drawn for the take), its
        second time an octave's leap at its end, the octave pumped with passing notes in the third of each four, and in the
        break's last bar a run up the blues scale into the band's entry. It sits up the neck, to be heard alone."""
        own = random.Random(self.fam.seed * 7919 + self.take * 104729 + 43)
        riff = BASS_RIFFS[own.randrange(len(BASS_RIFFS))]
        # (2026-12-04, the audit. The riffs are written in four, and in every other metre the bar was stretched over them, `self.beats / 4.0`:
        # in three the riff's eighths fell every 0.375 of a beat, four notes to three of the drummer's hat, through the whole break. A bar of
        # three now plays what it holds as it is written: the riff's first three beats, the octave's first six eighths, and a run of six
        # notes at the most (a shorter run is spread through the bar, as it is in four). Six-eight, five and seven are stretched as before:
        # their bars are not plain beats of the riff's, and a riff for them is one to write.)
        three = self.fam.metre == "3/4"
        scale = 1.0 if three else self.beats / 4.0
        loud = self.hard(max(level, 0.75), 1.0)
        start, length = self.break_span(part, bars) or (0, 8 if bars >= 24 else 4)
        at = bar - start                                                 # the bar of the break
        base = root + (12 if root + 12 <= inst.home + 6 else 0)          # up the neck, as a soloist plays
        if at == length - 1:
            nxt = chords[min(bar + 1, len(chords) - 1)]
            goal = key.pitch(nxt.root, base + 7)
            steps = sorted({key.tonic + 12 * octave + interval for octave in range(1, 6) for interval in BLUES})
            run = [note for note in steps if base <= note < goal][-(6 if three else 8):] or [base]
            fast = self.beats / max(len(run), 1)
            for each, note in enumerate(run):
                low(bar_at + each * fast, fast * 0.85, note, loud * (0.85 + 0.15 * each / max(len(run) - 1, 1)))
            return
        if at % 4 == 2:
            for each, interval in enumerate((0, 12, 0, 10, 0, 7, 0, 3)[:6 if three else 8]):
                low(bar_at + each * 0.5 * scale, 0.45 * scale, base + interval, loud * (1.0 if each % 2 == 0 else 0.85))
            return
        played = [note for note in riff if note[0] * scale < self.beats - 1e-6]          # (all of it, but in three)
        for index, (on, beats_long, interval) in enumerate(played):
            if at % 4 == 1 and index == len(played) - 1:
                interval = 12                                            # the second time: the leap to the octave
            low(bar_at + on * scale, min(beats_long * scale, self.beats - on * scale) * 0.9, base + interval, loud * (1.0 if on == 0 else 0.88))

    def lay_out(self) -> None:
        """The texture stops with the band in a light band's stop-time (`stop_time`): its notes struck after a stop's first beat
        are taken out, and one struck on it or held into it is cut to the band's short chord, so that the tune is alone
        between the band's chords."""
        for section, first, _, _ in self.spans:
            if section.like != "summit":
                continue
            stops = [first + bar * self.beats for bar in range(section.bars) if self.stop_time("summit", section.bars, bar)]
            if not stops:
                continue
            short = self.beats * 0.25
            for voice in self.voices["texture"].values():
                kept = []
                for note in voice.notes:
                    at = next((bar_at for bar_at in stops if bar_at - 1e-6 <= note.start < bar_at + self.beats - 1e-6), None)
                    if at is not None and note.start > at + 1e-6:
                        continue                                    # struck after a stop's chord: taken out
                    into = next((bar_at for bar_at in stops if note.start < bar_at - 1e-6 < note.start + note.length - 1e-6), None)
                    if at is not None or into is not None:
                        ends = (at if at is not None else into) + short
                        note = Note(note.start, max(min(note.length, ends - note.start), 0.05), note.pitch, note.loud)
                    kept.append(note)
                voice.notes = kept

    def make_room(self) -> None:
        """The lead rests through the bass's breaks (`bass_break`, `break_span`): its notes there are taken out, every voice
        of the lead."""
        if not (self.ch.band and self.heavy):
            return
        for section, first, _, _ in self.spans:
            span = self.break_span(section.like, section.bars)
            if span is None:
                continue
            since, until = first + span[0] * self.beats, first + (span[0] + span[1]) * self.beats
            for voice in self.voices["lead"].values():
                voice.notes = [note for note in voice.notes if not (since - 1e-6 <= note.start < until - 1e-6)]

    def ending(self, part: str, bars: int, bar: int) -> str | None:
        """Where a bar of a heavy band's close stands in its rock ending (ROCK_ENDING, 2026-11-19, the judges: in every band song
        the close scored lowest of the nine parts, TuneJury 0.20 against 0.67 for the second theme, enjoyment 6.6 against 7.4;
        it died away as an orchestra's does): "drive" while the band keeps its riff going, then the last four bars (two in a
        short close): "stop", one chord struck with the crash and left to ring; "ring", the chord struck again and held while
        the drummer rolls around the toms; "last", the final chord with the crash, together, held. None outside it."""
        if not (ROCK_ENDING and self.ch.band and self.heavy and part == "close"):
            return None
        tail = 4 if bars >= 8 else 2
        if bar < bars - tail:
            return "drive"
        return "stop" if bar == bars - tail else "last" if bar == bars - 1 else "ring"

    def digs_in(self, part: str, bars: int, bar: int) -> bool:
        """Whether a bar of a heavy band's long moment (an arrival or a summit of 24 bars or more) is in its second half, from
        the first eight-bar line at or after its middle (see `drums` and `bass`)."""
        if not (DIGS_IN and self.ch.band and self.heavy and part in ("arrival", "summit") and bars >= 24):
            return self.after_solo(part, bar)
        return bar >= max(16, ((bars // 2 + 7) // 8) * 8)

    @property
    def dig_way(self) -> str:
        """How this take's guitars turn as a heavy band's long moment digs in (HEAVY_DIG_TURNS): the riff goes up the neck an
        octave over the muted string ("up"), its chords are struck and left to ring over the drums ("ring"), or it plays on
        as written ("plain"). Drawn on a generator of its own, as `rise_way` is, so that not every song turns the same way.
        The way up is left off (DIG_UP): such a take plays on as written."""
        if not hasattr(self, "_dig_way"):
            self._dig_way = random.Random(self.fam.seed * 7919 + self.take * 104729 + 41).choice(
                ("ring", "swap") if self.ch.turns else ("up", "ring", "plain"))
        return self._dig_way

    def dig_turn(self, part: str, bars: int, bar: int) -> str | None:
        """The turn of a bar of a heavy band's long moment (`dig_way`), in the first half of its dig-in (`digs_in`): then the
        second half brings the riff back as it was, so that the moment ends on it (bars 16 to 23 of a 32-bar arrival, 24 to 31
        of a 40-bar summit)."""
        # (2026-11-23, night, the second round's studies: a summit's guitars one colour 27 and 29 bars, Ragged Levy's and Regicide Levy's: two takes in
        # three play on as written. A character that `turns` turns in every moment of sixteen bars or more: its chords ring, or the other theme's figure
        # has the stretch.)
        least = 16 if self.ch.turns else 24
        if not (HEAVY_DIG_TURNS and DIGS_IN and self.ch.band and self.heavy and part in ("arrival", "summit") and bars >= least):
            return None
        start = max(8, ((bars // 2 + 3) // 4) * 4) if self.ch.turns else max(16, ((bars // 2 + 7) // 8) * 8)
        if not start <= bar < start + (bars - start) // 2 or self.dig_way == "plain" or (self.dig_way == "up" and not DIG_UP):
            return None
        return self.dig_way

    def after_solo(self, part: str, bar: int) -> bool:
        """Whether a bar of a light band's summit comes after its solo, where the band comes back in harder, as it plays its
        last chorus (LIGHT_SUMMIT_TURNS): the rhythm up a gear (`band_geared`), the drummer over to the ride with the crash
        twice as often and the bass pumping its octaves (`digs_in`)."""
        return LIGHT_SUMMIT_TURNS and self.ch.band and not self.heavy and not self.fight and part == "summit" \
            and self.soloed and bar >= self.solo_bars

    def stop_time(self, part: str, bars: int, bar: int) -> str | None:
        """A bar of a light band's stop-time after its solo (STOP_TIME): "stop" in the first STOP_BARS - 1 bars after it, the
        chord struck together on the bar's first beat and nothing after it, the tune alone; "pickup" in the last, struck the
        same, with the drummer's fill into the band's return; None elsewhere, and where the summit has fewer than four bars
        after the stops for the band to come back in."""
        if not (STOP_TIME and self.ch.band and not self.heavy and not self.fight and part == "summit" and self.soloed):
            return None
        inside = bar - self.solo_bars
        if not 0 <= inside < STOP_BARS or bars - self.solo_bars < STOP_BARS + 4:
            return None
        return "pickup" if inside == STOP_BARS - 1 else "stop"

    def geared(self, part: str, bars: int, bar: int) -> bool:
        """Whether a bar of an orchestra's arrival or summit is in one of its geared phrases: where the moment is two phrases
        long or more, every second phrase of it (see `rhythm` and `drums`)."""
        return GEARS and not self.ch.band and part in ("arrival", "summit") and bars >= 2 * GEAR_BARS \
            and (bar // GEAR_BARS) % 2 == 1

    def band_geared(self, part: str, bars: int, bar: int) -> bool:
        """Whether a bar of a light band's arrival of two phrases or more is in one of its geared phrases: every second
        phrase, the rhythm's figure an octave up, as a guitarist goes up the neck the second time round (LIGHT_GEARS). The
        summit is the solo's and its comp's; a heavy band digs in instead (`digs_in`); a fight keeps its own."""
        return LIGHT_GEARS and self.ch.band and not self.heavy and not self.fight and part == "arrival" \
            and bars >= 2 * GEAR_BARS and (bar // GEAR_BARS) % 2 == 1 or self.after_solo(part, bar)

    def climbs(self, part: str, run: int, into: int) -> bool:
        """Whether a bar of a heavy band's rise is in the climbing half of a chord held long (see `rhythm` and `bass`)."""
        return CLIMBS and self.ch.band and self.heavy and part in ("build", "climb") and run >= LONG_HOLD and into >= run // 2 \
            and self.rise_way != "plain"

    def fill_of(self, groove: dict) -> str | None:
        """What a short fill is played on (a phrase's pickup, the fill every eight bars of a moment, the fill into a stop):
        the groove's roll, or, on a groove whose roll is a drum keeping its time, what it names to fill with
        (TOM_FILLS_ON_SNARE). The long roll up a rise stays the roll."""
        return groove.get("fill", groove["roll"]) if TOM_FILLS_ON_SNARE else groove["roll"]

    def cymbal(self, layers: list, bar: int, moment: bool = False) -> list:
        """A band's drummer keeps time on the hat for sixteen bars of a theme and on the ride for the next sixteen, the
        same figure a little softer; on a groove of the toms, with no cymbal keeping time, the ride joins it softly for
        those sixteen bars and leaves again (2026-11-18, the boredom meter: a battle piece's drums had sounded the same
        through a whole theme and into the next, 44 bars; "some of the instruments get boring"). Any other groove (a
        tavern's tambourine and side stick) is left as it is.

        At a heavy band's moment the drummer rides it out the same way: the cymbal keeping time goes over to the ride's
        bell for the second sixteen bars, or the bell joins a groove of the toms (the meter: 18 bars of a battle piece's
        40-bar last moment without a change)."""
        if not self.ch.band or not layers or (bar // 16) % 2 == 0:
            return layers                                   # (a theme the drums sit out stays without them)
        if moment:
            if not self.heavy:
                return layers
            keeper = ("hat open", "ride", "hat")
            if any(layer[0] in keeper for layer in layers):
                return [("bell", layer[1], 0.85 * layer[2]) + tuple(layer[3:]) if layer[0] in keeper else layer for layer in layers]
            if any(layer[0] in ("tom", "tom low") for layer in layers):
                return list(layers) + [("bell", "pulses", 0.4)]
            return layers
        if any(layer[0] in ("hat", "hat open") for layer in layers):
            return [("ride", layer[1], 0.9 * layer[2]) + tuple(layer[3:]) if layer[0] in ("hat", "hat open") else layer for layer in layers]
        if any(layer[0] in ("tom", "tom low") for layer in layers) and not any(layer[0] in ("hat open", "ride") for layer in layers):
            return list(layers) + [("ride", "halves", 0.35)]
        if TURNS_TO_HAT and any(layer[0] == "ride" for layer in layers) and not any(layer[0] in ("hat", "hat open") for layer in layers):
            # A groove that keeps time on the ride turns to the closed hat for its second sixteen bars, the same figure a
            # little softer: tighter after the wash (2026-11-19, the boredom meter: the fights' drums one colour 40 and 41
            # bars, Blood Machine and Lance Cry, their groove on the ride with nowhere to turn).
            return [("hat", layer[1], 0.85 * layer[2]) + tuple(layer[3:]) if layer[0] == "ride" else layer for layer in layers]
        return layers

    def drums(self) -> None:
        ch, beats, fight = self.ch, self.beats, self.fight
        main, other = self.groove, self.groove_b
        # A second groove for the second theme; where the character has only one, the same
        # with its last layer left out.
        second = other["theme"] if other is not main else main["theme"][:max(len(main["theme"]) - 1, 1)]

        def lay(layers: list, bar: int, bar_at: float, level: float, scale: float, chord: Chord, key: Key) -> None:
            for layer in layers:
                sound, where, loud = layer[0], layer[1], layer[2]
                if len(layer) > 3 and bar % layer[3]:
                    continue
                if crowded and sound in LOW:
                    continue                                    # the big drums have the low end
                if crowded and sound == "timpani":
                    where, loud = "down", loud * 0.8            # ...and the kettledrums only mark the bar
                for on, weight in self.spots(where):
                    if self.breathing(bar_at + on):
                        continue                                # the breath before an arrival
                    self.strike(sound, bar_at + on, min(loud * weight * scale * (0.55 + 0.6 * level), 1.0), chord, key)

        for section, first, key, chords in self.spans:
            part, bars = section.like, section.bars
            for bar, chord in enumerate(chords):
                level, bar_at, along = self.level(section, bar), first + bar * beats, bar / bars
                # Where the big drums play, the orchestra's own low drums leave the low end to
                # them and the kettledrums are played down. (A band keeps its kit as it is.)
                crowded = not ch.band and self.big(part, along)[0] is not None
                if part == "open" and ch.band and ch.opening == "drums" and not fight:
                    # The drummer opens the song alone, and a crash brings the riff in at the half (Character.opening).
                    lay(main["theme"], bar, bar_at, max(level, 0.5), 0.95, chord, key)
                    if bar == bars // 2:
                        self.strike("crash", bar_at, 0.7, chord, key)
                elif part == "open":
                    if ch.band and not fight and bar == bars - 1 and ch.kit in ("rock", "room"):
                        for on, weight in self.spots("pulses"):          # the sticks count the band in
                            self.strike("hat", bar_at + on, 0.5 * weight, chord, key)
                    if fight:
                        if bar == 0:
                            for sound in ("crash", "great drum" if "great drum" in ch.drums else "boom"):
                                if not (crowded and sound in LOW):
                                    self.strike(sound, bar_at, 0.85, chord, key)
                        elif bar >= 1:
                            lay(main["theme"], bar, bar_at, level, 0.8, chord, key)
                elif part == "first":
                    lay(self.cymbal(main["theme"], bar), bar, bar_at, level, 1.0, chord, key)
                    if bar >= self.fam.period and not (ch.band and self.heavy):
                        # The second time round a theme, the moment's small percussion joins softly (2026-11-16,
                        # played: "not enough instruments in each track").
                        lay([each for each in main["moment"] if each[0] in SMALL and each not in main["theme"]], bar, bar_at, level, 0.55, chord, key)
                elif part == "second":
                    keeping = second
                    if OPENS_OUT and ch.band and self.heavy:
                        # The band opens out for its other tune (2026-11-19, the boredom meter: a heavy band's drums one colour
                        # 34 to 68 bars across both its themes, King's Oath's and Banner Oath's; the turn from the hat to the
                        # ride sits too far under the kick and the snare to be heard): as the guitars ring, the drummer keeps
                        # time on the open hat, and goes over to the ride for the theme's second sixteen bars.
                        keeping = [("hat open", layer[1], 0.9 * layer[2]) + tuple(layer[3:]) if layer[0] == "hat" else layer
                                   for layer in second]
                    lay(self.cymbal(keeping, bar), bar, bar_at, level, 1.0 if other is not main else 0.85, chord, key)
                    if bar >= self.fam.period and not (ch.band and self.heavy):
                        lay([each for each in other["moment"] if each[0] in SMALL and each not in second], bar, bar_at, level, 0.55, chord, key)
                if part in ("first", "second"):
                    # Phrasing (2026-11-17, night: "make sure the individual stem tracks are interesting enough"; the drums
                    # played the same bar through a whole theme). The last bar of each phrase ends on a pickup of the
                    # groove's roll into the next, getting louder; the next phrase opens with its light stroke. A heavy
                    # band's drummer keeps time and fills only every other phrase.
                    period = self.fam.period * (2 if ch.band and self.heavy else 1)
                    groove = main if part == "first" else other
                    fill = self.fill_of(groove)
                    if bar % period == period - 1 and bar < bars - 1 and fill and not (crowded and fill in LOW):
                        count = 3 if self.pulse == 1.0 else 2
                        step = 0.25 if self.pulse == 1.0 else 0.5
                        for index in range(count):
                            self.strike(fill, bar_at + beats - (count - index) * step, (0.3 + 0.12 * index) * (0.6 + 0.6 * level), chord, key)
                    if bar % period == 0 and bar > 0 and groove["hit"]:
                        light = "ting" if groove["hit"] == "crash" and not self.heavy else groove["hit"]
                        self.strike(light, bar_at, 0.35 + 0.25 * level, chord, key)
                elif self.bass_break(part, bars, bar):
                    # Under the bass's break the drummer keeps time lightly: the hat on the eighths, the kick on the bar, the
                    # snare on the backbeat, and a fill into the band's entry.
                    lay([("hat", "halves", 0.42), ("boom", "down", 0.7), ("snare", "back", 0.5)], bar, bar_at, level, 0.8, chord, key)
                    if not self.bass_break(part, bars, bar + 1) and self.fill_of(main):
                        for index in range(4):
                            self.strike(self.fill_of(main), bar_at + beats - (4 - index) * 0.25, 0.5 + 0.12 * index, chord, key)
                elif part in ("build", "climb"):
                    # A rise begins on a theme's groove (the climb on the second theme's) and
                    # goes over to the moment's; its last bars are a roll, longer before the summit.
                    turn = 0.5 if part == "build" else 0.6
                    early = second if part == "climb" else main["theme"]
                    lay(early if along < turn else main["moment"], bar, bar_at, level, 1.0 if along < turn else 0.7, chord, key)
                    roll = main["roll"]
                    length = min((2 if self.heavy else 1) * (2 if part == "climb" else 1), bars)
                    if self.has_war and not ch.band and roll in LOW + ("timpani",):
                        roll = None                              # the big drums roll into the arrival themselves
                    if roll and bar >= bars - length:
                        step = 0.25
                        count = int(round(beats / step))
                        for index in range(count):
                            done = ((bar - (bars - length)) * count + index) / (length * count)
                            self.strike(roll, bar_at + index * step, (0.2 + 0.7 * done) * (0.6 + 0.4 * ch.weight), chord, key)
                elif self.stop_time(part, bars, bar):
                    # Stop-time after a light band's solo (STOP_TIME): the crash and the bass drum with the band's chord on the
                    # first beat, the hat on two and four keeping the time, and in the last bar a fill into the band's return.
                    self.strike("crash", bar_at, 0.85, chord, key)
                    self.strike("boom", bar_at, 0.85, chord, key)
                    lay([("hat", "back", 0.35)], bar, bar_at, level, 0.6, chord, key)
                    if self.stop_time(part, bars, bar) == "pickup" and self.fill_of(main):
                        for index in range(4):
                            self.strike(self.fill_of(main), bar_at + beats - (4 - index) * 0.25, 0.5 + 0.12 * index, chord, key)
                elif part in ("arrival", "summit"):
                    big = part == "summit"
                    groove = self.cymbal(main["moment"], bar, moment=True)
                    if self.stop_time(part, bars, bar - 1) == "pickup":
                        self.strike("crash", bar_at, 0.95, chord, key)       # the band back in after its stop-time
                    if self.after_solo(part, bar):
                        # After a light band's solo the drummer goes over to the ride for the last chorus (2026-11-20, the
                        # study: Lazy River Sway I's drums one colour 27 bars of its summit, on the hats all through).
                        groove = [("ride", layer[1], 0.9 * layer[2]) + tuple(layer[3:]) if layer[0] in ("hat", "hat open") else layer
                                  for layer in groove]
                    if self.digs_in(part, bars, bar):
                        # A heavy band's long moment digs in at its half (2026-11-19, the meter: the bass and the drums of a
                        # 32-bar arrival or summit one colour all through): the crash every other bar, over the ride's bell.
                        groove = [layer[:3] + (max(layer[3] // 2, 1),) + tuple(layer[4:]) if layer[0] == "crash" and len(layer) > 3
                                  else layer for layer in groove]
                    if self.geared(part, bars, bar):
                        # An orchestra's long moment goes up a gear every second phrase (2026-11-19, the boredom meter: the
                        # drums of Warcraft's summits one colour 19 to 23 bars, Withered Circle's, Quiet Nave's, Spirit
                        # Bells'): each drum one step busier and the cymbal twice as often, then back for the next phrase.
                        groove = [(sound, where if sound in CYMBALS else BUSIER_STROKES.get(where, where), loud,
                                   *([max(rest[0] // 2, 1)] if rest and sound in CYMBALS else rest))
                                  for sound, where, loud, *rest in groove]
                    if not (ch.band and self.heavy and bar == 0):          # a band's moment begins with a stop: the hit alone
                        lay(groove, bar, bar_at, level, 1.0 if big else 0.85, chord, key)
                    if bar == 0 and main["hit"]:
                        self.strike(main["hit"], bar_at, (0.6 + 0.35 * ch.weight) * (1.0 if big else 0.85), chord, key)
                        if self.heavy:
                            for sound in ch.drums[:2 if big else 1]:
                                if not (crowded and sound in LOW):
                                    self.strike(sound, bar_at, 0.9 if big else 0.75, chord, key)
                    fill = self.fill_of(main)
                    if bar % 8 == 7 and fill and bars - bar > 1 and not (crowded and fill in LOW):
                        for index in range(4):                       # a fill into the next time round
                            self.strike(fill, bar_at + beats - (4 - index) * 0.25, 0.45 + 0.12 * index, chord, key)
                elif part == "valley":
                    if self.breaks and ch.band and along < 0.5:
                        # A band's fight breaks down in its valley (2026-11-17, morning: its fight pieces went only 4 to
                        # 5 dB between their quietest part and their loudest, the whole band playing on through the
                        # valley): the riff stops under the clean guitar's theme, the bass holds its roots, and the
                        # drummer keeps time on the cymbal with the bass drum on the bar.
                        keeping = [layer for layer in main["theme"] if layer[0] in ("hat", "hat open", "ride")] or [("hat", "halves", 0.45)]
                        lay(keeping + [("boom", "down", 0.7)], bar, bar_at, level, 0.6, chord, key)
                    elif self.breaks and ch.band:
                        # ...then the groove is back, and a fill takes it into the climb.
                        lay(main["theme"], bar, bar_at, level, 0.65, chord, key)
                        if bar == bars - 1 and self.fill_of(main):
                            for index in range(4):
                                self.strike(self.fill_of(main), bar_at + beats - (4 - index) * 0.25, 0.4 + 0.12 * index, chord, key)
                    elif ch.band and VALLEY_KEEPS_TIME:
                        # A band's walking valley keeps time softly (VALLEY_KEEPS_TIME): the closed hat on the beat and the
                        # bass drum on the bar under the single player, and from the valley's second half the side stick on
                        # the backbeat, the band gathering itself before the climb.
                        keeping = [("hat", "pulses", 0.4), ("boom", "down", 0.5)]
                        if along >= 0.5:
                            keeping.append(("clack", "back", 0.45))
                        lay(keeping, bar, bar_at, level, 0.6, chord, key)
                elif part == "close":
                    # (2026-12-04, the audit. This was an `else`, written for the close. Since 2026-11-17, when the themes' phrasing began
                    # a chain of its own above it, the opening fell into it as well and had the close's drums: the theme's groove on the
                    # even bars of its first half, and the close's soft stroke on its second-last bar. Counted on take 1 of every sixth
                    # planned family, 278 openings: 2,553 strokes of that groove in the orchestra's 141, which has no drum written for
                    # its opening; 2,879 in 84 bands' that open on one guitar or on the bass, before the sticks count the band in; and
                    # where the drummer or a fight opens, the groove written a second time on those bars, 1,412 strokes at the moment
                    # of another on the same drum. An opening has the drums written for it above, and nothing from here.)
                    end = self.ending(part, bars, bar)
                    if end == "drive":
                        lay(self.cymbal(main["theme"], bar), bar, bar_at, max(level, 0.6), 0.9, chord, key)
                        if self.ending(part, bars, bar + 1) == "stop" and self.fill_of(main):
                            for index in range(4):                   # a fill into the stop
                                self.strike(self.fill_of(main), bar_at + beats - (4 - index) * 0.25, 0.5 + 0.12 * index, chord, key)
                    elif end in ("stop", "last"):
                        self.strike("crash", bar_at, 0.95 if end == "stop" else 1.0, chord, key)
                        self.strike("boom", bar_at, 0.95 if end == "stop" else 1.0, chord, key)
                    elif end == "ring":
                        # Around the toms, high to low, in sixteenths (eighths when it is fast), growing to the last hit.
                        step = 0.25 if self.fam.bpm <= 150 else 0.5
                        count = int(round(beats / step))
                        around = ("tom high", "tom high", "tom", "tom", "tom low", "tom low", "snare", "snare")
                        rolled = bars - 2 - (bars - (4 if bars >= 8 else 2))          # which of the ringing bars this is
                        for index in range(count):
                            grow = (rolled + index / count) / max(bars - 2 - (bars - (4 if bars >= 8 else 2)) + 1, 1)
                            self.strike(around[index * len(around) // count], bar_at + index * step, 0.5 + 0.45 * grow, chord, key)
                    else:
                        if along < 0.5 and bar % 2 == 0:
                            lay(main["theme"], bar, bar_at, level, 0.7, chord, key)
                        if bar == bars - 2 and main["hit"] and self.heavy:
                            self.strike("timpani" if "timpani" in ch.drums else "ting", bar_at, 0.45, chord, key)

    # --- the big drums -----------------------------------------------------------------------
    def big(self, part: str, along: float) -> tuple[str | None, float]:
        """What the war drums play in a bar, and how strongly, by the part of the story and how
        far through it the bar is. "low" is the low drum on the strong beats and its pickup
        into the bar line; "full" the whole ostinato; "top" the ostinato with every drum
        together on the bar; "single" one low stroke to the bar; None, nothing.

        A fight has them nearly all the way: low as it opens and under the second theme, the
        whole ostinato under the first, one stroke to the bar in the valley. Heavy music for
        walking has them from part of the way up each rise to the moment it comes to. In a
        rise they come in low, go over to the whole ostinato, and are struck harder as it
        goes. In the close they fall away. A band, which has a kit, has them only in its rises
        (and, in a fight, as it opens and in the valley)."""
        ch, fight = self.ch, self.fight
        if not self.has_war:
            return None, 0.0
        if part in ("build", "climb"):
            if ch.band:
                enter, whole = (0.2, 0.6) if fight else (0.4, 0.7)
            elif fight:
                enter, whole = (0.0, 0.35) if part == "build" else (0.15, 0.5)
            else:
                enter, whole = (0.3, 0.65) if part == "build" else (0.3, 0.6)
                if self.soft_war:
                    enter, whole = enter + 0.1, whole + 0.08            # lighter music: a little later up the rise, and softer
            if along < enter:
                return None, 0.0
            return ("low" if along < whole else "full"), (0.55 + 0.45 * along) * (0.9 if self.soft_war else 1.0)
        if ch.band:
            return {"open": ("low", 0.6), "valley": ("single", 0.5)}.get(part, (None, 0.0)) if fight else (None, 0.0)
        if part == "arrival":
            return ("full", 0.8) if self.soft_war else ("top", 0.9 if fight else 0.85)
        if part == "summit":
            return "top", 0.92 if self.soft_war else 1.0
        if part == "close":
            end = 0.75 if fight else 0.5
            return ("low", 0.7 * (1.0 - along / end)) if along < end else (None, 0.0)
        if not fight:
            return None, 0.0
        return {"open": ("low", 0.7), "first": ("full", 0.75), "second": ("low", 0.6), "valley": ("single", 0.5)}[part]

    def hands(self, part: str, along: float, bar: int) -> tuple[str | None, float]:
        """What the frame drums play in a bar, and how strongly: "all" (their whole pattern),
        "answer" (only its high strokes, in every second bar, between the war drums'), or
        nothing. Where the war drums play, the frame drums have the quieter drive: under the
        second theme (in a fight, or in a piece of the desert, the jungle or the highlands),
        as each rise begins, in a fight's valley, and answering at the first arrival. A lighter
        piece of those places has them instead of war drums, from its second theme on."""
        if not self.has_frames:
            return None, 0.0
        if not self.has_war:
            return {"second": ("all", 0.5), "build": ("all", 0.5 + 0.3 * along), "arrival": ("all", 0.8),
                    "climb": ("all", 0.5 + 0.35 * along), "summit": ("all", 0.9)}.get(part, (None, 0.0))
        if part in ("build", "climb"):
            return ("all", 0.5 + 0.3 * along) if along < 0.45 else (None, 0.0)
        if part == "arrival":
            return ("answer", 0.6) if bar % 2 else (None, 0.0)
        if part == "second":
            return ("all", 0.55) if self.fight or self.hand else (None, 0.0)
        if part == "valley":
            return ("all", 0.45) if self.fight else (None, 0.0)
        return None, 0.0

    def war_cycle(self) -> tuple[list[list[tuple[float, int, float]]], list[tuple[float, int, float]]]:
        """An ostinato for the war drums, of this take's own: two bars or four, and for each
        bar its strokes (where in the bar, which drum, how strong). The biggest drum is on
        the bar and the next biggest on the bar's other strong beats; a smaller drum has the
        pickup into each strong beat (always into the bar line). Between them runs what
        drives it, softly, on the smaller drums: every eighth, or two quick strokes before
        each beat, or (in slower, sparer music) only a stroke off the beat here and there. The
        metre's own groups are the strong beats.

        With the cycle comes its last bar once more, ending in a run down the drums from the
        smallest into the first beat of the bar after: that is played in every fourth bar."""
        rng, beats, pulse, starts = self.own("drum cycle"), self.beats, self.pulse, self.starts
        busy = self.ch.busy
        pickup = rng.choice((((-0.5, 0.6),), ((-0.5, 0.5), (-0.25, 0.7)), ((-0.25, 0.65),)))
        length = rng.choice((2, 2, 4))
        drive = rng.choice(("eighths", "gallop", "gallop") if self.fight else ("sparse", "eighths", "gallop") if busy >= 0.5
                           else ("sparse", "sparse", "eighths"))
        if pulse != 1.0 and drive == "gallop":
            drive = "eighths"                                   # in six-eight and the odd metres the eighths are the gallop
        pulses = [index * pulse for index in range(int(round(beats / pulse)))]
        cycle = []
        for bar in range(length):
            strokes = []
            for index, start in enumerate(starts):
                if index and bar % 2 == 0 and rng.random() < 0.2:
                    continue                                    # a strong beat left open now and then: air
                strokes.append((start, 36 if index == 0 else 38, 1.0 if index == 0 else 0.85))
            for edge in starts[1:] + [beats]:
                if edge == beats or rng.random() < 0.6:
                    strokes += [(edge + off, 41, loud) for off, loud in pickup]

            def free(on: float) -> bool:
                return not any(abs(on - at) < 1e-6 for at, _, _ in strokes)

            if drive == "eighths":
                strokes += [(on, 43 if on in pulses else 41, 0.4) for on in (index * 0.5 for index in range(int(round(beats / 0.5)))) if free(on)]
            elif drive == "gallop":
                for beat in pulses[1:] + [beats]:
                    strokes += [(beat + off, 41, loud) for off, loud in ((-0.5, 0.38), (-0.25, 0.48)) if free(beat + off)]
            else:
                strokes += [(on, 43, 0.5) for on in pulses if on not in starts and rng.random() < 0.2 + 0.4 * busy and free(on)]
            cycle.append(sorted(strokes))
        # The run down: eighths over the bar's last group (the last two beats of a bar that has one group).
        first = starts[-1] if len(starts) > 1 else beats - 2.0
        count = int(round((beats - first) / 0.5))
        run = [stroke for stroke in cycle[-1] if stroke[0] <= first + 1e-6] \
            + [(first + index * 0.5, (47, 45, 43, 41)[(index - 1) % 4], 0.55 + 0.25 * index / count) for index in range(1, count)]
        return cycle, sorted(run)

    def frame_cycle(self) -> list[list[tuple[float, int, float]]]:
        """Two bars for the frame drums, of this take's own: the low stroke on the strong
        beats, the high one on some of the beats between, and quiet strokes in the gaps."""
        rng, beats, pulse, starts = self.own("frame cycle"), self.beats, self.pulse, self.starts
        busy = self.ch.busy
        cycle = []
        for _ in range(2):
            strokes = []
            for index in range(int(round(beats / pulse))):
                on = index * pulse
                if on in starts:
                    strokes.append((on, 45 if on == 0 else 47, 0.9 if on == 0 else 0.75))
                elif rng.random() < 0.45 + 0.4 * busy:
                    strokes.append((on, 55 if rng.random() < 0.7 else 57, 0.55))
                if rng.random() < 0.15 + 0.35 * busy:
                    strokes.append((on + pulse / 2, 52 if rng.random() < 0.6 else 50, 0.38))
            cycle.append(sorted(strokes))
        return cycle

    def war_drums(self) -> None:
        """The war drums and the frame drums (see `big` and `hands` for where each plays)."""
        ch, beats = self.ch, self.beats
        if not (self.has_war or self.has_frames):
            return
        war, run = self.war_cycle() if self.has_war else ([], [])
        frames = self.frame_cycle() if self.has_frames else []
        bar_s = beats * 60.0 / self.fam.bpm
        for section, first, _, chords in self.spans:
            part, bars = section.like, section.bars
            # A rise ends in a roll: quick strokes on two drums, struck harder and harder, over
            # the last bar or two and through the breath, right up to the arrival. Sixteenths
            # where the music moves fast enough for those to be a roll; where it is slower,
            # six or eight to the beat, so that a roll is never under seven strokes a second.
            rolled = min(2 if part == "climb" or bar_s < 2.0 else 1, bars) if self.has_war and part in ("build", "climb") else 0
            quick = next((step for step in (0.25, 1.0 / 6.0) if step * 60.0 / self.fam.bpm <= 1.0 / 7.0 + 1e-9), 0.125)
            for bar in range(bars):
                level, bar_at, along = self.level(section, bar), first + bar * beats, bar / bars
                way, strength = self.hands(part, along, bar)
                if way and bar < bars - rolled:
                    for on, drum, weight in frames[bar % len(frames)]:
                        if (way == "all" or drum >= 50) and not self.breathing(bar_at + on):
                            self.put("drums", "frame drums", bar_at + on, 0.25, drum, min(weight * strength * (0.6 + 0.5 * level), 1.0))
                mode, strength = self.big(part, along)
                if bar >= bars - rolled:
                    count = int(round(beats / quick))
                    for index in range(count):
                        done = ((bar - (bars - rolled)) * count + index) / (rolled * count)
                        self.put("drums", "war drums", bar_at + index * quick, quick, 38 if index % 2 == 0 else 41,
                                 min((0.3 + 0.7 * done) * (0.7 + 0.3 * ch.weight), 1.0))
                    continue
                if mode is None:
                    continue
                if self.fight and not ch.band and part == "open" and bar == 0:
                    strokes = [(0.0, 36, 1.0), (0.0, 41, 0.9), (0.0, 45, 0.8)]            # a fight begins with every drum at once
                elif mode == "single":
                    strokes = [(0.0, 36, 0.9)]
                else:
                    strokes = run if bar % 4 == 3 else war[bar % len(war)]
                    if mode == "low":
                        strokes = [stroke for stroke in strokes if stroke[1] <= 38 or (stroke[1] == 41 and stroke[0] >= beats - 0.5 - 1e-6)]
                    elif mode == "top" and (part == "summit" or bar % 2 == 0):
                        strokes = strokes + [(0.0, 43, 0.8), (0.0, 47, 0.7)]             # every drum together on the bar, with the orchestra
                for on, drum, weight in strokes:
                    self.put("drums", "war drums", bar_at + on, 0.25, drum, min(weight * strength * (0.62 + 0.45 * level), 1.0))

    def marks(self) -> None:
        """What marks an arrival. A cymbal swells into it: one note that ends on the arrival's
        first beat and begins some seconds before, longer and louder before the summit than
        before the first arrival, and in the biggest pieces a short one into the second theme
        as well. A deep stroke lands on the first beat of the arrival and of the summit, and
        again, less hard, each time the theme comes round in them. The heaviest orchestral
        pieces have a gong at the summit (and the very heaviest a second, where the theme
        comes round for the last time). And music of the fire that has no forge of its own
        has an anvil struck on the second strong beat, every fourth bar of the arrival and
        every second bar of the summit."""
        ch, beats, period = self.ch, self.beats, self.fam.period
        beat_s = 60.0 / self.fam.bpm
        for index, (section, first, _, _) in enumerate(self.spans):
            part, bars = section.like, section.bars
            if self.has_swell and (part in ("arrival", "summit") or (part == "second" and ch.weight >= 0.95 and not ch.band)):
                seconds = {"arrival": 2.5 + 2.0 * ch.weight, "summit": 4.0 + 3.0 * ch.weight, "second": 2.5}[part]
                length = min(min(max(seconds, 2.0), 8.0) / beat_s, self.spans[index - 1][0].bars * beats)
                loud = {"arrival": 0.5 + 0.3 * ch.weight, "summit": 0.65 + 0.35 * ch.weight, "second": 0.45}[part]
                self.voice("drums", "swell").add(first - length, length, 49, loud)
            if part not in ("arrival", "summit"):
                continue
            summit = part == "summit"
            rounds = [bar for bar in range(0, bars, period) if bars - bar >= period]          # where the theme comes round
            if self.has_war and (summit or not self.soft_war):          # lighter music: the boom at its summit only
                for bar in rounds:
                    self.put("drums", "boom", first + bar * beats, 1.0, 36, (1.0 if summit else 0.85) if bar == 0 else (0.75 if summit else 0.65))
            if self.has_gong and summit and not self.tam_tam:          # grim music has the tam-tam there (`colours`)
                self.put("drums", "gong", first, 2.0, 48, 0.85)
                if ch.weight >= 1.0 and len(rounds) > 1:
                    self.put("drums", "gong", first + rounds[-1] * beats, 2.0, 48, 0.7)
            if self.embers:
                on = self.starts[1] if len(self.starts) > 1 else beats / 2
                for bar in range(0, bars, 2 if summit else 4):
                    self.put("drums", "anvil", first + bar * beats + on, 0.5, 60, 0.75 if summit else 0.6)
        self.colours()

    # --- effect marks --------------------------------------------------------------------------
    def breathe(self) -> None:
        """A wind player breathes (2026-11-18, Moonshine Blues: its harmonica held one chord a minute, notes 16 and 24
        bars long, as an organ would, and the boredom meter heard its opening unchanged 25 bars). A note held longer than
        a breath (BREATH) is played as breaths of whole bars, each let go half a beat before the next bar line it reaches
        and taken up again on it; an accordion's bellows turn the same way, less often."""
        bar_s = self.beats * 60.0 / self.fam.bpm
        for parts in self.voices.values():
            for voice in parts.values():
                breath = BREATH.get(voice.instrument)
                if not breath or voice.drums or not voice.notes:
                    continue
                span = max(1, int(breath / bar_s)) * self.beats
                out: list[Note] = []
                for note in voice.notes:
                    end = note.start + note.length
                    if note.length <= span + 0.01:
                        out.append(note)
                        continue
                    at = note.start
                    while end - at > 0.01:
                        upto = min((math.floor(at / span + 1e-6) + 1) * span, end)
                        # (2026-11-28: a note held past the take's end, its last chord left ringing, was taken up again AT the end, a
                        # breath begun after the music is over: lantern walk's harmonica, beat 736 of 736, whenever it sang the tune.
                        # The breath that reaches the end is the last, held as the note was.)
                        last = end - upto <= 0.01 or upto >= self.total - 1e-6
                        length = end - at if last else max(upto - at - 0.5, 0.5)
                        out.append(Note(at, length, note.pitch, note.loud))
                        if last:
                            break
                        at = upto
                voice.notes = sorted(out, key=lambda note: (note.start, note.pitch))

    def effects(self) -> None:
        """Effect marks where the music asks for them, on the part that plays it (2026-11-18: "guitars should have
        effects in the 70s bro", "the music itself should denote the effects it shouldnt be standard"). A band's
        guitars, as a player of the time works his pedals:

        - a rhythm guitar whose chords ring is coloured where a passage comes back, the first time it is heard dry:
          by a phaser that sweeps once for each chord it holds, or in some takes by a slow flanger;
        - a chord held into an arrival is flanged by hand across exactly that chord, and is dry when the arrival lands;
        - a long rise opens on the rhythm guitar's wah, held at the heel as it begins and brought by hand to the toe, and so
          does a long opening, on the guitar that carries its riff, across its second half;
        - the lead's busy runs at a moment go through a wah rocked at the pace of its own notes, and a long note held
          at a moment is opened slowly from heel to toe (the cry);
        - a clean guitar's broken chords that ring in the quiet go through a vibe, and where the clean guitar is the band's
          whole accompaniment, wherever a passage comes back.

        Chugs, stabs and short notes stay dry, and so does everything where the music does not ask. The marks follow
        this take's own notes, so no two takes have them in the same places. (`BAND_PEDALS`, on since the demos were
        heard, var/listen/now.html.)"""
        if not self.ch.band:
            if ORCHESTRA_MARKS:
                self._orchestra_marks()
            return
        if not BAND_PEDALS:
            return
        rng = random.Random(self.fam.seed * 7919 + self.take * 104729 + 17)      # its own: the writing's draws are not moved
        depth = 0.6 if self.ch.light else 1.0
        colour = rng.choice(("phaser", "phaser", "flanger"))                      # how this take colours a passage come back
        heard: set[tuple[str, ...]] = set()
        returns = []
        for section, first, _, _ in self.spans:
            harmony = tuple(section.chords)
            returns.append(harmony in heard or section.like in ("valley", "summit"))
            heard.add(harmony)
        riffs = any(voice.instrument == "rhythm guitar" and voice.notes for parts in self.voices.values() for voice in parts.values())
        for channel, parts in self.voices.items():
            for name, voice in parts.items():
                if not voice.notes or voice.drums:
                    continue
                if voice.instrument == "rhythm guitar":
                    self._ringing_marks(voice, returns, colour, depth)
                    self._opening_marks(voice, depth)
                elif name.endswith(" solo"):
                    self._solo_marks(voice, depth)
                elif voice.instrument == "lead guitar" and "twin" not in name:
                    self._lead_marks(voice, depth)          # (a second guitar in harmony stays dry: the harmony is its colour)
                elif voice.instrument == "guitar":
                    self._vibe_marks(voice, depth)
                    if not riffs:
                        self._shimmer_marks(voice, depth)
                elif voice.instrument == "single guitar":
                    self._opening_marks(voice, depth)

    def _orchestra_marks(self) -> None:
        """An orchestra's effects, where its music asks (2026-11-18: "this might apply to other genres too"): the valley
        further off, its pads' top closing as it begins and opening again at the climb, as the far end of a hall sounds;
        and a plucked or struck line's last note of each phrase left to hang in an echo (a harp's, a celesta's), not one
        echo on every note. A light piece has them less far."""
        beats = self.beats
        depth = 0.6 if self.ch.light else 0.8
        valley = next(((first, first + section.bars * beats) for section, first, _, _ in self.spans if section.like == "valley"), None)
        for channel, parts in self.voices.items():
            for voice in parts.values():
                if not voice.notes or voice.drums:
                    continue
                if valley and channel == "texture" and voice.instrument in DISTANT and self._notes_in(voice, *valley):
                    a, b = valley
                    turn = min(2 * beats, (b - a) / 4)
                    voice.mark("lowpass", [(a - 0.05, 20000.0), (a + turn, 3500.0), (b - turn, 3500.0), (b, 20000.0)])
                    voice.set("lowpass resonance", 0.05)
                if voice.instrument in STRUCK and channel in ("lead", "rhythm", "texture"):
                    phrases: dict[int, list[Note]] = {}
                    for note in voice.notes:
                        phrases.setdefault(int(note.start // (4 * beats)), []).append(note)
                    points: list[tuple[float, float]] = []
                    for _, mine in sorted(phrases.items()):
                        last = max(mine, key=lambda note: note.start)
                        end = last.start + last.length
                        points += [(last.start - 0.05, 0.0), (last.start, depth), (end + 0.25, depth), (end + 0.75, 0.0)]
                    if points:
                        voice.mark("echo", points)
                        voice.set("echo beats", 0.75)
                        voice.set("echo feedback", 0.4)

    def _notes_in(self, voice: Voice, first: float, last: float) -> list[Note]:
        return [note for note in voice.notes if first - 1e-6 <= note.start < last - 1e-6]

    @staticmethod
    def _sounding(notes: list[Note], first: float, last: float) -> float:
        """How much of a stretch a part sounds in, 0 to 1: strummed chords that run into each other near 1, palm-muted
        chugs with air between them well under."""
        spans = sorted((max(note.start, first), min(note.start + note.length, last)) for note in notes)
        total, reach = 0.0, first
        for start, end in spans:
            if end > reach:
                total += end - max(start, reach)
                reach = end
        return total / max(last - first, 1e-6)

    def _ringing_marks(self, voice: Voice, returns: list[bool], colour: str, depth: float) -> None:
        """A rhythm guitar's colour where a passage comes back and its chords ring, and its jet into an arrival."""
        beats = self.beats
        bars_a_chord: list[float] = []
        for (section, first, _, _), back in zip(self.spans, returns):
            last = first + section.bars * beats
            notes = self._notes_in(voice, first, last)
            if not notes:
                continue
            if section.story == "rise":
                # The jet: a chord held two beats or more that rings into the arrival, flanged by hand from its first beat
                # to the arrival, the delay drawn from short to long and back to the middle as the chord dies into it.
                held = [note for note in notes if note.length >= 2.0 and note.start + note.length >= last - beats - self.breath]
                jet = min(note.start for note in held) if held else None
                if section.bars >= 16:
                    # A long rise opens (2026-11-18, the boredom meter: a battle piece's rhythm guitar kept one colour
                    # through a 36-bar rise): the wah rocked back to the heel as the rise begins, dark, and brought forward
                    # by hand to the toe by its last bars, slowly at first; let go where the jet begins or the arrival
                    # lands, so the moment comes in open and dry. Half in, the guitar keeps its body.
                    end = jet - 0.25 if jet is not None else last
                    if end - first >= 8 * beats:
                        voice.mark("wah", [(first, 0.0), (first + beats, 0.55 * depth), (end - 0.25, 0.55 * depth), (end, 0.0)])
                        voice.mark("wah depth", [(first, 0.0), (end, 0.0)])
                        voice.mark("wah position", [(first, 0.05), (first + 0.6 * (end - first), 0.4), (end - 0.25, 0.95)])
                if held:
                    start = jet
                    voice.mark("flanger", [(start - 0.25, 0.0), (start, depth), (last - 0.05, depth), (last, 0.0)])
                    # By hand while it is in; sweeping in time again once it is out (a colour of this take may use it).
                    voice.mark("flanger depth", [(start - 0.3, 1.0), (start - 0.25, 0.0), (last, 0.0), (last + 0.05, 1.0)])
                    voice.mark("flanger position", [(start, 0.0), (start + 0.7 * (last - start), 1.0), (last, 0.55)])
                continue
            if not back or section.story == "moment" or self._sounding(notes, first, last) < 0.6:
                continue                                    # heard for the first time, the moment itself, or a chug: dry
            # One sweep for each chord as it is held: the bars from one change of chord to the next, as the section has them.
            changes = 1 + sum(1 for before, after in zip(section.chords, section.chords[1:]) if after != before)
            bars_a_chord.append(section.bars / changes)
            fade = min(beats, 0.25 * section.bars * beats)
            voice.mark(colour, [(first, 0.0), (first + fade, depth), (last - fade, depth), (last, 0.0)])
        if bars_a_chord:
            sweep = min(max(statistics.median(bars_a_chord), 0.5), 4.0)
            voice.set("phaser bars" if colour == "phaser" else "flanger bars", sweep if colour == "phaser" else 2.0 * sweep)
            voice.set("phaser feedback" if colour == "phaser" else "flanger feedback", 0.5 if colour == "phaser" else 0.4)
        if "flanger" in voice.effects:
            voice.set("flanger feedback", voice.settings.get("flanger feedback", 0.7))

    def _lead_marks(self, voice: Voice, depth: float) -> None:
        """The lead's wah at the moments: rocked at the pace of its own notes through a busy run (at the first moment
        only where it runs hard, at the summit wherever it is busy), and opened by hand across a long held note."""
        beats = self.beats
        paces = []
        for section, first, _, _ in self.spans:
            if section.story != "moment" or (section.like == "summit" and self.soloed):
                continue                            # (a summit with a solo has no pedal: see _solo_marks)
            last = first + section.bars * beats
            notes = self._notes_in(voice, first, last)
            if not notes:
                continue
            onsets = sorted({round(note.start, 3) for note in notes})
            gaps = [after - before for before, after in zip(onsets, onsets[1:]) if after - before > 0.05]
            busy = len(onsets) / (last - first)
            long_notes = [note for note in notes if note.length >= 2.0]
            rocked = busy >= (1.0 if section.like == "summit" else 1.5) and bool(gaps)
            if rocked:
                paces.append(statistics.median(gaps))
                voice.mark("wah", [(first, 0.0), (first + 0.5, depth), (last - 0.5, depth), (last, 0.0)])
                voice.mark("wah depth", [(first, 0.9), (last, 0.9)])
            for note in long_notes:
                # The cry: rocking stops, the pedal goes back to the heel and is pushed down across the note.
                begin, end = note.start, note.start + note.length
                if not rocked:
                    voice.mark("wah", [(begin - 0.1, 0.0), (begin, depth), (end - 0.1, depth), (end, 0.0)])
                voice.mark("wah depth", [(begin - 0.05, 0.9), (begin, 0.0), (end - 0.05, 0.0), (end, 0.9)])
                voice.mark("wah position", [(begin, 0.1), (begin + 0.75 * (end - begin), 0.95), (end, 0.95)])
        if paces:
            pace = statistics.median(paces)
            voice.set("wah beats", 0.5 if pace <= 0.3 else 1.0)       # rocked in eighths over sixteenths, else on every beat

    def _solo_marks(self, voice: Voice, depth: float) -> None:
        """The solo's colour: no pedal at all, and a tape echo a dotted eighth behind it, so that its held notes sing on
        into the room. (The first solo was rocked on the wah from end to end and its every long note made to cry: "all
        wammy no chill", "thats not a guitar solo thats a solo effect track", 2026-11-18.)"""
        first = min(note.start for note in voice.notes)
        last = max(note.start + note.length for note in voice.notes)
        send = 0.35 if depth >= 1.0 else 0.28
        voice.mark("echo", [(first - 0.1, 0.0), (first, send), (last, send), (last + 1.5, 0.0)])
        voice.set("echo beats", 0.75)
        voice.set("echo feedback", 0.3)
        if SOLO_FLANGER:
            # (2026-11-19, 13:15: "i think you need the solos to do some flange shit like move a little".) A flanger sweeping
            # in time under it, a little: in from its first bar, opening a little more toward its peak, its highest note, and
            # out as it ends. Each solo its own sweep (one bar, two or four) and its own bite (the feedback). Never rocked by
            # hand, never on every note: it moves, it does not cry.
            mine = random.Random("solo flanger/%d/%d/%s" % (self.fam.seed, self.take, voice.instrument))
            amount = 0.3 if depth >= 1.0 else 0.24
            peak = max(voice.notes, key=lambda note: (note.pitch, -note.start)).start
            ease = min(self.beats, max(peak - first, 0.5) / 2)
            voice.mark("flanger", [(first - 0.1, 0.0), (first + ease, amount), (max(peak, first + ease + 0.05), amount * 1.5),
                                   (max(last - self.beats, peak + 0.1), amount * 1.2), (last + 0.5, 0.0)])
            voice.set("flanger bars", mine.choice((1.0, 2.0, 2.0, 4.0)))
            voice.set("flanger feedback", mine.choice((0.3, 0.45, 0.6)))
        # Over the band, as a solo stands: played at the lead's level it was 2 dB under the rhythm guitars and 4 under the
        # twin guitars' theme after it (Free Blades' demo, 22:25).
        voice.set("gain db", SOLO_LIFT)

    def _opening_marks(self, voice: Voice, depth: float) -> None:
        """The guitar that carries a long opening's riff (16 bars or more: Cobra Fever's lone guitar went 20 bars without
        a change, 2026-11-18; in Hammer Thunder's fifth take the band opens together and the rhythm guitar carried the
        16): dry for the first half, then the wah held at the heel and opened by hand to the toe by its last bar, slowly
        at first, and let go as the band comes in with the first theme, as a long rise opens. A guitar that only counts
        the band in at the opening's end is left dry."""
        beats = self.beats
        for section, first, _, _ in self.spans:
            if section.story != "open" or section.bars < 16:
                continue
            last = first + section.bars * beats
            begin, end = first + (section.bars // 2) * beats, last - 0.25
            halves = section.bars - section.bars // 2
            playing = sum(1 for bar in range(halves) if self._notes_in(voice, begin + bar * beats, begin + (bar + 1) * beats))
            if playing < 0.75 * halves:
                continue                                    # (a riff of short strokes plays in every bar: that is carrying it)
            voice.mark("wah", [(begin - 0.25, 0.0), (begin + beats, 0.55 * depth), (end - 0.25, 0.55 * depth), (end, 0.0)])
            voice.mark("wah depth", [(begin - 0.3, 0.0), (end, 0.0)])
            voice.mark("wah position", [(begin, 0.05), (begin + 0.6 * (end - begin), 0.4), (end - 0.25, 0.95)])

    def _shimmer_marks(self, voice: Voice, depth: float) -> None:
        """A clean guitar that is the band's whole accompaniment (a light band's broken chords, with no rhythm guitar:
        Lantern Walk, 2026-11-18, had no mark at all, its guitar playing only where the music is above the quiet): dry
        through the first theme, the vibe coming in with the second and staying through the moments, where a light band's
        arpeggios want the shimmer that a heavy band's arrival, struck dry, does not. The rises are left as they are."""
        beats = self.beats
        for section, first, _, _ in self.spans:
            if section.like not in ("second", "arrival", "summit") or max(section.level) <= VIBE_QUIET:
                continue                                    # (the quiet passages are the vibe's own: `_vibe_marks`)
            last = first + section.bars * beats
            notes = self._notes_in(voice, first, last)
            if not notes or self._sounding(notes, first, last) < 0.5:
                continue
            fade = min(2.0, 0.25 * section.bars * beats)
            voice.mark("phaser", [(first, 0.0), (first + fade, 0.85 * depth), (last - fade, 0.85 * depth), (last, 0.0)])

    def _vibe_marks(self, voice: Voice, depth: float) -> None:
        """A clean guitar's vibe where its broken chords ring in the quiet."""
        beats = self.beats
        for section, first, _, _ in self.spans:
            last = first + section.bars * beats
            notes = self._notes_in(voice, first, last)
            if not notes or max(section.level) > VIBE_QUIET or self._sounding(notes, first, last) < 0.5:
                continue
            fade = min(2.0, 0.25 * section.bars * beats)
            voice.mark("phaser", [(first, 0.0), (first + fade, 0.85 * depth), (last - fade, 0.85 * depth), (last, 0.0)])
            voice.set("phaser bars", 0.5)
            voice.set("phaser feedback", 0.35)

    def colours(self) -> None:
        """What Muse Percussion adds (see `cast`). The tam-tam: struck at the summit of grim
        heavy music (in place of the gong) and at the arrival of a boss, and touched softly as a
        dark cave's music opens. The mark tree: brushed into each moment of light and mystic
        music, and into the second time round its first theme. A soft roll on the suspended
        cymbal into the moments of light music, which has no swell of its own. The field drum:
        a roll into each moment of regal music and of the battlegrounds, and at the summit its
        march on the off-beats. The taikos: with the big drums at the summits of jungle, fire
        and desert music and of the fights, and their pickup into each moment. The bass drum's
        rumble under a storm's rise."""
        ch, beats, period = self.ch, self.beats, self.fam.period
        beat_s = 60.0 / self.fam.bpm

        def roll(name: str, end: float, seconds: float, low: float, high: float, pitch: int, before: float) -> None:
            length = min(max(seconds / beat_s, 1.0), before)
            voice = self.voice("drums", name)
            voice.add(end - length, length, pitch, high)
            voice.swells += [(end - length, low), (end - 0.01, high), (end + 0.01, low)]

        for index, (section, first, _, _) in enumerate(self.spans):
            part, bars = section.like, section.bars
            before = self.spans[index - 1][0].bars * beats if index else 0.0
            moment = part in ("arrival", "summit")
            summit = part == "summit"
            if self.tam_tam:
                if summit:
                    self.put("drums", "tam-tam", first, 4.0, 52, 0.85)
                elif part == "arrival" and ch.role == "boss":
                    self.put("drums", "tam-tam", first, 4.0, 52, 0.7)
                elif part == "open" and ch.role == "depths":
                    self.put("drums", "tam-tam", first, 4.0, 52, 0.3)
            if self.tree and before:
                if moment:
                    self.put("drums", "mark tree", first - min(1.0, before), 2.0, 84, 0.55 if summit else 0.45)
                elif part == "first" and bars > period and "mystic" in ch.kinds:
                    self.put("drums", "mark tree", first + period * beats - 1.0, 2.0, 84, 0.35)
            if self.soft_roll and moment and before:
                roll("cymbal roll", first, 3.0 if summit else 2.0, 0.08, 0.5 if summit else 0.4, 57, before)
            if self.field and before:
                if moment:
                    roll("field drum roll", first, 2.0 if summit else 1.5, 0.2, 0.75 if summit else 0.6, 38, before)
                if summit:
                    offs = [start + self.pulse / 2 for start in self.starts] if self.pulse == 1.0 else self.starts[1:]
                    for bar in range(0, bars, 2):
                        for on in offs:
                            self.put("drums", "field drum", first + bar * beats + on, 0.25, 38, 0.45)
            if self.taikos and moment:
                if before:
                    for count in range(4):                         # the pickup: four strokes, rising, into the moment
                        self.put("drums", "taikos", first - (4 - count) * self.pulse / 2, 0.25, 86, 0.4 + 0.12 * count)
                if summit:
                    for bar in range(bars):
                        for number, on in enumerate(self.starts):
                            self.put("drums", "taikos", first + bar * beats + on, 0.5, 87, 0.85 if number == 0 else 0.65)
            if self.rumble and part in ("build", "climb"):
                end = first + bars * beats
                roll("concert drum roll", end, 4.0 if part == "climb" else 3.0, 0.1, 0.8, 36, bars * beats)
