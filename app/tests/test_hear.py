"""The page of songs to hear (tools/hear_page.py) and the rule that only the listener's Good brings a song into the player
(tools/rest.py heard).

(2026-12-04: "the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement", then "new
fixed songs, so fix them or delete them": every song was taken out of the player. A new song is staged and rests until the
listener has heard it and called it good.)"""
from __future__ import annotations

import asyncio
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import soundfile
from aiohttp import web
from aiohttp.test_utils import TestServer

from freerock import conductor as music
from freerock import pieces, verdicts
from freerock.server import ServerConfig, create_app
from freerock.settings import Settings

REPO = Path(__file__).resolve().parents[2]
CHROME = next(filter(None, (shutil.which(name) for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"))), None)
HOUR = 3600.0
STAGED = 1_800_000_000.0             # when the takes were staged, give or take some hours


def _tool(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / ("%s.py" % name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _stage(var: Path, track: str, title: str, at: float, *, tag: str | None = None, about: dict | None = None, tempo: float = 120.0,
           beats: float = 4.0, tonic: str = "E phrygian", whole: bool = True, stems: bool = False) -> Path:
    """A staged take as far as the page needs one: its track.json (staged at a time), its sheet's `about` where given, its whole
    file to listen to (as tools/listen.py names it) or its channels' recordings, and a line in its style's resting list."""
    style, family, take = track.split("/")
    folder = var / "studio" / style / family / take
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"style": style, "family": family, "take": int(take), "title": title, "tempo": tempo, "beats": beats,
            "bar_frames": beats * 60.0 / tempo * 48000, "tonic": tonic, "role": "wander", "moods": ["pastoral"], "light": False,
            "sections": [{"story": "open", "bars": 8}, {"story": "theme", "bars": 32}, {"story": "close", "bars": 8}], "post_s": 6.0}
    (folder / "track.json").write_text(json.dumps(meta), encoding="utf-8")
    if about is not None:
        (folder / "sheet.json").write_text(json.dumps({"about": about}), encoding="utf-8")
    if stems:
        sound = 0.2 * np.sin(np.linspace(0.0, 440.0 * 2 * np.pi, 4800))[:, None].repeat(2, axis=1)
        for channel in ("lead", "bass"):
            soundfile.write(str(folder / ("%s.flac" % channel)), sound, 48000, format="FLAC", subtype="PCM_24")
    os.utime(folder / "track.json", (at, at))
    if whole:
        listen = var / "listen" / style
        listen.mkdir(parents=True, exist_ok=True)
        path = listen / ("%s - take %s (%s).flac" % (title, take, family))
        path.write_bytes(b"fLaC")
        os.utime(path, (at + 60.0, at + 60.0))
    if tag is not None:
        resting = var / "studio" / style / "resting.txt"
        resting.write_text((resting.read_text(encoding="utf-8") if resting.is_file() else "# resting\n")
                           + "%s/%s [%s] new, not heard yet\n" % (family, take, tag), encoding="utf-8")
    return folder


def _takes(page: str) -> dict[str, str]:
    """Each take on the page by its track, with what is written for it, in the page's order."""
    return {track: inside for track, inside in re.findall(r'<section class="take" data-track="([^"]+)">(.*?)</section>', page, re.S)}


def _page(var: Path) -> str:
    return (var / "listen" / "hear.html").read_text(encoding="utf-8")


# --- the page --------------------------------------------------------------------------------------------------------


def test_the_page_puts_before_the_listener_every_take_resting_under_a_tag_and_none_other(tmp_path, capsys):
    tool = _tool("hear_page")
    var = tmp_path / "var"
    _stage(var, "knight/night-watch-1/1", "Night Watch", STAGED - 2 * HOUR, tag="new-1205", tempo=78.0, about={"metre": "4/4", "tonic": "E phrygian"})
    _stage(var, "knight/ash-road-1/2", "Ash Road", STAGED - HOUR, tag="new-1205", tonic="A minor")
    _stage(var, "warcraft/cold-quay-1/1", "Cold Quay", STAGED - 3 * HOUR, tag="new-1205", tempo=130.0, beats=3.0, tonic="Ab minor",
           about={"metre": "6/8"})
    _stage(var, "knight/old-song-1/1", "Old Song", STAGED, tag="old-1204")                   # rests under another tag
    _stage(var, "knight/in-player-1/1", "In Player", STAGED)                                 # does not rest
    _stage(var, "house/other-night-1/1", "Other Night", STAGED, tag="new-1206")              # another night's

    assert tool.main(["new-1205", "--var", str(var)]) == 0

    page = _page(var)
    takes = _takes(page)
    # Grouped by style, the newest first in each.
    assert list(takes) == ["knight/ash-road-1/2", "knight/night-watch-1/1", "warcraft/cold-quay-1/1"]
    assert page.index("<h2>Knight Rock") < page.index("Ash Road") < page.index("Night Watch") < page.index("<h2>Warcraft") < page.index("Cold Quay")
    assert "<h2>House" not in page and "Old Song" not in page and "In Player" not in page and "Other Night" not in page
    # Each with its title, its style, key, tempo and meter, its length, its whole song to play, and three buttons.
    watch = takes["knight/night-watch-1/1"]
    assert "<h3>Night Watch</h3>" in watch
    assert "Knight Rock · E phrygian · 78 beats a minute · 4/4 · 2:34" in watch               # 48 bars of four at 78, and six seconds ringing on
    assert "Warcraft · Ab minor · 130 beats a minute · 6/8 · 1:12" in takes["warcraft/cold-quay-1/1"]
    assert "Knight Rock · A minor · 120 beats a minute · 4/4 · 1:42" in takes["knight/ash-road-1/2"]     # (no sheet: four beats a bar is 4/4)
    assert '<audio controls preload="none" src="knight/Ash%20Road%20-%20take%202%20%28ash-road-1%29.flac"></audio>' in takes["knight/ash-road-1/2"]
    assert '<audio controls preload="none" src="warcraft/Cold%20Quay%20-%20take%201%20%28cold-quay-1%29.flac"></audio>' in takes["warcraft/cold-quay-1/1"]
    for inside in takes.values():
        assert all(re.search(r'<button type="button" class="%s"[^>]*>%s</button>' % (kind, kind.title()), inside) for kind in ("good", "bad", "undo"))
        assert "resting under new-1205" in inside
    # One file, nothing else to load; its script asks what stands and sends each press as a verdict from the page of takes to hear.
    assert "<script src" not in page and "<link" not in page and "http" not in page.split("<script>")[1]
    script = page.split("<script>")[1]
    assert 'fetch("/api/verdicts"' in script and 'fetch("/api/verdict",' in script
    assert 'JSON.stringify({ verdict: verdict, from: "listen", track: track })' in script
    out = capsys.readouterr().out
    assert "[new-1205]: 2 Knight Rock, 1 Warcraft, 0 House" in out and "3 songs to hear" in out


def test_the_takes_named_are_put_before_the_listener_and_one_not_staged_is_refused(tmp_path, capsys):
    tool = _tool("hear_page")
    var = tmp_path / "var"
    _stage(var, "knight/in-player-1/1", "In Player", STAGED)
    _stage(var, "knight/old-rest-1/1", "Old Rest", STAGED - 2 * HOUR)
    with open(var / "studio" / "knight" / "resting.txt", "a", encoding="utf-8") as resting:
        resting.write("old-rest-1/1 2026-11-24: until it is made again\n")                    # (a line of before there were tags)
    _stage(var, "house/other-night-1/1", "Other Night", STAGED - HOUR, tag="new-1206")
    assert tool.main(["knight/in-player-1/1", "new-1206", "knight/old-rest-1/1", "--var", str(var)]) == 0
    takes = _takes(_page(var))
    assert list(takes) == ["knight/in-player-1/1", "knight/old-rest-1/1", "house/other-night-1/1"]
    assert "not resting" in takes["knight/in-player-1/1"] and "resting under new-1206" in takes["house/other-night-1/1"]
    assert "· resting</p>" in takes["knight/old-rest-1/1"]
    before = _page(var)
    for wrong in ("knight/nowhere-1/1", "knight/in-player-1/../../house/other-night-1/1", "knight/in-player-1", "jazz/in-player-1/1"):
        with pytest.raises(SystemExit) as stopped:
            tool.main([wrong, "--var", str(var)])
        assert stopped.value.code == 2, wrong
        assert wrong in capsys.readouterr().err
    assert _page(var) == before, "nothing is written for a take that is not there"
    # A tag nothing rests under is said, and a page with nothing on it is not written over the one there.
    assert tool.main(["new-1299", "--var", str(var)]) == 1
    out = capsys.readouterr().out
    assert "[new-1299]: 0 Knight Rock, 0 Warcraft, 0 House" in out and "nothing to put before the listener" in out
    assert _page(var) == before


def test_a_takes_whole_file_is_written_where_it_is_missing_and_one_with_nothing_to_play_is_said(tmp_path, capsys):
    tool = _tool("hear_page")
    var = tmp_path / "var"
    _stage(var, "knight/fresh-gate-1/1", "Fresh Gate", STAGED, tag="new-1205", whole=False, stems=True)
    _stage(var, "knight/still-born-1/1", "Still Born", STAGED - HOUR, tag="new-1205", whole=False)        # no recordings at all
    broken = _stage(var, "knight/torn-sheet-1/1", "Torn Sheet", STAGED - 2 * HOUR, tag="new-1205")
    (broken / "track.json").write_text('{"title": "Torn', encoding="utf-8")
    os.utime(broken / "track.json", (STAGED - 2 * HOUR, STAGED - 2 * HOUR))
    _stage(var, "knight/later-gate-1/1", "Later Gate", STAGED - 3 * HOUR, tag="new-1205", whole=False, stems=True)

    assert tool.main(["new-1205", "--var", str(var), "--no-write"]) == 1
    takes = _takes(_page(var))
    assert len(takes) == 4 and "<audio" not in takes["knight/fresh-gate-1/1"] and "is not written yet" in takes["knight/fresh-gate-1/1"]
    assert not (var / "listen" / "knight" / "Fresh Gate - take 1 (fresh-gate-1).flac").exists()
    capsys.readouterr()

    assert tool.main(["new-1205", "--var", str(var)]) == 1
    whole = var / "listen" / "knight" / "Fresh Gate - take 1 (fresh-gate-1).flac"
    audio, rate = soundfile.read(str(whole))
    assert rate == 48000 and len(audio) == 4800 and abs(np.abs(audio).max() - 0.89) < 0.01      # the channels together, as the listening pages write them
    takes = _takes(_page(var))
    assert 'src="knight/Fresh%20Gate%20-%20take%201%20%28fresh-gate-1%29.flac"' in takes["knight/fresh-gate-1/1"]
    assert "has no recordings to play" in takes["knight/still-born-1/1"] and "<audio" not in takes["knight/still-born-1/1"]
    assert "cannot be read" in takes["knight/torn-sheet-1/1"] and "<h3>knight/torn-sheet-1/1</h3>" in takes["knight/torn-sheet-1/1"]
    assert all('class="good"' in inside for inside in takes.values()), "a take with a fault keeps its buttons: the server says what it can"
    out = capsys.readouterr().out
    assert "NOT to be heard: knight/still-born-1/1: it has no recordings to play" in out
    assert re.search(r"NOT to be heard: knight/torn-sheet-1/1: .*track.json cannot be read", out)


def test_the_now_page_links_the_page_of_songs_to_hear(tmp_path):
    now_page = _tool("now_page")
    var = tmp_path / "var"
    _stage(var, "knight/night-watch-1/1", "Night Watch", STAGED)
    assert now_page.main(["--var", str(var)]) == 0
    assert "<a href='hear.html'>songs to hear</a>" in (var / "listen" / "now.html").read_text(encoding="utf-8")


@pytest.mark.skipif(CHROME is None, reason="no Chrome to open the page with")
def test_the_page_says_when_the_server_cannot_be_asked(tmp_path):
    """Opened from the disk there is no server to ask what stands: the page says so at its top, with the browser's own words."""
    tool = _tool("hear_page")
    var = tmp_path / "var"
    _stage(var, "knight/night-watch-1/1", "Night Watch", STAGED, tag="new-1205")
    assert tool.main(["new-1205", "--var", str(var)]) == 0
    out = subprocess.run([CHROME, "--headless=new", "--mute-audio", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "chrome"),
                          "--virtual-time-budget=5000", "--dump-dom", "file://%s" % (var / "listen" / "hear.html")],
                         capture_output=True, text=True, timeout=120, check=True).stdout
    trouble = re.search(r'<p id="trouble"([^>]*)>(.*?)</p>', out, re.S)
    assert trouble and "hidden" not in trouble[1], out[-600:]
    assert trouble[2].startswith("What stands for each song could not be read from the FreeRock server: ")


# The page of songs to hear in a page of the test's own, served by a real server: the test's page presses the buttons the test
# asks for, and says what each take shows.
FRAME = """<!doctype html><html><body>
<iframe id="hear" src="/listen/hear.html" style="width:760px;height:1600px"></iframe>
<script>
const done = [];
setInterval(async () => {
  try {
    const page = document.getElementById("hear").contentDocument;
    for (const [step, track, kind] of await (await fetch("/todo")).json()) {
      const take = page && page.querySelector('.take[data-track="' + track + '"]');
      const button = take && take.querySelector("button." + kind);
      if (done.includes(step) || !button || button.disabled) continue;
      done.push(step);
      button.click();
    }
    const shown = {};
    for (const take of page ? page.querySelectorAll(".take") : []) {
      shown[take.dataset.track] = { stands: take.querySelector(".stands").textContent, good: take.querySelector("button.good").getAttribute("aria-pressed"),
                                    bad: take.querySelector("button.bad").getAttribute("aria-pressed"), undo: !take.querySelector("button.undo").disabled };
    }
    const trouble = page && page.getElementById("trouble");
    await fetch("/seen", { method: "POST", body: JSON.stringify({ done, shown, trouble: trouble && !trouble.hidden ? trouble.textContent : "" }) });
  } catch (error) {
    await fetch("/seen", { method: "POST", body: JSON.stringify({ failed: String(error && error.stack || error) }) });
  }
}, 200);
</script></body></html>"""


async def _until(condition, what, timeout=30.0):
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        found = condition()
        if found:
            return found
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError("Gave up waiting for " + what)
        await asyncio.sleep(0.2)


@pytest.mark.skipif(CHROME is None, reason="no Chrome to open the page with")
async def test_good_bad_and_undo_on_the_page_are_the_listeners_verdict(tmp_path):
    """One press is a verdict on the whole take, written as from the page of takes to hear; Undo takes it back for ten seconds
    after; what stands is shown when the page is opened and after every press; and what the server says went wrong is on the page."""
    tool = _tool("hear_page")
    var, seen, todo = tmp_path / "var", {}, []
    first, second = "knight/night-watch-1/1", "warcraft/cold-quay-1/1"
    _stage(var, first, "Night Watch", STAGED, tag="new-1205")
    _stage(var, second, "Cold Quay", STAGED - HOUR, tag="new-1205")
    assert tool.main(["new-1205", "--var", str(var)]) == 0
    app = create_app(ServerConfig(var_dir=var, keep_log=False))
    conductor = music.attach(app, settings=Settings(var_dir=var))
    # Called bad on the phone before the page is opened.
    conductor.verdicts.record({"at": verdicts.now(), "verdict": "bad", "from": "phone", "track": second, "title": "Cold Quay"})

    async def frame(request):
        return web.Response(text=FRAME, content_type="text/html")

    async def asked(request):
        return web.json_response(todo)

    async def told(request):
        seen.update(await request.json())
        return web.Response(text="ok")

    app.router.add_get("/frame", frame)
    app.router.add_get("/todo", asked)
    app.router.add_post("/seen", told)
    server = TestServer(app)
    await server.start_server()
    chrome = await asyncio.create_subprocess_exec(
        CHROME, "--headless=new", "--mute-audio", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "chrome"),
        str(server.make_url("/frame")), stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)

    def shown(track):
        return seen.get("shown", {}).get(track, {})

    def lines():
        path = var / "log" / "verdicts.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []

    try:
        await _until(lambda: shown(first).get("stands") == "No verdict yet." and shown(second).get("stands") == "You called it bad.",
                     "the page to show what stands: %s" % seen)
        assert (shown(second)["bad"], shown(second)["good"], shown(first)["good"], shown(first)["undo"]) == ("true", "false", "false", False)
        # Good: recorded for that take, from the page of takes to hear, and shown with its way back.
        todo.append([1, first, "good"])
        await _until(lambda: conductor.verdicts.of(first) == "good" and shown(first).get("stands") == "Recorded: Night Watch is good."
                     and shown(first).get("good") == "true" and shown(first).get("undo"), "the Good to be recorded and shown: %s" % seen)
        line = lines()[-1]
        assert (line["verdict"], line["from"], line["track"], line["title"], line["piece"], line["zone"]) == ("good", "listen", first, "Night Watch", None, None)
        # Undo: taken back.
        todo.append([2, first, "undo"])
        await _until(lambda: conductor.verdicts.of(first) is None and shown(first).get("stands") == "Taken back: Night Watch has no verdict."
                     and shown(first).get("good") == "false" and not shown(first).get("undo"), "the Undo to take it back: %s" % seen)
        # Good on the one called bad on the phone: it is good now. Undo is there for ten seconds, and then what stands is said.
        todo.append([3, second, "good"])
        await _until(lambda: conductor.verdicts.of(second) == "good" and shown(second).get("good") == "true" and shown(second).get("bad") == "false"
                     and shown(second).get("undo"), "the second's Good: %s" % seen)
        await _until(lambda: not shown(second).get("undo") and shown(second).get("stands") == "You called it good.",
                     "Undo to go after ten seconds: %s" % seen, timeout=16.0)
        # A take whose track.json cannot be read any more: nothing is recorded, and the server's own sentence is beside it.
        (var / "studio" / first / "track.json").write_text('{"title": "Ni', encoding="utf-8")
        todo.append([4, first, "bad"])
        await _until(lambda: shown(first).get("stands", "").startswith("Not recorded: No verdict was recorded for %s: %s cannot be read: "
                                                                        % (first, var / "studio" / first / "track.json")),
                     "the server's refusal to be shown: %s" % seen)
        assert conductor.verdicts.of(first) is None and shown(first)["good"] == "false" and shown(first)["bad"] == "false"
        assert [(each["verdict"], each["from"], each["track"]) for each in lines()] == [
            ("bad", "phone", second), ("good", "listen", first), ("clear", "listen", first), ("good", "listen", second)]
        assert seen["done"] == [1, 2, 3, 4] and "failed" not in seen and seen["trouble"] == "", seen
    finally:
        chrome.terminate()
        await chrome.wait()
        await server.close()


# --- rest.py heard: only the listener's Good brings a song in ------------------------------------------------------------


def _when(seconds: float) -> str:
    """A time as the server writes a verdict's."""
    return datetime.datetime.fromtimestamp(seconds).astimezone().isoformat(timespec="milliseconds")


def _said(var: Path, *given: tuple[str, str, float]) -> Path:
    """Verdicts written to the log as the server writes them: (verdict, track, when)."""
    log = verdicts.Verdicts(var / "log" / "verdicts.jsonl")
    for verdict, track, at in given:
        log.record({"at": _when(at), "verdict": verdict, "from": "listen", "track": track, **verdicts.named(track), "title": track})
    return log.path


def _files(var: Path, style: str = "knight") -> dict[str, bytes | None]:
    return {name: (var / "studio" / style / name).read_bytes() if (var / "studio" / style / name).is_file() else None
            for name in ("resting.txt", "admitted.txt")}


def _heard_var(tmp_path: Path) -> Path:
    var = tmp_path / "var"
    heard = STAGED + HOUR                                                                   # when the listener said
    _stage(var, "knight/good-song-1/1", "Good Song", STAGED, tag="new-1205")                 # resting, called good
    _stage(var, "knight/bad-song-1/1", "Bad Song", STAGED)                                   # in the player, called bad
    _stage(var, "knight/undone-1/1", "Undone", STAGED, tag="new-1205")                       # called good, and taken back
    _stage(var, "knight/undone-2/1", "Undone Too", STAGED)                                   # in the player, called bad, and taken back
    _stage(var, "knight/out-already-1/1", "Out Already", STAGED, tag="new-1205")             # resting, called bad
    _stage(var, "knight/made-again-1/1", "Made Again", STAGED + 2 * HOUR, tag="new-1205")    # called good, then performed again
    _stage(var, "knight/heard-new-1/1", "Heard New", STAGED)                                 # staged since the build, not rested yet, called good
    _stage(var, "warcraft/other-style-1/1", "Other Style", STAGED, tag="new-1205")           # another style's
    _said(var, ("good", "knight/good-song-1/1", heard), ("bad", "knight/bad-song-1/1", heard), ("good", "knight/undone-1/1", heard),
          ("clear", "knight/undone-1/1", heard + 5), ("bad", "knight/undone-2/1", heard), ("clear", "knight/undone-2/1", heard + 5),
          ("bad", "knight/out-already-1/1", heard), ("good", "knight/made-again-1/1", heard), ("good", "knight/heard-new-1/1", heard),
          ("good", "warcraft/other-style-1/1", heard), ("bad", "knight/gone-1/1", heard))
    return var


def test_heard_brings_back_a_take_called_good_and_rests_one_called_bad(tmp_path, monkeypatch, capsys):
    tool = _tool("rest")
    var = _heard_var(tmp_path)
    monkeypatch.setattr(tool, "VAR", var)
    heard = _when(STAGED + HOUR)
    before = _files(var)

    # --dry says what it would do, and changes nothing.
    assert tool.main(["heard", "knight", "--dry"]) == 0
    out = capsys.readouterr().out
    assert "good-song-1/1 comes back from [new-1205]: the owner's Good, %s" % heard in out
    assert "bad-song-1/1 rests under [bad]: the owner's Bad, %s" % heard in out
    assert out.splitlines()[-1].startswith("knight: ") and "--dry: nothing was changed" in out.splitlines()[-1]
    assert _files(var) == before and before["admitted.txt"] is None

    assert tool.main(["heard", "knight"]) == 0
    out = capsys.readouterr().out
    resting = pieces.resting(var, "knight")                                     # (as the bucket's builder reads it)
    assert "good-song-1/1" not in resting, "called good: it comes back"
    assert resting["bad-song-1/1"] == "[bad] the owner's Bad, %s" % heard
    assert resting["undone-1/1"] == "[new-1205] new, not heard yet", "its verdict was taken back: it stays as it was"
    assert "undone-2/1" not in resting
    assert resting["out-already-1/1"] == "[new-1205] new, not heard yet"
    assert resting["made-again-1/1"] == "[new-1205] new, not heard yet", "performed again since its Good: not what was heard"
    assert "heard-new-1/1" not in resting
    assert set(pieces.resting(var, "warcraft")) == {"other-style-1/1"}, "another style is not touched"
    admitted = (var / "studio" / "knight" / "admitted.txt").read_text(encoding="utf-8").splitlines()
    assert admitted[0].startswith("#") and admitted[1:] == ["good-song-1/1 [new-1205] the owner's Good, %s" % heard,
                                                            "heard-new-1/1 [good] the owner's Good, %s" % heard]
    # Each one moved is said, and why; and what is not moved for a reason.
    assert "knight: good-song-1/1 comes back from [new-1205]: the owner's Good, %s (from the page of songs to hear)" % heard in out
    assert "knight: bad-song-1/1 rests under [bad]: the owner's Bad, %s (from the page of songs to hear)" % heard in out
    assert "knight: heard-new-1/1 is let in, not resting: the owner's Good, %s (from the page of songs to hear)" % heard in out
    assert re.search(r"knight: made-again-1/1 stays resting: it was performed again at .*, after the owner's Good of %s" % re.escape(heard), out)
    assert "knight/gone-1/1" in out and "not staged" in out
    assert out.splitlines()[-1] == ("knight: 1 brought back and 1 let in on the owner's Good, 1 rested on the owner's Bad, 1 held (performed "
                                    "again since its Good). Heard after: var/passes/rebuild.sh knight")
    # The build's look for new songs, after it, does not rest what was let in.
    folder = var / "buckets" / "knight" / "all"
    folder.mkdir(parents=True)
    (folder / "bucket.json").write_text(json.dumps({"pieces": {"p1": {"source": "knight/bad-song-1/1"}, "p2": {"source": "knight/undone-2/1"}}}),
                                        encoding="utf-8")
    assert tool.new_songs(var, "knight") == []
    # Said again, nothing moves.
    assert tool.main(["heard", "knight"]) == 0
    assert capsys.readouterr().out.splitlines()[-1].startswith("knight: 0 brought back and 0 let in on the owner's Good, 0 rested on the owner's Bad, 1 held")
    assert (var / "studio" / "knight" / "admitted.txt").read_text(encoding="utf-8").splitlines()[1:] == admitted[1:]


def test_heard_refuses_a_log_of_verdicts_it_cannot_read_and_moves_nothing(tmp_path, monkeypatch, capsys):
    tool = _tool("rest")
    var = _heard_var(tmp_path)
    monkeypatch.setattr(tool, "VAR", var)
    log = var / "log" / "verdicts.jsonl"
    before = _files(var)
    # A line cut short (the machine went down as it was written): said with its number, and nothing is moved, the good ones neither.
    log.write_text(log.read_text(encoding="utf-8") + '{"at": "2026-12-05T21:00:00", "verdict": "go', encoding="utf-8")
    assert tool.main(["heard", "knight"]) == 1
    said = capsys.readouterr()
    assert "Line 12 of %s cannot be read as a verdict" % log in said.err
    assert "knight: the listener's verdicts could not be read: nothing was moved" in said.err
    assert _files(var) == before
    # A line that is a verdict on nothing, likewise.
    log.write_text(log.read_text(encoding="utf-8").rsplit("\n", 1)[0] + '\n{"verdict": "good", "track": ""}\n', encoding="utf-8")
    assert tool.main(["heard", "knight", "--dry"]) == 1
    assert "Line 12 of %s cannot be read as a verdict: a verdict is an object that names its song's track" % log in capsys.readouterr().err
    # A log that cannot be read at all.
    log.write_bytes(b"\xff\xfe not text\n")
    assert tool.main(["heard", "knight"]) == 1
    assert "%s cannot be read: UnicodeDecodeError" % log in capsys.readouterr().err
    log.unlink()
    log.mkdir()                                                              # (freerock.verdicts would take a folder for no log at all)
    assert tool.main(["heard", "knight"]) == 1
    assert "%s cannot be read: it is not a file" % log in capsys.readouterr().err
    assert _files(var) == before
    # No log: no verdict has been given yet, and that is said.
    log.rmdir()
    assert tool.main(["heard", "knight"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "knight: no verdict has been given yet (%s is not there): nothing was moved" % log
    with pytest.raises(SystemExit):
        tool.main(["heard", "Knight"])                                       # not a style that has a studio
