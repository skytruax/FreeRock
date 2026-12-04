"""How the tune is sung through a song (2026-12-04, played: "the music sounds really terrible ... the new arrangements feel random and
unmusical"; the audit of the writer that followed found three faults that are wrong notes by construction, each measured on takes 1 and 2
of every eighth planned family, 418 takes, 120 of them a band's with a lead guitar).

A band's lead guitar was moved note by note on to the key's five blues notes after its line was written, whatever the chord, and whoever
sang the same line beside it was not: 28.8% of the notes the tune wrote on their chord were moved off it, guitar and double were a semitone
apart on 29.9% of the notes they began together at the arrivals and summits, and the twin guitar was a third from the lead on 45.1% and a
second or a seventh on 23.9%. The opening, the build, the climb and the close quote a bar or two of the tune with only its first note
looked at: 35.9% of the notes of a beat or longer there were off their chord, 59.0% of the fragments ended off it, and the run into an
arrival ended a seventh over the note the tune begins with in 78.8% of the voices that went on to sing it. And the close moved the theme's
cadence bodily: its last note, held, was a step off the key note in 46.2% of the takes."""
from __future__ import annotations

from freerock.studio import build, orchestra
from freerock.studio.theory import Key, Line

QUOTED = ("open", "build", "climb", "close")        # the parts in which the tune is quoted a bar or two at a time
LONG = 0.95                                         # a beat, as a held instrument sounds one (0.96 of it)


def family_called(name: str) -> orchestra.Family:
    return next(fam for fam, _ in build.plan() if fam.name == name)


def character_called(name: str) -> orchestra.Character:
    return next(each for each in orchestra.CHARACTERS if each.name == name)


def notes_of(key: Key, chord) -> list[int]:
    """The notes of a chord, 0 to 11, its root first."""
    return [key.pitch(step % 7, 60, chord) % 12 for step in chord.steps]


def parts(take):
    """Each part of a take: its section, the beats it begins and ends at, its key, and the notes of the chord under any beat of it."""
    for section, first, key, chords in take.spans:
        def under(at: float, first=first, key=key, chords=chords) -> list[int]:
            return notes_of(key, chords[min(max(int((at - first) / take.beats + 1e-6), 0), len(chords) - 1)])
        yield section, first, first + section.bars * take.beats, key, under


def within(voice, first: float, last: float) -> list:
    return sorted((note for note in voice.notes if first - 1e-6 <= note.start < last - 1e-6), key=lambda note: (note.start, note.pitch))


def tunes(take) -> dict:
    """Whoever sings a tune in a take: not the slower lines under one, the twin or a solo."""
    return {name: voice for name, voice in take.voices["lead"].items() if not name.endswith((" under", " twin", " solo"))}


# --- the lead guitar's bend ----------------------------------------------------------------------

def test_the_bend_leaves_a_note_of_the_chord_where_it_is():
    # D phrygian under its E-flat chord (Vulture Colossus): E-flat and B-flat are the chord's own, and were bent to D and A.
    assert orchestra.blues(63, 2, (3, 7, 10)) == 63 and orchestra.blues(70, 2, (3, 7, 10)) == 70
    # A note that is not the chord's is bent as it was: the same E-flat over the key chord (D F A) goes to D.
    assert orchestra.blues(63, 2, (2, 5, 9)) == 62 and orchestra.blues(63, 2) == 62
    # ...but never to a semitone over a note of the chord: A mixolydian's C-sharp under E minor (E G B) goes to D, not to C over the B.
    assert orchestra.blues(61, 9) == 60 and orchestra.blues(61, 9, (4, 7, 11)) == 62
    # ...nor to a tritone over its root: in C, D under A minor (A C E) goes to C, not to the E-flat over the A.
    assert orchestra.blues(62, 0) == 63 and orchestra.blues(62, 0, (9, 0, 4)) == 60


