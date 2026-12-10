"""House's composer (2026-12-09): a House take written afresh, material first, then the arc, then the playing.

The writer before it (studio.house, `Take`) drew its bass figure, its stab figure, its hats and its scene from a hash of the
family's name, wrote no layer against another (a "rolling" bass struck between the kicks of a four on the floor, and half
its songs had another kick), laid its hook over the wrong bars of the loop until 2026-12-04, and said a tune's eight
two-bar phrases as six to eight different ones, so that a riff was never a loop. The owner heard House as the one style
that "still sucks" (2026-12-09), after the Knight Rock the composer had written afresh was let in. This writer keeps every
family as it is planned: its key, tempo, chord loop, kick, sections and palette, and the act that plays each take
(club.act_of). It writes to the same desk: what club's `_write` read of the old writer (`Song.heard`, a `club.Heard`, and
the take's sections, seed, meta and frames), so that everything after the writing, the act's sounds, the mix, the levels
and the bucket, is as it was.

1. MATERIAL, before any sound is chosen (`material`, `groove`, `harmony`).
   - The hook: two bars (four, in some takes, over a loop that changes chord every bar), sung (a syncopated call and a
     landing), a riff (a cell of the chord's notes over a three-three-two), or a hard song's riff in its family's way.
     Every note on a beat or longer than an eighth is a note of its chord; the others pass or turn. One leap or a
     syncopation of its own, three to six pitches, one high point. Its answer comes down to a long root; its development,
     the second half of the song's, says the call again a third higher to a new high point, and never stays under the
     hook's own (since 2026-12-10: made again to reach it, or the next most catchy hook taken, `material._reaching`).
   - The phrase is eight bars: A A' A B, or A B where the hook is four bars; in the second half of a song A A' V B (or V B).
     Over other chords than its own a statement keeps its rhythm and as many of its notes as the rule lets it, or moves
     with the root, whichever keeps more; every section starts at the top of the loop, so a phrase is the same notes
     wherever it comes: a riff is a loop.
   - The groove as one: the family's kick, the backbeat on two and four, hats that breathe with the section, and a bass
     that never strikes where the kick does, moves with the changes and leads into each new root by step.
   - The harmony under the hook: a pad and stabs voiced with the least movement, never over the hook while it sounds; an
     arpeggio (where the hook is sung) that plays in the hook's rests and stays under it while it holds a note.
2. THE ARC (`arrange.Song.plan`): the open sets the groove (the kick, the hats, the bass filtered); the first theme builds a
   layer every eight bars; a rise breaks down (no kick: the pad and the hook) and builds (a roll, a riser, the bass in
   eighths, the last beat empty); the drop has everything, the second synth from its half; the second theme is the
   breakdown (no kick, the pad and the hook's development alone); the last drop is the fullest; the close lets the layers
   go in the reverse of the order they came in. One energy rises to one moment, the last drop. A fight keeps its kick
   through its second theme; a calm song (an inn, a camp, a night) has no roll, riser or second synth. Since 2026-12-10
   the arc is read off the sheet (`arc_faults`, from club.write): where its busiest eight bars would not be in the last
   drop, or the last drop would not stand over the first, the take is written again with its last drop given what the
   drops before it lack (LIFTS: the hats open, both percussion figures, the stabs over the arpeggio).
3. THE PLAYERS (`arrange.Song.cast`): the act's own instruments (or the palette's, for House's own act), each line written
   in its player's range, whole; nothing is folded or swapped afterwards.
4. PLAYING: how hard each note is by the section's energy and its role; the hook swelling to its high point, the drums
   leaning on the off-beat, the pad swelling through each phrase; each part's brightness (its low-pass at the desk)
   opening across builds and rises, open at a drop, shut in a breakdown.

Every draw is a `random.Random` of the take's own, named for what it decides (`material.stream`), so the same family and
take always write the same sheet. `club.HOUSE_COMPOSER` chooses this writer or the old one (FREEROCK_HOUSE_COMPOSER=old);
a sheet says which wrote it (`about["writer"]`).
"""
from __future__ import annotations

from .arrange import EDITION, LIFTS, NAME, Song, arc_faults


def write(fam, take: int) -> Song:
    """A take of a House family, written by this composer (the object club's desk reads its notes from)."""
    return Song(fam, take)


__all__ = ["EDITION", "LIFTS", "NAME", "Song", "arc_faults", "write"]
