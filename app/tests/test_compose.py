"""The composer (studio.compose) holds its design: over a sample of the planned families of both styles, in every allowed
metre and dark mode, its tunes are periods whose long notes sit on the chord, its motif is said interval for interval, the
line under a tune never crosses it or rubs against it, the bass strikes with the kick, and the same take always writes
the same music."""
import collections
import random
import statistics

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


def test_a_rise_develops_the_motif_and_climbs_to_its_arrival(written):
    """(2026-12-09: a rise said the motif once or twice in sequence over each chord and then held a note, or walked the same
    bar over and over at the top of its singer.) Over the sample's rises the motif is developed (`material.developed`) in
    most: where it is, the line keeps the classical rule, says the motif's rhythm again and again (in sequence, with its
    answer), hurries toward the arrival (over the sample, more notes in the last quarter of the rises than in their first,
    and in none of them much fewer), ends higher than it began, and holds no note longer than a unit before its last unit,
    which holds the note the climb has come to."""
    tried = came = 0
    early = late = 0
    for fam, made in written:
        theme = made.first
        whole = theme.unit * theme.beats
        for section in fam.sections:
            if section.like not in ("build", "climb"):
                continue
            tried += 1
            chords = [fam.key.chord(figure) for figure in section.chords]
            out = material.developed(theme, chords, made.scale, fam.metre, fam.bpm, theme.start, theme.low - 4, theme.high + 4,
                                     random.Random(1209))
            if out is None:
                continue
            came += 1
            assert material.faults(out, chords, theme.beats, made.scale, fam.metre, wide=99) == [], (fam.name, section.part)
            end = len(chords) * theme.beats
            before = [note for note in out if note[0] < end - whole - EPS]
            assert all(note[1] <= whole + EPS for note in before), (fam.name, section.part)
            starts = {round(note[0], 4) for note in out}
            said = sum(1 for unit in range(int(end / whole + EPS)) if all(round(unit * whole + on, 4) in starts for on, _ in theme.motif.cell))
            assert said >= 2, (fam.name, section.part, said)
            quarter = (end - whole) / 4.0
            first = sum(1 for note in before if note[0] < quarter - EPS)
            last = sum(1 for note in before if note[0] >= end - whole - quarter - EPS)
            assert last >= 0.75 * first, (fam.name, section.part, first, last)
            early, late = early + first, late + last
            assert out[-1][2] > out[0][2], (fam.name, section.part)
    assert late > early, (early, late)
    assert came >= 0.55 * tried, (came, tried)


def test_a_heavy_bands_second_theme_has_a_riff_of_its_own(written):
    """(2026-12-09: a band's second theme had its first theme's riff, played plain, so the band's two themes differed in
    their tunes alone.) The second theme's riff is the first's material (HITS and LICKS) but not its strokes on the beat
    (what the band plays under a theme); busier than the first under a broad second theme where another of HITS is, and
    an octave up the neck where the second theme lies over the first."""
    riffs = 0
    for fam, made in written:
        if made.riff is None:
            assert made.riffs["second"] is None, fam.name
            continue
        riffs += 1
        first, second = made.riffs["first"], made.riffs["second"]
        assert first is made.riff, fam.name
        assert second.beat_strokes() != first.beat_strokes(), fam.name
        assert second.lift == (0 if made.lower else 12), fam.name
        assert first.lift == 0, fam.name
    assert riffs > 0


def test_every_planned_dark_family_writes_its_material(planned):
    """A fifth of them, every fifth in the plan's order (the whole pass is some four minutes on one core)."""
    for fam in planned[::5]:
        made = song.Material(fam, 1)
        assert made.first.notes and made.second.notes, fam.name


# ---------------------------------------------------------------------------------------------------------------------
# Whole takes: the form, the players, the rhythm section (what the composer writes, before the desk stacks on it)
# ---------------------------------------------------------------------------------------------------------------------
from freerock.studio import muse, sounds  # noqa: E402
from freerock.studio.score import Voice  # noqa: E402
from freerock.studio.compose import arrange  # noqa: E402
from freerock.studio.compose.cast import reach  # noqa: E402
from freerock.studio.orchestra import KITS, REEDS, SETS, band_of  # noqa: E402

