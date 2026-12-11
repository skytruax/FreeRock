"""The catalog: every song the studio has, in one database (var/catalog.sqlite3), and the page that shows it (/listen/catalog).

(2026-12-11, Sky: "Lets create a catalog system that lets us search and play all our songs, right now things are written manually,
loaded to the player manually, and things like now.html and even what are in the player need a manual update", "lets move to a db
system", "and design a /listen/catalog which is a nice user interface and player ... which lets us nicely search by categories, date,
and warcraft locations", "this way we can always see the whole catalog and show it off".)

What a song is and where it stands was spread over a dozen files: its track.json and sheet.json (what it is), its style's
bucket.json (is it in the player), resting.txt (why it is kept out), verdicts.jsonl and the hearings (what Sky said and heard), the
lanes' lists (what waits to be recorded), floor-checked.jsonl (a plain fault) and var/listen (the file to listen to). `sync` reads
them all into one table, a row a take, and is run again and again (tools/catalog.py watch): a take whose files did not change since
the last sync costs a few stats. The files stay what they are (a sheet is still the song, never written from here); the database
is where a page or a tool asks about all of them at once.

    songs     a row a staged take: what it is (style, family, title, the kinds of place and the moment it is for, mode, pace, metre,
              length, who plays it, its traits in a musician's words: freerock.taste), when (written, reworked, staged), where it
              stands (`state`: player, coming, resting, bad, left out; `recorded`: whether its recordings are there), what Sky said
              and heard, how the verdicts' patterns lean on it, and its listening file
    zones     the atlas's zones, and the places Sky gave a verdict in, with their kinds of place
    patterns  what Sky's Good and Bad have in common (freerock.taste.patterns) as of the last sync
    queue     the takes listed in the lanes and not yet recorded
    meta      the schema's number, and the catalog's version: it goes up whenever a sync changed anything, so a page can ask
              "anything since N?"

The page's routes are at the end (`attach`): /listen/catalog, its files, and /api/catalog.
"""
from __future__ import annotations

import asyncio
import gzip
import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

from aiohttp import web

from . import atlas, kinds as places, studio, taste, verdicts as said

SCHEMA = 1
STYLES = ("knight", "warcraft", "house")
CHANNELS = ("lead", "rhythm", "texture", "bass", "drums")
LANES = ("lane-first", "lane-tonight", "lane-more")
RATE = 48000

CREATE = """
create table if not exists meta (key text primary key, value text not null);
create table if not exists songs (
    track text primary key, style text not null, family text not null, take integer not null, title text not null,
    character text not null, role text not null, kind text not null, kinds text not null, light integer not null,
    settings text not null, tonic text not null, mode text not null, tempo real not null, metre text not null, seconds real not null,
    writer text not null, written text not null, reworked text not null, staged real not null,
    lead text not null, players text not null, traits text not null, history text not null, has_sheet integer not null,
    recorded integer not null, state text not null, tag text not null, why text not null,
    verdict text not null, verdict_at text not null, verdict_zone text not null,
    hearings integer not null, heard real not null, last_heard text not null,
    listen text not null, queued text not null, lean real not null, lean_why text not null,
    track_mtime real not null, sheet_mtime real not null, changed integer not null);
create index if not exists songs_style on songs (style, state);
create index if not exists songs_changed on songs (changed);
create table if not exists zones (slug text primary key, name text not null, continent text not null, kinds text not null,
    light integer not null, tonic text not null, bpm integer not null, colours text not null, mood text not null, seen integer not null);
create table if not exists patterns (scope text not null, trait text not null, word text not null, good integer not null,
    bad integer not null, let_be integer not null, passed integer not null, effect real not null, said text not null,
    primary key (scope, trait, word));
create table if not exists queue (word text not null, lane text not null, list text not null, running integer not null,
    place integer not null, primary key (word, lane, list));
"""
# What a song is, read from its files when they change; and where it stands, looked at every sync.
WHAT = ("style", "family", "take", "title", "character", "role", "kind", "kinds", "light", "settings", "tonic", "mode", "tempo", "metre",
        "seconds", "writer", "written", "reworked", "staged", "lead", "players", "traits", "history", "has_sheet")
