"""The night's further takes (tools/next_takes.py): a family whose take passed the gate, as it stands, has its next take made by the house's
own players; a held family, one whose next take would be a band's, and a reading of a take as it no longer is say nothing."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from freerock.studio import build, orchestra

REPO = Path(__file__).resolve().parents[2]


def _tool():
    sys.modules.pop("gate", None)                      # (the tool imports the gate's by name from its own folder)
    spec = importlib.util.spec_from_file_location("next_takes", REPO / "tools" / "next_takes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(take: str, score: float, folder: Path, label: str = "gate-x", at: str = "2099-01-01T00:00") -> dict:
    return {"label": label, "style": "knight", "take": take, "title": take, "folder": str(folder), "at": at,
            "songeval": {axis: score for axis in ("Coherence", "Musicality", "Memorability", "Clarity", "Naturalness")}}


def _staged(stage: Path, family: str, take: int, revised: str = "2000-01-01T00:00") -> Path:
    folder = stage / family / str(take)
    folder.mkdir(parents=True)
    (folder / "sheet.json").write_text(json.dumps({"history": [{"when": revised, "what": "the first draft"}]}), encoding="utf-8")
    (folder / "track.json").write_text("{}", encoding="utf-8")
    return folder


def test_a_family_that_passed_has_its_next_take_made_by_the_houses_own_players(tmp_path, capsys):
    tool = _tool()
    own = sorted((fam for fam, _ in build.plan() if fam.character.style == "knight" and not orchestra.band_of(fam, 2)), key=lambda fam: fam.name)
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
    own = sorted((fam for fam, _ in build.plan() if fam.character.style == "knight" and not orchestra.band_of(fam, 3)), key=lambda fam: fam.name)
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
    own = sorted((fam for fam, _ in build.plan() if fam.character.style == "knight" and not orchestra.band_of(fam, 3)), key=lambda fam: fam.name)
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
