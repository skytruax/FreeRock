"""Revises a staged song's music sheet and has it performed again (docs/songwriting.md 0.2, the standing cycle's old songs): a
change to the music, made as a musician would, written into the sheet's history with why, and the take before it kept beside it
so that the two can be heard at one loudness; it stays only on the listener's word. (Until 2026-12-04 it stayed where a judge's
scores rose: docs/plan.md, the standing cycle.)

    cd app && uv run --no-sync --with numba python ../tools/revise.py knight/anywhere-barroom-blues-2/2 --recipe <file> [--dry]
        the recipe is a Python file with `revise(sheet) -> (what, why)`, which changes the sheet it is given; --dry changes
        nothing on the drive and says what it would change; --later changes the sheet and keeps the take of before, and leaves the
        performing to the next list that comes to the song (a night's lane, with the renders' processors); --why "..." is written
        into the sheet's history as why, in place of the recipe's own (tools/rework.py: an old song reworked)
    ... revise.py warcraft/coast-sea-king-3/1 --swap "full choir" violins --why "Kraken Admiral, 2.74/2.53: ..." --later
        gives the tune to another instrument (`swap_of`, the proven move), by the octave nearest its home or by --octaves
    ... revise.py knight/anywhere-barroom-blues-2/2 --back
        puts the take as it was before its last revision back, and its sheet's, and says which revision that is; said again, it goes
        one revision further back

Every revision keeps the take as it stands before it (`keep`), in var/studio-demo/before-revise/<style>/<family>/<take>: the first in
that folder itself, each later one beside its files in r<the revision its sheet holds>. (2026-12-04, the audit: until then a take was
kept only where none was kept yet, so --back after a second revision put back the take from before the first, and a revision that had
been kept was gone: Smoking Crown II, 1 December.) --back keeps the take it puts back from in the same way, so nothing this tool writes
over is lost, and nothing kept is ever removed by it.

A revised sheet is what the song is: a lane that comes to the song again (a list of it, a re-render) performs the revised sheet,
not a new first draft (`studio.sheet.revised_of`).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from freerock.studio import sheet as sheets
from freerock.studio.score import Sheet

VAR = sheets.VAR
KEPT = ("track.json", "sheet.json", "measured.json")     # what is kept of a take beside its recordings
LATER = re.compile(r"r(\d+)(?:-(\d+))?")                  # a later take kept: r<revision>, and r<revision>-2 for another take of that revision


def recipe_of(path: Path):
    spec = importlib.util.spec_from_file_location("recipe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.revise


def swap_of(tag: str, player: str, octaves: int | None = None, why: str = ""):
    """The move the judges have answered to most (docs/songwriting.md, "Who carries the tune"; 28 November: a Warcraft choir carrying the
    tune half as much again as the next voice, given to the violins, rose in 13 songs of 14; a heavy Knight Rock song's low brass given to
    its band's own lead guitar an octave up, 7 of 7; a slow song's high whistle given to the fiddle an octave down, 7 of 7): a recipe that
    gives the tune — the song's busiest lead voice, which must be `tag` — to `player`, by whole octaves (`octaves`; by default the shift that
    puts the tune's middle nearest the player's home), as orchestra.give_tune does (the writer gives a slow horn tune to the violins so,
    29 November). Nothing else changes."""
    from freerock.studio import orchestra

    if player not in orchestra.INSTRUMENTS:
        raise KeyError("%r is not an instrument the orchestra has" % player)

    def revise(sheet: Sheet) -> tuple[str, str]:
        what = orchestra.give_tune(sheet, tag, player, octaves)
        return what, why or "who carries the tune is what the judges have answered to most (docs/songwriting.md, \"Who carries the tune\")"

    return revise


def counts(sheet: Sheet) -> dict[str, tuple[int, float]]:
    """Every part's notes and how loud they are on average, for saying what a revision moved."""
    out = {}
    for channel, parts in sheet.parts.items():
        for name, voice in parts.items():
            if voice.notes:
                out["%s: %s" % (channel, name)] = (len(voice.notes), sum(note.loud for note in voice.notes) / len(voice.notes))
    return out


def played(sheet: Sheet) -> dict[str, tuple]:
    """What each part is played by and every note of it, to see that a change is one though it leaves the count of notes and their strength as they were (a chord's third, 2026-11-25; a voice)."""
    return {"%s: %s" % (channel, name): (voice.instrument, tuple((round(note.start, 4), round(note.length, 4), note.pitch, round(note.loud, 4)) for note in voice.notes))
            for channel, parts in sheet.parts.items() for name, voice in parts.items() if voice.notes}


def before_of(track: str) -> Path:
    return VAR / "studio-demo" / "before-revise" / track


