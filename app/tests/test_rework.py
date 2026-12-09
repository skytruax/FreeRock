"""An old song reworked by the new composers' rules (studio.rework, tools/rework.py, tools/rework_next.py; 2026-12-09, the owner:
"just keep making 4 new songs for every old one you iterate, with the new composer rules"): its tunes read from its own sheet as the
old writer wrote them, put right by the composer's rule with the smallest changes (the rhythm and the line kept, every move counted),
its family, take and title kept, everything else written anew around them, and the whole a revision beside the old that the next lane
performs; and the old songs offered in order, those of the evening of 24 November first.

The old songs here are written on paper by the old writers as they stand (orchestra.Take, studio.house), so the tunes a rework reads
can be held to the tunes those writers drew; nothing is read from or written under var/.

    uv run --no-sync --with numba pytest tests/test_rework.py
"""
from __future__ import annotations

import importlib.util
import json
import sqlite3
import statistics
import sys
from pathlib import Path

import pytest

from freerock.studio import build, orchestra, rework, sheet as sheets
from freerock.studio.compose import accompany, arrange, material
from freerock.studio.compose import song as composed
from freerock.studio.compose.cast import reach
from freerock.studio.score import Note, Sheet, Voice
from freerock.studio.theory import Key

REPO = Path(__file__).resolve().parents[2]
EPS = 1e-6


def _tool(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / ("%s.py" % name))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module                     # (a tool's dataclasses are made in its own module's name)
    spec.loader.exec_module(module)
    return module


def _planned(test) -> orchestra.Family:
    return next(fam for fam, _ in build.plan() if test(fam))


def _dark(fam) -> bool:
    return fam.key.mode in material.DARK and not fam.character.form


def _old(fam: orchestra.Family, take: int = 1) -> Sheet:
    """A take's sheet as the old writer writes it (FREEROCK_COMPOSER=take), round its sheet's own file format."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("FREEROCK_COMPOSER", "take")
        return Sheet.from_dict(json.loads(json.dumps(build.write(fam, take).to_dict())))


@pytest.fixture(scope="module")
def families():
    """An orchestra's family in four, one in six-eight and one in three, and a band's (its lead guitar answers its own long
    notes and bends its notes): the first of each the plan has in a dark mode."""
    return {"orchestra": _planned(lambda fam: _dark(fam) and not fam.character.band and fam.metre == "4/4" and fam.character.style == "warcraft"),
            "six": _planned(lambda fam: _dark(fam) and not fam.character.band and fam.metre == "6/8"),
            "three": _planned(lambda fam: _dark(fam) and not fam.character.band and fam.metre == "3/4"),
            "band": _planned(lambda fam: _dark(fam) and fam.character.band and fam.metre == "4/4" and fam.character.style == "knight")}


@pytest.fixture(scope="module")
def reworks(families):
    """Each family's first take as the old writer writes it, and its rework on paper."""
    out = {}
    for name, fam in families.items():
        old = _old(fam)
        out[name] = (fam, old, rework.Rework(old))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Reading an old sheet
# ---------------------------------------------------------------------------------------------------------------------
def test_the_tunes_are_read_as_the_old_writer_wrote_them(reworks):
    """Each theme read from the sheet is the old writer's own (orchestra.Take: its `tune` and its `second`), note for note: the
    same rhythm, the same steps an octave or two away; once the performance's milliseconds, a bow's letting go, the lead guitar's
    answers and a wind player's breaths are taken off. (A band's lead guitar bent some of its notes: they are read as played.)"""
    for name, (fam, old, made) in reworks.items():
        drawn = orchestra.Take(fam, 1)
        for whose, line in (("first", drawn.tune), ("second", drawn.second)):
            read = made.read[whose]
            assert [(start, length) for start, length, _ in read.notes] == [(start, length) for start, length, _, _ in line.notes], (name, whose)
            moved = {mine[2] - theirs[2] for mine, theirs in zip(read.notes, line.notes)}
            if name == "band" and whose == "first":
                assert read.voice == "lead guitar" and read.answers > 0, (name, read.voice)
                assert len({each % 7 for each in moved}) <= 2, (name, moved)            # (the bent notes a step or so off)
            else:
                assert len(moved) == 1 and moved.pop() % 7 == 0, (name, whose, moved)


