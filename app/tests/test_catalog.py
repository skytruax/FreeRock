"""The catalog of every song (freerock.catalog, tools/catalog.py, tools/catalog_art.py): the studio's files read into one database,
where each song stands, and what the page asks the server. (2026-12-11, Sky: "Lets create a catalog system that lets us search and
play all our songs", "lets move to a db system", "and design a /listen/catalog".)"""
from __future__ import annotations

import gzip
import importlib.util
import io
import json
import os
import sqlite3
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from freerock import atlas, catalog, kinds
from freerock import conductor as music
from freerock.server import ServerConfig, create_app
from freerock.settings import Settings
from test_taste import house_sheet, knight_sheet

REPO = Path(__file__).resolve().parents[2]


def staged(var: Path, style: str, family: str, take: int, *, sheet: dict | None = None, stems: bool = True, listen: bool = True,
           title: str = "Test Ride", **meta) -> str:
    """A staged take: its track.json, its sheet where one is given, its five recordings and its listening file (all empty: the
    catalog asks only whether they are there)."""
    folder = var / "studio" / style / family / str(take)
    folder.mkdir(parents=True)
    said = {"style": style, "family": family, "take": take, "title": title, "tempo": 120.0, "beats": 4, "bar_frames": 96000.0,
            "tonic": "D dorian", "moods": ["pastoral", "highland"], "role": "wander", "light": False, "settings": ["road"],
            "sections": [{"story": "open", "bars": 4}, {"story": "theme", "bars": 8}]}
    said.update(meta)
    (folder / "track.json").write_text(json.dumps(said), encoding="utf-8")
    if sheet is not None:
        (folder / "sheet.json").write_text(json.dumps(sheet), encoding="utf-8")
    if stems:
        for channel in catalog.CHANNELS:
            (folder / (channel + ".flac")).write_bytes(b"")
    if listen:
        (var / "listen" / style).mkdir(parents=True, exist_ok=True)
        (var / "listen" / style / ("%s - take %s (%s).flac" % (title, take, family))).write_bytes(b"")
    return "%s/%s/%s" % (style, family, take)


def in_player(var: Path, style: str, tracks: list[str]) -> None:
    folder = var / "buckets" / style / "all"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bucket.json").write_text(json.dumps({"pieces": {"p%d" % index: {"track": track, "place": 0} for index, track in enumerate(tracks)}}), encoding="utf-8")


def lines(path: Path, entries: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join((entry if isinstance(entry, str) else json.dumps(entry)) + "\n" for entry in entries), encoding="utf-8")


def rows(var: Path) -> dict[str, dict]:
    db = catalog.reader(var / "catalog.sqlite3")
    try:
        return {row["track"]: dict(row) for row in db.execute("select * from songs")}
    finally:
        db.close()


def test_a_sync_reads_each_take_once_and_afterwards_only_what_changed(tmp_path):
    var = tmp_path / "var"
    one = staged(var, "knight", "pastoral-test-ride-1", 1, sheet=knight_sheet())
    staged(var, "house", "pastoral-99", 3, sheet=house_sheet(), title="Test Plant III")
    first = catalog.sync(var)
    assert (first["songs"], first["read"], first["version"]) == (2, 2, 1) and first["changed"] >= 2
    again = catalog.sync(var)
    assert (again["read"], again["changed"], again["version"]) == (0, 0, 1)               # nothing moved: nothing read, no new version
    sheet = var / "studio" / one / "sheet.json"
    sheet.write_text(json.dumps(knight_sheet(tonic="D minor")), encoding="utf-8")
    os.utime(sheet, (sheet.stat().st_atime, sheet.stat().st_mtime + 5))
    third = catalog.sync(var)
    assert (third["read"], third["version"]) == (1, 2) and rows(var)[one]["mode"] == "minor" and rows(var)[one]["changed"] == 2
    assert catalog.sync(var, full=True)["read"] == 2                                       # asked to, every take is read again
    # A take whose folder is gone leaves the catalog, and that is said.
    for path in (var / "studio" / "house" / "pastoral-99" / "3").iterdir():
        path.unlink()
    assert catalog.sync(var)["gone"] == ["house/pastoral-99/3"] and set(rows(var)) == {one}


