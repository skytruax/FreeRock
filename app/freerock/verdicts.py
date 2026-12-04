"""The listener's verdict on a song, and the record of what was heard.

(2026-12-04: "the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement". In
three weeks nothing had recorded the listener liking or disliking any one song: the game's /rock love and ban need typing
and the game is played with a controller, love was read by nothing, a ban marked one section of a song, no page took a
verdict, and the play book keeps a counter and a last time for each part: which song sounded when, for how long and
whether it was cut was written nowhere.)

A song is a take, named by its track, "<style>/<family>/<take>": a bucket built again gives its pieces other ids, the
track stays. A verdict may be on any take that is staged (var/studio/<style>/<family>/<take>/track.json), the player's or
one resting, and on one a bucket in play has. Two logs are kept beside the server's others, each one JSON object to a
line, made on first use:

  var/log/verdicts.jsonl          every verdict, in the order given. `verdict` is "good", "bad" or "clear" (which takes a
                                  verdict back); `from` is "page", "phone", "listen" (a page of takes to hear) or "game";
                                  with it the time (`at`), the song (`track`, `style`, `family`, `take`, `title`), the
                                  piece of it that was sounding (`piece` of `pieces`, counted from one, and its `story`
                                  word; `piece` and `story` null where the verdict was given by name) and what the game was
                                  doing while it sounded (`zone`, `kinds`, `moment`; null and [] for a song not sounding
                                  in the player). What stands for a take is what the lines say when read in order: the
                                  last one, and none after a "clear".
  var/log/hearings-YYYY-MM.jsonl  one line for each time a song stopped sounding on a player page: `track` and its parts,
                                  `title`, `began`, `ended`, the `seconds` it sounded, the piece it began at and the one
                                  it got to (`from_piece`, `piece` of `pieces`, counted from one), `why` it stopped
                                  (null where that is not known), the take each channel came from (`cast`, where the
                                  page says) and the page's address (`page`).

`why` is read from what the server knows, not said by the player: a skip or a verdict given in the seconds before; the
song's last piece all but over; the music gone quiet; another style; the zone or the kind of moment changed in the two
minutes before; the page gone.
"""
from __future__ import annotations

import collections
import datetime
import json
import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

log = logging.getLogger("freerock.verdicts")

VERDICTS = ("good", "bad", "clear")
RECENT = 50            # the last verdicts kept at hand, newest last (the phone page shows five)
END_S = 10.0           # a song whose last piece had no more than this left when it stopped sounding ended by itself: the player blends the next in under its last bar
FLAG_S = 15.0          # how long a skip or a verdict is taken for why a song stopped: the player leaves on the next bar line, once the next song is fetched
MOVED_S = 120.0        # ...and a change of zone or of the kind of moment: a song may give way where the piece that is playing ends
GAP_S = 5.0            # where a page does not say its own clock, no more than this is counted between two of its reports
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")      # a style's, a family's or a take's name, as the studio's folders are named


def now() -> str:
    """The time, as the server's other logs write it."""
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def named(track: str) -> dict[str, str]:
    """A song's style, family and take, read from its track: "<style>/<family>/<take>"."""
    style, _, rest = track.partition("/")
    family, _, take = rest.rpartition("/")
    return {"style": style, "family": family or rest, "take": take if family else ""}


def well_named(track: str) -> bool:
    """Whether a track is three plain names, <style>/<family>/<take>. Nothing else is looked for in the studio: a name
    with "..", or with more or fewer parts, would be a path to somewhere else."""
    parts = track.split("/")
    return len(parts) == 3 and all(NAME.fullmatch(part) for part in parts)


class Unreadable(Exception):
    """A staged take's track.json that is there and cannot be read."""


def staged(var: Path, track: str) -> dict[str, Any] | None:
    """What a staged take says of itself (var/studio/<style>/<family>/<take>/track.json), named by its track: a take in
    the player and one resting alike. None where no such take is staged. One whose track.json is there and cannot be
    read raises Unreadable, with its path and why.

    (2026-12-04: every song of every style was rested that morning, to come back only when the listener has heard it and
    called it good: a verdict is also for a take the player does not have, given on a page of takes to hear.)"""
    if not well_named(track):
        return None
    path = Path(var) / "studio" / track / "track.json"
    if not path.is_file():
        return None
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Unreadable("%s cannot be read: %r" % (path, error)) from error
    if not isinstance(meta, dict):
        raise Unreadable("%s does not say what a take is: %r" % (path, meta))
    return meta


