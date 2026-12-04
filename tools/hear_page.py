"""The page of songs to hear (var/listen/hear.html, at http://<this machine>:8765/listen/hear.html): the takes put before the listener,
by style and the newest first, each whole to play, with Good, Bad and Undo.

(2026-12-04: "the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement", and then "new
fixed songs, so fix them or delete them". Every song was taken out of the player, and a song comes into it only on the listener's
Good. A new song is staged and rests until then: this is where it is heard and given its verdict.)

    cd app && uv run --no-sync python ../tools/hear_page.py new-1205 [new-1206 ...] [<style>/<family>/<take> ...]
        every staged take resting under the tags given (var/studio/<style>/resting.txt), of every style, and the takes named,
        resting or not
    ... --no-write          a take's whole file is not written where it is missing or older than the take (the take says so)
    ... --var <folder>      another var folder (default: the repository's)
    ... --out <file>        where the page goes (default: <var>/listen/hear.html)

A take is played as the other listening pages play it, from its whole file (named as tools/listen.py names it), which is written
here first where it is missing or older than the take, as the gate's page writes it (gate_page.whole_of). A press is sent to the
server as POST /api/verdict {"verdict": "good" | "bad" | "clear", "from": "listen", "track": "<style>/<family>/<take>"}, and the
server writes it in var/log/verdicts.jsonl; Undo sends "clear", and is there for ten seconds after a press. The page reads what
stands from GET /api/verdicts when it is opened and after every press, and a request that fails is said on the page in the
server's own words. A Good brings the take into the player when its style is next built (tools/rest.py heard, which
var/passes/rebuild.sh runs before it builds); a Bad keeps it out.

It ends with 1 where a take cannot be read or has nothing to play (each is said), or where nothing rests under the tags given and
nothing is named (then the page there is left as it was); with 2 for a take named that is not staged.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate  # noqa: E402            (what rests under a tag: gate.resting)
import gate_page  # noqa: E402       (a take's whole file to listen to, written where it is missing or older: gate_page.whole_of)

from freerock.verdicts import well_named  # noqa: E402

VAR = Path(__file__).resolve().parent.parent / "var"
STYLES = (("knight", "Knight Rock"), ("warcraft", "Warcraft"), ("house", "House"))


def described(var: Path, track: str, tag: str | None, write: bool) -> dict:
    """What the page says of a take: its title, key, tempo, meter and length (from its track.json and its sheet), when it was
    staged, the tag it rests under (None where it does not rest), and its whole file as a path from var/listen ("" where there is
    none), whether that file is older than the take, and what is wrong (`problem`, "" where nothing is)."""
    import soundfile                     # (for the errors a file that cannot be put together raises)
    style, family, take = track.split("/")
    folder = Path(var) / "studio" / track
    told = {"track": track, "style": style, "title": "", "about": "", "staged": 0.0, "tag": tag, "whole": "", "stale": False, "problem": ""}
    path = folder / "track.json"
    try:
        told["staged"] = path.stat().st_mtime
        meta = json.loads(path.read_text(encoding="utf-8"))
        path = folder / "sheet.json"
        about = (json.loads(path.read_text(encoding="utf-8")).get("about") or {}) if path.is_file() else {}
        if not isinstance(meta, dict) or not isinstance(about, dict):
            raise ValueError("it does not say what a take is")
    except (OSError, ValueError) as error:
        told["problem"] = "%s cannot be read: %r" % (path, error)
        return told
    told["title"] = str(meta.get("title") or "")
    tempo, beats = meta.get("tempo"), meta.get("beats")
    metre = str(about.get("metre") or "") or ("4/4" if beats == 4 else "%g beats a bar" % beats if _number(beats) else "")
    try:
        bars = sum(section["bars"] for section in meta["sections"])
        seconds = round(bars * beats * 60.0 / tempo + float(meta.get("post_s") or 0.0))
        length = "%d:%02d" % (seconds // 60, seconds % 60)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        length = ""                      # (a take that does not say its sections, tempo or beats: its length is not given)
    key = meta.get("tonic") or about.get("tonic") or (about.get("meta") or {}).get("tonic") or ""
    told["about"] = " · ".join(part for part in (dict(STYLES)[style], str(key), "%.0f beats a minute" % tempo if _number(tempo) else "",
                                                 metre, length) if part)
    try:
        told["whole"], told["stale"] = gate_page.whole_of(var, style, "%s/%s" % (family, take), write=write)
    except (ValueError, KeyError, OSError, soundfile.SoundFileError) as error:
        told["problem"] = "its whole file could not be found or written: %s: %s" % (type(error).__name__, error)
        return told
    if not told["whole"]:
        has = any((folder / ("%s.flac" % channel)).is_file() for channel in gate_page.CHANNELS)
        told["problem"] = "its whole file is not written yet" if has else "it has no recordings to play"
    return told


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


STYLE = """
  * { box-sizing: border-box; }
  body { margin: 0; background: #131216; color: #ece8e1; font: 18px/1.45 system-ui, sans-serif; -webkit-text-size-adjust: 100%; }
  main { max-width: 760px; margin: 0 auto; padding: 0 16px 48px; }
  h1 { font-size: 1.9rem; margin: 18px 0 6px; }
  h2 { font-size: 1.3rem; margin: 38px 0 0; padding-bottom: 6px; border-bottom: 2px solid #4a4652; }
  h2 span { color: #a39d93; font-size: 1rem; font-weight: 400; }
  p { margin: 6px 0; }
  .soft, .name { color: #a39d93; }
  .take { padding: 20px 0 24px; border-bottom: 1px solid #35323a; }
  .take h3 { font-size: 1.5rem; line-height: 1.2; margin: 0 0 4px; overflow-wrap: anywhere; }
  .about { margin: 0; }
  .name { font-size: 0.85rem; margin: 2px 0 0; overflow-wrap: anywhere; }
  audio { display: block; width: 100%; margin: 12px 0 14px; }
  .problem { color: #ffb09c; margin: 12px 0; overflow-wrap: anywhere; }
  .buttons { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
  button { font: inherit; font-size: 1.45rem; font-weight: 700; color: #fff; border: 0; border-radius: 14px; min-height: 5rem;
           cursor: pointer; touch-action: manipulation; }
  button.good { background: #2f8a57; }
  button.bad { background: #c2402f; }
  button.undo { background: #4a4652; }
  button[aria-pressed="true"] { outline: 4px solid #ece8e1; outline-offset: 3px; }
  button:disabled { opacity: 0.35; cursor: default; }
  .stands { min-height: 1.5em; margin: 12px 0 0; overflow-wrap: anywhere; }
  .stands.good { color: #6fcf97; }
  .stands.bad { color: #f08a7a; }
  .stands.failed { color: #ffb09c; }
  #trouble { position: sticky; top: 0; z-index: 1; margin: 0 -16px; padding: 10px 16px; background: #4a2418; color: #ffd4c2;
             overflow-wrap: anywhere; }
"""

# The page's script: plain DOM and fetch, nothing to load, for Firefox on the gaming PC and a phone's browser alike.
SCRIPT = """
(function () {
  "use strict";
  const UNDO_MS = 10000;        // how long Undo is there after a press
  const takes = Array.prototype.slice.call(document.querySelectorAll(".take"));
  const state = new Map();      // each take's: the verdict that stands (undefined until the server has said), busy, said, failed, undo
  let unknown = "";             // why what stands could not be read, where it could not

  function describe(error) { return (error && error.message) || String(error); }

  // What goes wrong with the server is said at the top of the page, which stays in sight: there is nobody else to tell.
  function trouble(text) {
    const box = document.getElementById("trouble");
    box.hidden = !text;
    box.textContent = text || "";
  }

  function paint(take) {
    const it = state.get(take), line = take.querySelector(".stands");
    take.querySelector("button.good").setAttribute("aria-pressed", it.verdict === "good" ? "true" : "false");
    take.querySelector("button.bad").setAttribute("aria-pressed", it.verdict === "bad" ? "true" : "false");
    take.querySelector("button.good").disabled = take.querySelector("button.bad").disabled = it.busy;
    take.querySelector("button.undo").disabled = it.busy || !it.undo;
    line.className = "stands" + (it.said ? (it.failed ? " failed" : "") : it.verdict ? " " + it.verdict : "");
    line.textContent = it.said || (it.verdict ? "You called it " + it.verdict + "." : it.verdict === null ? "No verdict yet."
      : unknown ? "What stands for it is not known: the server could not be asked." : "Asking the server what stands…");
  }

  // What was said of a take after a press: what was recorded is said for ten seconds, with Undo beside it; a failure stays.
  function say(take, text, failed, undo) {
    const it = state.get(take);
    it.said = text;
    it.failed = failed;
    if (failed) return;
    clearTimeout(it.timer);
    it.undo = undo;
    it.timer = setTimeout(function () {
      it.undo = false;
      if (!it.failed) it.said = "";
      paint(take);
    }, UNDO_MS);
  }

  // What stands for every take on the page, as the server says it.
  async function look() {
    try {
      const response = await fetch("/api/verdicts", { cache: "no-store" });
      if (!response.ok) throw new Error("it answered " + response.status + ": " + await response.text());
      const stands = await response.json(), good = new Set(stands.good || []), bad = new Set(stands.bad || []);
      for (const take of takes) {
        const track = take.getAttribute("data-track");
        state.get(take).verdict = good.has(track) ? "good" : bad.has(track) ? "bad" : null;
      }
      unknown = "";
      trouble("");
    } catch (error) {
      unknown = describe(error);
      trouble("What stands for each song could not be read from the FreeRock server: " + unknown);
    }
    takes.forEach(paint);
  }

  // One press: the verdict on the whole take, by its track. The server answers with the take and what now stands.
  async function send(take, verdict) {
    const it = state.get(take), track = take.getAttribute("data-track");
    if (it.busy) return;
    it.busy = true;
    paint(take);
    const not = verdict === "clear" ? "Not taken back: " : "Not recorded: ";
    try {
      const response = await fetch("/api/verdict", { method: "POST", headers: { "Content-Type": "application/json" },
                                                     body: JSON.stringify({ verdict: verdict, from: "listen", track: track }) });
      if (!response.ok) {
        say(take, not + await response.text(), true);
      } else {
        const recorded = await response.json(), name = recorded.title || recorded.track;
        if (verdict === "clear") say(take, "Taken back: " + name + " has no verdict.", false, false);
        else say(take, "Recorded: " + name + " is " + verdict + ".", false, true);
      }
    } catch (error) {
      say(take, not + "the FreeRock server could not be reached (" + describe(error) + ").", true);
    } finally {
      it.busy = false;
    }
    await look();
  }

  for (const take of takes) {
    state.set(take, { verdict: undefined, busy: false, said: "", failed: false, undo: false, timer: null });
    take.querySelector("button.good").addEventListener("click", function () { send(take, "good"); });
    take.querySelector("button.bad").addEventListener("click", function () { send(take, "bad"); });
    take.querySelector("button.undo").addEventListener("click", function () { send(take, "clear"); });
  }
  // One song at a time: starting one stops any other.
  document.addEventListener("play", function (event) {
    for (const audio of document.querySelectorAll("audio")) if (audio !== event.target) audio.pause();
  }, true);
  // A song's file that cannot be played is said beside it.
  document.addEventListener("error", function (event) {
    const audio = event.target, take = audio && audio.closest ? audio.closest(".take") : null;
    if (!take || audio.tagName !== "AUDIO") return;
    const why = audio.error ? (audio.error.message || "error " + audio.error.code) : "it could not be loaded";
    say(take, "Its file could not be played (" + why + "): " + decodeURIComponent(audio.getAttribute("src")), true);
    paint(take);
  }, true);
  // Asked again when the page is looked at again: a verdict may have been given on the phone or the player meanwhile.
  document.addEventListener("visibilitychange", function () { if (!document.hidden) look(); });
  takes.forEach(paint);
  look();
})();
"""


def page(rows: list[dict], asked: list[str], now: datetime.datetime) -> str:
    """The page: a heading and a word on what a press does, then the takes, style by style, the newest first."""
    parts = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">', '<meta name="theme-color" content="#131216">',
             "<title>FreeRock: songs to hear</title>", "<style>%s</style>" % STYLE, "</head>", "<body>", "<main>",
             '<p id="trouble" role="alert" hidden></p>', "<h1>Songs to hear</h1>",
             "<p>None of these is in the player. Hear each one whole, then press <b>Good</b> or <b>Bad</b>: one press is for the whole "
             "song, and <b>Undo</b> takes it back for ten seconds after. A song comes into the player only on your Good, when its "
             "style is next built. Bad keeps it out.</p>",
             '<p class="soft">%d %s, the newest first. Asked for: %s. Written %s.</p>' % (
                 len(rows), "song" if len(rows) == 1 else "songs", html.escape(", ".join(asked)), now.strftime("%H:%M, %d %B"))]
    for style, label in STYLES:
        mine = sorted((row for row in rows if row["style"] == style), key=lambda row: (-row["staged"], row["track"]))
        if not mine:
            continue
        parts.append("<h2>%s <span>%d %s</span></h2>" % (html.escape(label), len(mine), "song" if len(mine) == 1 else "songs"))
        for row in mine:
            _, family, take = row["track"].split("/")
            where = "not resting" if row["tag"] is None else "resting under %s" % row["tag"] if row["tag"] else "resting"
            name = "%s, take %s · %s%s" % (family, take, "staged %s · " % datetime.datetime.fromtimestamp(row["staged"]).strftime("%d %b %H:%M")
                                           if row["staged"] else "", where)
            play = ""
            if row["whole"]:
                play = '<audio controls preload="none" src="%s"></audio>' % html.escape(quote(row["whole"]), quote=True)
                if row["stale"]:
                    play += '<p class="problem">This file is of the take before it was performed again.</p>'
            parts.append('<section class="take" data-track="%s">' % html.escape(row["track"], quote=True))
            parts.append("<h3>%s</h3>" % html.escape(row["title"] or row["track"]))
            if row["about"]:
                parts.append('<p class="about">%s</p>' % html.escape(row["about"]))
            parts.append('<p class="name">%s</p>' % html.escape(name))
            parts.append(play)
            if row["problem"]:
                parts.append('<p class="problem">This song cannot be heard here: %s.</p>' % html.escape(row["problem"]))
            parts.append('<div class="buttons"><button type="button" class="good" aria-pressed="false">Good</button>'
                         '<button type="button" class="bad" aria-pressed="false">Bad</button>'
                         '<button type="button" class="undo" disabled>Undo</button></div>')
            parts.append('<p class="stands" role="status"></p>')
            parts.append("</section>")
    parts += ["</main>", "<script>%s</script>" % SCRIPT, "</body>", "</html>"]
    return "\n".join(part for part in parts if part) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The page of songs to hear, with Good, Bad and Undo for each.")
    parser.add_argument("asked", nargs="+", metavar="tag or track",
                        help="a tag songs rest under (new-1205), or a take named by its track (knight/<family>/<take>)")
    parser.add_argument("--no-write", action="store_true", help="write no take's whole file where it is missing or older than the take")
    parser.add_argument("--var", default=str(VAR), help="the var folder (default: the repository's)")
    parser.add_argument("--out", default="", help="where the page goes (default: <var>/listen/hear.html)")
    args = parser.parse_args(argv)
    var = Path(args.var)
    tags = [each for each in args.asked if "/" not in each]
    named = [each for each in args.asked if "/" in each]
    for tag in tags:
        if not tag or any(mark in tag for mark in " []"):
            parser.error("a tag is one word (new-1205), not %r" % tag)
    wrong = [track for track in named if not well_named(track) or track.split("/")[0] not in dict(STYLES)
             or not (var / "studio" / track / "track.json").is_file()]
    if wrong:
        parser.error("not a take staged in %s: %s" % (var / "studio", " ".join(wrong)))
    resting = {style: dict(gate.resting(var, style)) for style, _ in STYLES}
    picked: dict[str, str | None] = {}                   # track -> the tag it rests under, None where it does not rest
    for tag in tags:
        counts = []
        for style, label in STYLES:
            found = [name for name, its_tag in resting[style].items() if its_tag == tag]
            gone = [name for name in found if not (var / "studio" / style / name / "track.json").is_file()]
            for name in found:
                if name not in gone:
                    picked.setdefault("%s/%s" % (style, name), tag)
            counts.append("%d %s" % (len(found) - len(gone), label))
            if gone:
                print("[%s]: resting and not staged, so not on the page: %s" % (tag, " ".join("%s/%s" % (style, name) for name in gone)))
        print("[%s]: %s" % (tag, ", ".join(counts)))
    for track in named:
        style, family, take = track.split("/")
        picked.setdefault(track, resting[style].get("%s/%s" % (family, take)))
    out = Path(args.out) if args.out else var / "listen" / "hear.html"
    if not picked:
        print("%s: nothing to put before the listener under %s: the page is left as it was" % (out, ", ".join(args.asked)))
        return 1
    rows = [described(var, track, tag, write=not args.no_write) for track, tag in picked.items()]
    out.parent.mkdir(parents=True, exist_ok=True)
    scratch = out.with_name("%s.%d.part" % (out.name, os.getpid()))
    scratch.write_text(page(rows, args.asked, datetime.datetime.now()), encoding="utf-8")
    scratch.replace(out)
    counts = ", ".join("%d %s" % (sum(1 for row in rows if row["style"] == style), label) for style, label in STYLES)
    print("%s: %d songs to hear (%s), at http://<this machine>:8765/listen/%s" % (out, len(rows), counts, out.name))
    wrong = [row for row in rows if row["problem"]]
    for row in wrong:
        print("NOT to be heard: %s: %s" % (row["track"], row["problem"]))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