def test_what_a_song_is_comes_from_its_track_and_its_sheet(tmp_path):
    var = tmp_path / "var"
    sheet = knight_sheet(writer={"name": "compose", "edition": 2, "rework": 2})
    sheet["history"] = [{"revision": 1, "when": "2026-11-27T00:28:59", "what": "the first draft"},
                        {"revision": 2, "when": "2026-12-09T21:10:00", "what": "reworked by the composer"}]
    track = staged(var, "knight", "pastoral-test-ride-1", 2, sheet=sheet, title="King's Test")
    bare = staged(var, "warcraft", "old-march-1", 1, title="Old March", tonic="E minor", moods=["haunted"], role="night", light=True)
    catalog.sync(var)
    song = rows(var)[track]
    assert (song["style"], song["family"], song["take"], song["title"], song["character"]) == ("knight", "pastoral-test-ride-1", 2, "King's Test", "test ride")
    assert (song["role"], song["kind"], json.loads(song["kinds"]), song["light"]) == ("wander", "pastoral", ["pastoral", "highland"], 0)
    assert (song["tonic"], song["mode"], song["tempo"], song["metre"], song["seconds"]) == ("D dorian", "dorian", 120.0, "4/4", 24.0)
    assert (song["written"], song["reworked"], song["writer"]) == ("2026-11-27", "2026-12-09", "an old song reworked")
    assert (song["lead"], song["players"], song["has_sheet"]) == ("lead guitar", "the house band", 1)
    assert json.loads(song["traits"])["tune motion"] == "sings in steps" and [entry["what"] for entry in json.loads(song["history"])][-1] == "reworked by the composer"
    # A take of before the sheets: what its track.json says, and no more.
    old = rows(var)[bare]
    assert (old["has_sheet"], old["written"], old["mode"], old["kind"], old["role"], old["light"]) == (0, "", "minor", "haunted", "night", 1)
    assert old["writer"] == "the old writer, before the sheets were kept" and json.loads(old["traits"])["weight"] == "light"