def written_and_played(fam: orchestra.Family, number: int, monkeypatch) -> tuple:
    """A take with its lead guitar left as the tune was written, and the take as it is played: neither with the guitar's answers to its own
    long notes, which are written after the line (`Take.answer`) and would leave the two with other notes to compare."""
    with monkeypatch.context() as plain:
        plain.setattr(orchestra, "LEAD_ANSWERS", False)
        played = orchestra.Take(fam, number)
        plain.setattr(orchestra, "blues", lambda pitch, *more: pitch)
        written = orchestra.Take(fam, number)
    return written, played


def test_a_bands_lead_guitar_keeps_the_notes_the_tune_wrote_on_the_chord(monkeypatch):
    # Vulture Colossus (haunted-black-procession-3, take 3, D phrygian): the guitar held D and A under the E-flat chord for nine of twelve
    # beats, the tune's E-flat and B-flat bent off it. And a dorian and a minor song of two strong players.
    kept = 0
    for name, number in (("haunted-black-procession-3", 3), ("marsh-fever-swamp-1", 2), ("anywhere-leaden-sky-1", 1)):
        written, played = written_and_played(family_called(name), number, monkeypatch)
        was, now = written.voices["lead"]["lead guitar"].notes, played.voices["lead"]["lead guitar"].notes
        assert len(was) == len(now) and all(abs(old.start - new.start) < 1e-6 for old, new in zip(was, now)), name
        off = {"written": 0, "played": 0}
        for section, first, last, key, under in parts(played):
            for old, new in zip(was, now):
                if not first - 1e-6 <= old.start < last - 1e-6:
                    continue
                chord = under(old.start)
                if old.pitch % 12 in chord:
                    assert new.pitch == old.pitch, "%s %s, beat %.2f: the tune's %d, a note of its chord, is played %d" % (
                        name, section.part, old.start, old.pitch, new.pitch)
                    kept += 1
                elif new.pitch != old.pitch:
                    # A bent note is one of the key's five, and not a semitone over a note of the chord nor a tritone over its root.
                    assert (new.pitch - key.tonic) % 12 in orchestra.BLUES
                    assert new.pitch % 12 in chord or ((new.pitch - 1) % 12 not in chord and (new.pitch - chord[0]) % 12 != 6)
                if abs((old.start - first) / played.beats - round((old.start - first) / played.beats)) < 1e-6:
                    off["written"] += old.pitch % 12 not in chord
                    off["played"] += new.pitch % 12 not in chord
        # The notes its bars begin on are off their chords no more often than the tune's own.
        assert off["played"] <= off["written"], (name, off)
        # ...and the colour is still there: some of the notes between are bent.
        assert any(old.pitch != new.pitch for old, new in zip(was, now)), name
    assert kept > 500


def test_whoever_sings_with_the_lead_guitar_sings_its_notes(monkeypatch):
    # A second strong player has the line with the guitar at the arrivals and the summit, the rise's players have its motif and its
    # run together: every note they begin together is the same note, octaves apart. (The guitar's answers to its own long notes are
    # written after, over the whole part, and set aside here; at the arrivals and summits they fall inside the other's held note.)
    together = 0
    for answers in (False, True):
        monkeypatch.setattr(orchestra, "LEAD_ANSWERS", answers)
        for name, number in (("anywhere-leaden-sky-2", 1), ("marsh-fever-swamp-1", 2), ("anywhere-colossal-tread-1", 1),
                             ("anywhere-echo-forge-1", 2)):
            take = orchestra.Take(family_called(name), number)
            guitar = take.voices["lead"]["lead guitar"]
            others = {tag: voice for tag, voice in tunes(take).items() if tag != "lead guitar"}
            assert others, name
            for section, first, last, key, under in parts(take):
                if answers and section.sings not in ("arrival", "summit"):
                    continue
                mine: dict[float, set[int]] = {}
                for note in within(guitar, first, last):
                    mine.setdefault(round(note.start, 3), set()).add(note.pitch % 12)
                for tag, voice in others.items():
                    for note in within(voice, first, last):
                        if round(note.start, 3) in mine:
                            assert {note.pitch % 12} == mine[round(note.start, 3)], "%s %s, beat %.2f: %s plays %d, the guitar %s" % (
                                name, section.part, note.start, tag, note.pitch, sorted(mine[round(note.start, 3)]))
                            together += 1
    assert together > 1000


