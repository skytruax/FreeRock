"""The composer (studio.compose) holds its design: over a sample of the planned families of both styles, in every allowed
metre and dark mode, its tunes are periods whose long notes sit on the chord, its motif is said interval for interval, the
line under a tune never crosses it or rubs against it, the bass strikes with the kick, and the same take always writes
the same music."""
import collections
import random

import pytest

from freerock.studio import build
from freerock.studio.compose import accompany, material, song

ALLOWED = {"knight": ("4/4",), "warcraft": ("4/4", "6/8", "3/4")}
EPS = 1e-6


@pytest.fixture(scope="module")
def planned():
    """Every planned family in a dark mode and an allowed metre (the new music's rule)."""
    return [fam for fam, _ in build.plan() if fam.key.mode in material.DARK and fam.metre in ALLOWED[fam.character.style]]


@pytest.fixture(scope="module")
def sample(planned):
    """Two families of each style, metre, mode and length of theme there is (the same ones every run)."""
    groups = collections.defaultdict(list)
    for fam in planned:
        groups[(fam.character.style, fam.metre, fam.key.mode, fam.period)].append(fam)
    rng = random.Random(1204)
    out = []
    for key in sorted(groups):
        out += rng.sample(groups[key], min(2, len(groups[key])))
    return out


@pytest.fixture(scope="module")
def written(sample):
    return [(fam, song.Material(fam, 1)) for fam in sample]


def themes(written):
    for fam, made in written:
        for whose in ("first", "second"):
            yield fam, made, whose, made.theme(whose), made.chords[whose]


def test_the_sample_covers_both_styles_every_allowed_metre_and_every_dark_mode(sample):
    assert {fam.character.style for fam in sample} == {"knight", "warcraft"}
    assert {fam.metre for fam in sample if fam.character.style == "warcraft"} == {"4/4", "6/8", "3/4"}
    assert {fam.key.mode for fam in sample} == set(material.DARK)
    assert {fam.period for fam in sample} == {8, 16}


def test_every_tune_has_no_fault(written):
    for fam, made, whose, theme, chords in themes(written):
        assert material.faults(theme.notes, chords, theme.beats, made.scale, fam.metre) == [], (fam.name, whose)


def test_long_and_strong_notes_are_on_the_chord_and_the_rest_pass_or_turn(written):
    """The classical rule: a note longer than a beat, or on a strong beat, is on the chord (or an appoggiatura resolving by
    step at once); a note off the chord on a weak beat, a beat or less, is a passing note or a neighbour; and no note is
    said three times running. Counted over every theme: none off."""
    off = weak = 0
    for fam, made, whose, theme, chords in themes(written):
        notes = theme.notes
        steps = [note[2] for note in notes]
        ons = [note[2] % 7 in material.tones(material.chord_under(chords, theme.beats, note[0])) for note in notes]
        for index, (start, length, step, _) in enumerate(notes):
            if index >= 2:
                assert not steps[index - 2] == steps[index - 1] == step, (fam.name, whose, start)
            if ons[index]:
                continue
            if material.must_be_on(start, length, theme.beats, fam.metre):
                after = notes[index + 1]
                resolves = abs(after[0] - (start + length)) < EPS and abs(after[2] - step) == 1 and ons[index + 1]
                off += not resolves
            else:
                weak += 1
                assert length <= 1.0 + EPS and material.figure_ok(steps, ons, index), (fam.name, whose, start)
    assert off == 0
    assert weak > 0                                                                  # (the tunes do pass and turn)


def test_most_of_a_tune_moves_by_step(written):
    """Most moves are steps: the share over all the sample's themes between a half and three quarters (the old writer's
    long notes were forced onto the chord with nothing between them, a bugle call), and no theme under a third."""
    shares = [material.step_share(theme.notes) for _, _, _, theme, _ in themes(written)]
    overall = sum(shares) / len(shares)
    assert 0.5 <= overall <= 0.75, overall
    assert min(shares) >= 0.33, min(shares)


def test_a_theme_is_a_period_that_breathes_at_its_half_and_comes_home_to_the_key_note(written):
    for fam, made, whose, theme, chords in themes(written):
        units = {what: (start, start + long) for what, start, long in theme.units}
        assert [what for what, _, _ in theme.units][:6] == ["motif", "answer", "sequence", "half close", "return", "high point"]
        # The half close: a long note of the chord that is not the key note, and then a breath before the second half.
        half = [note for note in theme.notes if units["half close"][0] - EPS <= note[0] < units["half close"][1] - EPS]
        last = half[-1]
        assert last[2] % 7 != 0 and last[2] % 7 in material.tones(material.chord_under(chords, theme.beats, last[0])), (fam.name, whose)
        assert last[0] + last[1] < units["half close"][1] - EPS, (fam.name, whose)
        # Home: the key note on the first beat of the last bar, held, and then a breath.
        home = theme.notes[-1]
        assert home[2] % 7 == 0 and abs(home[0] - (theme.bars - 1) * theme.beats) < EPS, (fam.name, whose)
        assert home[1] >= theme.beats * 0.6 and home[0] + home[1] < theme.bars * theme.beats - EPS, (fam.name, whose)
        # One high point, late: the highest note, once, in the high point's unit, on a note of a beat or more.
        tops = [note for note in theme.notes if note[2] == theme.high]
        assert len(tops) == 1 and units["high point"][0] - EPS <= tops[0][0] < units["high point"][1] - EPS and tops[0][1] >= 1.0 - EPS, \
            (fam.name, whose)
        assert theme.high - theme.low <= material.WIDE, (fam.name, whose)


