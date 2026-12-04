"""A slow Warcraft song of the orchestra's own whose lead has no voice over G4, its tune on the horns, has that tune given to the violins when
its first draft is written (orchestra.lift_low_tune, 2026-11-29: the violins demo, five held songs, all five up +0.19 to +0.41 on SongEval's
mean, four over the bar): the demo's own move, every other note as it was; a fast song, a company's take and a tune another voice carries
keep theirs."""
from __future__ import annotations

import pytest

from freerock.studio import build, orchestra
from freerock.studio.score import Note, Sheet, Voice

PLAN = {fam.name: fam for fam, _ in build.plan()}
# The move is the old writer's (build.write makes it only on orchestra.Take's first drafts): a test that writes through
# build.write writes with that writer (`old_writer`, conftest.py).


def _lead(sheet: Sheet) -> dict[str, Voice]:
    return {tag: voice for tag, voice in sheet.parts["lead"].items() if voice.notes and not tag.endswith(" at the moments")}


def _busiest(sheet: Sheet) -> Voice:
    lead = _lead(sheet)
    return lead[max(lead, key=lambda tag: len(lead[tag].notes))]


def _notes(sheet: Sheet) -> dict[tuple[str, str], tuple]:
    return {(channel, tag): (voice.instrument, tuple((note.start, note.length, note.pitch, note.loud) for note in voice.notes))
            for channel, parts in sheet.parts.items() for tag, voice in parts.items()}


@pytest.mark.usefixtures("old_writer")
def test_a_slow_horn_tune_with_no_voice_over_g4_is_the_violins_and_nothing_else_changes(monkeypatch):
    fam = PLAN["infernal-warband-halt-2"]                        # Standard-Bearer's Rest, 60 bpm: the demo's first
    lifted = build.write(fam, 1)
    monkeypatch.setattr(orchestra, "LOW_SLOW_SINGER", {})
    plain = build.write(fam, 1)
    tune, was = _busiest(lifted), _busiest(plain)
    assert was.instrument == "horns" and tune.instrument == "violins"
    assert [note.pitch for note in tune.notes] == [note.pitch + 12 for note in was.notes]                # the octave nearest the violins' home
    assert [(note.start, note.length) for note in tune.notes] == [(note.start, note.length) for note in was.notes]
    a, b = _notes(lifted), _notes(plain)
    differ = {key for key in set(a) | set(b) if a.get(key) != b.get(key)}
    # (what changed is the tune, now the violins', and any violins' voice that lost a note the tune now plays with it: nothing else)
    assert differ and all(a[key][0] == "violins" for key in differ)
    assert "its tune (horns) given from horns" in lifted.history[-1]["why"] and "LOW_SLOW_SINGER" in lifted.history[-1]["why"]
    assert "LOW_SLOW_SINGER" not in plain.history[-1]["why"]


@pytest.mark.usefixtures("old_writer")
def test_a_slow_trombone_tune_with_no_voice_over_g4_is_the_violins_too(monkeypatch):
    # (2026-12-01, the trombone demo: Pig-Iron Gate +0.30/+0.23, Rattlebone Road +0.21/+0.24, Pig-Iron Ward +0.15/+0.15 on the violins)
    # Pig-Iron Gate, 89 bpm: its trombone at B2 to G#4. (Until 2026-12-04 this was Pig-Iron Ward, the demo's third, the trombone at C3 to A#4
    # and so the violins an octave up; since the tunes' long notes keep to the chord its trombone sits at A#2 to A#4, its middle half way
    # between two octaves of the violins' home, and they take it two octaves up.)
    fam = PLAN["highland-smelter-ward-2"]
    lifted = build.write(fam, 1)
    monkeypatch.setattr(orchestra, "LOW_SLOW_FROM", {"warcraft": ("horns",)})
    plain = build.write(fam, 1)
    tune, was = _busiest(lifted), _busiest(plain)
    assert was.instrument == "trombone" and tune.instrument == "violins"
    assert [note.pitch for note in tune.notes] == [note.pitch + 12 for note in was.notes]
    assert [(note.start, note.length) for note in tune.notes] == [(note.start, note.length) for note in was.notes]
    a, b = _notes(lifted), _notes(plain)
    differ = {key for key in set(a) | set(b) if a.get(key) != b.get(key)}
    assert differ and all(a[key][0] == "violins" for key in differ)
    assert "its tune (trombone) given from trombone" in lifted.history[-1]["why"]


