"""A band's solo (`arrange.Song.solo`): the lead guitar sings the tune, then develops it as a rock guitarist does. It is
written in pitches, since its blue note is no step of the scale.

- THE FIRST HALF SINGS THE TUNE: its first four units as they are, embellished. Where a held note of the tune goes on to a
  note a third or more away, its last eighth (its last two, or its last beat in sixteenths where the hand has time) runs
  there along the key's minor pentatonic, through the blue note between the fourth and the fifth; where it goes on to the
  same note, its last eighth turns about the pentatonic's note over it or under it. Every note on a strong beat, and
  every note longer than a beat, stays the tune's own, on the chord (the classical rule): what is added passes or turns,
  on the weak beats.
- THE SECOND HALF DEVELOPS IT. Its first unit is the call: the motif said again, an octave up where the guitar has room
  for it under the peak. The second answers it: a repeated-note figure, one note of the chord picked three times running
  and more, turning about its neighbour on the pentatonic. Then it climbs to the bar the theme comes home on: where there
  is time to spare, the answer once more a bar at a time, each on a note of its chord higher than the last (the answer in
  rising sequence), then a run up the pentatonic and the notes of each chord; and the last bar is the peak: the highest
  note of the solo (the key note, or the last chord's highest note where the key note lies a fourth or more under it),
  held with vibrato, then a breath.
- BENDS are the sheet's "bend" marks (score.EFFECTS: semitones off the written note; the pitch wheel that `sounds.bent`
  draws for the sampler, the pitch envelope that `desk.pitch_envelope` lays on a recording MuseScore makes), as a
  guitarist bends: a held note of the chord struck on the pentatonic's note a whole tone under it and pushed up onto it.
  The peak is bent so where that note is the pentatonic's and the run has not come up to the note a semitone under it (a
  leading note goes up by itself), and about half of the tune's held notes. The vibrato at the peak is the same mark: the
  string pushed a little sharp and let back, about five and a half times a second, wider as it is held.
- THE TWIN (`twin`), where the band has a second singer for the tune, harmonises the sung tune, the climb and the peak
  from the same notes: a third under, or a sixth under where the twin does not reach the third; the notes on the strong
  beats and the long ones on the chord (a fourth or a fifth under where the third or the sixth is not the chord's).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from ..theory import Chord, Key
from . import accompany
from .material import EPS, must_be_on, strong

Note = tuple[float, float, int, float]          # (start, length, pitch, weight)
VIBRATO = 5.5                                   # times a second the string is pushed and let back at the peak
LET_GO = 0.14                                   # seconds a bend takes to come up onto its note


@dataclass
class Solo:
    """A solo as written: its notes (in pitches), the notes bent up into (where each begins, and how far under it is struck),
    where its peak is held with vibrato (its start and length), and the spans the twin harmonises."""
    notes: list[Note] = field(default_factory=list)
    bends: list[tuple[float, float]] = field(default_factory=list)
    vibrato: tuple[float, float] | None = None
    sung: list[tuple[float, float]] = field(default_factory=list)


def classes(key: Key, chord: Chord) -> set[int]:
    """The pitch classes of a chord."""
    return {key.pitch(step % 7, 60, chord) % 12 for step in chord.steps}


def scale_classes(key: Key, chord: Chord) -> set[int]:
    """The key's notes as a chord has them (a raised seventh under the dominant, and so on)."""
    return {key.pitch(step, 60, chord) % 12 for step in range(7)}


def pentatonic(key: Key) -> tuple[set[int], int]:
    """The key's pentatonic as pitch classes, and its blue note (accompany.pentatonic)."""
    scale = accompany.pentatonic(key)
    return {(key.tonic + value) % 12 for name, value in scale.items() if name != "b"}, (key.tonic + scale["b"]) % 12


def chord_at(chords: list[Chord], beats: float, at: float) -> Chord:
    return chords[min(max(int(at / beats + EPS), 0), len(chords) - 1)]


def run(start: int, end: int, key: Key) -> list[int]:
    """The notes between two pitches along the key's pentatonic (with the blue note between its fourth and fifth), not either
    end; going up or down as they lie."""
    five, blue = pentatonic(key)
    fourth, fifth = (key.tonic + 5) % 12, (key.tonic + 7) % 12
    way = 1 if end > start else -1
    out = []
    for pitch in range(start + way, end, way):
        cls = pitch % 12
        if cls in five or (cls == blue and {(pitch - 1) % 12, (pitch + 1) % 12} == {fourth, fifth}):
            out.append(pitch)
    return out


