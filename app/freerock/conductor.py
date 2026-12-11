"""The music side of the server.

The conductor listens to the game's state on the hub, asks the director what should be heard,
and tells every connected player page: the bucket to play from (a style has one, its song, which
goes wherever the player goes), how the five channels are mixed, and what kind of place the
player is in. It also hands the player the parts of pieces it asks for, takes the listener's
verdict on the song that is sounding, and keeps the record of what was heard (verdicts.py).

Add it to the server with `attach(app)`. It adds the player page, the phone's page for a verdict
(/now), the route the parts are fetched from and the player's WebSocket, and starts its own loop
when the server starts.
"""
from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import json
import logging
import time
from pathlib import Path
from typing import Any, Callable

from aiohttp import WSMsgType, web

from . import atlas, catalog, composer, forever, verdicts
from . import state as game
from .director import Director, Target
from .server import close_sockets
from .settings import Settings

log = logging.getLogger("freerock.conductor")

PLAYER_DIR = Path(__file__).resolve().parent / "web" / "player"
PLAYER_FILES = {"player.html": "text/html", "player.js": "application/javascript",
                "forever.js": "application/javascript", "player.css": "text/css"}
# The page for a phone lying beside the controller (/now): what is sounding, Good and Bad, and the last verdicts. It is
# one file and no part of the player page, so a change to it does not tell an open player page that it is out of date.
PHONE_PAGE = PLAYER_DIR / "phone.html"
# Where a verdict sent to /api/verdict may say it is from: the player page, the phone's, and a page of takes to hear (one
# under /listen, on takes the player may not have); the game's are "game". As the music's notes say them:
VERDICT_FROM = ("page", "phone", "listen")
SAID_FROM = {"page": "player page", "phone": "phone", "listen": "page of takes to hear", "game": "game"}
STEP_S = 0.25          # how often the director is asked again while nothing changes
TICK_S = 1.0           # how often the players are nudged, so their queue never depends on a timer
RESTART_GRACE_S = 30.0   # after a start, how long a page that was playing is left to play while the game's sensor finds its way back


def page_version() -> str:
    """Changes whenever a file of the player page changes."""
    return str(max(int((PLAYER_DIR / name).stat().st_mtime) for name in PLAYER_FILES))


class NoSong(LookupError):
    """There is no song for a verdict to be about. `named` says that one was asked for by its track and not found."""

    def __init__(self, said: str, named: bool = False):
        super().__init__(said)
        self.named = named