def test_a_performance_is_read_back_as_it_was_written():
    """`heard`: each start to its sixteenth, a held note's letting go taken for the note held into the next, a rest kept; the
    lead guitar's answers (quick notes 0.92 of a sixteenth long) left out and the note they were cut from run on; a wind
    player's breath in a long note (half a beat before the bar line) joined."""
    guitar = Voice(instrument="lead guitar", notes=[Note(0.012, 0.96, 64, 0.7), Note(0.99, 3.0 - 1.0 - 0.04, 67, 0.7)]
                   + [Note(4.0 - 1.0 + 0.25 * each + 0.01, 0.23, 60 + each, 0.6) for each in range(4)]
                   + [Note(4.004, 1.92, 69, 0.7), Note(7.0, 0.96, 67, 0.7)])
    notes, answers, breaths = rework.heard(guitar, 0.0, 8.0, 4.0, held=True, answers=True)
    assert notes == [(0.0, 1.0, 64), (1.0, 3.0, 67), (4.0, 2.0, 69), (7.0, 1.0, 67)] and answers == 4 and breaths == 0
    harp = Voice(instrument="harmonica", notes=[Note(0.01, 3.5, 62, 0.7), Note(4.0, 8.0 * 0.96 - 4.0, 62, 0.7)])
    notes, _, breaths = rework.heard(harp, 0.0, 8.0, 4.0, held=True, answers=False)
    assert notes == [(0.0, 8.0, 62)] and breaths == 1


def test_a_note_is_put_back_into_its_line_only_where_its_player_could_not_have_had_it():
    """A note an octave or more from its neighbours goes back into the line where the octave it would have had there is out of an
    instrument's reach (it was put where it is by the range: orchestra.Take.sing, sing_low, given); where that octave is in every
    instrument's reach, the leap is the tune's own and stays."""
    notes = [(0.0, 1.0, 72), (1.0, 1.0, 74), (2.0, 1.0, 88), (3.0, 1.0, 74)]
    steps = [7, 8, 16, 8]
    assert rework.unfolded(steps, notes, [(60, 75)]) == ([7, 8, 9, 8], 1)
    assert rework.unfolded(steps, notes, [(52, 96)]) == (steps, 0)


# ---------------------------------------------------------------------------------------------------------------------
# Putting a tune right
# ---------------------------------------------------------------------------------------------------------------------
MINOR = Key(9, "minor")


def _rule(figures: list[str], metre: str = "4/4") -> rework.ThemeRule:
    beats = orchestra.METRES[metre][0]
    return rework.ThemeRule([MINOR.chord(figure) for figure in figures], MINOR.scale, beats, metre)


def _sound(mended: rework.Mended, rule: rework.ThemeRule) -> None:
    """The composer's rule, note by note: a note longer than a beat or on a strong beat is on its chord; any other off it passes or
    turns; no note three times running."""
    line = mended.notes
    ons = [rule.on(start, step) for start, _, step in line]
    for index, (start, length, step) in enumerate(line):
        if not ons[index]:
            assert not rule.must(start, length), start
            assert rule.figure(line, ons, index), start
        if index >= 2:
            assert not line[index - 2][2] == line[index - 1][2] == step, start


def test_a_long_or_strong_note_off_its_chord_moves_to_the_nearest_note_of_it_by_step():
    rule = _rule(["1", "1"])
    tune = [(0.0, 1.0, 0), (1.0, 1.0, 2), (2.0, 2.0, 3), (4.0, 4.0, 4)]
    mended = rework.put_right(tune, rule)
    assert [(start, length) for start, length, _ in mended.notes] == [(start, length) for start, length, _ in tune]
    assert mended.moved == 1 and len(mended.moves) == 1
    start, was, now, why = mended.moves[0]
    assert start == 2.0 and was == 3 and abs(now - was) == 1 and why == rework.ON_CHORD
    _sound(mended, rule)


