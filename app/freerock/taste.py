"""What Sky likes, learned from what they say of the songs (2026-12-10). Sky: "make sure the good bad thing matters on the player
thats the only time ill really give feedback", "it should feed back into how songs in the future are created in some way", "it should
think musically, okay this song did some things right, what are they", "and over time learn from me, by finding patterns", "design an
upgrade and build it".

Four parts, each said in a musician's words:

- `traits`: a song read from its music sheet as a musician reads one: its style, character and kind of place, its mode, pace, metre
  and length, who plays it (the lead, the band, company or act, the kit, the bass, the bed, the drums beside the kit), its tune in the
  first theme (how wide it ranges, whether it sings in steps or leaps, how busy it is, how high it sits), its summit (how many voices
  at the first moment), whether a solo sings, how far its levels swing, how many chords its theme turns through, and who wrote it.
  Each is a word or two, so that what is found can be said.
- `labels`: what Sky said of each song heard: Good or Bad (the verdict that stands: var/log/verdicts.jsonl); let be (two minutes of
  it heard or more, or heard to its end, and nothing said: var/log/hearings-YYYY-MM.jsonl); passed over (skipped within its first
  minute and a half, nothing said). A song heard less than that and not judged says nothing yet.
- `patterns`: for each trait's word, how the songs that have it were taken beside all of them (Good one, Bad minus one, let be
  nothing, passed over minus a half), drawn toward nothing by SURE songs, so that one song is a guess and ten are a pattern; none
  from fewer than two verdicts. Across the styles and within each.
- `lean`: how a song not yet heard would be taken by those patterns, and which of them say so. The feeder writes more songs on paper
  than it needs and performs first those the patterns lean to, a third of each batch chosen without them (`choose`, EXPLORE), so that
  what Sky has not heard yet keeps being tried and a guess from three songs cannot close the door on the rest.

Nothing here lets a song into the player or keeps one out (the floor, Good and Bad do that), and nothing here changes how the
composers write: it chooses, among songs written on paper for the zones that need them, which are performed first.
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from . import verdicts as said
from .studio import ONE_VOICE

SURE = 3.0              # songs' worth of "as all the others were taken" every pattern starts from
MIN_VERDICTS = 2        # a pattern is said from two verdicts or more (Good or Bad) among the songs that have it
EXPLORE = 1 / 3         # the share of each batch the feeder chooses without the patterns
HEARD_ENOUGH = 120.0    # seconds heard, nothing said: let be
PASSED_WITHIN = 90.0    # skipped this soon, nothing said: passed over
VALUE = {"good": 1.0, "bad": -1.0, "let be": 0.0, "passed over": -0.5}
STYLES = {"knight": "Knight Rock", "warcraft": "Warcraft", "house": "House"}
CHANNELS = ("lead", "rhythm", "texture", "bass", "drums")

# The traits, in the order a page says them, and what each is called there.
NAMES = {"style": "style", "character": "character", "kind": "kind of place", "role": "written for", "weight": "weight",
         "mode": "mode", "pace": "pace", "metre": "metre", "length": "length", "players": "played by", "lead": "lead",
         "rhythm": "rhythm", "bass": "bass", "bed": "bed", "kit": "kit", "drums beside": "drums beside the kit",
         "tune range": "tune's range", "tune motion": "tune's motion", "tune pace": "tune's notes", "tune height": "tune sits",
         "opening drums": "the opening's drums", "opening": "the opening",
         "summit": "summit", "solo": "solo", "swing": "levels", "chords": "theme's chords", "form": "summits", "writer": "writer"}


def _band(value: float, edges: Iterable[float], words: list[str]) -> str:
    """The word for a number: the first band whose upper edge is above it."""
    for edge, word in zip(edges, words):
        if value < edge:
            return word
    return words[-1]


def _mode(tonic: str) -> str:
    words = str(tonic or "").split()[1:]
    return " ".join(words).lower() or "major"


def _voice(part: dict[str, Any], name: str) -> str:
    played = part.get("instrument") or name
    return ONE_VOICE.get(played, played)


def _most(parts: dict[str, Any], skip: tuple[str, ...] = (" solo", " at the moments")) -> str:
    """The instrument with the most notes among a channel's parts, solos and the moments' extras aside."""
    counted: dict[str, int] = {}
    for name, part in parts.items():
        if not name.endswith(skip):
            voice = _voice(part, name)
            counted[voice] = counted.get(voice, 0) + len(part.get("notes") or [])
    if not any(counted.values()):
        return ""
    return max(sorted(counted), key=counted.__getitem__)


def _span(section: dict[str, Any] | None, beats: float) -> tuple[float, float]:
    return (section["first"] * beats, (section["first"] + section["bars"]) * beats) if section else (0.0, float("inf"))


def _tune(sheet: dict[str, Any], beats: float) -> tuple[str, list[list[float]]]:
    """The part of the lead channel that carries the first theme (the most notes in it, solos aside: studio.lead_of's way), and
    its notes there, the highest of any sounding together."""
    theme = next((section for section in sheet.get("form") or [] if section.get("story") == "theme"), None)
    first, last = _span(theme, beats)
    parts = {name: part for name, part in (sheet.get("parts") or {}).get("lead", {}).items() if not name.endswith(" solo")}
    inside = {name: [note for note in part.get("notes") or [] if first <= note[0] < last] for name, part in parts.items()}
    if not any(inside.values()):
        inside = {name: list(part.get("notes") or []) for name, part in parts.items()}
    if not any(inside.values()):
        return "", []
    best = max(sorted(inside), key=lambda name: len(inside[name]))
    top: dict[float, list[float]] = {}
    for note in inside[best]:
        at = round(note[0] * 8) / 8                      # notes struck together (an eighth of a beat apart at most)
        if at not in top or note[2] > top[at][2]:
            top[at] = note
    return _voice(parts[best], best), [top[at] for at in sorted(top)]


def traits(sheet: dict[str, Any]) -> dict[str, str]:
    """A song's traits from its music sheet (a staged take's sheet.json, or one written on paper: Sheet.to_dict()), each a word or
    two; a trait the sheet cannot say is left out (House has no levels or chords written in its form)."""
    about = sheet.get("about") or {}
    meta = about.get("meta") or {}                       # (House keeps the track's description in its sheet)
    style = str(sheet.get("style") or meta.get("style") or "")
    beats = float(sheet.get("beats") or meta.get("beats") or 4.0)
    tempo = float(sheet.get("tempo") or meta.get("tempo") or 0.0)
    form = sheet.get("form") or []
    parts = sheet.get("parts") or {}
    out: dict[str, str] = {"style": style}
    character = about.get("character") or re.sub(r"\s+[IVX]+$", "", str(sheet.get("title") or "")).strip()
    if character:
        out["character"] = str(character)
    kinds = about.get("kinds") or meta.get("moods") or []
    if kinds:
        out["kind"] = str(kinds[0])
    role = about.get("role") or meta.get("role")
    if role:
        out["role"] = str(role)
    light = about.get("light") if "light" in about else meta.get("light")
    if light is not None:
        out["weight"] = "light" if light else "heavy"
    tonic = about.get("tonic") or meta.get("tonic")
    if tonic:
        out["mode"] = _mode(tonic)
    if tempo:
        out["pace"] = _band(tempo, (80, 100, 120, 140), ["slow (under 80)", "walking (80 to 99)", "striding (100 to 119)",
                                                       "driving (120 to 139)", "racing (140 and over)"])
    out["metre"] = str(about.get("metre") or ("%d/4" % int(beats)))
    bars = max((section["first"] + section["bars"] for section in form), default=0)
    if bars and tempo:
        minutes = bars * beats * 60.0 / tempo / 60.0
        out["length"] = _band(minutes, (6, 8, 10), ["under six minutes", "six to eight minutes", "eight to ten minutes",
                                                     "over ten minutes"])
    players = about.get("sounds") or ""
    if style == "house":
        out["players"] = str(players or "the house act")
    else:
        out["players"] = str(players or ("the house band" if about.get("band") else "the orchestra"))
    lead, tune = _tune(sheet, beats)
    if lead:
        out["lead"] = lead
    for channel, trait in (("rhythm", "rhythm"), ("bass", "bass"), ("texture", "bed"), ("drums", "kit")):
        found = _most(parts.get(channel, {}))
        if found:
            out[trait] = found
    kit = out.get("kit", "")
    beside = {_voice(part, name) for name, part in parts.get("drums", {}).items() if part.get("notes")} - {kit}
    # The drum that marks a song beside its kit, the loudest kind first (all of them strung together, no two songs were alike).
    marks = [("war drums", ("war drum", "taiko")), ("timpani", ("timpani",)), ("frame drums", ("frame drum",))]
    found = next((word for word, names in marks if any(name in voice for voice in beside for name in names)), None)
    out["drums beside"] = found or ("other drums" if beside else "the kit alone")
    if len(tune) >= 4:
        pitches = [note[2] for note in tune]
        steps = [abs(b - a) for a, b in zip(pitches, pitches[1:])]
        theme = next((section for section in form if section.get("story") == "theme"), None)
        theme_bars = theme["bars"] if theme else max(bars, 1)
        out["tune range"] = _band(max(pitches) - min(pitches), (10, 15), ["narrow (under ten semitones)", "about an octave",
                                                                          "wide (fifteen semitones or more)"])
        moves = [step for step in steps if step]
        if len(moves) < len(steps) / 2:
            out["tune motion"] = "repeats its notes"           # (a riff hammered on one note sings in neither steps nor leaps)
        else:
            out["tune motion"] = _band(sum(step <= 2 for step in moves) / len(moves), (0.45, 0.7), ["leaps", "steps and leaps", "sings in steps"])
        out["tune pace"] = _band(len(tune) / max(theme_bars, 1), (3, 6), ["spare (under three a bar)", "flowing (three to six a bar)",
                                                                         "busy (six a bar or more)"])
        middle = sorted(pitches)[len(pitches) // 2]
        out["tune height"] = _band(middle, (55, 72), ["low", "in the middle", "high"])
    # How it opens: a song is turned down in its first minutes or not at all, more often than not (2026-12-11: four of the twelve new
    # Warcraft songs heard were called Bad or skipped within three minutes, and each opened on a drum kit, three with war drums over
    # it; none of the three Warcraft songs called Good had a kit in its opening). The drum that marks the opening, the loudest kind
    # first, and how many voices it has.
    if form:
        first, last = _span(form[0], beats)
        sounding = [(channel, name, part) for channel, voices in parts.items() for name, part in voices.items()
                    if any(first <= note[0] < last for note in part.get("notes") or [])]
        drums = {_voice(part, name) for channel, name, part in sounding if channel == "drums"}
        if any(word in voice for voice in drums for word in ("war drum", "taiko")):
            out["opening drums"] = "war drums"
        elif any("kit" in voice.split() for voice in drums):
            out["opening drums"] = "the kit"
        elif drums:
            out["opening drums"] = "a drum or two (timpani, a great drum)"
        else:
            out["opening drums"] = "no drums"
        voices = sum(channel != "drums" for channel, _, _ in sounding) + (1 if drums else 0)
        out["opening"] = _band(voices, (5, 8), ["sparse (four voices or fewer)", "five to seven voices", "full (eight voices or more)"])
    moment = next((section for section in form if section.get("story") == "moment"), None)
    if moment:
        first, last = _span(moment, beats)
        sounding = [(channel, name) for channel, voices in parts.items() for name, part in voices.items()
                    if any(first <= note[0] < last for note in part.get("notes") or [])]
        voices = sum(channel != "drums" for channel, _ in sounding) + (1 if any(channel == "drums" for channel, _ in sounding) else 0)
        out["summit"] = _band(voices, (9, 15), ["lean (eight voices or fewer)", "full (nine to fourteen voices)",
                                               "massive (fifteen voices or more)"])
    solos = [part for voices in parts.values() for name, part in voices.items() if name.endswith(" solo") and len(part.get("notes") or []) >= 8]
    out["solo"] = "a solo sings" if solos else "no solo"
    levels = [section["level"] for section in form if isinstance(section.get("level"), list) and len(section["level"]) == 2]
    if levels:
        spread = max(high for _, high in levels) - min(low for low, _ in levels)
        out["swing"] = _band(spread, (0.35, 0.6), ["level throughout", "rises and falls", "from a whisper to full"])
    theme = next((section for section in form if section.get("story") == "theme" and section.get("chords")), None)
    if theme:
        count = len(set(theme["chords"]))
        out["chords"] = _band(count, (2, 4, 6), ["one chord", "two or three chords", "four or five chords", "six chords or more"])
    moments = sum(section.get("story") == "moment" for section in form)
    if moments:
        out["form"] = _band(moments, (2, 3), ["one summit", "two summits", "three summits or more"])
    writer = about.get("writer") or {}
    if writer.get("rework"):
        out["writer"] = "an old song reworked"
    elif writer.get("name") == "compose":
        out["writer"] = "%s composer, edition %s" % ("the House" if style == "house" else "the new", writer.get("edition", "?"))
    else:
        out["writer"] = "the old writer"
    return out


def traits_of(folder: Path) -> dict[str, str] | None:
    """A staged take's traits by its music sheet; None for a take that has none (staged before the sheets were kept)."""
    path = Path(folder) / "sheet.json"
    if not path.is_file():
        return None
    return traits(json.loads(path.read_text(encoding="utf-8")))


