"""The listener's verdict on a song and the record of what was heard: the route the pages send a verdict to, the log and
what stands when it is read again, a "bad" that outlasts a restart and a bucket built again, the game's love and ban,
and the line written when a song has stopped sounding.

(2026-12-04: "the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement": in
three weeks no verdict on any one song had been recorded, nor which song sounded when.)"""
import asyncio
import datetime
import json
import shutil

from freerock import forever, verdicts
from freerock import state as game
from test_conductor import Clock, next_of, publish, running, until
from test_forever import stock

WORDS = ("open", "theme", "close")


def song(bucket, family, title, words=WORDS):
    """A made-up song of three pieces in a bucket, each running into the next: its track and its pieces' ids in order."""
    track, ids = "knight/%s/1" % family, []
    for word in words:
        ids.append(stock(bucket, title="%s (%s)" % (title, word), channels=("lead", "drums"), bars=2, story=word, track=track,
                         family="knight/" + family, source=track, after=ids[-1] if ids else ""))
    return track, ids


def says(bucket, piece, at=1.0, time=None, cast=None, **more):
    """What a page reports while it sounds a piece, `at` seconds into its four: with its own clock and the take each
    channel is from, where given (a page loaded before 2026-12-04 says neither)."""
    meta = bucket.pieces[piece]
    part = next(clip for clip in bucket.clips if clip.piece == piece)
    said = {"type": "status", "forever": True, "started": True, "context": "running", "bucket": bucket.key, "heard": [],
            "resting": False, "playing": {part.channel: {"id": part.id, "tier": part.tier}},
            "piece": {"id": piece, "title": meta["title"], "story": meta["story"], "track": meta["track"], "role": meta["role"],
                      "at": at, "of": 4.0}}
    if time is not None:
        said["time"] = time
    if cast is not None:
        said["piece"]["cast"] = cast
    said.update(more)
    return json.dumps(said)


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


async def sounds(conductor, track):
    """Waits until the server has a page's report that it sounds this song (or none, for None)."""
    def now():
        found = conductor._sounding()
        return (found["track"] if found else None) == track
    await until(now)


async def post(client, **body):
    response = await client.post("/api/verdict", json=body)
    return response.status, (await response.json() if response.status == 200 else await response.text())


async def test_a_verdict_is_for_the_song_that_is_sounding_and_is_written_with_what_the_game_was_doing(tmp_path):
    client, app, conductor = await running(tmp_path)
    log = tmp_path / "var" / "log" / "verdicts.jsonl"
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        song(bucket, "made-up-2", "Second Song")
        # No page is playing: there is nothing for a verdict to be about, and the answer says so.
        status, said = await post(client, verdict="good", **{"from": "page"})
        assert status == 409 and said == "No player page is playing, so there is no song to give a verdict on."
        assert not log.exists(), "the log is made on first use"
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")
        await until(lambda: conductor.target is not None and not conductor.target.silent)
        await socket.send_str(says(bucket, pieces[1]))
        await sounds(conductor, first)
        status, said = await post(client, verdict="good", **{"from": "page"})
        assert status == 200 and said == {"track": first, "title": "First Song", "style": "Knight Rock", "verdict": "good"}
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [first], "bad": []}
        music = await (await client.get("/api/music")).json()
        assert music["song"] == {"track": first, "title": "First Song", "style": "Knight Rock", "piece": 2, "pieces": 3, "verdict": "good"}
        assert [(each["verdict"], each["from"], each["title"]) for each in music["verdicts"]] == [("good", "page", "First Song")]
        # The line: the time, the song by its parts, the piece of it that was sounding, where it came from, and the game.
        line = lines(log)[0]
        assert abs((datetime.datetime.now().astimezone() - datetime.datetime.fromisoformat(line.pop("at"))).total_seconds()) < 30
        assert line == {"verdict": "good", "from": "page", "track": first, "style": "knight", "family": "made-up-1", "take": "1",
                        "title": "First Song", "piece": 2, "pieces": 3, "story": "theme", "zone": "Duskwood", "kinds": ["haunted"],
                        "moment": "wander"}
        # The phone calls it bad: the pages are told, and that is what stands; then it is taken back.
        status, said = await post(client, verdict="bad", **{"from": "phone"})
        assert status == 200 and said["verdict"] == "bad"
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [], "bad": [first]}
        assert (await (await client.get("/api/music")).json())["song"]["verdict"] == "bad"
        status, said = await post(client, verdict="clear", **{"from": "phone"})
        assert status == 200 and said == {"track": first, "title": "First Song", "style": "Knight Rock", "verdict": None}
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [], "bad": []}
        music = await (await client.get("/api/music")).json()
        assert music["song"]["verdict"] is None
        assert [each["verdict"] for each in music["verdicts"]] == ["clear", "bad", "good"], "the newest first"
        assert [(each["verdict"], each["from"]) for each in lines(log)] == [("good", "page"), ("bad", "phone"), ("clear", "phone")]
        assert any("The song First Song (%s) is called bad, from the phone." % first in note for note in conductor.notes)
        # What cannot be read as a verdict is refused with a sentence, and nothing is written for it.
        for body in ({"verdict": "fine", "from": "page"}, {"verdict": "good", "from": "game"}, {"verdict": "good"},
                     {"verdict": "good", "from": "page", "track": ""}, {"verdict": "good", "from": "page", "track": 7}):
            answer = await client.post("/api/verdict", json=body)
            assert answer.status == 400 and len(await answer.text()) > 20, body
        for raw in ("not json", "[1]"):
            assert (await client.post("/api/verdict", data=raw)).status == 400
        assert len(lines(log)) == 3
        # The music silent, or between two songs: a page is playing, and no song is sounding.
        await socket.send_str(says(bucket, pieces[1], resting=True))
        await sounds(conductor, None)
        status, said = await post(client, verdict="bad", **{"from": "page"})
        assert status == 409 and said == "No song is sounding at this moment: the music is silent or between two songs."
        assert (await (await client.get("/api/music")).json())["song"] is None
        await socket.close()
    finally:
        await client.close()


