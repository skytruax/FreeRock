"""The standing check after a build (tools/standing.py): a bucket is whole, and nothing is in it that the gate did not let in."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _tool():
    spec = importlib.util.spec_from_file_location("standing", REPO / "tools" / "standing.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _bucket(var: Path, style: str, tracks: dict[str, list[str]], gone: tuple[str, ...] = ()) -> Path:
    """A bucket of `tracks` (style/family/take: their stories in order), each piece with one clip, its next the one after it."""
    folder = var / "buckets" / style / "all"
    (folder / "clips").mkdir(parents=True)
    pieces, clips = {}, []
    for track, stories in tracks.items():
        ids = ["%s-%d" % (track.replace("/", "-"), at) for at in range(len(stories))]
        for at, (pid, story) in enumerate(zip(ids, stories)):
            pieces[pid] = {"track": track, "story": story, "next": ids[at + 1] if at + 1 < len(ids) else None}
            clips.append({"id": "clip-" + pid, "piece": pid, "channel": "lead"})
            if "clip-" + pid not in gone:
                (folder / "clips" / ("clip-%s.flac" % pid)).write_bytes(b"")
    (folder / "bucket.json").write_text(json.dumps({"version": 7, "pieces": pieces, "clips": clips}), encoding="utf-8")
    return folder


def _sheet(var: Path, track: str, first: str) -> None:
    folder = var / "studio" / track
    folder.mkdir(parents=True)
    (folder / "sheet.json").write_text(json.dumps({"history": [{"when": first, "what": "the first draft"},
                                                               {"when": "2099-01-01T00:00:00", "what": "a revision"}]}), encoding="utf-8")


def test_a_whole_bucket_of_songs_the_gate_let_in_is_clean(tmp_path, capsys):
    tool = _tool()
    story = ["open", "first", "summit", "close"]
    _bucket(tmp_path, "knight", {"knight/old-road-1/1": story, "knight/new-road-1/1": story, "knight/no-sheet-1/1": story})
    _sheet(tmp_path, "knight/old-road-1/1", "2026-11-20T10:00:00")              # before the gate, revised since: an older song
    _sheet(tmp_path, "knight/new-road-1/1", "2026-11-28T23:00:00")              # after it, and let in
    (tmp_path / "studio" / "knight" / "admitted.txt").write_text("# let in\nnew-road-1/1 [new-1129]\n", encoding="utf-8")
    assert tool.main(["knight", "--var", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "knight (version 7): 3 tracks, 12 pieces, 12 clips; clips with no file 0, pieces with no clips 0" in out
    assert "CLEAN: first written after 2026-11-24T20:00 and not let in: 0; with no sheet (older than the sheets): 1" in out


def test_a_song_written_after_the_gate_and_never_let_in_is_said_by_name(tmp_path, capsys):
    tool = _tool()
    _bucket(tmp_path, "warcraft", {"warcraft/late-song-1/1": ["open", "close"]})
    _sheet(tmp_path, "warcraft/late-song-1/1", "2026-11-25T02:21:00")
    assert tool.main(["warcraft", "--var", str(tmp_path)]) == 1
    assert "NOT CLEAN: first written after 2026-11-24T20:00 and not let in: 1 — warcraft/late-song-1/1 (2026-11-25T02:21)" in capsys.readouterr().out


def test_a_bucket_missing_a_clip_a_next_or_a_close_is_not_whole(tmp_path, capsys):
    tool = _tool()
    folder = _bucket(tmp_path, "house", {"house/storm-01/1": ["open", "drop", "close"], "house/night-01/1": ["open", "drop"]},
                     gone=("clip-house-storm-01-1-1",))
    data = json.loads((folder / "bucket.json").read_text(encoding="utf-8"))
    data["pieces"]["house-storm-01-1-0"]["next"] = "a piece built over"
    (folder / "bucket.json").write_text(json.dumps(data), encoding="utf-8")
    assert tool.main(["house", "--var", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "clips with no file 1, pieces with no clips 0, pieces whose next is not in the bucket 1, tracks with no close 1" in out
    assert "no file, e.g. clip-house-storm-01-1-1" in out and "no close, e.g. house/night-01/1" in out


def test_a_style_with_no_bucket_is_said_and_a_word_that_is_no_style_refused(tmp_path, capsys):
    tool = _tool()
    assert tool.main(["knight", "--var", str(tmp_path)]) == 1
    assert "knight: no bucket at" in capsys.readouterr().out
    try:
        tool.main(["orchestra", "--var", str(tmp_path)])
    except SystemExit as stop:
        assert stop.code == 2
    else:
        raise AssertionError("a word that is no style was taken")


def test_a_bands_song_is_in_a_bucket_only_on_skys_word_whenever_it_was_written(tmp_path, capsys):
    """(2026-12-02: eighteen Knight Rock band songs from 24 November, before the gate, were still in the player without Sky's word.)"""
    tool = _tool()
    from freerock.studio import build, orchestra
    plan = {fam.name: fam for fam, _ in build.plan() if fam.character.style == "knight"}
    assert orchestra.band_of(plan["anywhere-pit-fighters-1"], 1) == "chop" and orchestra.band_of(plan["anywhere-banner-war-4"], 1) == "tweed"
    assert orchestra.band_of(plan["anywhere-road-camp-1"], 1) == ""                                          # the house's own players
    story = ["open", "close"]
    _bucket(tmp_path, "knight", {"knight/anywhere-pit-fighters-1/1": story, "knight/anywhere-banner-war-4/1": story,
                                 "knight/anywhere-road-camp-1/1": story})
    for track in ("knight/anywhere-pit-fighters-1/1", "knight/anywhere-banner-war-4/1", "knight/anywhere-road-camp-1/1"):
        _sheet(tmp_path, track, "2026-11-24T19:00:00")                                                       # all three before the gate
    (tmp_path / "studio" / "knight" / "admitted.txt").write_text("anywhere-banner-war-4/1 [audit-1126]\n", encoding="utf-8")
    assert tool.main(["knight", "--var", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "CLEAN: first written after 2026-11-24T20:00 and not let in: 0" in out
    assert "NOT CLEAN: a band's, a company's or an act's and not let in on Sky's word: 1 — knight/anywhere-pit-fighters-1/1 (chop)" in out
    (tmp_path / "studio" / "knight" / "admitted.txt").write_text("anywhere-banner-war-4/1 [audit-1126]\nanywhere-pit-fighters-1/1 [sky-1202]\n",
                                                                  encoding="utf-8")
    assert tool.main(["knight", "--var", str(tmp_path)]) == 0
    assert "CLEAN: a band's, a company's or an act's and not let in on Sky's word: 0" in capsys.readouterr().out
