"""House's composer (studio.compose.house) holds its design: over a sample of the planned dark House families, in every dark
mode, every kind of hook and every length of chord, its hook keeps its notes on its chords, says one thing that is its own,
answers itself and is developed; its bass never strikes where its kick does; its chords lie under the hook; and the same
take always writes the same music.

It needs numba, as the other House tests do (studio.house brings the old synthesiser in with it):

    uv run --no-sync --with numba pytest tests/test_compose_house.py
"""
import collections
import random

import pytest

pytest.importorskip("numba")

from freerock.studio import house                                       # noqa: E402
from freerock.studio.compose.house import groove, harmony, material      # noqa: E402

BAR = material.BAR


def palette(fam: house.Family) -> dict:
    return house.grim(house.PALETTES[fam.palette]) if fam.name in house.GRIM else house.PALETTES[fam.palette]


def manner(fam: house.Family) -> str:
    """How a family's hooks are made: a hard song's riff, a calm song's tune, or either (a walk's, a town's, a storm's)."""
    if palette(fam).get("low") and fam.role not in house.CALM_ROLES:
        return "hard"
    return "calm" if fam.role in house.CALM_ROLES else "walk"


@pytest.fixture(scope="module")
def planned():
    """Every planned House family in a dark mode (the new music's rule)."""
    return [fam for fam in house.PLAN if fam.mode in material.DARK]


@pytest.fixture(scope="module")
def sample(planned):
    """Two families of each dark mode, manner of hook and length of chord there is (the same ones every run), and one of
    each hard way of making a riff."""
    groups = collections.defaultdict(list)
    for fam in planned:
        groups[(fam.mode, manner(fam), house.LOOPS[fam.loop][1])].append(fam)
    rng = random.Random(1209)
    out = []
    for key in sorted(groups):
        out += rng.sample(groups[key], min(2, len(groups[key])))
    for way in house.HOOKS_OF[1:]:
        if not any(fam.hook == way for fam in out):
            out.append(next(fam for fam in planned if fam.hook == way))
    return out


@pytest.fixture(scope="module")
def hooks(sample):
    return [(fam, take, material.write_hook(fam, take, palette(fam))) for fam in sample for take in (1, 2)]


def statements(hook: material.Hook, loop: material.Loop):
    """Each statement of each of a hook's two phrases, moved to begin at 0, with the chords of its own bars."""
    for half in ("first", "second"):
        line = hook.phrase(half)
        for start in range(0, material.PHRASE, hook.bars):
            said = [(at - start * BAR, length, step, loud) for at, length, step, loud in line if start * BAR <= at < (start + hook.bars) * BAR]
            yield half, start, said, loop.chords(start, hook.bars)


def test_the_sample_covers_every_dark_mode_every_kind_of_hook_and_every_length_of_chord(sample, hooks):
    assert {fam.mode for fam in sample} == set(material.DARK)
    assert {manner(fam) for fam in sample} == {"hard", "calm", "walk"}
    assert {house.LOOPS[fam.loop][1] for fam in sample} == {1, 2, 4}
    kinds = {hook.kind for _, _, hook in hooks}
    assert {"sung", "riff", "hammer"} <= kinds and len(kinds & set(material.HARD_WAYS)) >= 6, kinds


