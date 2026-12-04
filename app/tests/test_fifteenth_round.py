"""The fifteenth round (2026-12-04): three dark Knight Rock characters of the house band's own, for the pastoral walks, the caves and the coast,
where no dark family of the house band's had room for another take and every family still to make was a band's. In four, in dark modes; named
at the end of the characters, so that no family made before changes its name, title or seed."""
from __future__ import annotations

from freerock.studio import build, orchestra

NEW = ("rust furrow", "tar harbour", "slag pit")


def test_the_fifteenth_rounds_characters_are_the_house_bands_own_dark_and_in_four():
    characters = {character.name: character for character in orchestra.CHARACTERS}
    for name in NEW:
        character = characters[name]
        assert character.style == "knight" and character.band and character.dark
        assert set(character.modes) <= {"minor", "dorian", "phrygian"} and character.metres == ("4/4",)
        assert character.role == "depths" or orchestra.settings_of(character)
    families = [fam for fam, _ in build.plan() if fam.character.name in NEW]
    own = [fam for fam in families if not orchestra.band_of(fam, 1)]
    assert len(families) == 12 and len(own) == 9
    for fam in own:
        assert str(fam.metre) == "4/4" and fam.key.mode in ("minor", "dorian", "phrygian")


def test_no_family_made_before_the_fifteenth_round_changes(monkeypatch):
    whole = {fam.name: (fam.title, fam.seed) for fam, _ in build.plan()}
    monkeypatch.setattr(build, "CHARACTERS", tuple(character for character in orchestra.CHARACTERS if character.name not in NEW))
    before = {fam.name: (fam.title, fam.seed) for fam, _ in build.plan()}
    assert before and all(whole.get(name) == made for name, made in before.items())
    assert len(whole) - len(before) == 12