TUNE_ROLES = ("tune", "solo", "echo")
FIVE = {"tune": "tune", "solo": "tune", "echo": "tune", "double": "tune", "twin": "tune", "counter": "counter", "pad": "harmony", "figure": "harmony",
        "riff": "harmony", "alone": "harmony", "drone": "harmony", "bass": "bass", "drums": "drums"}


@pytest.fixture(scope="module")
def songs(sample):
    """Half the sample, each written whole by the composer."""
    return [(fam, arrange.Song(fam, 1)) for fam in sample[::2]]


def voices_of(song, roles):
    return [(channel, name, voice) for (channel, name), role in song.roles.items() if role in roles
            for voice in [song.voices[channel][name]] if voice.notes]


def sounding_together(a, b, least=0.25):
    return min(a.start + a.length, b.start + b.length) - max(a.start, b.start) >= least - EPS


def test_every_player_is_playable_and_every_note_in_its_range(songs):
    for fam, song in songs:
        for channel, parts in song.voices.items():
            for name, voice in parts.items():
                if not voice.notes:
                    continue
                if voice.drums:
                    assert voice.instrument.startswith("kit ") and voice.instrument[4:] in KITS, (fam.name, name)
                    continue
                # (The cymbal's swell is played from its recordings by the desk itself: sounds._swell.)
                assert voice.instrument in sounds.SOUNDS or voice.instrument in muse.PARTS or voice.instrument == "swell", \
                    (fam.name, name, voice.instrument)
                inst = reach(voice.instrument, voice.instrument)
                assert all(inst.low <= note.pitch <= inst.high for note in voice.notes), (fam.name, name)


def test_no_note_of_a_line_is_moved_an_octave_by_itself(songs):
    """A line moves by octaves only as a whole phrase: inside a phrase (no breath of a beat), no move of an octave or more."""
    for fam, song in songs:
        for channel, name, voice in voices_of(song, ("tune", "double", "counter", "solo", "echo", "twin")):
            notes = sorted(voice.notes, key=lambda note: note.start)
            for a, b in zip(notes, notes[1:]):
                if b.start - (a.start + a.length) < 1.0:
                    assert abs(b.pitch - a.pitch) < 12, (fam.name, name, a.start)


def test_whoever_doubles_the_tune_sounds_its_pitch_class_on_every_note_they_begin_together(songs):
    together = 0
    for fam, song in songs:
        sung = [note for _, _, voice in voices_of(song, ("tune",)) for note in voice.notes]
        starts = {}
        for note in sung:
            starts.setdefault(round(note.start, 3), set()).add(note.pitch % 12)
        for channel, name, voice in voices_of(song, ("double",)):
            for note in voice.notes:
                classes = starts.get(round(note.start, 3))
                if classes:
                    together += 1
                    assert note.pitch % 12 in classes, (fam.name, name, note.start)
    assert together > 0


def test_the_line_under_the_tune_never_crosses_it_or_rubs_against_a_note_it_holds(songs):
    for fam, song in songs:
        sung = [note for _, _, voice in voices_of(song, ("tune",)) for note in voice.notes]
        for channel, name, voice in voices_of(song, ("counter",)):
            for note in voice.notes:
                for other in sung:
                    if not sounding_together(note, other):
                        continue
                    assert note.pitch < other.pitch, (fam.name, name, note.start)
                    if other.length >= 1.0:
                        assert (other.pitch - note.pitch) % 12 not in (1, 2, 10, 11), (fam.name, name, note.start)


def test_the_tune_is_clear_of_the_harmony_by_a_third(songs):
    """Wherever the tune sounds, no note of the harmony (the pad, the figure, the riff, the drone) sounds within a second of
    its highest line (the singer, or the double an octave over it): the tune is the highest line, or clear of the harmony
    by a third."""
    near = total = 0
    for fam, song in songs:
        lines = [note for _, _, voice in voices_of(song, TUNE_ROLES + ("double",)) for note in voice.notes]
        harmony = [note for _, _, voice in voices_of(song, ("pad", "figure", "riff", "alone", "drone")) for note in voice.notes]
        for note in harmony:
            over = [other for other in lines if sounding_together(note, other)]
            if not over:
                continue
            top = max(over, key=lambda other: other.pitch)
            total += 1
            near += abs(note.pitch - top.pitch) < 3
    assert total > 0
    assert near <= 0.01 * total, (near, total)


