"""The score a player is given, mended on 2026-12-04: quick notes are phrased and not all played short, and the
humanising no longer rewrites the dynamics.

Before, every bowed, blown, sung or lead-guitar note under 0.28 s had a staccato dot and no slur (above 107 beats a
minute every eighth: 40 to 50% of a tune, 85% of a solo), and the humanising's ±6% of each note's strength moved one
note in five of MuseScore's across the edge of a dynamic mark."""
from __future__ import annotations

import random
import re

from freerock.studio import muse, score
from freerock.studio.score import Note, Voice

QUICK = 150.0                  # beats a minute: an eighth is 0.2 s, a quick note


def sounding(text: str) -> list[str]:
    """The notes of a score that begin a sound, in order (not the rests, nor what a tie carries on; a chord once)."""
    return [note for note in re.findall(r"<note>.*?</note>", text)
            if "<rest/>" not in note and '<tie type="stop"/>' not in note and "<chord/>" not in note]


def phrased(text: str) -> str:
    """A line's articulation, a letter a note: `.` a dot, `(` `-` `)` the first, the inner and the last note of a
    slur, `_` a note with neither."""
    out, under = [], False
    for note in sounding(text):
        if "<staccato/>" in note:
            out.append(".")
        elif '<slur type="start"' in note:
            out.append("(")
            under = True
        elif '<slur type="stop"' in note:
            out.append(")")
            under = False
        else:
            out.append("-" if under else "_")
    return "".join(out)


def dynamics(text: str) -> list[str]:
    return re.findall(r"<dynamics><(\w+)/></dynamics>", text)


def line(pitches: list[int], each: float = 0.5, sounds: float = 1.0, loud: float = 0.6, first: float = 0.0) -> list[Note]:
    return [Note(first + index * each, each * sounds, pitch, loud) for index, pitch in enumerate(pitches)]


def test_quick_notes_that_run_on_by_step_are_under_a_slur_and_have_no_dot():
    scale = line([60, 62, 64, 65, 67, 69, 71, 72])
    for part in ("Violin", "Flute", "Electric Guitar", "Trumpet in B♭", "Women"):
        text = muse.score(part, scale, bpm=QUICK)
        assert "<staccato/>" not in text, part
        assert phrased(text) == "(------)", part                    # one bow, one breath, hammered on
    # What is struck, plucked or shaken is left as it was: each note rings, or is marked for the whole part.
    assert phrased(muse.score("Harp", scale, bpm=QUICK)) == "________"
    assert phrased(muse.score("Violas", scale, bpm=QUICK, way="pizz")) == "________"
    assert phrased(muse.score("Violas", scale, bpm=QUICK, way="trem")) == "________"


def test_a_quick_note_is_staccato_where_the_writer_left_a_silence_as_long_as_itself_after_it():
    notes = [60, 62, 64, 65, 67, 69]
    # The same six eighths: filling their time, sounding four fifths of it, half of it, a quarter of it.
    assert phrased(muse.score("Violin", line(notes, sounds=1.0), bpm=QUICK)) == "(----)"
    assert phrased(muse.score("Violin", line(notes, sounds=0.8), bpm=QUICK)) == "______"      # parted as written: neither dotted nor slurred
    assert phrased(muse.score("Violin", line(notes, sounds=0.5), bpm=QUICK)) == "......"
    assert phrased(muse.score("Violin", line(notes, sounds=0.25), bpm=QUICK)) == "......"
    # The note a phrase ends on (a rest follows, or nothing) is played as the notes that led into it, under their slur.
    assert phrased(muse.score("Violin", line([60, 62, 64]) + line([65, 67, 69], first=4.0), bpm=QUICK)) == "(-)(-)"
    # A quick note by itself, rests either side of it, is short.
    assert phrased(muse.score("Trumpet in B♭", [Note(0.0, 0.5, 60, 0.6), Note(4.0, 0.5, 62, 0.6), Note(8.0, 0.5, 64, 0.6)], bpm=QUICK)) == "..."
    # A long note is never dotted, whatever follows it.
    assert "<staccato/>" not in muse.score("Violin", [Note(0.0, 2.0, 60, 0.6), Note(8.0, 2.0, 62, 0.6)], bpm=QUICK)