def neighbour(pitch: int, key: Key, above: bool) -> int | None:
    """The pentatonic's note next over (or under) a note: a semitone, a whole tone or a minor third away."""
    five, _ = pentatonic(key)
    way = 1 if above else -1
    for gap in (1, 2, 3):
        if (pitch + way * gap) % 12 in five:
            return pitch + way * gap
    return None


def embellished(rng: random.Random, notes: list[Note], chords: list[Chord], key: Key, beats: float, metre: str, bpm: float,
                share: float = 0.75) -> list[Note]:
    """A tune (in pitches) as the solo sings it: where a held note goes on at once to another a third or more away, its last
    eighth, its last two or its last beat in sixteenths run there along the pentatonic; where it goes on to the same note, its
    last eighth turns about the pentatonic's note over or under it. Only weak beats are given to what is added, and the
    note it is taken from keeps at least half a beat. Some of the places are left as they are (`share` of them run)."""
    quick = 0.25 * 60.0 / bpm >= 0.1                   # (sixteenths where they come no quicker than ten a second)
    out: list[Note] = []
    for index, (start, length, pitch, weight) in enumerate(notes):
        after = notes[index + 1] if index + 1 < len(notes) else None
        joined = after is not None and abs(after[0] - (start + length)) < EPS
        end = start + length
        # (A run leaves a note of the chord for another: a passing note or a neighbour of the tune's own stays as it goes.)
        chorded = joined and pitch % 12 in classes(key, chord_at(chords, beats, start)) \
            and after[2] % 12 in classes(key, chord_at(chords, beats, after[0]))
        if not chorded or length < 1.0 - EPS or rng.random() >= share:
            out.append((start, length, pitch, weight))
            continue
        between = run(pitch, after[2], key) if after[2] != pitch else []
        if after[2] == pitch:
            turn = neighbour(pitch, key, rng.random() < 0.6)
            between = [turn] if turn is not None else []
        ways = []
        for count, step in ((len(between), 0.5), (len(between), 0.25)):
            if count == 0 or (step == 0.25 and not quick):
                continue
            first = end - count * step
            if first - start < 0.5 - EPS or count * step > 1.0 + EPS:
                continue
            spots = [first + index * step for index in range(count)]
            if any(strong(spot, beats, metre) for spot in spots):
                continue
            ways.append((first, step))
        if not ways:
            out.append((start, length, pitch, weight))
            continue
        first, step = ways[0]
        out.append((start, first - start, pitch, weight))
        out += [(first + index * step, step, each, round(weight * 0.9, 3)) for index, each in enumerate(between)]
    return out


RESPONSES = (
    # A bar of four, as (where, how long, which): P the note picked again and again, N its neighbour under on the pentatonic,
    # U its neighbour over; each half bar begins with the note picked three times, and the bar's strong beats are the note.
    ((0, .5, "P"), (.5, .5, "P"), (1, .5, "P"), (1.5, .5, "N"), (2, .5, "P"), (2.5, .5, "P"), (3, .5, "P"), (3.5, .5, "N")),
    ((0, .5, "P"), (.5, .5, "P"), (1, .5, "P"), (1.5, .5, "U"), (2, 1, "P"), (3, .5, "P"), (3.5, .5, "U")),
    ((0, .5, "P"), (.5, .5, "P"), (1, .5, "P"), (1.5, .5, "N"), (2, 1.5, "P")),
    ((0, .5, "P"), (.5, .5, "P"), (1, .5, "P"), (1.5, .5, "P"), (2, .5, "P"), (2.5, .5, "U"), (3, 1, "P")),
)


def figure_of(rng: random.Random, beats: float) -> tuple:
    """The answer's figure for a bar (RESPONSES, one drawn; in a bar of another length, the note picked on the eighths with
    its neighbour under on every third)."""
    if abs(beats - 4.0) < EPS:
        return rng.choice(RESPONSES)
    return tuple((index * 0.5, 0.5, "P" if index % 3 != 2 else "N") for index in range(int(round(beats / 0.5))))