def test_a_passing_note_and_a_neighbour_stay_where_they_are():
    rule = _rule(["1", "1"])
    tune = [(0.0, 1.0, 0), (1.0, 1.0, 1), (2.0, 1.0, 2), (3.0, 0.5, 3), (3.5, 0.5, 2), (4.0, 4.0, 4)]
    mended = rework.put_right(tune, rule)
    assert mended.notes == tune and mended.moved == 0 and mended.moves == []


def test_a_quick_note_that_neither_passes_nor_turns_goes_on_to_the_chord():
    rule = _rule(["1", "1"])
    tune = [(0.0, 1.0, 4), (1.0, 1.0, 1), (2.0, 2.0, 2), (4.0, 4.0, 0)]          # (a leap down to a note off the chord, on a weak beat)
    mended = rework.put_right(tune, rule)
    assert mended.moved == 1 and mended.moves[0][0] == 1.0 and mended.moves[0][3] == rework.NO_FIGURE
    _sound(mended, rule)


def test_no_note_is_said_three_times_running():
    rule = _rule(["1", "1"])
    tune = [(0.0, 1.0, 2), (1.0, 1.0, 2), (2.0, 2.0, 2), (4.0, 4.0, 0)]
    mended = rework.put_right(tune, rule)
    assert mended.moved == 1 and "three times running" in mended.moves[0][3]
    _sound(mended, rule)


def test_the_notes_on_the_beats_are_mended_first_and_the_quick_ones_then_pass_as_they_are():
    """The old writer's motif said over another chord (bar 3 of Downpour Run, over VI): E F# G# G# G# F# had its notes on the beats
    off the chord, and its quick notes ran on from one to the next. Its G# on the third beat moved to A, they all pass: one note."""
    rule = _rule(["6", "6"])
    tune = [(0.0, 0.75, 2), (0.75, 0.25, 3), (1.0, 1.0, 4), (2.0, 0.75, 4), (2.75, 0.25, 4), (3.0, 1.0, 3), (4.0, 4.0, 2)]
    mended = rework.put_right(tune, rule)
    assert mended.moved == 1 and mended.moves[0][:3] == (2.0, 4, 5)
    _sound(mended, rule)


# ---------------------------------------------------------------------------------------------------------------------
# The rework
# ---------------------------------------------------------------------------------------------------------------------
def test_the_tunes_keep_their_rhythm_and_their_line_and_every_moved_note_is_counted(reworks):
    for name, (fam, old, made) in reworks.items():
        for whose in ("first", "second"):
            before, mended = made.before[whose], made.mended[whose]
            assert [(start, length) for start, length, _ in mended.notes] == [(start, length) for start, length, _ in before], (name, whose)
            changed = [index for index, (a, b) in enumerate(zip(before, mended.notes)) if a[2] != b[2]]
            assert mended.moved == len(changed) == len(mended.moves), (name, whose)
            assert all(abs(after - was) <= 3 for _, was, after, _ in mended.moves), (name, whose)
            _sound(mended, rework.ThemeRule(made.made.chords[whose], made.made.scale, fam.beats, fam.metre))
            # The line's ups and downs: kept from each note to the next wherever neither moved, and three in four of all of them.
            kept = 0
            for index in range(1, len(before)):
                then = (before[index][2] > before[index - 1][2]) - (before[index][2] < before[index - 1][2])
                now = (mended.notes[index][2] > mended.notes[index - 1][2]) - (mended.notes[index][2] < mended.notes[index - 1][2])
                if index not in changed and index - 1 not in changed:
                    assert then == now
                kept += then == now
            assert kept >= 0.75 * (len(before) - 1), (name, whose, kept, len(before))