def test_the_twin_guitar_is_a_third_over_the_leads_own_notes():
    # Twin guitars: the second is built on the notes the lead plays, a third over each (the chord's where one is, else the key's), or the
    # whole statement a sixth under where a third over would leave the guitar's range. It was the tune two steps up, bent on its own.
    paired = 0
    takes = [orchestra.Take(orchestra.family(character_called("banner ride"), 5, "f", "F"), 1), orchestra.Take(family_called("marsh-fever-swamp-1"), 2),
             orchestra.Take(family_called("haunted-black-procession-3"), 3)]
    for take in takes:
        twin, guitar = take.voices["lead"]["lead guitar twin"], take.voices["lead"]["lead guitar"]
        inst = orchestra.INSTRUMENTS["lead guitar"]
        assert twin.notes
        mine: dict[float, list[int]] = {}
        for note in guitar.notes:
            mine.setdefault(round(note.start, 3), []).append(note.pitch)
        for note in twin.notes:
            assert inst.low <= note.pitch <= inst.high
            lead = mine[round(note.start, 3)]
            assert any(note.pitch - pitch in (3, 4, -8, -9) for pitch in lead), (take.fam.name, note.start, note.pitch, lead)
            paired += 1
    assert paired > 100


# --- the fragments -------------------------------------------------------------------------------

def test_a_quoted_bar_is_set_on_the_chord_it_is_sung_over():
    take = orchestra.Take(orchestra.family(character_called("banner ride"), 5, "f", "F"), 1)
    assert take.beats == 4.0
    key = Key(0, "minor")
    home, four = key.chord("1"), key.chord("4")
    # C D E-flat F, a beat each, written to lead on to a G that is not sung here: over the key chord its long notes are the chord's, it
    # begins where it did, and its last note goes on to the G.
    bar = Line([(0.0, 1.0, 0, 0.8), (1.0, 1.0, 1, 0.7), (2.0, 1.0, 2, 0.7), (3.0, 1.0, 3, 0.7)])
    told = take.fit(bar, home)
    assert [start for start, _, _, _ in told.notes] == [0.0, 1.0, 2.0, 3.0] and told.notes[0][2] == 0
    assert all(step % 7 in (0, 2, 4) for _, _, step, _ in told.notes), told.notes
    assert take.fit(bar, home, then=4).notes[-1][2] == 4
    # Quick notes between pass as they were written, and only the last comes to rest: C d e-flat d C b-flat, the last on to a C.
    quick = Line([(0.0, 1.0, 0, 0.8), (1.0, 0.5, 1, 0.7), (1.5, 0.5, 2, 0.7), (2.0, 0.5, 1, 0.7), (2.5, 1.0, 0, 0.7), (3.5, 0.5, -1, 0.7)])
    told = take.fit(quick, home, then=0)
    assert [step for _, _, step, _ in told.notes] == [0, 1, 2, 1, 0, 0]
    # Two bars over two chords: the second bar is moved, a step at the most, to begin on a note of its own chord (F A-flat C), and the
    # whole is moved to begin as near to where it is aimed as the first chord has a note.
    two = Line([(0.0, 2.0, 0, 0.8), (2.0, 2.0, 2, 0.7), (4.0, 2.0, 4, 0.8), (6.0, 1.0, 3, 0.7), (7.0, 1.0, 2, 0.7)])
    told = take.fit(two, [home, four], aim=2)
    assert told.notes[0][2] == 2
    assert all(step % 7 in (0, 2, 4) for start, _, step, _ in told.notes if start < 4.0), told.notes
    assert all(step % 7 in (3, 5, 0) for start, _, step, _ in told.notes if start >= 4.0), told.notes
    assert abs(told.notes[2][2] - (4 + 2)) <= 1
    # The theme's cadence is kept where the theme wrote it (`aim` None): only a long note off its chord moves.
    cadence = Line([(0.0, 2.0, 4, 0.8), (2.0, 1.0, 3, 0.7), (3.0, 1.0, 1, 0.7), (4.0, 3.0, 0, 0.9)])
    told = take.fit(cadence, [four, home], aim=None)
    assert [step for _, _, step, _ in told.notes] == [5, 3, 0, 0]
    # ...and a long note that led by step to the note after it still does: Vulture Colossus's close, D phrygian, B-flat B-flat C over the
    # E-flat chord and home to D. The C goes to the E-flat over the D, not to a third B-flat.
    phrygian = Key(2, "phrygian")
    told = take.fit(Line([(0.0, 1.0, 5, 0.8), (1.0, 1.0, 5, 0.8), (2.0, 2.0, 6, 0.8), (4.0, 3.0, 7, 0.9)]), [phrygian.chord("2"), phrygian.chord("1")], aim=None)
    assert [step for _, _, step, _ in told.notes] == [5, 5, 8, 7]
    # A long note that comes twice in a bar goes the same way both times, and not on to the note before it, which would say one note
    # four times: E-flat major, d e-flat F F and home to E-flat over the A-flat chord. The Fs go to the A-flat, and fall home.
    major = Key(3, "major")
    told = take.fit(Line([(0.0, 0.5, 6, 0.8), (0.5, 0.5, 7, 0.8), (1.0, 1.0, 8, 0.8), (2.0, 2.0, 8, 0.8), (4.0, 3.0, 7, 0.9)]),
                    [major.chord("4"), major.chord("1")], aim=None)
    assert [step for _, _, step, _ in told.notes] == [6, 7, 10, 10, 7]


