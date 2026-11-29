"""A revision against its take of before (2026-11-29; used from a scratch folder since 28 November, and every keep or put-back of those two
days was decided by it). For each style/family/take named: its latest whole reading under the revision's label against the latest under the
label its take of before was read by — SongEval's mean of five and its Memorability — and what the standing cycle does with it: KEEP only
when both rose by UP or more, else back (tools/revise.py --back). The gate's bar for its style is beside it (tools/gate.py library, whole
takes): over or under.

    cd app && uv run --no-sync python ../tools/revisions.py <label> <style/family/take>=<before label> ... [--revised 2026-11-28T10:09]

--revised: a reading under the before label counts only if it was made before that time, since a gate that goes round reads a take again
once it is performed again (gate.performed_since), so the latest reading under its label may be of the revision itself — unless it is a
reading of the take of before where tools/revise.py keeps it (var/studio-demo/before-revise), which is of that take whenever it was made
(29 November: Midnight Mass's and Cursed Riders' takes of before were read again there after their revision, and were left out).

STALE: the take of before kept beside the revision was performed again after the reading it is judged by. That reading is of the take as it
no longer is: read the kept take, then compare (28 November: Cinder Summoning's only reading was the watch's of 11-19; its take of before
had been performed again on 11-25).
"""
from __future__ import annotations

import argparse
import datetime
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate  # noqa: E402

VAR = gate.VAR
UP = 0.10                                     # how far both scores must rise for a revision to stay (docs/plan.md, the standing cycle)
BEFORE = ("studio-demo", "before-revise")     # where tools/revise.py keeps the take of before


def of_kept_take(row: dict) -> bool:
    """Whether a reading is of a take of before where tools/revise.py keeps it."""
    said = "/" + str(row.get("folder", "")).replace("\\", "/").strip("/") + "/"
    return "/%s/" % "/".join(BEFORE) in said


def readings(rows: list[dict], revised_at: str = "") -> tuple[dict, dict]:
    """The latest whole reading of each (label, style/family/take), and the latest that may stand for a take of before: made before
    `revised_at`, or of the kept take. The judges' log is in the order the readings were made."""
    latest: dict[tuple[str, str], dict] = {}
    before: dict[tuple[str, str], dict] = {}
    for row in rows:
        if not row.get("songeval") or not gate.whole(row):
            continue
        key = (row.get("label", ""), "%s/%s" % (row.get("style"), row.get("take")))
        latest[key] = row
        if not revised_at or str(row.get("at", "")) < revised_at or of_kept_take(row):
            before[key] = row
    return latest, before


def scores(row: dict) -> tuple[float, float]:
    return statistics.fmean(row["songeval"].values()), row["songeval"]["Memorability"]


def stale(var: Path, key: str, reading: dict) -> str:
    """When the take of before kept for `key` was performed after `reading` was made (its track.json, the last thing a performance
    writes, newer by more than the minute a reading's time is kept to), that time; else ""."""
    kept = Path(var).joinpath(*BEFORE) / key / "track.json"
    if not kept.is_file() or not reading.get("at"):
        return ""
    made = kept.stat().st_mtime
    if made < datetime.datetime.fromisoformat(reading["at"]).timestamp() + gate.MINUTE:
        return ""
    return datetime.datetime.fromtimestamp(made).strftime("%Y-%m-%dT%H:%M")


def compare(rows: list[dict], var: Path, label: str, pairs: list[tuple[str, str]], revised_at: str = "") -> list[dict]:
    """Each (style/family/take, before label) against the revision's reading under `label`: the two readings, the rises, the verdict
    ("KEEP", "back", "STALE" or "unread") and whether the revision stands over its style's bar."""
    latest, before = readings(rows, revised_at)
    bars = gate.library(rows, "whole")
    out = []
    for key, before_label in pairs:
        style = key.split("/")[0]
        old, new = before.get((before_label, key)), latest.get((label, key))
        each: dict = {"take": key, "before label": before_label, "old": old, "new": new}
        if not old or not new:
            each["verdict"] = "unread"
            each["missing"] = before_label if not old else label
            out.append(each)
            continue
        (o_mean, o_mem), (n_mean, n_mem) = scores(old), scores(new)
        each["rise"] = (n_mean - o_mean, n_mem - o_mem)
        # (A hundredth is the most the judges' rounding can say: 0.0999... read from two two-place scores is a rise of 0.10.)
        each["verdict"] = "KEEP" if min(each["rise"]) >= UP - 1e-9 else "back"
        made = stale(var, key, old)
        if made:
            each["verdict"], each["performed"] = "STALE", made
        bar = bars.get(style)
        each["over"] = None if bar is None else (n_mean >= bar["score"] and n_mem >= bar["memorability"])
        out.append(each)
    return out


def said(each: dict) -> str:
    key = each["take"]
    if each["verdict"] == "unread":
        return "%-40s no reading under %s yet" % (key, each["missing"])
    old, new = each["old"], each["new"]
    (o_mean, o_mem), (n_mean, n_mem) = scores(old), scores(new)
    verdict = each["verdict"]
    if verdict == "STALE":
        verdict = "STALE (the take of before was performed again at %s, after this reading: read it, then compare)" % each["performed"]
    over = "no bar" if each["over"] is None else "over the bar" if each["over"] else "under the bar"
    return "%-40s %-22s before %.2f/%.2f (%s %s)  now %.2f/%.2f (%s)  %+.2f/%+.2f  %s, %s" % (
        key, str(new.get("title", ""))[:22], o_mean, o_mem, each["before label"], str(old.get("at", ""))[5:], n_mean, n_mem,
        str(new.get("at", ""))[5:], each["rise"][0], each["rise"][1], verdict, over)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Revisions against their takes of before: kept on +0.10 of both, else put back.")
    parser.add_argument("label", help="the label the revisions were read under (revise-1129)")
    parser.add_argument("pairs", nargs="+", help="style/family/take=<the label its take of before was read by>")
    parser.add_argument("--revised", default="", help="when the sheets were revised (2026-11-29T04:41): a reading under a before label made after it is not of the take of before")
    parser.add_argument("--var", default=str(VAR))
    parser.add_argument("--log", default=str(VAR / "passes" / "judged3.jsonl"))
    args = parser.parse_args(argv)
    pairs = []
    for pair in args.pairs:
        key, _, before_label = pair.partition("=")
        if not before_label or key.count("/") != 2:
            parser.error("%r is not style/family/take=<label>" % pair)
        pairs.append((key, before_label))
    found = compare(gate.rows_of(Path(args.log)), Path(args.var), args.label, pairs, args.revised)
    for each in found:
        print(said(each))
    rises = [each["rise"] for each in found if "rise" in each]
    if rises:
        print("mean of the rises: %+.2f/%+.2f over %d" % (statistics.fmean(r[0] for r in rises), statistics.fmean(r[1] for r in rises), len(rises)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