def test_the_family_the_take_and_the_title_are_kept(reworks):
    for name, (fam, old, made) in reworks.items():
        new = made.sheet
        assert (new.style, new.family, new.take, new.tempo, new.beats) == (old.style, old.family, old.take, old.tempo, old.beats), name
        assert [(each["story"], each["part"], each["first"], each["bars"], each["key"], each["chords"]) for each in new.form] == \
            [(each["story"], each["part"], each["first"], each["bars"], each["key"], each["chords"]) for each in old.form], name
        copy = Sheet.from_dict(old.to_dict())
        made.lay_on(copy)
        assert copy.title == old.title and copy.history == old.history and copy.parts is new.parts, name


def test_everything_else_is_written_anew_around_the_tunes(reworks):
    """The theme's singer sings the tune put right, note for note, where it is first said; the lines under the tunes are the
    composer's, written against them; every player is in its range; and the sheet says the composer wrote it, as a rework."""
    for name, (fam, old, made) in reworks.items():
        song, new = made.song, made.sheet
        assert new.about["writer"] == {"name": "compose", "edition": arrange.EDITION, "rework": old.revision + 1}, name
        assert made.made.first.notes and [(start, length, step) for start, length, step, _ in made.made.first.notes] == made.mended["first"].notes
        section, first, key, chords = next(each for each in song.spans if each[0].whose == "first" and each[0].like in arrange.THEMATIC)
        singer = song.cast.tune["first"]
        span = (first - 0.12, first + fam.period * fam.beats - 0.12)         # (each note played a few milliseconds early or late)
        sung = sorted((note for note in song.voices["lead"][singer.played].notes if span[0] <= note.start < span[1]), key=lambda note: note.start)
        if section.sings not in ("call", "solo", "rest"):
            wanted = [key.pitch(step, 60, material.chord_under(chords, fam.beats, start)) % 12 for start, _, step in made.mended["first"].notes]
            assert [note.pitch % 12 for note in sung] == wanted, name
        assert any(role == "counter" for role in song.roles.values()) or name == "band", name
        assert any(voice.notes for voice in song.voices["bass"].values()) and any(voice.notes for voice in song.voices["drums"].values()), name
        for (channel, part), role in song.roles.items():            # (the composer's own players: the desk stacks its own on after)
            voice = song.voices[channel][part]
            if voice.notes and not voice.drums:
                inst = reach(voice.instrument, voice.instrument)
                assert all(inst.low <= note.pitch <= inst.high for note in voice.notes), (name, part)
        olds = {(channel, part) for channel, parts in old.parts.items() for part in parts}
        assert {(channel, part) for channel, parts in new.parts.items() for part in parts} != olds, name


def test_a_bands_second_riff_follows_the_old_tunes_not_the_ones_drawn_and_set_aside(reworks):
    """A heavy band's second theme has a riff of its own (the composer's edition 2), and in a rework it is drawn for the old
    tunes: busier where the old second theme is the broader, struck an octave up the neck where the old second theme lies
    over the first."""
    fam, old, made = reworks["band"]
    riff = made.made.riff
    assert riff is not None, "%s: the band's family plays no riff (the test wants one that does)" % fam.name
    lower = made.made.lower
    assert lower == (statistics.median(made.read["second"].pitches) < statistics.median(made.read["first"].pitches))
    busier = rework.density(made.mended["second"].notes) < rework.density(made.mended["first"].notes)
    wanted = accompany.second_riff(composed.stream(fam, old.take, "second riff"), riff, busier=busier, higher=not lower)
    assert made.made.riffs == {"first": riff, "second": wanted}
    assert made.made.riffs["second"].lift == (0 if lower else 12)


def test_a_rework_refuses_what_is_not_an_old_song(families, monkeypatch):
    fam = families["orchestra"]
    monkeypatch.delenv("FREEROCK_COMPOSER", raising=False)
    new = build.write(fam, 1)
    with pytest.raises(ValueError, match="written by the composer already"):
        rework.Rework(new)
    moved = Sheet.from_dict(json.loads(json.dumps(_old(fam).to_dict())))
    moved.tempo += 1.0
    with pytest.raises(ValueError, match="not as its family is planned now"):
        rework.Rework(moved)