def test_at_the_summit_every_player_has_one_of_the_five_roles(songs):
    for fam, song in songs:
        section, first, _, _ = next(each for each in song.spans if each[0].part == "summit")
        last = first + section.bars * song.beats
        lines = {"counter": set(), "bass": set()}
        for (channel, name), role in song.roles.items():
            voice = song.voices[channel][name]
            if not any(first - EPS <= note.start < last - EPS for note in voice.notes):
                continue
            assert role in FIVE, (fam.name, name, role)
            if FIVE[role] in lines:
                lines[FIVE[role]].add(name)
        assert len(lines["counter"]) <= 1 and len(lines["bass"]) == 1, (fam.name, lines)


def test_a_valleys_harmony_is_a_drone_held_low_and_never_by_a_reed(songs):
    """(The old writer's own: test_studio's test_a_valleys_drone_is_held_low_and_not_by_a_reed, after King's Oath's valley
    drone was held high on the english horn and whined over the soft tune, 2026-11-18.) In a valley the harmony is a drone:
    the key note and its fifth (or the key note alone), held through each statement of the theme, between A1 and A3, a
    third under every note sung over it, never on a reed; nothing else holds the chords there, and the bass leaves the
    floor to it. Where nobody can hold it under the tune (a band whose only held voices are reeds, or the one holder
    humming), the chord is held bar by bar, and never by a reed either: in 161 valleys of 173 there is the drone (every
    sixth planned family, 2026-12-04), and here in four of five at least."""
    valleys = droned = 0
    for fam, song in songs:
        for section, first, key, chords in song.spans:
            if section.like != "valley":
                continue
            valleys += 1
            last = first + section.bars * song.beats

            def inside(roles, channel=None):
                return [(voice.instrument, note) for each, _, voice in voices_of(song, roles) if channel in (None, each)
                        for note in voice.notes if first - EPS <= note.start < last - EPS]
            drone = inside(("drone",))
            if not drone:
                assert not any(instrument in REEDS for instrument, _ in inside(("pad",))), fam.name
                continue
            droned += 1
            sung = [note for _, note in inside(("tune", "solo", "echo", "double", "counter"), "lead")]
            assert not inside(("pad", "figure", "riff", "alone")) and not inside(("bass",)), fam.name
            for instrument, note in drone:
                assert instrument not in REEDS, (fam.name, instrument)
                assert (note.pitch - key.tonic) % 12 in (0, key.scale[4]), (fam.name, note.pitch)
                assert arrange.DRONE[0] <= note.pitch <= 57 and note.length >= 8.0, (fam.name, note.pitch, note.length)
                assert all(other.pitch - note.pitch >= 3 for other in sung if sounding_together(note, other)), (fam.name, note.start)
    assert valleys > 0 and droned >= 0.8 * valleys, (droned, valleys)


def test_the_kick_and_the_bass_strike_together(songs):
    """Every stroke of the kick in a bar the bass plays in has a note of the bass beginning with it."""
    for fam, song in songs:
        kit = song.voices["drums"].get("kit")
        if kit is None:
            continue
        strokes = KITS[kit.instrument[4:]]
        boom = strokes["boom"]
        if sum(1 for note in strokes.values() if note == boom) > 1:
            continue                                   # (a kit whose bass drum shares its note with another drum: the hands')
        bass = [note for voice in song.voices["bass"].values() for note in voice.notes]
        bars = {int(note.start / song.beats + EPS) for note in bass}
        for stroke in kit.notes:
            if stroke.pitch != boom or int(stroke.start / song.beats + EPS) not in bars:
                continue
            assert any(abs(note.start - stroke.start) < 0.02 for note in bass), (fam.name, stroke.start)


def test_the_last_sung_note_is_the_key_note_or_its_fifth_held_and_then_silence(songs):
    for fam, song in songs:
        section, first, key, chords = song.spans[-1]
        sung = sorted((note for _, _, voice in voices_of(song, TUNE_ROLES) for note in voice.notes if note.start >= first - EPS),
                      key=lambda note: note.start)
        assert sung, fam.name
        last = sung[-1]
        assert (last.pitch - key.tonic) % 12 in (0, 7), (fam.name, last.pitch)
        assert last.length >= 0.9 * min(song.beats, 2.0), fam.name
        later = [note for parts in song.voices.values() for voice in parts.values() for note in voice.notes if note.start > last.start + 0.01]
        assert not later, (fam.name, later[:3])


