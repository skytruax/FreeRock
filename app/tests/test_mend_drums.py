"""Three mends of the arranger (2026-12-04, the audit that followed "the new arrangements feel random and unmusical").

An opening has the drums written for an opening and not the close's: the branch of `Take.drums` written for the close had caught the
opening as well since 2026-11-17, and laid the theme's groove on the even bars of its first half in every song, a second time where the
drummer or a fight opens.

A band's or a company's instrument takes over a line whole, by octaves (`orchestra.fitted`, in `given` and `borrow`): each note outside
its range had gone an octave into it by itself, away from the notes beside it in the same phrase.

A heavy band's bass plays its break in three on the bar's own eighths (`Take._bass_solo_bar`): its riffs, written in four, had been
stretched over the bar."""
from __future__ import annotations

import collections
import random

import pytest

from freerock.studio import build, orchestra
from freerock.studio.orchestra import INSTRUMENTS, Take
from freerock.studio.score import Note, Voice

PLAN = {fam.name: fam for fam, _ in build.plan()}


# --- the opening's drums -------------------------------------------------------------------------
def drummed(name: str) -> tuple[Take, dict[str, list[collections.Counter]]]:
    """Take 1 of a planned family, and what `Take.drums` alone writes in its opening, its first theme and its close: the strokes of each
    bar, as how often each (voice, drum, moment in the bar) is struck. (The big drums, the marks and the desk's kicks are other writers'.)"""
    take = Take(PLAN[name], 1)
    take.voices["drums"] = {}
    take.drums()
    struck = {}
    for section, first, _, _ in take.spans:
        if section.like in ("open", "first", "close") and section.like not in struck:
            bars = [collections.Counter() for _ in range(section.bars)]
            for tag, voice in take.voices["drums"].items():
                for note in voice.notes:
                    bar = int((note.start - first) / take.beats + 1e-6)
                    if note.start >= first - 1e-6 and bar < section.bars:
                        bars[bar][(tag, note.pitch, round(note.start - first - bar * take.beats, 4))] += 1
            struck[section.like] = bars
    return take, struck


def twice(bars: list[collections.Counter]) -> int:
    """How many strokes are written a second time at the moment of another on the same drum."""
    return sum(times - 1 for bar in bars for times in bar.values() if times > 1)


@pytest.mark.parametrize("name", ["pastoral-village-dance-1", "pastoral-long-road-home-1"])
def test_an_orchestra_s_opening_has_no_drums_and_its_close_keeps_its_own(name):
    take, struck = drummed(name)
    assert not take.ch.band and not take.fight
    assert any(struck["first"][:4]), "its groove has strokes for a theme"
    assert not any(struck["open"]), [sum(bar.values()) for bar in struck["open"]]
    # The close falls away as it did: the theme's groove on every other bar of its first half, and nothing after it but heavy music's soft stroke.
    close = struck["close"]
    half = (len(close) + 1) // 2
    assert all(bool(close[bar]) == (bar % 2 == 0) for bar in range(half))
    assert all(not close[bar] or (bar == len(close) - 2 and sum(close[bar].values()) == 1) for bar in range(half, len(close)))


@pytest.mark.parametrize("name", ["jungle-jungle-stomp-1", "pastoral-tanners-yard-1", "pastoral-open-road-1"])
def test_a_band_that_opens_on_a_guitar_or_its_bass_has_only_the_sticks_count_in(name):
    """("A riff band opens on one guitar alone, and the second guitar, the chugs and the band come in together with the first theme.")"""
    take, struck = drummed(name)
    ch = take.ch
    assert ch.band and not take.fight and ch.opening in ("", "bass") and ch.kit in ("rock", "room")
    opening = struck["open"]
    assert not any(opening[:-1]), [sum(bar.values()) for bar in opening]
    hat = orchestra.KITS[ch.kit]["hat"]
    assert sorted(opening[-1]) == [("kit", hat, round(on, 4)) for on, _ in take.spots("pulses")] and twice(opening) == 0


@pytest.mark.parametrize("name", ["haunted-gallows-jig-2", "haunted-hearse-shuffle-4"])
def test_a_drummer_who_opens_plays_the_groove_once(name):
    take, struck = drummed(name)
    assert take.ch.band and take.ch.opening == "drums" and not take.fight
    opening = struck["open"]
    assert all(opening) and twice(opening) == 0
    crash = ("kit", orchestra.KITS[take.ch.kit]["crash"], 0.0)
    half = len(opening) // 2
    # Every bar the same groove, the first as the last; the crash that brings the riff in is the only stroke more.
    assert all(set(bar) - {crash} == set(opening[1]) - {crash} for bar in opening[1::2])
    assert all(set(bar) - {crash} == set(opening[0]) - {crash} for bar in opening[0::2])
    assert sum(opening[half].values()) == sum(opening[half % 2].values()) + (0 if crash in opening[half % 2] else 1)