SONGS = (("haunted-black-procession-3", 3), ("infernal-ash-march-1", 1), ("pastoral-lullaby-1", 2), ("anywhere-storm-rider-1", 1),
         ("pastoral-village-dance-1", 1), ("marsh-fever-swamp-1", 2), ("anywhere-colossal-tread-1", 1), ("regal-cathedral-1", 1),
         ("marsh-blackwater-waltz-1", 1), ("haunted-hearse-shuffle-1", 2))


def test_where_the_tune_is_quoted_its_long_notes_and_its_last_are_notes_of_the_chord():
    long, ends = 0, 0
    for name, number in SONGS:
        take = orchestra.Take(family_called(name), number)
        for section, first, last, key, under in parts(take):
            if section.sings not in QUOTED:
                continue
            for tag, voice in take.voices["lead"].items():
                notes = within(voice, first, last)
                for place, note in enumerate(notes):
                    on = note.pitch % 12 in under(note.start)
                    where = "%s/%d %s bar %d: %s plays %d" % (name, number, section.part, int((note.start - first) / take.beats) + 1, tag, note.pitch)
                    if note.length >= LONG:
                        assert on, where + " for %.2f beats, off its chord" % note.length
                        long += 1
                    # The end of a fragment: the voice says no more for half a beat or longer. The run into an arrival, in the rise's
                    # last bar, is not a fragment: it leads to the tune's first note.
                    run = section.sings in ("build", "climb") and note.start >= last - take.beats - 1e-6
                    after = notes[place + 1].start if place + 1 < len(notes) else None
                    if not run and (after is None or after - (note.start + note.length) >= 0.45):
                        assert on, where + " last, off its chord"
                        ends += 1
    assert long > 500 and ends > 100


