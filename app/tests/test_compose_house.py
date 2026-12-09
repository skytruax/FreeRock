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