STANDS = ("recorded", "state", "tag", "why", "verdict", "verdict_at", "verdict_zone", "hearings", "heard", "last_heard", "listen",
          "queued", "lean", "lean_why")
COLUMNS = ("track",) + WHAT + STANDS + ("track_mtime", "sheet_mtime", "changed")
# What the page's list of songs carries; the rest (traits, history, why, the lean's reasons) comes with one song when it is opened.
LISTED = ("track", "style", "family", "take", "title", "character", "role", "kinds", "light", "mode", "tempo", "metre", "seconds", "writer",
          "written", "reworked", "staged", "lead", "players", "recorded", "state", "tag", "verdict", "hearings", "last_heard", "listen",
          "queued", "lean")
JSON_COLUMNS = ("kinds", "settings", "traits", "history", "lean_why")

# Which continent a zone of the atlas lies on: how the page groups them. A zone not listed here is new in Forever.
EASTERN = ("alterac-mountains", "arathi-highlands", "badlands", "blasted-lands", "burning-steppes", "deadwind-pass", "dun-morogh",
           "duskwood", "eastern-plaguelands", "elwynn-forest", "hillsbrad-foothills", "ironforge", "loch-modan", "redridge-mountains",
           "searing-gorge", "silverpine-forest", "stormwind-city", "stranglethorn-vale", "swamp-of-sorrows", "the-hinterlands",
           "tirisfal-glades", "undercity", "western-plaguelands", "westfall", "wetlands")
KALIMDOR = ("ashenvale", "azshara", "darkshore", "darnassus", "desolace", "durotar", "dustwallow-marsh", "felwood", "feralas", "moonglade",
            "mount-hyjal", "mulgore", "orgrimmar", "silithus", "stonetalon-mountains", "tanaris", "teldrassil", "the-barrens",
            "thousand-needles", "thunder-bluff", "un-goro-crater", "winterspring")


def connect(path: Path) -> sqlite3.Connection:
    """The catalog's database, made if it is not there. A database of another schema is an error said plainly: it is made again
    with `tools/catalog.py sync --fresh` (everything in it is read from the studio's files)."""
    db = sqlite3.connect(str(path), timeout=30.0)
    db.row_factory = sqlite3.Row
    db.execute("pragma journal_mode=wal")
    db.executescript(CREATE)
    found = db.execute("select value from meta where key = 'schema'").fetchone()
    if found is None:
        db.execute("insert into meta (key, value) values ('schema', ?), ('version', '0')", (str(SCHEMA),))
        db.commit()
    elif int(found["value"]) != SCHEMA:
        db.close()
        raise ValueError("%s is a catalog of schema %s, and this code keeps schema %d: make it again (tools/catalog.py sync --fresh)"
                         % (path, found["value"], SCHEMA))
    return db


def reader(path: Path) -> sqlite3.Connection:
    """The catalog opened to be read only (a page's question writes nothing and waits for no sync)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError("There is no catalog yet (%s): it is made by tools/catalog.py sync" % path)
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30.0)
    db.row_factory = sqlite3.Row
    found = db.execute("select value from meta where key = 'schema'").fetchone()
    if found is None or int(found["value"]) != SCHEMA:
        db.close()
        raise ValueError("%s is a catalog of schema %s, and this code reads schema %d: make it again (tools/catalog.py sync --fresh)"
                         % (path, found["value"] if found else "none", SCHEMA))
    return db


def version(db: sqlite3.Connection) -> int:
    return int(db.execute("select value from meta where key = 'version'").fetchone()["value"])


# --- reading a take ------------------------------------------------------------------------------

def _seconds(meta: dict[str, Any]) -> float:
    bars = sum(int(section.get("bars") or 0) for section in meta.get("sections") or [])
    return round(bars * float(meta.get("bar_frames") or 0.0) / RATE, 1)


def _coarse(style: str, meta: dict[str, Any]) -> dict[str, str]:
    """The traits a take's track.json alone can say: for one staged before the sheets were kept."""
    out = {"style": style, "writer": "the old writer, before the sheets were kept"}
    moods = meta.get("moods") or []
    if moods:
        out["kind"] = str(moods[0])
    if meta.get("role"):
        out["role"] = str(meta["role"])
    out["weight"] = "light" if meta.get("light") else "heavy"
    if meta.get("tonic"):
        out["mode"] = " ".join(str(meta["tonic"]).split()[1:]).lower() or "major"
    return out