def test_no_section_ends_in_the_middle_of_a_phrase(songs):
    """In every section the tune sings in, its last note there is a note of the chord of a beat or more (or comes before a
    breath of a beat), and no note of the tune runs over into the next section."""
    for fam, song in songs:
        sung = sorted((note for _, _, voice in voices_of(song, TUNE_ROLES) for note in voice.notes), key=lambda note: note.start)
        for section, first, key, chords in song.spans:
            last = first + section.bars * song.beats
            inside = [note for note in sung if first - EPS <= note.start < last - EPS]
            if not inside:
                continue
            end = inside[-1]
            assert end.start + end.length <= last + 0.05, (fam.name, section.part)
            chord = chords[min(int((end.start - first) / song.beats + EPS), len(chords) - 1)]
            on = end.pitch % 12 in {key.pitch(step % 7, 60, chord) % 12 for step in chord.steps}
            assert on and (end.length >= 0.9 or last - (end.start + end.length) >= 1.0 - EPS), (fam.name, section.part, end.start)


def test_a_band_or_a_company_plays_its_own_instruments(songs):
    """Where a band or a company plays the family, the composer wrote for what it plays: nothing is left for build.write to
    give over to another instrument."""
    checked = 0
    for fam, song in songs:
        band = band_of(fam, 1)
        if not band:
            continue
        checked += 1
        for channel, parts in song.voices.items():
            for name, voice in parts.items():
                if voice.notes:
                    own = set(SETS[band].values())
                    assert voice.instrument in own or voice.instrument not in SETS[band] or voice.instrument == "guitar", (fam.name, name)
    assert checked > 0


def test_the_same_take_writes_the_same_sheet(sample):
    fam = sample[0]
    once, again = build.write(fam, 1).to_dict(), build.write(fam, 1).to_dict()
    once.pop("history"), again.pop("history")
    assert once == again


def test_build_write_says_which_writer_wrote_the_sheet(sample, monkeypatch):
    fam = sample[1]
    assert build.write(fam, 1).about["writer"] == {"name": "compose", "edition": arrange.EDITION}
    monkeypatch.setenv("FREEROCK_COMPOSER", "take")
    assert build.write(fam, 1).about["writer"] == {"name": "take", "edition": 0}
    monkeypatch.setenv("FREEROCK_COMPOSER", "nobody")
    with pytest.raises(ValueError):
        build.write(fam, 1)


# ---------------------------------------------------------------------------------------------------------------------
# The battery of the fights and the heavy walks (edition 2)
# ---------------------------------------------------------------------------------------------------------------------
from freerock.studio.compose import battery  # noqa: E402

BATTERY = ("war drums", "frame drums", "boom", "swell", "gong", "tam-tam")


@pytest.fixture(scope="module")
def armed_songs(planned):
    """Warcraft's fights and heavy walks: the first planned family of each fight's role and of the walks, in each metre there
    is (the same every run), take 1 written whole."""
    picked = {}
    for fam in planned:
        way = battery.armed(fam.character)
        if way is not None:
            picked.setdefault((fam.character.role if way == "fight" else "walk", fam.metre), fam)
    return [(fam, arrange.Song(fam, 1)) for fam in picked.values()]


def in_section(notes, first, last):
    return [note for note in notes if first - EPS <= note.start < last - EPS]