@pytest.mark.parametrize("name", ["pastoral-battle-cry-1", "pastoral-skirmish-2"])
def test_a_fight_opens_on_one_crash_and_then_its_groove_once(name):
    take, struck = drummed(name)
    assert take.fight
    opening = struck["open"]
    assert twice(opening) == 0
    kit = orchestra.KITS[take.ch.kit]
    assert 1 <= sum(opening[0].values()) <= 2 and ("kit", kit["crash"], 0.0) in opening[0]          # the crash and the big drum, alone
    assert all(opening[1:])
    assert all(sum(bar.values()) == sum(opening[1 + (index % 2)].values()) for index, bar in enumerate(opening[1:]))


# --- a line given to another instrument ----------------------------------------------------------
def line(pitches: list[int], starts: list[float] | None = None) -> list[Note]:
    return [Note(float(at) if starts is None else starts[at], 1.0, pitch) for at, pitch in enumerate(pitches)]


REST = 0.9          # beats of silence that end a phrase (orchestra.PHRASE_REST)


def phrases(notes: list[Note]) -> list[list[int]]:
    """A line's phrases, as the places of their notes: the notes between rests of a beat."""
    out: list[list[int]] = []
    sounds_to = None
    for index in sorted(range(len(notes)), key=lambda each: (notes[each].start, notes[each].pitch)):
        if sounds_to is None or notes[index].start - sounds_to >= REST:
            out.append([])
        out[-1].append(index)
        sounds_to = max(sounds_to or 0.0, notes[index].start + notes[index].length)
    return out


def test_a_line_is_moved_whole_by_octaves():
    horns = INSTRUMENTS["horns"]                                                # F2 to D5 (41 to 74)
    # One note over its top: the whole line an octave down, not that note alone (it was 70, 72, 64).
    voice = Voice(notes=line([70, 72, 76]), instrument="rock organ")
    orchestra.given("doom", voice)
    assert voice.instrument == "horns" and [note.pitch for note in voice.notes] == [58, 60, 64]
    assert orchestra.fitted(line([70, 72, 76]), horns) == [58, 60, 64]
    assert orchestra.fitted(line([60, 62, 64]), horns) == [60, 62, 64]          # in its range: as written
    assert orchestra.fitted([], horns) == [] and orchestra.PHRASE_REST == REST
    # The same of a borrowed song's strummed part (STRUMS): a steel guitar's line on the cathedral's handbells, C4 to A6 (it was 69, 71, 60, 64).
    strummed = Voice(notes=line([57, 59, 60, 64]), instrument="steel guitar")
    orchestra.borrow("cathedral", "rhythm", strummed, 1)
    assert strummed.instrument == "handbells" and [note.pitch for note in strummed.notes] == [69, 71, 72, 76]
    # A line that fits in more octaves than one stays nearest to where it was written.
    assert orchestra.fitted(line([30, 32, 34]), horns) == [42, 44, 46]


def test_a_line_too_wide_is_moved_phrase_by_phrase():
    horns = INSTRUMENTS["horns"]
    # Two phrases a rest apart, three octaves between them: the low one stays, the high one comes down whole (it was 72, 74, 64).
    notes = line([41, 43, 45, 72, 74, 76], starts=[0.0, 1.0, 2.0, 5.0, 6.0, 7.0])
    assert orchestra.fitted(notes, horns) == [41, 43, 45, 60, 62, 64]
    # With no rest between them they are one phrase, wider than the horn: it breaks once, between the two.
    assert orchestra.fitted(line([41, 43, 45, 72, 74, 76]), horns) == [41, 43, 45, 60, 62, 64]
    # The order the notes are kept in does not matter.
    notes = line([43, 50, 57, 64, 71, 78, 76, 74, 72, 41, 43, 90, 30], starts=[0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 12.0, 13.0, 20.0, 30.0])
    mixed = list(range(len(notes)))
    random.Random(3).shuffle(mixed)
    there = orchestra.fitted([notes[index] for index in mixed], horns)
    assert [there[mixed.index(index)] for index in range(len(notes))] == orchestra.fitted(notes, horns)