# ---------------------------------------------------------------------------------------------------------------------
# Through tools/revise.py: a revision beside the old, performed by the next lane
# ---------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def var(tmp_path, monkeypatch):
    monkeypatch.setattr(sheets, "VAR", tmp_path)
    return tmp_path


def _staged(var: Path, old: Sheet) -> Path:
    folder = var / "studio" / old.style / old.family / str(old.take)
    folder.mkdir(parents=True)
    old.save(folder / "sheet.json")
    (folder / "track.json").write_text(json.dumps({"title": old.title}), encoding="utf-8")
    for channel in ("lead", "rhythm"):
        (folder / (channel + ".flac")).write_bytes(b"as it was: " + channel.encode())
    return folder


def test_a_rework_through_revise_later_is_a_revision_beside_the_old_that_the_next_lane_performs(var, reworks, monkeypatch, capsys):
    fam, old, made = reworks["three"]
    folder = _staged(var, old)
    track = "%s/%s/%d" % (old.style, old.family, old.take)
    tool = _tool("revise")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    why = "one old song for every four new ones"
    assert tool.main([track, "--recipe", str(REPO / "tools" / "rework.py"), "--why", why, "--later"]) == 0
    said = capsys.readouterr().out
    assert "revision 2: reworked by the composer" in said and "the next list that comes to it performs it" in said
    kept = var / "studio-demo" / "before-revise" / track
    assert (kept / "lead.flac").read_bytes() == b"as it was: lead" and json.loads((kept / "sheet.json").read_text(encoding="utf-8"))["history"][-1]["by"] == "the writer"
    now = sheets.revised_of(old.style, old.family, old.take)
    assert now is not None and now.revision == 2 and now.title == old.title
    assert now.about["writer"] == {"name": "compose", "edition": arrange.EDITION, "rework": 2}
    entry = now.history[-1]
    assert entry["by"] == "the musician" and entry["why"] == why and entry["what"].startswith("reworked by the composer")
    assert "%d of its %d notes moved" % (made.mended["first"].moved, len(made.mended["first"].notes)) in entry["what"]
    assert now.to_dict()["parts"] == made.sheet.to_dict()["parts"]                     # (the same rework, whoever asks)
    # The next lane that lists the take performs the reworked sheet, and writes no new first draft over it.
    performed = []
    monkeypatch.setattr(build, "perform", lambda sheet: performed.append(sheet) or {"title": sheet.title})
    monkeypatch.setattr(build, "write", lambda fam, take, written=None: pytest.fail("a first draft written over a revised song"))
    build.stage(fam, old.take)
    assert len(performed) == 1 and performed[0].about["writer"]["rework"] == 2
    # And the take of before comes back whole.
    assert tool.main([track, "--back"]) == 0 and sheets.revised_of(old.style, old.family, old.take) is None
    assert (folder / "lead.flac").read_bytes() == b"as it was: lead"


def test_the_recipe_is_the_rework_and_its_why_is_the_owners_rule_where_none_is_given(reworks):
    fam, old, made = reworks["orchestra"]
    recipe = _tool("rework")
    sheet = Sheet.from_dict(old.to_dict())
    what, why = recipe.revise(sheet)
    assert what == made.what and "4 new songs for every old one" in why
    assert sheet.to_dict()["parts"] == made.sheet.to_dict()["parts"] and sheet.history == old.history


# ---------------------------------------------------------------------------------------------------------------------
# House
# ---------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def house_reworks():
    """Two House songs as the old writer writes them, a sung hook's and a riff's (night-09 and storm-06), and their reworks."""
    pytest.importorskip("numba")
    from freerock.studio import club, house
    out = {}
    for name in ("night-09", "storm-06"):
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("FREEROCK_HOUSE_COMPOSER", "old")
            old = Sheet.from_dict(json.loads(json.dumps(club.write(name, 1).to_dict())))
        fam = house.family(name)
        with house.at(fam.bpm):
            drawn = house.Take(fam, 1)
        out[name] = (fam, old, drawn, rework.HouseRework(old))
    return out


