"""The catalog of every song (var/catalog.sqlite3; freerock.catalog), kept from the studio's files. (2026-12-11, Sky: "Lets create a
catalog system that lets us search and play all our songs", "lets move to a db system".)

    cd app && uv run --no-sync python ../tools/catalog.py sync            the studio read into the catalog; what changed is said
    ... python ../tools/catalog.py sync --full                            every take's files read again, changed or not
    ... python ../tools/catalog.py sync --fresh                           the catalog made again from nothing (after a new schema)
    ... python ../tools/catalog.py watch [--every 60]                     a sync again and again: what keeps the catalog current
    ... python ../tools/catalog.py                                        what the catalog holds: songs by style and where they stand
    ... python ../tools/catalog.py find duskwood fiddle                   the songs every word is found in (title, family, place, ...)
    ... python ../tools/catalog.py serve [--port 8766]                    the catalog's page alone, to look at before the server has it

The page is http://<this machine>:8765/listen/catalog once the server runs this code. The catalog is read from the files and
written from nowhere else: taking it away loses nothing (sync makes it again).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

from freerock import catalog

VAR = Path(__file__).resolve().parent.parent / "var"
STATES = {"player": "in the player", "coming": "in at the next build", "resting": "resting", "bad": "out on a Bad", "left out": "left out for a fault",
          "paper": "on paper"}


def said(done: dict) -> str:
    return "%s: %d songs, %d read, %d changed%s, version %d, %.2f s" % (
        time.strftime("%F %T"), done["songs"], done["read"], done["changed"],
        " (%d gone: %s)" % (len(done["gone"]), " ".join(done["gone"][:6])) if done["gone"] else "", done["version"], done["seconds"])


def stats(var: Path) -> int:
    db = catalog.reader(var / "catalog.sqlite3")
    try:
        rows = [dict(row) for row in db.execute("select style, state, recorded, seconds, verdict from songs")]
        synced = db.execute("select value from meta where key = 'synced'").fetchone()
        print("The catalog, version %d, synced %s: %d songs" % (catalog.version(db), synced["value"] if synced else "never", len(rows)))
        for style in catalog.STYLES:
            mine = [row for row in rows if row["style"] == style]
            states = Counter(row["state"] for row in mine)
            hours = sum(row["seconds"] for row in mine if row["recorded"]) / 3600.0
            print("  %-9s %4d songs, %4d recorded (%.1f hours); %s; %d Good, %d Bad" % (
                style, len(mine), sum(row["recorded"] for row in mine), hours,
                ", ".join("%d %s" % (states[state], STATES[state]) for state in STATES if states[state]),
                sum(row["verdict"] == "good" for row in mine), sum(row["verdict"] == "bad" for row in mine)))
        print("  %d zones, %d patterns, %d takes waiting in the lanes" % tuple(
            db.execute("select count(*) from %s" % table).fetchone()[0] for table in ("zones", "patterns", "queue")))
    finally:
        db.close()
    return 0


def find(var: Path, words: list[str]) -> int:
    db = catalog.reader(var / "catalog.sqlite3")
    try:
        zones = {row["slug"]: (row["name"], json.loads(row["kinds"])) for row in db.execute("select slug, name, kinds from zones")}
        found = 0
        for row in db.execute("select * from songs order by style, family, take"):
            kinds = json.loads(row["kinds"])
            where = " ".join(name for name, theirs in zones.values() if theirs and theirs[0] in kinds)
            text = " ".join(str(row[name]) for name in ("track", "title", "character", "role", "kinds", "mode", "metre", "writer", "lead",
                                                        "players", "state", "tag", "verdict", "written")).lower() + " " + where.lower()
            if all(word.lower() in text for word in words):
                found += 1
                print("%-44s %-28s %-8s %-10s %-9s %s%s" % (row["track"], row["title"][:28], row["role"], row["kind"], STATES[row["state"]][:9],
                                                           row["written"], "  " + row["verdict"].upper() if row["verdict"] else ""))
        print("%d songs" % found)
    finally:
        db.close()
    return 0 if found else 1


def serve(var: Path, port: int) -> int:
    """The catalog's page and what it asks for, with the listening files, on a port of its own: to look at it before the
    server runs this code. It reads and never writes: Good and Bad answer only on the server itself."""
    from aiohttp import web
    app = web.Application()
    catalog.attach(app, var)
    app.router.add_static("/listen", var / "listen", show_index=False)
    web.run_app(app, host="0.0.0.0", port=port, print=lambda *told: print(*told, flush=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The catalog of every song, kept from the studio's files.")
    parser.add_argument("what", nargs="?", default="stats", choices=("stats", "sync", "watch", "find", "serve"))
    parser.add_argument("words", nargs="*", help="find: the words to look for")
    parser.add_argument("--var", default=str(VAR), help="the var folder (default: the repository's)")
    parser.add_argument("--full", action="store_true", help="sync: read every take's files again")
    parser.add_argument("--fresh", action="store_true", help="sync: make the catalog again from nothing")
    parser.add_argument("--every", type=float, default=60.0, help="watch: seconds from one sync to the next")
    parser.add_argument("--port", type=int, default=8766, help="serve: the port")
    args = parser.parse_args(argv)
    var = Path(args.var)
    if args.what == "sync":
        if args.fresh:
            for path in (var / "catalog.sqlite3", var / "catalog.sqlite3-wal", var / "catalog.sqlite3-shm"):
                path.unlink(missing_ok=True)
        print(said(catalog.sync(var, full=args.full or args.fresh)), flush=True)
        return 0
    if args.what == "watch":
        while True:
            try:
                done = catalog.sync(var)
            except Exception:                              # said whole, and the watch goes on: the next sync may find the file whole
                print("%s: THE SYNC FAILED:\n%s" % (time.strftime("%F %T"), traceback.format_exc()), flush=True)
            else:
                if done["changed"]:
                    print(said(done), flush=True)
            time.sleep(args.every)
    if args.what == "find":
        if not args.words:
            parser.error("find takes a word or more")
        return find(var, args.words)
    if args.what == "serve":
        return serve(var, args.port)
    return stats(var)


if __name__ == "__main__":
    sys.exit(main())