async def test_undo_names_the_song_its_verdict_was_on(tmp_path):
    client, app, conductor = await running(tmp_path)
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        second, others = song(bucket, "made-up-2", "Second Song")
        third, _ = song(bucket, "made-up-3", "Third Song")
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")
        await socket.send_str(says(bucket, pieces[0]))
        await sounds(conductor, first)
        assert (await post(client, verdict="bad", **{"from": "page"}))[0] == 200
        # The page has left it for another by the time Undo is pressed: the verdict taken back is the first song's.
        await socket.send_str(says(bucket, others[0]))
        await sounds(conductor, second)
        status, said = await post(client, verdict="clear", track=first, **{"from": "page"})
        assert status == 200 and said == {"track": first, "title": "First Song", "style": "Knight Rock", "verdict": None}
        assert conductor.verdicts.of(first) is None and conductor.verdicts.of(second) is None
        # A song of the bucket that is not sounding can be named too; its line has no piece, nor what the game was doing.
        status, said = await post(client, verdict="good", track=third, **{"from": "phone"})
        assert status == 200 and said["title"] == "Third Song" and conductor.verdicts.of(third) == "good"
        line = lines(tmp_path / "var" / "log" / "verdicts.jsonl")[-1]
        assert (line["track"], line["piece"], line["pieces"], line["story"]) == (third, None, 3, None)
        assert (line["zone"], line["kinds"], line["moment"]) == (None, [], None)
        # ...and the one sounding, by its name, has its piece.
        assert (await post(client, verdict="good", track=second, **{"from": "page"}))[0] == 200
        assert lines(tmp_path / "var" / "log" / "verdicts.jsonl")[-1]["piece"] == 1
        # A track neither staged nor in a bucket in play is not found, and nothing is written for it...
        before = len(lines(tmp_path / "var" / "log" / "verdicts.jsonl"))
        status, said = await post(client, verdict="bad", track="knight/nowhere/1", **{"from": "page"})
        assert status == 404 and said == "No take knight/nowhere/1 is staged, and the bucket that is playing (knight/all) does not have it."
        assert (await post(client, verdict="clear", track="knight/nowhere/1", **{"from": "page"}))[0] == 404
        assert len(lines(tmp_path / "var" / "log" / "verdicts.jsonl")) == before
        # ...but a verdict that stands can be taken back though its song has left the bucket since.
        conductor.verdicts.record({"at": verdicts.now(), "verdict": "bad", "from": "page", "track": "knight/gone/2", "title": "Gone"})
        status, said = await post(client, verdict="clear", track="knight/gone/2", **{"from": "page"})
        assert status == 200 and said == {"track": "knight/gone/2", "title": "Gone", "style": "Knight Rock", "verdict": None}
        await socket.close()
    finally:
        await client.close()