def answer_bar(figure: tuple, pedal: int, key: Key, beats: float, at: float, floor: int, ceiling: int, last: bool) -> list[Note]:
    """One bar of the repeated-note figure on a note (`pedal`) from beat `at`; the last bar of an answer ends on the note held
    from its middle, and a breath."""
    out: list[Note] = []
    for on, long, which in figure:
        if on >= beats - EPS:
            continue
        if last and on >= beats / 2.0 - EPS:
            out.append((at + on, beats - on - (0.5 if beats - on > 1.0 else 0.0), pedal, 0.72))
            break
        if which != "P" and on >= beats - 0.5 - EPS:
            which = "P"                                     # (it turns inside the bar: what comes after it may be another note)
        pitch = pedal if which == "P" else neighbour(pedal, key, which == "U")
        if pitch is None or not floor <= pitch <= ceiling:
            pitch = pedal
        out.append((at + on, min(long, beats - on), pitch, 0.7 if which == "P" else 0.62))
    return out


def response(figure: tuple, chords: list[Chord], key: Key, beats: float, at: float, length: float, near: int, ceiling: int,
             floor: int) -> list[Note]:
    """The answer to the call: the repeated-note figure over each bar of `length` beats from `at`, on a note of the bar's
    chord, the nearest to `near` under `ceiling`; its last bar ends on the note held."""
    out: list[Note] = []
    bars = int(round(length / beats))
    pedal = near
    for bar in range(bars):
        held = classes(key, chord_at(chords, beats, at + bar * beats))
        options = [pitch for pitch in range(max(floor, pedal - 5), min(ceiling, pedal + 5) + 1) if pitch % 12 in held] \
            or [pitch for pitch in range(floor, ceiling + 1) if pitch % 12 in held]
        if not options:
            return []
        pedal = min(options, key=lambda pitch: (abs(pitch - pedal), -pitch))
        out += answer_bar(figure, pedal, key, beats, at + bar * beats, floor, ceiling, bar == bars - 1)
    return out


def allowed(key: Key, chord: Chord, at: float, beats: float, metre: str, floor: int, ceiling: int) -> list[int]:
    """The notes a climb may have at a moment: on a strong beat the chord's; elsewhere the chord's and the pentatonic's, and
    the blue note between the fourth and the fifth."""
    held = classes(key, chord)
    if strong(at, beats, metre):
        return [pitch for pitch in range(floor, ceiling) if pitch % 12 in held]
    five, blue = pentatonic(key)
    fourth, fifth = (key.tonic + 5) % 12, (key.tonic + 7) % 12
    return [pitch for pitch in range(floor, ceiling) if pitch % 12 in held or pitch % 12 in five
            or (pitch % 12 == blue and {(pitch - 1) % 12, (pitch + 1) % 12} == {fourth, fifth})]


