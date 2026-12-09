"""Which old songs to rework next (2026-12-09, the owner, who had liked nearly every new song: "just keep making 4 new songs for every
old one you iterate, with the new composer rules"). A rework (studio.rework, tools/rework.py) keeps a song's family, title and tunes and
writes everything else anew; this says which of the old songs to give one, in order, and changes nothing.

    cd app && uv run --no-sync python ../tools/rework_next.py [knight warcraft house] [--n 20] [--any-mode] [--names]
    ... uv run --no-sync --with numba python ../tools/rework_next.py knight --n 10 --check
        the same, each song listed reworked on paper first (a second or two each), and one that cannot be said with why (a House
        riff wider than the House composer lets a hook be, a theme nobody sings whole)

FIRST the songs that were in the player on the evening of 24 November, the last one the owner liked (var/audit/code-audit-2026-12-04.md,
section 9; the songs that came in after it were rested on 26 November, [audit-1126]): a take whose sheet's first draft was written
before its style's last bucket build ahead of that evening (EVENING: the builds that evening played, var/passes/rebuild-morning-1124.log,
rebuild-warcraft-1124g.out, rebuild-house-1124g.out). A sheet first written later is another song than the one heard then. THEN the
songs heard most (var/plays.sqlite3: how many times the pieces of each take's lead were played), THEN the rest. Within each of those, the
take heard most first, and a family's second take only after every family there has had one: sister takes share their changes, and
two of them reworked one after the other would be the same changes twice.

LEFT OUT, and counted: a take with no sheet (staged before sheets were kept: its recordings are all it has, and a rework needs its
tunes written down); a song the new composers wrote (it is not old) or reworked already; a take of a family the plan no longer has or
has changed since (a family that has takes never changes; one written again in another metre is another song); a song with a standing
Bad (var/log/verdicts.jsonl as the server reads it, or resting under [bad]); and a song in a metre or a mode new music is not written
in (next_takes.NEW_SONGS: Knight Rock in 4/4, Warcraft in 4/4, 6/8 or 3/4, all in minor, dorian or phrygian; House in those modes),
unless --any-mode, which offers every song in a metre the composer writes (4/4, 3/4, 6/8). (The owner's rule for darkness is for new
music, "what is made already stays as it is", 2026-11-23; whether a rework of a song in a major mode is new music is theirs to say.)
"""
from __future__ import annotations

import argparse
import collections
import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import next_takes  # noqa: E402  (NEW_SONGS: the metres and modes new music is written in)

VAR = Path(__file__).resolve().parent.parent / "var"
STYLES = ("knight", "warcraft", "house")
# Each style's last bucket build before the evening of 24 November (the player page was opened at 18:09): what it put in is what that
# evening played. Knight Rock's from 08:46 (rebuild-morning-1124.log), Warcraft's from 16:24 (rebuild-warcraft-1124g.out), House's from
# 16:20 (rebuild-house-1124g.out); a take was put in if it was staged when the build began.
EVENING = {"knight": "2026-11-24T08:46:39", "warcraft": "2026-11-24T16:24:01", "house": "2026-11-24T16:20:54"}
DARK = next_takes.DARK
WRITES = ("4/4", "3/4", "6/8")            # the metres the composer writes (compose.material.STRONG)


@dataclass
class Old:
    """An old song that may be reworked."""
    track: str                             # style/family/take
    title: str
    written: str                           # when its sheet's first draft was written
    evening: bool                          # in the player on the evening of 24 November
    plays: int                             # how many times the pieces of its lead were played
    key: str
    metre: str

    @property
    def family(self) -> str:
        return self.track.split("/")[1]


def plays_of(var: Path) -> dict[str, int]:
    """How many times the pieces of each take's lead were played (var/plays.sqlite3, its parts' counts), by track."""
    path = Path(var) / "plays.sqlite3"
    out: dict[str, int] = collections.Counter()
    if not path.is_file():
        return out
    with sqlite3.connect("file:%s?mode=ro" % path, uri=True) as db:
        for track, plays in db.execute("select track, plays from parts where channel = 'lead'"):
            out[track] += plays
    return out


def bad_of(var: Path) -> set[str]:
    """The tracks a Bad stands for (var/log/verdicts.jsonl, read as the server reads it). An error where a line of the log cannot be
    read: a Bad that cannot be read is not a song that may be reworked."""
    from freerock.verdicts import Verdicts
    said = Verdicts(Path(var) / "log" / "verdicts.jsonl")
    if said.unread:
        raise ValueError("The verdicts cannot all be read: %s" % "; ".join(said.unread))
    return set(said.tracks("bad"))


def resting_of(var: Path, style: str) -> dict[str, str]:
    """A style's resting songs (family/take) with the tag each rests under ("" where none)."""
    path = Path(var) / "studio" / style / "resting.txt"
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else ():
        if not line.strip() or line.startswith("#"):
            continue
        name, _, rest = line.strip().partition(" ")
        out[name] = rest[1:rest.index("]")] if rest.startswith("[") and "]" in rest else ""
    return out


def allowed(style: str, fam, any_mode: bool) -> bool:
    """Whether a family's songs may be reworked: in a metre and a mode new music is written in (NEW_SONGS; House in a dark mode), or with
    `any_mode` in any metre the composer writes."""
    if style == "house":
        return any_mode or fam.mode in DARK
    if any_mode:
        return fam.metre in WRITES
    return not next_takes.barred(fam)