def test_a_repeated_quick_note_is_parted_from_itself_and_the_figure_is_played_alike():
    # Four of one note and a run away from it: the four are dotted (the last as the others are), the run is slurred.
    assert phrased(muse.score("Violin", line([69, 69, 69, 69, 71, 72, 74]), bpm=QUICK)) == "....(-)"
    # A string figure on one note is short throughout, and where its note changes.
    assert phrased(muse.score("Violas", line([57] * 4 + [60] * 4), bpm=QUICK)) == "........"
    # Two of a note inside a tune: both short, and the tune goes on under its slur.
    assert phrased(muse.score("Flute", line([64, 62, 62, 60, 59, 57]), bpm=QUICK)) == "_..(-)"
    # Where the writer parted them (four fifths of their time, a rest between), nothing is added.
    assert "<staccato/>" not in muse.score("Electric Guitar", line([67, 67, 64, 64, 62, 62], sounds=0.8), bpm=QUICK)
    # A long note said again is not a figure: no dot.
    assert "<staccato/>" not in muse.score("Violin", line([69, 69, 69], each=2.0), bpm=QUICK)


def test_a_slur_of_quick_notes_goes_one_way_and_does_not_cross_a_leap():
    # Up and back down: a bow up, a bow down.
    assert phrased(muse.score("Violin", line([60, 62, 64, 62, 60, 59]), bpm=QUICK)) == "(-)(-)"
    # To and fro: two to a bow.
    assert phrased(muse.score("Piccolo", line([72, 75, 72, 75, 72, 75]), bpm=QUICK)) == "()()()"
    # A fourth is a small leap and is slurred; a fifth and more is played apart, and has no dot.
    assert phrased(muse.score("Violin", line([60, 65, 70]), bpm=QUICK)) == "(-)"
    assert phrased(muse.score("Violin", line([60, 67, 74, 81]), bpm=QUICK)) == "____"
    assert phrased(muse.score("Violin", line([60, 62, 64, 72, 74, 76]), bpm=QUICK)) == "(-)(-)"
    # Long notes are slurred as they were before: over a turn and over a leap, in one bow.
    assert phrased(muse.score("Violin", line([60, 67, 64, 72], each=2.0), bpm=80.0)) == "(--)"
    # A long note and the quick ones it leads into are one phrase.
    assert phrased(muse.score("Violin", [Note(0.0, 1.0, 60, 0.6)] + line([62, 64, 65], first=1.0) + [Note(2.5, 1.5, 67, 0.6)], bpm=QUICK)) == "(---)"


def test_a_solo_with_a_double_stop_in_it_is_still_phrased():
    # (Before, one chord anywhere in a part took every slur out of it: the guitar and the fiddle solos had none.)
    solo = line([64, 66, 68, 69]) + [Note(2.0, 0.5, 71, 0.6), Note(2.0, 0.5, 76, 0.6)] + line([74, 73, 71], first=2.5)
    text = muse.score("Violin", solo, bpm=QUICK)
    assert text.count("<chord/>") == 1 and "<staccato/>" not in text
    assert phrased(text) == "(--)_(-)"                             # the run to the double stop, the stop itself, the run from it
    # Two lines on one staff are still not slurred.
    two = muse.score("Violoncellos", [Note(0.0, 4.0, 48, 0.5)] + line([55, 57, 59, 60], first=1.0), bpm=QUICK)
    assert "<voice>2</voice>" in two and "<slur" not in two and "<staccato/>" not in two


def as_it_was(notes: list[Note], seed: int, timing: float, bpm: float) -> list[tuple[float, float]]:
    """The start and the strength score.humanise gave each note before 2026-12-04."""
    rng = random.Random(seed)
    out = []
    for note in notes:
        start = max(note.start + rng.gauss(0.0, timing * bpm / 60.0), 0.0)
        out.append((start, min(max(note.loud * (1.0 + rng.gauss(0.0, 0.06)), 0.02), 1.0)))
    return out