def test_a_house_songs_hook_is_read_as_the_old_writer_wrote_it_put_right_and_made_into_its_phrases(house_reworks):
    from freerock.studio.compose.house import arrange as house_arrange
    from freerock.studio.compose.house import material as hooks
    for name, (fam, old, drawn, made) in house_reworks.items():
        assert made.read.notes == [(int(tone.at), int(tone.length), tone.degree) for tone in drawn.tune.idea], name
        assert made.kind == ("riff" if drawn.tune.riff else "sung"), name
        assert [(at, length) for at, length, _ in made.mended.notes] == [(at, length) for at, length, _ in made.read.notes], name
        rule = rework.HookRule(made.loop.chords(0, 2), made.loop, hooks.MANNERS.get(made.kind, hooks.SUNG))
        assert rule.left(made.mended.notes) == [], name
        assert [(at, length, step) for at, length, step, _ in made.hook.statement] == made.mended.notes, name
        assert made.mended.moved == sum(1 for a, b in zip(made.read.notes, made.mended.notes) if a[2] != b[2]), name
        new = made.sheet
        assert new.about["writer"] == {"name": "compose", "edition": house_arrange.EDITION, "rework": 2}, name
        assert [(each["story"], each["first"], each["bars"]) for each in new.form] == [(each["story"], each["first"], each["bars"]) for each in old.form]
        # The drop's big lead says the hook where the drop begins: its pitch classes, note for note.
        drop = next(each for each in new.form if each["story"] == "moment")
        big = made.song.players["big"]
        said = sorted((note for voice in new.parts["lead"].values() if voice.instrument == big for note in voice.notes
                       if drop["first"] * 4.0 - EPS <= note.start < drop["first"] * 4.0 + 8.0 - EPS), key=lambda note: note.start)
        assert [note.pitch % 12 for note in said] == [made.loop.pitch(step) % 12 for _, _, step in made.mended.notes], name


# ---------------------------------------------------------------------------------------------------------------------
# Which old songs first
# ---------------------------------------------------------------------------------------------------------------------
def _write_take(var: Path, fam, take: int, when: str, writer: dict | None = None, tempo: float | None = None, sheet: bool = True) -> str:
    style = "house" if not hasattr(fam, "character") else fam.character.style
    folder = var / "studio" / style / fam.name / str(take)
    folder.mkdir(parents=True)
    (folder / "track.json").write_text(json.dumps({"title": "Song"}), encoding="utf-8")
    if sheet:
        if style == "house":
            form, first = [], 0
            for part, bars in fam.story:
                form.append({"story": part, "first": first, "bars": bars})
                first += bars
            beats = 4.0
        else:
            form = [{"story": section.story, "part": section.part, "first": bar, "bars": section.bars, "key": key.name, "chords": list(section.chords)}
                    for section, bar, key in rework.spans_of(fam)]
            beats = fam.beats
        about = {"writer": writer} if writer else {}
        data = {"sheet": 1, "style": style, "family": fam.name, "take": take, "title": "%s %d" % (fam.name, take), "tempo": tempo or fam.bpm,
                "beats": beats, "form": form, "about": about, "parts": {}, "airs": [],
                "history": [{"revision": 1, "when": when, "by": "the writer", "what": "the first draft", "why": "written"}]}
        (folder / "sheet.json").write_text(json.dumps(data), encoding="utf-8")
    return "%s/%s/%d" % (style, fam.name, take)