def what(folder: Path, style: str) -> dict[str, Any]:
    """What a staged take is, from its track.json and its sheet.json: the columns of WHAT."""
    folder = Path(folder)
    meta = json.loads((folder / "track.json").read_text(encoding="utf-8"))
    sheet_path = folder / "sheet.json"
    sheet = json.loads(sheet_path.read_text(encoding="utf-8")) if sheet_path.is_file() else None
    traits = taste.traits(sheet) if sheet is not None else _coarse(style, meta)
    written, reworked = studio.dates_of(folder)
    moods = [str(mood) for mood in meta.get("moods") or []]
    tonic = str(meta.get("tonic") or "")
    history = [{"when": str(entry.get("when", ""))[:19], "what": str(entry.get("what", ""))[:300]}
               for entry in ((sheet or {}).get("history") or [])][-24:]
    about = (sheet or {}).get("about") or {}
    return {
        "style": style, "family": folder.parent.name, "take": int(meta.get("take") or folder.name), "title": str(meta.get("title") or ""),
        "character": traits.get("character", ""), "role": str(meta.get("role") or ""), "kind": moods[0] if moods else "",
        "kinds": moods, "light": 1 if meta.get("light") else 0, "settings": [str(each) for each in meta.get("settings") or []],
        "tonic": tonic, "mode": traits.get("mode") or (" ".join(tonic.split()[1:]).lower() or "major" if tonic else ""),
        "tempo": float(meta.get("tempo") or 0.0), "metre": str(about.get("metre") or "%d/4" % int(float(meta.get("beats") or 4))),
        "seconds": _seconds(meta), "writer": traits.get("writer", ""), "written": written, "reworked": reworked,
        "staged": (folder / "track.json").stat().st_mtime, "lead": traits.get("lead", ""), "players": traits.get("players", ""),
        "traits": traits, "history": history, "has_sheet": 1 if sheet is not None else 0}


# --- where every take stands ---------------------------------------------------------------------

def _lines(path: Path) -> dict[str, tuple[str, str]]:
    """A resting list: family/take -> (its tag, the reason written after it)."""
    out: dict[str, tuple[str, str]] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, _, rest = line.strip().partition(" ")
        tag = ""
        if rest.startswith("[") and "]" in rest:
            tag, rest = rest[1:rest.index("]")], rest[rest.index("]") + 1:]
        out[name] = (tag, rest.strip())
    return out


def _jsonl(path: Path) -> list[dict[str, Any]]:
    """A log's lines. One that cannot be read is an error with its place: a catalog that left it out would be quietly wrong."""
    out = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError("%s, line %d, cannot be read: %s" % (path, number, error)) from error
        if isinstance(entry, dict):
            out.append(entry)
    return out


