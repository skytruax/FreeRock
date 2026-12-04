"""The night's further takes (tools/next_takes.py): a family whose take passed the gate, as it stands, has its next take made by the house's
own players; a held family, one whose next take would be a band's, and a reading of a take as it no longer is say nothing; nor does a
family a new song may not be written in (its metre, its mode)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from freerock.studio import build, orchestra

REPO = Path(__file__).resolve().parents[2]
DARK = ("minor", "dorian", "phrygian", "phrygian dominant")


def _own(take: int, style: str = "knight") -> list:
    """The style's families whose take of that number is the house's own players', by name."""
    return sorted((fam for fam, _ in build.plan() if fam.character.style == style and not orchestra.band_of(fam, take)), key=lambda fam: fam.name)


def _new(take: int) -> list:
    """Of those, Knight Rock's that a new song may be written in: in 4/4 and a dark mode."""
    return [fam for fam in _own(take) if fam.metre == "4/4" and fam.key.mode in DARK]


def _tool():
    sys.modules.pop("gate", None)                      # (the tool imports the gate's by name from its own folder)
    spec = importlib.util.spec_from_file_location("next_takes", REPO / "tools" / "next_takes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(take: str, score: float, folder: Path, label: str = "gate-x", at: str = "2099-01-01T00:00", style: str = "knight") -> dict:
    return {"label": label, "style": style, "take": take, "title": take, "folder": str(folder), "at": at,
            "songeval": {axis: score for axis in ("Coherence", "Musicality", "Memorability", "Clarity", "Naturalness")}}


def _staged(stage: Path, family: str, take: int, revised: str = "2000-01-01T00:00") -> Path:
    folder = stage / family / str(take)
    folder.mkdir(parents=True)
    (folder / "sheet.json").write_text(json.dumps({"history": [{"when": revised, "what": "the first draft"}]}), encoding="utf-8")
    (folder / "track.json").write_text("{}", encoding="utf-8")
    return folder


def test_a_family_that_passed_has_its_next_take_made_by_the_houses_own_players(tmp_path, capsys):
    tool = _tool()
    own = _new(2)
    passed, held, full, revised, performed = (fam.name for fam in own[:5])
    stage = tmp_path / "studio" / "knight"
    rows = [_row("liked-%d/1" % n, 3.0 + n / 10, stage / ("liked-%d" % n) / "1", label="watch") for n in range(8)]     # the bar: 3.175
    rows.append(_row(passed + "/1", 3.5, _staged(stage, passed, 1)))
    rows.append(_row(held + "/1", 2.0, _staged(stage, held, 1)))
    for take in range(1, orchestra.COVERS_FROM):
        rows.append(_row("%s/%d" % (full, take), 3.5, _staged(stage, full, take)))                # its next take would be another band's
    rows.append(_row(revised + "/1", 3.5, _staged(stage, revised, 1, revised="2099-06-01T00:00")))  # its sheet revised after the reading
    rows.append(_row(performed + "/1", 3.5, _staged(stage, performed, 1, revised="1999-01-01T00:00"), at="2000-01-01T00:00"))  # performed since
    log = tmp_path / "judged.jsonl"
    log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    assert tool.main(["knight", "--var", str(tmp_path), "--log", str(log)]) == 0
    out = capsys.readouterr().out
    assert "knight: 1 families with a take that passed" in out
    assert "%s take 2   passed 1 of 1" % passed.ljust(34) in out
    for name in (held, full, revised, performed):
        assert name not in out
    # On paper: the next take written, as the night would write it, and nothing staged.
    listed = tmp_path / "tonight.txt"
    listed.write_text("# tonight\n%s 2\n%s 1\n" % (passed, held), encoding="utf-8")
    assert tool.main(["--paper", str(listed), "--var", str(tmp_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    fam = dict((fam.name, fam) for fam in own)[passed]
    title = build.write(fam, 2).title
    assert lines[0].startswith(passed) and " bpm " in lines[0] and title in lines[0] and "STAGED ALREADY" not in lines[0]
    assert lines[1].startswith(held) and lines[1].endswith("STAGED ALREADY")
    assert not (stage / passed / "2").exists()
    # A lane's own list, "family/take" words on one line, is read the same.
    lane = tmp_path / "00-new-knight.txt"
    lane.write_text("%s/2 %s/1\n" % (passed, held), encoding="utf-8")
    assert tool.main(["--paper", str(lane), "--var", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == lines


def test_a_take_staged_before_the_sheets_were_kept_is_there_and_never_offered_again(tmp_path, capsys):
    """(2026-12-01: Cliff Coast II's take 2, made on 19 November before a take's sheet was kept, has recordings and no sheet; counting only
    sheets offered take 2 as the next to make, and the night lane performed a new first draft over a song in the player.)"""
    tool = _tool()
    own = _new(3)
    name = own[0].name
    stage = tmp_path / "studio" / "knight"
    rows = [_row("liked-%d/1" % n, 3.0 + n / 10, stage / ("liked-%d" % n) / "1", label="watch") for n in range(8)]
    rows.append(_row(name + "/1", 3.5, _staged(stage, name, 1)))
    old = stage / name / "2"
    old.mkdir(parents=True)
    (old / "track.json").write_text("{}", encoding="utf-8")                  # recordings and no sheet: an older song
    log = tmp_path / "judged.jsonl"
    log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    assert tool.main(["knight", "--var", str(tmp_path), "--log", str(log)]) == 0
    out = capsys.readouterr().out
    assert "%s take 3   passed 1 of 1" % name.ljust(34) in out and "take 2" not in out
    listed = tmp_path / "tonight.txt"
    listed.write_text("%s 2\n" % name, encoding="utf-8")
    assert tool.main(["--paper", str(listed), "--var", str(tmp_path)]) == 0
    assert capsys.readouterr().out.rstrip().endswith("STAGED ALREADY")


def test_a_family_whose_latest_take_passed_by_a_hair_is_given_no_other(tmp_path, capsys):
    """(2026-12-04: Yew Supper's family read 2.97, then 2.71, a hair over Warcraft's bar, then 2.43; over 305 pairs of one family's takes the
    next passed 91 to 100 in 100 where the one before had passed by 0.15 or more, 69 to 78 where by less.) The latest take read decides."""
    tool = _tool()
    own = _new(3)
    roomy, hair, fell_to_a_hair = (fam.name for fam in own[:3])
    stage = tmp_path / "studio" / "knight"
    rows = [_row("liked-%d/1" % n, 3.0 + n / 10, stage / ("liked-%d" % n) / "1", label="watch") for n in range(8)]     # the bar: 3.175
    rows.append(_row(roomy + "/1", 3.175 + tool.ROOM + 0.05, _staged(stage, roomy, 1)))
    rows.append(_row(hair + "/1", 3.175 + tool.ROOM - 0.05, _staged(stage, hair, 1)))         # over the bar, not by ROOM
    rows.append(_row(fell_to_a_hair + "/1", 3.6, _staged(stage, fell_to_a_hair, 1)))
    rows.append(_row(fell_to_a_hair + "/2", 3.2, _staged(stage, fell_to_a_hair, 2)))          # its latest: over by 0.025
    log = tmp_path / "judged.jsonl"
    log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    found = {each["family"]: each for each in tool.candidates(tool.gate.rows_of(log), tmp_path, "knight")}
    assert set(found) == {roomy}
    assert abs(found[roomy]["room"] - (tool.ROOM + 0.05)) < 1e-9
    assert tool.main(["knight", "--var", str(tmp_path), "--log", str(log)]) == 0
    out = capsys.readouterr().out
    assert "%s take 2   passed 1 of 1   room +0.20" % roomy.ljust(34) in out
    assert hair not in out and fell_to_a_hair not in out


@pytest.mark.usefixtures("old_writer")      # (it reads a family in 7/8 on paper, which only the old writer writes)
def test_a_family_a_new_song_may_not_be_written_in_is_left_out_and_it_is_said_how_many(tmp_path, capsys):
    """The owner's standing rule for new songs, held by the chooser itself ("just new music should be darker", 2026-11-23; the metres from
    the audit of 2026-11-26): Knight Rock in 4/4, Warcraft in 4/4, 6/8 or 3/4, nothing in 5/4 or 7/8, and the family's mode minor, dorian,
    phrygian or phrygian dominant. (2026-12-04, the audit: nothing in the code held it. The plan has 132 Knight Rock and 150 Warcraft
    families in 5/4 or 7/8, and 284 of Knight Rock's 660 are not in 4/4; a scratch script had left them out of the night's lists.)"""
    tool = _tool()

    def one(style: str, metre: str, dark: bool):
        return next(fam for fam in _own(2, style) if fam.metre == metre and (fam.key.mode in DARK) == dark)

    def any_in(style: str, metre: str):
        return next(fam for fam, _ in build.plan() if fam.character.style == style and fam.metre == metre and fam.key.mode in DARK)

    # (Knight Rock's families in 3/4, 5/4 and 7/8 are all bands': their next take is not the house's own, and they were left out before this.)
    said = {}
    for style, kept, left in (("knight", [("4/4", True)], [("6/8", True), ("6/8", False), ("4/4", False)]),
                              ("warcraft", [("4/4", True), ("6/8", True), ("3/4", True)], [("5/4", True), ("7/8", True), ("4/4", False), ("6/8", False)])):
        var = tmp_path / style
        stage = var / "studio" / style
        rows = [_row("liked-%d/1" % n, 3.0 + n / 10, stage / ("liked-%d" % n) / "1", label="watch", style=style) for n in range(8)]     # the bar: 3.175
        fams = {which: one(style, *which) for which in kept + left}
        for fam in fams.values():
            rows.append(_row(fam.name + "/1", 3.5, _staged(stage, fam.name, 1), style=style))                # every one passed, with room
        log = var / "judged.jsonl"
        log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        found = {each["family"] for each in tool.candidates(tool.gate.rows_of(log), var, style)}
        assert found == {fams[which].name for which in kept}
        assert tool.main([style, "--var", str(var), "--log", str(log)]) == 0
        said[style] = capsys.readouterr().out
        assert "%s: %d families with a take that passed" % (style, len(kept)) in said[style]
        for which in left:
            assert fams[which].name not in said[style]

    bright = {"major", "mixolydian", "lydian"}

    def left_out(style: str, many: int, rule: str) -> dict[str, int]:
        """What the tool's second line says was left out: how many, by why."""
        head = "%s: %d more left out by the rule for a new song (%s): " % (style, many, rule)
        line = next(line for line in said[style].splitlines() if line.startswith(head))
        return {why: int(n) for n, why in (each.split(" in ", 1) for each in line[len(head):].split(", "))}

    knight = left_out("knight", 3, "in 4/4; in minor, dorian, phrygian or phrygian dominant")
    assert sum(knight.values()) == 3 and knight["6/8"] == 1
    assert {why.removeprefix("6/8 and ") for why in knight if why != "6/8"} <= bright and sum(why.startswith("6/8 and ") for why in knight) == 1
    warcraft = left_out("warcraft", 4, "in 4/4, 6/8 or 3/4; in minor, dorian, phrygian or phrygian dominant")
    assert {why: n for why, n in warcraft.items() if "/" in why} == {"5/4": 1, "7/8": 1}         # its bright song in 6/8 is left out for its mode
    assert sum(warcraft.values()) == 4 and set(warcraft) - {"5/4", "7/8"} <= bright
    # The rule's own words: why a family is left out, and nothing for one a new song may be written in.
    assert tool.barred(one("knight", "4/4", True)) == "" and tool.barred(one("warcraft", "6/8", True)) == ""
    assert tool.barred(one("knight", "6/8", True)) == "6/8" and tool.barred(one("warcraft", "7/8", True)) == "7/8"
    assert [tool.barred(any_in("knight", metre)) for metre in ("3/4", "5/4", "7/8")] == ["3/4", "5/4", "7/8"]
    assert [tool.barred(any_in("warcraft", metre)) for metre in ("3/4", "5/4", "7/8")] == ["", "5/4", "7/8"]
    light = one("knight", "4/4", False)
    assert tool.barred(light) == light.key.mode and light.key.mode in bright
    # A night's list read on paper says it too, of a take that is not staged yet (what is made already stays as it is).
    made = any_in("knight", "5/4")
    _staged(tmp_path / "knight" / "studio" / "knight", made.name, 1)
    listed = tmp_path / "tonight.txt"
    listed.write_text("%s 2\n%s 2\n%s 1\n" % (one("knight", "4/4", True).name, any_in("knight", "7/8").name, made.name), encoding="utf-8")
    assert tool.main(["--paper", str(listed), "--var", str(tmp_path / "knight")]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "NOT FOR A NEW SONG" not in lines[0] and lines[1].endswith("NOT FOR A NEW SONG (7/8)") and lines[2].endswith("STAGED ALREADY")


@pytest.mark.usefixtures("old_writer")      # (it writes families in 5/4 and 7/8 on paper, which only the old writer writes)
def test_a_take_on_paper_is_said_in_its_familys_own_metre(capsys):
    """(2026-12-04, the audit: the metre was printed from the beats in a bar as so many quarters, so a song in 6/8 and one in 7/8 were
    both said to be in 3/4, on the page a night's list is checked by.)"""
    tool = _tool()
    for metre in ("6/8", "7/8", "3/4", "4/4", "5/4"):
        fam = next(fam for fam in _own(1, "warcraft") if fam.metre == metre)
        said = tool.said(fam.name, 1, tool.on_paper(fam, 1))
        assert " bpm %s  " % metre in said
        assert [word for word in said.split() if "/" in word and word[0].isdigit()] == [metre]
