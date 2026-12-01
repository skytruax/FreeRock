"""The night's further takes, chosen on paper (2026-11-29; used from a scratch folder that morning to choose the thirty songs made then).
For each family of a style: how many of its staged takes passed the gate (tools/gate.py: SongEval's mean and its Memorability, each at or
over the liked library's lower quartile for the style, read whole), counting each take by its latest whole reading made after its sheet
was last revised and since it was last performed; and the families with a take that passed whose next take is the house's own players'
(orchestra.band_of: "" below COVERS_FROM) — a further take of a family that has passed is new music the night can make (docs/plan.md, the
standing cycle: "its family's others only after it has passed"). With --write each one's next take is written on paper (build.write,
nothing staged): its pace and metre, who carries its tune (the busiest lead voice, its middle pitch, and how many notes it has for each of
the next voice's), its bass's notes a bar, and its title. --paper writes a list of takes ("family take" a line) the same way.

    cd app && uv run --no-sync python ../tools/next_takes.py knight [--write] [--most 40]
    cd app && uv run --no-sync python ../tools/next_takes.py --paper tonight.txt

Who carries the tune is what the judges have answered to most (docs/songwriting.md, "Who carries the tune"): read it before choosing.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate  # noqa: E402

VAR = gate.VAR
TAKEN = ("sheet.json", "track.json")      # what of a take, staged, says it is there


def readings(rows: list[dict], var: Path, style: str) -> dict[str, dict]:
    """The latest whole reading of each staged take of a style (family/take) that is of the take as it stands: made after its sheet's last
    revision, and not before its last performance (gate.performed_since)."""
    latest: dict[str, dict] = {}
    for row in rows:
        if row.get("style") == style and row.get("songeval") and gate.whole(row) and "/studio/" in str(row.get("folder", "")).replace("\\", "/"):
            latest[row["take"]] = row
    out = {}
    for take, row in latest.items():
        sheet = Path(var) / "studio" / style / take / "sheet.json"
        if not sheet.is_file() or gate.performed_since(row):
            continue
        history = json.loads(sheet.read_text(encoding="utf-8")).get("history") or [{}]
        if str(history[-1].get("when") or "")[:16] > str(row.get("at", "")):
            continue
        out[take] = row
    return out


def tally(rows: list[dict], var: Path, style: str) -> dict[str, dict]:
    """By family: its staged takes, and how many of them were read and passed against the style's bar."""
    bar = gate.library(rows, "whole").get(style)
    if bar is None:
        raise ValueError("No whole readings of %s's liked library to hold its songs to (tools/gate.py library)" % style)
    read = readings(rows, var, style)
    out: dict[str, dict] = {}
    # (2026-12-01: a take is there if anything of it is staged, its sheet or its recordings. Takes made before 18 November have no sheet,
    # and counting only sheets offered Cliff Coast II's take 2 as the next to make: the night lane of 29-30 November performed a new first
    # draft over an older song in the player.)
    for folder in sorted(path.parent for path in (Path(var) / "studio" / style).glob("*/*/*") if path.name in TAKEN):
        family, take = folder.parent.name, folder.name
        if not take.isdigit():
            continue
        each = out.setdefault(family, {"takes": [], "read": 0, "passed": 0})
        if int(take) in each["takes"]:
            continue
        each["takes"].append(int(take))
        row = read.get("%s/%s" % (family, take))
        if row is None:
            continue
        each["read"] += 1
        each["passed"] += statistics.fmean(row["songeval"].values()) >= bar["score"] and row["songeval"]["Memorability"] >= bar["memorability"]
    return out


def candidates(rows: list[dict], var: Path, style: str) -> list[dict]:
    """The families of a style with a take that passed whose next take is the house's own, the surest first (the share of its read takes that
    passed, then how many)."""
    from freerock.studio import build, orchestra
    plan = {fam.name: fam for fam, _ in build.plan() if fam.character.style == style}
    out = []
    for family, each in tally(rows, var, style).items():
        fam = plan.get(family)
        nxt = max(each["takes"]) + 1
        if fam is None or not each["passed"] or nxt >= orchestra.COVERS_FROM or orchestra.band_of(fam, nxt):
            continue
        out.append({"family": family, "take": nxt, "passed": each["passed"], "read": each["read"], "fam": fam})
    return sorted(out, key=lambda c: (-c["passed"] / c["read"], -c["passed"], c["family"]))