def test_the_war_drums_build_in_the_rises_strike_the_moments_and_rest_in_the_valley(armed_songs):
    """(2026-12-09: the composer had none of the old writer's war drums, swells and gongs, and no fight of its own had been put
    before the listener for it.) Every fight and heavy walk has the war drums, phrased with the form: up each rise they are
    struck harder as it goes and it ends on a roll of seven strokes a second or more into what comes; the arrival's and the
    summit's first beat has the deep stroke and every war drum's biggest under a cymbal that swells into it, and the
    heaviest summit a gong (or the tam-tam); the valley has none of them."""
    assert {fam.metre for fam, _ in armed_songs} == {"4/4", "6/8", "3/4"}
    for fam, song in armed_songs:
        drums = song.voices["drums"]
        war = drums["war drums"].notes
        assert war, fam.name
        for section, first, key, chords in song.spans:
            last = first + section.bars * song.beats
            inside = in_section(war, first, last)
            if section.like == "valley":
                assert not inside and not in_section(drums.get("frame drums", Voice()).notes, first, last), fam.name
            if section.like in ("arrival", "summit"):
                assert any(abs(note.start - first) < EPS and note.pitch == 36 for note in inside), (fam.name, section.part)
                assert any(abs(note.start - first) < EPS for note in drums["boom"].notes), (fam.name, section.part)
                assert any(abs(note.start + note.length - first) < 1e-3 and note.pitch == 49 for note in drums["swell"].notes), (fam.name, section.part)
                if section.like == "summit" and fam.character.weight >= 0.9:
                    assert any(abs(note.start - first) < EPS for name in ("gong", "tam-tam") for note in drums.get(name, Voice()).notes), fam.name
            if section.like in ("build", "climb"):
                bar_s = song.beats * 60.0 / fam.bpm
                roll = in_section(war, last - song.beats, last)
                assert len(roll) / bar_s >= 7.0, (fam.name, section.part, len(roll))
                early = [note.loud for note in inside if note.start < first + section.bars * song.beats / 2]
                if early:
                    assert statistics.mean(note.loud for note in roll) > statistics.mean(early), (fam.name, section.part)


def test_where_the_war_drums_play_the_orchestras_low_drums_leave_them_the_low_end(armed_songs):
    """In a bar the war drums play: no stroke of the great drum, the taiko or the kit's bass drum; the kettledrums on the bar's
    first beat alone, a third or more under the lowest note of the tune's highest line there; and no stroke of the
    battery's written twice (the old writer's opening had its drums written twice, the audit of 2026-12-04)."""
    for fam, song in armed_songs:
        boom = KITS[song.cast.kit[4:] if song.cast.kit.startswith("kit ") else song.cast.kit]["boom"]
        for name, voice in song.voices["drums"].items():
            for note in voice.notes:
                if not song.crowded(note.start):
                    continue
                assert voice.instrument not in ("great drum", "taiko"), (fam.name, note.start)
                if voice.drums:
                    assert note.pitch != boom or sum(1 for each in KITS[voice.instrument[4:]].values() if each == boom) > 1, (fam.name, note.start)
                if voice.instrument == "timpani":
                    assert abs(note.start % song.beats) < EPS, (fam.name, note.start)
                    span = song.tune_span(note.start, around=0.0)
                    assert span is None or note.pitch <= span[0] - 3, (fam.name, note.start, note.pitch, span)
            if voice.instrument in BATTERY + ("timpani",):
                struck = [(round(note.start, 4), note.pitch) for note in voice.notes]
                assert len(struck) == len(set(struck)), (fam.name, name)


def test_only_the_fights_and_the_heavy_walks_have_the_battery(songs, armed_songs):
    """A band, a light walk, a town, the night, a camp, an inn and the depths have none of it: their takes are written as they
    were."""
    for fam, song in songs + armed_songs:
        has = any(voice.instrument in BATTERY and voice.notes for voice in song.voices["drums"].values())
        assert has == (battery.armed(fam.character) is not None), fam.name
        if not has:
            assert song.battery is None


# ---------------------------------------------------------------------------------------------------------------------
# A band's solo (edition 2)
# ---------------------------------------------------------------------------------------------------------------------
from freerock.studio.compose import solo as rock  # noqa: E402


@pytest.fixture(scope="module")
def band_songs(planned):
    """Every twelfth planned Knight Rock family, take 1, written whole."""
    return [(fam, arrange.Song(fam, 1)) for fam in [fam for fam in planned if fam.character.style == "knight"][::12]]