@pytest.mark.usefixtures("old_writer")
def test_a_fast_song_a_companys_take_and_a_tune_with_a_voice_over_g4_keep_theirs(monkeypatch):
    fast = next(fam for fam in PLAN.values() if fam.character.style == "warcraft" and fam.bpm > orchestra.LOW_SLOW_BPM
                and _busiest(build.write(fam, 1)).instrument == "horns")
    assert _busiest(build.write(fast, 1)).instrument == "horns"
    # Twilight Song, 89 bpm: a flute, a clarinet, the violins and a piccolo centred over G4 above its horns. (Until 2026-12-04 this was Blooded
    # Oath, a bass flute centred at G#4 over its horns; since the tunes' long notes keep to the chord that bass flute is centred at C4, and
    # its tune is the violins'.)
    over = PLAN["mystic-twilight-forest-1"]
    assert _busiest(build.write(over, 1)).instrument == "horns"
    # Standard-Bearer's Rest, whose tune the orchestra's own take gives the violins. (Until 2026-12-04 this was Rimebound Crown; since the
    # tunes keep the classical rule its brass is centred at B4, over G4, and its tune stays the horns'.)
    rest = PLAN["infernal-warband-halt-2"]
    assert _busiest(build.write(rest, 1)).instrument == "violins"                                         # the orchestra's own take
    monkeypatch.setattr(orchestra, "LOW_SLOW_SINGER", {})
    sheet = build.write(rest, 1)                                                                          # as it is written without it
    monkeypatch.setattr(orchestra, "LOW_SLOW_SINGER", {"warcraft": "violins"})
    company = next(iter(orchestra.SETS))
    monkeypatch.setattr(orchestra, "band_of", lambda fam, take: company)                                 # a company's take: its own
    before = _notes(sheet)
    assert orchestra.lift_low_tune(sheet, rest, 1) == "" and _notes(sheet) == before


def test_the_move_refuses_a_voice_that_is_not_the_tune_and_one_that_will_not_fit():
    sheet = Sheet(style="warcraft", family="test-1", take=1, title="Test", tempo=70.0, beats=4.0, form=[],
                  parts={"lead": {"horns": Voice(notes=[Note(float(beat), 1.0, 57 + beat % 3, 0.6) for beat in range(30)], instrument="horns"),
                                  "cello": Voice(notes=[Note(0.5, 1.0, 50, 0.5)], instrument="cello")},
                         "texture": {"violins": Voice(notes=[Note(0.0, 1.0, 69, 0.4), Note(0.0, 8.0, 62, 0.4)], instrument="violins")}})
    with pytest.raises(ValueError, match="the busiest lead voice is 'horns', not 'cello'"):
        orchestra.give_tune(sheet, "cello", "violins")
    with pytest.raises(ValueError, match="30 of 30 notes would need an octave"):
        orchestra.give_tune(sheet, "horns", "violins", octaves=4)
    said = orchestra.give_tune(sheet, "horns", "violins")
    assert said == "its tune (horns) given from horns, 57-59, middle 58, to violins, 69-71, middle 70; 1 notes another violins already played with it played once"
    assert [(note.start, note.pitch) for note in sheet.parts["texture"]["violins"].notes] == [(0.0, 62)]          # the held note stays


@pytest.mark.usefixtures("old_writer")
def test_with_no_singer_named_the_writer_writes_as_it_did(monkeypatch):
    fam = PLAN["mystic-shadow-council-3"]
    monkeypatch.setattr(orchestra, "LOW_SLOW_SINGER", {})
    assert _busiest(build.write(fam, 1)).instrument == "horns"
    monkeypatch.setattr(orchestra, "LOW_SLOW_SINGER", {"warcraft": "violins"})
    monkeypatch.setattr(orchestra, "BRIGHT_TUNE", False)
    assert _busiest(build.write(fam, 1)).instrument != "violins"