def held(folder: Path) -> int:
    """The revision a take's sheet holds: how long its history is. 0 for a take with no sheet (an older song, staged before sheets were kept)."""
    path = Path(folder) / "sheet.json"
    return len(json.loads(path.read_text(encoding="utf-8")).get("history") or []) if path.is_file() else 0


def of_take(folder: Path, every: bool = False) -> list[Path]:
    """A take's files that are kept: its recordings, its sheet and what the desk wrote of it (every file, for a kept take that is put
    back). Its track.json is last: a kept take is known by it, as a staged one is (the last thing a performance writes), so one half
    copied is not taken for a take."""
    found = [path for path in Path(folder).iterdir() if path.is_file() and (every or path.suffix == ".flac" or path.name in KEPT)]
    return sorted(found, key=lambda path: (path.name == "track.json", path.name))


def kept_takes(track: str) -> list[tuple[int, int, Path]]:
    """Every take kept for a song, in the order --back goes through them from the end: (the revision its sheet holds, which take of that
    revision, its folder). The first kept is in the song's own folder under before-revise, where the only one was until 2026-12-04; each
    later one is beside its files in r<revision>, or r<revision>-2 and so on where a take of that revision is kept already and this is
    another (the song was put back, performed again by a lane, and revised again)."""
    root = before_of(track)
    found = [(held(root), 0, root)] if (root / "track.json").is_file() else []
    for path in root.iterdir() if root.is_dir() else ():
        named = LATER.fullmatch(path.name)
        if named and (path / "track.json").is_file():
            found.append((held(path), int(named.group(2) or 1), path))
    return sorted(found)


def alike(one: Path, other: Path) -> bool:
    """Whether two files hold the same bytes. A recording of the size and time of its copy is taken for it unread (a take's are hundreds
    of megabytes, and a copy keeps the time); a sheet and the other small files are always read, since a revision can leave a sheet's
    size as it was, and some drives keep time to the second."""
    a, b = one.stat(), other.stat()
    if a.st_size != b.st_size:
        return False
    if one.suffix == ".flac" and a.st_mtime_ns == b.st_mtime_ns:
        return True
    with one.open("rb") as first, other.open("rb") as second:
        while True:
            x, y = first.read(1 << 20), second.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def same(folder: Path, kept: Path) -> bool:
    """Whether the take in `folder` is the one kept in `kept`: the same files, each with the same bytes (`alike`)."""
    mine = of_take(folder)
    return {path.name for path in mine} == {path.name for path in of_take(kept)} and all(alike(path, kept / path.name) for path in mine)


def keep(track: str) -> Path:
    """Keeps the take as it stands, whole (copied, not linked: a performance writes over the files it has), and says where. The first take
    kept for a song is in its folder under before-revise; a later one is beside it, in a folder named for the revision its sheet holds
    (`kept_takes`). A take that is kept already — the latest kept of its revision, byte for byte: a song put back and revised again
    stands as the take it was put back from — is not copied again."""
    folder = sheets.path_of(track).parent
    revision, root = held(folder), before_of(track)
    mine = [each for each in kept_takes(track) if each[0] == revision]
    if mine and same(folder, mine[-1][2]):
        return mine[-1][2]
    into = root
    if (root / "track.json").is_file():
        nth = max(each[1] for each in mine) + 1 if mine else 1
        into = root / ("r%d" % revision if nth == 1 else "r%d-%d" % (revision, nth))
    into.mkdir(parents=True, exist_ok=True)
    for path in of_take(folder):
        shutil.copy2(path, into / path.name)
    return into


