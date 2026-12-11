"""The real catalog page in headless Chrome over a real catalog: found, searched, walked by zone, played, judged.

tests/web/catalog_drive.html holds the page in a frame and uses it as a listener does; what it finds at each step is held against
what the catalog was given. The listening files are real FLAC files, so "it plays" means Chrome decoded one and its clock moved.
Skipped where Chrome is not installed.
"""
import asyncio
import os
import shutil
from pathlib import Path

import numpy as np
import pytest
import soundfile
from aiohttp import web
from aiohttp.test_utils import TestServer

from freerock import catalog
from test_catalog import in_player, lines, staged
from test_taste import house_sheet, knight_sheet

HERE = Path(__file__).resolve().parent
CHROME = next((path for path in (shutil.which(name) for name in
                                 ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"))
               if path), None)
pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome is not installed on this machine")


def song(var: Path, style: str, family: str, take: int, title: str, age: float, sheet: dict, **meta) -> str:
    """A staged take with a listening file that plays (three seconds of a tone), staged `age` seconds ago."""
    track = staged(var, style, family, take, sheet=sheet, title=title, **meta)
    wave = 0.2 * np.sin(2 * np.pi * 330.0 * np.arange(3 * 48000) / 48000).astype(np.float32)
    soundfile.write(str(var / "listen" / style / ("%s - take %s (%s).flac" % (title, take, family))), np.stack([wave, wave], axis=1), 48000)
    path = var / "studio" / track / "track.json"
    os.utime(path, (path.stat().st_atime, path.stat().st_mtime - age))
    return track


async def test_the_page_lists_searches_walks_a_zone_plays_and_takes_a_verdict(tmp_path):
    var = tmp_path / "var"
    walk = song(var, "knight", "haunted-lantern-walk-1", 1, "Lantern Walk", 10, knight_sheet(), moods=["haunted"])
    road = song(var, "knight", "haunted-lantern-walk-1", 2, "Lantern Road", 20, knight_sheet(), moods=["haunted"])
    mill = song(var, "warcraft", "pastoral-mill-1", 1, "Mill Song", 30, dict(knight_sheet(band=False), style="warcraft"), moods=["pastoral"], role="town")
    song(var, "house", "haunted-07", 1, "Bone Yard I", 40, house_sheet(), moods=["haunted"], role="night")           # recorded, not in the player yet
    old = staged(var, "knight", "old-march-1", 1, sheet=knight_sheet(writer={"name": "take"}), title="Old March", moods=["haunted"], listen=False)
    in_player(var, "knight", [walk, road])
    in_player(var, "warcraft", [mill])
    lines(var / "studio" / "knight" / "resting.txt", ["old-march-1/1 [old-1204] 2026-12-04: the old writer's song"])
    catalog.sync(var)

    finished = asyncio.Event()
    received: dict = {}
    judged: list = []

    async def verdict(request):
        asked = await request.json()
        judged.append(asked)
        return web.json_response({"track": asked["track"], "title": "Lantern Walk", "style": "Knight Rock",
                                  "verdict": None if asked["verdict"] == "clear" else asked["verdict"]})

    async def sounding(request):
        return web.json_response({"song": {"track": walk, "title": "Lantern Walk", "style": "Knight Rock", "piece": 1, "pieces": 9, "verdict": None}})

    async def drive(request):
        return web.FileResponse(HERE / "web" / "catalog_drive.html")

    async def done(request):
        received["results"] = await request.json()
        finished.set()
        return web.Response(text="ok")

    app = web.Application(client_max_size=4 * 1024 * 1024)
    catalog.attach(app, var)
    app.router.add_static("/listen", var / "listen")
    app.router.add_post("/api/verdict", verdict)
    app.router.add_get("/api/music", sounding)
    app.router.add_get("/drive.html", drive)
    app.router.add_post("/done", done)
    server = TestServer(app)
    await server.start_server()
    chrome = await asyncio.create_subprocess_exec(
        CHROME, "--headless=new", "--mute-audio", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "chrome"),
        "--autoplay-policy=no-user-gesture-required", "--window-size=1400,900", str(server.make_url("/drive.html")),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    try:
        await asyncio.wait_for(finished.wait(), timeout=120.0)
    finally:
        if chrome.returncode is None:
            chrome.terminate()
        await chrome.wait()
        await server.close()
    out = received["results"]
    assert "error" not in out, out.get("error")

    # The home: the catalog as the game has it, its lists, and the song the game is sounding.
    home = out["home"]
    assert home["title"] == "Every song, in one place" and home["stats"][0] == "3songs in the player"
    assert {"New", "Zones", "Moments", "Kinds of place", "Styles"} <= set(home["sections"]) and "Songs you called Good" not in home["sections"]
    assert home["live"] == "Lantern Walk" and home["liveShown"] is True and home["cards"][:2] == ["Lantern Walk", "Lantern Road"]
    assert any(link.startswith("Knight Rock") for link in home["nav"]) and any(link.startswith("Zones") for link in home["nav"])

    # A word of a title; a zone's name finds the songs of its kind of place, the ones the game has first, and the zone itself.
    assert out["search"]["rows"] == ["Lantern Walk", "Lantern Road"] and out["search"]["head"].startswith("2 songs") and out["search"]["hash"] == "#/search/lantern"
    assert out["byZone"]["zones"] == ["Duskwood"] and out["byZone"]["rows"] == ["Lantern Walk", "Lantern Road", "Bone Yard I", "Old March"]

    # The zone: what the game can play there now; by its moments; with what rests where that is asked for.
    zone = out["zone"]
    assert zone["stats"][:2] == ["2songs the game plays here", "2written for it first"] and zone["sections"] == ["On the road", "Night"]
    assert zone["rows"] == ["Lantern Walk", "Lantern Road", "Bone Yard I"] and zone["chips"] == ["Current 3"]
    assert sorted(out["zoneAll"]) == ["Bone Yard I", "Lantern Road", "Lantern Walk", "Old March"]

    # It plays: Chrome decoded the listening file and the bar says the song.
    playing = out["playing"]
    assert playing["title"] == "Lantern Walk" and playing["sub"] == "Knight Rock · Test Ride · take 1" and playing["marked"] == ["Lantern Walk"]
    assert playing["src"] == "/listen/knight/Lantern%20Walk%20-%20take%201%20%28haunted-lantern-walk-1%29.flac"
    assert playing["page"] == "Lantern Walk · FreeRock" and playing["of"] == "0:03" and playing["next"] is True

    # The song opened: where it stands, where the game plays it, its sheet read in words, its family, the way into the game's player.
    opened = out["song"]
    assert opened["title"] == "Lantern Walk" and opened["stand"].startswith("In the player") and "Duskwood" in opened["where"]
    assert {"Key", "Written", "Recorded", "Heard", "Mode", "Lead", "The tune's motion"} <= set(opened["facts"])
    assert opened["heads"][:2] == ["Where the game plays it", "The song, as a musician reads its sheet"] and opened["sisters"] == ["Lantern Road"]
    assert opened["cue"].endswith("/player?cue=knight%2Fhaunted-lantern-walk-1%2F1")

    # Good, as a page of takes says it; and the next song of the list that was playing.
    assert judged == [{"verdict": "good", "from": "listen", "track": walk}]
    assert out["verdict"] == {"said": "Lantern Walk is called Good.", "bar": True, "row": ["Good"]}
    assert out["next"]["title"] == "Lantern Road" and "take%202" in out["next"]["src"]

    # A song that rests, opened by its address: why it is not in the player.
    resting = out["resting"]
    assert resting["stand"].startswith("Resting") and "resting since December 4" in resting["stand"]
    assert "Why it is not in the player" in resting["heads"] and resting["why"] == "2026-12-04: the old writer's song"
    assert old == "knight/old-march-1/1"