def on_paper(fam, take: int) -> dict:
    """A take written on paper (build.write: nothing staged): its pace, metre, carrier of the tune, bass and title."""
    from freerock.studio import build
    sheet = build.write(fam, take)
    lead = {tag: voice for tag, voice in sheet.parts.get("lead", {}).items() if voice.notes and not tag.endswith(" at the moments")}
    ranked = sorted(lead, key=lambda tag: -len(lead[tag].notes))
    beats = float(sheet.beats or 4.0)
    end = max((note.start + note.length for voices in sheet.parts.values() for voice in voices.values() for note in voice.notes), default=beats)
    found = {"tempo": float(sheet.tempo), "beats": beats, "title": sheet.title,
             "bass": sum(len(voice.notes) for voice in sheet.parts.get("bass", {}).values()) / max(1.0, end / beats)}
    if ranked:
        busiest = lead[ranked[0]]
        found.update(carrier=busiest.instrument, middle=statistics.median(note.pitch for note in busiest.notes),
                     share=len(busiest.notes) / len(lead[ranked[1]].notes) if len(ranked) > 1 else float("inf"))
    return found


def details(found: dict) -> str:
    carrier = "%-14s middle %d share %s" % (found["carrier"], found["middle"], "alone" if found["share"] == float("inf") else "%.1f" % found["share"]) \
        if "carrier" in found else "%-14s" % "no tune"
    return "%5.1f bpm %d/4  %s  bass %.1f a bar  %s" % (found["tempo"], int(found["beats"]), carrier, found["bass"], found["title"])


def said(family: str, take: int, found: dict) -> str:
    return "%-34s %d  %s" % (family, take, details(found))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The families whose further takes the night can make, on paper.")
    parser.add_argument("style", nargs="?", choices=("knight", "warcraft", "house"))
    parser.add_argument("--write", action="store_true", help="write each one's next take on paper")
    parser.add_argument("--most", type=int, default=0, help="say no more than this many")
    parser.add_argument("--paper", default="", help='a list of takes to write on paper: a lane\'s list ("family/take", any number a line) '
                                                    'or "family take" a line')
    parser.add_argument("--var", default=str(VAR))
    parser.add_argument("--log", default=str(VAR / "passes" / "judged3.jsonl"))
    args = parser.parse_args(argv)
    if args.paper:
        from freerock.studio import build
        plan = {fam.name: fam for fam, _ in build.plan()}
        for line in Path(args.paper).read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            # (2026-12-01: a lane's list is "family/take" words, all on one line; read as "family take" its first word was no family, and
            # the check of a night's lists before 23:00 stopped at it, unnoticed under a count of what it said.)
            words = line.split()
            pairs = [word.rsplit("/", 1) for word in words] if all("/" in word for word in words) else [words[:2]]
            for family, take in pairs:
                if family not in plan:
                    raise KeyError("%s is not a family the plan has (%s)" % (family, args.paper))
                folder = Path(args.var) / "studio" / plan[family].character.style / family / take
                staged = any((folder / name).is_file() for name in TAKEN)
                print(said(family, int(take), on_paper(plan[family], int(take))) + ("  STAGED ALREADY" if staged else ""))
        return 0
    if not args.style:
        parser.error("say the style, or --paper")
    found = candidates(gate.rows_of(Path(args.log)), Path(args.var), args.style)
    print("%s: %d families with a take that passed and a next take of the house's own" % (args.style, len(found)))
    for each in found[:args.most or None]:
        head = "%-34s take %d   passed %d of %d" % (each["family"], each["take"], each["passed"], each["read"])
        print(head + ("   " + details(on_paper(each["fam"], each["take"])) if args.write else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
