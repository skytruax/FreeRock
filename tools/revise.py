"""Revises a staged song's music sheet and has it performed again (docs/songwriting.md 0.2, the standing cycle's old songs): a
change to the music, made as a musician would, written into the sheet's history with why, and the take before it kept beside it
so that the two can be heard and judged at one loudness; it stays only if the numbers and the judges agree it is better.

    cd app && uv run --no-sync --with numba python ../tools/revise.py knight/anywhere-barroom-blues-2/2 --recipe <file> [--dry]
        the recipe is a Python file with `revise(sheet) -> (what, why)`, which changes the sheet it is given; --dry changes
        nothing on the drive and says what it would change; --later changes the sheet and keeps the take of before, and leaves the
        performing to the next list that comes to the song (a night's lane, with the renders' processors)
    ... revise.py warcraft/coast-sea-king-3/1 --swap "full choir" violins --why "Kraken Admiral, 2.74/2.53: ..." --later
        gives the tune to another instrument (`swap_of`, the proven move), by the octave nearest its home or by --octaves
    ... revise.py knight/anywhere-barroom-blues-2/2 --back
        puts the take as it was before the revision back, and its sheet's

A revised sheet is what the song is: a lane that comes to the song again (a list of it, a re-render) performs the revised sheet,
not a new first draft (`studio.sheet.revised_of`).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
import time
from pathlib import Path

from freerock.studio import sheet as sheets
from freerock.studio.score import Sheet

VAR = sheets.VAR


def recipe_of(path: Path):
    spec = importlib.util.spec_from_file_location("recipe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.revise


OUTSIDE = 0.02          # no more than this share of a tune's notes may need an octave to fit the instrument it is given to


def swap_of(tag: str, player: str, octaves: int | None = None, why: str = ""):
    """The move the judges have answered to most (docs/songwriting.md, "Who carries the tune"; 28 November: a Warcraft choir carrying the
    tune half as much again as the next voice, given to the violins, rose in 13 songs of 14; a heavy Knight Rock song's low brass given to
    its band's own lead guitar an octave up, 7 of 7; a slow song's high whistle given to the fiddle an octave down, 7 of 7): a recipe that
    gives the tune — the song's busiest lead voice, which must be `tag` — to `player`, by whole octaves (`octaves`; by default the shift that
    puts the tune's middle nearest the player's home). The few notes outside the player's range go an octave into it (more than OUTSIDE of
    them and nothing is changed), and a note another voice of the player already plays at the same moment, pitch and length is played once.
    Nothing else changes. Used from a scratch recipe on 28 November for every swap of that day and the next."""
    import statistics

    from freerock.studio import orchestra

    if player not in orchestra.INSTRUMENTS:
        raise KeyError("%r is not an instrument the orchestra has" % player)

    def revise(sheet: Sheet) -> tuple[str, str]:
        key = "%s/%s/%d" % (sheet.style, sheet.family, sheet.take)
        lead = sheet.parts.get("lead", {})
        sung = [name for name, voice in lead.items() if voice.notes and not name.endswith(" at the moments")]
        if tag not in sung:
            raise ValueError("%s has no lead voice %r that sings (it has %s)" % (key, tag, ", ".join(sorted(sung)) or "none"))
        busiest = max(sung, key=lambda name: len(lead[name].notes))
        if busiest != tag:
            raise ValueError("%s: the busiest lead voice is %r, not %r: the tune is not %r's to give" % (key, busiest, tag, tag))
        voice, inst = lead[tag], orchestra.INSTRUMENTS[player]
        was, pitches = voice.instrument, [note.pitch for note in voice.notes]
        shift = octaves if octaves is not None else round((inst.home - statistics.median(pitches)) / 12.0)
        moved_to = []
        fitted = 0
        for note in voice.notes:
            pitch = note.pitch + 12 * shift
            while pitch < inst.low:
                pitch += 12
                fitted += 1
            while pitch > inst.high:
                pitch -= 12
                fitted += 1
            moved_to.append(pitch)
        if fitted > OUTSIDE * len(voice.notes):
            raise ValueError("%s: %d of %d notes would need an octave to fit %s's %d-%d: not this instrument, or not at %+d octaves"
                             % (key, fitted, len(voice.notes), player, inst.low, inst.high, shift))
        for note, pitch in zip(voice.notes, moved_to):
            note.pitch = pitch
        voice.instrument = player
        # (A note of the same instrument at the same moment, pitch AND length is the same note twice, which the same samples sound twice as
        # loud: it is played once. A held chord's note that begins with a note of the tune is not: it goes on sounding after it, and stays.)
        same = {(round(note.start * 12), note.pitch, round(note.length * 12)) for note in voice.notes}
        once = 0
        for parts in sheet.parts.values():
            for other in parts.values():
                if other is voice or other.instrument != player or not other.notes:
                    continue
                keep = [note for note in other.notes if (round(note.start * 12), note.pitch, round(note.length * 12)) not in same]
                once += len(other.notes) - len(keep)
                other.notes[:] = keep
        what = "its tune (%s) given from %s, %d-%d, middle %g, to %s, %d-%d, middle %g%s%s" % (
            tag, was, min(pitches), max(pitches), statistics.median(pitches), player, min(moved_to), max(moved_to), statistics.median(moved_to),
            "; %d notes an octave into its range" % fitted if fitted else "", "; %d notes another %s already played with it played once" % (once, player) if once else "")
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


def revised(track: str, recipe) -> tuple[Sheet, str, str, list[str]]:
    """The song's sheet with the recipe's change in it (nothing saved), what it is, why, and the parts it moved."""
    sheet = Sheet.load(sheets.path_of(track))
    had, was = counts(sheet), played(sheet)
    what, why = recipe(sheet)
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
    parser.add_argument("--back", action="store_true", help="put the take of before the revision back")
    parser.add_argument("--swap", nargs=2, metavar=("VOICE", "INSTRUMENT"), help="give the tune (the busiest lead voice, VOICE) to INSTRUMENT (`swap_of`)")
    parser.add_argument("--octaves", type=int, default=None, help="with --swap: by this many octaves (by default the nearest the instrument's home)")
    parser.add_argument("--why", default="", help="with --swap: why this song (what the judges gave it, what carried its tune)")
    args = parser.parse_args(argv)
    folder = sheets.path_of(args.track).parent
    kept = before_of(args.track)
    if args.back:
        if not (kept / "track.json").is_file():
            raise FileNotFoundError("Nothing is kept from before the revision of %s (%s)" % (args.track, kept))
        for path in kept.iterdir():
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
        print("%s: the take of before its revision is back" % args.track)
        return 0
    if bool(args.recipe) == bool(args.swap):
        parser.error("say which recipe, or --swap, or --back")
    if args.swap and not args.why:
        parser.error("--swap says --why: the song's reading and what carried its tune, for its sheet's history")
    recipe = swap_of(args.swap[0], args.swap[1], args.octaves, args.why) if args.swap else recipe_of(Path(args.recipe))
    sheet, what, why, moved = revised(args.track, recipe)
    print("%s, revision %d: %s (%s)" % (args.track, sheet.revision, what, why))
    print("\n".join("  " + row for row in moved))
    if args.dry:
        return 0
    # The take as it is, kept whole (copied, not linked: the performance writes over the files it has).
    if not (kept / "track.json").is_file():
        kept.mkdir(parents=True, exist_ok=True)
        for path in folder.iterdir():
            if path.suffix == ".flac" or path.name in ("track.json", "sheet.json", "measured.json"):
                shutil.copy2(path, kept / path.name)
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