def test_the_humanising_leaves_the_strength_of_what_musescore_is_given_as_a_score(monkeypatch):
    monkeypatch.setattr(muse, "available", lambda: True)
    written = line([60, 62, 64, 65] * 10, loud=0.67)
    was = as_it_was(written, 7, 0.007, 120.0)
    for instrument, kit, kept in (("violins", False, True), ("lead guitar", False, True), ("timpani", False, True),
                                  ("harmonica", False, False), ("kit rock", True, False), ("", False, False)):
        voice = Voice(notes=[Note(note.start, note.length, note.pitch, note.loud) for note in written], drums=kit, instrument=instrument)
        score.humanise(voice, random.Random(7), timing=0.007, bpm=120.0)
        # Every note is still a little early or late, by the same draws as before: the rest of a sheet is what it was.
        assert [note.start for note in voice.notes] == [start for start, _ in was], instrument
        if kept:
            assert [note.loud for note in voice.notes] == [0.67] * 40, instrument
        else:
            assert [note.loud for note in voice.notes] == [loud for _, loud in was], instrument
    # Where the Muse Sounds are not there, the studio's own players play the violins, and are humanised as they were.
    monkeypatch.setattr(muse, "available", lambda: False)
    voice = Voice(notes=[Note(note.start, note.length, note.pitch, note.loud) for note in written], instrument="violins")
    score.humanise(voice, random.Random(7), timing=0.007, bpm=120.0)
    assert [note.loud for note in voice.notes] == [loud for _, loud in was]


def test_a_line_written_at_one_level_keeps_one_mark_through_the_humanising(monkeypatch):
    monkeypatch.setattr(muse, "available", lambda: True)
    # 0.67 is a shade over the line between mf and f: before, the humanising threw two notes in five under it.
    for seed in range(5):
        voice = Voice(notes=line([60, 62, 64, 65] * 10, each=1.0, loud=0.67), instrument="violins")
        score.humanise(voice, random.Random(seed), timing=0.007, bpm=100.0)
        assert dynamics(muse.score("Violins 1", voice.notes, bpm=100.0)) == ["f"], seed
    # And what the writer wrote is still read as it was: a rise through three marks, a note a shade over a line
    # (no new mark), a note struck harder than those about it (an accent).
    rise = [0.43] * 3 + [0.565] + [0.43] * 2 + [0.60] * 4 + [0.67, 0.60] + [0.75] * 4 + [0.84] * 4 + [0.98, 0.84]
    voice = Voice(notes=[Note(float(index), 1.0, 60 + index % 5, loud) for index, loud in enumerate(rise)], instrument="horns")
    score.humanise(voice, random.Random(3), timing=0.007, bpm=100.0)
    text = muse.score("Horn in F", voice.notes, bpm=100.0)
    assert dynamics(text) == ["mp", "mf", "f", "ff"]                           # (0.67 is a shade over f's line: no new mark)
    assert [index for index, note in enumerate(sounding(text)) if "<accent/>" in note] == [3, 20]         # (0.565 over the mp of 0.43, 0.98 over the ff of 0.84)


def test_a_chord_is_read_alike_whichever_of_its_notes_the_humanising_began_first():
    # Sixteen double stops, the lower note written stronger than the upper, the ninth struck harder than the rest. The
    # humanising begins each note a few milliseconds early or late of its own, so now one note of a chord comes first
    # and now the other. Before, a chord was as strong as whichever came first: the marks went to and fro and the
    # accent was lost (one in five notes of a riff's power chords and a solo's double stops came under another mark).
    def stops(first) -> list[Note]:
        out = []
        for index in range(16):
            for pitch, loud in ((43, 0.565 if index == 8 else 0.43), (50, 0.45 if index == 8 else 0.35)):
                out.append(Note(1.0 + index * 0.5 - (0.004 if pitch == first(index) else 0.0), 0.5, pitch, loud))
        return out

    def accents(text: str) -> list[int]:
        return [index for index, note in enumerate(sounding(text)) if "<accent/>" in note]

    as_written = muse.score("Violoncellos", stops(lambda index: None), bpm=QUICK)
    assert dynamics(as_written) == ["mp"] and accents(as_written) == [8]
    for first in (lambda index: 50, lambda index: 50 if index % 2 else 43, lambda index: 43):
        text = muse.score("Violoncellos", stops(first), bpm=QUICK)
        assert dynamics(text) == ["mp"] and accents(text) == [8]