def test_where_a_song_stands_is_read_from_the_player_the_resting_list_the_verdicts_and_its_recordings(tmp_path):
    var = tmp_path / "var"
    new = knight_sheet()
    playing = staged(var, "knight", "a-1", 1, sheet=new, title="Playing")
    coming = staged(var, "knight", "b-1", 1, sheet=new, title="Coming")
    fresh = staged(var, "knight", "c-1", 1, sheet=new, title="Fresh")                       # rested as new by a build: the next one lets it in
    old = staged(var, "knight", "d-1", 1, sheet=knight_sheet(writer={"name": "take"}), title="Old")
    thrown = staged(var, "knight", "e-1", 1, sheet=knight_sheet(writer={"name": "take"}), title="Thrown", stems=False, listen=False)
    banned = staged(var, "knight", "f-1", 1, sheet=new, title="Banned")
    faulty = staged(var, "knight", "g-1", 1, sheet=new, title="Faulty")
    paper = staged(var, "knight", "h-1", 1, sheet=new, title="Paper", stems=False, listen=False)
    never = staged(var, "knight", "i-1", 1, sheet=knight_sheet(writer={"name": "take"}), title="Never")
    in_player(var, "knight", [playing])
    lines(var / "studio" / "knight" / "resting.txt", ["# Songs staged and kept out of the player for now.", "c-1/1 [new-1211] new, until it is let in",
                                                       "d-1/1 [old-1204] 2026-12-04: the old writer's", "e-1/1 [old-1204] 2026-12-04: the old writer's",
                                                       "i-1/1 [new-1127] new in November"])
    lines(var / "log" / "verdicts.jsonl", [{"verdict": "bad", "track": banned, "at": "2026-12-10T17:34:07.415-05:00", "zone": "Duskwood"},
                                            {"verdict": "good", "track": playing, "at": "2026-12-09T20:00:00.000-05:00", "zone": "City of Dalaran"}])
    lines(var / "log" / "hearings-2026-12.jsonl", [{"track": playing, "seconds": 300.5, "began": "2026-12-09T19:55:00", "ended": "2026-12-09T20:00:00"},
                                                    {"track": playing, "seconds": 100.0, "began": "2026-12-10T21:00:00", "ended": "2026-12-10T21:01:40"}])
    lines(var / "passes" / "floor-checked.jsonl", [{"track": faulty, "staged": (var / "studio" / faulty / "track.json").stat().st_mtime, "fault": "no rhythm stem"},
                                                    {"track": coming, "staged": 1.0, "fault": "an older staging's fault"}])
    lines(var / "passes" / "lane-first" / "10-day.txt.running", ["d-1/1 z-1/1"])               # an old song reworked, listed to be recorded; a new one
    lines(var / "passes" / "lane-more" / "20-night.txt", ["y-1/2 z-1/1"])
    catalog.sync(var)
    songs = rows(var)
    assert {songs[track]["title"]: songs[track]["state"] for track in songs} == {
        "Playing": "player", "Coming": "coming", "Fresh": "coming", "Old": "resting", "Thrown": "resting", "Banned": "bad", "Faulty": "left out",
        "Paper": "paper", "Never": "resting"}
    assert (songs[old]["tag"], songs[old]["why"], songs[old]["recorded"], songs[old]["queued"]) == ("old-1204", "2026-12-04: the old writer's", 1, "lane-first")
    assert (songs[thrown]["recorded"], songs[thrown]["listen"], songs[paper]["recorded"]) == (0, "", 0)
    assert songs[faulty]["why"] == "no rhythm stem" and songs[coming]["why"] == ""
    assert (songs[banned]["verdict"], songs[banned]["verdict_at"], songs[banned]["verdict_zone"]) == ("bad", "2026-12-10T17:34:07", "Duskwood")
    assert (songs[playing]["verdict"], songs[playing]["hearings"], songs[playing]["heard"], songs[playing]["last_heard"]) == ("good", 2, 400.5, "2026-12-10T21:01:40")
    assert songs[playing]["listen"] == "/listen/knight/Playing%20-%20take%201%20%28a-1%29.flac" and songs[never]["tag"] == "new-1127"
    # What waits in the lanes and is not staged yet, in the order it will be recorded; the zones, with a place seen in play.
    db = catalog.reader(var / "catalog.sqlite3")
    try:
        told = catalog.everything(db)
    finally:
        db.close()
    assert [(entry["word"], entry["lane"], entry["list"], entry["running"]) for entry in told["queue"]] == [("z-1/1", "lane-first", "10-day", 1), ("y-1/2", "lane-more", "20-night", 0)]
    zones = {zone["slug"]: zone for zone in told["zones"]}
    assert len(zones) == len(atlas.zones()) + 1 and zones["duskwood"]["kinds"] == ["haunted"] and zones["duskwood"]["continent"] == "Eastern Kingdoms"
    assert zones["city-of-dalaran"]["continent"] == "Seen in play" and zones["city-of-dalaran"]["seen"] is True and zones["tanaris"]["continent"] == "Kalimdor"
    assert told["kinds"] == list(kinds.KINDS) and len(told["songs"]) == 9 and set(told["songs"][0]) == set(catalog.LISTED)
    # A line of a log that cannot be read stops the sync with its place: a catalog that left it out would be quietly wrong.
    with (var / "log" / "hearings-2026-12.jsonl").open("a", encoding="utf-8") as out:
        out.write("{not a hearing\n")
    with pytest.raises(ValueError, match="line 3"):
        catalog.sync(var)


