"""Every other take of a guitar-led Knight Rock family of the house's own has its tune on the fiddle as it is first written
(orchestra.fiddle_turn, 2026-12-03: the fiddle demo, four held guitar-led songs given to a fiddle, none fell, +0.06/+0.07 on average, Warlord
Fury +0.17/+0.12; 99 of the house's 189 judged Knight songs had shared one lead section): the demo's own move, every other note as it was; an
odd take, a band's take and a tune another instrument carries keep theirs, and the guitar keeps its solo."""
from __future__ import annotations

import pytest

from freerock.studio import build, orchestra
from freerock.studio.score import Sheet, Voice

PLAN = {fam.name: fam for fam, _ in build.plan()}
# The turn is the old writer's (build.write makes it only on orchestra.Take's first drafts): a test that writes through
# build.write writes with that writer (`old_writer`, conftest.py).


def _busiest(sheet: Sheet) -> Voice:
    lead = {tag: voice for tag, voice in sheet.parts["lead"].items() if voice.notes and not tag.endswith(" at the moments")}
    return lead[max(lead, key=lambda tag: len(lead[tag].notes))]


def _notes(sheet: Sheet) -> dict[tuple[str, str], tuple]:
    return {(channel, tag): (voice.instrument, tuple((note.start, note.length, note.pitch, note.loud) for note in voice.notes))
            for channel, parts in sheet.parts.items() for tag, voice in parts.items()}


@pytest.mark.usefixtures("old_writer")
def test_an_even_take_of_a_guitar_led_family_has_its_tune_on_the_fiddle_and_nothing_else_changes(monkeypatch):
    fam = PLAN["pastoral-banner-ride-1"]
    turned = build.write(fam, 2)
    monkeypatch.setattr(orchestra, "GUITAR_TURN", {})
    plain = build.write(fam, 2)
    tune, was = _busiest(turned), _busiest(plain)
    assert was.instrument == "lead guitar" and tune.instrument == "fiddle"
    assert [(note.start, note.length) for note in tune.notes] == [(note.start, note.length) for note in was.notes]
    assert len({note.pitch - old.pitch for note, old in zip(tune.notes, was.notes)}) == 1                   # the tune itself, by whole octaves
    a, b = _notes(turned), _notes(plain)
    differ = {key for key in set(a) | set(b) if a.get(key) != b.get(key)}
    assert differ and all(a[key][0] == "fiddle" for key in differ if key in a)
    solo = turned.parts["lead"].get("lead guitar solo")
    assert solo is None or solo.instrument == "lead guitar"                                                  # the guitar keeps its solo
    assert "its tune (lead guitar) given from lead guitar" in turned.history[-1]["why"] and "GUITAR_TURN" in turned.history[-1]["why"]
    assert "GUITAR_TURN" not in plain.history[-1]["why"]


@pytest.mark.usefixtures("old_writer")
def test_an_odd_take_and_a_bands_take_keep_the_guitar(monkeypatch):
    fam = PLAN["pastoral-banner-ride-1"]
    odd = build.write(fam, 3)
    assert "GUITAR_TURN" not in odd.history[-1]["why"]
    monkeypatch.setattr(orchestra, "GUITAR_TURN", {})
    assert _notes(build.write(fam, 3)) == _notes(odd)                                                       # the same with the turn off
    monkeypatch.setattr(orchestra, "GUITAR_TURN", {"knight": ("lead guitar", "fiddle")})
    sheet = build.write(fam, 2)
    monkeypatch.setattr(orchestra, "GUITAR_TURN", {})
    sheet = build.write(fam, 2)                                                                              # its guitar-led first draft
    monkeypatch.setattr(orchestra, "GUITAR_TURN", {"knight": ("lead guitar", "fiddle")})
    band = next(iter(orchestra.BANDS))
    monkeypatch.setattr(orchestra, "band_of", lambda fam, take: band)                                       # a band's take: its own
    before = _notes(sheet)
    assert orchestra.fiddle_turn(sheet, fam, 2) == "" and _notes(sheet) == before
