"""A revision against its take of before (tools/revisions.py): kept only when both of the judges' scores rose by a tenth, read against a
reading of the take as it was, never of the revision itself."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _tool():
    sys.modules.pop("gate", None)                      # (the tool imports the gate's by name from its own folder)
    spec = importlib.util.spec_from_file_location("revisions", REPO / "tools" / "revisions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(label: str, take: str, score: float, memorability: float, folder: Path, at: str) -> dict:
    others = (5 * score - memorability) / 4                            # (so that the mean of the five is `score`)
    return {"label": label, "style": "knight", "take": take, "title": take.split("/")[0], "folder": str(folder), "at": at,
            "songeval": {"Coherence": others, "Musicality": others, "Memorability": memorability, "Clarity": others, "Naturalness": others}}


def test_a_revision_is_kept_on_a_tenth_of_both_against_its_take_as_it_was(tmp_path, capsys):
    tool = _tool()
    stage, kept = tmp_path / "studio" / "knight", tmp_path / "studio-demo" / "before-revise" / "knight"
    rows = [_row("watch", "liked-%d/1" % n, 3.0 + n / 10, 3.0 + n / 10, stage / ("liked-%d" % n) / "1", "2099-01-01T00:00") for n in range(8)]
    rows += [
        _row("gate-x", "rose-1/1", 3.00, 3.00, stage / "rose-1/1", "2099-01-01T00:00"),
        _row("revise-x", "rose-1/1", 3.20, 3.20, stage / "rose-1/1", "2099-01-02T00:00"),          # both up 0.20: kept, and over the bar
        _row("gate-x", "half-1/1", 3.00, 3.00, stage / "half-1/1", "2099-01-01T00:00"),
        _row("revise-x", "half-1/1", 3.15, 3.05, stage / "half-1/1", "2099-01-02T00:00"),          # the mean up, memorability not: put back
        _row("gate-x", "round-1/1", 2.80, 2.80, stage / "round-1/1", "2099-01-01T00:00"),
        _row("revise-x", "round-1/1", 3.30, 3.30, stage / "round-1/1", "2099-01-02T00:00"),
        _row("gate-x", "round-1/1", 3.30, 3.30, stage / "round-1/1", "2099-01-03T00:00"),          # the gate went round and read the revision
        _row("before-x", "kept-1/1", 3.00, 3.00, kept / "kept-1/1", "2099-01-02T01:00"),            # the take of before read where it is kept
        _row("revise-x", "kept-1/1", 3.25, 3.15, stage / "kept-1/1", "2099-01-02T00:00"),
        _row("watch", "old-1/1", 3.00, 3.00, stage / "old-1/1", "2000-01-01T00:00"),               # read years before its take of before was made
        _row("revise-x", "old-1/1", 3.50, 3.50, stage / "old-1/1", "2099-01-02T00:00"),
    ]
    for take in ("kept-1/1", "old-1/1"):
        (kept / take).mkdir(parents=True)
        (kept / take / "track.json").write_text("{}", encoding="utf-8")
    log = tmp_path / "judged.jsonl"
    log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    pairs = ["knight/rose-1/1=gate-x", "knight/half-1/1=gate-x", "knight/round-1/1=gate-x", "knight/kept-1/1=before-x", "knight/old-1/1=watch",
             "knight/never-1/1=gate-x"]
    assert tool.main(["revise-x", *pairs, "--revised", "2099-01-01T12:00", "--var", str(tmp_path), "--log", str(log)]) == 0
    said = {line.split()[0]: line for line in capsys.readouterr().out.splitlines() if line.startswith("knight/")}
    assert said["knight/rose-1/1"].endswith("+0.20/+0.20  KEEP, over the bar")
    assert said["knight/half-1/1"].endswith("+0.15/+0.05  back, under the bar")
    assert "before 2.80/2.80 (gate-x 01-01T00:00)" in said["knight/round-1/1"] and "KEEP" in said["knight/round-1/1"]   # not the gate's reading of the revision
    assert "before 3.00/3.00 (before-x 01-02T01:00)" in said["knight/kept-1/1"] and "KEEP" in said["knight/kept-1/1"]   # read after the revision, but of the kept take
    assert "STALE (the take of before was performed again at" in said["knight/old-1/1"]
    assert said["knight/never-1/1"].endswith("no reading under gate-x yet")          # (what is missing first: its take of before's)
    # Without the time of the revision, the gate's latest reading stands for the take of before, and it is the revision's own.
    assert tool.main(["revise-x", "knight/round-1/1=gate-x", "--var", str(tmp_path), "--log", str(log)]) == 0
    assert "+0.00/+0.00  back" in capsys.readouterr().out


def test_a_kept_take_performed_after_its_reading_is_stale_and_one_kept_as_it_was_is_not(tmp_path):
    tool = _tool()
    kept = tmp_path / "studio-demo" / "before-revise" / "knight" / "song-1" / "1"
    kept.mkdir(parents=True)
    (kept / "track.json").write_text("{}", encoding="utf-8")
    reading = {"at": "2026-01-01T10:00"}
    made = __import__("datetime").datetime(2026, 1, 1, 10, 0, 59).timestamp()
    os.utime(kept / "track.json", (made, made))
    assert tool.stale(tmp_path, "knight/song-1/1", reading) == ""                 # within the minute a reading's time is kept to
    os.utime(kept / "track.json", (made + 1, made + 1))
    assert tool.stale(tmp_path, "knight/song-1/1", reading) == "2026-01-01T10:01"
    assert tool.stale(tmp_path, "knight/other-1/1", reading) == ""                # nothing kept: nothing to say