def test_the_motif_is_said_three_times_interval_for_interval_over_its_chords(written):
    for fam, made, whose, theme, chords in themes(written):
        motif = theme.motif
        for first, last in theme.statements():
            said = [note for note in theme.notes if first - EPS <= note[0] < last - EPS]
            assert [round(note[0] - first, 4) for note in said] == [round(on, 4) for on, _ in motif.cell], (fam.name, whose, first)
            for note, shape in zip(said, motif.shape):
                root = material.chord_under(chords, theme.beats, note[0]).root
                assert (note[2] - root - shape) % 7 == 0, (fam.name, whose, first)
            # Within each bar the intervals are the motif's own.
            for a, b, shape_a, shape_b in zip(said, said[1:], motif.shape, motif.shape[1:]):
                if int(a[0] / theme.beats + EPS) == int(b[0] / theme.beats + EPS):
                    assert b[2] - a[2] == shape_b - shape_a, (fam.name, whose, first)


def test_the_second_theme_is_another_tune_of_the_same_song(written):
    for fam, made in written:
        first, second = made.first, made.second
        assert first.motif.cell != second.motif.cell, fam.name
        assert first.rhythms["drive"] == second.rhythms["drive"], fam.name                # the cadence figure they share
        assert abs(material.middle(first) - material.middle(second)) >= 2.0, fam.name      # another register


def test_the_line_under_a_tune_never_crosses_it_or_rubs_against_a_note_it_holds(written):
    for fam, made, whose, theme, chords in themes(written):
        line = made.under[whose]
        assert line, (fam.name, whose)
        assert material.counter_faults(theme, line, chords, made.scale, fam.metre) == [], (fam.name, whose)


def test_the_line_under_a_tune_moves_where_the_tune_holds(written):
    """Where the tune holds a note of two beats or more, or rests a beat, the line under it moves more often than not."""
    moved = held = 0
    for fam, made, whose, theme, chords in themes(written):
        line = made.under[whose]
        for start, length, step, _ in theme.notes:
            if length < 2.0 - EPS:
                continue
            held += 1
            moved += any(start + EPS < note[0] < start + length - EPS for note in line)
    assert moved >= 0.5 * held, (moved, held)


def test_the_same_take_writes_the_same_material_and_two_takes_differ_in_motif(sample):
    for fam in sample[::4]:
        once, again, other = song.Material(fam, 1), song.Material(fam, 1), song.Material(fam, 2)
        assert once.first.notes == again.first.notes and once.second.notes == again.second.notes and once.under == again.under, fam.name
        assert once.first.motif != other.first.motif, fam.name


def test_the_bass_has_the_root_on_the_bar_and_strikes_with_every_kick(written):
    for fam, made in written:
        chords = made.chords["first"]
        for where in ("down", "two", "rock", "drive", "pump"):
            kicks = accompany.kicks(where, fam.beats, fam.metre)
            for bar, chord in enumerate(chords):
                after = chords[bar + 1] if bar + 1 < len(chords) else None
                notes = accompany.bass_bar(chord, after, kicks, fam.beats, made.bass_way["first"])
                assert notes[0][0] == 0.0 and notes[0][2] % 7 == chord.root % 7, (fam.name, where, bar)
                assert all(any(abs(note[0] - kick) < EPS for note in notes) for kick in kicks), (fam.name, where, bar)
                if after is not None and after.root % 7 != chord.root % 7:
                    # The last stroke leads into the next root: a step from it.
                    lead = notes[-1][2]
                    assert min(abs(lead - (after.root + 7 * octave)) for octave in (-1, 0, 1)) == 1, (fam.name, where, bar)


def test_a_riff_strikes_power_chords_with_air_between_and_its_lick_runs_into_the_next_root(written):
    riffs = [(fam, made) for fam, made in written if made.riff is not None]
    assert riffs, "no heavy band in the sample"
    for fam, made in riffs:
        key = fam.key
        for bar in made.riff.bars:
            struck = sum(length for _, length, kind, _ in bar if kind != "lick")
            assert struck <= fam.beats - 1.0, fam.name                                  # air: a beat or more of each bar without a chord
        chords = made.chords["first"]
        for index, chord in enumerate(chords):
            assert key.scale[chord.root % 7] in accompany.power(key, chord), fam.name
            after = chords[(index + 1) % len(chords)]
            licks = [value for _, _, kind, value in made.riff.bar(index) if kind == "lick"]
            if licks:
                before, notes = None, []
                for value in licks:
                    before = accompany.lick_note(key, after, value, before)
                    notes.append(before)
                root = key.scale[after.root % 7] + 12
                ladder = sorted({value + 12 * octave for octave in (0, 1, 2) for name, value in accompany.pentatonic(key).items() if name != "b"})
                assert notes[-1] == next(note for note in ladder if note > root), fam.name     # its last note the one just over the root


def test_every_planned_dark_family_writes_its_material(planned):
    """A fifth of them, every fifth in the plan's order (the whole pass is some four minutes on one core)."""
    for fam in planned[::5]:
        made = song.Material(fam, 1)
        assert made.first.notes and made.second.notes, fam.name