class Conductor:
    def __init__(self, hub: game.Hub, director: Director | None = None, clock=time.monotonic,
                 settings: Settings | None = None):
        self.hub = hub
        self.director = director or Director()
        self.clock = clock
        self.settings = settings or Settings()
        self._began = clock()
        self._zone_of_map: dict[int, str] = {}           # the zone each of the game's maps belongs to
        self._zone_before_flight: str | None = None      # the zone the player was last in on foot (see zone_here)
        self.players: set[web.WebSocketResponse] = set()
        self.target: Target | None = None
        self.statuses: dict[int, dict[str, Any]] = {}   # what each player page last reported
        self.notes: list[str] = []       # things worth saying in the music's status (/api/music)
        self._task: asyncio.Task | None = None
        self._told: tuple | None = None      # what the players were last told
        self.buckets = forever.Buckets(self.settings.var_dir / "buckets")
        self.bucket: forever.Bucket | None = None    # the bucket the players are playing from
        self.mix: dict[str, dict[str, Any]] | None = None    # which channels are up and how hard
        self._sent_bucket: str | None = None
        # The moments of silence between songs: the player is told about how much music there is
        # between two and about how long one lasts.
        self._silences = {"every_s": self.settings.rest_every_minutes * 60.0, "for_s": self.settings.rest_seconds}
        # The listener's verdict on each song and the record of what was heard, beside the server's other logs (2026-12-04,
        # after "the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement":
        # no verdict on any one song had ever been recorded; see verdicts.py).
        self.verdicts = verdicts.Verdicts(self.settings.var_dir / "log" / "verdicts.jsonl")
        self.notes.extend(self.verdicts.unread)
        self.hearings = verdicts.Hearings(self.settings.var_dir / "log", clock=clock, note=self.notes.append)
        self._held: tuple[tuple, tuple[int, int]] | None = None      # how many pieces and parts the bucket has in play (see _forever_status)

    # --- where the player is --------------------------------------------------------------------

    def place_name(self, state: game.GameState) -> str | None:
        """The name music is filed under for where the player is: the dungeon inside one, the
        zone otherwise. None while the name has not arrived from the game yet.

        Inside some buildings the game gives the building's name as the zone's (the Scarlet
        Raven Tavern in Duskwood) while the map stays the zone's. The zone is then the one that
        map was last known to be, and the building is a named place inside it."""
        if state.in_instance:
            return state.instance_name
        name = state.zone_name
        if name and state.map_id:
            if atlas.is_known(name) or state.map_id not in self._zone_of_map:
                self._zone_of_map[state.map_id] = name
            else:
                return self._zone_of_map[state.map_id]
        return name

    def spot_name(self, state: game.GameState) -> str | None:
        """The named place inside the zone the player is in: the subzone, or a building whose
        name the game gave as the zone's."""
        if state.subzone_name:
            return state.subzone_name
        if not state.in_instance and state.zone_name and state.zone_name != self.place_name(state):
            return state.zone_name
        return None

    def kinds_here(self, state: game.GameState | None) -> tuple[list[str], bool]:
        """The kinds of place the player is in (haunted woods, farmland, a desert: kinds.KINDS)
        and whether it is a light one. Nothing while the game has not said where the player is."""
        if state is None:
            return [], False
        return atlas.kinds_for(self.place_name(state), self.spot_name(state))

    def zone_here(self, state: game.GameState | None) -> str | None:
        """The zone or dungeon the player is in, for the player's choice of when a song changes; while on a flight
        path, the one the flight left from. None while the game has not said."""
        if state is None:
            return None
        if state.on_taxi and self._zone_before_flight is not None:
            return self._zone_before_flight
        zone = self.place_name(state) or None
        if not state.on_taxi:
            self._zone_before_flight = zone
        return zone

    def setting_here(self, state: game.GameState | None) -> str:
        """What sort of ground the player is on (atlas.SETTINGS: woods, water, heights, fields...), or ""."""
        if state is None:
            return ""
        return atlas.setting_for(self.place_name(state), self.spot_name(state))

    def shade_here(self, state: game.GameState | None) -> float:
        """How dark or bright it is where the player is (-3 grim to 3 radiant), to the half
        step: the place itself, darker by night, in the rain and under a roof of rock."""
        if state is None:
            return 0.0
        shade = atlas.shade_for(self.place_name(state), self.spot_name(state))
        if state.daytime is False:
            shade -= 1.5                                  # night is darker than a cloud ("night should feel like night")
        if state.weather == "rain" and (state.weather_intensity or 0.0) > 0.0 and not state.indoors:
            shade -= 0.5 if (state.weather_intensity or 0.0) < 0.6 else 1.0
        if state.indoors and not state.resting and not state.in_instance:
            shade -= 1.0                                  # a cave, a mine, a crypt: not an inn
        return round(min(max(shade, -3.0), 3.0) * 2.0) / 2.0

    @property
    def genre(self) -> str:
        """The style in force: whose bucket is played."""
        return self.settings.genre

    # --- talking to the players ------------------------------------------------------------------

    async def _send(self, socket: web.WebSocketResponse, message: dict[str, Any]) -> None:
        try:
            await socket.send_str(json.dumps(message))
        except (ConnectionResetError, RuntimeError) as error:
            # The page went away between two messages. It is dropped here; its own handler logs
            # the disconnect.
            log.warning("a player page could not be reached and is dropped: %r", error)
            self.players.discard(socket)

    async def _broadcast(self, message: dict[str, Any]) -> None:
        for socket in list(self.players):
            await self._send(socket, message)

    def _target_message(self) -> dict[str, Any]:
        state = self.hub.state
        target = self.target.as_dict()
        # The mixing desk for the five decks: which channels are up, and how hard each plays.
        target["channels"] = self.mix or forever.mix(self.target)
        # The kind of place the player is in, and whether it is a light one: what written pieces
        # are chosen by.
        target["kinds"], target["light"] = self.kinds_here(state)
        # ...and how dark or bright it is there: among pieces for the same kind of place, the nearest in shade.
        target["shade"] = self.shade_here(state)
        # ...and what sort of ground it is (by a lake, in the woods, on the heights): among those, the piece written for it.
        target["setting"] = self.setting_here(state)
        # ...and which zone (or dungeon) it is: a song is changed for a new zone, never for a subzone ("but this should only
        # happen in like zone changes, not every subzone", 2026-11-17, played). On a flight path the zone the player
        # left stands until the landing: the zones passed over are not entered.
        target["zone"] = self.zone_here(state)
        return {"type": "target", "target": target, "link": self.hub.link.value,
                # The volume set in the game with /rock volume, 0 to 100; the page's own volume
                # control follows it whenever it changes.
                "game_volume": state.volume if state else None,
                "where": {"zone": self.place_name(state) if state and not state.in_instance else None,
                          "subzone": self.spot_name(state) if state else None,
                          "instance": state.instance_name if state else None}}

    async def step(self) -> None:
        """Looks at the game once and tells the players whatever has changed: which bucket to play
        from, what the game asks for, and how the five channels are mixed for it."""
        state = self.hub.state
        if state is None:
            # Nothing has been heard from the game since the program started. For the first half
            # minute that is a restart: the game's sensor needs some seconds to find the new
            # server, and a page that was playing goes on with what it has (on 2026-11-16 a
            # restart was forty seconds of silence in the middle of an evening). After that, a
            # page that is playing is told to be quiet, not left playing to itself.
            if self.clock() - self._began < RESTART_GRACE_S:
                return
            waiting = Target(silent=True, fade_s=2.0, why=("the game has not been seen yet",))
            if self.target != waiting:
                self.target = waiting
                await self._broadcast(self._target_message())
            return
        now = self.clock()
        if self.hub.link in (game.Link.LOST, game.Link.NEVER):
            target = Target(silent=True, fade_s=2.0, why=("the game cannot be seen",))
        else:
            target = self.director.update(state, now)
        # A style has one bucket, which goes wherever the player goes: the song does not start
        # again at a zone's border. Another style's bucket takes over as soon as it has anything
        # to play, since the style was asked for.
        here = self.buckets.home(self.genre, self.place_name(state))
        if here is not None and here is not self.bucket and here.live():
            self.bucket = here
            self.notes.append("Playing the %s song: %d written pieces in its bucket."
                              % (composer.GENRES[here.genre]["label"], len(here.live_pieces())))
        if self.bucket is not None and self._sent_bucket != self.bucket.key:
            self._sent_bucket = self.bucket.key
            await self._broadcast(self._bucket_message())
        mixed = forever.mix(target, self.mix)
        found, light = self.kinds_here(state)
        told = (target, state.volume, self._sent_bucket, json.dumps(mixed, sort_keys=True), tuple(found), light, self.shade_here(state),
                self.setting_here(state), self.zone_here(state))
        if told != self._told:
            self.target, self.mix, self._told = target, mixed, told
            await self._broadcast(self._target_message())

    # --- the forever song --------------------------------------------------------------------

    def _bucket_message(self) -> dict[str, Any]:
        told = self.bucket.describe()
        return {"type": "bucket", "bucket": {**told, "rest": self._silences,
                                             "style": composer.GENRES[self.bucket.genre]["label"]}}

    def _count_plays(self, report: dict[str, Any]) -> None:
        """Notes the parts a player says have come in since it last said."""
        heard, key = report.get("heard"), report.get("bucket")
        if not heard or not key:
            return
        try:
            bucket = self.buckets.by_key(key)
        except KeyError:
            # The page is playing from a bucket this server does not have. Nothing to count.
            log.warning("a player is playing from the bucket %s, which is not here", key)
            return
        bucket.played(heard)        # (outside the `try`: a KeyError from the counting itself is a fault, and is not read as a bucket that is not here)

    def _playing_parts(self) -> tuple[forever.Bucket, list[str]] | None:
        """The bucket and the parts a player is playing right now: what love and ban apply to."""
        for status in self.statuses.values():
            playing, key = status.get("playing"), status.get("bucket")
            if playing and key:
                try:
                    bucket = self.buckets.by_key(key)
                except KeyError:
                    log.warning("a player is playing from the bucket %s, which is not here", key)
                    continue
                return bucket, [entry["id"] for entry in playing.values()]
        return None

    # --- the listener's verdict, and what was heard ----------------------------------------------

    def _bucket_of(self, status: dict[str, Any]) -> forever.Bucket | None:
        """The bucket a page says it plays from; None where this server does not have it, which is said where its plays
        are counted (_count_plays) and not again here with every report."""
        key = status.get("bucket")
        if not isinstance(key, str) or not key:
            return None
        try:
            return self.buckets.by_key(key)
        except KeyError:
            return None

    def _sounding(self) -> dict[str, Any] | None:
        """The song a player page is sounding at this moment: what a verdict is about. With more than one page open it is
        the first that sounds one, as love and ban go by the first that plays."""
        for status in self.statuses.values():
            bucket = self._bucket_of(status)
            song = verdicts.sounding(status, bucket)
            if song is not None:
                if song["pieces"] is None:
                    song["pieces"] = verdicts.pieces_in(bucket, song["track"])
                return song
        return None

    async def _song_named(self, track: str, verdict: str) -> dict[str, Any]:
        """A song asked for by its track, not sounding (a verdict taken back names the song it was on; a page of takes to
        hear names each): a song of a bucket in play, or a take staged in the studio, the player's or one resting. A
        verdict that stands can be taken back whatever is staged now."""
        for bucket in [self.bucket] + [self._bucket_of(status) for status in self.statuses.values()]:
            first = next((meta for meta in bucket.pieces.values() if meta.get("track") == track), None) if bucket else None
            if first is not None:
                return {"track": track, "title": verdicts.song_title(first), "story": None, "piece": None,
                        "pieces": verdicts.pieces_in(bucket, track)}
        # (Read to one side: the studio is on a drive that may have to wake, and the music's loop should not wait for it.)
        meta = await asyncio.to_thread(verdicts.staged, self.settings.var_dir, track)
        if meta is not None:
            sections = meta.get("sections")
            return {"track": track, "title": str(meta.get("title") or ""), "story": None, "piece": None,
                    "pieces": len(sections) if isinstance(sections, list) else None}
        stands = self.verdicts.standing.get(track)
        if verdict == "clear" and stands is not None:
            return {"track": track, "title": stands.get("title") or "", "story": None, "piece": None, "pieces": None}
        raise NoSong("No take %s is staged, and the bucket that is playing (%s) does not have it."
                     % (track, self.bucket.key if self.bucket else "there is none"), named=True)

    def _game(self) -> dict[str, Any]:
        """What the game is doing, as far as the conductor knows: the zone, the kinds of place, and the kind of moment the
        director names (walking, a fight, a cave, the night)."""
        state = self.hub.state
        moment = self.target.place if self.target is not None and not self.target.silent else None
        if state is None:
            return {"zone": None, "kinds": [], "moment": moment}
        return {"zone": self.zone_here(state), "kinds": self.kinds_here(state)[0], "moment": moment}

    def _verdicts_message(self) -> dict[str, Any]:
        """The verdicts that stand, for the player pages: every take called bad and every take called good, by track. All of
        them each time, so that a page that was away has them whole. They go in a message of their own and not with the
        bucket: a bucket is megabytes and is sent when the style changes, a verdict is given in the middle of a song."""
        return {"type": "verdicts", "good": self.verdicts.tracks("good"), "bad": self.verdicts.tracks("bad")}

    async def judge(self, verdict: str, source: str, track: str | None = None) -> dict[str, Any]:
        """The listener's verdict on a whole song: "good", "bad", or "clear", which takes a verdict back. It is about the
        song a player page is sounding, or the one named by `track`: that one, or any take staged, sounding or not;
        `source` says where it was given ("page", "phone", "listen", "game"). It is written to the log (verdicts.py) and
        the pages are told what stands: a take called bad is left at once and not chosen again while that stands; one
        called good is recorded and shown, and the rotation is as it was. Returns the song and the verdict that now
        stands for it. Raises NoSong where there is no song for it to be about, verdicts.Unreadable for a staged take
        whose track.json cannot be read, and OSError where the verdict cannot be written (then nothing stands that the
        log does not say)."""
        sounding = self._sounding()
        if track:
            song = sounding if sounding is not None and sounding["track"] == track else await self._song_named(track, verdict)
        else:
            song = sounding
            if song is None:
                raise NoSong("No player page is playing, so there is no song to give a verdict on." if not self.heard()["playing"]
                             else "No song is sounding at this moment: the music is silent or between two songs.")
        name = song["track"]
        # (What the game was doing goes with a song heard in the player, not with one heard on a page of takes.)
        game = self._game() if song is sounding else {"zone": None, "kinds": [], "moment": None}
        self.verdicts.record({"at": verdicts.now(), "verdict": verdict, "from": source, "track": name, **verdicts.named(name),
                              "title": song["title"], "piece": song.get("piece"), "pieces": song.get("pieces"),
                              "story": song.get("story"), **game})
        if verdict == "bad":
            self._recorded(lambda: self.hearings.flag("a verdict", track=name))
        said = "has its verdict taken back" if verdict == "clear" else "is called %s" % verdict
        self.notes.append("The song %s (%s) %s, from the %s." % (song["title"] or name, name, said, SAID_FROM.get(source, source)))
        await self._broadcast(self._verdicts_message())
        return {"track": name, "title": song["title"], "style": self._style_label(name), "verdict": self.verdicts.of(name)}

    @staticmethod
    def _style_label(track: str) -> str:
        style = verdicts.named(track)["style"]
        return composer.GENRES[style]["label"] if style in composer.GENRES else style

    async def _judged_in_game(self, verdict: str) -> None:
        """/rock love and /rock ban are also a verdict on the whole take that is sounding (2026-12-04: love was read by
        nothing, and a ban marked one section of a song). What goes wrong is said and does not end the conductor's loop."""
        try:
            await self.judge(verdict, "game")
        except NoSong as nothing:
            self.notes.append("No verdict was recorded for the game's command: %s" % nothing)
        except OSError as error:
            note = "The verdict from the game (%s) could not be written to %s: %r" % (verdict, self.verdicts.path, error)
            log.error(note)
            self.notes.append(note)

    def _recorded(self, work: Callable[[], None]) -> None:
        """Does a step of the record of hearings. A fault in it must not take a page's connection with it, nor the
        conductor's loop: the music would stop following the game for the sake of a log. The record ends there for this
        run of the server, and says so once, with the error."""
        if self.hearings.stopped is not None:
            return
        try:
            work()
        except Exception as error:      # (whatever it is: it is logged with its trace and said in the music's status)
            self.hearings.stopped = repr(error)
            note = ("The record of hearings stopped with an error: %r. The music goes on; restart the server to record "
                    "hearings again." % (error,))
            log.error(note, exc_info=error)
            self.notes.append(note)

    def _hear(self, page: int, report: dict[str, Any], remote: str | None) -> None:
        """Follows the song a page says it is sounding, once a second with its status, for the record of hearings: a line
        is written when the song has stopped."""
        def follow() -> None:
            bucket = self._bucket_of(report)
            song = verdicts.sounding(report, bucket)
            state = self.hub.state
            moment = self.target.place if self.target is not None and not self.target.silent else None
            self.hearings.follow(page, song, bucket=report.get("bucket"), resting=bool(report.get("resting")),
                                 game=(self.zone_here(state), moment), remote=remote,
                                 pieces=lambda: verdicts.pieces_in(bucket, song["track"]))
        self._recorded(follow)

    async def _handle(self, event: object) -> None:
        if isinstance(event, game.CommandReceived):
            if event.name == "skip":
                self._recorded(lambda: self.hearings.flag("skipped"))
                await self._broadcast({"type": "skip"})
            elif event.name in ("love", "ban"):
                await self._judged_in_game("good" if event.name == "love" else "bad")
                # Love and ban are about the piece playing at this moment, whole, every part of it.
                # A banned one is not played again, and the decks playing it move on.
                found = self._playing_parts()
                if found:
                    bucket, ids = found
                    marked = bucket.mark(ids, loved=True) if event.name == "love" else bucket.mark(ids, banned=True)
                    if not marked:
                        return
                    what = "The piece %s is" % " and ".join(sorted({bucket.pieces[clip.piece]["title"] for clip in marked}))
                    if event.name == "love":
                        self.notes.append("%s marked as loved." % what)
                    else:
                        self.notes.append("%s banned." % what)
                        await self._broadcast({"type": "retired", "key": bucket.key,
                                               "ids": [clip.id for clip in marked]})
        elif isinstance(event, game.MomentReceived):
            # A level gained, a quest handed in, a boss beaten: the director brings the whole
            # band in for a few seconds, and the next step tells the players.
            if self.director.moment(event.name, self.clock()):
                self.notes.append("A moment in the game: %s." % event.name.replace("_", " "))
            if event.name == "died" and self.target is not None and self.target.place == "battleground":
                # One dies often in a battleground, and its music plays on through a death (far off, until the spirit
                # healer): run down like a record stopping, it would start again every time.
                return
            await self._broadcast({"type": "moment", "name": event.name})

    async def run(self) -> None:
        """Runs until cancelled: reacts to every event from the game, and looks again a few times
        a second so that rules that depend on time (a fight that lasts, a storm that stays) move."""
        subscription = self.hub.subscribe()
        last_tick = self.clock()
        try:
            while True:
                try:
                    event = await asyncio.wait_for(subscription.get(), timeout=STEP_S)
                except asyncio.TimeoutError:
                    event = None
                except game.Overrun as behind:
                    # The hub says how to recover: its current state is still right.
                    log.warning("the conductor fell behind: %s", behind)
                    event = None
                if event is not None:
                    await self._handle(event)
                await self.step()
                if self.clock() - last_tick >= TICK_S:
                    last_tick = self.clock()
                    await self._broadcast({"type": "tick"})
        finally:
            subscription.close()

    # --- the routes ------------------------------------------------------------------------------

    def heard(self) -> dict[str, int]:
        """How many player pages are open, and how many of them say they are making sound."""
        playing = sum(1 for status in self.statuses.values()
                      if status.get("started") and status.get("context") == "running")
        return {"connected": len(self.players), "playing": playing}

    async def player_socket(self, request: web.Request) -> web.WebSocketResponse:
        socket = web.WebSocketResponse(heartbeat=20)
        await socket.prepare(request)
        self.players.add(socket)
        link = request.app.get("link")
        if link is not None:
            link.note("A player page was opened from %s." % (request.remote or "an unknown address"), "player")
        try:
            # The page keeps the version it was loaded with; a different one after a reconnect
            # means the server was updated under it, and it says so.
            await self._send(socket, {"type": "hello", "version": page_version()})
            # What the game asks for goes first, so that the page knows where the player is and
            # what is happening there before it chooses the first music to play.
            if self.target is not None:
                await self._send(socket, self._target_message())
            # ...and the verdicts that stand, so that the first song it chooses is not one called bad.
            await self._send(socket, self._verdicts_message())
            if self.bucket is not None:
                await self._send(socket, self._bucket_message())
            async for message in socket:
                if message.type == WSMsgType.ERROR:
                    # (The socket's own failure: said, with what it was, and the page's handler ends as for any page that went away.)
                    log.warning("a player page's connection failed: %r", socket.exception())
                    break
                if message.type != WSMsgType.TEXT:
                    continue
                report = json.loads(message.data)
                if report.get("type") == "status":
                    self.statuses[id(socket)] = report
                    self._count_plays(report)
                    self._hear(id(socket), report, request.remote)
                elif report.get("type") == "skipped":
                    # The page's own "Play something else" was pressed: why the song it sounds is about to stop.
                    self._recorded(lambda: self.hearings.flag("skipped", page=id(socket)))
                elif report.get("type") == "problem":
                    note = "The player page reported a problem: %s" % report.get("message")
                    log.error(note)
                    self.notes.append(note)
                    if link is not None:
                        link.note(note, "problem")          # with its time, in the day's log
        finally:
            self.players.discard(socket)
            self.statuses.pop(id(socket), None)
            self._recorded(lambda: self.hearings.gone(id(socket)))
            if link is not None:
                link.note("The player page at %s was closed." % (request.remote or "an unknown address"), "player")
        return socket

    async def phrase(self, request: web.Request) -> web.Response:
        """One stretch of a part of a piece, and what the music went on to, as 16-bit stereo."""
        key = "%s/%s" % (request.match_info["genre"], request.match_info["zone"])
        try:
            # Read to one side: a stretch is decoded from its FLAC, which takes a moment the game
            # should not have to wait for.
            data = await asyncio.to_thread(self.buckets.by_key(key).samples, request.match_info["clip"])
        except KeyError as error:
            raise web.HTTPNotFound(text="Cannot give that part: %s" % error)
        # A part never changes once it is made, so the browser may keep it for good.
        return web.Response(body=data, content_type="application/octet-stream",
                            headers={"Cache-Control": "max-age=31536000, immutable"})

    async def page(self, request: web.Request) -> web.FileResponse:
        name = request.match_info.get("name", "player.html")
        if name not in PLAYER_FILES:
            raise web.HTTPNotFound()
        return web.FileResponse(PLAYER_DIR / name, headers={"Content-Type": PLAYER_FILES[name],
                                                            "Cache-Control": "no-cache"})

    async def phone(self, request: web.Request) -> web.FileResponse:
        """The page for a phone (/now), served as the player's files are: never from a browser's cache."""
        return web.FileResponse(PHONE_PAGE, headers={"Content-Type": "text/html", "Cache-Control": "no-cache"})

    async def verdict(self, request: web.Request) -> web.Response:
        """The listener's verdict, from a page: POST {"verdict": "good" | "bad" | "clear", "from": "page" | "phone" | "listen"}
        is about the song that is sounding; with "track" ("<style>/<family>/<take>") it is about that song, sounding or
        not: Undo names the song its verdict was on, and a page of takes to hear names a take the player may not have,
        any that is staged. Answers with the song and the verdict that now stands for it; 409 with a sentence where no
        song is sounding, 404 for a track that is neither staged nor in a bucket in play, 400 for a request that cannot be
        read, 500 where the verdict could not be written or the staged take could not be read."""
        try:
            asked = await request.json()
        except ValueError as error:
            raise web.HTTPBadRequest(text="The verdict could not be read: %s" % error)
        if not isinstance(asked, dict):
            raise web.HTTPBadRequest(text="A verdict is sent as an object: {\"verdict\": \"good\", \"from\": \"page\"}")
        word, source, track = asked.get("verdict"), asked.get("from"), asked.get("track")
        if word not in verdicts.VERDICTS:
            raise web.HTTPBadRequest(text="A verdict is one of %s, not %r" % (", ".join(verdicts.VERDICTS), word))
        if source not in VERDICT_FROM:
            raise web.HTTPBadRequest(text="A verdict says where it is from: one of %s, not %r" % (", ".join(VERDICT_FROM), source))
        if track is not None and (not isinstance(track, str) or not track):
            raise web.HTTPBadRequest(text="A song is named by its track, <style>/<family>/<take>, not %r" % (track,))
        try:
            return web.json_response(await self.judge(word, source, track))
        except NoSong as nothing:
            raise (web.HTTPNotFound if nothing.named else web.HTTPConflict)(text=str(nothing))
        except verdicts.Unreadable as error:
            note = "No verdict was recorded for %s: %s" % (track, error)
            log.error(note)
            self.notes.append(note)
            raise web.HTTPInternalServerError(text=note)
        except OSError as error:
            note = "The verdict could not be written to %s: %r" % (self.verdicts.path, error)
            log.error(note)
            self.notes.append(note)
            raise web.HTTPInternalServerError(text=note)

    async def standing(self, request: web.Request) -> web.Response:
        """The verdicts that stand, by track: GET /api/verdicts gives {"good": [...], "bad": [...]}, as the player pages
        are told them. For a page of takes to hear, to show each take's verdict beside it."""
        return web.json_response({name: value for name, value in self._verdicts_message().items() if name != "type"})

    async def pretend(self, request: web.Request) -> web.Response:
        """Says the game is in the state given, as if the strip had been read. For trying the
        music without the game; with the real game connected the two would talk over each other."""
        fields = await request.json()
        allowed = {field.name for field in dataclasses.fields(game.GameState)}
        unknown = sorted(set(fields) - allowed)
        if unknown:
            raise web.HTTPBadRequest(text="The game state has no %s" % ", ".join(unknown))
        if "position" in fields and fields["position"] is not None:
            fields["position"] = tuple(fields["position"])
        try:
            state = game.GameState(**fields)
        except TypeError as error:
            raise web.HTTPBadRequest(text="Cannot make a game state from that: %s" % error)
        if self.hub.link is not game.Link.LIVE:
            self.hub.publish(game.LinkChanged(link=game.Link.LIVE, previous=self.hub.link))
        previous = self.hub.state
        changed = frozenset(name for name in allowed
                            if previous is None or getattr(previous, name) != getattr(state, name))
        self.hub.publish(game.StateChanged(state=state, previous=previous, changed=changed))
        return web.json_response({"ok": True})

    def _styles(self) -> dict[str, Any]:
        return {"genre": self.genre,
                "genres": [{"key": key, "label": recipe["label"], "about": recipe["about"]}
                           for key, recipe in composer.GENRES.items()]}

    async def style(self, request: web.Request) -> web.Response:
        """Which style is in force and which there are; a POST changes it. The change is kept
        (var/settings.json) and takes effect at once: the new style's bucket is played as soon as it
        has anything in it."""
        if request.method == "POST":
            asked = await request.json()
            if "genre" in asked:
                try:
                    self.settings.change("genre", asked["genre"])
                except ValueError as error:
                    raise web.HTTPBadRequest(text=str(error))
                self.settings.save()
                self.notes.append("The style is now %s." % composer.GENRES[self.genre]["label"])
        return web.json_response(self._styles())

    async def zones(self, request: web.Request) -> web.Response:
        """The zones the pretend game offers: every one with a profile of its own, A to Z."""
        return web.json_response(atlas.names())

    async def status(self, request: web.Request) -> web.Response:
        # The song that is sounding, with the verdict that stands for it (null for none): what the phone page shows.
        song = self._sounding()
        if song is not None:
            song = {"track": song["track"], "title": song["title"], "style": self._style_label(song["track"]),
                    "piece": song["piece"], "pieces": song["pieces"], "verdict": self.verdicts.of(song["track"])}
        return web.json_response({
            "target": self.target.as_dict() if self.target else None,
            "players": list(self.statuses.values()), "players_connected": len(self.players),
            "genre": self.genre, "forever": self._forever_status(), "notes": self.notes[-20:],
            "song": song, "verdicts": self.verdicts.last(5), "hearings": self.hearings.counts()})

    def _forever_status(self) -> dict[str, Any]:
        """The forever song for the status page: the bucket in play, what it holds, the piece a
        player is in the middle of, and where the player is."""
        bucket = self.bucket
        # (2026-12-04: the phone page asks for the music's status every few seconds. Counting what is in play looks at every
        # part of the bucket, tens of thousands, and nothing of the game is read meanwhile: it is counted once for each state
        # of the bucket, which its version tells.)
        if bucket is not None and (self._held is None or self._held[0] != (bucket.key, bucket.version)):
            self._held = ((bucket.key, bucket.version), (len(bucket.live_pieces()), len(bucket.live())))
        pieces, parts = self._held[1] if bucket is not None else (0, 0)
        # The written piece a player is in the middle of, as that player's page last said.
        piece = next((status["piece"] for status in self.statuses.values() if status.get("piece")), None)
        found, light = self.kinds_here(self.hub.state)
        return {"bucket": bucket.key if bucket else None,
                # The written pieces in play, and the stretches of their parts the player fetches.
                "pieces": pieces,
                "parts": parts,
                "playing_piece": piece,
                "kinds": found, "light": light, "shade": self.shade_here(self.hub.state), "setting": self.setting_here(self.hub.state),
                "mix": self.mix}