class Standing:
    """Where every take stands, read once a sync from the files that say it."""

    def __init__(self, var: Path):
        self.var = var = Path(var)
        self.in_player: set[str] = set()
        self.resting: dict[str, tuple[str, str]] = {}
        self.files: dict[str, set[str]] = {}
        for style in STYLES:
            bucket = var / "buckets" / style / "all" / "bucket.json"
            if bucket.is_file():
                pieces = json.loads(bucket.read_text(encoding="utf-8")).get("pieces") or {}
                self.in_player |= {str(piece.get("track")) for piece in pieces.values() if piece.get("track")}
            for name, line in _lines(var / "studio" / style / "resting.txt").items():
                self.resting["%s/%s" % (style, name)] = line
            folder = var / "listen" / style
            self.files[style] = {path.name for path in folder.iterdir() if path.suffix == ".flac"} if folder.is_dir() else set()
        log = var / "log" / "verdicts.jsonl"
        self.verdicts = said.Verdicts(log).standing if log.is_file() else {}
        self.heard: dict[str, list[Any]] = {}             # track -> [hearings, seconds, the last one's end]
        for path in sorted((var / "log").glob("hearings-*.jsonl")) if (var / "log").is_dir() else ():
            for entry in _jsonl(path):
                track = entry.get("track")
                if isinstance(track, str) and track:
                    row = self.heard.setdefault(track, [0, 0.0, ""])
                    row[0] += 1
                    row[1] += float(entry.get("seconds") or 0.0)
                    row[2] = max(row[2], str(entry.get("ended") or entry.get("began") or "")[:19])
        self.faults: dict[tuple[str, float], str] = {}
        checked = var / "passes" / "floor-checked.jsonl"
        if checked.is_file():
            for entry in _jsonl(checked):
                if "track" in entry and "staged" in entry:
                    self.faults[(str(entry["track"]), float(entry["staged"]))] = str(entry.get("fault") or "")
        # family/take -> (lane, list, whether the list is being recorded now, its place in the list): a word keeps its row from
        # sync to sync until it is recorded (numbered along the whole lane, every row changed whenever a list ended).
        self.queued: dict[str, tuple[str, str, int, int]] = {}
        for lane in LANES:
            folder = var / "passes" / lane
            for path in sorted([*folder.glob("*.txt.running"), *folder.glob("*.txt")]) if folder.is_dir() else ():
                for place, word in enumerate(path.read_text(encoding="utf-8").split()):
                    if "/" in word and word not in self.queued:
                        self.queued[word] = (lane, path.name.split(".txt")[0], 1 if path.name.endswith(".running") else 0, place)

    def of(self, track: str, folder: Path, row: dict[str, Any]) -> dict[str, Any]:
        """Where one take stands: the columns of STANDS but the lean (the patterns say that, after every take is read)."""
        style, name = track.split("/", 1)
        recorded = sum((folder / ("%s.flac" % channel)).is_file() for channel in CHANNELS)
        verdict = self.verdicts.get(track) or {}
        tag, why = self.resting.get(track, ("", ""))
        fault = self.faults.get((track, row["staged"]), "")
        if track in self.in_player:
            state = "player"
        elif verdict.get("verdict") == "bad" or tag == "bad":
            state = "bad"
        elif tag and not tag.startswith("new-"):
            state = "resting"
        elif not recorded:
            state = "resting" if tag else "paper"
        elif fault:
            state, why = "left out", fault
        elif tag and row["writer"].startswith("the old writer"):
            state = "resting"                            # a new song of the old writer, of before 12-04: it was never let in
        else:
            state = "coming"                             # staged, sound, and not kept out: in at the next build
        heard = self.heard.get(track) or [0, 0.0, ""]
        file = "%s - take %s (%s).flac" % (row["title"], row["take"], row["family"])
        lane = self.queued.get(name)
        return {"recorded": 1 if recorded else 0, "state": state, "tag": tag, "why": why,
                "verdict": str(verdict.get("verdict") or ""), "verdict_at": str(verdict.get("at") or "")[:19],
                "verdict_zone": str(verdict.get("zone") or ""), "hearings": int(heard[0]), "heard": round(float(heard[1]), 1),
                "last_heard": heard[2], "listen": "/listen/%s/%s" % (style, quote(file)) if file in self.files[style] else "",
                "queued": lane[0] if lane else ""}


