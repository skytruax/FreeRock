"""A song's music sheet revised (tools/revise.py), and a revised sheet kept: what a musician has changed in a song's sheet is what the song is
("remember your music sheets are your core principal and most important asset", 2026-11-18; the standing cycle's old songs,
2026-11-23), so a list that comes to the song again performs the sheet, not a new first draft."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from freerock.studio import build, orchestra, sheet as sheets
from freerock.studio.score import Note, Sheet, Voice

REPO = Path(__file__).resolve().parents[2]
TRACK = "knight/test-song-1/2"


def _tool():
    spec = importlib.util.spec_from_file_location("revise", REPO / "tools" / "revise.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sheet() -> Sheet:
    return Sheet(style="knight", family="test-song-1", take=2, title="Test Song", tempo=100.0, beats=4.0,
                 form=[{"story": "open", "first": 0, "bars": 4, "part": "open"}],
                 parts={"texture": {"harmonica": Voice(notes=[Note(0.0, 4.0, 72, 0.6), Note(4.0, 4.0, 79, 0.6)], instrument="harmonica")},
                        "lead": {"fiddle": Voice(notes=[Note(1.0, 1.0, 69, 0.5)], instrument="fiddle")}},
                 history=[{"revision": 1, "when": "2026-11-20T10:00:00", "by": "the writer", "what": "the first draft", "why": "written"}])


def _staged(var: Path) -> Path:
    folder = var / "studio" / "knight" / "test-song-1" / "2"
    folder.mkdir(parents=True)
    _sheet().save(folder / "sheet.json")
    (folder / "track.json").write_text(json.dumps({"title": "Test Song"}), encoding="utf-8")
    for channel in ("lead", "texture"):
        (folder / (channel + ".flac")).write_bytes(b"as it was: " + channel.encode())
    return folder


RECIPE = """def revise(sheet):
    for note in sheet.parts["texture"]["harmonica"].notes:
        note.loud = 0.4
    return "the pad softer", "the harmonica held it all through"