def _ended(conductor: Conductor, task: asyncio.Task) -> None:
    """The conductor's loop is meant to run for as long as the server does. If it stops with an
    error the music would freeze without a word, so the error is logged and kept in the music's
    status (/api/music)."""
    if task.cancelled():
        return
    error = task.exception()
    if error is not None:
        note = "The conductor stopped with an error: %r. Restart the server." % (error,)
        log.error(note, exc_info=error)
        conductor.notes.append(note)


async def _start(app: web.Application) -> None:
    conductor: Conductor = app["conductor"]
    conductor._task = asyncio.create_task(conductor.run(), name="freerock-conductor")
    conductor._task.add_done_callback(lambda task: _ended(conductor, task))


async def _stop(app: web.Application) -> None:
    conductor: Conductor = app["conductor"]
    for socket in list(conductor.players):
        await socket.close()
    if conductor._task is not None and not conductor._task.done():
        conductor._task.cancel()
        # Being cancelled is how this loop is meant to end; any other error was already reported
        # by _ended when it happened.
        with contextlib.suppress(asyncio.CancelledError):
            await conductor._task


def attach(app: web.Application, director: Director | None = None, clock=time.monotonic,
           settings: Settings | None = None) -> Conductor:
    """Adds the music side to a server made by server.create_app()."""
    settings = settings or Settings()
    conductor = Conductor(app["hub"], director, clock, settings=settings)
    app["conductor"] = conductor
    if "link" in app:
        app["link"].music = conductor.heard   # so the game link can say when nothing can be heard
    app.router.add_get("/player", conductor.page)
    app.router.add_get("/player/{name}", conductor.page)
    app.router.add_get("/ws/player", conductor.player_socket)
    app.router.add_get("/phrase/{genre}/{zone}/{clip}", conductor.phrase)
    app.router.add_get("/api/music", conductor.status)
    app.router.add_get("/now", conductor.phone)
    app.router.add_post("/api/verdict", conductor.verdict)
    app.router.add_get("/api/verdicts", conductor.standing)
    app.router.add_get("/api/zones", conductor.zones)
    app.router.add_get("/api/style", conductor.style)
    app.router.add_post("/api/style", conductor.style)
    app.router.add_post("/api/pretend", conductor.pretend)
    # The catalog of every song (/listen/catalog, /api/catalog): before the listening files' route, which would answer for it.
    catalog.attach(app, Path(settings.var_dir))
    # Whole tracks to listen to without the game (tools/listen.py writes them, with a page for
    # each style): http://<this machine>:8765/listen/warcraft/index.html
    listen = Path(settings.var_dir) / "listen"
    listen.mkdir(parents=True, exist_ok=True)
    app.router.add_static("/listen", listen, show_index=True)
    app.on_startup.append(_start)

    async def _stopping(app: web.Application) -> None:
        conductor._recorded(lambda: conductor.hearings.flag("the server stopped"))      # (why the songs sounding now stop there)
        await close_sockets(conductor.players)       # the player pages are told at once, and find the next server

    app.on_shutdown.append(_stopping)
    app.on_cleanup.append(_stop)
    return conductor
