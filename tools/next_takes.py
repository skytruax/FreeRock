"""The night's further takes, chosen on paper (2026-11-29; used from a scratch folder that morning to choose the thirty songs made then).
For each family of a style: how many of its staged takes passed the gate (tools/gate.py: SongEval's mean and its Memorability, each at or
over the liked library's lower quartile for the style, read whole), counting each take by its latest whole reading made after its sheet
was last revised and since it was last performed; and the families with a take that passed whose next take is the house's own players'
(orchestra.band_of: "" below COVERS_FROM) — a further take of a family that has passed is new music the night can make (docs/plan.md, the
standing cycle: "its family's others only after it has passed"), and only where the family's latest take read passed with ROOM to spare
(2026-12-04: a take's next one passes 91 to 100 in 100 where it passed by 0.15 or more, 69 to 78 where by less). A further take is a
new song, so a family a new song may not be written in is left out, whatever it read (NEW_SONGS: its metre and its mode), and it is said
how many were. With --write each one's
next take is written on paper (build.write,
nothing staged): its pace and metre, who carries its tune (the busiest lead voice, its middle pitch, and how many notes it has for each of
the next voice's), its bass's notes a bar, and its title. --paper writes a list of takes ("family take" a line) the same way, and says of
a take not staged yet whether its family is one a new song may not be written in.

    cd app && uv run --no-sync python ../tools/next_takes.py knight [--write] [--most 40]
    cd app && uv run --no-sync python ../tools/next_takes.py --paper tonight.txt

Who carries the tune is what the judges have answered to most (docs/songwriting.md, "Who carries the tune"): read it before choosing.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate  # noqa: E402

VAR = gate.VAR
TAKEN = ("sheet.json", "track.json")      # what of a take, staged, says it is there
# How far over the bar a family's latest take read must have passed — the lesser of its two margins, SongEval's mean over the bar's score
# and its Memorability over the bar's — for the family to be given another take. (2026-12-04, Yew Supper: its family read 2.97, then 2.71,
# a hair over Warcraft's bar, then 2.43. Over 305 pairs of one family's takes read one after the other, the next passed 91 in 100 in both
# styles where the one before had passed by 0.15 to 0.30, 96 to 100 by more, and 69 to 78 by less; and on average a family's next take
# reads 0.01 to 0.03 under the one before.)
ROOM = 0.15
# What a new song may be written in, by style: its metres and its modes. The owner's standing rule for new music: "just new music should
# be darker", "make them gritty and darker" (2026-11-23: minor, dorian or phrygian; what is made already stays as it is), and from the
# audit of 2026-11-26, after "the new bands a lot of time just sound random, it got worse not better", no more songs in five or in seven:
# a new Knight Rock song is in 4/4, a new Warcraft song in 4/4, 6/8 or 3/4. (2026-12-04, the audit: the rule was held nowhere in code.
# The plan has 132 Knight Rock and 150 Warcraft families in 5/4 or 7/8, and 284 of Knight Rock's 660 are not in 4/4; a scratch script
# left them out of the night's lists, and this tool offered them.) House's songs are not chosen here: its plan is its own (studio.house).
DARK = ("minor", "dorian", "phrygian", "phrygian dominant")
NEW_SONGS = {
    "knight": {"metres": ("4/4",), "modes": DARK},
    "warcraft": {"metres": ("4/4", "6/8", "3/4"), "modes": DARK},
}


def barred(fam) -> str:
    """Why a new song may not be written in a family (NEW_SONGS): its metre, its mode, or both ("7/8 and major"); "" where it may."""
    rule = NEW_SONGS[fam.character.style]
    return " and ".join(said for said, allowed in ((fam.metre, rule["metres"]), (fam.key.mode, rule["modes"])) if said not in allowed)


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
    """By family: its staged takes, how many of them were read and passed against the style's bar, and each read take's margin over it (the
    lesser of the mean's over the bar's score and Memorability's over the bar's: under 0 is under the bar)."""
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
        each = out.setdefault(family, {"takes": [], "read": 0, "passed": 0, "margins": {}})
        if int(take) in each["takes"]:
            continue
        each["takes"].append(int(take))
        row = read.get("%s/%s" % (family, take))
        if row is None:
            continue
        each["read"] += 1
        each["passed"] += statistics.fmean(row["songeval"].values()) >= bar["score"] and row["songeval"]["Memorability"] >= bar["memorability"]
        each["margins"][int(take)] = min(statistics.fmean(row["songeval"].values()) - bar["score"], row["songeval"]["Memorability"] - bar["memorability"])
    return out


def considered(rows: list[dict], var: Path, style: str) -> list[dict]:
    """The families of a style with a take that passed whose next take is the house's own, and whose latest take read passed with ROOM to
    spare, the surest first (the share of its read takes that passed, then how many). Each says its latest read take's margin ("room"),
    and why a new song may not be written in it ("barred": `barred`; "" where it may)."""
    from freerock.studio import build, orchestra
    plan = {fam.name: fam for fam, _ in build.plan() if fam.character.style == style}
    out = []
    for family, each in tally(rows, var, style).items():
        fam = plan.get(family)
        nxt = max(each["takes"]) + 1
        if fam is None or not each["passed"] or nxt >= orchestra.COVERS_FROM or orchestra.band_of(fam, nxt):
            continue
        room = each["margins"][max(each["margins"])]
        if room < ROOM:
            continue
        out.append({"family": family, "take": nxt, "passed": each["passed"], "read": each["read"], "room": room, "fam": fam, "barred": barred(fam)})
    return sorted(out, key=lambda c: (-c["passed"] / c["read"], -c["passed"], c["family"]))


def candidates(rows: list[dict], var: Path, style: str) -> list[dict]:
    """The families the night may write a further take of: those considered, without any a new song may not be written in (NEW_SONGS)."""
    return [each for each in considered(rows, var, style) if not each["barred"]]


def on_paper(fam, take: int) -> dict:
    """A take written on paper (build.write: nothing staged): its pace, metre, carrier of the tune, bass and title."""
    from freerock.studio import build
    sheet = build.write(fam, take)
    lead = {tag: voice for tag, voice in sheet.parts.get("lead", {}).items() if voice.notes and not tag.endswith(" at the moments")}
    ranked = sorted(lead, key=lambda tag: -len(lead[tag].notes))
    beats = float(sheet.beats or 4.0)
    end = max((note.start + note.length for voices in sheet.parts.values() for voice in voices.values() for note in voice.notes), default=beats)
    found = {"tempo": float(sheet.tempo), "beats": beats, "metre": fam.metre, "title": sheet.title,
             "bass": sum(len(voice.notes) for voice in sheet.parts.get("bass", {}).values()) / max(1.0, end / beats)}
    if ranked:
        busiest = lead[ranked[0]]
        found.update(carrier=busiest.instrument, middle=statistics.median(note.pitch for note in busiest.notes),
                     share=len(busiest.notes) / len(lead[ranked[1]].notes) if len(ranked) > 1 else float("inf"))
    return found


def details(found: dict) -> str:
    carrier = "%-14s middle %d share %s" % (found["carrier"], found["middle"], "alone" if found["share"] == float("inf") else "%.1f" % found["share"]) \
        if "carrier" in found else "%-14s" % "no tune"
    # (2026-12-04: the family's own metre. It was said as the beats in a bar over four, which made 3/4 of a song in 6/8 and of one in 7/8.)
    return "%5.1f bpm %s  %s  bass %.1f a bar  %s" % (found["tempo"], found["metre"], carrier, found["bass"], found["title"])


def one_of(names: tuple[str, ...]) -> str:
    """Names as a choice is said: "4/4", "4/4, 6/8 or 3/4"."""
    return names[0] if len(names) == 1 else "%s or %s" % (", ".join(names[:-1]), names[-1])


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
                # (A take that is not staged yet is a new song: held to NEW_SONGS. One that is staged is made already, and stays as it is.)
                why_not = "" if staged else barred(plan[family])
                print(said(family, int(take), on_paper(plan[family], int(take))) + ("  STAGED ALREADY" if staged else "")
                      + ("  NOT FOR A NEW SONG (%s)" % why_not if why_not else ""))
        return 0
    if not args.style:
        parser.error("say the style, or --paper")
    every = considered(gate.rows_of(Path(args.log)), Path(args.var), args.style)
    found = [each for each in every if not each["barred"]]
    print("%s: %d families with a take that passed, the latest with room (%.2f), and a next take of the house's own" % (args.style, len(found), ROOM))
    if args.style in NEW_SONGS:
        rule = NEW_SONGS[args.style]
        left = collections.Counter(each["barred"] for each in every if each["barred"])
        print("%s: %d more left out by the rule for a new song (in %s; in %s)%s" % (
            args.style, sum(left.values()), one_of(rule["metres"]), one_of(rule["modes"]),
            ": " + ", ".join("%d in %s" % (left[why], why) for why in sorted(left)) if left else ""))
    for each in found[:args.most or None]:
        head = "%-34s take %d   passed %d of %d   room %+.2f" % (each["family"], each["take"], each["passed"], each["read"], each["room"])
        print(head + ("   " + details(on_paper(each["fam"], each["take"])) if args.write else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
