"""The orchestra's battery for its fights and its heavy music for walking: the war drums, the frame drums, the deep stroke,
the cymbal's swell into a moment and the gong. The data and the intent are the old writer's (orchestra.Take: war_cycle,
frame_cycle, big, hands, marks); where each plays is laid here with this composer's form and phrases
(`arrange.Song.lay_battery`).

- WHO (`armed`). A fight (a battle, a boss, a storm, a battleground) has the war drums nearly all the way; heavy music for
  walking (weight 0.8 and over) has them from part of the way up each rise to the moment it comes to, and in the moments.
  A band has its kit; music for a town, the night, a camp, an inn or the depths has none of this.
- THE WAR DRUMS are an ensemble with an ostinato of the take's own (`Battery`): the biggest drum on the bar, the next on the
  bar's other strong beats, a smaller drum's pickup into them (always into the bar line), and between them what drives it,
  softly: every eighth, two quick strokes before each beat, or a stroke off the beat here and there. Written 36 is every
  low drum at once, 38 the deep floor tom, 41 the other kit's, 43 the deep one struck at its edge, 45 and 47 the toms
  (sounds._WAR). Where they play, the orchestra's own low drums leave the low end to them and the kettledrums only mark the
  bar (`arrange.Song.crowded`).
- HOW THEY GO WITH THE FORM (`war_way`). In a fight's opening every drum strikes at once and the low drums take it on; under a
  theme said plainly the low drums alone, enriched the whole ostinato; under the second theme the frame drums carry the
  drive over one low stroke to the bar (the low drums once it is enriched). Up a rise they come in low and go over to the
  whole ostinato, struck harder as it goes, and the rise ends on a roll that runs through the breath into the arrival. At
  the arrival and the summit every drum strikes together on the bar (at the arrival every other bar). In the valley they
  rest. In the close they fall away.
- PHRASES. The last bar of each phrase (four units of the theme) is a run down the drums into the next downbeat, where the
  drums go on into it; into a valley they stop.
- WHAT MARKS A MOMENT (`arrange.Song.moment`). A cymbal swells into the arrival and the summit, ending on their first beat;
  the deep stroke falls on that beat and on each statement of the theme in them, with the kettledrums where the character
  has them; at the summit of the heaviest a gong (the tam-tam in grim music, which strikes a boss's arrival too).
- THE TUNE STAYS OVER IT. A kettledrum's stroke where the war drums play lies a third or more under the tune's highest line,
  an octave down where that is not so, or is not struck (`arrange.Song.under_tune`).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from ..orchestra import FIGHTS, KINDS_ALL, Character

WAR = "war drums"
FRAMES = "frame drums"
LOW = ("boom", "great drum", "taiko", "deep")      # the orchestra's own low drums, which leave the low end to the war drums
PITCHED = ("timpani", "great drum", "taiko", "church bell")     # its drums of a pitch, struck with the deep stroke
HAND_KINDS = {"desert", "jungle", "highland"}      # where the frame drums go under the second theme in music for walking
GRIM_KINDS = {"haunted", "infernal"}               # where the tam-tam is struck in place of the gong


def armed(ch: Character) -> str | None:
    """Whether a character's music has the war drums: "fight" for a fight, "walk" for heavy music for walking, else None."""
    if ch.band or ch.style == "knight":
        return None
    if ch.role in FIGHTS:
        return "fight"
    if ch.role == "wander" and ch.weight >= 0.8:
        return "walk"
    return None


def kinds_of(ch: Character) -> set[str]:
    """The kinds of place a character is for, where it is not for every kind."""
    return set(ch.kinds) if len(ch.kinds) < len(KINDS_ALL) else set()


Stroke = tuple[float, int, float]                  # (where in the bar, which drum, how hard)