def stage(var, track, **meta):
    """A take staged in the studio as far as a verdict needs it: its folder and its track.json, no recordings."""
    style, family, take = track.split("/")
    folder = var / "studio" / style / family / take
    folder.mkdir(parents=True)
    said = {"style": style, "family": family, "take": int(take), "title": "Untitled", "tempo": 120.0, "beats": 4.0,
            "sections": [{"story": "open", "bars": 8}, {"story": "theme", "bars": 16}, {"story": "close", "bars": 8}], **meta}
    (folder / "track.json").write_text(json.dumps(said), encoding="utf-8")
    return folder


async def test_a_take_staged_and_not_in_the_player_is_judged_by_its_track(tmp_path):
    """(2026-12-04: every song was rested that morning, to come back when the listener has heard it and called it good. A
    take the player does not have is judged on a page of takes to hear, by its track.)"""
    var = tmp_path / "var"
    resting = "knight/resting-family-1/2"
    stage(var, resting, title="Resting Song")
    client, app, conductor = await running(tmp_path)
    log = var / "log" / "verdicts.jsonl"
    try:
        socket = await client.ws_connect("/ws/player")
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [], "bad": []}
        # No page is playing and no bucket has the take: it is found where it is staged, and nothing of the game is said.
        status, said = await post(client, verdict="good", track=resting, **{"from": "listen"})
        assert status == 200 and said == {"track": resting, "title": "Resting Song", "style": "Knight Rock", "verdict": "good"}
        line = lines(log)[0]
        line.pop("at")
        assert line == {"verdict": "good", "from": "listen", "track": resting, "style": "knight", "family": "resting-family-1",
                        "take": "2", "title": "Resting Song", "piece": None, "pieces": 3, "story": None, "zone": None, "kinds": [],
                        "moment": None}
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [resting], "bad": []}
        assert await (await client.get("/api/verdicts")).json() == {"good": [resting], "bad": []}
        assert any("The song Resting Song (%s) is called good, from the page of takes to hear." % resting in note for note in conductor.notes)
        # Called bad, the pages are told: should it come into the player, it is not played while that stands.
        assert (await post(client, verdict="bad", track=resting, **{"from": "listen"}))[1]["verdict"] == "bad"
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [], "bad": [resting]}
        assert await (await client.get("/api/verdicts")).json() == {"good": [], "bad": [resting]}
        status, said = await post(client, verdict="clear", track=resting, **{"from": "listen"})
        assert status == 200 and said["verdict"] is None and conductor.verdicts.of(resting) is None
        assert len(lines(log)) == 3
        # Only a take's own folder is looked in: a name that would lead elsewhere finds nothing, though a file is there.
        (var / "studio" / "knight" / "track.json").write_text(json.dumps({"title": "Not a take"}), encoding="utf-8")
        (var / "studio" / "knight" / "resting-family-1" / "3").mkdir()                   # a take's folder, nothing staged in it
        for name in ("knight/resting-family-1/..", "knight/resting-family-1/../2", "../knight/resting-family-1/2", "knight/resting-family-1",
                     "/knight/resting-family-1/2", "knight/resting-family-1/3", "knight/resting-family-1/2/", "house/resting-family-1/2"):
            status, said = await post(client, verdict="bad", track=name, **{"from": "listen"})
            assert status == 404 and said.startswith("No take %s is staged" % name), (name, status, said)
        # A track.json that cannot be read is said with its path, and nothing is recorded.
        broken = stage(var, "knight/broken-family-1/1")
        (broken / "track.json").write_text('{"title": "Bro', encoding="utf-8")
        status, said = await post(client, verdict="bad", track="knight/broken-family-1/1", **{"from": "listen"})
        assert status == 500 and said.startswith("No verdict was recorded for knight/broken-family-1/1: %s cannot be read: " % (broken / "track.json"))
        assert said in conductor.notes and conductor.verdicts.of("knight/broken-family-1/1") is None and len(lines(log)) == 3
        # A source a verdict may not say it is from is refused.
        status, said = await post(client, verdict="good", track=resting, **{"from": "elsewhere"})
        assert status == 400 and "page, phone, listen" in said
        await socket.close()
    finally:
        await client.close()
    # Read again at start, it stands as it was left.
    assert verdicts.Verdicts(log).of(resting) is None and [each["verdict"] for each in lines(log)] == ["good", "bad", "clear"]