def test_the_patterns_in_the_verdicts_lean_on_every_song(tmp_path):
    var = tmp_path / "var"
    good = [staged(var, "knight", "g%d-1" % index, 1, sheet=knight_sheet(), title="Good %d" % index) for index in (1, 2)]
    bad = [staged(var, "knight", "b%d-1" % index, 1, sheet=knight_sheet(tonic="D minor"), title="Bad %d" % index) for index in (1, 2)]
    unheard = staged(var, "knight", "u-1", 1, sheet=knight_sheet(), title="Unheard")
    lines(var / "log" / "verdicts.jsonl", [{"verdict": "good", "track": track} for track in good] + [{"verdict": "bad", "track": track} for track in bad])
    catalog.sync(var)
    songs = rows(var)
    assert songs[unheard]["lean"] > 0 > songs[bad[0]]["lean"] and "mode: dorian" in songs[unheard]["lean_why"]
    db = catalog.reader(var / "catalog.sqlite3")
    try:
        found = {(row["scope"], row["trait"], row["word"]): dict(row) for row in db.execute("select * from patterns")}
    finally:
        db.close()
    assert found[("knight", "mode", "dorian")]["good"] == 2 and "2 Good, 0 Bad" in found[("knight", "mode", "dorian")]["said"]


def test_a_catalog_of_another_schema_is_said_and_one_that_is_not_there(tmp_path):
    var = tmp_path / "var"
    staged(var, "knight", "a-1", 1, sheet=knight_sheet())
    with pytest.raises(FileNotFoundError, match="tools/catalog.py sync"):
        catalog.reader(var / "catalog.sqlite3")
    catalog.sync(var)
    db = sqlite3.connect(var / "catalog.sqlite3")
    db.execute("update meta set value = '0' where key = 'schema'")
    db.commit()
    db.close()
    for opened in (catalog.reader, catalog.connect):
        with pytest.raises(ValueError, match="sync --fresh"):
            opened(var / "catalog.sqlite3")


async def _get(server: TestServer, path: str, **more):
    async with aiohttp.ClientSession() as session:
        response = await session.get(server.make_url(path), **more)
        return response, await response.read()


async def test_the_server_gives_the_page_its_files_the_whole_list_and_one_song(tmp_path):
    var = tmp_path / "var"
    app = create_app(ServerConfig(var_dir=var, keep_log=False))
    music.attach(app, settings=Settings(var_dir=var))
    server = TestServer(app)
    await server.start_server()
    try:
        # Before there is a catalog: the page is there, and what it asks for says what to do.
        page, body = await _get(server, "/listen/catalog")
        assert page.status == 200 and page.headers["Cache-Control"] == "no-cache" and b"/listen/catalog/catalog.js" in body
        script, _ = await _get(server, "/listen/catalog/catalog.js")
        assert script.status == 200 and script.headers["Content-Type"].startswith("application/javascript")
        assert (await _get(server, "/listen/catalog/catalog.css"))[0].status == 200 and (await _get(server, "/listen/catalog/secrets.txt"))[0].status == 404
        slash, _ = await _get(server, "/listen/catalog/", allow_redirects=False)
        assert slash.status == 302 and slash.headers["Location"] == "/listen/catalog"
        none, said = await _get(server, "/api/catalog")
        assert none.status == 503 and b"tools/catalog.py sync" in said
        one = staged(var, "knight", "pastoral-test-ride-1", 1, sheet=knight_sheet(), title="First Ride")
        two = staged(var, "knight", "pastoral-test-ride-1", 2, sheet=knight_sheet(), title="Second Ride")
        catalog.sync(var)
        whole, body = await _get(server, "/api/catalog")
        assert whole.status == 200 and whole.headers["Content-Encoding"] == "gzip"
        told = json.loads(body)                                             # (the session has taken the gzip off)
        assert told["version"] == 1 and {song["track"] for song in told["songs"]} == {one, two} and len(told["zones"]) == len(atlas.zones())
        same, body = await _get(server, "/api/catalog?since=1")
        assert json.loads(body) == {"version": 1, "unchanged": True}
        moved, body = await _get(server, "/api/catalog?since=0")
        assert len(json.loads(body)["songs"]) == 2
        song, body = await _get(server, "/api/catalog/song?track=" + one)
        found = json.loads(body)
        assert song.status == 200 and found["title"] == "First Ride" and found["traits"]["mode"] == "dorian" and found["history"][0]["what"] == "the first draft"
        assert [(each["track"], each["title"]) for each in found["sisters"]] == [(two, "Second Ride")]
        assert (await _get(server, "/api/catalog/song?track=knight/nothing/9"))[0].status == 404
        # The listening files are still served beside it, and a listing of their folder.
        assert (await _get(server, "/listen/knight/First%20Ride%20-%20take%201%20%28pastoral-test-ride-1%29.flac"))[0].status == 200
    finally:
        await server.close()


