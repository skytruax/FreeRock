"""The judges' readings (tools/judges.py) as the gate takes them: a reading is of the recordings a take had when they were read."""
from __future__ import annotations

import datetime
import importlib.util
import json
from pathlib import Path

import numpy as np
import soundfile

REPO = Path(__file__).resolve().parents[2]


def _tool():
    spec = importlib.util.spec_from_file_location("judges", REPO / "tools" / "judges.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_reading_is_dated_by_when_its_recordings_were_read_not_when_its_scores_were_written(tmp_path, monkeypatch):
    """(2026-11-29: Poisoned Throne's revision was read by the night's gate from 05:07 to 05:09 and put back at 05:07:45, and its reading,
    dated 05:09, stood for the take put back: a take is taken to be performed again only when its track.json is newer than its reading.)"""
    tool = _tool()
    monkeypatch.setattr(tool, "VAR", tmp_path)
    (tmp_path / "passes").mkdir()
    folder = tmp_path / "studio" / "knight" / "old-road-1" / "1"
    folder.mkdir(parents=True)
    rate = 48000
    (folder / "track.json").write_text(json.dumps({"title": "Old Road", "bar_frames": rate * 2,
                                                   "sections": [{"story": "open", "bars": 1}, {"story": "theme", "bars": 4}]}), encoding="utf-8")
    tone = (0.2 * np.sin(np.arange(rate * 10) / 20.0)).astype("float32")
    soundfile.write(str(folder / "lead.flac"), np.stack([tone, tone], axis=1), rate, format="FLAC", subtype="PCM_24")
    clock = {"now": datetime.datetime(2099, 1, 1, 10, 0, 50).timestamp()}

    class Clock:
        @staticmethod
        def time() -> float:
            return clock["now"]

    class Bench:
        only = "songeval"

        def song(self, audio: np.ndarray, rate: int) -> dict[str, float]:
            assert len(audio) == rate * 8                                   # (what was read: the take from its first theme on)
            clock["now"] += 130                                              # SongEval takes two minutes over a take
            return {axis: 3.0 for axis in tool.SONGEVAL_AXES}

    monkeypatch.setattr(tool, "time", Clock)
    record = tool.judge(Bench(), folder, "gate-x")
    assert record["at"] == "2099-01-01T10:00"                                # read at 10:00:50, its scores written at 10:03
    assert record["seconds"] == 130
    written = [json.loads(line) for line in (tmp_path / "passes" / "judged3.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [row["at"] for row in written] == ["2099-01-01T10:00"]