async def test_the_log_is_read_again_at_start_and_bad_outlasts_a_restart_and_a_bucket_built_again(tmp_path):
    log = tmp_path / "var" / "log" / "verdicts.jsonl"
    client, app, conductor = await running(tmp_path)
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        tracks, firsts = [], []
        for number, title in enumerate(("First Song", "Second Song", "Third Song"), 1):
            track, pieces = song(bucket, "made-up-%d" % number, title)
            tracks.append(track)
            firsts.append(pieces[0])
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        before = set((await next_of(socket, "bucket"))["bucket"]["pieces"])
        for piece, track, verdict in zip(firsts, tracks, ("bad", "good", "bad")):
            await socket.send_str(says(bucket, piece))
            await sounds(conductor, track)
            assert (await post(client, verdict=verdict, **{"from": "page"}))[0] == 200
        assert (await post(client, verdict="clear", **{"from": "page"}))[0] == 200       # the third's is taken back
        await socket.close()
    finally:
        await client.close()
    assert [each["verdict"] for each in lines(log)] == ["bad", "good", "bad", "clear"]
    # The bucket is built again: the same songs, their pieces under other ids.
    shutil.rmtree(tmp_path / "var" / "buckets")
    again = forever.Buckets(tmp_path / "var" / "buckets").get("Duskwood", "knight")
    for number, title in enumerate(("First Song", "Second Song", "Third Song"), 1):
        song(again, "made-up-%d" % number, title)
    assert not before & set(again.pieces), "the bucket built again was meant to have other ids"
    # A line cut short as the machine went down: said, and the others keep their say.
    log.write_text(log.read_text(encoding="utf-8") + '{"at": "2026-12-04T21:00:00", "verdict": "ba', encoding="utf-8")
    client, app, conductor = await running(tmp_path)
    try:
        assert (conductor.verdicts.of(tracks[0]), conductor.verdicts.of(tracks[1]), conductor.verdicts.of(tracks[2])) == ("bad", "good", None)
        assert len(conductor.verdicts.unread) == 1 and "Line 5 of %s cannot be read as a verdict" % log in conductor.notes[0]
        # A page that connects is told what stands before it is given the music, by the tracks, which the build kept.
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        kinds = []
        while "bucket" not in kinds:
            message = json.loads(await asyncio.wait_for(socket.receive_str(), 3.0))
            kinds.append(message["type"])
            if message["type"] == "verdicts":
                assert message == {"type": "verdicts", "good": [tracks[1]], "bad": [tracks[0]]}
            if message["type"] == "bucket":
                described = message["bucket"]
        assert kinds.index("verdicts") < kinds.index("bucket")
        assert {meta["track"] for meta in described["pieces"].values()} == set(tracks), "nothing is taken out of the bucket: a verdict can be taken back"
        assert [(each["verdict"], each["track"]) for each in (await (await client.get("/api/music")).json())["verdicts"][:2]] == [
            ("clear", tracks[2]), ("bad", tracks[2])]
        # The next verdict begins a line of its own after the one cut short, and can be read.
        piece = next(piece for piece, meta in again.pieces.items() if meta["track"] == tracks[2] and meta["place"] == 0)
        await socket.send_str(says(conductor.bucket, piece))
        await sounds(conductor, tracks[2])
        assert (await post(client, verdict="bad", **{"from": "phone"}))[0] == 200
        await socket.close()
    finally:
        await client.close()
    kept = verdicts.Verdicts(log)
    assert kept.tracks("bad") == [tracks[0], tracks[2]] and kept.tracks("good") == [tracks[1]] and len(kept.unread) == 1


