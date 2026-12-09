"""An old song reworked by the new composers' rules (2026-12-09, the owner: "just keep making 4 new songs for every old one you
iterate, with the new composer rules"): its family, title and tunes kept, its tunes put right by the composer's rule, everything else
written anew (studio.rework says how). This file is a recipe for tools/revise.py, and says a rework on paper by itself.

    cd app && uv run --no-sync --with numba python ../tools/revise.py knight/<family>/<take> --recipe ../tools/rework.py \
        --why "one old song for every four new ones" --later
        the sheet reworked as a new revision beside the old (the take of before kept), performed by the next list that comes to the
        song (a lane: build.stage and club.stage perform a revised sheet, not a new first draft)
    ... python ../tools/rework.py knight/<family>/<take> [house/<family>/<take> ...]
        the same reworks on paper, nothing saved: where each tune was read, the first theme before and after over its chords, every
        note moved and why, and the summit (a House song's hook before and after, its answer and development, its last drop)

tools/rework_next.py says which old songs to rework first.
"""
from __future__ import annotations

import argparse
import sys

from freerock.studio import rework
from freerock.studio import sheet as sheets
from freerock.studio.score import Sheet

revise = rework.revise            # tools/revise.py --recipe: revise(sheet) -> (what, why)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rework old songs on paper by the new composers' rules (nothing is saved).")
    parser.add_argument("tracks", nargs="+", help="style/family/take")
    args = parser.parse_args(argv)
    failed = 0
    for track in args.tracks:
        old = Sheet.load(sheets.path_of(track))
        try:
            made = rework.rework(old)
        except (LookupError, ValueError) as error:
            print("%s: not reworked: %s" % (track, error), file=sys.stderr)
            failed += 1
            continue
        print(rework.paper(made))
        print()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
