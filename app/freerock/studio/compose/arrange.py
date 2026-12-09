"""A take written whole: its form (each of the family's sections given its part in the story), and in each section the
parts its players play, the rhythm section under them, and how hard each note is played.

The material (`song.Material`) and the cast (`cast.Cast`) come first; this lays them out.

- An OPENING sets the ground: a band's riff alone on one guitar (or the drummer, or the bass, where the character opens
  so), the band joining at its half; an orchestra's pad and figure, and over them in its last four units a phrase of the
  motif that comes to rest on the key's fifth (`material.phrase`). Nothing is quoted and left hanging.
- A THEME's section says its theme whole, as often as it fits (and its second half once more where there is room for
  it). The first time plainly: one singer, the figure (or the riff) played plain under it, the pad soft, the drums light.
  After that enriched: an octave double, the line under it, the figure and the groove fuller. An arrival is enriched from
  its first bar; a valley is one player singing the theme as it is hummed over a drone, and nothing else: the key note
  and its fifth held low through each statement, a third under the tune, never on a reed (`Song.drone`).
- A RISE develops the motif (`material.developed`): in sequence with its answer, then its head said again and again, then
  its head in diminution, climbing to the arrival (where that does not come out, the motif in rising sequence over its
  chords, `material.rising`); the band or the figure in full, the drums going over from the theme's groove to the
  moment's and rolling into what comes; its last beat is a breath.
- The SUMMIT is the tune in full by the full forces, each player in one of five roles: the tune (a singer and its
  doubles, in unison and octaves), the line under it, the harmony (the pad, voiced under the tune), the bass, the drums.
  A band's summit begins with its lead guitar's solo (`solo`): the tune sung, embellished on the pentatonic, then
  developed (the call, a repeated-note answer, the climb, the peak held with vibrato, its held notes bent), the twin
  harmonising it where the band has one; and then the tune again by the band.
- A CLOSE plays the ground once more, softening, and brings a phrase of the motif home to the key note (or to its fifth,
  where the character leaves things open), held over the band's last stroke; then silence.

The rhythm section belongs to the character (`drums`); the bass strikes where the kick does. An orchestra's fights and its
heavy music for walking have the war drums, the frame drums and what marks a moment besides (`battery`, `Song.lay_battery`).
Every voice is given its notes whole: a line too high or too low for its player is moved by whole octaves, as a phrase, or
not played.
"""
from __future__ import annotations

import random
import statistics

from ..orchestra import CHANNELS, DESKS, FIGHTS, INSTRUMENTS, REEDS, Family, Take
from ..score import Note, Voice
from ..theory import Chord, Key
from . import accompany, battery as war, drums as kit, solo as rock
from . import material
from .cast import Cast, Player, reach
from .song import Material, stream

# (Edition 2, 2026-12-09: the war drums and the orchestra's battery in the fights and the heavy walks, the lead guitar's
# solo as a rock guitarist develops a tune, the rises' development of the motif, a heavy band's second riff, and a borrowed
# band's names played by one instrument each through a take.)
EDITION = 2
THEMATIC = ("first", "second", "arrival", "valley", "summit")
# How hard each role plays, over or under what the section's energy says.
ROLE = {"tune": 0.06, "solo": 0.08, "double": -0.04, "twin": -0.04, "counter": -0.1, "pad": -0.16, "figure": -0.08, "riff": 0.0, "bass": -0.02,
        "alone": 0.0, "echo": -0.04, "drone": -0.2}
# Where the valley's drone lies: its key note no lower than A1, its fifth no higher than A3 (the old writer's valley drone,
# held low: test_studio's test_a_valleys_drone_is_held_low_and_not_by_a_reed). And the valley's tune is hummed with its
# lowest note at E3 or over where a player of it has such an octave, else at C3 or over, so that the drone has room under
# it (a tuba had hummed a theme down to A-flat 1, with no room for anything under it).
DRONE = (33, 57)
HUM = (52, 48)


def hard(energy: float) -> float:
    """How hard a note is played for how hard the music goes: pianissimo to fortissimo."""
    return min(max(0.18 + 0.74 * energy, 0.05), 1.0)