def test_every_statement_keeps_the_rule(hooks):
    """A note on a beat or longer than an eighth is a note of its chord; any other off the chord passes or turns; no
    awkward interval (`material.faults`). Every statement of both phrases of every hook of the sample: none off."""
    strong = on = 0
    for fam, take, hook in hooks:
        loop = material.Loop(fam)
        for half, start, said, chords in statements(hook, loop):
            assert material.faults(said, chords, loop, span=10, repeats=9) == [], (fam.name, take, half, start)
            for at, length, step, _ in said:
                if material.strong(at, length):
                    strong += 1
                    on += loop.on(chords[at // BAR], step)
    assert strong > 1000 and on == strong


def test_a_hook_says_one_thing_of_its_own(hooks):
    """A hook has a leap of a fourth or more, or a note off the beat held over the next one (a syncopation); a sung hook
    or a riff has three to six pitches and one high point that is not its first note; a hard riff leans on a note."""
    for fam, take, hook in hooks:
        steps = [note[2] for note in hook.statement]
        leap = any(abs(b - a) >= 3 for a, b in zip(steps, steps[1:]))
        syncopated = any(at % 4 and at % 4 + length > 4 for at, length, _, _ in hook.statement)
        assert leap or syncopated, (fam.name, take)
        if hook.kind in ("sung", "riff"):
            assert 3 <= len(set(steps)) <= 6, (fam.name, take, steps)
        if hook.kind == "sung":
            top = max(steps)
            assert steps.count(top) <= 2 and steps[0] != top, (fam.name, take, steps)
        if hook.kind in ("hammer", "line"):
            counted = sorted((steps.count(each) for each in set(steps)), reverse=True)
            assert counted[0] >= 2 * (len(steps) / len(counted)) * 0.75 or counted[0] * 2 >= len(steps), (fam.name, take, counted)


def test_a_tune_answers_itself_and_is_developed(hooks):
    """The answer keeps the hook's first half and comes down to a long note of its chord, the root most often; a sung
    hook's development keeps its call and climbs: never under the hook's high point, over it in most."""
    roots = over = sung = 0
    for fam, take, hook in hooks:
        loop = material.Loop(fam)
        half = hook.bars * BAR // 2
        end = hook.answer[-1]
        chord = loop.chord(material.PHRASE - hook.bars + min(end[0] // BAR, hook.bars - 1))
        assert loop.on(chord, end[2]), (fam.name, take)
        if hook.kind == "sung":
            sung += 1
            first = [note for note in material.fit(hook, hook.statement, loop, material.PHRASE - hook.bars) if note[0] < half]
            assert [(at, length) for at, length, _, _ in hook.answer if at < half] == [(at, length) for at, length, _, _ in first], (fam.name, take)
            assert end[1] >= 4, (fam.name, take)
            roots += (end[2] - chord[0]) % 7 == 0
            assert max(note[2] for note in hook.development) >= max(note[2] for note in hook.statement), (fam.name, take)
            over += max(note[2] for note in hook.development) > max(note[2] for note in hook.statement)
    assert sung >= 10 and roots >= 0.6 * sung and over >= 0.75 * sung, (sung, roots, over)


def test_a_phrase_is_a_loop(hooks):
    """The hook comes round: in the first phrase its first and third statements are the same notes where their chords are
    the same, and the phrase is the same notes every time it is asked for."""
    for fam, take, hook in hooks:
        loop = material.Loop(fam)
        if hook.bars == 2 and loop.chords(0, 2) == loop.chords(4, 2):
            first = [note for note in hook.first if note[0] < 2 * BAR]
            third = [(at - 4 * BAR, length, step, loud) for at, length, step, loud in hook.first if 4 * BAR <= at < 6 * BAR]
            assert first == third, (fam.name, take)
        assert material.phrases(hook, loop) == (hook.first, hook.second)


def test_the_same_take_is_the_same_hook_and_two_takes_differ(sample):
    for fam in sample[::3]:
        once, again = material.write_hook(fam, 1, palette(fam)), material.write_hook(fam, 1, palette(fam))
        assert (once.statement, once.first, once.second) == (again.statement, again.first, again.second), fam.name
        other = material.write_hook(fam, 2, palette(fam), unlike=(once,))
        assert not material.same(other.statement, once.statement), fam.name


def test_the_bass_leaves_the_kick_room_and_leads_into_each_root(planned):
    """For every kick a family has and every way its place's bass goes: no stroke of the bass where the kick strikes, and
    where the next bar has another root, the bar's last note a step or a fifth under it."""
    kicks = {fam.groove for fam in planned}
    for name in sorted(kicks):
        kick = house.KICKS[name]
        for style, figure in sorted(groove.FIGURES.items()):
            laid = groove.against(figure, kick) if kick != (0, 4, 8, 12) else figure
            assert not {step for step, _, _ in laid} & set(kick), (name, style)
    led = 0
    for fam in planned[::7]:
        loop = material.Loop(fam)
        made = groove.groove(fam, 1, palette(fam), random.Random(1))
        for bar in range(loop.turn):
            chord, after = loop.chord(bar), loop.chord(bar + 1)
            notes = groove.bass_bar(loop, made.bass, chord, after, made.floor, True, made.kick)
            assert not {step for step, _, _, _ in notes} & set(made.kick), fam.name
            if after[0] % 7 != chord[0] % 7 and notes and notes[-1][0] >= 10:
                target = groove.bass_root(loop, after, made.floor)
                gap = (notes[-1][2] - target) % 12
                assert gap in (1, 2, 10, 11, 5), (fam.name, bar, notes[-1], target)
                led += 1
    assert led >= 20


def test_chords_lie_under_their_ceiling_and_move_little(planned):
    """A chord's notes lie between its floor and its ceiling (under the hook), and from one chord to the next they move a
    few semitones a note on average, not a leap."""
    moves = []
    for fam in planned[::9]:
        loop = material.Loop(fam)
        before = None
        for bar in range(loop.turn * 2):
            cap = 62 + (bar % 3)
            notes = harmony.voicing(loop, loop.chord(bar), 48, cap, before, 4)
            assert notes and min(notes) >= 48 and max(notes) <= cap, (fam.name, bar, notes)
            assert len(set(notes)) == len(notes)
            if before:
                moves.append(sum(min(abs(note - old) for old in before) for note in notes) / len(notes))
            before = notes
    assert sum(moves) / len(moves) <= 2.0, sum(moves) / len(moves)


# ---------------------------------------------------------------------------------------------------------------------
# Whole sheets, as club's desk writes them (`club.write`) with whichever writer this run has (club.house_composer): the
# composer by default, the old writer with FREEROCK_HOUSE_COMPOSER=old, where the tests that measure what it got wrong fail.
# ---------------------------------------------------------------------------------------------------------------------
from freerock.studio import club                       # noqa: E402

TWINS = ("bass harsh",)                 # the twin the desk stacks on a long drop's bass from its half (club.harsher)


def written(fam: house.Family, take: int) -> club.Heard:
    """What the writer itself wrote, before the desk plays it (the desk ties a House lead's notes for its slides)."""
    with house.at(fam.bpm):
        if club.house_composer() == "compose":
            from freerock.studio.compose import house as composer
            return composer.write(fam, take).heard()
        return club.listen(house.Take(fam, take))


@pytest.fixture(scope="module")
def sheets(sample):
    return [(fam, club.write(fam.name, 1)) for fam in sample]


def layout(sheet) -> list:
    """(the section, the bar of it) for every bar of a sheet."""
    return [(section, inside) for section in sheet.form for inside in range(section["bars"])]


def own(name: str) -> bool:
    """Whether a part is the writer's own (not a twin the desk stacks on the bass at a drop's half)."""
    return not name.startswith(TWINS)


def energy(sheet) -> list[float]:
    """How much is going on in each bar: over every part (each drum its own), the loudest note sounding in it."""
    bars = layout(sheet)
    out = [0.0] * len(bars)
    for channel, parts in sheet.parts.items():
        for name, part in parts.items():
            if not own(name):
                continue
            loudest: dict[int, float] = {}
            for note in part.notes:
                first = int(note.start // 4.0)
                last = first if channel == "drums" else int((note.start + max(note.length, 0.01) - 1e-6) // 4.0)
                for bar in range(first, min(last, len(bars) - 1) + 1):
                    loudest[bar] = max(loudest.get(bar, 0.0), note.loud)
            for bar, loud in loudest.items():
                out[bar] += loud
    return out


def test_the_writer_is_chosen_and_says_so(monkeypatch):
    """The composer writes House unless FREEROCK_HOUSE_COMPOSER says the old writer; a sheet says which wrote it."""
    assert club.HOUSE_COMPOSER == "compose"
    monkeypatch.setenv("FREEROCK_HOUSE_COMPOSER", "old")
    assert club.write("haunted-04", 1).about["writer"] == {"name": "old", "edition": 0}
    monkeypatch.delenv("FREEROCK_HOUSE_COMPOSER")
    sheet = club.write("haunted-04", 1)
    assert sheet.about["writer"]["name"] == "compose" and sheet.about["writer"]["edition"] >= 1
    assert "studio.compose.house" in sheet.history[-1]["why"]
    monkeypatch.setenv("FREEROCK_HOUSE_COMPOSER", "neither")
    with pytest.raises(ValueError):
        club.write("haunted-04", 1)


def test_the_hooks_strong_notes_are_on_their_chords_in_every_part_of_the_story(sample):
    """As the writer wrote it, in every part of the story of every take of the sample that has eight strong notes of lead
    or more, at least 95 in 100 of the lead's notes on a beat or longer than an eighth are notes of the chord of their bar."""
    for fam in sample:
        loop = material.Loop(fam)
        steps = {loop.pitch(step) % 12: step % 7 for step in range(7)}
        heard = written(fam, 1)
        sections = []
        first = 0
        for story, count in fam.story:
            sections.append((story, first, count))
            first += count
        beat = 60.0 / fam.bpm
        tally: dict[tuple[str, int], list[int]] = {}
        for (channel, _, _), notes in heard.notes.items():
            if channel != "lead":
                continue
            for at, length, pitch, *_ in notes:
                sixteenth = int(round(at / beat * 4.0))
                bar = sixteenth // BAR
                story, start, _ = next(each for each in sections if each[1] <= bar < each[1] + each[2])
                if sixteenth % 4 and length / beat * 4.0 <= 2.05:
                    continue
                on = int(round(pitch)) % 12 in steps and loop.on(loop.chord(bar - start), steps[int(round(pitch)) % 12])
                row = tally.setdefault((story, start), [0, 0])
                row[0] += on
                row[1] += 1
        for (story, start), (on, count) in tally.items():
            if count >= 8:
                assert on >= 0.95 * count, "%s: its %s at bar %d has %d of %d strong notes on their chords" % (fam.name, story, start + 1, on, count)


def test_the_bass_never_strikes_with_the_kick_down_low(sheets):
    """The bass leaves the kick room: no note of it under G3 begins where the kick strikes (the old writer's driving and
    syncopated basses struck the beat with a four on the floor, and its rolling one struck between the strokes of
    another kick than the four)."""
    struck = 0
    for fam, sheet in sheets:
        kicks = {int(round(note.start * 8.0)) for name, part in sheet.parts["drums"].items() if name in club.KICKS for note in part.notes}
        for name, part in sheet.parts["bass"].items():
            struck += sum(1 for note in part.notes if note.pitch < 55 and int(round(note.start * 8.0)) in kicks)
    assert struck == 0, struck


def test_no_layer_plays_the_same_bar_more_than_sixteen_bars_running(sheets):
    """Every part of every sheet (each drum its own) changes something at least every sixteen bars: its strokes on the
    32nd grid and their pitches. (The old writer's clap and snare stood 36 to 60 bars the same.)"""
    for fam, sheet in sheets:
        bars = len(layout(sheet))
        for channel, parts in sheet.parts.items():
            for name, part in parts.items():
                if not own(name):
                    continue
                content: dict[int, set] = {}
                for note in part.notes:
                    at = int(round(note.start * 8.0))
                    content.setdefault(at // 32, set()).add((at % 32, note.pitch if channel != "drums" else 0))
                run, before, longest = 0, None, 0
                for bar in range(bars):
                    here = frozenset(content.get(bar, ()))
                    run = run + 1 if here and here == before else (1 if here else 0)
                    before = here
                    longest = max(longest, run)
                assert longest <= 16, "%s: its %s %s plays one bar %d bars running" % (fam.name, channel, name, longest)


def test_a_breakdown_has_no_kick_and_space(sheets):
    """The second theme of a song that is not a fight is the breakdown: no kick, the pad and the hook (or its
    development) in it, three parts with a pitch at the most in its first eight bars, and no bass in its first half."""
    seen = 0
    for fam, sheet in sheets:
        for section in sheet.form:
            if not section.get("breakdown"):
                continue
            seen += 1
            a, b = section["first"] * 4.0, (section["first"] + section["bars"]) * 4.0
            first8, half = a + min(8, section["bars"]) * 4.0, a + section["bars"] * 2.0
            kicks = [note for name, part in sheet.parts["drums"].items() if name in club.KICKS for note in part.notes if a - 0.05 <= note.start < b - 0.05]
            assert not kicks, fam.name
            sounding = {(channel, name) for channel in ("lead", "rhythm", "texture", "bass") for name, part in sheet.parts.get(channel, {}).items()
                        if own(name) and any(a - 0.05 <= note.start < first8 - 0.05 for note in part.notes)}
            assert {channel for channel, _ in sounding} >= {"lead", "texture"} and len(sounding) <= 3, (fam.name, sounding)
            assert not any(a - 0.05 <= note.start < half - 0.05 for part in sheet.parts["bass"].values() for note in part.notes), fam.name
    assert seen >= 10


def test_the_last_drop_has_every_layer(sheets):
    """The last drop has the kick (where the family has one), the backbeat, the hats, the bass, the chords, the pad and
    the hook in its big voice."""
    for fam, sheet in sheets:
        last = [section for section in sheet.form if section["story"] == "moment"][-1]
        a, b = last["first"] * 4.0, (last["first"] + last["bars"]) * 4.0
        drums = {name for name, part in sheet.parts["drums"].items() if any(a <= note.start < b for note in part.notes)}
        if house.KICKS[fam.groove]:
            assert drums & set(club.KICKS), fam.name
        assert drums & {"clap", "snare", "snare2", "rim", "snap"} and drums & {"hat", "open"}, (fam.name, drums)
        for channel in ("bass", "rhythm", "texture", "lead"):
            assert any(own(name) and any(a <= note.start < b for note in part.notes) for name, part in sheet.parts.get(channel, {}).items()), (fam.name, channel)


def test_the_arc_rises_to_one_moment(sheets):
    """One curve: the eight bars with the most going on are in the last drop; the last drop has more going on than the
    first; the first theme less than the first drop; a breakdown little against the last drop."""
    for fam, sheet in sheets:
        level = energy(sheet)
        windows = [(sum(level[k:k + 8]), k) for k in range(len(level) - 7)]
        _, at = max(windows)
        last = [section for section in sheet.form if section["story"] == "moment"][-1]
        assert last["first"] <= at + 4 < last["first"] + last["bars"], (fam.name, at)
        mean = lambda section: sum(level[section["first"]:section["first"] + section["bars"]]) / section["bars"]      # noqa: E731
        drops = [section for section in sheet.form if section["story"] == "moment"]
        if len(drops) > 1:
            assert mean(drops[-1]) >= 1.02 * mean(drops[0]), (fam.name, mean(drops[-1]), mean(drops[0]))
        theme = next(section for section in sheet.form if section["story"] == "theme")
        assert mean(theme) < mean(drops[0]), fam.name
        for section in sheet.form:
            if section.get("breakdown"):
                assert mean(section) < 0.6 * mean(drops[-1]), fam.name


def test_the_harmony_lies_under_the_hook(sheets):
    """The pad and the chords never sound over the hook: no note of theirs is higher than a note of the hook's soft or big
    voice sounding at the same time (the second synth doubles the hook an octave away: it is not what they lie under; and a
    tune sung in the bass's register, under E3, has the chords over it). (The old writer voiced its pads from C3 to A4 and
    its chords from G3 to E5 whatever the tune did.)"""
    import bisect
    over = checked = 0
    for fam, sheet in sheets:
        heard = written(fam, 1)
        roles = club.parts_of_the_lead(heard, _sections(fam), outside=bool(fam.hook))
        hook = sorted((note for (channel, table, sound), notes in heard.notes.items() if channel == "lead" and roles.get((table, sound)) != "late"
                       for note in notes), key=lambda note: note[0])
        starts = [note[0] for note in hook]
        for (channel, _, _), notes in heard.notes.items():
            if channel not in ("texture", "rhythm"):
                continue
            for at, length, pitch, *_ in notes:
                end = at + length
                index = bisect.bisect_left(starts, end)
                near = [each for each in hook[max(0, index - 64):index] if each[0] < end - 0.02 and each[0] + each[1] > at + 0.02 and each[2] >= 52]
                if near:
                    checked += 1
                    over += pitch > min(each[2] for each in near)
    assert checked > 1000 and over == 0, (over, checked)


def test_the_same_take_is_the_same_sheet_and_two_takes_differ(sample):
    def drop(sheet):
        first = [section for section in sheet.form if section["story"] == "moment"][0]
        a, b = first["first"] * 4.0, (first["first"] + first["bars"]) * 4.0
        return sorted((round(note.start - a, 3), note.pitch) for part in sheet.parts["lead"].values() for note in part.notes if a <= note.start < b)
    for fam in sample[::4]:
        once, again = club.write(fam.name, 1), club.write(fam.name, 1)
        assert once.form == again.form and once.about == again.about and once.airs == again.airs, fam.name
        assert {channel: {name: [(n.start, n.length, n.pitch, n.loud) for n in part.notes] for name, part in parts.items()} for channel, parts in once.parts.items()} == \
            {channel: {name: [(n.start, n.length, n.pitch, n.loud) for n in part.notes] for name, part in parts.items()} for channel, parts in again.parts.items()}, fam.name
        other = club.write(fam.name, 2)
        assert drop(other) != drop(once), fam.name


def test_nothing_is_folded_or_swapped_after_it_is_written(sheets):
    """Every line is in its player's reach as written: the desk's folding (`club.reached`) leaves every note where it is,
    and a dub chord already has its third (`club.with_thirds` changes nothing)."""
    for fam, sheet in sheets:
        heard = written(fam, 1)
        roles = club.parts_of_the_lead(heard, [(story, first, count) for story, first, count in _sections(fam)], outside=bool(fam.hook))
        act = sheet.about["sounds"]
        for (channel, table, sound), notes in heard.notes.items():
            role = roles.get((table, sound), "") if channel == "lead" else ""
            instrument = club.played(table, sound, act, fam.seed * 7 + 1, role)
            moved = [pitch for _, _, pitch, *_ in notes if club.reached(instrument, int(round(pitch))) != int(round(pitch))]
            assert not moved, (fam.name, channel, sound, instrument, moved[:5])
        scale = {material.Loop(fam).pitch(step) % 12 for step in range(7)}
        for (channel, table, sound), notes in heard.notes.items():
            if club.played(table, sound, act, fam.seed * 7 + 1) in club.THIRDS:
                from freerock.studio.score import Note
                beat = 60.0 / fam.bpm
                laid = [Note(at / beat, length / beat, int(round(pitch)), loud) for at, length, pitch, loud, *_ in notes]
                assert [note.pitch for note in club.with_thirds([Note(n.start, n.length, n.pitch, n.loud) for n in laid], scale)] == [note.pitch for note in laid], fam.name


def _sections(fam: house.Family) -> list[tuple[str, int, int]]:
    out, first = [], 0
    for story, count in fam.story:
        out.append((story, first, count))
        first += count
    return out


def test_a_calm_song_stays_calm(planned):
    """An inn's, a camp's or a night's song has no roll into its moment, no second synth over its tune, no ride, and its
    pad begins it and is the last to leave."""
    calm = [fam for fam in planned if fam.role in house.CALM_ROLES][::5]
    assert len(calm) >= 10
    for fam in calm:
        sheet = club.write(fam.name, 1)
        roles = club.parts_of_the_lead(club.heard_from(sheet), _sections(fam), outside=bool(fam.hook))
        assert "late" not in roles.values(), fam.name
        assert "ride" not in sheet.parts["drums"] or "ride" in house.PALETTES[fam.palette]["perc"], fam.name
        for section in sheet.form:
            if section["story"] == "rise":
                a, b = section["first"] * 4.0, (section["first"] + section["bars"]) * 4.0
                rolled = [note for name in ("snare", "clap", "crack") if name in sheet.parts["drums"] for note in sheet.parts["drums"][name].notes if a <= note.start < b]
                assert not rolled, fam.name
        pad = [note for part in sheet.parts["texture"].values() for note in part.notes]
        firsts = {channel: min((note.start for part in parts.values() for note in part.notes), default=1e9) for channel, parts in sheet.parts.items()}
        assert min(note.start for note in pad) == min(firsts.values()), fam.name


def test_every_planned_dark_family_is_written(planned):
    """Every planned dark House family's first take (276: 236 and the forty dark families of 2026-12-10, written where too
    few songs fit the places played in), and the second and third of every fifth, written whole without a fault (about
    forty seconds)."""
    for index, fam in enumerate(planned):
        for take in ((1, 2, 3) if index % 5 == 0 else (1,)):
            sheet = club.write(fam.name, take)
            assert sheet.parts["lead"] and sheet.parts["bass"] and sheet.parts["drums"], (fam.name, take)
