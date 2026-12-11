"""What Sky likes, learned from their Good and Bad (freerock.taste, tools/taste.py; 2026-12-10, Sky: "it should think musically, okay
this song did some things right, what are they", "and over time learn from me, by finding patterns")."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from freerock import taste

REPO = Path(__file__).resolve().parents[2]


def _notes(pitches, first_beat=0.0, every=1.0):
    return [[first_beat + index * every, every * 0.9, pitch, 0.7] for index, pitch in enumerate(pitches)]


def knight_sheet(**about) -> dict:
    """A Knight Rock sheet: four bars of opening, a theme of eight bars on four chords that sings in steps, a moment of four bars,
    a lead guitar solo, a kit with timpani beside it."""
    beats = 4.0
    tune = [62, 64, 65, 67, 65, 64, 62, 64, 65, 67, 69, 67]          # in steps, a sixth wide, a note and a half a bar
    return {"sheet": 1, "style": "knight", "family": "pastoral-test-ride-1", "take": 2, "title": "Test Ride", "tempo": 126.0, "beats": beats,
            "form": [{"story": "open", "first": 0, "bars": 4, "level": [0.2, 0.3]},
                     {"story": "theme", "first": 4, "bars": 8, "chords": ["1", "4", "5", "1", "6", "4", "5", "1"], "level": [0.4, 0.6]},
                     {"story": "moment", "first": 12, "bars": 4, "level": [0.8, 1.0]}],
            "about": dict({"character": "test ride", "kinds": ["pastoral", "highland"], "role": "wander", "light": False,
                           "tonic": "D dorian", "metre": "4/4", "sounds": "", "band": True, "writer": {"name": "compose", "edition": 2}}, **about),
            "parts": {"lead": {"lead guitar": {"instrument": "lead guitar", "notes": _notes(tune, 16.0, 2.5)},
                               "lead guitar solo": {"instrument": "lead guitar", "notes": _notes([70, 72, 74] * 4, 48.0, 0.5)},
                               "fiddle counter": {"instrument": "fiddle", "notes": _notes([57, 59], 20.0)}},
                      "rhythm": {"rhythm guitar riff": {"instrument": "rhythm guitar", "notes": _notes([50] * 40, 0.0, 1.5)}},
                      "texture": {"choir pad": {"instrument": "full choir", "notes": _notes([62, 65], 16.0, 8.0)}},
                      "bass": {"picked bass": {"instrument": "picked bass", "notes": _notes([38] * 30, 0.0, 2.0)}},
                      "drums": {"kit": {"instrument": "kit rock", "drums": True, "notes": _notes([36, 38] * 30, 0.0, 1.0)},
                                "timpani": {"instrument": "timpani", "drums": True, "notes": _notes([41, 41], 48.0)}}},
            "airs": [], "history": [{"revision": 1, "when": "2026-12-10T10:00:00", "what": "the first draft"}]}


def house_sheet() -> dict:
    return {"sheet": 1, "style": "house", "family": "pastoral-99", "take": 3, "title": "Test Plant III", "tempo": 125.0, "beats": 4.0,
            "form": [{"story": "open", "first": 0, "bars": 8}, {"story": "theme", "first": 8, "bars": 32},
                     {"story": "moment", "first": 40, "bars": 24}, {"story": "close", "first": 64, "bars": 8}],
            "about": {"meta": {"style": "house", "moods": ["pastoral"], "role": "wander", "light": False, "tonic": "A# minor"},
                      "sounds": "powerhouse", "machine": "909", "writer": {"name": "compose", "edition": 1}},
            "parts": {"lead": {"lead saw": {"instrument": "house lead jaw", "notes": _notes([53, 53, 53, 53, 53, 53, 49, 49] * 8, 32.0, 0.5)}},
                      "drums": {"kick": {"instrument": "house kit 909", "notes": _notes([36] * 64, 0.0, 1.0)},
                                "hat": {"instrument": "house kit 909", "notes": _notes([42] * 64, 0.5, 1.0)}},
                      "bass": {"bass saw": {"instrument": "house bass acid", "notes": _notes([29] * 64, 0.0, 1.0)}}},
            "airs": [], "history": []}


def test_a_song_is_read_as_a_musician_reads_it():
    found = taste.traits(knight_sheet())
    assert found["style"] == "knight" and found["character"] == "test ride" and found["kind"] == "pastoral" and found["role"] == "wander"
    assert (found["weight"], found["mode"], found["metre"]) == ("heavy", "dorian", "4/4")
    assert found["pace"] == "driving (120 to 139)" and found["length"] == "under six minutes"          # sixteen bars: half a minute
    assert found["players"] == "the house band" and found["lead"] == "lead guitar"                     # the counter does not lead
    assert (found["rhythm"], found["bass"], found["bed"], found["kit"]) == ("rhythm guitar", "picked bass", "choir", "kit rock")
    assert found["drums beside"] == "timpani"
    sheet = knight_sheet()
    sheet["parts"]["drums"]["war"] = {"instrument": "war drums", "drums": True, "notes": _notes([43], 52.0)}
    assert taste.traits(sheet)["drums beside"] == "war drums"             # the loudest kind of drum beside the kit names it
    # How it opens: the kit plays in the opening's four bars (the timpani only later); the riff and the bass with it, nothing else.
    assert found["opening drums"] == "the kit" and found["opening"] == "sparse (four voices or fewer)"
    quiet = knight_sheet()
    quiet["parts"]["drums"]["kit"]["notes"] = [note for note in quiet["parts"]["drums"]["kit"]["notes"] if note[0] >= 16]
    assert taste.traits(quiet)["opening drums"] == "no drums"
    quiet["parts"]["drums"]["timpani"]["notes"] = _notes([41], 2.0)
    assert taste.traits(quiet)["opening drums"] == "a drum or two (timpani, a great drum)"
    sheet["parts"]["drums"]["war"]["notes"] = _notes([43], 4.0)
    assert taste.traits(sheet)["opening drums"] == "war drums"
    assert found["tune range"] == "narrow (under ten semitones)" and found["tune motion"] == "sings in steps"
    assert found["tune pace"] == "spare (under three a bar)" and found["tune height"] == "in the middle"
    assert found["solo"] == "a solo sings" and found["chords"] == "four or five chords" and found["form"] == "one summit"
    assert found["swing"] == "from a whisper to full" and found["writer"] == "the new composer, edition 2"
    assert found["summit"] == "lean (eight voices or fewer)"
    # An orchestra's, a named band's, and an old song reworked.
    assert taste.traits(knight_sheet(band=False))["players"] == "the orchestra"
    assert taste.traits(knight_sheet(sounds="Iron Crown"))["players"] == "Iron Crown"
    assert taste.traits(knight_sheet(writer={"name": "compose", "edition": 2, "rework": 3}))["writer"] == "an old song reworked"
    assert taste.traits(knight_sheet(writer={"name": "take"}))["writer"] == "the old writer"


def test_a_house_song_is_read_from_the_description_its_sheet_keeps():
    found = taste.traits(house_sheet())
    assert (found["style"], found["character"], found["kind"], found["mode"], found["players"]) == ("house", "Test Plant", "pastoral", "minor", "powerhouse")
    assert found["tune motion"] == "repeats its notes"                    # a riff hammered on one note: neither steps nor leaps
    assert found["kit"] == "house kit 909" and found["drums beside"] == "the kit alone"
    assert found["opening drums"] == "the kit" and found["opening"] == "sparse (four voices or fewer)"    # (a House kit is a kit)
    assert found["writer"] == "the House composer, edition 1"
    assert "swing" not in found and "chords" not in found                  # House writes no levels and no chords in its form


def _var(tmp_path: Path, verdicts: list[dict], hearings: list[dict]) -> Path:
    var = tmp_path / "var"
    (var / "log").mkdir(parents=True)
    (var / "log" / "verdicts.jsonl").write_text("".join(json.dumps(entry) + "\n" for entry in verdicts), encoding="utf-8")
    (var / "log" / "hearings-2026-12.jsonl").write_text("".join(json.dumps(entry) + "\n" for entry in hearings), encoding="utf-8")
    return var


def test_what_sky_said_of_each_song_is_the_verdict_that_stands_or_what_the_hearings_say(tmp_path):
    var = _var(tmp_path, [{"verdict": "good", "track": "knight/a-1/1"}, {"verdict": "bad", "track": "knight/b-1/1"},
                          {"verdict": "good", "track": "knight/c-1/1"}, {"verdict": "clear", "track": "knight/c-1/1"},
                          {"verdict": "bad", "track": "knight/d-1/1"}, {"verdict": "good", "track": "knight/d-1/1"}],
               [{"track": "knight/a-1/1", "seconds": 30.0, "why": "a verdict"},
                {"track": "knight/c-1/1", "seconds": 100.0, "why": "the place or the moment changed"},
                {"track": "knight/c-1/1", "seconds": 30.0, "why": "the place or the moment changed"},          # two minutes and more in all
                {"track": "knight/e-1/1", "seconds": 60.0, "why": "ended by itself"},                          # heard to its end
                {"track": "knight/f-1/1", "seconds": 20.0, "why": "skipped"},                                 # skipped early
                {"track": "knight/g-1/1", "seconds": 40.0, "why": "the place or the moment changed"},         # too little to say
                {"track": "knight/h-1/1", "seconds": 200.0, "why": "skipped"}])                               # skipped late: let be
    said = taste.labels(var)
    assert {track: label.word for track, label in said.items()} == {
        "knight/a-1/1": "good", "knight/b-1/1": "bad", "knight/c-1/1": "let be", "knight/d-1/1": "good",
        "knight/e-1/1": "let be", "knight/f-1/1": "passed over", "knight/h-1/1": "let be"}
    assert said["knight/c-1/1"].seconds == 130.0 and said["knight/c-1/1"].hearings == 2
    (var / "log" / "hearings-2026-12.jsonl").write_text("{not a hearing\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        taste.labels(var)


def _rows(spec: list[tuple[str, dict, str]]) -> list:
    return [(track, dict({"style": "knight"}, **found), taste.Label(word, 200.0, 1)) for track, found, word in spec]


def test_patterns_are_what_the_liked_songs_share_and_the_disliked_ones_drawn_toward_nothing_by_how_few():
    rows = _rows([("knight/a/1", {"mode": "dorian", "lead": "fiddle"}, "good"), ("knight/b/1", {"mode": "dorian", "lead": "lead guitar"}, "good"),
                  ("knight/c/1", {"mode": "dorian", "lead": "lead guitar"}, "good"), ("knight/d/1", {"mode": "minor", "lead": "lead guitar"}, "bad"),
                  ("knight/e/1", {"mode": "minor", "lead": "lead guitar"}, "bad"), ("knight/f/1", {"mode": "minor", "lead": "lead guitar"}, "let be"),
                  ("knight/g/1", {"mode": "phrygian", "lead": "whistle"}, "good")])
    found = {(pattern.scope, pattern.trait, pattern.word): pattern for pattern in taste.patterns(rows)}
    dorian, minor = found[("knight", "mode", "dorian")], found[("knight", "mode", "minor")]
    assert dorian.effect > 0 > minor.effect and (dorian.good, dorian.bad, minor.bad, minor.let_be) == (3, 0, 2, 1)
    assert ("", "mode", "dorian") not in found                            # one style's songs alone: said within it, not again across
    assert ("knight", "mode", "phrygian") not in found and ("knight", "lead", "fiddle") not in found          # one verdict: no pattern yet
    assert ("", "style", "knight") not in found and ("knight", "style", "knight") not in found          # every song has it
    # Across the styles: a word that songs of two styles have.
    both = taste.patterns(rows + [("house/x/1", {"style": "house", "mode": "dorian"}, taste.Label("good", 200.0, 1)),
                                  ("house/y/1", {"style": "house", "mode": "minor"}, taste.Label("bad", 200.0, 1))])
    assert any((p.scope, p.trait, p.word) == ("", "mode", "dorian") and p.good == 4 for p in both)
    # Drawn toward nothing: the same share of Good from more songs is surer, and said so.
    more = taste.patterns(rows + _rows([("knight/h/1", {"mode": "dorian", "lead": "harp"}, "good"),
                                        ("knight/i/1", {"mode": "minor", "lead": "harp"}, "let be")]))
    assert next(p for p in more if (p.scope, p.trait, p.word) == ("knight", "mode", "dorian")).effect > dorian.effect
    assert dorian.sure == "a guess" and "3 Good, 0 Bad" in dorian.said() and "for" in dorian.said()
    assert dorian.said().startswith("Knight Rock, mode: dorian: 3 Good")


def test_a_song_not_yet_heard_is_leaned_on_by_the_patterns_of_its_style_first():
    rows = _rows([("knight/a/1", {"mode": "dorian"}, "good"), ("knight/b/1", {"mode": "dorian"}, "good"),
                  ("knight/c/1", {"mode": "minor"}, "bad"), ("knight/d/1", {"mode": "minor"}, "bad")])
    rows += [("house/x/1", {"style": "house", "mode": "dorian"}, taste.Label("bad", 200.0, 1)),
             ("house/y/1", {"style": "house", "mode": "dorian"}, taste.Label("bad", 200.0, 1)),
             ("house/z/1", {"style": "house", "mode": "minor"}, taste.Label("good", 200.0, 1))]
    found = taste.patterns(rows)
    knight, used = taste.lean({"style": "knight", "mode": "dorian"}, found)
    house, _ = taste.lean({"style": "house", "mode": "dorian"}, found)
    assert knight > 0 > house and used[0].scope == "knight"
    assert taste.lean({"style": "knight", "mode": "lydian"}, found) == (0.0, [])          # nothing said of it: no lean


def test_a_good_song_is_told_what_it_did_that_set_it_apart_and_the_other_good_songs_did_too():
    rows = _rows([("knight/a/1", {"mode": "dorian", "solo": "a solo sings", "metre": "4/4"}, "good"),
                  ("knight/b/1", {"mode": "dorian", "solo": "no solo", "metre": "4/4"}, "good"),
                  ("knight/c/1", {"mode": "dorian", "solo": "a solo sings", "metre": "4/4"}, "good"),
                  ("knight/d/1", {"mode": "minor", "solo": "a solo sings", "metre": "4/4"}, "bad"),
                  ("knight/e/1", {"mode": "minor", "solo": "no solo", "metre": "4/4"}, "let be")])
    known = taste.patterns(rows)
    # Its mode leans for it and the other two Goods share it; its solo, shared with a Bad too, leans against; every song is in 4/4.
    assert taste.shared("knight/a/1", rows, known) == [("mode", "dorian", ["knight/b/1", "knight/c/1"])]
    assert taste.shared("knight/d/1", rows, known) == []                  # no other Bad to share anything with
    assert taste.shared("knight/z/1", rows, known) == []


def test_a_batch_is_chosen_two_thirds_by_the_patterns_and_a_third_by_lot():
    leans = {"w%d" % index: value for index, value in enumerate([0.1, 0.5, -0.3, 0.4, 0.0, -0.2, 0.3, 0.2, -0.1])}
    best, drawn = taste.choose(leans, 6, "1210-1800")
    assert best == ["w1", "w3", "w6", "w7"] and len(drawn) == 2 and not set(drawn) & set(best)
    assert taste.choose(leans, 6, "1210-1800") == (best, drawn)          # the same lot for the same seed
    assert taste.choose(leans, 20, "x") == (list(leans), [])              # fewer than asked: all of them


def _tool():
    spec = importlib.util.spec_from_file_location("taste_tool", REPO / "tools" / "taste.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _staged(var: Path, track: str, sheet: dict, title: str) -> None:
    folder = var / "studio" / track
    folder.mkdir(parents=True)
    (folder / "sheet.json").write_text(json.dumps(sheet), encoding="utf-8")
    (folder / "track.json").write_text(json.dumps({"title": title}), encoding="utf-8")


def test_the_page_says_the_patterns_and_each_verdict_and_the_ranking_says_a_take_that_does_not_write(tmp_path, monkeypatch, capsys):
    var = _var(tmp_path, [{"verdict": "good", "track": "knight/a-1/1"}, {"verdict": "good", "track": "knight/b-1/1"},
                          {"verdict": "bad", "track": "knight/c-1/1"}, {"verdict": "bad", "track": "knight/d-1/1"}], [])
    _staged(var, "knight/a-1/1", knight_sheet(), "Oath Ride")
    _staged(var, "knight/b-1/1", knight_sheet(), "Banner Ride")
    _staged(var, "knight/c-1/1", knight_sheet(tonic="D minor", metre="3/4"), "Lantern Walk")
    _staged(var, "knight/d-1/1", knight_sheet(tonic="D minor", metre="3/4"), "Cutthroat Round")
    (var / "listen").mkdir()
    tool = _tool()
    assert tool.main(["--var", str(var), "--page"]) == 0
    page = (var / "listen" / "taste.html").read_text(encoding="utf-8")
    assert "What the songs you liked have in common" in page and "mode: dorian: 2 Good, 0 Bad" in page
    assert "metre: 3/4: 0 Good, 2 Bad" in page
    assert "<b>Oath Ride</b>" in page and "(as Banner Ride)" in page and "<b>Cutthroat Round</b>" in page
    assert tool.main(["--var", str(var), "--why", "knight/a-1/1"]) == 0
    assert "mode: dorian, as knight/b-1/1" in capsys.readouterr().out

    def paper(style, word, plan):
        if word == "broken-1/1":
            raise KeyError("broken-1 is not a knight family the plan has")
        return knight_sheet(tonic="D minor" if word == "minor-1/1" else "D dorian")
    monkeypatch.setattr(tool, "paper", paper)
    assert tool.rank("house", ["dorian-1/1", "broken-1/1", "minor-1/1"], var) == 1
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [line["word"] for line in lines] == ["dorian-1/1", "broken-1/1", "minor-1/1"]
    assert lines[0]["lean"] > lines[2]["lean"] and any("dorian" in why for why in lines[0]["why"])
    assert "broken-1 is not a knight family the plan has" in lines[1]["failed"]