async def test_love_and_ban_from_the_game_are_a_verdict_on_the_whole_take(tmp_path):
    client, app, conductor = await running(tmp_path)
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        song(bucket, "made-up-2", "Second Song")
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")
        # With no song sounding the command does what it did, and says that no verdict was recorded.
        app["hub"].publish(game.CommandReceived(name="love", count=1))
        await until(lambda: any("No verdict was recorded for the game's command" in note for note in conductor.notes))
        await socket.send_str(says(bucket, pieces[1]))
        await sounds(conductor, first)
        app["hub"].publish(game.CommandReceived(name="love", count=2))
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [first], "bad": []}
        await until(lambda: bucket.pieces[pieces[1]]["loved"])                           # what love did before, it does
        app["hub"].publish(game.CommandReceived(name="ban", count=3))
        assert await next_of(socket, "verdicts") == {"type": "verdicts", "good": [], "bad": [first]}
        gone = await next_of(socket, "retired")                                         # ...and ban: the one section
        assert sorted(gone["ids"]) == sorted(clip.id for clip in bucket.clips if clip.piece == pieces[1])
        assert [meta["banned"] for meta in (bucket.pieces[piece] for piece in pieces)] == [False, True, False]
        assert conductor.verdicts.of(first) == "bad", "the verdict is on the whole take"
        said = lines(tmp_path / "var" / "log" / "verdicts.jsonl")
        assert [(each["verdict"], each["from"], each["track"], each["piece"]) for each in said] == [
            ("good", "game", first, 2), ("bad", "game", first, 2)]
        await socket.close()
    finally:
        await client.close()


async def test_a_line_is_written_when_a_song_has_stopped_sounding_with_why(tmp_path):
    clock = Clock()
    client, app, conductor = await running(tmp_path, clock=clock)
    heard = tmp_path / "var" / "log" / ("hearings-%s.jsonl" % datetime.date.today().strftime("%Y-%m"))
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        second, others = song(bucket, "made-up-2", "Second Song")
        third, more = song(bucket, "made-up-3", "Third Song")
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")
        cast = {"lead": first, "drums": first}
        # The first song is heard through its three pieces to the last seconds of its last, and the second begins.
        for piece, at, time in ((pieces[0], 0.5, 100.5), (pieces[0], 3.5, 103.5), (pieces[1], 2.0, 106.0), (pieces[2], 1.0, 109.0),
                                (pieces[2], 3.5, 111.5)):
            await socket.send_str(says(bucket, piece, at=at, time=time, cast=cast))
        assert not heard.exists(), "nothing is written while it sounds"
        await socket.send_str(says(bucket, others[0], at=0.5, time=112.5))
        await until(lambda: len(lines(heard)) == 1)
        line = lines(heard)[0]
        began, ended = (datetime.datetime.fromisoformat(line.pop(name)) for name in ("began", "ended"))
        assert began <= ended and abs((datetime.datetime.now().astimezone() - ended).total_seconds()) < 30
        assert line == {"track": first, "style": "knight", "family": "made-up-1", "take": "1", "title": "First Song", "seconds": 11.0,
                        "from_piece": 1, "piece": 3, "pieces": 3, "why": "ended by itself",
                        "cast": {"lead": [first], "drums": [first]}, "page": "127.0.0.1"}
        # The second is called bad in its first piece: left there, and the line says why.
        assert (await post(client, verdict="bad", **{"from": "phone"}))[0] == 200
        await socket.send_str(says(bucket, more[1], at=0.5, time=114.0))
        await until(lambda: len(lines(heard)) == 2)
        line = lines(heard)[1]
        assert (line["track"], line["seconds"], line["from_piece"], line["piece"], line["pieces"], line["why"], line["cast"]) == (
            second, 0.0, 1, 1, 3, "a verdict", None)
        # The third, begun at its second piece, is skipped from the game.
        await socket.send_str(says(bucket, more[1], at=2.5, time=116.0))
        app["hub"].publish(game.CommandReceived(name="skip", count=1))
        await next_of(socket, "skip")
        await socket.send_str(says(bucket, pieces[0], at=0.5, time=117.0))
        await until(lambda: len(lines(heard)) == 3)
        line = lines(heard)[2]
        assert (line["track"], line["seconds"], line["from_piece"], line["piece"], line["why"]) == (third, 2.0, 2, 2, "skipped")
        # The page's own "Play something else" is told to the server, and is a skip too.
        await socket.send_str(json.dumps({"type": "skipped"}))
        await socket.send_str(says(bucket, more[0], at=0.5, time=118.0))
        await until(lambda: len(lines(heard)) == 4)
        assert (lines(heard)[3]["track"], lines(heard)[3]["why"]) == (first, "skipped")
        # The game goes into another zone, and the song gives way a while after: the place changed.
        await socket.send_str(says(bucket, more[0], at=1.5, time=119.0))
        publish(app, zone_name="Westfall")
        await until(lambda: conductor.zone_here(app["hub"].state) == "Westfall")
        clock.now += 20.0
        await socket.send_str(says(bucket, more[0], at=2.5, time=139.0))
        await socket.send_str(says(bucket, others[0], at=0.5, time=140.0))
        await until(lambda: len(lines(heard)) == 5)
        assert (lines(heard)[4]["track"], lines(heard)[4]["seconds"], lines(heard)[4]["why"]) == (third, 21.0, "the place or the moment changed")
        # The music falls silent in the middle of a song.
        await socket.send_str(says(bucket, others[0], at=1.5, time=141.0, resting=True))
        await until(lambda: len(lines(heard)) == 6)
        assert (lines(heard)[5]["track"], lines(heard)[5]["why"]) == (second, "a silence")
        # The page goes away while a song sounds.
        await socket.send_str(says(bucket, pieces[1], at=0.5, time=150.0))
        await sounds(conductor, first)
        await socket.close()
        await until(lambda: len(lines(heard)) == 7)
        assert (lines(heard)[6]["track"], lines(heard)[6]["from_piece"], lines(heard)[6]["why"]) == (first, 2, "the page went away")
        assert (await (await client.get("/api/music")).json())["hearings"] == {"written": 7, "failed": 0, "stopped": None}
    finally:
        await client.close()