def test_a_line_written_with_a_strength_for_every_note_is_read_as_written():
    # House shapes its brass, guitars and harps note by note, and a choir's line may be written so: every strength its
    # own, every note on the grid. Taken for humanised by its strengths alone, such a line lost its accents, and 46 to 70
    # of 565 to 700 notes of House's lines came under another mark than as written. A humanising moves the times too.
    shaped = [Note(1.0 + index * 0.5, 0.5, 60 + index % 5, 0.565 if index == 20 else 0.43 + 0.0005 * index) for index in range(40)]
    text = muse.score("Violoncellos", shaped, bpm=QUICK)
    assert dynamics(text) == ["mp"] and [index for index, note in enumerate(sounding(text)) if "<accent/>" in note] == [20]
    # The same line with each note a few milliseconds early or late, as a humanising leaves it, is read by what its
    # notes have in common, and no accent is written on it.
    moved = [Note(note.start + random.Random(index).gauss(0.0, 0.01), note.length, note.pitch, note.loud) for index, note in enumerate(shaped)]
    text = muse.score("Violoncellos", moved, bpm=QUICK)
    assert dynamics(text) == ["mp"] and "<accent/>" not in text


def humanised_before(notes: list[Note], seed: int) -> list[Note]:
    """Notes as a sheet staged before 2026-12-04 holds them: each time and strength moved by the humanising."""
    return [Note(start, note.length, note.pitch, loud) for note, (start, loud) in zip(notes, as_it_was(notes, seed, 0.007, 100.0))]


def test_a_sheet_staged_with_humanised_strengths_is_read_by_what_its_notes_have_in_common():
    # One level, on the line between mf and f, a note a beat: read as it stood, the marks went to and fro.
    for seed in range(5):
        staged = humanised_before(line([60, 62, 64, 65] * 15, each=1.0, loud=0.67), seed)
        said = dynamics(muse.score("Violins 1", staged, bpm=100.0))
        assert len(said) == 1 and said[0] in ("mf", "f"), (seed, said)
    # Two levels one after the other: two marks, where the level changes.
    staged = humanised_before(line([60, 62] * 20, each=1.0, loud=0.47) + line([64, 65] * 20, each=1.0, loud=0.74, first=40.0), 11)
    text = muse.score("Flute", staged, bpm=100.0)
    assert dynamics(text) == ["mp", "f"]
    assert re.search(r"<dynamics><f/></dynamics>.*?<measure number=\"(\d+)\"", text, re.S).group(1) == "12"      # said in bar 11 (beat 40)
    # A figure written strong and weak in turn keeps its two marks, and no note of it is thrown to a third.
    figure = [Note(index * 1.0, 1.0, 48, 0.75 if index % 2 == 0 else 0.45) for index in range(60)]
    said = dynamics(muse.score("Violoncellos", humanised_before(figure, 5), bpm=100.0))
    assert said == ["f", "mp"] * 30
    # No accent is written on such a line: the humanising's own strong notes cannot be told from the writer's.
    for seed in range(5):
        assert "<accent/>" not in muse.score("Violins 1", humanised_before(line([60, 62, 64, 65] * 15, each=1.0, loud=0.86), seed), bpm=100.0)
    # A line whose strengths are as written (the same strength said again and again) is read exactly as it stands.
    hovering = [0.65, 0.67, 0.65, 0.67, 0.71, 0.65, 0.64, 0.60, 0.67, 0.65] * 3
    text = muse.score("Violins 1", [Note(float(index), 1.0, 60 + index % 3, loud) for index, loud in enumerate(hovering)], bpm=100.0)
    assert dynamics(text) == ["mf", "f", "mf", "f", "mf", "f", "mf"]          # (a new mark at each 0.71 and at each 0.60 after it, and nowhere else)