def test_a_rise_runs_up_to_the_note_the_tune_begins_with():
    # The last bar of a build or a climb runs up to where the tune will begin: whoever leads the arrival ends the run a step under its
    # first note of the tune (a third or a fourth, where the run's notes are a beat long and climb the chord). It ended a seventh over.
    landed, others = 0, 0
    for name, number in (("infernal-ash-march-1", 1), ("pastoral-lullaby-1", 2), ("pastoral-village-dance-1", 1), ("regal-cathedral-1", 1),
                         ("marsh-fever-swamp-1", 2), ("anywhere-leaden-sky-1", 1)):
        take = orchestra.Take(family_called(name), number)
        whole = list(parts(take))
        for (section, first, last, key, under), (after, _, after_last, _, _) in zip(whole, whole[1:]):
            if section.sings not in ("build", "climb") or after.sings != "arrival":
                continue
            leader = take.voices["lead"][take.strong[0]]
            run = within(leader, last - take.beats, last)
            begins = [note for note in leader.notes if abs(note.start - last) < 1e-3]
            assert run and begins, name
            # It climbs (a band's lead guitar, and whoever runs with it, may play one of the key's five notes twice: the bend).
            assert all(a.pitch <= b.pitch for a, b in zip(run, run[1:])) and run[0].pitch < run[-1].pitch, name
            assert run[-1].start + run[-1].length <= last - take.breath + 0.01                     # and breathes before the bar line
            assert (0 if take.ch.band else 1) <= begins[0].pitch - run[-1].pitch <= 5, "%s: the run ends on %d, the tune begins on %d" % (name, run[-1].pitch, begins[0].pitch)
            if run[-1].length >= LONG:
                assert all(note.pitch % 12 in under(note.start) for note in run), name            # beat-long notes climb the chord
            landed += 1
            # Whoever runs with it and does not sing on lands on nothing of its own: it runs the whole run where the run always ran, an
            # octave over the run of whoever sings on, and ends it under the tune's first note by name. (Moved down with the others, it
            # moved the middle of its part, and with it the octave a low character's voice is sung in; and a player that could not
            # reach the run's first notes there ran only a part of it.)
            room = take.beats - take.breath
            step = min(take.pulse / 2 if take.fam.bpm < 110 else take.pulse, room / 2)
            count = max(int(round(room / step)), 2)
            for tag, voice in tunes(take).items():
                mine = within(voice, last - take.beats, last)
                if not mine or tag in take.strong[:2] or any(abs(note.start - last) < 1e-3 for note in voice.notes):
                    continue
                assert len(mine) == count, "%s: %s runs %d notes of the %d" % (name, tag, len(mine), count)
                assert all(a.pitch <= b.pitch for a, b in zip(mine, mine[1:])), name
                assert (begins[0].pitch - mine[-1].pitch) % 12 in range(0 if take.ch.band else 1, 6), name
                others += 1
    assert landed >= 5 and others >= 2


def test_a_run_keeps_out_of_the_lowest_notes_of_its_players_range():
    # A run a sixth under where a trombone's or the horns' tune begins came down to their lowest notes, E2 to F#2, where quick notes speak
    # late and dull; and where a slow song's tune is given to the violins an octave up (`lift_low_tune`), the violins could not play
    # those and had them an octave up, out of the run: 14 notes in 7 of the 680 first and second takes of the slow Warcraft families.
    checked = 0
    for name, number in (("highland-smelter-ward-3", 1), ("haunted-marrow-road-1", 2), ("frozen-hoarfrost-host-3", 2)):
        take = orchestra.Take(family_called(name), number)
        for section, first, last, key, under in parts(take):
            if section.sings not in ("build", "climb"):
                continue
            for tag, voice in tunes(take).items():
                run = within(voice, last - take.beats, last)
                if run and any(abs(note.start - last) < 1e-3 for note in voice.notes):         # whoever sings on
                    assert min(note.pitch for note in run) >= orchestra.INSTRUMENTS[voice.instrument].low + 3, (name, section.part, tag, run[0].pitch)
                    checked += 1
    assert checked >= 4