async def test_a_song_sounding_when_the_server_stops_has_its_line(tmp_path):
    client, app, conductor = await running(tmp_path)
    heard = tmp_path / "var" / "log" / ("hearings-%s.jsonl" % datetime.date.today().strftime("%Y-%m"))
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")
        await socket.send_str(says(bucket, pieces[0], time=5.0))
        await socket.send_str(says(bucket, pieces[1], time=9.0))
        await until(lambda: (conductor._sounding() or {}).get("piece") == 2)
        await app.shutdown()                         # the server is stopping: it closes the pages' connections itself
        await until(lambda: len(lines(heard)) == 1)
        line = lines(heard)[0]
        assert (line["track"], line["seconds"], line["piece"], line["pieces"], line["why"]) == (first, 4.0, 2, 3, "the server stopped")
    finally:
        await client.close()


def test_why_a_song_stopped_is_only_said_where_it_is_known(tmp_path):
    clock = Clock()
    hearings = verdicts.Hearings(tmp_path / "log", clock=clock)
    heard = tmp_path / "log" / ("hearings-%s.jsonl" % datetime.date.today().strftime("%Y-%m"))

    def one(track, **more):
        return dict({"track": track, "title": track, "bucket": "knight/all", "piece": 1, "last": False, "left": 30.0, "cast": None,
                     "time": None}, **more)

    # Nothing known: the line says null, not a guess. Without the page's own clock the server's counts, a long gap short.
    hearings.follow(1, one("knight/a/1"), bucket="knight/all", pieces=lambda: 9)
    clock.now += 2.0
    hearings.follow(1, one("knight/a/1", piece=2), bucket="knight/all")
    clock.now += 60.0
    hearings.follow(1, one("knight/a/1", piece=4), bucket="knight/all")
    hearings.follow(1, one("knight/b/1"), bucket="knight/all")
    # A skip long before is not why a song stopped later.
    hearings.flag("skipped")
    clock.now += verdicts.FLAG_S + 1.0
    hearings.follow(1, one("knight/c/1"), bucket="knight/all")
    # Another style's bucket.
    hearings.follow(1, one("house/d/1", bucket="house/all"), bucket="house/all")
    # A song in its last piece but far from its end did not end by itself; the place changed long ago is not why either.
    hearings.follow(1, one("house/d/1", bucket="house/all", last=True, left=30.0), bucket="house/all", game=("Westfall", "wander"))
    clock.now += verdicts.MOVED_S + 1.0
    hearings.follow(1, None, bucket="house/all")
    # A page that does not say which piece is the last: the last of as many as the song has.
    hearings.follow(2, one("knight/e/1", piece=3, last=None, left=2.0), bucket="knight/all", pieces=lambda: 3)
    hearings.follow(2, None, bucket="knight/all")
    hearings.gone(2)                                                               # (nothing sounding there: nothing written)
    said = lines(heard)
    assert [(each["track"], each["why"]) for each in said] == [
        ("knight/a/1", None), ("knight/b/1", None), ("knight/c/1", "the style changed"), ("house/d/1", None), ("knight/e/1", "ended by itself")]
    assert (said[0]["seconds"], said[0]["from_piece"], said[0]["piece"], said[0]["pieces"]) == (2.0 + verdicts.GAP_S, 1, 4, 9)
    assert hearings.counts() == {"written": 5, "failed": 0, "stopped": None}