def test_the_chooser_offers_the_evening_of_24_november_first_then_the_most_heard_and_leaves_out_what_it_must(tmp_path):
    from freerock.studio import house
    chooser = _tool("rework_next")
    plan = [fam for fam, _ in build.plan()]
    knights = [fam for fam in plan if fam.character.style == "knight" and fam.metre == "4/4" and fam.key.mode in material.DARK][:3]
    barred = next(fam for fam in plan if fam.character.style == "knight" and (fam.metre != "4/4" or fam.key.mode not in material.DARK))
    early, late = "2026-11-21T10:00:00", "2026-11-30T10:00:00"
    a1 = _write_take(tmp_path, knights[0], 1, early)
    a2 = _write_take(tmp_path, knights[0], 2, early)
    b1 = _write_take(tmp_path, knights[1], 1, early)
    c1 = _write_take(tmp_path, knights[2], 1, late)
    c2 = _write_take(tmp_path, knights[2], 2, late)
    c3 = _write_take(tmp_path, knights[2], 3, late)
    bad = _write_take(tmp_path, knights[1], 2, early)
    resting_bad = _write_take(tmp_path, knights[1], 3, early)
    _write_take(tmp_path, knights[1], 4, early, sheet=False)
    _write_take(tmp_path, knights[1], 5, early, writer={"name": "compose", "edition": 1})
    _write_take(tmp_path, knights[1], 6, early, writer={"name": "compose", "edition": 1, "rework": 2})
    _write_take(tmp_path, knights[1], 7, early, tempo=knights[1].bpm + 1.0)
    _write_take(tmp_path, barred, 1, early)
    (tmp_path / "studio" / "knight" / "resting.txt").write_text("# resting\n%s/3 [bad] the owner's Bad\n" % knights[1].name, encoding="utf-8")
    (tmp_path / "log").mkdir()
    (tmp_path / "log" / "verdicts.jsonl").write_text("\n".join(json.dumps({"verdict": verdict, "track": track}) for verdict, track in (
        ("bad", bad), ("bad", c3), ("clear", c3), ("good", a1))) + "\n", encoding="utf-8")
    with sqlite3.connect(tmp_path / "plays.sqlite3") as db:
        db.execute("create table parts (style text, track text, place integer, channel text, tier integer, stretch integer, plays integer, last real)")
        for track, plays in ((a1, 3), (a2, 9), (b1, 5), (c2, 4)):
            db.executemany("insert into parts values (?, ?, ?, ?, 1, 0, ?, 0)", [("knight", track, place, "lead", plays) for place in range(2)]
                           + [("knight", track, 0, "bass", 50)])
    found, left = chooser.offered(tmp_path, "knight", rework.planned)
    # The evening's first, the most heard first and a family's second take after the others' first; then those heard; then the rest.
    assert [old.track for old in found] == [a2, b1, a1, c2, c1, c3]
    assert [old.evening for old in found] == [True] * 3 + [False] * 3 and [old.plays for old in found] == [18, 10, 6, 8, 0, 0]
    assert dict(left) == {"no sheet (staged before sheets were kept)": 1, "the new composers' own": 1, "reworked already": 1,
                          "its family planned otherwise since (another metre or form)": 1, "a metre or a mode new music is not written in": 1,
                          "a standing Bad": 2}
    assert resting_bad not in [old.track for old in found] and bad not in [old.track for old in found]
    found, left = chooser.offered(tmp_path, "knight", rework.planned, any_mode=True)
    assert len(found) == 6 + (barred.metre in chooser.WRITES)
    # House: its dark families' songs, by the same order.
    dark = next(fam for fam in house.PLAN if fam.mode in material.DARK)
    light = next(fam for fam in house.PLAN if fam.mode not in material.DARK)
    h1 = _write_take(tmp_path, dark, 1, "2026-11-22T10:00:00")
    _write_take(tmp_path, light, 1, "2026-11-22T10:00:00")
    found, left = chooser.offered(tmp_path, "house", rework.planned)
    assert [old.track for old in found] == [h1] and found[0].evening and dict(left) == {"a metre or a mode new music is not written in": 1}


def test_the_chooser_refuses_verdicts_it_cannot_read(tmp_path):
    chooser = _tool("rework_next")
    (tmp_path / "log").mkdir()
    (tmp_path / "log" / "verdicts.jsonl").write_text('{"verdict": "bad", "track": "knight/a/1"}\nnot a verdict\n', encoding="utf-8")
    with pytest.raises(ValueError, match="cannot all be read"):
        chooser.bad_of(tmp_path)