# --- the sync ------------------------------------------------------------------------------------

def _stored(value: Any) -> Any:
    return json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (list, dict)) else value


def _zones(var: Path, standing: Standing) -> list[dict[str, Any]]:
    out = []
    raw = json.loads(atlas.ZONES_FILE.read_text(encoding="utf-8"))["zones"]
    for name, entry in sorted(raw.items()):
        slug = atlas.slug(name)
        found, light = atlas.kinds_for(name)
        out.append({"slug": slug, "name": name, "continent": "Eastern Kingdoms" if slug in EASTERN else "Kalimdor" if slug in KALIMDOR else "New in Forever",
                    "kinds": found, "light": 1 if light else 0, "tonic": str(entry.get("tonic") or ""), "bpm": int(entry.get("bpm") or 0),
                    "colours": list(entry.get("colours") or []), "mood": list(entry.get("mood") or []), "seen": 0})
    known = {zone["slug"] for zone in out}
    # A place Sky gave a verdict in that the atlas does not list (the City of Dalaran): its kinds are read from its name.
    for entry in standing.verdicts.values():
        name = entry.get("zone")
        if isinstance(name, str) and name and atlas.slug(name) and atlas.slug(name) not in known:
            found, light = atlas.kinds_for(name)
            known.add(atlas.slug(name))
            out.append({"slug": atlas.slug(name), "name": name, "continent": "Seen in play", "kinds": found or list(entry.get("kinds") or []),
                        "light": 1 if light else 0, "tonic": "", "bpm": 0, "colours": [], "mood": [], "seen": 1})
    return out


def sync(var: Path, path: Path | None = None, full: bool = False) -> dict[str, Any]:
    """Reads the studio into the catalog: every staged take's row made or brought up to date, the zones, the queue and the
    patterns. `full` reads every take's files again, changed or not. Returns what it did; the catalog's version goes up by one
    if anything changed."""
    began = time.time()
    var = Path(var)
    db = connect(path or var / "catalog.sqlite3")
    try:
        standing = Standing(var)
        before = {row["track"]: dict(row) for row in db.execute("select * from songs")}
        was = version(db)
        rows: dict[str, dict[str, Any]] = {}
        read = 0
        for style in STYLES:
            for meta in sorted((var / "studio" / style).glob("*/*/track.json")):
                folder = meta.parent
                track = "%s/%s/%s" % (style, folder.parent.name, folder.name)
                sheet = folder / "sheet.json"
                stamps = {"track_mtime": meta.stat().st_mtime, "sheet_mtime": sheet.stat().st_mtime if sheet.is_file() else 0.0}
                old = before.get(track)
                if full or old is None or (old["track_mtime"], old["sheet_mtime"]) != (stamps["track_mtime"], stamps["sheet_mtime"]):
                    row = {name: _stored(value) for name, value in what(folder, style).items()}
                    read += 1
                else:
                    row = {name: old[name] for name in WHAT}
                row.update(stamps)
                row.update({name: _stored(value) for name, value in standing.of(track, folder, row).items()})
                rows[track] = row
        # How the verdicts' patterns lean on every song: from the traits now in hand, no sheet read twice.
        labels = taste.labels(var)
        found = taste.patterns((track, json.loads(rows[track]["traits"]), label) for track, label in labels.items() if track in rows)
        for track, row in rows.items():
            value, used = taste.lean(json.loads(row["traits"]), found)
            row["lean"], row["lean_why"] = value, _stored([pattern.said() for pattern in used[:4]])
        changed = 0
        with db:
            for track, row in rows.items():
                old = before.get(track)
                if old is not None and all(old[name] == row[name] for name in COLUMNS[1:-1]):
                    continue
                changed += 1
                row = dict(row, track=track, changed=was + 1)
                db.execute("insert or replace into songs (%s) values (%s)" % (", ".join(COLUMNS), ", ".join("?" * len(COLUMNS))),
                           [row[name] for name in COLUMNS])
            gone = sorted(set(before) - set(rows))
            for track in gone:                           # (a take's folder is never removed by the studio: a row without one is said)
                db.execute("delete from songs where track = ?", (track,))
            changed += len(gone)
            changed += _replace(db, "zones", ("slug", "name", "continent", "kinds", "light", "tonic", "bpm", "colours", "mood", "seen"),
                                [{name: _stored(value) for name, value in zone.items()} for zone in _zones(var, standing)])
            changed += _replace(db, "patterns", ("scope", "trait", "word", "good", "bad", "let_be", "passed", "effect", "said"),
                                [{"scope": p.scope, "trait": p.trait, "word": p.word, "good": p.good, "bad": p.bad, "let_be": p.let_be,
                                  "passed": p.passed, "effect": p.effect, "said": p.said()} for p in found])
            staged = {track.split("/", 1)[1] for track in rows}
            changed += _replace(db, "queue", ("word", "lane", "list", "running", "place"),
                                [{"word": word, "lane": lane, "list": name, "running": running, "place": place}
                                 for word, (lane, name, running, place) in standing.queued.items() if word not in staged])
            if changed:
                db.execute("update meta set value = ? where key = 'version'", (str(was + 1),))
            db.execute("insert or replace into meta (key, value) values ('synced', ?)", (time.strftime("%Y-%m-%dT%H:%M:%S"),))
        return {"songs": len(rows), "read": read, "changed": changed, "gone": gone, "version": version(db),
                "seconds": round(time.time() - began, 2)}
    finally:
        db.close()