def run_up(chords: list[Chord], key: Key, beats: float, metre: str, bpm: float, at: float, length: float, start: int, peak: int,
           floor: int) -> list[Note]:
    """A run from `start` up to the note under the peak over `length` beats from `at`: eighths, and sixteenths in its last
    beats where the way is longer than its eighths and the hand has time (no quicker than ten a second); the notes of each
    bar's chord on its strong beats and the pentatonic's between them, never going down; a note of the chord picked twice
    where there is time to spare, never three times, and held only where nothing else fills the time. It begins lower than
    the note it comes from where it has more time than way, higher where it has less. Nothing where no way comes out."""
    quick = 0.25 * 60.0 / bpm >= 0.1
    for fast in range(0, int(round(length)) + 1 if quick else 1):
        slots, on = [], 0.0
        while on < length - EPS:
            step = 0.25 if on >= length - fast - EPS else 0.5
            slots.append((on, step))
            on += step
        options = [allowed(key, chord_at(chords, beats, at + on), at + on, beats, metre, floor, peak) for on, _ in slots]
        held = [classes(key, chord_at(chords, beats, at + on)) for on, _ in slots]
        goal = max(options[-1], default=None)
        if goal is None:
            return []
        bar_of = [int((at + on) / beats + EPS) for on, _ in slots]
        # (state: the note and how many times it has been picked running; the cheapest way there, and the way: each slot's
        # note and whether it is picked there or held on from the slot before)
        best: dict[tuple[int, int], tuple[float, list[tuple[int, bool]]]] = {}
        for pitch in options[0]:
            # (It begins at the note it comes from or near it; lower, to have the room to run, or higher, to reach the peak.)
            if start - 7 <= pitch <= start + 12:
                best[(pitch, 1)] = (0.15 * (start - pitch) if pitch < start else 0.0 if pitch <= start + 2 else 0.3 * (pitch - start),
                                    [(pitch, True)])
        for index in range(1, len(slots)):
            found: dict[tuple[int, int], tuple[float, list[tuple[int, bool]]]] = {}

            def keep(state, cost, path):
                if state not in found or cost < found[state][0]:
                    found[state] = (cost, path)
            for (pitch, times), (cost, path) in best.items():
                chorded = pitch % 12 in held[index] and pitch % 12 in held[index - 1]
                if chorded and times < 2:
                    keep((pitch, times + 1), cost + 0.3, path + [(pitch, True)])
                if chorded and bar_of[index] == bar_of[index - 1]:
                    keep((pitch, times), cost + 0.8, path + [(pitch, False)])
                upper = [each for each in options[index] if each > pitch]
                if upper:
                    reach = 5 if pitch % 12 in held[index - 1] and upper[0] % 12 in held[index] else 3
                    if upper[0] - pitch <= reach:
                        keep((upper[0], 1), cost, path + [(upper[0], True)])
            best = found
        ends = [(cost, path) for (pitch, _), (cost, path) in best.items() if pitch == goal]
        if ends:
            path = min(ends)[1]
            out: list[Note] = []
            for (on, step), (pitch, struck) in zip(slots, path):
                if struck or not out:
                    out.append((at + on, step, pitch, round(0.66 + 0.24 * on / length, 3)))
                else:
                    out[-1] = (out[-1][0], out[-1][1] + step, pitch, out[-1][3])
            return out
    return []