"""


@pytest.fixture
def var(tmp_path, monkeypatch):
    monkeypatch.setattr(sheets, "VAR", tmp_path)
    return tmp_path


def test_a_first_draft_is_written_again_and_a_revised_sheet_is_what_the_song_is(var):
    assert sheets.revised_of("knight", "test-song-1", 2) is None                  # no sheet
    folder = _staged(var)
    assert sheets.revised_of("knight", "test-song-1", 2) is None                  # a first draft
    sheet = Sheet.load(folder / "sheet.json")
    sheet.revised("a change", "a reason", by="the musician")
    sheet.save(folder / "sheet.json")
    kept = sheets.revised_of("knight", "test-song-1", 2)
    assert kept is not None and kept.revision == 2 and kept.history[-1]["by"] == "the musician"


def test_a_sheet_is_laid_out_as_a_part_chart_whatever_is_marked_on_it():
    """(2026-11-23: the harmonica's bends had been made an effect mark on the 22nd, and the sheet tool, which has a letter for each mark,
    could not be loaded from then on.)"""
    from freerock.studio import score
    sheet = _sheet()
    sheet.parts["texture"]["harmonica"].mark("bend", [(0.0, 0.0), (0.5, -1.0), (1.0, 0.0)])
    shown = sheets.show(sheet)
    assert "Test Song" in shown and "harmonica" in shown and "r1" in shown
    assert set(sheets.SHORT) == set(score.EFFECTS)


def test_a_list_that_comes_to_a_revised_song_performs_its_sheet(var, monkeypatch):
    folder = _staged(var)
    performed = []
    monkeypatch.setattr(build, "perform", lambda sheet: performed.append(sheet) or {"title": sheet.title})
    draft = _sheet()
    written = []
    monkeypatch.setattr(build, "write", lambda fam, take: written.append((fam.name, take)) or draft)
    fam = type("Family", (), {"name": "test-song-1", "character": type("Character", (), {"style": "knight"})})()
    build.stage(fam, 2)
    assert performed == [draft] and written == [("test-song-1", 2)]               # a first draft: written again, as ever
    sheet = Sheet.load(folder / "sheet.json")
    sheet.revised("a change", "a reason", by="the musician")
    sheet.save(folder / "sheet.json")
    build.stage(fam, 2)
    assert written == [("test-song-1", 2)] and performed[1].revision == 2        # the revised sheet, and no new draft written


def test_a_revision_is_said_before_it_is_made_and_dry_changes_nothing(var, tmp_path, monkeypatch, capsys):
    folder, tool = _staged(var), _tool()
    recipe = tmp_path / "softer.py"
    recipe.write_text(RECIPE, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed on a dry run"))
    before = (folder / "sheet.json").read_text(encoding="utf-8")
    assert tool.main([TRACK, "--recipe", str(recipe), "--dry"]) == 0
    said = capsys.readouterr().out
    assert "revision 2: the pad softer (the harmonica held it all through)" in said
    assert "texture: harmonica" in said and "2 notes at 0.60 -> 2 notes at 0.40" in said and "fiddle" not in said
    assert (folder / "sheet.json").read_text(encoding="utf-8") == before and not (var / "studio-demo").exists()
    unmoved = tmp_path / "nothing.py"
    unmoved.write_text("def revise(sheet):\n    return 'a', 'b'\n", encoding="utf-8")
    with pytest.raises(ValueError, match="changed nothing"):
        tool.main([TRACK, "--recipe", str(unmoved), "--dry"])


def test_a_revision_for_later_is_the_songs_sheet_and_is_performed_by_the_next_list_that_comes_to_it(var, tmp_path, monkeypatch, capsys):
    """(2026-11-23, night: a night's revisions were each performed on the two processors of the studies, the renders' six beside them.)"""
    folder, tool = _staged(var), _tool()
    recipe = tmp_path / "softer.py"
    recipe.write_text(RECIPE, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    assert tool.main([TRACK, "--recipe", str(recipe), "--later"]) == 0
    assert "the next list that comes to it performs it" in capsys.readouterr().out
    kept = var / "studio-demo" / "before-revise" / TRACK
    assert (kept / "lead.flac").read_bytes() == b"as it was: lead" == (folder / "lead.flac").read_bytes()
    assert json.loads((kept / "sheet.json").read_text(encoding="utf-8"))["history"][-1]["by"] == "the writer"
    now = sheets.revised_of("knight", "test-song-1", 2)
    assert now is not None and now.revision == 2 and {note.loud for note in now.parts["texture"]["harmonica"].notes} == {0.4}
    assert tool.main([TRACK, "--back"]) == 0 and sheets.revised_of("knight", "test-song-1", 2) is None


def test_a_performed_revision_keeps_the_take_of_before_and_can_be_put_back(var, tmp_path, monkeypatch, capsys):
    folder, tool = _staged(var), _tool()
    recipe = tmp_path / "softer.py"
    recipe.write_text(RECIPE, encoding="utf-8")

    def perform(sheet):
        (folder / "lead.flac").write_bytes(b"performed again")          # as the desk does: over the files it has
        sheet.save(folder / "sheet.json")
        return {"title": sheet.title, "seconds": 400, "problems": []}

    monkeypatch.setattr(tool.sheets, "perform", perform)
    monkeypatch.setattr("freerock.studio.reaper.configure", lambda: None)
    assert tool.main([TRACK, "--recipe", str(recipe)]) == 0
    assert "performed:" in capsys.readouterr().out
    kept = var / "studio-demo" / "before-revise" / TRACK
    assert (kept / "lead.flac").read_bytes() == b"as it was: lead" and (folder / "lead.flac").read_bytes() == b"performed again"
    now = Sheet.load(folder / "sheet.json")
    assert now.revision == 2 and {note.loud for note in now.parts["texture"]["harmonica"].notes} == {0.4}
    assert json.loads((kept / "sheet.json").read_text(encoding="utf-8"))["history"][-1]["by"] == "the writer"

    assert tool.main([TRACK, "--back"]) == 0
    back = Sheet.load(folder / "sheet.json")
    assert (folder / "lead.flac").read_bytes() == b"as it was: lead" and back.revision == 1
    assert not list(folder.glob("*.back"))
    with pytest.raises(FileNotFoundError):
        tool.main(["knight/no-such-song-1/1", "--back"])


def test_a_take_put_back_is_newer_than_any_reading_of_its_revision(var, tmp_path, monkeypatch):
    """(2026-11-28: the files put back keep their times, and the gate takes a reading as of a take while its track.json is older than the
    reading: a gate that read the revision as it went round would have had that reading stand for the take of before.)"""
    import datetime
    import os
    import time
    spec = importlib.util.spec_from_file_location("gate", REPO / "tools" / "gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    folder, tool = _staged(var), _tool()
    long_ago = time.time() - 3 * 86400
    os.utime(folder / "track.json", (long_ago, long_ago))                   # the take of before was performed days ago
    recipe = tmp_path / "softer.py"
    recipe.write_text(RECIPE, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    assert tool.main([TRACK, "--recipe", str(recipe), "--later"]) == 0
    kept = var / "studio-demo" / "before-revise" / TRACK
    assert abs((kept / "track.json").stat().st_mtime - long_ago) < 1        # kept as it was, its time with it
    revision_read = {"at": (datetime.datetime.now() - datetime.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M"), "folder": str(folder)}
    os.utime(folder / "track.json", (long_ago, long_ago))
    assert not gate.performed_since(revision_read)                           # (what the gate would have believed with the old times)
    assert tool.main([TRACK, "--back"]) == 0
    assert gate.performed_since(revision_read)                               # the take put back is read again, not given the revision's reading
    assert abs((kept / "track.json").stat().st_mtime - long_ago) < 1


def test_a_reading_begun_in_the_minute_a_take_is_put_back_does_not_stand_for_it(var, tmp_path, monkeypatch):
    """(2026-11-29: Poisoned Throne's revision was read by the night's gate from 05:07 to 05:09 and put back at 05:07:45 — a reading is
    dated by the minute, and the gate takes a take to be performed again only when its track.json is a minute newer than its reading — so
    the reading of the revision's recordings stood for the take put back.)"""
    import datetime
    spec = importlib.util.spec_from_file_location("gate", REPO / "tools" / "gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    folder, tool = _staged(var), _tool()
    recipe = tmp_path / "softer.py"
    recipe.write_text(RECIPE, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    assert tool.main([TRACK, "--recipe", str(recipe), "--later"]) == 0
    read_now = {"at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"), "folder": str(folder)}     # its recordings read this minute
    assert tool.main([TRACK, "--back"]) == 0
    assert gate.performed_since(read_now)                                    # put back after it: the gate reads the take again
    later = {"at": (datetime.datetime.now() + datetime.timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M"), "folder": str(folder)}
    assert not gate.performed_since(later)                                   # and a reading of it as it is put back stands


LOUDER = """def revise(sheet):
    for note in sheet.parts["lead"]["fiddle"].notes:
        note.loud = 0.9
    return "the fiddle louder", "it was under the pad"
"""


def _performing(folder: Path):
    """A desk that performs a sheet over the take's files, as the real one does: the recording says which revision it is of."""
    def perform(sheet):
        (folder / "lead.flac").write_bytes(b"revision %d performed" % sheet.revision)
        sheet.save(folder / "sheet.json")
        (folder / "track.json").write_text(json.dumps({"title": sheet.title, "revision": sheet.revision}), encoding="utf-8")
        return {"title": sheet.title, "seconds": 400, "problems": []}
    return perform


def test_every_revision_keeps_the_take_before_it_and_back_goes_one_revision_at_a_time(var, tmp_path, monkeypatch, capsys):
    """(2026-12-04, the audit: the take of before was kept only when none was kept yet, so after a second revision of a song whose first
    was kept, --back restored the take from before the FIRST, and the kept revision was gone: Smoking Crown II, 1 December.) Every revision
    keeps the take as it stands before it: the first where it has always been, each later one beside it in r<the revision its sheet
    holds>; --back puts back the take from before the last revision that stands, says which, and run again goes one further."""
    folder, tool = _staged(var), _tool()
    softer, louder = tmp_path / "softer.py", tmp_path / "louder.py"
    softer.write_text(RECIPE, encoding="utf-8")
    louder.write_text(LOUDER, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", _performing(folder))
    monkeypatch.setattr("freerock.studio.reaper.configure", lambda: None)
    kept = var / "studio-demo" / "before-revise" / TRACK
    assert tool.main([TRACK, "--recipe", str(softer)]) == 0                  # revision 2, and it is kept (nothing puts it back)
    assert tool.main([TRACK, "--recipe", str(louder)]) == 0                  # revision 3
    assert Sheet.load(folder / "sheet.json").revision == 3 and (folder / "lead.flac").read_bytes() == b"revision 3 performed"
    assert (kept / "lead.flac").read_bytes() == b"as it was: lead" and Sheet.load(kept / "sheet.json").revision == 1      # the first, where it was
    assert (kept / "r2" / "lead.flac").read_bytes() == b"revision 2 performed" and Sheet.load(kept / "r2" / "sheet.json").revision == 2
    assert (kept / "r2" / "texture.flac").read_bytes() == b"as it was: texture" and (kept / "r2" / "track.json").is_file()   # whole
    capsys.readouterr()

    assert tool.main([TRACK, "--back"]) == 0                                 # the take of before the LAST revision: the kept one
    back = Sheet.load(folder / "sheet.json")
    assert back.revision == 2 and (folder / "lead.flac").read_bytes() == b"revision 2 performed"
    assert {note.loud for note in back.parts["texture"]["harmonica"].notes} == {0.4} and back.parts["lead"]["fiddle"].notes[0].loud == 0.5
    assert "revision 2 of its sheet is back" in capsys.readouterr().out
    assert tool.main([TRACK, "--back"]) == 0                                 # again: one further
    assert Sheet.load(folder / "sheet.json").revision == 1 and (folder / "lead.flac").read_bytes() == b"as it was: lead"
    assert "revision 1 of its sheet is back" in capsys.readouterr().out
    with pytest.raises(FileNotFoundError, match="Nothing is kept from before revision 1"):
        tool.main([TRACK, "--back"])                                         # and no further: said, and nothing changed
    assert (folder / "lead.flac").read_bytes() == b"as it was: lead" and not list(folder.glob("*.back"))
    # Nothing that was kept is gone, and the revisions put back are kept too: a song is changed only beside itself.
    assert (kept / "lead.flac").read_bytes() == b"as it was: lead" and (kept / "r2" / "lead.flac").read_bytes() == b"revision 2 performed"
    assert (kept / "r3" / "lead.flac").read_bytes() == b"revision 3 performed" and Sheet.load(kept / "r3" / "sheet.json").revision == 3
    assert sorted(path.name for path in kept.iterdir() if path.is_dir()) == ["r2", "r3"]


def test_a_take_kept_already_is_not_kept_twice_and_one_performed_again_since_is_kept_beside_it(var, tmp_path, monkeypatch, capsys):
    """A song put back and revised again stands as the take it was put back from: that is kept already. One performed again in between (a
    lane writes a first draft again) is another take of the same revision, kept beside the first (r1), and it is the one --back returns to."""
    folder, tool = _staged(var), _tool()
    softer, louder = tmp_path / "softer.py", tmp_path / "louder.py"
    softer.write_text(RECIPE, encoding="utf-8")
    louder.write_text(LOUDER, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    kept = var / "studio-demo" / "before-revise" / TRACK
    assert tool.main([TRACK, "--recipe", str(softer), "--later"]) == 0 and tool.main([TRACK, "--back"]) == 0
    assert tool.main([TRACK, "--recipe", str(louder), "--later"]) == 0       # revised again from the take it was put back to
    assert not (kept / "r1").exists() and (kept / "lead.flac").read_bytes() == b"as it was: lead"
    assert tool.main([TRACK, "--back"]) == 0
    (folder / "lead.flac").write_bytes(b"the first draft performed again")  # by a lane, between the two revisions
    assert tool.main([TRACK, "--recipe", str(softer), "--later"]) == 0
    assert (kept / "r1" / "lead.flac").read_bytes() == b"the first draft performed again" and (kept / "lead.flac").read_bytes() == b"as it was: lead"
    (folder / "lead.flac").write_bytes(b"revision 2 performed")
    capsys.readouterr()
    assert tool.main([TRACK, "--back"]) == 0
    assert (folder / "lead.flac").read_bytes() == b"the first draft performed again" and Sheet.load(folder / "sheet.json").revision == 1
    assert "revision 1 of its sheet is back" in capsys.readouterr().out
    # Each revision put back was kept as it stood, a second and third of revision 2 beside the first.
    assert sorted(path.name for path in kept.iterdir() if path.is_dir()) == ["r1", "r2", "r2-2", "r2-3"]
    assert (kept / "r2-3" / "lead.flac").read_bytes() == b"revision 2 performed"


def test_a_take_kept_before_this_with_its_revisions_between_not_kept_is_put_back_and_it_is_said(var, tmp_path, monkeypatch, capsys):
    """What is on the drive from before 2026-12-04: one take kept, in the song's own folder, and a sheet two revisions on (the take of
    the revision between was never kept). --back puts the one kept back, as it did, and says what was not kept. An older song kept with
    no sheet (three were, on 24 November) is put back too."""
    folder, tool = _staged(var), _tool()
    kept = var / "studio-demo" / "before-revise" / TRACK
    kept.mkdir(parents=True)
    for name in ("sheet.json", "track.json", "lead.flac", "texture.flac"):
        (kept / name).write_bytes((folder / name).read_bytes())
    sheet = Sheet.load(folder / "sheet.json")
    for what in ("a change", "another"):
        sheet.revised(what, "a reason", by="the musician")
    sheet.save(folder / "sheet.json")
    (folder / "lead.flac").write_bytes(b"revision 3 performed")
    assert tool.main([TRACK, "--back"]) == 0
    said = capsys.readouterr().out
    assert "revision 1 of its sheet is back" in said and "revision 2 was not kept" in said
    assert Sheet.load(folder / "sheet.json").revision == 1 and (folder / "lead.flac").read_bytes() == b"as it was: lead"
    assert (kept / "r3" / "lead.flac").read_bytes() == b"revision 3 performed"            # what was put back from
    old = var / "studio" / "warcraft" / "old-song-1" / "1"
    old.mkdir(parents=True)
    was = var / "studio-demo" / "before-revise" / "warcraft" / "old-song-1" / "1"
    was.mkdir(parents=True)
    for folder_, said_ in ((old, b"levelled since"), (was, b"as it was")):
        (folder_ / "lead.flac").write_bytes(said_)
        (folder_ / "track.json").write_text("{}", encoding="utf-8")
    assert tool.main(["warcraft/old-song-1/1", "--back"]) == 0
    assert (old / "lead.flac").read_bytes() == b"as it was" and "kept with no sheet" in capsys.readouterr().out
    assert (was / "r0" / "lead.flac").read_bytes() == b"levelled since"
    assert tool.main(["warcraft/old-song-1/1", "--back"]) == 0                           # again: it stands as that take, not the one put back from
    assert (old / "lead.flac").read_bytes() == b"as it was" and not (was / "r0-2").exists()
    assert "nothing to put back" in capsys.readouterr().out


def test_a_take_whose_sheet_differs_within_its_size_and_time_is_not_taken_for_the_one_kept(var, tmp_path, monkeypatch):
    """A recording is told from its kept copy by its size and time, and read only where those differ: it is hundreds of megabytes. A sheet
    is always read: a revision can leave its size as it was (a note a step up), and a drive that keeps time to the second its time."""
    import os
    folder, tool = _staged(var), _tool()
    softer = tmp_path / "softer.py"
    softer.write_text(RECIPE, encoding="utf-8")
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    kept = var / "studio-demo" / "before-revise" / TRACK
    assert tool.main([TRACK, "--recipe", str(softer), "--later"]) == 0 and tool.main([TRACK, "--back"]) == 0
    assert tool.same(folder, kept)
    was = (folder / "sheet.json").read_text(encoding="utf-8")
    (folder / "sheet.json").write_text(was.replace("Test Song", "Test Sing"), encoding="utf-8")       # another sheet, of the same size
    times = (kept / "sheet.json").stat()
    os.utime(folder / "sheet.json", ns=(times.st_atime_ns, times.st_mtime_ns))                         # and the same time
    assert (folder / "sheet.json").stat().st_size == times.st_size and not tool.same(folder, kept)
    assert tool.main([TRACK, "--recipe", str(softer), "--later"]) == 0
    assert json.loads((kept / "r1" / "sheet.json").read_text(encoding="utf-8"))["title"] == "Test Sing"
    assert json.loads((kept / "sheet.json").read_text(encoding="utf-8"))["title"] == "Test Song"


HYMN = "warcraft/test-hymn-1/1"


def _hymn(var: Path) -> Path:
    """A choir carrying the tune (eight notes, middle G4) over an oboe's one, and the violins' pad, whose first note is the choir's first an
    octave up."""
    folder = var / "studio" / "warcraft" / "test-hymn-1" / "1"
    folder.mkdir(parents=True)
    choir = Voice(notes=[Note(float(beat), 1.0, 66 + beat % 3, 0.6) for beat in range(8)], instrument="choir")
    sheet = Sheet(style="warcraft", family="test-hymn-1", take=1, title="Test Hymn", tempo=90.0, beats=4.0,
                  form=[{"story": "open", "first": 0, "bars": 2, "part": "open"}],
                  parts={"lead": {"choir": choir, "oboe": Voice(notes=[Note(0.5, 0.5, 72, 0.5)], instrument="oboe")},
                         "texture": {"violins": Voice(notes=[Note(0.0, 1.0, 78, 0.4), Note(0.0, 4.0, 62, 0.4)], instrument="violins")}},
                  history=[{"revision": 1, "when": "2026-11-20T10:00:00", "by": "the writer", "what": "the first draft", "why": "written"}])
    sheet.save(folder / "sheet.json")
    (folder / "track.json").write_text(json.dumps({"title": "Test Hymn"}), encoding="utf-8")
    return folder


def test_the_tune_is_given_to_another_instrument_by_the_octave_nearest_its_home(var):
    """The proven move (28 November: a Warcraft choir carrying the tune, given to the violins, rose in 13 songs of 14), from the repository
    and not a scratch recipe: the busiest lead voice's notes to the instrument, by the octave that puts its middle nearest that instrument's
    home (G4 to the violins' D5: one up), the same note the violins already played with it played once, nothing else changed."""
    _hymn(var)
    tool = _tool()
    sheet, what, why, moved = tool.revised(HYMN, tool.swap_of("choir", "violins", why="Test Hymn, 2.60/2.55: the choir sang it"))
    tune = sheet.parts["lead"]["choir"]
    assert tune.instrument == "violins" and [note.pitch for note in tune.notes] == [78 + beat % 3 for beat in range(8)]
    assert [(note.start, note.length, note.pitch) for note in sheet.parts["texture"]["violins"].notes] == [(0.0, 4.0, 62)]   # the held note stays
    assert [note.pitch for note in sheet.parts["lead"]["oboe"].notes] == [72]
    assert what == "its tune (choir) given from choir, 66-68, middle 67, to violins, 78-80, middle 79; 1 notes another violins already played with it played once"
    assert why == "Test Hymn, 2.60/2.55: the choir sang it" and sheet.history[-1]["what"] == what
    down = tool.revised(HYMN, tool.swap_of("choir", "violins", octaves=0, why="x"))[0]                         # or by the octaves said
    assert [note.pitch for note in down.parts["lead"]["choir"].notes][:3] == [66, 67, 68]


def test_a_tune_is_not_given_away_by_a_voice_that_does_not_carry_it_nor_where_it_does_not_fit(var):
    _hymn(var)
    tool = _tool()
    with pytest.raises(ValueError, match="the busiest lead voice is 'choir', not 'oboe'"):
        tool.revised(HYMN, tool.swap_of("oboe", "violins", why="x"))
    with pytest.raises(ValueError, match="no lead voice 'harp'"):
        tool.revised(HYMN, tool.swap_of("harp", "violins", why="x"))
    with pytest.raises(ValueError, match="8 of 8 notes would need an octave to fit violins's 55-96"):
        tool.revised(HYMN, tool.swap_of("choir", "violins", octaves=3, why="x"))
    with pytest.raises(KeyError):
        tool.swap_of("choir", "kazoo")
    assert json.loads((var / "studio" / "warcraft" / "test-hymn-1" / "1" / "sheet.json").read_text(encoding="utf-8"))["parts"]["lead"]["choir"]["instrument"] == "choir"


def test_a_swap_from_the_command_line_says_why_and_keeps_the_take_of_before(var, monkeypatch, capsys):
    folder = _hymn(var)
    tool = _tool()
    with pytest.raises(SystemExit):
        tool.main([HYMN, "--swap", "choir", "violins", "--later"])                       # (why this song, for its sheet's history)
    with pytest.raises(SystemExit):
        tool.main([HYMN, "--swap", "choir", "violins", "--why", "x", "--recipe", "r.py"])  # one change at a time
    monkeypatch.setattr(tool.sheets, "perform", lambda sheet: pytest.fail("performed at once"))
    assert tool.main([HYMN, "--swap", "choir", "violins", "--why", "Test Hymn, 2.60/2.55", "--later"]) == 0
    assert "its tune (choir) given from choir" in capsys.readouterr().out
    saved = json.loads((folder / "sheet.json").read_text(encoding="utf-8"))
    assert saved["parts"]["lead"]["choir"]["instrument"] == "violins" and saved["history"][-1]["why"] == "Test Hymn, 2.60/2.55"
    assert json.loads((var / "studio-demo" / "before-revise" / HYMN / "sheet.json").read_text(encoding="utf-8"))["parts"]["lead"]["choir"]["instrument"] == "choir"


def test_an_older_song_staged_before_its_sheet_was_kept_is_not_performed_over(var, monkeypatch):
    """(2026-12-01: Cliff Coast II's take 2, staged on 19 November with no sheet, had a new first draft performed over it by the night lane.)"""
    folder = var / "studio" / "knight" / "test-song-1" / "2"
    folder.mkdir(parents=True)
    (folder / "track.json").write_text(json.dumps({"title": "Test Song"}), encoding="utf-8")
    monkeypatch.setattr(build, "perform", lambda sheet: pytest.fail("performed over an older song"))
    monkeypatch.setattr(build, "write", lambda fam, take: _sheet())
    fam = type("Family", (), {"name": "test-song-1", "character": type("Character", (), {"style": "knight"})})()
    with pytest.raises(FileExistsError, match="an older song staged before its sheet was kept"):
        build.stage(fam, 2)
    assert not (folder / "sheet.json").exists()