def test_a_low_characters_voice_sung_an_octave_down_takes_its_run_with_it(monkeypatch):
    # A low character's voice whose tune sits at A4 or over is sung an octave down once the take is written (`sing_low`), where all but a
    # few of its notes can go. Run a sixth under where its tune begins, the run's lowest notes could not go: where they were more than a
    # few the whole voice stayed an octave up through the song (27 voices over takes 1 and 2 of every eighth family), and where they were
    # fewer the run came apart, its first notes an octave over the rest (57 of 828 runs of a voice that sings on, 52 of 886 of one that
    # does not; 1 and 2 as it was). The run goes down with the tune or is not sung: it comes to rest under the tune's first note an
    # octave down, all of it, or the player waits for the tune (the choir of haunted-requiem-4, its tune beginning at D3, in the lowest
    # minor third of the choir's range).
    # (That the voice is sung an octave down is read from sing_low as it does it: every note of the voice that can go goes down an
    # octave. Its middle afterwards is no witness: sing_low moves a voice once, and one whose middle was over A5 is still over A4 an
    # octave down, as the mended tunes, 2026-12-04, have coast-tide-cave-4's violins: B-flat 5, now B-flat 4.)
    seen: dict = {}
    plain = orchestra.Take.sing_low

    def watched(self) -> None:
        voice = self.voices["lead"][seen["tag"]]
        low = orchestra.INSTRUMENTS[voice.instrument].low
        was = [note.pitch for note in voice.notes]
        plain(self)
        now = [note.pitch for note in voice.notes]
        seen["down"] = now != was and now == [pitch - 12 if pitch - 12 >= low else pitch for pitch in was]

    monkeypatch.setattr(orchestra.Take, "sing_low", watched)
    landed = 0
    for name, number, tag in (("haunted-requiem-4", 1, "choir"), ("frozen-ice-fields-4", 2, "violins slow"), ("coast-tide-cave-4", 2, "violins slow"),
                              ("marsh-fever-swamp-2", 1, "clarinet"), ("frozen-hoarfrost-host-3", 2, "brass")):
        seen.update(tag=tag, down=False)
        take = orchestra.Take(family_called(name), number)
        voice = take.voices["lead"][tag]
        assert take.ch.low and seen["down"], (name, tag)
        for section, first, last, key, under in parts(take):
            if section.sings not in ("build", "climb"):
                continue
            run = within(voice, last - take.beats, last)
            assert all(b.pitch - a.pitch >= -2 for a, b in zip(run, run[1:])), (name, tag, section.part, [note.pitch for note in run])
            begins = [note for note in voice.notes if abs(note.start - last) < 1e-3]
            if run and begins:
                assert 1 <= begins[0].pitch - run[-1].pitch <= 5, (name, tag, section.part, run[-1].pitch, begins[0].pitch)
                assert run[0].pitch >= orchestra.INSTRUMENTS[voice.instrument].low + 3, (name, tag, section.part, run[0].pitch)
                landed += 1
    assert landed >= 4


# --- the ending ----------------------------------------------------------------------------------

def test_the_close_keeps_the_themes_cadence_and_ends_on_the_key_chord():
    # The theme's last two bars come home to the key note, and the close sang them moved bodily to begin on its own chord: the seventh
    # or the second held three beats over the key chord, then the last note. They are sung where the theme has them, set so that the
    # key note falls on the key chord, and the song's last note is the key note or, where the take leaves the story open, its fifth.
    for name, number in SONGS:
        take = orchestra.Take(family_called(name), number)
        section, first, last, key, under = list(parts(take))[-1]
        assert section.sings == "close" and section.bars >= 4
        home = notes_of(key, key.chord("1"))
        solo = [note for note in within(take.voices["lead"][take.solo], first, last) if note.length >= LONG]
        held, cadence = solo[-1], solo[-2]
        where = "%s/%d" % (name, number)
        assert cadence.pitch % 12 == key.tonic and under(cadence.start) == home, where
        assert held.pitch % 12 == (key.tonic if take.rest == 0 else home[-1]) and under(held.start) == home, where
        assert held.start > cadence.start and held.start + held.length >= last - 1e-6, where       # held to the end and past it
        every = [note for voice in take.voices["lead"].values() for note in within(voice, first, last) if note.length >= LONG]
        assert max(every, key=lambda note: note.start) is held, where
        # Nothing of the theme's cadence is lost: the bar before the key note is sung too.
        assert [note for note in within(take.voices["lead"][take.solo], cadence.start - take.beats, cadence.start)], where
