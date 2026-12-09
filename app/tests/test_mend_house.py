"""House's mends of 2026-12-04, after the audit of the code: a phrase outside the drops is written for the chords it
lands on, a lead off its chords is a problem that is said, a calm song's desk has no hard song's lift on its lead and
its chords, and a "line" riff can be drawn from any number.

Everything here is on paper but one short take, which is played for `house.measure` to hear. It needs numba, as
tests/test_studio_house.py does:

    uv run --no-sync --with numba pytest tests/test_mend_house.py
"""
import hashlib
import random

import pytest

pytest.importorskip("numba")

from freerock import studio                                    # noqa: E402
from freerock.studio import club, house, sounds                # noqa: E402

SHORT = (2, 4, 2, 4, 2)        # the five parts of the story, in bars
# The sheets read here: every twelfth family of the plan, its three takes in turn, and one of every way a hard riff is made.
SAMPLE = tuple((fam.name, 1 + index % 3) for index, fam in enumerate(house.PLAN[::12])) + tuple(
    (next(fam.name for fam in house.PLAN if fam.hook == hook), 1) for hook in house.HOOKS_OF if hook)


def _kind(fam: house.Family, take: house.Take) -> str:
    """How a take's tune is made: sung, a riff's cell, or a hard song's riff."""
    if take.palette.get("low") and fam.role not in house.CALM_ROLES:
        return "hard"
    return "riff" if take.tune.riff else "sung"