def song_title(piece: dict[str, Any]) -> str:
    """A song's title, from one of its pieces: the studio calls a piece "<the song> (<its word in the story>)"."""
    title, ending = str(piece.get("title") or ""), " (%s)" % piece.get("story")
    return title[:-len(ending)] if piece.get("story") and title.endswith(ending) else title


def pieces_in(bucket: Any, track: str) -> int | None:
    """How many pieces a song has in a bucket; None where the bucket is not known or does not have the song. (Every piece
    of the bucket is looked at: for a song named, or one whose piece the bucket does not know. See `_length`.)"""
    if bucket is None:
        return None
    return sum(1 for meta in bucket.pieces.values() if meta.get("track") == track) or None


def _length(bucket: Any, meta: dict[str, Any]) -> int | None:
    """How many pieces the song of a piece has: those before it (its place) and those it runs on into. A few steps along
    the song, where counting through the bucket is thousands, and this is asked with every report of a page."""
    place = meta.get("place")
    if not isinstance(place, int) or isinstance(place, bool):
        return None
    count, seen, following = place + 1, set(), meta.get("next")
    while following and following in bucket.pieces and following not in seen:
        seen.add(following)
        count += 1
        following = bucket.pieces[following].get("next")
    return count


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def sounding(status: dict[str, Any], bucket: Any = None) -> dict[str, Any] | None:
    """The song a player page says it is sounding, or None: it has not started, it is silent, or what plays is no part of
    a named song. `bucket` is the bucket it plays from, where the server has it: it says where in the song the piece
    stands, of how many, and whether it is the last (a page loaded before 2026-12-04 does not say the place itself)."""
    piece = status.get("piece")
    if not (status.get("started") and status.get("context") == "running" and isinstance(piece, dict)) or status.get("resting"):
        return None
    track = piece.get("track")
    if not isinstance(track, str) or not track:
        return None
    meta = bucket.pieces.get(piece["id"]) if bucket is not None and isinstance(piece.get("id"), str) else None
    place = meta.get("place") if meta else piece.get("place")
    last = None
    if meta:
        following = bucket.pieces.get(meta.get("next")) if meta.get("next") else None
        last = following is None or bool(following.get("banned"))
    at, of = _number(piece.get("at")), _number(piece.get("of"))
    cast = piece.get("cast")
    return {"track": track, "title": song_title(piece), "story": piece.get("story") or None,
            "bucket": status.get("bucket"), "piece": place + 1 if isinstance(place, int) and not isinstance(place, bool) else None,
            "pieces": _length(bucket, meta) if meta else None,
            "last": last, "left": of - at if at is not None and of is not None else None,
            "cast": {str(channel): str(take) for channel, take in cast.items()} if isinstance(cast, dict) else None,
            "time": _number(status.get("time"))}


def _ends_whole(path: Path) -> bool:
    """Whether a log ends with the end of a line (or is not there, or empty)."""
    if not path.is_file() or path.stat().st_size == 0:
        return True
    with open(path, "rb") as file:
        file.seek(-1, 2)
        return file.read(1) == b"\n"