@dataclass
class Battery:
    """A take's war drums and frame drums: the ostinato (a cycle of two or four bars), the run that ends a phrase, the frame
    drums' two bars; and who strikes the moments (the gong or the tam-tam)."""
    way: str                                       # "fight" or "walk"
    cycle: list[list[Stroke]] = field(default_factory=list)
    run: list[Stroke] = field(default_factory=list)
    frames: list[list[Stroke]] = field(default_factory=list)
    hand: bool = False                             # the frame drums go under the second theme
    gong: str | None = None                        # "gong", "tam-tam" or None
    second_gong: bool = False                      # the very heaviest strike it again where the theme comes round last

    @property
    def fight(self) -> bool:
        return self.way == "fight"


def battery(ch: Character, beats: float, group: tuple[float, ...], rng_war: random.Random, rng_frames: random.Random) -> Battery | None:
    """A take's battery, drawn on generators of its own (the war drums', the frame drums'), or None where the character has
    none (`armed`)."""
    way = armed(ch)
    if way is None:
        return None
    starts, at = [], 0.0
    for size in group:
        starts.append(at)
        at += size
    pulse = 0.5 if any(size % 1 for size in group) else 1.0
    cycle, run = war_cycle(rng_war, beats, pulse, starts, ch.busy, way == "fight")
    frames = frame_cycle(rng_frames, beats, pulse, starts, ch.busy)
    kinds = kinds_of(ch)
    grim = bool(kinds & GRIM_KINDS) or ch.role == "boss"
    gong = ("tam-tam" if grim else "gong") if ch.weight >= 0.9 else None
    return Battery(way, cycle, run, frames, hand=way == "fight" or bool(kinds & HAND_KINDS), gong=gong,
                   second_gong=gong == "gong" and ch.weight >= 1.0)


def war_cycle(rng: random.Random, beats: float, pulse: float, starts: list[float], busy: float, fight: bool) -> tuple[list[list[Stroke]], list[Stroke]]:
    """The war drums' ostinato, of the take's own: two bars or four, each bar's strokes. The biggest drum on the bar and the
    next on the bar's other strong beats (one of those left open now and then, for air); a smaller drum's pickup into
    the bar line, and into some of the other strong beats; between them what drives it, softly: every eighth, or two quick
    strokes before each beat, or (in sparer music) a stroke off the beat here and there. And the run: the cycle's last bar
    as far as its last strong beat, then eighths down the drums from the smallest into the next bar's first beat."""
    pickup = rng.choice((((-0.5, 0.6),), ((-0.5, 0.5), (-0.25, 0.7)), ((-0.25, 0.65),)))
    length = rng.choice((2, 2, 4))
    drive = rng.choice(("eighths", "gallop", "gallop") if fight else ("sparse", "eighths", "gallop") if busy >= 0.5 else ("sparse", "sparse", "eighths"))
    if pulse != 1.0 and drive == "gallop":
        drive = "eighths"                                   # (in six-eight the eighths are the gallop)
    pulses = [index * pulse for index in range(int(round(beats / pulse)))]
    cycle = []
    for bar in range(length):
        strokes: list[Stroke] = []
        for index, start in enumerate(starts):
            if index and bar % 2 == 0 and rng.random() < 0.2:
                continue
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
    first = starts[-1] if len(starts) > 1 else beats - 2.0
    count = int(round((beats - first) / 0.5))
    run = [stroke for stroke in cycle[-1] if stroke[0] <= first + 1e-6] \
        + [(first + index * 0.5, (47, 45, 43, 41)[(index - 1) % 4], 0.55 + 0.25 * index / count) for index in range(1, count)]
    return cycle, sorted(run)


def frame_cycle(rng: random.Random, beats: float, pulse: float, starts: list[float], busy: float) -> list[list[Stroke]]:
    """The frame drums' two bars, of the take's own: the low stroke on the strong beats (45 on the bar, 47 on the others),
    the high one (55, 57) on some of the beats between, and quiet strokes (50, 52) in the gaps."""
    cycle = []
    for _ in range(2):
        strokes: list[Stroke] = []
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


