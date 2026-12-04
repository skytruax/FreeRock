"""The real player page in headless Chrome against a real server with made-up music.

This is the whole music path short of the speakers: the game's state goes onto the hub, the
conductor tells the page, the page fetches the parts of a piece and starts its engine, and reports
back what it is playing. Skipped where Chrome is not installed.
"""
import asyncio
import datetime
import json
import shutil

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from freerock import conductor as music
from freerock import state as game
from freerock.server import ServerConfig, create_app
from freerock.settings import Settings
from test_forever import stock

CHROME = next((path for path in (shutil.which(name) for name in
                                 ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"))
               if path), None)
pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome is not installed on this machine")


def say(app, **fields):
    hub = app["hub"]
    if hub.link is not game.Link.LIVE:
        hub.publish(game.LinkChanged(link=game.Link.LIVE, previous=hub.link))
    state = game.GameState(**{"daytime": True, "zone_name": "Elwynn Forest", **fields})
    hub.publish(game.StateChanged(state=state, previous=hub.state, changed=frozenset(fields)))


async def until(condition, what, timeout=30.0):
    """Waits for `condition()` to give something true and returns it."""
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        found = condition()
        if found:
            return found
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError("Gave up waiting for " + what)
        await asyncio.sleep(0.2)


async def test_the_page_plays_the_forever_song_from_a_bucket(tmp_path):
    """The page is sent a bucket with a piece in it, fetches the parts its five decks start with,
    plays them, changes to the hard parts in a fight, and says what it has heard."""
    app = create_app(ServerConfig(var_dir=tmp_path / "var", keep_log=False))
    conductor = music.attach(app, settings=Settings(var_dir=tmp_path / "var"))
    bucket = conductor.buckets.get("Duskwood", "knight")
    stock(bucket, tiers=(1, 2), bars=16)
    server = TestServer(app)
    await server.start_server()
    say(app, zone_name="Duskwood", speed=7.0)
    chrome = await asyncio.create_subprocess_exec(
        CHROME, "--headless=new", "--mute-audio", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "chrome"),
        "--autoplay-policy=no-user-gesture-required", str(server.make_url("/player")),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    try:
        def playing():
            return next((s for s in conductor.statuses.values() if s.get("forever") and s.get("playing")), None)

        status = await until(playing, "the page to start the forever song")
        assert status["bucket"] == "knight/all" and status["context"] == "running" and status["started"]
        assert {"texture", "lead"} <= set(status["playing"])
        assert not [note for note in conductor.notes if "problem" in note], conductor.notes

        # A fight against an elite: every deck that plays changes to its hard part.
        say(app, zone_name="Duskwood", speed=7.0, in_combat=True, has_target=True, target_class="elite")

        def fighting():
            return next((s for s in conductor.statuses.values() if s.get("forever") and all(
                s["playing"].get(channel, {}).get("tier") == 2 for channel in ("drums", "bass", "rhythm", "lead"))), None)

        fight = await until(fighting, "the decks to change to their hard parts")
        assert fight["late"] == 0
        # What it has played has been counted, for choosing what comes next.
        await until(lambda: sum(clip.plays for clip in bucket.clips) >= 5, "the parts heard to be counted")
        before = fight["time"]
        later = await until(lambda: next((s for s in conductor.statuses.values() if s.get("time", 0) > before + 3), None),
                            "the audio clock to move on")
        assert later["late"] == 0 and not later["resting"]
        assert not [note for note in conductor.notes if "problem" in note], conductor.notes
    finally:
        chrome.terminate()
        await chrome.wait()
        await server.close()


# The player page and the phone page side by side in a page of the test's own, which presses the buttons the test asks
# for and says what the two show: a press is the whole of what the listener does.
FRAME = """<!doctype html><html><body>
<iframe id="page" src="/player" allow="autoplay" style="width:640px;height:820px"></iframe>
<iframe id="phone" src="/now" style="width:420px;height:820px"></iframe>
<script>
const inside = (frame, id) => {
  const page = document.getElementById(frame).contentWindow;
  return page && page.document ? page.document.getElementById(id) : null;
};
const text = (frame, id) => (inside(frame, id) ? inside(frame, id).textContent : null);
const pressed = [];
setInterval(async () => {
  try {
    for (const [frame, id] of await (await fetch("/todo")).json()) {
      const button = inside(frame, id);
      if (pressed.includes(frame + "/" + id) || !button || button.disabled || button.hidden) continue;
      pressed.push(frame + "/" + id);
      button.click();
    }
    await fetch("/seen", { method: "POST", body: JSON.stringify({
      pressed, song: text("page", "song"), said: text("page", "verdictText"), title: text("phone", "title"),
      style: text("phone", "style"), stands: text("phone", "stands"), phoneSaid: text("phone", "saidText"), last: text("phone", "last"),
      trouble: text("phone", "trouble"), buttons: ["good", "bad", "undo"].every((id) => inside("page", id) && inside("phone", id)) }) });
  } catch (error) {
    await fetch("/seen", { method: "POST", body: JSON.stringify({ failed: String(error && error.stack || error) }) });
  }
}, 200);
</script></body></html>"""


async def test_one_press_on_the_player_page_or_the_phone_page_is_a_verdict_on_the_song(tmp_path):
    """(2026-12-04: "the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement"; no page took a
    verdict.) Both pages have Good, Bad and Undo. Good on the phone is recorded for the song that sounds and can be undone there; Bad on the
    player page is recorded, the page leaves the song at once, and the record of what was heard says why it stopped."""
    var, seen, todo = tmp_path / "var", {}, []
    app = create_app(ServerConfig(var_dir=var, keep_log=False))
    conductor = music.attach(app, settings=Settings(var_dir=var))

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
    bucket = conductor.buckets.get("Duskwood", "knight")
    titles = {}
    for family, title in (("first-family", "First Song"), ("second-family", "Second Song"), ("third-family", "Third Song")):
        titles["knight/%s/1" % family] = title
        stock(bucket, title=title + " (open)", story="open", bars=16, track="knight/%s/1" % family, family="knight/" + family,
              source="knight/%s/1" % family)
    server = TestServer(app)
    await server.start_server()
    say(app, zone_name="Duskwood", speed=7.0)
    chrome = await asyncio.create_subprocess_exec(
        CHROME, "--headless=new", "--mute-audio", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "chrome"),
        "--autoplay-policy=no-user-gesture-required", str(server.make_url("/frame")),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)

    def lines(name):
        path = var / "log" / name
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []

    try:
        first = (await until(conductor._sounding, "the page to sound a song"))["track"]
        title = titles[first]
        await until(lambda: seen.get("song") == title and seen.get("title") == title, "both pages to show the song that sounds: %s" % seen)
        assert seen["buttons"] and seen["style"] == "Knight Rock, part 1 of 1" and seen["stands"] == "No verdict yet."
        # Good, on the phone: recorded for that song, shown, and undone.
        todo.append(["phone", "good"])
        await until(lambda: conductor.verdicts.of(first) == "good" and seen.get("phoneSaid") == "Recorded: %s is good." % title
                    and seen.get("stands") == "You called it good.", "the phone's Good to be recorded and shown: %s" % seen)
        todo.append(["phone", "undo"])
        await until(lambda: conductor.verdicts.of(first) is None and seen.get("phoneSaid") == "Taken back: %s has no verdict." % title,
                    "the phone's Undo to take it back: %s" % seen)
        await until(lambda: all(word in seen["last"] for word in (title, "good", "undone")), "the phone to list the two verdicts: %s" % seen)
        # Bad, on the player page: recorded, and the page leaves the song for another, no part of which comes in late.
        late = next(iter(conductor.statuses.values()))["late"]
        todo.append(["page", "bad"])
        await until(lambda: conductor.verdicts.of(first) == "bad" and seen.get("said") == "Recorded: %s is bad." % title,
                    "the page's Bad to be recorded and shown: %s" % seen)
        after = (await until(lambda: next((song for song in [conductor._sounding()] if song and song["track"] != first), None),
                             "the page to leave the song called bad", 60.0))["track"]      # (the next song's parts are fetched first)
        heard = lines("hearings-%s.jsonl" % datetime.date.today().strftime("%Y-%m"))
        assert [(line["track"], line["why"], line["from_piece"], line["pieces"]) for line in heard] == [(first, "a verdict", 1, 1)]
        assert heard[0]["cast"] == {channel: [first] for channel in heard[0]["cast"]} and len(heard[0]["cast"]) == 5, "the page says the take of each channel"
        assert [(line["verdict"], line["from"], line["track"]) for line in lines("verdicts.jsonl")] == [
            ("good", "phone", first), ("clear", "phone", first), ("bad", "page", first)]
        # Undo on the player page names the song it was on, though another sounds by now.
        todo.append(["page", "undo"])
        await until(lambda: conductor.verdicts.of(first) is None and seen.get("said") == "Taken back: %s has no verdict." % title,
                    "the page's Undo to take it back: %s" % seen)
        assert conductor.verdicts.of(after) is None and lines("verdicts.jsonl")[-1]["track"] == first
        assert seen["pressed"] == ["phone/good", "phone/undo", "page/bad", "page/undo"] and "failed" not in seen and not seen["trouble"], seen
        assert next(iter(conductor.statuses.values()))["late"] == late, "leaving the song called bad, a part came in late"
        assert not [note for note in conductor.notes if "problem" in note], conductor.notes
    finally:
        chrome.terminate()
        await chrome.wait()
        await server.close()