def offered(var: Path, style: str, families, any_mode: bool = False, bad: set[str] | None = None,
            plays: dict[str, int] | None = None) -> tuple[list[Old], collections.Counter]:
    """A style's old songs that may be reworked, in the order to rework them (see the module's account), and how many were left out
    and why. `families` finds a family as planned now (studio.rework.planned; given in a test), and `unlike` says how a sheet differs
    from it."""
    from freerock.studio import rework
    from freerock.studio.score import Sheet
    bad = bad_of(var) if bad is None else bad
    plays = plays_of(var) if plays is None else plays
    resting = resting_of(var, style)
    left: collections.Counter = collections.Counter()
    found = []
    for meta in sorted((Path(var) / "studio" / style).glob("*/*/track.json")):
        folder = meta.parent
        name = "%s/%s" % (folder.parent.name, folder.name)
        track = "%s/%s" % (style, name)
        path = folder / "sheet.json"
        if not path.is_file():
            left["no sheet (staged before sheets were kept)"] += 1
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        writer = (data.get("about") or {}).get("writer") or {}
        if writer.get("name") == "compose":
            left["reworked already" if writer.get("rework") else "the new composers' own"] += 1
            continue
        fam = families(style, folder.parent.name)
        if fam is None:
            left["its family no longer planned"] += 1
            continue
        if rework.unlike(Sheet.from_dict(dict(data, parts={})), fam):         # (its form and tempo: its notes are not needed here)
            left["its family planned otherwise since (another metre or form)"] += 1
            continue
        if not allowed(style, fam, any_mode):
            left["a metre or a mode new music is not written in"] += 1
            continue
        if track in bad or resting.get(name) == "bad":
            left["a standing Bad"] += 1
            continue
        history = data.get("history") or [{}]
        written = str(history[0].get("when") or "")
        found.append(Old(track, str(data.get("title") or ""), written, bool(written) and written < EVENING[style], int(plays.get(track, 0)),
                         fam.key if style == "house" else fam.key.name, "4/4" if style == "house" else fam.metre))
    return ordered(found), left


def ordered(found: list[Old]) -> list[Old]:
    """The songs in the order to rework them: those of the evening of 24 November, then those heard, then the rest; within each, the
    most heard first, a family's second take after every family's first."""
    out = []
    for tier in (lambda old: old.evening, lambda old: not old.evening and old.plays > 0, lambda old: not old.evening and not old.plays):
        mine = sorted((old for old in found if tier(old)), key=lambda old: (-old.plays, old.track))
        rounds: dict[str, int] = collections.Counter()
        ranked = []
        for old in mine:
            ranked.append((rounds[old.family], len(ranked), old))
            rounds[old.family] += 1
        out += [old for _, _, old in sorted(ranked, key=lambda each: (each[0], each[1]))]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Which old songs to rework next, in order (nothing is changed).")
    parser.add_argument("styles", nargs="*", metavar="style", help="knight, warcraft or house (all three where none is said)")
    parser.add_argument("--n", type=int, default=20, help="how many of each style to list (0: all)")
    parser.add_argument("--any-mode", action="store_true", help="also songs in a mode or metre new music is not written in (one the composer writes)")
    parser.add_argument("--names", action="store_true", help="only the tracks, a line each, in order")
    parser.add_argument("--check", action="store_true", help="rework each one listed on paper, and say which cannot be reworked and why")
    args = parser.parse_args(argv)
    unknown = [style for style in args.styles if style not in STYLES]
    if unknown:
        parser.error("no such style: %s (the styles are %s)" % (", ".join(unknown), ", ".join(STYLES)))
    from freerock.studio import rework
    bad, plays = bad_of(VAR), plays_of(VAR)
    for style in args.styles or STYLES:
        found, left = offered(VAR, style, rework.planned, args.any_mode, bad, plays)
        shown = found if not args.n else found[:args.n]
        failed = {}
        if args.check:
            from freerock.studio.score import Sheet
            for old in shown:
                try:
                    rework.rework(Sheet.load(VAR / "studio" / old.track / "sheet.json"))
                except (LookupError, ValueError) as error:
                    failed[old.track] = str(error)
        if args.names:
            print("\n".join(old.track for old in shown if old.track not in failed))
            for track, why in failed.items():
                print("%s: cannot be reworked: %s" % (track, why), file=sys.stderr)
            continue
        evening = sum(1 for old in found if old.evening)
        heard = sum(1 for old in found if not old.evening and old.plays)
        print("%s: %d old songs may be reworked (%d of the evening of 24 November, %d heard since, %d never heard); left out: %s" % (
            style, len(found), evening, heard, len(found) - evening - heard,
            ", ".join("%d %s" % (count, why) for why, count in left.most_common()) or "none"))
        for rank, old in enumerate(shown, 1):
            print("  %3d %-46s %-28s %-18s %-4s %s %4d plays%s" % (rank, old.track, old.title[:28], old.key, old.metre,
                                                                  "24 Nov" if old.evening else "      ", old.plays,
                                                                  "  CANNOT BE REWORKED: %s" % failed[old.track] if old.track in failed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