def war_way(fight: bool, part: str, along: float, stage: str = "") -> tuple[str | None, float]:
    """What the war drums play in a bar, and how strongly, by the part of the story (`part`, the section's writing), how far
    through it the bar is (`along`, 0 to 1), and how a theme is said there (`stage`: "plain" or "rich"). "all" is every drum
    at once on the bar; "low" the low drums on the strong beats with the pickup into the bar line; "single" one low stroke
    to the bar; "full" the whole ostinato; "top" the ostinato with every drum together on the bar; None, nothing."""
    if part in ("build", "climb"):
        if fight:
            enter, whole = (0.0, 0.35) if part == "build" else (0.15, 0.5)
        else:
            enter, whole = (0.3, 0.65) if part == "build" else (0.3, 0.6)
        if along < enter - 1e-9:
            return None, 0.0
        return ("low" if along < whole else "full"), 0.55 + 0.45 * along
    if part == "arrival":
        return "top", 0.9 if fight else 0.85
    if part == "summit":
        return "top", 1.0
    if part == "close":
        end = 0.75 if fight else 0.5
        return ("low", 0.7 * (1.0 - along / end)) if along < end else (None, 0.0)
    if not fight:
        return None, 0.0
    if part == "open":
        return ("all" if along == 0.0 else "low"), 0.7
    if part == "first":
        return ("full", 0.75) if stage != "plain" else ("low", 0.7)
    if part == "second":
        return ("low", 0.6) if stage != "plain" else ("single", 0.55)
    return None, 0.0                                       # (the valley: the drums rest)


def frames_way(battery: Battery, part: str, along: float, bar: int, stage: str = "") -> tuple[str | None, float]:
    """What the frame drums play in a bar: "all" their two bars, "answer" only their high strokes every second bar, between
    the war drums' strokes, or nothing. They have the quieter drive: as each rise begins, under the second theme (in a
    fight, or in music for walking of the desert, the jungle or the highlands, once the theme is enriched), and answering
    at the arrival."""
    if part in ("build", "climb"):
        return ("all", 0.5 + 0.3 * along) if along < 0.45 else (None, 0.0)
    if part == "arrival":
        return ("answer", 0.6) if bar % 2 else (None, 0.0)
    if part == "second" and battery.hand and (battery.fight or stage != "plain"):
        return "all", 0.55 if battery.fight else 0.5
    return None, 0.0


def war_bar(battery: Battery, way: str, bar: int, beats: float, phrase_end: bool, every_drum: bool) -> list[Stroke]:
    """One bar of the war drums in a way (`war_way`): the cycle's bar (the run down the drums where it ends a phrase and the
    whole ostinato plays), thinned to the low drums and the pickup into the next bar, or one stroke, or with every drum
    together on the bar."""
    if way == "all":
        return [(0.0, 36, 1.0), (0.0, 41, 0.9), (0.0, 45, 0.8)]
    if way == "single":
        return [(0.0, 36, 0.9)]
    strokes = battery.run if phrase_end and way in ("full", "top") else battery.cycle[bar % len(battery.cycle)]
    if way == "low":
        strokes = [stroke for stroke in strokes if stroke[1] <= 38 or (stroke[1] == 41 and stroke[0] >= beats - 0.5 - 1e-6)]
    elif way == "top" and every_drum:
        strokes = strokes + [(0.0, 43, 0.8), (0.0, 47, 0.7)]
    return strokes


def quick(bpm: float) -> float:
    """How far apart a roll's strokes are, in beats: sixteenths where they come seven to a second or more; where the music is
    slower, six or eight to the beat, so that a roll is never under seven strokes a second."""
    return next((step for step in (0.25, 1.0 / 6.0) if step * 60.0 / bpm <= 1.0 / 7.0 + 1e-9), 0.125)


def roll(beats: float, bpm: float, bars: int, bar: int, weight: float) -> list[Stroke]:
    """One bar (the `bar`th of `bars`) of the roll that ends a rise: quick strokes (`quick`) on two drums, from drummer to
    drummer, harder and harder up to the arrival."""
    step = quick(bpm)
    count = int(round(beats / step))
    out = []
    for index in range(count):
        done = (bar * count + index) / (bars * count)
        out.append((index * step, 38 if index % 2 == 0 else 41, min((0.3 + 0.7 * done) * (0.7 + 0.3 * weight), 1.0)))
    return out