def test_a_phrase_wider_than_the_instrument_breaks_once_and_where_it_leaps():
    horns = INSTRUMENTS["horns"]
    # Up through three octaves and down by step: it was 43 50 57 64 71 66 64 74 72, the top two notes alone an octave down.
    assert orchestra.fitted(line([43, 50, 57, 64, 71, 78, 76, 74, 72]), horns) == [43, 50, 57, 64, 71, 66, 64, 62, 60]
    # A bass's run over the top of a bass of nineteen notes (E1 to B2): the octave turns at the fourth up before it, which becomes a fifth
    # down, and not at the step to its top note (it was 39 41 41 46 36 39: a second played as a seventh).
    assert orchestra.fitted(line([39, 41, 41, 46, 48, 39, 36, 41, 43, 43]), INSTRUMENTS["torn bass"]) == [39, 41, 41, 34, 36, 39, 36, 41, 43, 43]
    # Two notes no octave holds together are each as near as they can be.
    assert orchestra.fitted(line([80, 30]), horns) == [68, 42]
    # An instrument of less than an octave has every note in the first octave over its lowest, as before.
    assert orchestra.fitted(line([40, 47, 52]), INSTRUMENTS["war drums"]) == [40, 47, 40]


@pytest.mark.parametrize("name", ["infernal-the-forge-4", "mystic-wild-hunt-4", "pastoral-burnt-harvest-3"])
def test_a_band_s_and_a_company_s_players_take_each_phrase_over_whole(name):
    """(Take 1 of each as it was: The Forge IV's tuba line, A1 A1 A2 A1 A2, was played A2 A2 A2 A2 A2 by the trombone; notes side by side
    went different ways in 382 of its 560 steps, in 428 of Wild Hunt IV's bass's 1,557 and in 304 of Burnt Harvest III's 1,171.)"""
    fam = PLAN[name]
    band = orchestra.band_of(fam, 1)
    lent = band in orchestra.STRUMS and orchestra.borrowed(fam)
    take = Take(fam, 1)
    given = 0
    for channel, voices in take.voices.items():
        for tag, voice in voices.items():
            if voice.drums or not voice.notes:
                continue
            written, groups, was = [note.pitch for note in voice.notes], phrases(voice.notes), voice.instrument
            if lent:
                orchestra.borrow(band, channel, voice, fam.seed + 1)
            orchestra.given(band, voice)
            inst = INSTRUMENTS.get(voice.instrument)
            if inst is None or voice.instrument == was:
                assert [note.pitch for note in voice.notes] == written
                continue
            given += 1
            assert all(inst.low <= note.pitch <= inst.high for note in voice.notes), (tag, voice.instrument)
            for group in groups:
                low, high = min(written[index] for index in group), max(written[index] for index in group)
                moved = {voice.notes[index].pitch - written[index] for index in group}
                assert all(by % 12 == 0 for by in moved)
                if any(inst.low <= low + 12 * by and high + 12 * by <= inst.high for by in range(-8, 9)):
                    assert len(moved) == 1, (tag, was, voice.instrument, [written[index] for index in group])
    assert given >= 3


# --- the bass's break in three -------------------------------------------------------------------
def test_a_bass_s_break_in_three_is_played_on_the_bar_s_own_eighths():
    """(The riffs are written in four: stretched over a bar of three their eighths fell every 0.375 of a beat, against the hat's halves.)"""
    take = Take(PLAN["pastoral-tanners-yard-1"], 1)
    assert take.fam.metre == "3/4" and take.ch.band and take.heavy
    section, first, _, _ = next(span for span in take.spans if span[0].like == "climb")
    start, length = take.break_span("climb", section.bars)
    for bar in range(start, start + length - 1):                               # (its last bar is the run up into the band's entry)
        at = first + bar * take.beats
        notes = [note for voice in take.voices["bass"].values() for note in voice.notes if at - 1e-6 <= note.start < at + take.beats - 1e-6]
        assert len(notes) >= 5
        assert all(abs((note.start - at) * 4 - round((note.start - at) * 4)) < 1e-6 for note in notes), sorted(note.start - at for note in notes)
        assert all(note.start + note.length <= at + take.beats + 1e-6 for note in notes)
    # In four the break is as it was: the riff whole, eight eighths of the octave, a run of up to eight.
    four = Take(PLAN["jungle-jungle-stomp-1"], 1)
    assert four.fam.metre == "4/4" and four.heavy
    section, first, _, _ = next(span for span in four.spans if span[0].like == "climb")
    start, length = four.break_span("climb", section.bars)
    pumped = first + (start + 2) * four.beats
    octave = sorted({round(note.start - pumped, 6) for voice in four.voices["bass"].values() for note in voice.notes
                     if pumped - 1e-6 <= note.start < pumped + four.beats - 1e-6})
    assert octave == [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5]