def _replace(db: sqlite3.Connection, table: str, columns: tuple[str, ...], rows: list[dict[str, Any]]) -> int:
    """A small table written again where it differs from what is there; how many rows changed."""
    old = {tuple(row[name] for name in columns) for row in db.execute("select %s from %s" % (", ".join(columns), table))}
    new = {tuple(row[name] for name in columns) for row in rows}
    if old == new:
        return 0
    db.execute("delete from %s" % table)
    db.executemany("insert into %s (%s) values (%s)" % (table, ", ".join(columns), ", ".join("?" * len(columns))), sorted(new, key=repr))
    return len(old ^ new)


# --- asking --------------------------------------------------------------------------------------

def _song(row: sqlite3.Row, columns: tuple[str, ...]) -> dict[str, Any]:
    out = {}
    for name in columns:
        value = row[name]
        out[name] = json.loads(value) if name in JSON_COLUMNS else bool(value) if name in ("light", "recorded") else value
    return out


def everything(db: sqlite3.Connection) -> dict[str, Any]:
    """What the page loads: every song's listed columns, the zones, the patterns, the queue, and the catalog's version."""
    songs = [_song(row, LISTED) for row in db.execute("select %s from songs order by staged desc" % ", ".join(LISTED))]
    zones = [dict(row, kinds=json.loads(row["kinds"]), colours=json.loads(row["colours"]), mood=json.loads(row["mood"]),
                  light=bool(row["light"]), seen=bool(row["seen"])) for row in map(dict, db.execute("select * from zones order by name"))]
    found = [dict(row) for row in db.execute("select * from patterns order by abs(effect) desc")]
    # In the order the lanes will record them: the list in hand first, then the lists by their names' bytes (night.sh's order).
    queue = [dict(row) for row in db.execute("select word, lane, list, running from queue order by case lane when 'lane-first' then 0 "
                                             "when 'lane-tonight' then 1 else 2 end, running desc, list, place")]
    synced = db.execute("select value from meta where key = 'synced'").fetchone()
    return {"version": version(db), "synced": synced["value"] if synced else "", "songs": songs, "zones": zones, "patterns": found,
            "queue": queue, "kinds": list(places.KINDS)}


