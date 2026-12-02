"""The standing check after a build (docs/songwriting.md 8.9, 8.6): every bucket whole, and nothing in one that the gate did not let in.

Whole: every clip's file is on the drive, every piece has its clips, every piece's next is in the bucket, and every track's chain of pieces
ends in a close. Clean: no track in a bucket whose sheet was first written after the gate began (GATE_BEGAN, 2026-11-24T20:00: "nothing
new is in the player until it has been held to the liked library") unless it is let in (var/studio/<style>/admitted.txt, which
tools/rest.py back writes). A take with no sheet is older than the sheets and is counted, not held against it (130 of Warcraft's, all
made on 19 November and never read; a take's sheet has been kept since 18 November). Revisions of older songs are not new songs: a take is
dated by its first draft, not by when it was last performed. And no song a band, a company or an act plays (not the house's own players:
orchestra.band_of, club.act_of) is in a bucket without Sky's word, that is, unless admitted.txt lets it in, whenever it was written: the gate
lets only the house's own players' songs in by itself (2026-12-02: eighteen Knight Rock band songs that came in on 24 November, before the
gate, were still in the player, fifteen of them never passed by the judges, and Sky: "some of the new knight rock bands sound like real
shit do some more checks and balances"). House's acts are club's, which needs numba (`uv run --no-sync --with numba`).

    cd app && uv run --no-sync python ../tools/standing.py [knight warcraft house]     (all three if none is said)

It ends with 1 if any bucket is not whole or not clean, and says what. (Run by hand from a scratch script and an inline check after every
build until 29 November.)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

VAR = Path(__file__).resolve().parent.parent / "var"
STYLES = ("knight", "warcraft", "house")
GATE_BEGAN = "2026-11-24T20:00"


def bucket_of(var: Path, style: str) -> Path:
    return Path(var) / "buckets" / style / "all"


def whole(folder: Path) -> dict:
    """What is missing from a bucket: clips with no file, pieces with no clips, pieces whose next is not in it, tracks with no close."""
    data = json.loads((folder / "bucket.json").read_text(encoding="utf-8"))
    clips, pieces = data.get("clips", []), data.get("pieces", {})
    files = {path.name.split(".")[0] for path in (folder / "clips").iterdir()} if (folder / "clips").is_dir() else set()
    by_piece: dict[str, list[dict]] = defaultdict(list)
    for clip in clips:
        by_piece[clip.get("piece")].append(clip)
    tracks: dict[str, list[str]] = defaultdict(list)
    for pid, piece in pieces.items():
        tracks[piece.get("track", "")].append(pid)
    return {"version": data.get("version"), "tracks": sorted(tracks), "pieces": len(pieces), "clips": len(clips),
            "no file": sorted(clip["id"] for clip in clips if clip["id"] not in files),
            "no clips": sorted(pid for pid in pieces if not by_piece.get(pid)),
            "next missing": sorted(pid for pid, piece in pieces.items() if piece.get("next") and piece["next"] not in pieces),
            "no close": sorted(track for track, pids in tracks.items() if "close" not in {pieces[pid].get("story") for pid in pids}),
            "pieces a track": dict(sorted(Counter(len(pids) for pids in tracks.values()).items()))}


def let_in(var: Path, style: str) -> set[str]:
    listed = Path(var) / "studio" / style / "admitted.txt"
    if not listed.is_file():
        return set()
    return {line.split()[0] for line in listed.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}


def players(style: str):
    """Who plays a take of a family of a style: a function (family, take) -> "" for the house's own players, the band's, the company's or
    the act's name, or None for a family the plan does not have."""
    if style == "house":
        from freerock.studio import club, house
        families = {fam.name: fam for fam in house.PLAN}
        return lambda family, take: club.act_of(families[family], take) if family in families else None
    from freerock.studio import build, orchestra
    families = {fam.name: fam for fam, _ in build.plan() if fam.character.style == style}
    return lambda family, take: orchestra.band_of(families[family], take) if family in families else None


def without_word(var: Path, style: str, tracks: list[str]) -> list[tuple[str, str]]:
    """The tracks (style/family/take) that a band, a company or an act plays and admitted.txt does not let in, with who plays them."""
    admitted, who = let_in(var, style), players(style)
    out = []
    for track in tracks:
        _, family, take = track.split("/")
        player = who(family, int(take))
        if player and "%s/%s" % (family, take) not in admitted:
            out.append((track, player))
    return out


def clean(var: Path, style: str, tracks: list[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """The tracks (style/family/take) first written after the gate began and not let in, with when; and the tracks with no sheet."""
    admitted = let_in(var, style)
    late, sheetless = [], []
    for track in tracks:
        sheet = Path(var) / "studio" / track / "sheet.json"
        if not sheet.is_file():
            sheetless.append(track)
            continue
        history = json.loads(sheet.read_text(encoding="utf-8")).get("history") or []
        first = str(history[0].get("when") or "")[:16] if history else ""
        if first >= GATE_BEGAN and track.split("/", 1)[1] not in admitted:
            late.append((track, first))
    return late, sheetless


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Every bucket whole, and nothing in one the gate did not let in.")
    parser.add_argument("styles", nargs="*", help="the styles to check: knight, warcraft, house (all three if none)")
    parser.add_argument("--var", default=str(VAR))
    args = parser.parse_args(argv)
    for style in args.styles:
        if style not in STYLES:
            parser.error("%r is not a style (%s)" % (style, ", ".join(STYLES)))
    var, faults = Path(args.var), 0
    for style in args.styles or STYLES:
        folder = bucket_of(var, style)
        if not (folder / "bucket.json").is_file():
            print("%s: no bucket at %s" % (style, folder))
            faults += 1
            continue
        found = whole(folder)
        late, sheetless = clean(var, style, found["tracks"])
        missing = sum(len(found[name]) for name in ("no file", "no clips", "next missing", "no close"))
        print("%s (version %s): %d tracks, %d pieces, %d clips; clips with no file %d, pieces with no clips %d, pieces whose next is not "
              "in the bucket %d, tracks with no close %d; pieces a track %s" % (
                  style, found["version"], len(found["tracks"]), found["pieces"], found["clips"], len(found["no file"]), len(found["no clips"]),
                  len(found["next missing"]), len(found["no close"]), found["pieces a track"]))
        for name in ("no file", "no clips", "next missing", "no close"):
            if found[name]:
                print("   %s, e.g. %s" % (name, ", ".join(found[name][:5])))
        print("   %s: first written after %s and not let in: %d%s; with no sheet (older than the sheets): %d" % (
            "CLEAN" if not late else "NOT CLEAN", GATE_BEGAN, len(late), (" — " + ", ".join("%s (%s)" % each for each in late[:8])) if late else "",
            len(sheetless)))
        strangers = without_word(var, style, found["tracks"])
        print("   %s: a band's, a company's or an act's and not let in on Sky's word: %d%s" % (
            "CLEAN" if not strangers else "NOT CLEAN", len(strangers), (" — " + ", ".join("%s (%s)" % each for each in strangers[:8])) if strangers else ""))
        faults += missing + len(late) + len(strangers)
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