class Song:
    """One take of a family, written whole (see the module's account). What `build.write` reads of it: `voices` (by
    channel and name), `solo_key`, `soft_war`. `made`: the take's material where it is given (an old song's own tunes,
    reworked: studio.rework); else the composer writes it (`song.Material`)."""

    def __init__(self, fam: Family, take: int, made: Material | None = None):
        if fam.metre not in material.STRONG:
            raise ValueError("%s is in %s: the composer writes in %s only (2026-11-26: nothing new in 5/4 or 7/8)"
                             % (fam.name, fam.metre, ", ".join(material.STRONG)))
        self.fam, self.take, self.ch = fam, take, fam.character
        ch = self.ch
        self.beats, self.group = fam.beats, fam.group
        self.pulse = 0.5 if any(size % 1 for size in self.group) else 1.0
        self.voices: dict[str, dict[str, Voice]] = {channel: {} for channel in CHANNELS}
        self.roles: dict[tuple[str, str], str] = {}
        self.spans: list = []
        at = 0.0
        for section in fam.sections:
            key = fam.key.lifted(fam.lift) if section.lifted else fam.key
            self.spans.append((section, at, key, [key.chord(figure) for figure in section.chords]))
            at += section.bars * self.beats
        self.total = at
        self.heavy = ch.weight >= 0.8
        self.fight = ch.role in FIGHTS
        self.soloed = False
        self.solos: list[tuple[float, str]] = []         # (where each solo begins, and whether it was developed or only sung)
        self.solo_key: Key | None = None
        self.solo_bars = 0
        beat_s = 60.0 / fam.bpm
        sizes = (1.0, 2.0) if self.pulse == 1.0 else (self.group[-1], self.group[-1] + self.group[-2 if len(self.group) > 1 else -1])
        self.breath = min(next((size for size in sizes if size * beat_s >= 0.45), sizes[-1]), self.beats / 2)
        self.made = made if made is not None else Material(fam, take)
        self.cast = Cast(fam, take, self.made, stream(fam, take, "cast"))
        rng = stream(fam, take, "grooves")
        names = list(ch.grooves)
        rng.shuffle(names)
        brushes = self.cast.kit == "kit swept"
        swap = (lambda name: "swept" if brushes and name == "brushes" else name)  # noqa: E731
        self.grooves = {"first": kit.groove_of(swap(names[0])), "second": kit.groove_of(swap(names[1 % len(names)]))}
        # The war drums and the frame drums of a fight or of heavy music for walking, each on a generator of its own (none
        # for anyone else: their songs are written as they were).
        self.battery = war.battery(ch, self.beats, self.group, stream(fam, take, "war drums"), stream(fam, take, "frame drums"))
        self.stages: list[tuple[float, float, str]] = []    # (where each statement of a theme begins, how long, how it is said)
        self.ending: tuple[float, float] | None = None      # (where the last stroke falls, how hard)
        self.struck: dict[tuple[str, float, int], Note] = {}  # (the battery's strokes by drum, moment and note: `drum`)
        self.soft_war = False
        self.voicing: list[int] = []
        self.homes: dict[tuple[str, str], int] = {}     # (the key note each line was last counted from)
        self.heard: set[str] = set()                    # (the themes said so far)
        self.last_bass = max(self.cast.bass.inst.low, 28) + 7    # (the bass begins low in its range, and each root is near the last)
        self.bass_top = max(self.cast.bass.inst.low, 28) + 14    # (the bass lives in the lowest octave and a bit of its range)
        for index, (section, first, key, chords) in enumerate(self.spans):
            self.write(index, section, first, key, chords)
        self.lay_battery()
        self.breathe_before_arrivals()
        self.swell()
        self.marks()
        Take.breathe(self)
        for parts in self.voices.values():
            for voice in parts.values():
                voice.notes.sort(key=lambda note: (note.start, note.pitch))

    # --- plumbing ------------------------------------------------------------------------------------------------------
    def voice(self, channel: str, player: Player, tag: str = "", role: str = "") -> Voice:
        name = player.played + tag
        have = self.voices[channel]
        if name not in have:
            place = random.Random("pan/%d/%d/%s" % (self.fam.seed, self.take, name))
            early = INSTRUMENTS[player.played].early if player.played in INSTRUMENTS else 0.0
            have[name] = Voice(shift=early, pan=place.uniform(-0.35, 0.35), instrument=player.played)
            gain = self.cast.gain(player.played)
            if gain:
                have[name].settings["gain db"] = gain
            self.roles[(channel, name)] = role or player.role
        return have[name]

    def put(self, voice: Voice, inst, start: float, length: float, pitch: int, loud: float, tied: bool = False) -> None:
        """A note for a voice, which must lie in its player's range (a line is fitted whole before it is put). A bow or a
        breath lets go a little before the next note is due."""
        if not inst.low <= pitch <= inst.high:
            raise ValueError("%s cannot play %d (%d to %d): a line was not fitted to it whole" % (voice.instrument, pitch, inst.low, inst.high))
        if inst.held:
            length = max(length - 0.05 * self.fam.bpm / 60.0 if tied else length * 0.97, 0.11 * self.fam.bpm / 60.0)
        voice.add(start, length, pitch, loud)

    def level(self, section, bar: float) -> float:
        low, high = section.level
        return low + (high - low) * min(max(bar / max(section.bars, 1), 0.0), 1.0)

    def base_in(self, player: Player, key: Key, steps: list[int], base: int, own: bool = True, after: int | None = None,
                floor: int | None = None) -> int | None:
        """The key note (in `key`) a player counts a line from: the one nearest `base` moved with the key, or an octave
        either way, whichever holds the whole line in the player's range (a step in from either end where it can), and
        over `floor` where one is given; of those, where the line follows another on the same voice at once (`after`, the
        pitch it ended on), the one that begins nearest it; else the player's own octave first (`own`), else the one whose
        middle is nearest where the player's tunes sit. None where none holds it."""
        home = key.home(base + (key.tonic - self.fam.key.tonic) % 12 if key.tonic != self.fam.key.tonic else base)
        for margin in (1, 0):
            fits = []
            for move in (0, -12, 12):
                pitches = [key.pitch(step, home + move) for step in steps]
                if pitches and player.inst.low + margin <= min(pitches) and max(pitches) <= player.inst.high - margin \
                        and (floor is None or min(pitches) >= floor):
                    fits.append((move, statistics.median(pitches), pitches[0]))
            if fits:
                if after is not None:
                    return home + min(fits, key=lambda each: (abs(each[2] - after) >= 12, abs(each[0])))[0]
                if own:
                    return home + fits[0][0]
                return home + min(fits, key=lambda each: abs(each[1] - player.inst.home))[0]
        return None

    def sing(self, channel: str, player: Player, notes: list, at: float, key: Key, chords: list[Chord], energy, tag: str = "",
             role: str = "", base: int | None = None, shape: bool = True, own: bool | None = None, floor: int | None = None) -> list[int]:
        """A line of steps for a player from beat `at`, over `chords` (counted from `at`), in `key`: fitted whole to the
        player (`base_in`, over `floor` where one is given), each note as hard as `energy` (a function of the beat) says,
        shaped by its phrase (louder to its high point and falling), the tune's own weights for its accents. Returns its
        pitches (none where it fits no octave of the player's: then it is not played)."""
        if not notes:
            return []
        steps = [note[2] for note in notes]
        own = (base is None or base == player.base) if own is None else own
        have = self.voices[channel].get(player.played + tag)
        just = [note for note in have.notes if at + notes[0][0] - 1.0 < note.start + note.length <= at + notes[0][0] + 1e-6] if have else []
        after = max(just, key=lambda note: note.start).pitch if just else None
        home = self.base_in(player, key, steps, base if base is not None else (player.base or key.home(player.inst.home)), own=own, after=after,
                            floor=floor)
        if home is None:
            return []
        voice = self.voice(channel, player, tag, role)
        mark = (channel, voice.instrument + tag)
        if self.homes.get(mark) not in (None, home) and voice.notes:
            # (A line moved by an octave from where it was moves as a whole phrase, after a breath of a beat.)
            last = max(voice.notes, key=lambda note: note.start)
            if last.start + last.length > at - 1.0:
                last.length = max(min(last.length, at - 1.0 - last.start), 0.25)
        self.homes[mark] = home
        top = max(steps)
        lift = ROLE.get(role or player.role, 0.0)
        out = []
        for index, (start, length, step, weight) in enumerate(notes):
            chord = chords[min(max(int(start / self.beats + 1e-6), 0), len(chords) - 1)]
            pitch = key.pitch(step, home, chord)
            after = notes[index + 1] if index + 1 < len(notes) else None
            tied = after is not None and abs(after[0] - (start + length)) < 1e-6
            phrase = 0.05 * (step - top) / max(top - min(steps), 1) if shape else 0.0
            loud = min(max(hard(energy(at + start)) + lift + phrase + (weight - 0.66) * 0.3, 0.05), 1.0)
            self.put(voice, player.inst, at + start, length, pitch, loud, tied)
            out.append(pitch)
        return out

    # --- the form ------------------------------------------------------------------------------------------------------
    def write(self, index: int, section, first: float, key: Key, chords: list[Chord]) -> None:
        like = section.like
        if like == "open":
            self.opening(section, first, key, chords)
        elif like in THEMATIC:
            self.themed(section, first, key, chords)
        elif like in ("build", "climb"):
            self.rise(section, first, key, chords)
        else:
            self.close(section, first, key, chords)

    def statements(self, bars: int) -> list[tuple[int, bool]]:
        """The statements of a theme a section has room for: the bar each begins at, and whether it is whole or its second
        half."""
        period = self.fam.period
        out, at = [], 0
        while bars - at >= period:
            out.append((at, True))
            at += period
        if bars - at >= period // 2:
            out.append((at, False))
        return out

    def themed(self, section, first: float, key: Key, chords: list[Chord]) -> None:
        """A section in which a theme is said (see the module's account)."""
        ch, fam, beats = self.ch, self.fam, self.beats
        whose = section.whose or "first"
        theme = self.made.theme(whose)
        under = self.made.under[whose]
        like, sings = section.like, section.sings
        groove = self.grooves[whose]
        half = theme.length / 2.0
        valley: list[tuple[int, float, float, list[Chord]]] = []
        for count, (bar0, whole) in enumerate(self.statements(section.bars)):
            at = first + bar0 * beats
            span = theme.length if whole else half
            chords_here = chords[bar0:bar0 + int(span / beats + 1e-6)]
            tune = theme.notes if whole else theme.cut(half, theme.length)
            line = under if whole else [(start - half, length, step, weight) for start, length, step, weight in under if start >= half - 1e-6]
            energy = (lambda beat, section=section, first=first: self.level(section, (beat - first) / beats))  # noqa: E731
            if like == "valley":
                stage = "valley"
            elif like == "summit":
                stage = "summit"
            elif like == "arrival" or sings == "again" or count > 0 or whose in self.heard:
                stage = "rich"
            else:
                stage = "plain"
            self.stages.append((at, span, stage))
            # The lead.
            if sings == "rest":
                pass
            elif sings == "solo" or (like == "summit" and ch.band and self.cast.lead_guitar is not None and count == 0
                                     and len(self.statements(section.bars)) > 1):
                self.solo(theme, tune, at, key, chords_here, energy, whole, whose)
            elif sings == "call":
                self.call(theme, tune, at, key, chords_here, energy, whose, whole)
            elif stage == "valley":
                self.hummed(theme, tune, at, key, chords_here, energy, whose)
            else:
                self.tune(theme, tune, line, at, key, chords_here, energy, whose, stage)
            if stage == "valley":
                valley.append((bar0, at, span, chords_here))       # (its ground once every statement is sung: `valley_ground`)
                continue
            # The ground under it.
            for bar in range(len(chords_here)):
                bar_at = at + bar * beats
                chord = chords_here[bar]
                after = chords[bar0 + bar + 1] if bar0 + bar + 1 < len(chords) else self.next_chord(first, section)
                level = self.level(section, bar0 + bar)
                moment = stage == "summit" or like == "arrival"
                # (In a riff song's verse the riff answers the singer's call in full, in the units the singer leaves it.)
                answering = sings == "call" and int(bar / theme.unit) % 4 in (2, 3)
                hits = self.ground(key, chord, after, bar_at, level, whose, plain=not answering)
                beat_bar = kit.bar_of(groove, moment, bar0 + bar, beats, fam.metre, level, ch.band, self.heavy,
                                      riff_kicks=hits, keep_time=stage != "plain" or ch.band)
                if stage == "plain" and not ch.band:
                    beat_bar.strokes = [stroke for stroke in beat_bar.strokes if stroke.sound in ("boom",) or stroke.loud >= 0.3]
                self.strike(beat_bar, bar_at, key, chord)
                way = "root" if stage == "plain" else self.made.bass_way[whose] if stage == "rich" else "octaves"
                onsets = sorted(set(beat_bar.kicks) | set(hits or [])) or accompany.kicks("two", beats, fam.metre)
                self.bass_line(key, chord, after, bar_at, onsets, level, way)
                self.pad_bar(key, chord, bar_at, level, held=stage != "summit")
                # A fill at a phrase's end (every four bars, every eight where the theme is plain), and at the section's seam.
                seam = bar0 + bar == section.bars - 1
                if seam or (bar0 + bar) % 8 == 7 or ((bar0 + bar) % 4 == 3 and stage != "plain"):
                    self.strike(kit.Bar(strokes=kit.fill(groove, beats, fam.metre, level)), bar_at, key, chord)
            if like in ("arrival", "summit") and count == 0:
                self.crash(at, key, chords_here[0], self.level(section, bar0), big=like == "summit")
        if valley:
            self.valley_ground(section, first, key, chords, valley)

    def valley_ground(self, section, first: float, key: Key, chords: list[Chord], statements) -> None:
        """Under the valley's humming: the drone, held through each statement, where someone can hold it under the tune
        (`drone`); else the chord, never on a reed, and the bass's roots, bar by bar."""
        beats = self.beats
        if self.drone(key, [(at, span, self.level(section, bar0) * 0.8) for bar0, at, span, _ in statements]):
            return
        for bar0, at, span, chords_here in statements:
            for bar, chord in enumerate(chords_here):
                after = chords[bar0 + bar + 1] if bar0 + bar + 1 < len(chords) else self.next_chord(first, section)
                level = self.level(section, bar0 + bar)
                if self.cast.pad is not None and self.cast.pad.played not in REEDS:
                    self.pad_bar(key, chord, at + bar * beats, level * 0.8, held=True, around=span)
                self.bass_line(key, chord, after, at + bar * beats, [0.0], level * 0.7, "root")

    def next_chord(self, first: float, section) -> Chord | None:
        later = [(sec, at, key, chords) for sec, at, key, chords in self.spans if at >= first + section.bars * self.beats - 1e-6]
        return later[0][3][0] if later else None

    # --- the lead ------------------------------------------------------------------------------------------------------
    def tune(self, theme, tune, line, at, key, chords, energy, whose: str, stage: str) -> None:
        """A theme said by its singer; enriched (`stage` "rich" or "summit") with its double and the line under it. A
        double an octave under the singer is left out where the line under the tune sings, which has that room."""
        singer = self.cast.tune[whose]
        self.sing("lead", singer, tune, at, key, chords, energy, role="tune")
        self.heard.add(whose)
        if stage in ("rich", "summit"):
            counter = self.cast.counter[whose]
            sings_under = False
            if counter is not None and line:
                pitches = [key.pitch(step, counter.base) for _, _, step, _ in line]
                if statistics.median(pitches) >= self.bass_top + 4:
                    self.sing("lead", counter, line, at, key, chords, energy, tag=" counter", role="counter", base=counter.base)
                    sings_under = True
            double = self.cast.double[whose]
            if double is not None and not (sings_under and double.base < singer.base):
                self.sing("lead", double, tune, at, key, chords, energy, tag=" double", role="double", base=double.base)
        if stage == "summit":
            # The whole strength of the tune: the strong voices the character has at its moments, each in its own octave of it.
            for name in self.ch.strong:
                extra = self.cast.voice(name, "lead")
                if extra is None or extra.played in (singer.played, getattr(self.cast.double[whose], "played", "")):
                    continue
                steps = [note[2] for note in tune]
                base = self.base_in(extra, key, steps, singer.base)
                if base is not None and (base - singer.base) % 12 == 0:
                    self.sing("lead", extra, tune, at, key, chords, energy, tag=" double", role="double", base=base)

    def hummed(self, theme, tune, at, key, chords, energy, whose: str) -> None:
        """The valley: one player, not the one who stated the theme, sings it as it is hummed (`material.plain`), where
        the drone has room under it (`HUM`): the first of them that can, in an octave of its own, those who could hold the
        drone after the others, and the one who stated it last; else the first of them, where it falls."""
        plain = material.plain(theme)
        if tune is not theme.notes:
            half = theme.length / 2.0
            plain = [(start - half, length, step, weight) for start, length, step, weight in plain if start >= half - 1e-6]
        stated = self.cast.tune[whose]
        other = self.cast.tune["second" if whose == "first" else "first"]
        options = [player for player in (other, self.cast.double[whose], self.cast.counter[whose]) if player is not None and player.played != stated.played]
        holding = {player.played for player in self.cast.drones}
        if whose in self.heard:
            order = [player for player in options if player.played not in holding] + [player for player in options if player.played in holding] + [stated]
            singer = options[0] if options else stated
        else:
            order, singer = [stated], stated        # (where the theme has not been heard yet, as in the slow burn's first part)
        steps = [note[2] for note in plain]
        floor = None
        for least in HUM:
            found = next((player for player in order if self.base_in(player, key, steps, stated.base, own=player is stated, floor=least) is not None), None)
            if found is not None:
                singer, floor = found, least
                break
        self.sing("lead", singer, plain, at, key, chords, lambda beat: energy(beat) * 0.85, role="tune", base=stated.base, own=singer is stated,
                  floor=floor)
        self.heard.add(whose)

    def solo(self, theme, tune, at, key, chords, energy, whole: bool, whose: str = "first") -> None:
        """A band's solo (`solo`): its lead guitar sings the tune, embellished on the pentatonic, then develops it (the
        call, a repeated-note answer, the climb, the peak held with vibrato), its held notes bent as the sheet's "bend"
        marks where the guitar is an electric one; the twin, where the band has a second singer of the tune, harmonises it
        in thirds or sixths from the same notes. Where no such solo comes out over these chords, the tune embellished as a
        singer would, its second half an octave up where the guitar reaches it."""
        guitar = self.cast.lead_guitar or self.cast.tune["first"]
        rng = stream(self.fam, self.take, "solo %g" % at)
        player = Player("solo", guitar.written, guitar.played, guitar.inst, None)
        base = self.base_in(player, key, [note[2] for note in tune], self.cast.tune["first"].base)
        louder = (lambda beat: min(energy(beat) + 0.05, 1.0))  # noqa: E731
        if base is not None:
            made = rock.write(rng, theme, tune, whole, chords, key, base, self.beats, self.fam.metre, self.fam.bpm,
                              player.inst.low + 1, player.inst.high - 2)
            if made.vibrato is not None and not rock.faults(made.notes, chords, key, self.beats, self.fam.metre):
                self.play("lead", player, made.notes, at, louder, tag=" solo", role="solo")
                if player.inst.wired:
                    self.voices["lead"][player.played + " solo"].mark(
                        "bend", rock.marks(made, at, {round(start, 4): length for start, length, _, _ in made.notes}, self.fam.bpm))
                double = self.cast.double.get(whose)
                if double is not None and double.played != guitar.played:
                    twin = rock.twin(made, chords, key, self.beats, self.fam.metre, double.inst.low + 1, double.inst.high - 1)
                    if twin:
                        self.play("lead", Player("twin", double.written, double.played, double.inst), twin, at, louder, tag=" twin",
                                  role="twin")
                self.soloed = True
                self.solo_key = key
                self.solos.append((at, "developed"))
                return
        sung = material.embellished(rng, tune, chords, self.beats, self.made.scale, self.fam.metre)
        base = self.base_in(player, key, [note[2] for note in sung], self.cast.tune["first"].base)
        if base is None:
            return
        self.solos.append((at, "sung"))
        half = theme.length / 2.0
        first_half = [note for note in sung if note[0] < half - 1e-6] if whole else sung
        self.sing("lead", player, first_half, at, key, chords, louder, tag=" solo", role="solo", base=base)
        if whole:
            # ...then climbing: the second half (after the half close's breath) an octave up, whole, where it reaches.
            second = [note for note in sung if note[0] >= half - 1e-6]
            up = [key.pitch(note[2], base + 12) for note in second]
            lift = 12 if up and max(up) <= player.inst.high - 1 else 0
            self.sing("lead", player, second, at, key, chords, louder, tag=" solo", role="solo", base=base + lift)
        self.soloed = True
        self.solo_key = key

    def play(self, channel: str, player: Player, notes: list, at: float, energy, tag: str = "", role: str = "") -> None:
        """A line already in pitches (a solo, its twin) for a player from beat `at`: each note as hard as `energy` (a function
        of the beat) says, shaped by its phrase (louder to its high point), the line's own weights for its accents."""
        if not notes:
            return
        voice = self.voice(channel, player, tag, role)
        top, bottom = max(note[2] for note in notes), min(note[2] for note in notes)
        lift = ROLE.get(role or player.role, 0.0)
        ordered = sorted(notes)
        for index, (start, length, pitch, weight) in enumerate(ordered):
            after = ordered[index + 1] if index + 1 < len(ordered) else None
            tied = after is not None and abs(after[0] - (start + length)) < 1e-6
            phrase = 0.05 * (pitch - top) / max(top - bottom, 1)
            loud = min(max(hard(energy(at + start)) + lift + phrase + (weight - 0.66) * 0.3, 0.05), 1.0)
            self.put(voice, player.inst, at + start, length, pitch, loud, tied)

    def call(self, theme, tune, at, key, chords, energy, whose: str, whole: bool) -> None:
        """A riff song's verse: the singer calls a phrase of the theme (its motif and answer; its return and high point),
        and leaves the next two units to the riff."""
        unit = theme.unit * self.beats
        keep = [(0.0, 2 * unit), (4 * unit, 6 * unit)] if whole else [(0.0, 2 * unit)]
        notes = [note for note in tune if any(first - 1e-6 <= note[0] < last - 1e-6 for first, last in keep)]
        self.sing("lead", self.cast.tune[whose], notes, at, key, chords, energy, role="tune")
        self.heard.add(whose)

    # --- the ground: the figure or the riff, the pad, the bass, the drums --------------------------------------------------
    def phrase_of(self, at: float) -> tuple[float, float]:
        """The phrase a beat is in, for the accompaniment's register: four units of the section it is in, counted from the
        section's first bar (half a theme's statement)."""
        length = 4 * self.made.first.unit * self.beats
        for section, first, _, _ in self.spans:
            end = first + section.bars * self.beats
            if first - 1e-6 <= at < end - 1e-6:
                start = first + int((at - first) / length + 1e-6) * length
                return start, min(start + length, end)
        return at, at + self.beats

    def tune_span(self, at: float, around: float | None = None, lowest: bool = False) -> tuple[int, int] | None:
        """Where the tune lies about a bar (a unit either side of it; `around` below nought: the phrase it is in): the
        lowest note of its highest voice (the singer, or the double an octave over it), or with `lowest` the lowest note
        of any of its lines and of the line under it; and the highest note any of its voices has there. None where nobody
        sings."""
        if around is None:
            first, last = at - self.made.first.unit * self.beats, at + (1 + self.made.first.unit) * self.beats
        elif around < 0:
            first, last = self.phrase_of(at)
        else:
            first, last = at - around, at + self.beats + around
        voices, under = [], []
        for (channel, name), role in self.roles.items():
            if channel != "lead" or role not in ("tune", "solo", "echo", "double", "twin", "counter"):
                continue
            pitches = [note.pitch for note in self.voices[channel][name].notes if note.start < last and note.start + note.length > first]
            if pitches:
                (under if role == "counter" else voices).append(pitches)
        if not voices:
            return None
        highest = max(voices, key=statistics.median)
        bottom = min(min(each) for each in voices + under) if lowest else min(highest)
        return bottom, max(max(each) for each in voices)

    def window(self, inst, at: float, width: int, floor: int = 45, ceiling: int = 79, around: float | None = None,
               lowest: bool = False) -> tuple[int, int] | None:
        """Where an accompanying part lies in a bar: between the bass and the tune where there is `width` semitones of room
        there (its top a third under the tune's lowest note), else over the tune, a third clear of its highest; within the
        player's range. None where neither has room."""
        span = self.tune_span(at, around if around is not None else -1.0, lowest)
        bass_top = self.bass_top + 3
        if span is None:
            low, high = max(inst.low, floor, bass_top), min(inst.high, ceiling)
            return (low, high) if high - low >= width else None
        under = (max(inst.low, bass_top, floor), min(inst.high, span[0] - 3))
        if under[1] - under[0] >= width:
            return under
        over = (max(inst.low, span[1] + 3), min(inst.high, span[1] + 3 + 2 * width, 81))
        if self.doubled(at) or self.soloing(at) or over[1] - over[0] < width:
            return None                                    # (over a doubled tune, or high over a high one, a part would only shrill)
        return over

    def soloing(self, at: float) -> bool:
        """Whether a solo sounds in the phrase about a bar."""
        first, last = self.phrase_of(at)
        return any(role == "solo" and any(note.start < last and note.start + note.length > first for note in self.voices[channel][name].notes)
                   for (channel, name), role in self.roles.items())

    def doubled(self, at: float) -> bool:
        """Whether a double sounds with the tune about a bar."""
        first, last = self.phrase_of(at)
        return any(role == "double" and any(note.start < last and note.start + note.length > first for note in self.voices[channel][name].notes)
                   for (channel, name), role in self.roles.items())

    def ground(self, key: Key, chord: Chord, after: Chord | None, at: float, level: float, whose: str, plain: bool) -> list[float] | None:
        """One bar of the accompaniment's own identity: the band's riff (plain under a theme), or the figure (thinned
        under a theme where its notes are quick), where the tune leaves it room (`window`). Returns where the riff's
        strokes fall (the kick and the bass strike with them), or None where there is no riff."""
        if self.made.riff is not None and self.cast.riff is not None:
            return self.riff_bar(key, chord, after, at, level, plain, self.cast.riff, " riff", whose)
        player = self.cast.figure
        if player is None:
            return None
        fig = self.made.figure[whose]
        notes = accompany.figure_bar(fig, chord, thin=plain and fig.kind in ("arp", "hammer", "gallop", "pattern") and self.fam.bpm >= 100)
        if not notes:
            return None
        room = self.window(player.inst, at, 7, lowest=True)
        if room is None:
            return None
        # The figure's key note: its lowest note at the bottom of the room, the figure kept whole where it fits, and its
        # top notes brought down an octave where it does not (a figure is a broken chord: any octave of the chord's notes).
        lowest = min(step for _, _, step in notes)
        home = key.home(room[0])
        while key.pitch(lowest, home) < room[0]:
            home += 12
        voice = self.voice("rhythm", player, " figure", "figure")
        loud = min(max(hard(level) + ROLE["figure"], 0.05), 1.0)
        for start, length, step in notes:
            pitch = key.pitch(step, home, chord)
            while pitch > room[1] and pitch - 12 >= room[0]:
                pitch -= 12
            if room[0] <= pitch <= room[1]:
                self.put(voice, player.inst, at + start, length, pitch, loud)
        return None

    def riff_bar(self, key: Key, chord: Chord, after: Chord | None, at: float, level: float, plain: bool, player: Player, tag: str,
                 whose: str = "first") -> list[float]:
        """One bar of the riff on a guitar (the second theme's own under the second theme): its power chords on the bar's
        root (a push on the next bar's), its lick running into the next root; plain under a theme. Returns where its
        strokes fall."""
        riff = self.made.riffs.get(whose) or self.made.riff
        index = int(round(at / self.beats))
        strokes = list(riff.bar(index))
        if plain:
            strokes = accompany.plain(strokes, self.beats)
        lift = riff.lift if max(self.power_chord(key, chord, player, riff.lift)) <= player.inst.high else 0
        guitar = key.home(player.inst.low + 5)
        while guitar < player.inst.low:
            guitar += 12
        guitar += lift
        voice = self.voice("rhythm", player, tag, "riff" if tag == " riff" else "alone")
        loud = min(max(hard(level) + ROLE["riff"], 0.05), 1.0)
        before = None
        out = []
        for start, length, kind, value in strokes:
            if kind == "lick":
                before = accompany.lick_note(key, after or chord, value, before)
                pitch = guitar + before - 12
                while pitch > player.inst.high:
                    pitch -= 12
                sung = self.sounding_tune(at + start, length)
                if not sung or pitch <= min(sung) - 3:
                    self.put(voice, player.inst, at + start, length, pitch, loud * 0.92)
                continue
            target = (after or chord) if kind == "push" else chord
            sung = self.sounding_tune(at + start, length)
            chord_notes = self.power_chord(key, target, player, lift)
            for pitch in chord_notes:
                if pitch != chord_notes[0] and sung and pitch > min(sung) - 3:
                    continue                                   # (the riff leaves the tune its room: nothing of it over the tune)
                self.put(voice, player.inst, at + start, length, pitch, loud * (0.85 if kind == "stab" else 1.0))
            out.append(start)
        return out

    def sounding_tune(self, at: float, length: float) -> list[int]:
        """The pitches the tune's voices (its singer, its doubles, a solo) sound at any time from `at` for `length` beats."""
        out = []
        for (channel, name), role in self.roles.items():
            if channel == "lead" and role in ("tune", "solo", "echo", "double", "twin"):
                out += [note.pitch for note in self.voices[channel][name].notes if note.start < at + length and note.start + note.length > at]
        return out

    @staticmethod
    def power_chord(key: Key, chord: Chord, player: Player, lift: int = 0) -> list[int]:
        """A power chord's pitches on a guitar: its root in the guitar's lowest octave (`lift` over it: an octave up the
        neck), its fifth and octave over it as far as the instrument reaches; on an instrument of one voice (a saxophone)
        its root alone."""
        semis = accompany.power(key, chord)
        root_class = (key.tonic + semis[0]) % 12
        root = next(pitch for pitch in range(player.inst.low + lift, player.inst.low + lift + 12) if pitch % 12 == root_class)
        if "sax" in player.played:
            return [root]
        return [pitch for pitch in (root + semi - semis[0] for semi in semis) if pitch <= player.inst.high]

    def pad_bar(self, key: Key, chord: Chord, at: float, level: float, held: bool = True, around: float | None = None) -> None:
        """One bar of the harmony: the chord in three voices (four where it is loud) where the tune leaves it room
        (`window`: under the tune, its top a third under the tune's lowest note, or over it, a third clear), each voice
        moving to the nearest note of the next chord; on the strings, each section its own line (DESKS)."""
        player = self.cast.pad
        if player is None:
            return
        if player.inst.home < 48:
            room = (player.inst.low, min(player.inst.high, player.inst.low + 19))    # (a low pad is a drone under everything)
        else:
            room = self.window(player.inst, at, 7, around=around)
        if room is None:
            return
        pitches = sorted({pitch for step in chord.steps for pitch in range(room[0], room[1] + 1) if pitch % 12 == key.pitch(step % 7, 60, chord) % 12})
        count = min(3 if level < 0.55 else 4, len(pitches))
        if count < 3:
            return
        candidates = []
        for start in range(len(pitches)):
            picked = pitches[start:start + count]
            if len(picked) == count and len({pitch % 12 for pitch in picked}) >= min(3, len(chord.steps)) and picked[-1] - picked[0] <= 19:
                candidates.append(picked)
        if not candidates:
            return
        before = self.voicing
        chosen = min(candidates, key=lambda each: sum(abs(a - b) for a, b in zip(each, before)) if len(before) == len(each)
                     else abs(each[-1] - room[1] + 2))
        self.voicing = chosen
        loud = min(max(hard(level) + ROLE["pad"], 0.05), 1.0)
        way = self.cast.pad_way
        if way == "drone":
            chosen = [chosen[0], chosen[0] + 7] if chosen[0] + 7 <= room[1] and (chosen[0] + 7) % 12 in {pitch % 12 for pitch in pitches} else chosen[:2]
        for rank, pitch in enumerate(chosen):
            name, desk = self.desk(player.played, pitch, rank, len(chosen))
            desk_player = Player("pad", player.written, name, reach(name, player.written)) if name != player.played else player
            if not desk_player.inst.low <= pitch <= desk_player.inst.high:
                continue
            voice = self.voice("texture", desk_player, desk + " pad", "pad")
            if way == "arp" and not held:
                step = self.beats / len(chosen)
                self.put(voice, desk_player.inst, at + rank * step, self.beats - rank * step, pitch, loud)
            else:
                self.put(voice, desk_player.inst, at, self.beats, pitch, loud, tied=True)

    def drone(self, key: Key, statements: list[tuple[float, float, float]]) -> bool:
        """The valley's harmony: the key note and its fifth held through each statement of the theme (its beginning, its
        length in beats and its level), low (`DRONE`) and a third under the lowest note sung over it, by the first of the
        cast's holders (`Cast.drones`) that is not singing there and reaches it; the key note alone where its fifth has
        no room. On the strings each note goes to the section whose register it lies in (`desk`). False where nobody can
        hold it."""
        sung = [(self.voices[channel][name].instrument, note.pitch) for (channel, name), role in self.roles.items()
                if channel == "lead" and role in ("tune", "solo", "echo", "double", "twin", "counter")
                for note in self.voices[channel][name].notes
                if any(note.start < at + length - 1e-6 and note.start + note.length > at + 1e-6 for at, length, _ in statements)]
        ceiling = min([DRONE[1]] + [pitch - 3 for _, pitch in sung])
        singing = {instrument for instrument, _ in sung}
        roots = [pitch for pitch in range(ceiling, DRONE[0] - 1, -1) if pitch % 12 == key.tonic % 12]
        ways = [[root, root + key.scale[4]] for root in roots if root + key.scale[4] <= ceiling] + [[root] for root in roots]
        for player in self.cast.drones:
            for pitches in ways:
                held = []
                for pitch in pitches:
                    name, desk = self.desk(player.played, pitch, 0, 1)
                    holder = Player("drone", player.written, name, reach(name, player.written)) if name != player.played else player
                    if name in singing or player.played in singing or not holder.inst.low <= pitch <= holder.inst.high:
                        break
                    held.append((holder, desk, pitch))
                else:
                    for at, length, level in statements:
                        loud = min(max(hard(level) + ROLE["drone"], 0.05), 1.0)
                        for holder, desk, pitch in held:
                            self.put(self.voice("texture", holder, desk + " drone", "drone"), holder.inst, at, length, pitch, loud, tied=True)
                    return True
        return False

    @staticmethod
    def desk(played: str, pitch: int, rank: int, count: int) -> tuple[str, str]:
        """Who plays one note of the strings' chord: the section whose register it lies in (the celli to G3, the violas to
        G4, the violins over that; the second violins under the firsts), as DESKS names them; anyone else plays it all."""
        if played not in DESKS:
            return played, ""
        names = {section: tag for each in DESKS[played].values() for section, tag in each}
        cello = next(name for name in names if name.startswith("celli"))
        violin = next(name for name in names if name.startswith("violins"))
        if pitch <= 55:
            return cello, ""
        if pitch <= 67:
            return "violas", ""
        return violin, (" seconds" if rank < count - 1 else "")

    def bass_line(self, key: Key, chord: Chord, after: Chord | None, at: float, onsets: list[float], level: float, way: str) -> None:
        """One bar of the bass, written with the kick: the root on the bar, the other strokes where the kick strikes; each
        root in the octave nearest the bass's last note, low in the bass's range and an octave and more under the tune."""
        player = self.cast.bass
        inst = player.inst
        span = self.tune_span(at)
        floor = max(inst.low, 28)                       # (no lower than a bass guitar's open E: under it a line is a rumble)
        top = min(floor + 12, span[0] - 12) if span else floor + 12
        top = max(top, floor + 11)
        root_class = key.pitch(chord.root % 7, 60, chord) % 12
        roots = [pitch for pitch in range(floor, top + 1) if pitch % 12 == root_class]
        root = min(roots, key=lambda pitch: abs(pitch - self.last_bass))
        base = root - key.scale[chord.root % 7] - chord.bend(chord.root % 7)
        notes = accompany.bass_bar(chord, after, onsets, self.beats, way)
        voice = self.voice("bass", player, "", "bass")
        loud = min(max(hard(level) + ROLE["bass"], 0.05), 1.0)
        played = []
        for start, length, step in notes:
            pitch = base + 12 * (step // 7) + key.scale[step % 7] + (chord.bend(step % 7) if step % 7 in material.tones(chord) else 0)
            if pitch > top + 7 and pitch - 12 >= inst.low:
                pitch -= 12                                # (an octave or a fifth over a high root goes under it instead)
            while pitch > inst.high:
                pitch -= 12
            while pitch < inst.low:
                pitch += 12
            self.put(voice, inst, at + start, length, pitch, loud * (1.0 if start == 0 else 0.9))
            played.append(pitch)
        self.last_bass = root

    def strike(self, bar: kit.Bar, at: float, key: Key, chord: Chord) -> None:
        """The drums of a bar: the kit's strokes on the kit, a drum of its own on its own note. Where the war drums play
        (`crowded`), the orchestra's own low drums leave the low end to them and the kettledrums only mark the bar."""
        crowded = self.crowded(at)
        for stroke in bar.strokes:
            loud = stroke.loud
            if crowded and stroke.sound in war.LOW:
                continue
            if crowded and stroke.sound == "timpani":
                pitch = self.under_tune(kit.pitch_of("timpani", key, chord), at)
                if stroke.at <= 1e-6 and pitch is not None:
                    self.drum("timpani", at, 0.5, pitch, loud * 0.8)
                continue
            note = kit.kit_note(self.cast.kit, stroke.sound)
            if note is not None:
                voice = self.voices["drums"].setdefault("kit", Voice(drums=True, instrument=self.cast.kit))
                self.roles[("drums", "kit")] = "drums"
                voice.add(at + stroke.at, 0.25, note, loud)
            elif stroke.sound in INSTRUMENTS and (stroke.sound in self.ch.drums or stroke.sound in ("timpani", "great drum", "taiko", "church bell")):
                player = Player("drums", stroke.sound, stroke.sound, INSTRUMENTS[stroke.sound])
                voice = self.voice("drums", player, "", "drums")
                voice.add(at + stroke.at, 0.5, kit.pitch_of(stroke.sound, key, chord), loud)

    def under_tune(self, pitch: int, at: float) -> int | None:
        """A kettledrum's note where the war drums play, kept under the tune: a third or more under the lowest note of the
        tune's highest line in the bar a beat is in, an octave down where the drums reach it, else None (not struck)."""
        span = self.tune_span(at - (at % self.beats), around=0.0)
        if span is None or pitch <= span[0] - 3:
            return pitch
        lower = pitch - 12
        return lower if lower >= INSTRUMENTS["timpani"].low and lower <= span[0] - 3 else None

    def crowded(self, at: float) -> bool:
        """Whether the war drums play in the bar a beat is in (`battery.war_way`)."""
        if self.battery is None:
            return False
        for section, first, _, _ in self.spans:
            if first - 1e-6 <= at < first + section.bars * self.beats - 1e-6:
                return war.war_way(self.battery.fight, section.like, int((at - first) / self.beats + 1e-6) / section.bars)[0] is not None
        return False

    def drum(self, name: str, at: float, length: float, pitch: int, loud: float) -> None:
        """A stroke of one of the battery's drums (or a kettledrum), on a voice of its own; where that drum is already struck
        on that note at that moment, the harder of the two stands (a stroke is never written twice)."""
        voice = self.voice("drums", Player("drums", name, name, INSTRUMENTS[name]), "", "drums")
        loud = min(max(loud, 0.05), 1.0)
        mark = (name, round(at, 6), pitch)
        had = self.struck.get(mark)
        if had is not None:
            had.loud = max(had.loud, loud)
            return
        voice.add(at, length, pitch, loud)
        self.struck[mark] = voice.notes[-1]

    def stage_at(self, at: float) -> str:
        """How the theme is said in the statement a beat is in ("plain", "rich", "valley", "summit"; "" outside a theme)."""
        return next((stage for first, span, stage in self.stages if first - 1e-6 <= at < first + span - 1e-6), "")

    def lay_battery(self) -> None:
        """The war drums, the frame drums and what marks a moment, laid with the form (`battery`): each bar's way by its part,
        how far through it the bar is and how its theme is said; the last bar of each phrase a run down the drums into the
        next downbeat where the drums go on into it; a rise's last bar (two before a summit, or where bars are short) a roll
        through the breath into the arrival."""
        bat = self.battery
        if bat is None:
            return
        beats, fam, weight = self.beats, self.fam, self.ch.weight
        bar_s = beats * 60.0 / fam.bpm
        phrase = 4 * self.made.first.unit
        for index, (section, first, key, chords) in enumerate(self.spans):
            part, bars = section.like, section.bars
            later = self.spans[index + 1][0] if index + 1 < len(self.spans) else None
            onward = later is not None and war.war_way(bat.fight, later.like, 0.0)[0] is not None
            rolled = min(2 if part == "climb" or bar_s < 2.0 else 1, bars) if part in ("build", "climb") else 0
            # (A rise's and an opening's phrases are counted back from where they lead; a theme's from its statements.)
            backward = part in ("open", "build", "climb")
            for bar in range(bars):
                at, along, level = first + bar * beats, bar / bars, self.level(section, bar)
                stage = self.stage_at(at)
                way, strength = war.frames_way(bat, part, along, bar, stage)
                if way and bar < bars - rolled:
                    for on, drum, loud in bat.frames[bar % len(bat.frames)]:
                        if way == "all" or drum >= 50:
                            self.drum(war.FRAMES, at + on, 0.25, drum, loud * strength * (0.6 + 0.5 * level))
                if bar >= bars - rolled:
                    for on, drum, loud in war.roll(beats, fam.bpm, rolled, bar - (bars - rolled), weight):
                        self.drum(war.WAR, at + on, war.quick(fam.bpm), drum, loud)
                    continue
                way, strength = war.war_way(bat.fight, part, along, stage)
                if way is None:
                    continue
                counted = bars - 1 - bar if backward else bar + 1
                ends = counted % phrase == 0 and (bar + 1 < bars or onward)
                for on, drum, loud in war.war_bar(bat, way, bar, beats, ends, part == "summit" or bar % 2 == 0):
                    self.drum(war.WAR, at + on, 0.25, drum, loud * strength * (0.62 + 0.45 * level))
            if part in ("arrival", "summit"):
                self.moment(index, section, first, key, chords)
        if self.ending is not None:
            # The deep stroke under the last stroke of the close.
            at, strength = self.ending
            self.drum("boom", at, 1.0, 36, strength)

    def moment(self, index: int, section, first: float, key: Key, chords: list[Chord]) -> None:
        """What marks an arrival or the summit (`battery`): a cymbal swelling into its first beat (longer and louder before the
        summit); the deep stroke on that beat and again, less hard, each time the theme comes round in it, with the
        kettledrums where the character has them; at the summit of the heaviest the gong (the tam-tam in grim music, which
        strikes a boss's arrival too), and in the very heaviest a second where the theme comes round for the last time."""
        bat, beats, weight = self.battery, self.beats, self.ch.weight
        summit = section.like == "summit"
        before = self.spans[index - 1][0].bars * beats if index else 0.0
        if before:
            seconds = 4.0 + 3.0 * weight if summit else 2.5 + 2.0 * weight
            length = min(min(max(seconds, 2.0), 8.0) * self.fam.bpm / 60.0, before)
            self.drum("swell", first - length, length, 49, 0.65 + 0.35 * weight if summit else 0.5 + 0.3 * weight)
        period = self.fam.period
        rounds = [bar for bar in range(0, section.bars, period) if section.bars - bar >= period] or [0]
        for bar in rounds:
            self.drum("boom", first + bar * beats, 1.0, 36, (1.0 if summit else 0.85) if bar == 0 else (0.75 if summit else 0.65))
        pitch = self.under_tune(kit.pitch_of("timpani", key, chords[0]), first) if "timpani" in self.ch.drums else None
        if pitch is not None:
            self.drum("timpani", first, 0.5, pitch, 0.9 if summit else 0.75)
        if bat.gong == "tam-tam" and (summit or self.ch.role == "boss"):
            self.drum("tam-tam", first, 4.0, 52, 0.85 if summit else 0.7)
        elif bat.gong == "gong" and summit:
            self.drum("gong", first, 2.0, 48, 0.85)
            if bat.second_gong and len(rounds) > 1:
                self.drum("gong", first + rounds[-1] * beats, 2.0, 48, 0.7)

    def crash(self, at: float, key: Key, chord: Chord, level: float, big: bool) -> None:
        groove = self.grooves["first"]
        hit = groove.get("hit") or "crash"
        self.strike(kit.Bar(strokes=[kit.Stroke(hit, 0.0, min(0.55 + 0.35 * level + (0.1 if big else 0.0), 1.0))]), at, key, chord)

    # --- the opening, the rises and the close ----------------------------------------------------------------------------
    def opening(self, section, first: float, key: Key, chords: list[Chord]) -> None:
        ch, fam, beats = self.ch, self.fam, self.beats
        bars = section.bars
        half = bars // 2
        groove = self.grooves["first"]
        theme = self.made.first
        band_riff = self.made.riff is not None and self.cast.riff is not None
        # A phrase of the motif over the opening's last four units, coming to rest on the key's fifth: the theme heard
        # before it is sung, whole, not quoted and left hanging.
        units = theme.unit * beats
        if not band_riff and bars * beats >= 4 * units + beats:
            start_bar = bars - int(4 * units / beats + 1e-6)
            span = chords[start_bar:]
            rng = stream(fam, self.take, "pre-echo")
            made = material.phrase(rng, theme, span, self.made.scale, fam.metre, theme.start, lambda step: step % 7 == 4)
            if made:
                player = self.cast.tune["second"] if self.cast.tune["second"].played != self.cast.tune["first"].played else self.cast.tune["first"]
                at = first + start_bar * beats
                self.sing("lead", player, made, at, key, span, lambda beat: self.level(section, (beat - first) / beats) * 0.9,
                          role="echo", base=self.cast.tune["first"].base)
        for bar, chord in enumerate(chords):
            at = first + bar * beats
            after = chords[bar + 1] if bar + 1 < bars else self.next_chord(first, section)
            level = self.level(section, bar)
            joined = bar >= half or self.fight
            if band_riff:
                if ch.opening == "drums" and not joined:
                    self.strike(kit.bar_of(groove, False, bar, beats, fam.metre, max(level, 0.5), True, self.heavy), at, key, chord)
                    continue
                if ch.opening == "bass" and not joined:
                    hits = [start for start, _, kind, _ in self.made.riff.bar(bar) if kind != "lick"]
                    self.bass_line(key, chord, after, at, hits, max(level, 0.45), "root")
                    continue
                if not joined:
                    self.riff_bar(key, chord, after, at, level, False, self.cast.single or self.cast.riff, " alone")
                    continue
                hits = self.riff_bar(key, chord, after, at, level, False, self.cast.riff, " riff")
                beat_bar = kit.bar_of(groove, False, bar, beats, fam.metre, level, True, self.heavy, riff_kicks=hits)
                self.strike(beat_bar, at, key, chord)
                self.bass_line(key, chord, after, at, sorted(set(hits) | set(beat_bar.kicks)), level, "root")
                if bar == half:
                    self.crash(at, key, chord, level, big=False)
            else:
                self.pad_bar(key, chord, at, level, held=True)
                if bar >= 1 or bars <= 4:
                    self.ground(key, chord, after, at, level, "first", plain=bar < half)
                if joined:
                    kicks = [0.0]
                    if bar >= bars - 2 and groove["theme"]:
                        beat_bar = kit.bar_of(groove, False, bar, beats, fam.metre, level * 0.8, ch.band, self.heavy, keep_time=ch.band)
                        self.strike(beat_bar, at, key, chord)
                        kicks = sorted(set(kicks) | set(beat_bar.kicks))
                    self.bass_line(key, chord, after, at, kicks, level, "root")
            if bar == bars - 1:
                self.strike(kit.Bar(strokes=kit.fill(groove, beats, fam.metre, level)), at, key, chord)

    def rise(self, section, first: float, key: Key, chords: list[Chord]) -> None:
        ch, fam, beats = self.ch, self.fam, self.beats
        bars = section.bars
        theme = self.made.first
        groove = self.grooves["second" if section.like == "climb" else "first"]
        singer = self.cast.tune["first"]
        rng = stream(fam, self.take, "rise %s" % section.part)
        steps = [note[2] for note in theme.notes]
        home = self.base_in(singer, key, steps, singer.base) or singer.base
        reach_top = max((step for step in range(max(steps), max(steps) + 8) if key.pitch(step, home) <= singer.inst.high - 1), default=max(steps))
        reach_low = min((step for step in range(min(steps) - 7, min(steps) + 1) if key.pitch(step, home) >= singer.inst.low + 1), default=min(steps))
        # (The motif developed: in sequence with its answer, then its head, then its head in diminution, climbing to the
        # arrival; where that does not come out over these chords, the motif in rising sequence over each chord, as before.)
        made = material.developed(theme, chords, self.made.scale, fam.metre, fam.bpm, theme.start, reach_low, reach_top,
                                  stream(fam, self.take, "development %s" % section.part)) \
            or material.rising(rng, theme, chords, self.made.scale, fam.metre, theme.start, reach_top)
        if made:
            self.sing("lead", singer, made, first, key, chords, lambda beat: self.level(section, (beat - first) / beats), role="tune",
                      base=singer.base)
        band_riff = self.made.riff is not None and self.cast.riff is not None
        length = min((2 if self.heavy else 1) * (2 if section.like == "climb" else 1), bars)
        for bar, chord in enumerate(chords):
            at = first + bar * beats
            after = chords[bar + 1] if bar + 1 < bars else self.next_chord(first, section)
            level = self.level(section, bar)
            along = bar / bars
            moment = along >= 0.5
            hits = self.riff_bar(key, chord, after, at, level, False, self.cast.riff, " riff") if band_riff else None
            beat_bar = kit.bar_of(groove, moment, bar, beats, fam.metre, level, ch.band, self.heavy, riff_kicks=hits)
            if bar >= bars - length and groove["roll"]:
                beat_bar.strokes = [stroke for stroke in beat_bar.strokes if stroke.sound == "boom"] + kit.roll(groove, beats, length, bar - (bars - length), level)
            self.strike(beat_bar, at, key, chord)
            if not band_riff:
                self.ground(key, chord, after, at, level, "first", plain=False)
            self.bass_line(key, chord, after, at, sorted(set(beat_bar.kicks) | set(hits or [])) or [0.0], level, "octaves" if moment else "root")
            self.pad_bar(key, chord, at, level, held=True)

    def close(self, section, first: float, key: Key, chords: list[Chord]) -> None:
        """The close: the ground once more, softening; a phrase of the motif brought home to the key note (or its fifth),
        held over the band's last stroke (the band's chord, or the pad's, the bass's root, the kick and the cymbal); then
        silence to the section's end."""
        ch, fam, beats = self.ch, self.fam, self.beats
        bars = section.bars
        theme = self.made.first
        groove = self.grooves["first"]
        rng = stream(fam, self.take, "close")
        open_end = ch.light and ch.role in ("wander", "night") and rng.random() < 0.5
        ending = (lambda step: step % 7 == 4) if open_end else (lambda step: step % 7 == 0)
        phrase_bars = 4 * theme.unit

        def landing(count: int) -> int:
            """Where a phrase of `count` bars begins so that its last unit lies on the key's own chord: one bar before the
            end where it can (a bar of silence after it), else at the end."""
            for start in (bars - count - 1, bars - count):
                if start >= 0 and all(chords[bar].root % 7 == 0 for bar in range(start + count - theme.unit, start + count)):
                    return start
            return max(bars - count, 0)
        start_bar = landing(phrase_bars)
        made = None
        if bars >= phrase_bars:
            span = chords[start_bar:start_bar + phrase_bars]
            made = material.phrase(rng, theme, span, self.made.scale, fam.metre, theme.start, ending, rest=False, drive=True) \
                or material.phrase(rng, theme, span, self.made.scale, fam.metre, theme.start, ending, rest=False)
        if not made:
            # (Where no phrase of the motif comes out over the close's chords: the key note alone, held over the last stroke.)
            phrase_bars = theme.unit
            start_bar = landing(phrase_bars)
            made = [(0.0, theme.unit * beats, theme.home, 0.7)]
        singer = self.cast.tune["first"]
        self.sing("lead", singer, made, first + start_bar * beats, key, chords[start_bar:], lambda beat: self.level(section, (beat - first) / beats),
                  role="tune", base=singer.base)
        last_bar = start_bar + phrase_bars - theme.unit
        band_riff = self.made.riff is not None and self.cast.riff is not None
        for bar, chord in enumerate(chords):
            at = first + bar * beats
            after = chords[bar + 1] if bar + 1 < bars else None
            level = self.level(section, bar)
            if bar == last_bar:
                # The last stroke, under the last sung note: held as long as it is, and then nothing.
                hold = beats * (theme.unit if made else 1) * 0.92
                strength = min(hard(max(level, 0.5)), 1.0)
                self.ending = (at, strength)
                if band_riff:
                    voice = self.voice("rhythm", self.cast.riff, " riff", "riff")
                    for pitch in self.power_chord(key, chord, self.cast.riff):
                        self.put(voice, self.cast.riff.inst, at, hold, pitch, strength)
                else:
                    self.pad_bar(key, chord, at, level, held=True)
                bass = self.cast.bass
                floor = max(bass.inst.low, 28)
                root_class = key.pitch(chord.root % 7, 60, chord) % 12
                last = min((pitch for pitch in range(floor, floor + 12) if pitch % 12 == root_class), key=lambda pitch: abs(pitch - self.last_bass))
                self.put(self.voice("bass", bass, "", "bass"), bass.inst, at, hold, last, strength)
                self.strike(kit.Bar(strokes=[kit.Stroke("boom", 0.0, strength), kit.Stroke(groove.get("hit") or "crash", 0.0, strength)]), at, key, chord)
                break
            fading = level * (1.0 - 0.3 * bar / bars)
            hits = self.riff_bar(key, chord, after, at, fading, bar >= start_bar, self.cast.riff, " riff") if band_riff else None
            beat_bar = kit.bar_of(groove, False, bar, beats, fam.metre, fading, ch.band, self.heavy, riff_kicks=hits, keep_time=ch.band)
            if not ch.band and bar % 2:
                beat_bar.strokes = [stroke for stroke in beat_bar.strokes if stroke.sound == "boom"]
            self.strike(beat_bar, at, key, chord)
            if not band_riff:
                self.ground(key, chord, after, at, fading, "first", plain=bar >= start_bar)
            self.pad_bar(key, chord, at, fading, held=True)
            self.bass_line(key, chord, after, at, sorted(set(beat_bar.kicks) | set(hits or [])) or [0.0], fading, "root")

    # --- seams ---------------------------------------------------------------------------------------------------------
    def breathe_before_arrivals(self) -> None:
        """The breath before an arrival: for the last beat (or two) of each rise, and before a form's chorus, every pitched
        part lets go, and only the drums go on into the downbeat."""
        gaps = [(first + section.bars * self.beats - self.breath, first + section.bars * self.beats)
                for section, first, _, _ in self.spans if section.like in ("build", "climb")]
        if not gaps:
            return
        kit_voice = self.voices["drums"].get("kit")
        if kit_voice is not None:
            boom = kit.kit_note(self.cast.kit, "boom")
            kit_voice.notes = [note for note in kit_voice.notes
                               if not (note.pitch == boom and any(a - 1e-6 <= note.start < b - 1e-6 for a, b in gaps))]
        for channel in ("lead", "rhythm", "texture", "bass"):
            for voice in self.voices[channel].values():
                kept = []
                for note in voice.notes:
                    gap = next(((a, b) for a, b in gaps if note.start < b - 1e-6 and note.start + note.length > a + 1e-6), None)
                    if gap is None:
                        kept.append(note)
                    elif note.start < gap[0] - 1e-6:
                        note.length = gap[0] - note.start
                        kept.append(note)
                voice.notes = kept

    def swell(self) -> None:
        """The harmony breathes with the tune: every pad's expression (and the valley's drone's) rises through each phrase
        (four units of its section) to about two thirds of the way and eases off at its end (Voice.swells, which MuseScore
        and the samplers follow)."""
        length = 4 * self.made.first.unit * self.beats
        for (channel, name), role in self.roles.items():
            voice = self.voices[channel][name]
            if role not in ("pad", "drone") or not voice.notes:
                continue
            points: list[tuple[float, float]] = []
            for section, first, _, _ in self.spans:
                end = first + section.bars * self.beats
                at = first
                while at < end - 1e-6:
                    stop = min(at + length, end)
                    points += [(at, 0.78), (at + 0.62 * (stop - at), 1.0), (stop - 0.05, 0.84)]
                    at = stop
            voice.swells = points

    # --- effect marks: the old writer's pedals, by role (plumbing) ----------------------------------------------------------
    def _notes_in(self, voice: Voice, first: float, last: float) -> list[Note]:
        return [note for note in voice.notes if first - 1e-6 <= note.start < last - 1e-6]

    _sounding = staticmethod(Take._sounding)

    def marks(self) -> None:
        """Effect marks where the music asks for them, on the part that plays it (orchestra.Take's pedals, by the role
        each voice has here rather than by the name of its instrument)."""
        if not self.ch.band:
            Take._orchestra_marks(self)
            return
        rng = random.Random(self.fam.seed * 7919 + self.take * 104729 + 17)
        depth = 0.6 if self.ch.light else 1.0
        colour = rng.choice(("phaser", "phaser", "flanger"))
        heard: set = set()
        returns = []
        for section, first, _, _ in self.spans:
            harmony = tuple(section.chords)
            returns.append(harmony in heard or section.like in ("valley", "summit"))
            heard.add(harmony)
        riffs = any(role == "riff" for role in self.roles.values())
        for (channel, name), role in self.roles.items():
            voice = self.voices[channel].get(name)
            if voice is None or not voice.notes or voice.drums:
                continue
            if role == "riff":
                Take._ringing_marks(self, voice, returns, colour, depth)
                Take._opening_marks(self, voice, depth)
            elif role == "alone":
                Take._opening_marks(self, voice, depth)
            elif role == "solo":
                Take._solo_marks(self, voice, depth)
            elif role == "tune" and self.cast.lead_guitar is not None and voice.instrument == self.cast.lead_guitar.played:
                Take._lead_marks(self, voice, depth)
            elif role == "figure" and voice.instrument in ("guitar", "clean guitar"):
                Take._vibe_marks(self, voice, depth)
                if not riffs:
                    Take._shimmer_marks(self, voice, depth)
