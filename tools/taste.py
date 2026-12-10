"""What Sky's Good and Bad have taught so far, and songs written on paper ranked by it (freerock.taste; 2026-12-10, Sky: "it should
feed back into how songs in the future are created in some way", "it should think musically, okay this song did some things right,
what are they", "and over time learn from me, by finding patterns").

    cd app && uv run --no-sync python ../tools/taste.py              the patterns, the strongest first, and what they rest on
    ... python ../tools/taste.py --page                               var/listen/taste.html (http://<this machine>:8765/listen/taste.html)
    ... python ../tools/taste.py --why <style>/<family>/<take>        what a judged song shares with the others judged alike
    cd app && uv run --no-sync --with numba python ../tools/taste.py --rank <style> <family>/<take> ...
        each take written on paper (build.write; club.write for House), nothing staged, and how the patterns lean on it: one JSON
        line a take, {"word", "lean", "why": [the patterns that say so, in words], "traits"}. A take that does not write is said
        with its error ({"word", "failed"}), and the tool ends with 1 when any did.

The feeder (var/passes/feeder/feed.py) ranks the songs it writes on paper with --rank and performs first what the patterns lean to,
a third of each batch chosen by lot (freerock.taste.choose). Nothing here lets a song into the player or keeps one out.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import sys
import traceback
from pathlib import Path

from freerock import taste

VAR = Path(__file__).resolve().parent.parent / "var"
STYLE = ("body{font:15px/1.5 sans-serif;margin:16px;background:#16181c;color:#e8e8e8;max-width:980px}"
         "a{color:#ffd76a}h1{margin-bottom:2px}h2{margin-top:28px}h3{margin:18px 0 4px}.sub{color:#9aa0a6;font-size:13px}"
         "li{margin:3px 0}.for{color:#8fd18f}.against{color:#f09a8a}")
SHOWN = 12              # patterns shown for and against on the page


def title_of(var: Path, track: str) -> str:
    path = var / "studio" / track / "track.json"
    return str(json.loads(path.read_text(encoding="utf-8")).get("title") or track) if path.is_file() else track


def said_of(trait: str, word: str) -> str:
    return "%s: %s" % (taste.NAMES.get(trait, trait), word)


def page(var: Path, rows: list, found: list, now: datetime.datetime) -> str:
    counts = {word: sum(label.word == word for _, _, label in rows) for word in taste.VALUE}
    titles = {track: title_of(var, track) for track, _, _ in rows}
    out = ["<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>",
           "<title>FreeRock: what your Good and Bad say</title><style>%s</style></head><body>" % STYLE,
           "<h1>What your Good and Bad say</h1>",
           "<p class='sub'>As of %s, from %d Good, %d Bad, %d heard two minutes or more with nothing said, and %d skipped early (%d songs "
           "with sheets). Other pages: <a href='/player'>the player</a> &middot; <a href='/now'>the phone page</a> &middot; "
           "<a href='hear.html'>songs to hear</a> &middot; <a href='now.html'>listen now</a></p>"
           % (now.strftime("%H:%M, %B %d"), counts["good"], counts["bad"], counts["let be"], counts["passed over"], len(rows)),
           "<p>Each song is read from its music sheet the way a musician would: its mode, pace, metre and length, who plays it, how its "
           "tune moves, how big its summit is, whether a solo sings, how many chords its theme turns through. What the songs you called "
           "Good share, and what the Bad ones share, is below, with how many songs each rests on. The feeder writes half again as many "
           "new songs on paper as it needs and records first the ones these patterns lean to; a third of every batch is still chosen by "
           "lot, so that what you have not heard yet keeps being tried. Nothing here lets a song into the player or keeps one out: your "
           "Good and Bad do that.</p>"]
    ups = [pattern for pattern in found if pattern.effect > 0][:SHOWN]
    downs = [pattern for pattern in found if pattern.effect < 0][:SHOWN]
    out.append("<h2>What the songs you liked have in common</h2>")
    out.append("<ul>%s</ul>" % "".join("<li class='for'>%s</li>" % html.escape(pattern.said()) for pattern in ups) if ups else
               "<p class='sub'>Nothing yet: a pattern needs two verdicts at least.</p>")
    out.append("<h2>What the songs you did not like have in common</h2>")
    out.append("<ul>%s</ul>" % "".join("<li class='against'>%s</li>" % html.escape(pattern.said()) for pattern in downs) if downs else
               "<p class='sub'>Nothing yet: a pattern needs two verdicts at least.</p>")
    for word, head in (("good", "Each song you called Good, and what it did that other Good songs did too"),
                       ("bad", "Each song you called Bad, and what it shares with the other Bad songs")):
        out.append("<h2>%s</h2><ul>" % head)
        for track, found_traits, label in rows:
            if label.word != word:
                continue
            common = taste.shared(track, rows, found)
            style = taste.STYLES.get(found_traits.get("style", ""), found_traits.get("style", ""))
            if common:
                text = "; ".join("%s (as %s)" % (said_of(trait, value), ", ".join(titles[each] for each in alike[:3]) + (" and %d more" % (len(alike) - 3) if len(alike) > 3 else ""))
                                 for trait, value, alike in common[:4])
            else:
                text = "nothing yet that sets it apart from the other %s songs heard and that another %s one shares" % (style, word.capitalize())
            out.append("<li><b>%s</b> <span class='sub'>%s</span>: %s</li>" % (html.escape(titles[track]), html.escape(style), html.escape(text)))
        out.append("</ul>")
    out.append("</body></html>")
    return "\n".join(out)


def paper(style: str, word: str, plan: dict) -> dict:
    """A take written on paper, as its sheet would be written down: nothing staged."""
    family, take = word.rsplit("/", 1)
    if style == "house":
        from freerock.studio import club
        return club.write(family, int(take)).to_dict()
    from freerock.studio import build
    if family not in plan:
        raise KeyError("%s is not a %s family the plan has" % (family, style))
    return build.write(plan[family], int(take)).to_dict()


def rank(style: str, words: list[str], var: Path) -> int:
    found = taste.patterns(taste.rows(var))
    plan = {}
    if style != "house":
        from freerock.studio import build
        plan = {fam.name: fam for fam, _ in build.plan() if fam.character.style == style}
    failed = 0
    for word in words:
        try:
            sheet = paper(style, word, plan)
        except Exception:
            failed += 1
            print(json.dumps({"word": word, "failed": traceback.format_exc()}), flush=True)
            continue
        traits = taste.traits(sheet)
        value, used = taste.lean(traits, found)
        print(json.dumps({"word": word, "lean": value, "why": [pattern.said() for pattern in used[:4]], "traits": traits}), flush=True)
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="What Sky's Good and Bad have taught, and songs on paper ranked by it.")
    parser.add_argument("--var", default=str(VAR), help="the var folder (default: the repository's)")
    parser.add_argument("--page", action="store_true", help="write var/listen/taste.html")
    parser.add_argument("--why", default="", help="a judged song: what it shares with the others judged alike")
    parser.add_argument("--rank", nargs="+", metavar=("STYLE", "WORD"), help="a style and its takes (family/take) to write on paper and rank")
    args = parser.parse_args(argv)
    var = Path(args.var)
    if args.rank:
        if len(args.rank) < 2 or args.rank[0] not in taste.STYLES:
            parser.error("--rank takes a style (%s) and one take or more" % ", ".join(taste.STYLES))
        return rank(args.rank[0], args.rank[1:], var)
    rows = taste.rows(var)
    found = taste.patterns(rows)
    if args.why:
        common = taste.shared(args.why, rows, found)
        label = next((label for track, _, label in rows if track == args.why), None)
        if label is None:
            print("%s: nothing said of it, or no sheet" % args.why)
            return 1
        print("%s: %s" % (args.why, label.word))
        for trait, word, alike in common:
            print("  %s, as %s" % (said_of(trait, word), ", ".join(alike)))
        return 0
    if args.page:
        out = var / "listen" / "taste.html"
        written = out.with_name("%s.%d.new" % (out.name, os.getpid()))
        written.write_text(page(var, rows, found, datetime.datetime.now()), encoding="utf-8")
        written.replace(out)
        print("%s: %d patterns from %d songs" % (out, len(found), len(rows)))
        return 0
    counts = {word: sum(label.word == word for _, _, label in rows) for word in taste.VALUE}
    print("From %s (%d songs with sheets): %d patterns" % (", ".join("%d %s" % (n, word) for word, n in counts.items()), len(rows), len(found)))
    for pattern in found[:40]:
        print("  " + pattern.said())
    return 0


if __name__ == "__main__":
    sys.exit(main())
