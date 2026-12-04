"""What the tests share."""
import pytest


@pytest.fixture
def old_writer(monkeypatch):
    """`build.write` with the writer before the composer (orchestra.Take: `FREEROCK_COMPOSER=take`), for a test of what
    that writer writes: its valleys, its harmonica's solos, its doubled basses, its songs in five and seven, a band's
    sound given over to the notes it wrote, and its mends of the first draft (orchestra.lift_low_tune,
    orchestra.fiddle_turn)."""
    monkeypatch.setenv("FREEROCK_COMPOSER", "take")