def solo_statements(song):
    """Each solo as written: (its voice, where it begins, its section's key and the chords under it, its notes)."""
    voice = next((song.voices[channel][name] for (channel, name), role in song.roles.items() if role == "solo"), None)
    for at, how in song.solos:
        if how != "developed":
            continue
        section, first, key, chords = next(each for each in song.spans if each[1] - EPS <= at < each[1] + each[0].bars * song.beats - EPS)
        bar0 = int(round((at - first) / song.beats))
        theme = song.made.theme(section.whose or "first")
        whole = section.bars - bar0 >= song.fam.period
        length = theme.length if whole else theme.length / 2
        notes = sorted((note for note in voice.notes if at - EPS <= note.start < at + length - EPS), key=lambda note: note.start)
        yield voice, at, key, chords[bar0:bar0 + int(length / song.beats + EPS)], notes, theme, whole


def test_a_solo_sings_the_tune_then_climbs_to_its_peak_held_with_vibrato(band_songs):
    """(2026-12-09: the composer's solos were the tune with turns and filled thirds, then an octave up: no rock vocabulary.)
    A band's solo sings its tune first (on every strong beat the tune's own note), then develops it: an answer of a note
    picked three times running or more, a climb, and at its end its peak: its highest note, on the last bar's first beat,
    held two beats or more, with the vibrato drawn over it where the guitar is an electric one. Every note on a strong beat
    or longer than a beat is on the chord, and the others pass or turn (`solo.faults`)."""
    developed = 0
    for fam, song in band_songs:
        for voice, at, key, chords, notes, theme, whole in solo_statements(song):
            developed += 1
            assert notes and rock.faults([(note.start - at, note.length, note.pitch, 0.7) for note in notes], chords, key, song.beats,
                                         fam.metre) == [], (fam.name, at)
            if whole:
                sung = {round(start, 4): step for start, _, step, _ in theme.notes if start < theme.length / 2 - EPS}
                for note in notes:
                    beat = round(note.start - at, 4)
                    if beat in sung and material.strong(beat, song.beats, fam.metre):
                        chord = chords[int(beat / song.beats + EPS)]
                        assert note.pitch % 12 == key.pitch(sung[beat], 60, chord) % 12, (fam.name, at, beat)
            peak = notes[-1]
            assert peak.pitch == max(note.pitch for note in notes), (fam.name, at)
            assert abs(peak.start - at - (len(chords) - 1) * song.beats) < EPS and peak.length >= 2.0 * 0.9, (fam.name, at)
            runs, count = [], 1
            for a, b in zip(notes, notes[1:]):
                count = count + 1 if b.pitch == a.pitch else 1
                runs.append(count)
            assert max(runs, default=1) >= 3, (fam.name, at)
            if reach(voice.instrument, voice.instrument).wired:
                over = [value for beat, value in voice.effects.get("bend", []) if peak.start < beat < peak.start + peak.length]
                assert sum(1 for value in over if value > 0.1) >= 3, (fam.name, at)
    assert developed >= 0.8 * sum(1 for _, song in band_songs for _ in song.solos), developed


def test_a_solos_bends_are_written_under_its_held_notes_of_the_chord(band_songs):
    """A bend is the sheet's "bend" mark (the pitch wheel, semitones): let down a whole tone in the breath just before a note
    and pushed back up onto it, the note held (a beat and a half or more) and of the chord, the pentatonic's note a whole
    tone under it; nothing beyond the wheel's two semitones either way."""
    bends = 0
    for fam, song in band_songs:
        for voice, at, key, chords, notes, theme, whole in solo_statements(song):
            five, _ = rock.pentatonic(key)
            marks = voice.effects.get("bend", [])
            assert all(-2.0 <= value <= 2.0 for _, value in marks), fam.name
            for beat, value in marks:
                if value > -1.0 or not at - EPS <= beat < at + len(chords) * song.beats:
                    continue
                bends += 1
                note = min(notes, key=lambda note: abs(note.start - beat))
                assert 0 < note.start - beat <= 0.02 and note.length >= 1.25, (fam.name, beat)        # (as played: let go a little early)
                chord = chords[int((note.start - at) / song.beats + EPS)]
                assert note.pitch % 12 in rock.classes(key, chord) and (note.pitch - 2) % 12 in five, (fam.name, beat)
    assert bends > 0