def _tool(name: str):
    spec = importlib.util.spec_from_file_location("tool_" + name, REPO / "tools" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_tool_syncs_says_what_the_catalog_holds_and_finds_songs(tmp_path, capsys):
    var = tmp_path / "var"
    track = staged(var, "knight", "haunted-test-ride-1", 1, sheet=knight_sheet(), title="Lantern Ride", moods=["haunted"])
    staged(var, "house", "pastoral-99", 3, sheet=house_sheet(), title="Test Plant III", moods=["pastoral"])
    in_player(var, "knight", [track])
    tool = _tool("catalog")
    assert tool.main(["sync", "--var", str(var)]) == 0
    assert "2 songs, 2 read" in capsys.readouterr().out
    assert tool.main(["--var", str(var)]) == 0
    out = capsys.readouterr().out
    assert "version 1" in out and "knight" in out and "1 in the player" in out and "1 in at the next build" in out
    assert tool.main(["find", "duskwood", "lantern", "--var", str(var)]) == 0               # a zone's name finds the songs of its kind of place
    out = capsys.readouterr().out
    assert track in out and "1 songs" in out and "pastoral-99" not in out
    assert tool.main(["find", "nothing-like-this", "--var", str(var)]) == 1
    assert tool.main(["sync", "--fresh", "--var", str(var)]) == 0 and "version 1" in capsys.readouterr().out


def test_every_zone_kind_and_moment_has_a_picture_named_and_a_loading_screen_is_cut_to_its_drawing(tmp_path, monkeypatch, capsys):
    from PIL import Image
    art = _tool("catalog_art")
    known = {atlas.slug(name) for name in json.loads(atlas.ZONES_FILE.read_text(encoding="utf-8"))["zones"]}
    assert known <= set(art.ZONES) | set(art.NO_ICON), "a zone of the atlas has no picture named: %s" % sorted(known - set(art.ZONES) - set(art.NO_ICON))
    assert set(art.KINDS) == set(kinds.KINDS) and set(art.STYLES) == set(catalog.STYLES)
    assert set(art.ROLES) == {"wander", "town", "ember", "depths", "night", "camp", "storm", "battle", "boss", "battleground"}
    # A loading screen: bands of one flat tone above and below the drawing, and nothing drawn outside the middle.
    screen = Image.new("RGBA", (400, 200), (120, 120, 120, 255))
    for x in range(400):
        for y in range(50, 150):
            screen.putpixel((x, y), (x % 256, (x * 3) % 256, y, 255))
    stored = io.BytesIO()
    screen.save(stored, "PNG")
    cut = art.drawing(stored.getvalue(), width=200)
    assert cut.size == (200, 50)
    # Fetching: what the mirror has is written and named in the manifest; what it has not is said, and the tool ends with 1.
    icon = io.BytesIO()
    Image.new("RGB", (64, 64), (10, 200, 30)).save(icon, "PNG")

    def fetch(path: str) -> bytes:
        if "Duskwood" in path:
            raise OSError("404 for " + path)
        return stored.getvalue() if path.startswith("Glues/") else icon.getvalue()
    monkeypatch.setattr(art, "fetch", fetch)
    assert art.main(["--var", str(tmp_path / "var")]) == 1
    manifest = json.loads((tmp_path / "var" / "listen" / "catalog-art" / "manifest.json").read_text(encoding="utf-8"))
    assert "Blizzard Entertainment" in manifest["credit"] and manifest["zones"]["elwynn-forest"] == "zones/elwynn-forest.png"
    assert "duskwood" not in manifest["zones"] and manifest["zones"]["zephras-isle"] == "zones/zephras-isle.png" and len(manifest["hero"]) == len(art.HERO)
    assert Image.open(tmp_path / "var" / "listen" / "catalog-art" / "zones" / "elwynn-forest.png").size == (256, 256)
    assert "NOT FETCHED: zones duskwood" in capsys.readouterr().err