def one(db: sqlite3.Connection, track: str) -> dict[str, Any] | None:
    """One song with everything the catalog knows of it, and its family's other takes."""
    row = db.execute("select * from songs where track = ?", (track,)).fetchone()
    if row is None:
        return None
    out = _song(row, COLUMNS[:-3])
    out["sisters"] = [_song(each, ("track", "title", "take", "state", "verdict", "written", "listen", "recorded"))
                      for each in db.execute("select * from songs where style = ? and family = ? and track != ? order by take",
                                             (row["style"], row["family"], track))]
    return out


# --- the page ------------------------------------------------------------------------------------

PAGE_DIR = Path(__file__).resolve().parent / "web" / "catalog"
PAGE_FILES = {"index.html": "text/html", "catalog.js": "application/javascript", "catalog.css": "text/css"}


class Pages:
    """The catalog's routes: the page (served from the checkout, never from a browser's cache, as the player's is) and what
    it asks for. The database is read off the server's own loop, and what the page loads is kept until the version moves."""

    def __init__(self, var: Path):
        self.var = Path(var)
        self.path = self.var / "catalog.sqlite3"
        self._kept: tuple[int, bytes] | None = None

    def _open(self) -> sqlite3.Connection:
        return reader(self.path)

    def _everything(self) -> tuple[int, bytes]:
        db = self._open()
        try:
            now = version(db)
            if self._kept is None or self._kept[0] != now:
                self._kept = (now, gzip.compress(json.dumps(everything(db), ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 6))
            return self._kept
        finally:
            db.close()

    def _version(self) -> int:
        db = self._open()
        try:
            return version(db)
        finally:
            db.close()

    def _one(self, track: str) -> dict[str, Any] | None:
        db = self._open()
        try:
            return one(db, track)
        finally:
            db.close()

    async def page(self, request: web.Request) -> web.FileResponse:
        name = request.match_info.get("name") or "index.html"
        if name not in PAGE_FILES:
            raise web.HTTPNotFound()
        return web.FileResponse(PAGE_DIR / name, headers={"Content-Type": PAGE_FILES[name], "Cache-Control": "no-cache"})

    async def slash(self, request: web.Request) -> web.Response:
        raise web.HTTPFound("/listen/catalog")           # (the page's own files are asked for beside it: one address)

    async def all(self, request: web.Request) -> web.Response:
        """GET /api/catalog: everything the page lists, gzipped. With ?since=N, and nothing changed since version N, only
        {"version": N, "unchanged": true}: what the page asks every half minute."""
        try:
            since = request.query.get("since")
            if since is not None and since.isdigit() and int(since) == await asyncio.to_thread(self._version):
                return web.json_response({"version": int(since), "unchanged": True})
            _, body = await asyncio.to_thread(self._everything)
        except (FileNotFoundError, ValueError) as error:
            raise web.HTTPServiceUnavailable(text=str(error))
        return web.Response(body=body, headers={"Content-Type": "application/json; charset=utf-8", "Content-Encoding": "gzip",
                                                "Cache-Control": "no-cache"})

    async def song(self, request: web.Request) -> web.Response:
        """GET /api/catalog/song?track=<style>/<family>/<take>: one song whole."""
        track = request.query.get("track") or ""
        try:
            found = await asyncio.to_thread(self._one, track)
        except (FileNotFoundError, ValueError) as error:
            raise web.HTTPServiceUnavailable(text=str(error))
        if found is None:
            raise web.HTTPNotFound(text="The catalog has no song %r" % track)
        return web.json_response(found)


def attach(app: web.Application, var: Path) -> Pages:
    """Adds the catalog's routes. Before the static /listen route is added: that one would answer /listen/catalog itself."""
    pages = Pages(var)
    app.router.add_get("/listen/catalog", pages.page)
    app.router.add_get("/listen/catalog/", pages.slash)
    app.router.add_get("/listen/catalog/{name}", pages.page)
    app.router.add_get("/api/catalog", pages.all)
    app.router.add_get("/api/catalog/song", pages.song)
    return pages