def test_the_blue_note_passes_on_weak_beats_and_never_on_a_strong_one(band_songs):
    weak = blue = 0
    for fam, song in band_songs:
        for voice, at, key, chords, notes, theme, whole in solo_statements(song):
            for note in notes:
                is_blue = (note.pitch - key.tonic) % 12 == 6
                if material.strong(note.start - at, song.beats, fam.metre):
                    chord = chords[int((note.start - at) / song.beats + EPS)]
                    assert not is_blue or note.pitch % 12 in rock.classes(key, chord), (fam.name, note.start)
                else:
                    weak += 1
                    blue += is_blue
    assert blue >= 0.02 * weak, (blue, weak)


def test_the_twin_harmonises_the_solo_in_thirds_or_sixths_under_it(band_songs):
    """Where the band has a second singer for the tune, it harmonises the solo from the same notes: each of its notes begins
    with one of the solo's, a third or a sixth under it (a fourth or a fifth where the chord asks), and on the chord on the
    strong beats."""
    twins = 0
    for fam, song in band_songs:
        twin = [song.voices[channel][name] for (channel, name), role in song.roles.items() if role == "twin"]
        for voice, at, key, chords, notes, theme, whole in solo_statements(song):
            starts = {round(note.start, 4): note for note in notes}
            for each in twin:
                for note in each.notes:
                    if not at - EPS <= note.start < at + len(chords) * song.beats:
                        continue
                    twins += 1
                    over = starts.get(round(note.start, 4))
                    assert over is not None and over.pitch - note.pitch in (3, 4, 5, 7, 8, 9), (fam.name, note.start)
                    if material.strong(note.start - at, song.beats, fam.metre):
                        chord = chords[int((note.start - at) / song.beats + EPS)]
                        assert note.pitch % 12 in rock.classes(key, chord), (fam.name, note.start)
    assert twins > 0


def test_under_its_two_themes_a_heavy_band_plays_two_riffs(band_songs):
    """In the whole take, where the riff guitar plays under both themes, it strikes another rhythm under the second theme
    (where in the bar its chords fall, bar by bar), or another register."""
    checked = 0
    for fam, song in band_songs:
        riff = next((song.voices[channel][name] for (channel, name), role in song.roles.items() if role == "riff"), None)
        if riff is None or song.made.riff is None:
            continue
        heard = {}
        for whose in ("first", "second"):
            bars, lows = collections.defaultdict(set), []
            for section, first, key, chords in song.spans:
                if section.whose != whose or section.like not in ("first", "second", "arrival", "summit"):
                    continue
                for note in riff.notes:
                    if first - EPS <= note.start < first + section.bars * song.beats - EPS:
                        bars[(first, int((note.start - first) / song.beats + EPS))].add(round((note.start - first) % song.beats, 3))
                        lows.append(note.pitch)
            heard[whose] = (collections.Counter(frozenset(each) for each in bars.values()), statistics.median(lows) if lows else None)
        if heard["first"][1] is None or heard["second"][1] is None:
            continue
        checked += 1
        assert heard["first"][0] != heard["second"][0] or abs(heard["first"][1] - heard["second"][1]) >= 5, fam.name
    assert checked > 0


def test_a_borrowed_name_is_played_by_one_instrument_through_a_take(planned):
    """(2026-12-09: where a band plays a song written for the house's, who sings and who strums each name the palette has
    was drawn again at every reading of it, and a name came out as two or three instruments in one take.) In a borrowed
    take every reading of a name gives the same instrument, and so does the same take written again."""
    from freerock.studio.orchestra import STRUMMED, SUNG
    checked = 0
    for fam in [fam for fam in planned if fam.character.style == "knight"][::7]:
        for take in (1, 7):
            song = arrange.Song(fam, take)
            if not song.cast.lent:
                continue
            checked += 1
            again = arrange.Song(fam, take)
            for names, channel in ((SUNG, "lead"), (STRUMMED, "rhythm")):
                for written in names:
                    heard = {song.cast.played(written, channel) for _ in range(3)}
                    assert len(heard) == 1, (fam.name, take, written, heard)
                    assert heard == {again.cast.played(written, channel)}, (fam.name, take, written)
    assert checked > 0


def test_every_planned_dark_family_writes_a_whole_take(planned):
    """Every tenth planned family in a dark mode and an allowed metre, take 1, written whole (the whole pass is about ten
    minutes on one core; the material of every fifth is written above)."""
    for fam in planned[::10]:
        song = arrange.Song(fam, 1)
        assert song.voices["lead"] and song.voices["bass"], fam.name
