"""Rests staged songs (they stay staged and on the listening pages, and are kept out of the player) and brings them back.

(2026-11-26, the audit after "most of the music we heard last night sucked, the new bands a lot of time just sound random, it got
worse not better": of the 79 songs heard that evening 49 had come into the player since the evening before, each one for the first
time, since a song never heard comes first. What came in between the last evening that was liked and the one that was not is
taken out again as a whole, and comes back song by song as it is tested against the library: tools/gate.py.)

    cd app && uv run --no-sync python ../tools/rest.py since knight 2026-11-24T08:40 --tag audit-1126 --why "what was found"
        rests every take of the families whose first take was written at that time or after it
    ... rest.py back knight --tag audit-1126 [family/take ...]
        brings back the songs rested under a tag: all of them, or the ones named (and writes them down as let in: admitted.txt)
    ... rest.py new knight --tag new-1127 --why "new: not through the gate yet"
        rests every staged take the style's bucket does not have, a new family's and a further take of an older one alike,
        unless it was let in by hand (admitted.txt). var/passes/rebuild.sh does this before every build, so that nothing
        is in the player before it has been held to the library
    ... rest.py tag knight --tag audit-1126 --to retold-1126 --why "told another way each time: out until written again" [family/take ...]
        moves resting songs to another tag (all under the tag, or the ones named; with --since 2026-11-26T14:11 only those whose
        sheet was written then or after: the ones written again). A song is brought back by its tag, and the judges are given a
        tag to read: what is to stay out whatever they say rests under a word of its own
    ... rest.py these knight --tag audit-1126 --why "came in unread" family/take ...
        rests the songs named, whether the player has them or not (2026-11-26: fifteen further takes that came into the player with the
        morning's builds unread, before every take the player did not have was rested; and what the listener lets in and wants out again)
    ... rest.py list knight
    ... rest.py heard knight [--dry]
        takes in the listener's verdicts (var/log/verdicts.jsonl, read as the server reads it): every resting take of the style with a
        standing Good comes back and is let in (admitted.txt, with the Good's time), and every take of it that is not resting and has a
        standing Bad rests under [bad]. Each one moved is said, and why; --dry says and moves nothing. It reads no judge's reading.
        (2026-12-04: "new fixed songs, so fix them or delete them": every song was rested, and a song comes into the player only on the
        listener's Good, given on the page of songs to hear, tools/hear_page.py.) var/passes/rebuild.sh does this before `new`

A style's resting songs are the lines of var/studio/<style>/resting.txt (freerock.pieces.resting reads them when the style's
bucket is built): "family/take [tag] why". A change is heard after the bucket is built again (var/passes/rebuild.sh <style>).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
from pathlib import Path

VAR = Path(__file__).resolve().parent.parent / "var"
HEAD = "# Songs staged and kept out of the player for now, one a line (family/take and why). A line taken out brings its song back at the next build.\n"
LET_IN = "# Songs let into the player by hand or by the gate (family/take, from which tag): tools/rest.py new does not rest these."


def path_of(var: Path, style: str) -> Path:
    return Path(var) / "studio" / style / "resting.txt"


def written(folder: Path) -> str:
    """When a staged take was first written (its sheet's first revision), or "" for one from before there were sheets."""
    sheet = Path(folder) / "sheet.json"
    if not sheet.is_file():
        return ""
    history = json.loads(sheet.read_text(encoding="utf-8")).get("history") or []
    return str(history[0].get("when") or "") if history else ""


def begun_since(var: Path, style: str, since: str) -> list[str]:
    """Every staged take (family/take) of the families whose first take was written at `since` or after it: the songs that are
    new since then. A new take of an older family is not one of them, nor a take from before there were sheets."""
    first: dict[str, str] = {}
    takes: dict[str, list[str]] = {}
    for track in sorted((Path(var) / "studio" / style).glob("*/*/track.json")):
        folder = track.parent
        when = written(folder)
        family = folder.parent.name
        takes.setdefault(family, []).append("%s/%s" % (family, folder.name))
        first[family] = min(first.get(family, when), when)       # (a take with no sheet is older than any: "")
    return sorted(name for family, names in takes.items() if first[family] >= since for name in names)


def lines_of(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def _write(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".txt.part")
    part.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    os.replace(part, path)


def rest(var: Path, style: str, names: list[str], tag: str, why: str) -> list[str]:
    """Adds a line for each named song that has none yet; returns the songs added."""
    if not tag or " " in tag or "]" in tag:
        raise ValueError("A tag is one word (audit-1126), not %r" % tag)
    path = path_of(var, style)
    lines = lines_of(path) or [HEAD.rstrip("\n")]
    resting = {line.split(" ", 1)[0] for line in lines if line.strip() and not line.startswith("#")}
    added = [name for name in names if name not in resting]
    for name in added:
        if name.count("/") != 1:
            raise ValueError("A song is said as its family and take (meadow-01/2), not %r" % name)
    _write(path, lines + ["%s [%s] %s" % (name, tag, why) for name in added])
    return added


def back(var: Path, style: str, tag: str, names: list[str] | None = None) -> list[str]:
    """Takes out the lines of a tag (all of them, or those of the songs named); returns the songs brought back."""
    path = path_of(var, style)
    kept, out = [], []
    for line in lines_of(path):
        name, _, said = line.partition(" ")
        if not line.startswith("#") and said.startswith("[%s]" % tag) and (names is None or name in names):
            out.append(name)
        else:
            kept.append(line)
    if out:
        _write(path, kept)
        # What is brought back is let in: the next build's look for new songs (`new_songs`) does not rest it again.
        let_in = path.with_name("admitted.txt")
        _write(let_in, (lines_of(let_in) or [LET_IN]) + ["%s [%s]" % (name, tag) for name in out if name not in names_in(let_in)])
    return out


def retag(var: Path, style: str, tag: str, to: str, names: list[str] | None = None, why: str = "", since: str = "") -> list[str]:
    """Moves songs resting under one tag to another: all of them, or the ones named; with `since`, only those whose sheet was first written at
    that time or after it (the ones written again since). The reason is said anew where one is given, and kept where not. Returns the songs moved.
    (2026-11-26: the takes told another way each time rest with the other new songs, and are to stay out even where the judges pass them, until
    they are written again plainly: `back` brings back by tag, and tools/gate.py reads by tag.)"""
    if not to or " " in to or "]" in to:
        raise ValueError("A tag is one word (retold-1126), not %r" % to)
    path = path_of(var, style)
    kept, moved = [], []
    for line in lines_of(path):
        name, _, said = line.partition(" ")
        if (not line.startswith("#") and said.startswith("[%s]" % tag) and (names is None or name in names)
                and (not since or written(Path(var) / "studio" / style / name) >= since)):
            kept.append(("%s [%s] %s" % (name, to, why or said[len(tag) + 2:].strip())).rstrip())
            moved.append(name)
        else:
            kept.append(line)
    if moved:
        _write(path, kept)
    return moved


def names_in(path: Path) -> set[str]:
    return {line.split(" ", 1)[0] for line in lines_of(path) if line.strip() and not line.startswith("#")}


def in_player(var: Path, style: str) -> set[str]:
    """The songs (family/take) the style's bucket has, as its index says."""
    indexes = sorted((Path(var) / "buckets" / style).glob("*/bucket.json"))
    if not indexes:
        raise ValueError("The %s style has no bucket (%s): there is nothing to tell a new song from" % (style, Path(var) / "buckets" / style))
    found = set()
    for index in indexes:
        for piece in json.loads(index.read_text(encoding="utf-8"))["pieces"].values():
            source = str(piece.get("source") or "")
            if source.startswith(style + "/"):
                found.add(source.split("/", 1)[1])
    return found


def new_songs(var: Path, style: str) -> list[str]:
    """The staged takes that are new to the player: every one the bucket does not have, that is neither resting nor let in (admitted.txt). A new
    family's take and a further take of a family the player has are held alike: a further take is written and mixed by the writer and the desk as
    they are that night, days on from the take that is liked, and until 2026-11-26 it went in unread like everything else."""
    resting = names_in(path_of(var, style))
    let_in = names_in(path_of(var, style).with_name("admitted.txt"))
    has = in_player(var, style)
    out = []
    for track in sorted((Path(var) / "studio" / style).glob("*/*/track.json")):
        name = "%s/%s" % (track.parent.parent.name, track.parent.name)
        if name not in resting and name not in let_in and name not in has:
            out.append(name)
    return out


# Where a verdict was given, as `heard` says it.
WHERE = {"listen": "the page of songs to hear", "phone": "the phone", "page": "the player page", "game": "the game"}


class Unheard(Exception):
    """The listener's verdicts cannot be read whole. Nothing is moved on them then: a verdict passed over could keep out a song called
    good, or leave in one called bad."""


def verdicts_of(var: Path):
    """The listener's verdicts as they stand, read from the server's log (var/log/verdicts.jsonl) by freerock.verdicts, as the server
    reads it at its start; None where there is no log yet. Raises Unheard where the log, or any line of it, cannot be read."""
    from freerock import verdicts                 # (here: the other commands need nothing of the server's)
    path = Path(var) / "log" / "verdicts.jsonl"
    if not path.exists():
        return None
    if not path.is_file():
        raise Unheard("%s cannot be read: it is not a file" % path)
    try:
        kept = verdicts.Verdicts(path)
    except (OSError, ValueError) as error:         # (a log that is not text raises UnicodeDecodeError, a ValueError)
        raise Unheard("%s cannot be read: %r" % (path, error)) from error
    if kept.unread:
        raise Unheard("\n".join(kept.unread))
    return kept


def heard(var: Path, style: str, dry: bool = False) -> dict[str, list[str]] | None:
    """Takes in the listener's verdicts on a style's takes: only their Good brings a song into the player, and their Bad keeps one out.

    Every resting take with a standing Good comes back and is let in (admitted.txt: "family/take [the tag it rested under] the
    owner's Good, <its time>"), as `back` lets one in; a take with a standing Good that does not rest and is not let in yet (staged
    since the last build) is let in, so that `new` does not rest it. A Good given before the take was last performed (its track.json,
    the last thing a performance writes, is newer than the Good) was of a take that is no longer there: the take stays as it is, to
    be heard again. Every take that does not rest and has a standing Bad rests under [bad], "the owner's Bad, <its time>". A take with
    no verdict, or one taken back, stays as it is. No judge's reading is read.

    Returns what it did, as sentences by kind ("back", "let in", "rests", "held", and "not staged" for verdicts on takes that are not
    staged), or None where no verdict has been given yet. With `dry` it says, and changes nothing. Raises Unheard where the verdicts
    cannot be read, or one of this style says no time, before anything is changed."""
    from freerock import verdicts
    kept = verdicts_of(var)
    if kept is None:
        return None
    path = path_of(var, style)
    lines = lines_of(path)
    resting: dict[str, str] = {}                  # family/take -> the tag it rests under
    for line in lines:
        name, _, said = line.partition(" ")
        if line.strip() and not line.startswith("#"):
            resting[name] = said[1:said.index("]")] if said.startswith("[") and "]" in said else ""
    let_in = path.with_name("admitted.txt")
    admitted = names_in(let_in)
    done: dict[str, list[str]] = {"back": [], "let in": [], "rests": [], "held": [], "not staged": []}
    coming, resting_now, letting_in = set(), [], []
    for track, entry in sorted(kept.standing.items()):
        if verdicts.named(track)["style"] != style:
            continue
        verdict, at = entry["verdict"], entry.get("at")
        try:
            given = datetime.datetime.fromisoformat(str(at)).timestamp()
        except ValueError as error:
            raise Unheard("The verdict that stands for %s says no time that can be read (%r): %s" % (track, at, error)) from error
        if not verdicts.well_named(track) or not (Path(var) / "studio" / track / "track.json").is_file():
            done["not staged"].append("%s (%s)" % (track, verdict))
            continue
        name, where = track.split("/", 1)[1], WHERE.get(entry.get("from"), entry.get("from") or "it is not said where")
        if verdict == "bad":
            if name not in resting:
                resting_now.append("%s [bad] the owner's Bad, %s" % (name, at))
                done["rests"].append("%s: %s rests under [bad]: the owner's Bad, %s (from %s)" % (style, name, at, where))
            continue
        if name not in resting and name in admitted:
            continue                              # (in the player, or let in for the next build, already)
        made = (Path(var) / "studio" / track / "track.json").stat().st_mtime
        if made > given:
            done["held"].append("%s: %s %s: it was performed again at %s, after the owner's Good of %s: to be heard again" % (
                style, name, "stays resting" if name in resting else "is not let in",
                datetime.datetime.fromtimestamp(made).astimezone().isoformat(timespec="seconds"), at))
            continue
        letting_in.append("%s [%s] the owner's Good, %s" % (name, resting.get(name) or "good", at))
        if name in resting:
            coming.add(name)
            done["back"].append("%s: %s comes back from [%s]: the owner's Good, %s (from %s)" % (style, name, resting[name], at, where))
        else:
            done["let in"].append("%s: %s is let in, not resting: the owner's Good, %s (from %s)" % (style, name, at, where))
    if not dry:
        # (As `back` does: the resting list first, then what is let in. Said again, this moves nothing more.)
        if coming or resting_now:
            _write(path, [line for line in (lines or [HEAD.rstrip("\n")]) if line.startswith("#") or line.partition(" ")[0] not in coming]
                   + resting_now)
        if letting_in:
            _write(let_in, (lines_of(let_in) or [LET_IN]) + letting_in)
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rest staged songs, and bring them back.")
    sub = parser.add_subparsers(dest="what", required=True)
    since = sub.add_parser("since")
    since.add_argument("style")
    since.add_argument("when", help="2026-11-24T08:40: families whose first take was written then or after")
    since.add_argument("--tag", required=True)
    since.add_argument("--why", required=True)
    since.add_argument("--dry", action="store_true", help="say which songs, and rest none")
    again = sub.add_parser("back")
    again.add_argument("style")
    again.add_argument("--tag", required=True)
    again.add_argument("songs", nargs="*")
    fresh = sub.add_parser("new")
    fresh.add_argument("style")
    fresh.add_argument("--tag", required=True)
    fresh.add_argument("--why", default="new: not held to the library yet (tools/gate.py)")
    fresh.add_argument("--dry", action="store_true", help="say which songs, and rest none")
    moved = sub.add_parser("tag")
    moved.add_argument("style")
    moved.add_argument("--tag", required=True, help="the tag they rest under now")
    moved.add_argument("--to", required=True, help="the tag they are to rest under")
    moved.add_argument("--why", default="", help="the reason said anew (kept as it is where none is given)")
    moved.add_argument("--since", default="", help="2026-11-26T14:11: only the songs whose sheet was written then or after")
    moved.add_argument("songs", nargs="*")
    named = sub.add_parser("these")
    named.add_argument("style")
    named.add_argument("--tag", required=True)
    named.add_argument("--why", required=True)
    named.add_argument("songs", nargs="+")
    listed = sub.add_parser("list")
    listed.add_argument("style")
    told = sub.add_parser("heard")
    told.add_argument("style")
    told.add_argument("--dry", action="store_true", help="say what the listener's verdicts would move, and move nothing")
    args = parser.parse_args(argv)
    if args.what == "since":
        names = begun_since(VAR, args.style, args.when)
        if args.dry:
            print("\n".join(names))
            print("%s: %d songs begun since %s (none rested: --dry)" % (args.style, len(names), args.when))
            return 0
        added = rest(VAR, args.style, names, args.tag, args.why)
        print("%s: %d songs begun since %s; %d rested now under [%s]. Heard after: var/passes/rebuild.sh %s" % (args.style, len(names), args.when, len(added), args.tag, args.style))
    elif args.what == "new":
        names = new_songs(VAR, args.style)
        if args.dry:
            print("\n".join(names))
            print("%s: %d songs new to the player (none rested: --dry)" % (args.style, len(names)))
            return 0
        added = rest(VAR, args.style, names, args.tag, args.why)
        print("%s: %d songs new to the player rested under [%s], until they are through the gate" % (args.style, len(added), args.tag))
    elif args.what == "back":
        out = back(VAR, args.style, args.tag, args.songs or None)
        print("%s: %d songs brought back from [%s]. Heard after: var/passes/rebuild.sh %s" % (args.style, len(out), args.tag, args.style))
    elif args.what == "these":
        missing = [name for name in args.songs if not (VAR / "studio" / args.style / name / "track.json").is_file()]
        if missing:
            parser.error("not staged in %s: %s" % (args.style, " ".join(missing)))
        added = rest(VAR, args.style, args.songs, args.tag, args.why)
        print("%s: %d songs rested under [%s]%s. Heard after: var/passes/rebuild.sh %s" % (
            args.style, len(added), args.tag, "" if len(added) == len(args.songs) else " (%d were resting already)" % (len(args.songs) - len(added)), args.style))
    elif args.what == "heard":
        if not (VAR / "studio" / args.style).is_dir():
            parser.error("%r is not a style with a studio (%s)" % (args.style, VAR / "studio"))
        try:
            done = heard(VAR, args.style, args.dry)
        except Unheard as error:
            print(error, file=sys.stderr)
            print("%s: the listener's verdicts could not be read: nothing was moved" % args.style, file=sys.stderr)
            return 1
        if done is None:
            print("%s: no verdict has been given yet (%s is not there): nothing was moved" % (args.style, VAR / "log" / "verdicts.jsonl"))
            return 0
        for kind in ("back", "let in", "rests", "held"):
            for line in done[kind]:
                print(line)
        if done["not staged"]:
            print("%s: not staged, so nothing is moved for them: %s" % (args.style, ", ".join(done["not staged"])))
        counts = "%d %s and %d let in on the owner's Good, %d rested on the owner's Bad, %d held (performed again since its Good)" % (
            len(done["back"]), "would be brought back" if args.dry else "brought back", len(done["let in"]), len(done["rests"]), len(done["held"]))
        print("%s: %s" % (args.style, "--dry: nothing was changed; %s" % counts if args.dry else "%s. Heard after: var/passes/rebuild.sh %s" % (counts, args.style)))
    elif args.what == "tag":
        out = retag(VAR, args.style, args.tag, args.to, args.songs or None, args.why, args.since)
        print("%s: %d songs moved from [%s] to [%s]" % (args.style, len(out), args.tag, args.to))
        missing = [name for name in args.songs if name not in out]
        if missing:
            print("%s: not moved (not resting under [%s]%s): %s" % (args.style, args.tag, ", or not written since %s" % args.since if args.since else "", " ".join(missing)))
    else:
        lines = [line for line in lines_of(path_of(VAR, args.style)) if line.strip() and not line.startswith("#")]
        print("\n".join(lines))
        print("%s: %d songs resting" % (args.style, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
