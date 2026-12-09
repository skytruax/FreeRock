"""The composer: Knight Rock's and Warcraft's songs written afresh (2026-12-04), material first, then form, then the players.

The writer before it (orchestra.Take) chose who sings, the pad, the figures and the groove by turns of the take's number
before any tune existed, wrote the accompaniment without looking at the tune, quoted a bar or two of the tune in the
opening, the rises and the close and left it hanging, stacked fifteen voices at the summit with the tune inside them, and
moved notes after writing them (a lead guitar onto its pentatonic, a band's instruments into range note by note). The
owner heard it as random (2026-12-04: "the new arrangements feel random and unmusical"). This writer does the work in the
other order, and keeps the families as they are: their keys, tempi, metres, changes and sections.

1. MATERIAL (`material`, `accompany`, `song.Material`), before any instrument is chosen, in steps of the scale.
   - A motif: a rhythm of a bar (two where bars are short) with one leap or a skip or two, a long note, counted from the
     chord's root so that it keeps its intervals in sequence over any chord.
   - Two themes, each a period of eight units: motif, answer, the motif in sequence, a half close on a long note that is not
     the key note and a breath; the motif again, the one high point, the drive, home on the key note, held, and a breath.
     Every note longer than a beat or on a strong beat is on the chord; the others pass by step or turn. The second theme
     is broad where the first is busy, in another register, on another rhythm and shape, and comes home on the first's
     cadence rhythm.
   - The line under each theme: it moves where the tune holds and holds where it moves, in thirds and sixths at the
     cadences, never crossing the tune or rubbing a second or a seventh against a note it holds.
   - The accompaniment's own identity: a heavy band's riff (power chords with air between, a lick into the next root) or
     the character's figure (a tread, a lilt, a slow pulse, broken chords), and a bass written with the kick.
2. FORM (`arrange.Song`): each of the family's sections has its part in a story whose energy is the family's own levels:
   the opening sets the ground; a theme is said whole, plainly the first time and enriched when it returns; a rise
   develops the motif (in sequence with its answer, then its head, then its head in diminution, climbing) and rolls into
   the arrival; the valley is one player over a drone (the key note
   and its fifth held low, never on a reed) and space; the summit is the tune by everyone in five roles (tune, the line
   under it, harmony, bass, drums), a band's beginning with its lead guitar's solo on the tune; the close brings a phrase
   home to the key note under the band's last stroke, then silence.
3. ORCHESTRATION (`cast`), after the material exists: each singer is one whose range holds its theme whole; doubles are in
   unison or octaves, whole; the line under is played in the tenor; the harmony is voiced under the tune; a band's or a
   company's own instruments are chosen among, with their own ranges, and nothing is moved after it is written.
4. The rhythm section (`drums`) is the character's groove data, laid with the form; the bass strikes with the kick. An
   orchestra's fights and heavy walks have the war drums, the frame drums, the cymbal's swell into a moment, the deep
   stroke and the gong besides (`battery`): building in the rises, striking the moments, resting in the valley.
5. Playing: each note as hard as its section's energy, shaped by its phrase; the old writer's pedals and breaths by role.

Every draw is a `random.Random` of the take's own, named for what it decides (`song.stream`): the same family and take
always write the same song. A sheet says which writer and which edition wrote it (`build.write`).
"""
from __future__ import annotations

from .arrange import EDITION, Song

NAME = "compose"


def write(fam, take: int) -> Song:
    """A take of a family, written by this composer (the object `build.write` reads its voices from)."""
    return Song(fam, take)


__all__ = ["EDITION", "NAME", "Song", "write"]
