"""A Knight Rock theme is not sung by a mandolin where another can sing it over the band (orchestra.WEAK_TUNE, 2026-11-28: the day's swaps
`revise-1128b`, Soot Toll's mandolin given to the fiddle +0.19 on SongEval's mean; the mandolin's tunes pass 1 of 11. The whistle was in it at
noon and left it the same afternoon: the liked songs' whistle tunes passed 5 of 9.)"""
from __future__ import annotations

from dataclasses import replace

from freerock.studio import orchestra


def _character(style: str, **changes) -> orchestra.Character:
    base = next(each for each in orchestra.CHARACTERS if each.style == style and not each.form)      # (every Knight Rock character is a band's)
    return replace(base, **changes)


def _take(character: orchestra.Character, take: int = 1) -> orchestra.Take:
    return orchestra.Take(orchestra.family(character, 31, "f", "F"), take)


WEAK = orchestra.WEAK_SINGERS["knight"]


def test_the_weak_voice_sings_high_so_the_first_mend_never_moved_it_and_the_whistle_is_not_one():
    assert all(orchestra.INSTRUMENTS[name].home >= orchestra.SINGS_OVER for name in WEAK)
    assert "mandolin" in WEAK and "whistle" not in WEAK and not orchestra.WEAK_SINGERS.get("warcraft")


def test_a_character_whose_only_lead_is_a_mandolin_has_its_first_theme_sung_by_its_fiddle():
    character = _character("knight", leads=("mandolin",), strong=("fiddle",))          # gallows row: Soot Toll
    for number in (1, 2, 3):
        take = _take(character, number)
        assert take.solo == take.mate == "fiddle" and take.other not in WEAK and take.other != take.solo


def test_a_mandolin_whose_turn_it_is_sings_neither_theme_where_the_fiddle_can():
    character = _character("knight", leads=("fiddle", "mandolin"), strong=("fiddle",))
    for number in (1, 2):
        take = _take(character, number)
        assert take.solo == "fiddle" and take.mate not in WEAK and take.third not in WEAK


def test_the_second_theme_is_not_a_weak_voices_where_another_can_sing_it():
    # The lead guitar (G4) sings the first theme, and the mandolin, five semitones over it, is far enough from it to be drawn for the second.
    character = _character("knight", leads=("mandolin",), strong=("lead guitar",), under=("mandolin", "cello", "viola"))
    for number in (1, 2, 3, 4, 5):                      # (with the mandolin left in the second theme's pool, take 4 draws it)
        take = _take(character, number)
        assert take.solo == "lead guitar" and take.other not in WEAK and take.hush not in WEAK


def test_where_nobody_else_can_sing_the_second_theme_the_weak_voice_still_does():
    # A mandolin and a fiddle and nobody else to sing: the writer keeps two singers (test_studio: the two themes can be told apart), and the
    # fiddle has the first, the one heard most.
    character = _character("knight", leads=("mandolin",), strong=("fiddle",), under=(), pads=("strings slow",))
    for number in (1, 2):
        take = _take(character, number)
        assert take.solo == "fiddle" and take.other == "mandolin"


def test_a_character_with_no_other_singer_that_high_is_sung_as_it_was():
    character = _character("knight", leads=("mandolin",), strong=("viola", "mandolin"))    # outriders fire: the viola sits under G4
    assert _take(character, 1).solo == "mandolin"


def test_a_fast_songs_whistle_and_warcraft_keep_their_tunes():
    knight = _character("knight", leads=("whistle", "fiddle"), strong=("fiddle",), bpm=(120, 120))     # open road's, 121-123 bpm, pass 5 of 7
    assert "whistle" in {_take(knight, number).solo for number in (1, 2)}
    warcraft = _character("warcraft", leads=("whistle", "cello"), strong=("violins",), bpm=(80, 80))
    assert {_take(warcraft, number).solo for number in (1, 2)} == {"whistle"}


def test_a_slow_songs_whistle_gives_its_tune_to_the_fiddle():
    # (2026-11-28, evening: slow Knight whistle tunes pass 2 of 9, and the seven given to the fiddle an octave down all rose.)
    slow = _character("knight", leads=("whistle",), strong=("fiddle",), bpm=(80, 80))      # moon glade's, 84-86 bpm; last drink's 74
    for number in (1, 2, 3):
        take = _take(slow, number)
        assert take.solo == "fiddle" and take.mate == "fiddle"
    assert orchestra.SLOW_BPM == 100.0 and orchestra.SLOW_WEAK["knight"] == ("whistle",)
    edge = _character("knight", leads=("whistle",), strong=("fiddle",), bpm=(100, 100))    # at the line the whistle sings: only slower is slow
    assert _take(edge, 1).solo == "whistle"


def test_the_switch_gives_a_slow_songs_whistle_back_its_tune(monkeypatch):
    slow = _character("knight", leads=("whistle",), strong=("fiddle",), bpm=(80, 80))
    mended = _take(slow, 1)
    monkeypatch.setattr(orchestra, "WEAK_TUNE", False)
    before = _take(slow, 1)
    assert mended.solo == "fiddle" and before.solo == "whistle"
    assert mended.tune.notes == before.tune.notes                                       # no draw of the take's is spent on it


def test_the_switch_puts_the_weak_voice_back_and_the_notes_are_the_same_either_way(monkeypatch):
    character = _character("knight", leads=("mandolin",), strong=("fiddle",))
    mended = _take(character, 1)
    monkeypatch.setattr(orchestra, "WEAK_TUNE", False)
    before = _take(character, 1)
    assert before.solo == "mandolin" and mended.solo == "fiddle"
    assert mended.tune.notes == before.tune.notes and mended.second.notes == before.second.notes      # no draw of the take's is spent on it