async def test_a_log_that_cannot_be_written_is_said_and_counted_and_the_music_goes_on(tmp_path):
    (tmp_path / "var").mkdir()
    (tmp_path / "var" / "log").write_text("a file where the folder of logs should be", encoding="utf-8")
    client, app, conductor = await running(tmp_path)
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        second, others = song(bucket, "made-up-2", "Second Song")
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")
        await socket.send_str(says(bucket, pieces[0]))
        await sounds(conductor, first)
        # A verdict that cannot be written does not stand, and whoever sent it is told why.
        status, said = await post(client, verdict="bad", **{"from": "page"})
        assert status == 500 and said.startswith("The verdict could not be written to %s: " % (tmp_path / "var" / "log" / "verdicts.jsonl"))
        assert conductor.verdicts.of(first) is None and said in conductor.notes
        # ...and from the game it is said, and the conductor's loop goes on.
        app["hub"].publish(game.CommandReceived(name="ban", count=1))
        await next_of(socket, "retired")
        assert any(note.startswith("The verdict from the game (bad) could not be written") for note in conductor.notes)
        assert conductor.verdicts.of(first) is None and not conductor._task.done()
        # A hearing that cannot be written: said with its error and the line itself, counted, and the page still heard.
        await socket.send_str(says(bucket, others[0]))
        await sounds(conductor, second)
        assert conductor.hearings.counts() == {"written": 0, "failed": 1, "stopped": None}
        note = next(note for note in conductor.notes if note.startswith("A hearing could not be written to "))
        assert "Error" in note and '"track": "%s"' % first in note and "1 not written" in note
        await socket.send_str(says(bucket, pieces[0]))
        await sounds(conductor, first)
        assert (await (await client.get("/api/music")).json())["hearings"]["failed"] == 2
        await socket.close()
    finally:
        await client.close()


async def test_a_fault_in_the_record_of_hearings_ends_the_record_and_not_the_pages_connection(tmp_path, monkeypatch):
    client, app, conductor = await running(tmp_path)
    try:
        bucket = conductor.buckets.get("Duskwood", "knight")
        first, pieces = song(bucket, "made-up-1", "First Song")
        socket = await client.ws_connect("/ws/player")
        publish(app, zone_name="Duskwood")
        await next_of(socket, "bucket")

        def faulty(*args, **kwargs):
            raise RuntimeError("a fault of its own")

        monkeypatch.setattr(conductor.hearings, "follow", faulty)
        for at in (0.5, 1.5, 2.5):
            await socket.send_str(says(bucket, pieces[0], at=at))
        await until(lambda: any(status["piece"]["at"] == 2.5 for status in conductor.statuses.values()))
        said = [note for note in conductor.notes if "The record of hearings stopped with an error" in note]
        assert len(said) == 1 and "a fault of its own" in said[0], "said once, with the error"
        assert conductor.hearings.counts()["stopped"] == "RuntimeError('a fault of its own')"
        # The page is still connected and still told things: a verdict on what it sounds goes through.
        assert (await post(client, verdict="good", **{"from": "page"}))[0] == 200
        assert (await next_of(socket, "verdicts"))["good"] == [first]
        await socket.close()
    finally:
        await client.close()


async def test_the_phone_page_is_served_and_never_from_a_cache(tmp_path):
    client, app, conductor = await running(tmp_path)
    try:
        page = await client.get("/now")
        text = await page.text()
        assert page.status == 200 and page.headers["Content-Type"].startswith("text/html") and page.headers["Cache-Control"] == "no-cache"
        assert all(part in text for part in ('id="good"', 'id="bad"', 'id="undo"', '"/api/verdict"', '"/api/music"', 'from: "phone"'))
        assert "<script src" not in text and "<link" not in text, "one file, with nothing else to load"
    finally:
        await client.close()