def _own(take: house.Take, count: int = 4) -> float:
    """The least, of a tune's first `count` phrases of two bars, of how much of each is on the chords it was written over (by length)."""
    tune, changes = take.tune, take.changes
    phrases = [[note for note in tune.notes if 32 * index <= note.at < 32 * index + 32] for index in range(count)]
    return min(sum(note.length * changes.within(changes.chord(int(note.at // 16)), note.degree) for note in notes) / sum(note.length for note in notes) for notes in phrases)


def _lead(sheet) -> list[tuple[float, float, float]]:
    return [(note.start, note.length, note.pitch) for part in sheet.parts["lead"].values() for note in part.notes]


def _sections(sheet) -> list[tuple[str, int, int]]:
    return [(section["story"], section["first"], section["bars"]) for section in sheet.form]


@pytest.fixture(scope="module")
def sheets():
    """The sample's sheets, written once by the writer these mends were made to (house.Take: FREEROCK_HOUSE_COMPOSER=old, as
    the `old_house_writer` fixture has it): (family, the take as the writer has it, its sheet)."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("FREEROCK_HOUSE_COMPOSER", "old")
        return [(house.family(name), house.Take(house.family(name), take), club.write(name, take)) for name, take in SAMPLE]


def test_a_phrase_is_written_for_the_bars_it_is_laid_on():
    """(The audit: a theme laid the tune's phrases one every four bars, and the loop went round under them: 3,140 of 4,974
    bars of theme lead sounded over a chord other than the one they were written over.) Each of a tune's first four
    phrases can be asked for over any two bars: itself where the chords are its own, and otherwise the same strokes on
    the chords that are there."""
    kinds = set()
    for at, fam in enumerate(house.PLAN):
        for number in house.TAKES if fam.hook else (1 + at % 3,):          # (every family, its takes in turn; all three of those whose riff is made one of the six other ways)
            take = house.Take(fam, number)
            tune, changes = take.tune, take.changes
            kinds.add(_kind(fam, take))
            for index in range(4):
                own = [(note.at - 32 * index, note.length, note.degree, note.loud, note.voice) for note in tune.notes if 32 * index <= note.at < 32 * index + 32]
                for bar in range(0, changes.turn, 2):
                    said = tune.phrase(index, bar)
                    where = "%s/%d, phrase %d over bar %d" % (fam.name, number, index, bar)
                    chords = [changes.chord(bar + k) for k in (0, 1)]
                    if chords == [changes.chord(2 * index + k) for k in (0, 1)]:
                        assert [(note.at, note.length, note.degree, note.loud, note.voice) for note in said] == own, where + ": over its own chords it is the tune's"
                        continue
                    assert [note.at for note in said] == [each[0] for each in own], where + ": the same strokes"
                    for note, (_, _, degree, _, _) in zip(said, own):
                        chord = chords[int(note.at // 16)]
                        if _kind(fam, take) == "hard":
                            # A hard riff is steps over its chord's root: the same steps over the root that sounds (a note held at the edge of the tune's range aside).
                            over, was = note.degree - tune._step(bar, note.at, 0), degree - tune._step(2 * index, note.at, 0)
                            assert over == was or {note.degree, degree} & {tune.low - 3, tune.high + 3}, where + ": %d over the root, %d as written" % (over, was)
                        elif tune._strong(note.at, note.length) or (_kind(fam, take) == "riff" and index != 2):
                            # A singing hook's strong notes, and every note of a riff's cell, are notes of the chord.
                            assert changes.within(chord, note.degree), where + ": a note off the chord at %s" % note.at
    assert kinds == {"sung", "riff", "hard"}


def test_the_lead_is_on_its_chords_outside_the_drops_as_often_as_in_them(sheets):
    """(The audit, all 828 planned takes written out: a theme's lead on the chord under it 53% of the time and its strong
    notes 56%, against 83% and 94% in the drops; an opening's 71% and 74%.) By the sheet, in every part of the story that
    has the lead: no take's theme, opening, close or rise is as much as eight points less on its chords than the least
    of the tune's phrases it says is on the chords it was written over (as themes were laid, 483 of 824 takes' themes
    were ten points under or more; the furthest under now is four); a singing hook's and a riff cell's strong notes are
    on the chord in every opening, theme and close; nothing is a problem to `house.lead_problems`; and over the sample
    each kind of tune is on its chords outside the drops no more than three points less often than in them."""
    pooled: dict[tuple[str, str], list[float]] = {}
    judged = set()
    for fam, take, sheet in sheets:
        fit = house.lead_fit(fam, _sections(sheet), _lead(sheet))
        kind, name = _kind(fam, take), "%s/%d" % (fam.name, take.take)
        assert "moment" in fit and fit["moment"]["least"] is not None, name
        for story, each in fit.items():
            row = pooled.setdefault((kind, story if story in ("moment", "rise") else "outside"), [0.0, 0.0, 0.0, 0.0])
            strong = each["strong"] is not None
            row[0] += each["on"] * each["beats"]
            row[1] += each["beats"]
            row[2] += each["strong"] * each["beats"] if strong else 0.0
            row[3] += each["beats"] if strong else 0.0
            if story == "moment" or each["pedal"]:
                continue
            if each["beats"] >= house.LEAD_BEATS:
                # (An opening, a theme and a close say the tune's first four phrases; a rise says all eight.)
                judged.add(story)
                own = _own(take, 8 if story == "rise" else 4)
                assert each["on"] >= own - 0.08, "%s: its %s is %.0f%% on its chords, the least of its tune's phrases %.0f%%" % (name, story, 100 * each["on"], 100 * own)
            if kind != "hard" and strong and story in ("open", "theme", "close"):
                assert each["strong"] == pytest.approx(1.0), "%s: a strong note of its %s is off the chord (%.0f%% on it)" % (name, story, 100 * each["strong"])
        _, problems = house.lead_problems(sheet.about["meta"], _lead(sheet))
        assert problems == [], name
    assert judged >= {"theme", "close", "rise"}
    for kind in ("sung", "riff", "hard"):
        outside, drops = pooled[(kind, "outside")], pooled[(kind, "moment")]
        assert outside[1] > 200.0 and drops[1] > 1000.0, kind
        assert outside[0] / outside[1] >= drops[0] / drops[1] - 0.03, "%s tunes: %.0f%% on the chord outside the drops, %.0f%% in them" % (
            kind, 100 * outside[0] / outside[1], 100 * drops[0] / drops[1])
        assert outside[2] / outside[3] >= drops[2] / drops[3] - 0.03, "%s tunes' strong notes: %.0f%% on the chord outside the drops, %.0f%% in them" % (
            kind, 100 * outside[2] / outside[3], 100 * drops[2] / drops[3])


def test_a_theme_laid_over_other_bars_is_a_problem_that_is_said(sheets, old_house_writer):
    """(`house.measure` heard only whether the last drop was in the key, so nothing saw the fault.) The same lead with
    its themes' notes two bars late, each phrase over the chord after its own, as the writer laid them: said."""
    fam, _, sheet = next(each for each in sheets if house.LOOPS[each[0].loop][1] == 2 and len(set(house.LOOPS[each[0].loop][2])) == 4 and not each[0].hard)
    themes = [(first * 4.0, (first + count) * 4.0) for story, first, count in _sections(sheet) if story == "theme"]
    late = [(start + 8.0 if any(a <= start + 0.05 < b - 8.0 for a, b in themes) else start, length, pitch) for start, length, pitch in _lead(sheet)]
    found, problems = house.lead_problems(sheet.about["meta"], late)
    assert len(problems) == 1 and problems[0].startswith("the lead is off its chords in the theme"), problems
    fit, was = house.lead_fit(fam, _sections(sheet), late), house.lead_fit(fam, _sections(sheet), _lead(sheet))
    assert fit["theme"]["on"] < was["theme"]["on"] - 0.2 and fit["moment"] == was["moment"] and found["theme"] == round(fit["theme"]["on"], 3)
    # One note hammered through a hard song's rise is not a phrase over chords: it is not judged.
    hard = next(each for each in house.PLAN if house.Take(each, 1).scene and house.Take(each, 1).scene["rise"] == "hammer")
    written = club.write(hard.name, 1)
    rise = house.lead_fit(hard, _sections(written), _lead(written))["rise"]
    assert rise["pedal"] and house.lead_problems(written.about["meta"], _lead(written))[1] == []


def test_measure_says_a_lead_off_its_chords(tmp_path):
    """`house.measure`, given the lead as it is written, has it among what it found and what is wrong."""
    house.stage("pastoral-01", 1, tmp_path, SHORT)
    meta, parts = studio.read_track(tmp_path / "pastoral-01" / "1")
    fam = house.family("pastoral-01")
    changes = house.Changes(fam)
    first = {section["story"]: sum(each["bars"] for each in meta["sections"][:index]) for index, section in enumerate(meta["sections"])}

    def quarters(story: str, bars: int, over: int) -> list[tuple[float, float, float]]:
        """A lead of quarter notes through a part of the story: `over` steps of the scale above the root of each bar's chord."""
        return [(4.0 * (first[story] + bar) + beat, 0.9, float(changes.pitch(changes.chord(bar)[0] + over, 5))) for bar in range(bars) for beat in range(4)]
    drop = quarters("moment", 4, 0)
    found = house.measure(meta, parts, lead=drop + quarters("theme", 4, 0))
    assert found["lead_on_chord"] == {"moment": 1.0, "theme": 1.0} and not any("chords" in problem for problem in found["problems"])
    found = house.measure(meta, parts, lead=drop + quarters("theme", 4, 1))          # (every note the step over its chord's root)
    assert found["lead_on_chord"] == {"moment": 1.0, "theme": 0.0}
    assert [problem for problem in found["problems"] if "chords" in problem] == ["the lead is off its chords in the theme: 0% of it on the chord under it, and the least of its drops' phrases 100%"]
    assert "lead_on_chord" not in house.measure(meta, parts)


def test_a_calm_songs_desk_has_no_hard_songs_lift_on_its_lead_and_its_chords():
    """(The audit: the desk asked whether a song was calm before it made its kick, its hats and its stabs a hard act's,
    and did not ask before it lifted the lead and the chords: six driven acts' calm songs, 105 planned takes, had a hard
    song's lift on both.) A calm song's act's drive is the drums' and the bass's alone."""
    plain = {channel: sounds.bus(channel, style="house") for channel in ("rhythm", "lead")}
    calm = [(fam, take, club.act_of(fam, take)) for fam in house.PLAN if fam.role in house.CALM_ROLES for take in house.TAKES]
    driven = [(fam, take, act) for fam, take, act in calm if act and club.ACTS[act].drive]
    assert len(driven) >= 105 and len({act for _, _, act in driven}) >= 6
    for fam, take, act in driven:
        about = {"sounds": act, "calm": True}
        undriven = {"sounds": "", "calm": True}
        assert club.bus_of("lead", about) == plain["lead"] and club.bus_of("rhythm", about) == plain["rhythm"], "%s/%d (%s)" % (fam.name, take, act)
        assert club.bus_of("drums", about) != club.bus_of("drums", undriven) and club.bus_of("bass", about) != club.bus_of("bass", undriven), act
    # The sheet itself says which it is (night-12's first take is cellar's, a driven act's), and a hard song's desk is as it was.
    about = club.write("night-12", 1).about
    assert about["calm"] and club.ACTS[about["sounds"]].drive and club.bus_of("lead", about) == plain["lead"]
    hard = next(fam for fam in house.PLAN if fam.hard and fam.act and club.ACTS[fam.act].drive)
    loud = {"sounds": hard.act, "calm": False}
    assert len(club.bus_of("lead", loud)) == len(plain["lead"]) + 3 and len(club.bus_of("rhythm", loud)) == len(plain["rhythm"]) + 2
    assert all(club.bus_of(channel, {"sounds": "", "calm": False}) == club.bus_of(channel, {"sounds": "", "calm": True}) for channel in ("drums", "bass", "rhythm", "lead", "texture"))


def test_a_line_riff_is_drawn_from_any_number():
    """(The audit: a "line" riff slides between four of its pairs of neighbouring strokes, and ten strokes of sixteen
    with every gap a single step have three: 11 of 4,000 numbers raised, so that a new song could fail to be written.)
    Those are written, sliding between what they have; the others are drawn as they were."""
    changes = house.Changes(next(fam for fam in house.PLAN if fam.hook == "line"))

    def drawn(number: int) -> str:
        tune = house.Tune(changes, random.Random(number), home=55, riff=True, hammer=True, hook="line")
        assert len(tune.idea) in (20, 22, 24, 26) and tune.notes == tune.first + tune.second
        return hashlib.sha1(repr([(note.at, note.length, note.degree, note.loud, note.voice) for note in tune.notes]).encode("utf-8")).hexdigest()[:16]
    for number in (273, 656, 763, 1154, 2031, 2277, 2434, 3057, 3165, 3291, 3314):          # (the eleven of the first 4,000 that raised)
        drawn(number)
    for number in range(400):
        drawn(number)
    # (As these were drawn before the mend.)
    assert [drawn(number) for number in (0, 1, 2)] == ["1b06d904abd46dd8", "a8be5d845067cad6", "d12e06bff580e7c9"]