def _append(path: Path, entry: dict[str, Any], whole: bool) -> None:
    """One more line at the end of a log, the folder and the file made on first use. Where the log may not end with the
    end of a line (`whole` false: a line cut short when the machine went down, or by a write that failed), this one begins
    a line of its own, so that it can be read."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as file:
        file.write(("" if whole else "\n") + json.dumps(entry) + "\n")


class Verdicts:
    """The log of verdicts, and the verdict that stands for each take."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.standing: dict[str, dict[str, Any]] = {}       # track -> the line that stands for it (a "good" or a "bad")
        self.recent: collections.deque = collections.deque(maxlen=RECENT)
        self.unread: list[str] = []          # the lines of the log that could not be read, each with its number and why
        self._whole = True
        if self.path.is_file():
            text = self.path.read_text(encoding="utf-8")
            self._whole = not text or text.endswith("\n")
            for number, line in enumerate(text.splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    self._stand(self._checked(json.loads(line)))
                except ValueError as error:
                    # One line that cannot be read does not cost the others their say, nor the server its start: it is
                    # said, here and in the music's status (the conductor passes `unread` on).
                    self.unread.append("Line %d of %s cannot be read as a verdict: %s" % (number, self.path, error))
                    log.error(self.unread[-1])

    @staticmethod
    def _checked(entry: Any) -> dict[str, Any]:
        if not isinstance(entry, dict) or not isinstance(entry.get("track"), str) or not entry["track"]:
            raise ValueError("a verdict is an object that names its song's track, not %r" % (entry,))
        if entry.get("verdict") not in VERDICTS:
            raise ValueError("a verdict is one of %s, not %r" % (", ".join(VERDICTS), entry.get("verdict")))
        return entry

    def _stand(self, entry: dict[str, Any]) -> None:
        if entry["verdict"] == "clear":
            self.standing.pop(entry["track"], None)
        else:
            self.standing[entry["track"]] = entry
        self.recent.append(entry)

    def record(self, entry: dict[str, Any]) -> None:
        """Writes a verdict at the end of the log and lets it stand. One that cannot be written does not stand, and the
        error is raised: what stands is what the log says, or a restart would silently undo it."""
        self._checked(entry)
        try:
            _append(self.path, entry, self._whole)
        except OSError:
            self._whole = False              # (part of the line may be there)
            raise
        self._whole = True
        self._stand(entry)

    def of(self, track: str) -> str | None:
        """The verdict that stands for a take: "good", "bad" or None."""
        kept = self.standing.get(track)
        return kept["verdict"] if kept else None

    def tracks(self, verdict: str) -> list[str]:
        """The takes a verdict stands for, in order of their names."""
        return sorted(track for track, kept in self.standing.items() if kept["verdict"] == verdict)

    def last(self, count: int) -> list[dict[str, Any]]:
        """The last verdicts given, the newest first."""
        return list(self.recent)[-count:][::-1] if count > 0 else []


@dataclass
class Hearing:
    """A song a page is sounding, from the first report that had it."""
    track: str
    title: str
    bucket: str | None
    began: str                               # when it was first seen to sound
    seen: float                              # the server's clock at the page's last report of it
    time: float | None                       # ...and the page's own clock in that report
    first: int | None                        # the piece it began at, counted from one
    piece: int | None                        # ...and the one it has got to
    pieces: int | None                       # how many the song has
    last: bool | None                        # whether that piece is the song's last
    left: float | None                       # how many seconds of that piece were left
    game: tuple                              # the zone and the kind of moment, as last seen
    page: str | None                         # the page's address
    seconds: float = 0.0
    moved: float | None = None               # when the zone or the kind of moment last changed while it sounded
    flag: tuple[str, float] | None = None    # why it is about to stop, where the server knows (a skip, a verdict), and when that was
    cast: dict[str, list[str]] = field(default_factory=dict)      # the takes each channel came from, in the order heard


class Hearings:
    """The record of what was heard: follows the song each player page says it is sounding, and writes a line when it
    has stopped. Nothing here blocks beyond that one line at the end of a file; a line that cannot be written is logged
    with its error, counted (`failed`) and told to `note`, and the music is not touched."""

    def __init__(self, folder: Path, clock: Callable[[], float] = time.monotonic, note: Callable[[str], None] | None = None):
        self.folder = Path(folder)
        self.clock = clock
        self.note = note
        self.open: dict[int, Hearing] = {}               # the song each page is sounding, by the page
        self.written = 0
        self.failed = 0
        self.stopped: str | None = None                  # set by the conductor if following fails: the record ends, the music goes on
        self._whole: dict[Path, bool] = {}               # whether each file written to ends with the end of a line

    def follow(self, page: int, song: dict[str, Any] | None, *, bucket: str | None = None, resting: bool = False,
               game: tuple = (None, None), remote: str | None = None, pieces: Callable[[], int | None] | None = None) -> None:
        """Takes in a page's report: `song` is what it sounds now (`sounding`), `bucket` the bucket it plays from,
        `resting` whether it says the music is silent, `game` the zone and the kind of moment. `pieces` gives how many
        pieces the song has where `song` does not say, and is asked only when a song begins."""
        at = self.clock()
        hearing = self.open.get(page)
        if hearing is not None and (song is None or song["track"] != hearing.track):
            del self.open[page]
            self._ended(hearing, self._why(hearing, at, bucket, resting))
            hearing = None
        if song is None:
            return
        if hearing is None:
            count = song.get("pieces")
            if count is None and pieces is not None:
                count = pieces()
            hearing = self.open[page] = Hearing(
                track=song["track"], title=song["title"], bucket=song.get("bucket"), began=now(), seen=at, time=song.get("time"),
                first=song.get("piece"), piece=song.get("piece"), pieces=count, last=None, left=None, game=tuple(game), page=remote)
        else:
            # How long it has sounded goes by the page's own audio clock where it says it, which stands still while the
            # page makes no sound; the server's clock stands in, a long gap between two reports counted short.
            mine, before = song.get("time"), hearing.time
            if mine is not None and before is not None and mine >= before:
                hearing.seconds += mine - before
            else:
                hearing.seconds += min(max(at - hearing.seen, 0.0), GAP_S)
            hearing.seen, hearing.time = at, mine
            if tuple(game) != hearing.game:
                hearing.game, hearing.moved = tuple(game), at
        if song.get("piece") is not None:
            hearing.piece = song["piece"]
        if hearing.pieces is None:
            hearing.pieces = song.get("pieces")
        last = song.get("last")
        if last is None and hearing.piece is not None and hearing.pieces is not None:
            last = hearing.piece >= hearing.pieces
        hearing.last, hearing.left = last, song.get("left")
        for channel, take in (song.get("cast") or {}).items():
            takes = hearing.cast.setdefault(channel, [])
            if take not in takes:
                takes.append(take)

    def flag(self, why: str, *, track: str | None = None, page: int | None = None) -> None:
        """Something the server knows is about to stop a song: a skip, a verdict. For the pages sounding `track`, for
        the one `page`, or for every page."""
        at = self.clock()
        for key, hearing in self.open.items():
            if (track is None or hearing.track == track) and (page is None or key == page):
                hearing.flag = (why, at)

    def gone(self, page: int) -> None:
        """The page went away: what it was sounding stopped there."""
        hearing = self.open.pop(page, None)
        if hearing is not None:
            flag = hearing.flag
            self._ended(hearing, flag[0] if flag is not None and self.clock() - flag[1] <= FLAG_S else "the page went away")

    @staticmethod
    def _why(hearing: Hearing, at: float, bucket: str | None, resting: bool) -> str | None:
        """Why a song stopped sounding on a page that is still there, as far as the server can tell; None where it cannot."""
        if hearing.flag is not None and at - hearing.flag[1] <= FLAG_S:
            return hearing.flag[0]
        if hearing.last and hearing.left is not None and hearing.left <= END_S:
            return "ended by itself"
        if resting:
            return "a silence"
        if bucket is not None and hearing.bucket is not None and bucket != hearing.bucket:
            return "the style changed"
        if hearing.moved is not None and at - hearing.moved <= MOVED_S:
            return "the place or the moment changed"
        return None

    def _ended(self, hearing: Hearing, why: str | None) -> None:
        line = {"track": hearing.track, **named(hearing.track), "title": hearing.title, "began": hearing.began, "ended": now(),
                "seconds": round(hearing.seconds, 1), "from_piece": hearing.first, "piece": hearing.piece, "pieces": hearing.pieces,
                "why": why, "cast": hearing.cast or None, "page": hearing.page}
        path = self.folder / ("hearings-%s.jsonl" % datetime.date.today().strftime("%Y-%m"))
        try:
            if path not in self._whole:
                self._whole[path] = _ends_whole(path)
            _append(path, line, self._whole[path])
        except OSError as error:
            # The music goes on without the line; the line itself is in the server's log, so that it is not lost.
            self._whole[path] = False
            self.failed += 1
            said = ("A hearing could not be written to %s: %r (%d not written since the server started). It was: %s"
                    % (path, error, self.failed, json.dumps(line)))
            log.error(said)
            if self.note is not None:
                self.note(said)
            return
        self._whole[path] = True
        self.written += 1

    def counts(self) -> dict[str, Any]:
        """For the music's status: how many hearings were written, how many could not be, and whether the record stopped."""
        return {"written": self.written, "failed": self.failed, "stopped": self.stopped}


__all__ = ["Verdicts", "Hearings", "Hearing", "Unreadable", "VERDICTS", "sounding", "song_title", "named", "well_named", "staged",
           "pieces_in", "now"]