def revised(track: str, recipe, why: str = "") -> tuple[Sheet, str, str, list[str]]:
    """The song's sheet with the recipe's change in it (nothing saved), what it is, why (`why` where it is given, else the
    recipe's own), and the parts it moved."""
    sheet = Sheet.load(sheets.path_of(track))
    had, was = counts(sheet), played(sheet)
    what, said = recipe(sheet)
    why = why or said
    sheet.revised(what, why, by="the musician")
    now, plays = counts(sheet), played(sheet)
    moved = []
    for name in sorted(set(had) | set(now)):
        a, b = had.get(name, (0, 0.0)), now.get(name, (0, 0.0))
        if a[0] != b[0] or abs(a[1] - b[1]) > 1e-9:
            moved.append("%-34s %d notes at %.2f -> %d notes at %.2f" % (name, a[0], a[1], b[0], b[1]))
        elif was.get(name) != plays.get(name):
            moved.append("%-34s %d notes, other pitches or another voice" % (name, b[0]))
    if not moved:
        raise ValueError("The recipe changed nothing in %s" % track)
    return sheet, what, why, moved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Revise a song's music sheet and perform it again.")
    parser.add_argument("track", help="style/family/take")
    parser.add_argument("--recipe", help="a Python file with revise(sheet) -> (what, why)")
    parser.add_argument("--dry", action="store_true", help="say what would change; change nothing")
    parser.add_argument("--later", action="store_true", help="change the sheet now; the next list that comes to the song performs it")
    parser.add_argument("--back", action="store_true", help="put the take of before the last revision back; again, the one before that")
    parser.add_argument("--swap", nargs=2, metavar=("VOICE", "INSTRUMENT"), help="give the tune (the busiest lead voice, VOICE) to INSTRUMENT (`swap_of`)")
    parser.add_argument("--octaves", type=int, default=None, help="with --swap: by this many octaves (by default the nearest the instrument's home)")
    parser.add_argument("--why", default="", help="why this song, for its sheet's history: with --swap, said (what the judges gave it, what "
                                                  "carried its tune); with --recipe, in place of the recipe's own")
    args = parser.parse_args(argv)
    folder = sheets.path_of(args.track).parent
    kept = before_of(args.track)
    if args.back:
        takes = kept_takes(args.track)
        if not takes:
            raise FileNotFoundError("Nothing is kept from before the revision of %s (%s)" % (args.track, kept))
        # The take of before the last revision that stands: the latest kept whose sheet holds an earlier revision than the song's now.
        # (An older song has no sheet and neither has the take kept for it: the one in the song's own folder is the one from before.)
        standing = held(folder)
        older = [each for each in takes if (each[0] < standing if standing else not each[1])]
        if not older:
            raise FileNotFoundError("Nothing is kept from before revision %d of %s (%s)" % (standing, args.track, kept))
        revision, _, source = older[-1]
        if same(folder, source):                # (an older song put back already: it has no revision to tell that by)
            print("%s: it stands as the take kept from before: nothing to put back" % args.track)
            return 0
        aside = keep(args.track)                # (the take it is put back from, kept as every take this tool writes over is)
        for path in of_take(source, every=True):
            shutil.copy2(path, folder / (path.name + ".back"))
            (folder / (path.name + ".back")).replace(folder / path.name)
        # (28 November: the files put back keep the times they had, and tools/gate.py takes a reading as of a take while the take's track.json
        # is older than the reading, so a reading of the revision made under a gate's label before it was put back — the gate reads what is
        # performed again while it goes round — would stand for the take of before, which never had it. The take as it stands now is newer
        # than any reading of either, and the gate reads it again.)
        # (29 November: and newer by the minute a reading's time is kept to. A reading is dated by the minute its recordings were read
        # (tools/judges.py), and the gate takes a take to be performed again only when its track.json is a minute newer than that
        # (gate.performed_since): Poisoned Throne's revision, read by the night's gate from 05:07 and put back at 05:07:45, kept its
        # reading. The take put back is dated by the next whole minute, so that no reading begun before it was put back stands for it.)
        then = (int(time.time()) // 60 + 1) * 60
        os.utime(folder / "track.json", (then, then))
        if not revision:
            print("%s: the take of before is back, an older song's, kept with no sheet" % args.track)
        else:
            # (What was revised before 2026-12-04 has one take kept, from before its first revision: the takes between are not there.)
            lost = list(range(revision + 1, standing))
            between = "" if not lost else "; revision %d was not kept as a take" % lost[0] if len(lost) == 1 \
                else "; revisions %d to %d were not kept as takes" % (lost[0], lost[-1])
            print("%s: revision %d of its sheet is back, the take as it stood before revision %d%s" % (args.track, revision, revision + 1, between))
        print("  the take it was put back from is kept in %s" % aside)
        further = [each[0] for each in older if each[0] < revision]
        if further:
            print("  --back again puts back revision %d" % further[-1])
        return 0
    if bool(args.recipe) == bool(args.swap):
        parser.error("say which recipe, or --swap, or --back")
    if args.swap and not args.why:
        parser.error("--swap says --why: the song's reading and what carried its tune, for its sheet's history")
    recipe = swap_of(args.swap[0], args.swap[1], args.octaves, args.why) if args.swap else recipe_of(Path(args.recipe))
    sheet, what, why, moved = revised(args.track, recipe, args.why if args.recipe else "")
    print("%s, revision %d: %s (%s)" % (args.track, sheet.revision, what, why))
    print("\n".join("  " + row for row in moved))
    if args.dry:
        return 0
    # The take as it is, kept whole before anything of it is written over: every revision keeps the one before it (2026-12-04).
    keep(args.track)
    if args.later:
        sheet.save(sheets.path_of(args.track))
        print("%s: its sheet is revised and the take of before kept; the next list that comes to it performs it" % args.track)
        return 0
    from freerock.studio import reaper
    reaper.configure()
    made = sheets.perform(sheet)
    print("performed: %s" % json.dumps({key: value for key, value in made.items() if key in ("title", "seconds", "problems")}, ensure_ascii=False))
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