def climb(figure: tuple, chords: list[Chord], key: Key, beats: float, metre: str, bpm: float, at: float, length: float, start: int,
          peak: int, floor: int) -> list[Note]:
    """The climb from the answer's note (`start`) to the note under the peak, over `length` beats from `at`: where there is
    more time than a run up needs, the answer's figure first, a bar at a time, each on a note of its chord higher than the
    last (the answer in rising sequence); then the run (`run_up`) over the bars it needs."""
    five, _ = pentatonic(key)
    ladder = [pitch for pitch in range(start, peak) if pitch % 12 in five]
    bars = int(round(length / beats))
    need = max(int(-(-len(ladder) * 0.5 // beats)), 1)               # (bars an eighth a note up the pentatonic takes)
    out: list[Note] = []
    pedal = start
    for bar in range(max(bars - need, 0)):
        held = classes(key, chord_at(chords, beats, at + bar * beats))
        higher = [pitch for pitch in range(pedal + 2, peak - 5) if pitch % 12 in held]
        if not higher:
            break                                         # (no room to rise: the run takes the rest)
        pedal = higher[0]
        out += answer_bar(figure, pedal, key, beats, at + bar * beats, floor, peak - 3, False)
    begin = out[-1][0] + out[-1][1] if out else at
    ran = run_up(chords, key, beats, metre, bpm, begin, at + length - begin, out[-1][2] if out else start, peak, floor)
    return out + ran if ran else []


def write(rng: random.Random, theme, tune: list, whole: bool, chords: list[Chord], key: Key, base: int, beats: float, metre: str,
          bpm: float, low: int, high: int) -> Solo:
    """A solo over one statement of a theme (or, `whole` false, its second half): `tune` its notes in steps from the first
    beat, `chords` the statement's bars, `base` the key note the guitar sings the tune from, `low` and `high` where the solo
    may go. See the module's account."""
    out = Solo()
    unit = theme.unit * beats
    half = theme.length / 2.0 if whole else 0.0
    span = theme.length if whole else theme.length / 2.0
    pitched = [(start, length, key.pitch(step, base, chord_at(chords, beats, start)), weight) for start, length, step, weight in tune]
    sung = [note for note in pitched if note[0] < half - EPS]
    later = [note for note in pitched if note[0] >= half - EPS]
    tonic = classes(key, chord_at(chords, beats, span - beats))
    # The peak: the key note at the top of where the solo may go (or, where it is not on the last chord, that chord's highest
    # note there), over everything sung before it.
    tops = [pitch for pitch in range(high, low, -1) if pitch % 12 in tonic]
    keys = [pitch for pitch in tops if pitch % 12 == key.tonic % 12]
    peak = keys[0] if keys and keys[0] >= tops[0] - 5 else tops[0]
    if sung and max(note[2] for note in sung) >= peak - 2:
        sung = [(start, length, pitch - 12, weight) for start, length, pitch, weight in sung]
        later = [(start, length, pitch - 12, weight) for start, length, pitch, weight in later]
        if min(note[2] for note in sung) < low:
            return out
    if sung:
        out.notes += embellished(rng, sung, chords, key, beats, metre, bpm)
        out.sung.append((0.0, half))
    # The call: the motif again (the theme's fifth unit), an octave up where there is room for it under the peak.
    call = [note for note in later if half - EPS <= note[0] < half + unit - EPS]
    if not call:
        return out
    if max(note[2] for note in call) + 12 <= peak - 3 and min(note[2] for note in call) + 12 >= low:
        call = [(start, length, pitch + 12, weight) for start, length, pitch, weight in call]
    elif max(note[2] for note in call) > peak - 3:
        call = [(start, length, pitch - 12, weight) for start, length, pitch, weight in call]
        if min(note[2] for note in call) < low:
            return out
    out.notes += call
    # The answer: a repeated-note figure, under the peak by a fourth at least.
    answer_at = half + unit
    figure = figure_of(rng, beats)
    answer = response(figure, chords, key, beats, answer_at, unit, call[-1][2], peak - 5, low)
    if not answer:
        return out
    out.notes += answer
    # The climb, to the bar the theme comes home on (the answer once more a step higher each bar where there is time, then a
    # run); and the peak there, held, then a breath.
    last_at = span - beats
    climbed = climb(figure, chords, key, beats, metre, bpm, answer_at + unit, last_at - (answer_at + unit), answer[-1][2], peak, low)
    if not climbed:
        return out
    out.notes += climbed
    hold = theme.rhythms["last"][0][1]
    out.notes.append((last_at, hold, peak, 0.9))
    out.sung.append((answer_at + unit, span))
    # (Bent up from the pentatonic's note a whole tone under; not where the climb came to the note a semitone under it, a
    # leading note that goes up onto the peak by itself.)
    if (peak - 2) % 12 in pentatonic(key)[0] and climbed[-1][2] != peak - 1:
        out.bends.append((last_at, 2.0))
    out.vibrato = (last_at, hold)
    # Some of the tune's held notes bent up into, where a whole tone under them is the pentatonic's.
    five, _ = pentatonic(key)
    for start, length, pitch, weight in out.notes:
        if start >= half - EPS or length < 1.5 - EPS or (pitch - 2) % 12 not in five:
            continue
        if pitch % 12 in classes(key, chord_at(chords, beats, start)) and rng.random() < 0.5:
            out.bends.append((start, 2.0))
    out.bends.sort()
    return out


def marks(solo: Solo, at: float, lengths: dict[float, float], bpm: float) -> list[tuple[float, float]]:
    """The solo's "bend" marks, (beat, semitones off the written note), from where it is played (`at`) and each bent note's
    length as played (`lengths`, by its start): each bend struck under its note (the wheel let down in the breath before
    it) and pushed up onto it over LET_GO; the peak's vibrato after it, pushed sharp and let back VIBRATO times a second,
    wider as it is held, back in tune at its end."""
    beat_s = 60.0 / bpm
    out: list[tuple[float, float]] = []
    for start, by in solo.bends:
        length = lengths.get(round(start, 4))
        if length is None:
            continue
        begin = at + start
        rise = min(LET_GO / beat_s, length / 3.0)
        out += [(begin - 0.02, 0.0), (begin - 0.01, -by), (begin + rise, 0.0)]
    if solo.vibrato is not None:
        start, _ = solo.vibrato
        length = lengths.get(round(start, 4))
        if length is not None:
            begin = at + start + min(max(length * 0.25, 2 * LET_GO / beat_s), length / 2.0)
            end = at + start + length - 0.05
            half = 0.5 / VIBRATO / beat_s
            index = 0
            point = begin
            while point + half < end:
                depth = 0.15 + 0.25 * min((point - begin) / max(end - begin, EPS), 1.0)
                out.append((point, depth if index % 2 else 0.0))
                point += half
                index += 1
            out.append((end, 0.0))
    return sorted(out)


def twin(solo: Solo, chords: list[Chord], key: Key, beats: float, metre: str, low: int, high: int) -> list[Note]:
    """The twin's line under the solo where the solo sings (`Solo.sung`), from the same notes: a third under it, or a sixth
    under where the twin does not reach the third; on a strong beat or a long note the chord's own note at that distance (or a
    fourth, or a fifth, under where neither is the chord's), elsewhere the key's (the pentatonic's first). Each span the
    twin harmonises whole in one of the two or not at all."""
    five, _ = pentatonic(key)
    out: list[Note] = []
    for first, last in solo.sung:
        notes = [note for note in solo.notes if first - EPS <= note[0] < last - EPS]
        if not notes:
            continue
        for gaps, fallback in (((3, 4), 5), ((8, 9), 7)):
            made = []
            for start, length, pitch, weight in notes:
                chord = chord_at(chords, beats, start)
                held = classes(key, chord)
                if made and pitch == notes[len(made) - 1][2] and (made[-1][2] % 12 in held or not must_be_on(start, length, beats, metre)):
                    made.append((start, length, made[-1][2], round(weight * 0.92, 3)))       # (a note picked again, its harmony again)
                    continue
                if must_be_on(start, length, beats, metre):
                    options = [pitch - gap for gap in gaps if (pitch - gap) % 12 in held] or \
                              ([pitch - fallback] if (pitch - fallback) % 12 in held else [])
                else:
                    scale = scale_classes(key, chord)
                    options = sorted((pitch - gap for gap in gaps if (pitch - gap) % 12 in scale or (pitch - gap) % 12 in five),
                                     key=lambda each: (each % 12 not in five, -each))
                if not options:
                    break
                made.append((start, length, options[0], round(weight * 0.92, 3)))
            else:
                if all(low <= note[2] <= high for note in made):
                    out += made
                    break
    return out


def faults(notes: list[Note], chords: list[Chord], key: Key, beats: float, metre: str) -> list[str]:
    """What a solo does against the classical rule, in pitches: a note on a strong beat or longer than a beat that is not a
    note of the chord (nor an appoggiatura going by step onto one at once); a note off the chord on a weak beat that neither
    passes (a step or a pentatonic skip of three semitones at most each way, the same way, between notes of the chord) nor
    turns (away and straight back); a leap of more than an octave inside a phrase. (Two notes are joined where the second
    begins within a fifth of a beat of the first's end: as played, a held note lets go a little before the next, and the
    solo's rests are half a beat or more.)"""
    out = []
    ordered = sorted(notes)
    ons = [note[2] % 12 in classes(key, chord_at(chords, beats, note[0])) for note in ordered]
    for index, (start, length, pitch, _) in enumerate(ordered):
        before = ordered[index - 1] if index else None
        after = ordered[index + 1] if index + 1 < len(ordered) else None
        joined_after = after is not None and after[0] - (start + length) < 0.2
        joined_before = before is not None and start - (before[0] + before[1]) < 0.2
        if before is not None and joined_before and abs(pitch - before[2]) > 12:
            out.append("a leap of %d semitones inside a phrase at beat %g" % (pitch - before[2], start))
        if ons[index]:
            continue
        if must_be_on(start, length, beats, metre):
            if not (joined_after and 1 <= abs(after[2] - pitch) <= 2 and ons[index + 1]):
                out.append("a note off the chord, long or on a strong beat, at beat %g" % start)
            continue
        if not (joined_before and joined_after):
            out.append("a note off the chord that is not joined to its neighbours at beat %g" % start)
            continue
        into, onward = pitch - before[2], after[2] - pitch
        if not (1 <= abs(into) <= 3 and 1 <= abs(onward) <= 3):
            out.append("a note off the chord not reached and left by step at beat %g" % start)
        elif into * onward < 0 and before[2] != after[2]:
            out.append("a note off the chord that neither passes nor turns at beat %g" % start)
    return out