@dataclass(frozen=True)
class Label:
    """What Sky said of a song: its word (good, bad, let be, passed over), how long it was heard, how often it began."""
    word: str
    seconds: float
    hearings: int

    @property
    def value(self) -> float:
        return VALUE[self.word]


def labels(var: Path) -> dict[str, Label]:
    """What Sky said of each song heard, by track: the verdict that stands, or what the hearings say where none does."""
    verdicts = said.Verdicts(Path(var) / "log" / "verdicts.jsonl")
    good, bad = set(verdicts.tracks("good")), set(verdicts.tracks("bad"))
    seconds: dict[str, float] = defaultdict(float)
    begun: dict[str, int] = defaultdict(int)
    whole: set[str] = set()
    skipped: set[str] = set()
    for path in sorted((Path(var) / "log").glob("hearings-*.jsonl")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                hearing = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError("%s, line %d, is not a hearing: %s" % (path, number, error)) from error
            track = hearing.get("track")
            if not isinstance(track, str) or not track:
                continue
            heard = float(hearing.get("seconds") or 0.0)
            seconds[track] += heard
            begun[track] += 1
            if hearing.get("why") == "ended by itself":
                whole.add(track)
            if hearing.get("why") == "skipped" and heard < PASSED_WITHIN:
                skipped.add(track)
    out: dict[str, Label] = {}
    for track in sorted(set(seconds) | good | bad):
        if track in good:
            word = "good"
        elif track in bad:
            word = "bad"
        elif track in whole or seconds[track] >= HEARD_ENOUGH:
            word = "let be"
        elif track in skipped:
            word = "passed over"
        else:
            continue
        out[track] = Label(word, round(seconds[track], 1), begun[track])
    return out


@dataclass(frozen=True)
class Pattern:
    """How the songs with one trait's word were taken beside all the songs of their scope (every style, or one)."""
    scope: str                  # "" for every style, or the style
    trait: str
    word: str
    good: int
    bad: int
    let_be: int
    passed: int
    effect: float               # above (for) or below (against) how all were taken, drawn toward nothing by SURE songs

    @property
    def songs(self) -> int:
        return self.good + self.bad + self.let_be + self.passed

    @property
    def sure(self) -> str:
        return "fairly sure" if self.songs >= 10 else "a hint" if self.songs >= 5 else "a guess"

    def said(self) -> str:
        """The pattern in words: 'Knight Rock, lead: fiddle: 3 Good, 0 Bad, 2 let be (for, +0.31; a hint)'."""
        where = STYLES.get(self.scope, self.scope) + ", " if self.scope else ""
        counts = "%d Good, %d Bad, %d let be" % (self.good, self.bad, self.let_be) + (", %d passed over" % self.passed if self.passed else "")
        return "%s%s: %s: %s (%s, %+.2f; %s)" % (where, NAMES.get(self.trait, self.trait), self.word, counts,
                                                 "for" if self.effect > 0 else "against", self.effect, self.sure)


def patterns(rows: Iterable[tuple[str, dict[str, str], Label]]) -> list[Pattern]:
    """Every trait's word that two verdicts or more speak to, across the styles and within each, the strongest first."""
    rows = list(rows)
    out: list[Pattern] = []
    for scope in [""] + sorted({found.get("style", "") for _, found, _ in rows}):
        within = [(found, label) for _, found, label in rows if not scope or found.get("style") == scope]
        if not within:
            continue
        mean = sum(label.value for _, label in within) / len(within)
        groups: dict[tuple[str, str], list[Label]] = defaultdict(list)
        for found, label in within:
            for trait, word in found.items():
                groups[(trait, word)].append(label)
        styles: dict[tuple[str, str], set[str]] = defaultdict(set)
        for found, label in within:
            for trait, word in found.items():
                styles[(trait, word)].add(found.get("style", ""))
        for (trait, word), group in groups.items():
            words = [label.word for label in group]
            if words.count("good") + words.count("bad") < MIN_VERDICTS or len(group) == len(within):
                continue                                 # too few verdicts, or every song of the scope has it: nothing to tell
            if not scope and trait != "style" and len(styles[(trait, word)]) == 1:
                continue                                 # one style's alone (an instrument only House has): said within that style
            effect = (sum(label.value for label in group) - len(group) * mean) / (len(group) + SURE)
            out.append(Pattern(scope, trait, word, words.count("good"), words.count("bad"), words.count("let be"),
                               words.count("passed over"), round(effect, 3)))
    return sorted(out, key=lambda pattern: (-abs(pattern.effect), pattern.scope, pattern.trait, pattern.word))


def lean(found: dict[str, str], known: list[Pattern]) -> tuple[float, list[Pattern]]:
    """How a song with these traits would be taken by the patterns (their sum, eased into -1 to 1 so that no two songs the patterns
    both like are told apart by nothing), and the patterns that say so, the strongest first:
    for each of its traits the pattern within its style where there is one, else the one across the styles. (Its style itself is no
    reason: the feeder chooses among songs of one style.)"""
    by = {(pattern.scope, pattern.trait, pattern.word): pattern for pattern in known}
    style = found.get("style", "")
    used = [by.get((style, trait, word)) or by.get(("", trait, word)) for trait, word in found.items() if trait != "style"]
    used = sorted((pattern for pattern in used if pattern is not None), key=lambda pattern: -abs(pattern.effect))
    return round(math.tanh(sum(pattern.effect for pattern in used)), 3), used


def shared(track: str, rows: list[tuple[str, dict[str, str], Label]], known: list[Pattern]) -> list[tuple[str, str, list[str]]]:
    """What a judged song did that sets it apart and that the others Sky said the same of did too, in its style: (trait, word, those
    tracks), the strongest pattern first. "This song did some things right: what are they": for a Good, its traits whose pattern
    leans for (within its style where there is one, else across the styles); for a Bad, against. Not what every song has: a trait
    all the style's songs share is no pattern."""
    mine = next(((found, label) for each, found, label in rows if each == track), None)
    if mine is None or mine[1].word not in ("good", "bad"):
        return []
    found, label = mine
    sign = 1.0 if label.word == "good" else -1.0
    by = {(pattern.scope, pattern.trait, pattern.word): pattern for pattern in known}
    others = [(each, theirs) for each, theirs, them in rows if each != track and them.word == label.word and theirs.get("style") == found.get("style")]
    out = []
    for trait, word in found.items():
        pattern = by.get((found.get("style", ""), trait, word)) or by.get(("", trait, word))
        if trait == "style" or pattern is None or pattern.effect * sign <= 0:
            continue
        alike = [each for each, theirs in others if theirs.get(trait) == word]
        if alike:
            out.append((abs(pattern.effect), trait, word, alike))
    return [(trait, word, alike) for _, trait, word, alike in sorted(out, key=lambda row: (-row[0], row[1]))]


def rows(var: Path) -> list[tuple[str, dict[str, str], Label]]:
    """Every song Sky has said something of that has a music sheet: (track, its traits, the label)."""
    out = []
    for track, label in labels(var).items():
        found = traits_of(Path(var) / "studio" / track)
        if found is not None:
            out.append((track, found, label))
    return out


def choose(leans: dict[str, float], count: int, seed: str) -> tuple[list[str], list[str]]:
    """`count` of the candidates (word -> lean): two thirds the ones the patterns lean to most, a third drawn from the rest by lot
    (EXPLORE), the same lot for the same seed. Returns (chosen for the patterns, chosen to explore), each in the candidates' order."""
    order = list(leans)
    if count >= len(order):
        return order, []
    explore = int(round(count * EXPLORE))
    ranked = sorted(order, key=lambda word: (-leans[word], order.index(word)))
    best = ranked[:count - explore]
    rest = [word for word in order if word not in best]
    drawn = random.Random(seed).sample(rest, explore) if explore else []
    return [word for word in order if word in best], [word for word in order if word in drawn]
