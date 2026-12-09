"""The sounds: which real instruments play what the writers write.

The writers name their instruments ("violins", "horns", "harp", "kit orchestra"). Here each
name is given its PLAYERS: recorded instruments from the sample sets on the drive, played by
the sfizz sampler in REAPER; drum-kit plug-ins; and patches of synths. A written instrument
can have several: the bowed recording for its long notes and the short-bow one for its quick
notes; one section for its low notes and another for its high ones; two drum kits and a third
set of drums for the war drums; a sub underneath.

RECORDED is every recorded instrument there is (a folder of single notes, and how to play
them). STROKES and KIT_STROKES are the drums, DRUMS the big drums made of several, KIT_PLUGS
what the drum-kit plug-ins take over. SOUNDS is the writers' names. Each recorded instrument
is written out as an instrument for the sampler (studio.sfz) as what it is: a section that
was recorded as a section is played as recorded, a soloist is one player, and the brass,
which was recorded soft, medium and loud at every semitone, swells through its three
strengths and is made into small sections from neighbouring semitones. A line of single notes
is slurred. Each instrument sits on a REAPER track with the few effects its family gets
(`chain`). `levels` plays each one alone to measure how loud it is and, where the same
instrument is among the recordings that were liked (studio.ear), what its top needs; `lines`
turns one written voice into the REAPER tracks that play it.

    uv run --no-sync python -m freerock.studio.sounds        write and measure every instrument

The sample sets: VSCO 2 Community Edition and VCSL (Versilian Studios, CC0), TinySOL (IRCAM,
CC BY 4.0), Big Rusty Drums (Karoryfer, CC0), the FreePats bagpipe (Gilles Sadowski, CC0); the
AVL drum kits (Glen MacArthur, CC BY-SA 3.0). See tools/stems/README.md.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import desk, muse, programs, reaper, samples, sfz
from .orchestra import OWN_SNARES
from .samples import SAMPLES, Patch
from .score import Note, Voice

PATCHES = desk.VAR / "reaper" / "patches"          # each recorded instrument as read (kept, since reading measures every recording)
LEVELS = desk.TEMPLATES / "levels.json"            # how many dB each template is turned by, to play at LEVEL
LEVEL = -30.0                                      # LUFS: every instrument alone, at a firm strength, is brought to this
V2, VC, SOL, FP = "vsco2/", "vcsl/", "tinysol/", "freepats/"
_STR, _WW, _BR = V2 + "Strings/", V2 + "Woodwinds/", V2 + "Brass/"
_EDGE = VC + "Aerophones/Edge-blown Aerophones/"
_ZITH = VC + "Chordophones/Zithers/"
_COMP = VC + "Chordophones/Composite Chordophones/"
_IDIO = VC + "Idiophones/Struck Idiophones/"
_PLUCK = VC + "Idiophones/Plucked Idiophones/"
_MEMB = VC + "Membranophones/Struck Membranophones/"

LONG = dict(attack=70.0, release=330.0, floor=-8.0)            # a bow or a breath: speaks softly, rings on a little
SLOW = dict(attack=260.0, release=560.0, floor=-8.0)           # the same, swelling in
WIND = dict(attack=35.0, release=220.0, floor=-8.0)
SHORT = dict(held=False, release=350.0, floor=-10.0)           # one stroke: the recording plays to its end
RINGS = dict(held=False, release=600.0, floor=-12.0)           # plucked or struck and left to ring
DAMPED = dict(held=True, release=160.0, floor=-12.0, loops=False)      # struck, and stopped when the key is let go

# name -> (folder of recordings under var/samples, how they are played)
RECORDED: dict[str, tuple[str, dict]] = {
    # --- strings (sections of VSCO 2; its double bass and one violin are solo players) ---
    "violins long": (_STR + "Violin Section/susVib", LONG), "violins slow": (_STR + "Violin Section/susVib", SLOW),
    "violins short": (_STR + "Violin Section/Spic", SHORT), "violins pizz": (_STR + "Violin Section/Pizz", RINGS),
    "violins trem": (_STR + "Violin Section/Trem", LONG),
    "violas long": (_STR + "Viola Section/susvib", LONG), "violas slow": (_STR + "Viola Section/susvib", SLOW),
    "violas short": (_STR + "Viola Section/spic", SHORT), "violas pizz": (_STR + "Viola Section/pizz", RINGS),
    "violas trem": (_STR + "Viola Section/trem", LONG),
    "celli long": (_STR + "Cello Section/susvib", LONG), "celli slow": (_STR + "Cello Section/susvib", SLOW),
    "celli short": (_STR + "Cello Section/spic", SHORT), "celli pizz": (_STR + "Cello Section/pizzT", RINGS),
    "celli trem": (_STR + "Cello Section/trem", dict(LONG, like="celli long")),
    "basses long": (_STR + "Solo Contrabass/SusVib", LONG), "basses slow": (_STR + "Solo Contrabass/SusVib", SLOW),
    "basses short": (_STR + "Solo Contrabass/Spic", SHORT), "basses pizz": (_STR + "Solo Contrabass/Pizz", RINGS),
    "basses trem": (_STR + "Solo Contrabass/Trem", LONG),
    "violin long": (_STR + "Solo Violin/Arco Vib", dict(LONG, attack=45.0)), "violin short": (_STR + "Solo Violin/spic", SHORT),
    "violin pizz": (_STR + "Solo Violin/Pizz", RINGS),
    # --- woodwinds ---
    "flute long": (_WW + "Flute/susvib", WIND), "flute plain": (_WW + "Flute/susNV", WIND), "flute warm": (_WW + "Flute/expvib", WIND),
    "flute short": (_WW + "Flute/stac", SHORT),
    "piccolo long": (_WW + "Piccolo/Sus", WIND), "piccolo short": (_WW + "Piccolo/Stac", SHORT),
    "oboe long": (_WW + "Oboe/Vib", WIND), "oboe plain": (_WW + "Oboe/Sus", WIND), "oboe short": (_WW + "Oboe/Stacc", SHORT),
    # The clarinet and the bassoon are TinySOL's: every semitone played soft, medium and loud. A clarinet has no
    # vibrato, and its tone changes more from soft to loud than any other woodwind's; one recording cannot do that.
    "clarinet long": (SOL + "Winds/Clarinet_Bb/ordinario", WIND), "clarinet short": (_WW + "Clarinet/stac", SHORT),
    "bassoon long": (SOL + "Winds/Bassoon/ordinario", WIND), "bassoon plain": (_WW + "Bassoon/sus", WIND), "bassoon short": (_WW + "Bassoon/stac", SHORT),
    "recorder high long": (_EDGE + "Baroque Soprano Recorder/Sustain", WIND), "recorder high short": (_EDGE + "Baroque Soprano Recorder/Staccato", SHORT),
    "recorder long": (_EDGE + "Baroque Alto Recorder/SusVib", WIND), "recorder short": (_EDGE + "Baroque Alto Recorder/Staccato", SHORT),
    "recorder low long": (_EDGE + "Baroque Tenor Recorder/SusVib", WIND), "recorder low short": (_EDGE + "Baroque Tenor Recorder/Staccato", SHORT),
    "recorder bass long": (_EDGE + "Baroque Bass Recorder/SusVib", WIND),
    "ocarina long": (_EDGE + "Ocarina, Small/Sustain", WIND), "ocarina short": (_EDGE + "Ocarina, Small/Staccato", SHORT),
    # A chromatic harmonica (a Hohner Super 64), with its own vibrato on the held notes and its accented notes for the short ones.
    "harmonica long": (VC + "Aerophones/Free Aerophones/Harmonica-Hohner-Super64/Sustains/Vib", dict(WIND, attack=20.0, release=160.0)),
    "harmonica short": (VC + "Aerophones/Free Aerophones/Harmonica-Hohner-Super64/Sustains/Accented", dict(WIND, attack=6.0, release=110.0)),
    # (2026-11-21: "You gotta work on your fucking harmonica. Look up John Popper".) A blues harp: Hohner Special 20s, the
    # diatonic harmonica of the blues and of John Popper's first records, where the Super 64 above is a chromatic harmonica,
    # smooth and even, its vibrato on every held note. VCSL recorded two, in C (its C, E and G) and in F (its F, A and C), three
    # notes an octave each: together nearly every whole step from C3 to F6, so no note is stretched more than a tone
    # (samples/merged/blues-harp, links to their recordings). Held straight; the staccato takes for the quick notes (the F
    # harp's, two of each, the C harp's E and G between them); the hand vibrato's wah, cupped, for the wails.
    "blues harp long": ("merged/blues-harp/long", dict(WIND, attack=10.0, release=120.0)),
    "blues harp short": ("merged/blues-harp/short", dict(WIND, attack=3.0, release=70.0)),
    "blues harp wail": ("merged/blues-harp/wail", dict(WIND, attack=12.0, release=160.0)),
    # The accordion is TinySOL's (IRCAM, CC BY 4.0): every semitone from A1 played soft, medium and loud, most of them
    # twice more. Until 2026-11-18 the harmonica stood in for it, whose recordings go only from C4 to C6: an accordion's
    # chords from F3 were a harmonica stretched, and reedy where an accordion is full.
    "accordion long": (SOL + "Keyboards/Accordion/ordinario", dict(WIND, attack=30.0, release=200.0)),
    "accordion short": (SOL + "Keyboards/Accordion/ordinario", dict(WIND, attack=6.0, release=100.0)),
    # FreePats' bagpipe (CC0): a bagpipe in G recorded by Gilles Sadowski in 2020, its chanter from F4 to G5, two takes a
    # note, its scale its own (28 to 67 cents under A 440, both takes of a note agree, so each note is tuned to the
    # band's). It plays the bagpipe's tunes since 2026-11-18 (heard against the english horn and chosen: "new horn sounds
    # better"); held drones stay the english horn ("pipe drone", see the handbook, 8.8).
    "bagpipe long": (FP + "Bagpipe/chanter", dict(WIND, attack=20.0, release=150.0, cents_within=80.0)),
    "bagpipe short": (FP + "Bagpipe/chanter", dict(WIND, attack=5.0, release=90.0, cents_within=80.0)),
    # --- brass: TinySOL (IRCAM, CC BY 4.0), every semitone played soft, medium and loud, with no vibrato ---
    # Brass is the family that changes most with strength: a horn played loud is twenty decibels louder than one
    # played soft and has twenty-five more above 2.5 kHz. The brass there was before (VSCO 2) had one strength, a
    # mellow one, and its trumpet a wide vibrato; nothing on the desk makes that blaze. The short notes are the
    # same recordings begun at once and let go at once.
    "horn long": (SOL + "Brass/Horn/ordinario", dict(WIND, attack=40.0, release=240.0)),
    "horn short": (SOL + "Brass/Horn/ordinario", dict(WIND, attack=8.0, release=110.0)),
    "horn muted": (_BR + "F Horn/mute", WIND),
    "trumpet long": (SOL + "Brass/Trumpet_C/ordinario", dict(WIND, attack=30.0, release=200.0)),
    "trumpet short": (SOL + "Brass/Trumpet_C/ordinario", dict(WIND, attack=6.0, release=90.0)),
    "trombone long": (SOL + "Brass/Trombone/ordinario", dict(WIND, attack=40.0, release=230.0)),
    "trombone short": (SOL + "Brass/Trombone/ordinario", dict(WIND, attack=8.0, release=110.0)),
    "tuba long": (SOL + "Brass/Bass_Tuba/ordinario", dict(WIND, attack=50.0, release=240.0)),
    "tuba short": (SOL + "Brass/Bass_Tuba/ordinario", dict(WIND, attack=10.0, release=120.0)),
    # --- keys and things plucked ---
    "organ loud": (_EDGE + "Pipe Organ/Loud", dict(attack=25.0, release=260.0, floor=-3.0)),
    "organ quiet": (_EDGE + "Pipe Organ/Quiet", dict(attack=25.0, release=260.0, floor=-3.0)),
    "small organ": (_EDGE + "Renaissance Organ/8'", dict(attack=15.0, release=140.0, floor=-3.0)),
    "small organ high": (_EDGE + "Renaissance Organ/4'", dict(attack=15.0, release=140.0, floor=-3.0)),
    "harp": (_COMP + "Concert Harp", RINGS), "folk harp": (_COMP + "Folk Harp", RINGS),
    "strumstick": (_COMP + "Strumstick/Finger", RINGS),
    "psaltery": (_ZITH + "Psaltery, Bowed and Plucked/Pluck", RINGS), "psaltery bowed": (_ZITH + "Psaltery, Bowed and Plucked/LongBow", LONG),
    "zither": (_ZITH + "Dan Tranh/Normal", RINGS), "zither bent": (_ZITH + "Dan Tranh/Vibrato", RINGS),
    "harpsichord": (_ZITH + "Harpsichord, French/Sustains", DAMPED),
    "piano": (_ZITH + "Grand Piano, Steinway B/NoSus", dict(DAMPED, release=220.0)),
    "kalimba": (_PLUCK + "Kalimba, Tanzania", RINGS), "mbira": (_PLUCK + "Mbira dzaVadzimu Nyamaropa, Zimbabwe, Low B", RINGS),
    # --- tuned things that are struck ---
    "glock": (_IDIO + "Glockenspiel", RINGS), "tube glock": (_IDIO + "Tubular Glockenspiel", RINGS),
    "xylophone": (_IDIO + "Xylophone/Medium Mallets", RINGS), "marimba": (_IDIO + "Marimba", RINGS),
    "balafon": (_IDIO + "Balafon/Soft Mallet", RINGS),
    "vibes": (_IDIO + "Vibraphone/Soft Mallets", RINGS), "vibes bowed": (_IDIO + "Vibraphone/Bowed", dict(LONG, attack=200.0, release=900.0)),
    "tubular bells": (_IDIO + "Tubular Bells 1", RINGS), "hand chimes": (_IDIO + "Hand Chimes", RINGS),
    # --- found on 2026-11-24 ("find more instruments!"), single notes cut to begin at their stroke (samples/merged; whose they are: tools/stems/README.md) ---
    # Two hollow-bodied electric guitars straight from their jacks, a black Hofner Club and a green Gretsch, every semitone, three strengths; and their muted strings.
    "black guitar long": ("merged/black guitar/long", dict(DAMPED, release=120.0)), "black guitar short": ("merged/black guitar/short", dict(SHORT, release=200.0)),
    "green guitar long": ("merged/green guitar/long", dict(DAMPED, release=120.0)), "green guitar short": ("merged/green guitar/short", dict(SHORT, release=200.0)),
    "archtop guitar": ("merged/archtop guitar/long", dict(DAMPED, release=200.0)),          # ...an archtop's magnetic pickup
    # (A harp's and a banjo's strings as they were tuned by hand, by up to a semitone and by a quarter of a tone: each recording brought to its note as it was cut, and taken at it.)
    "tagelharpa pluck": ("merged/tagelharpa/pluck", dict(RINGS, calls=-12, cents_within=0.0)), "tagelharpa nail": ("merged/tagelharpa/nail", dict(RINGS, calls=-12, cents_within=0.0)),
    "guitar banjo": ("merged/guitar banjo/long", dict(RINGS, calls=-12, cents_within=0.0)),
}
KETTLES = {"timpani": _MEMB + "Timpani 2/Hit"}

# A drum that is played at several pitches (the writers' taiko, great drum, toms): one hit,
# shifted. name -> (the hits, the note the hit is taken to be, lowest and highest note it plays).
TUNED_DRUMS: dict[str, tuple[str, int, int, int]] = {
    "great drum": (_MEMB + "Bass Drum 1/BDrumNew_hit_*.wav", 40, 28, 60),
    "war drum": (_MEMB + "Tom 2/Mallet/TomL_HitM_*.wav", 45, 31, 62),
    "tom mallet": (_MEMB + "Tom 1/Mallet/TomH_HitM_*.wav", 52, 40, 74),
    "frame drum": (_MEMB + "Frame Drum/HDrumL_Hit_v*.wav", 45, 33, 62),
}

# What is hit for each stroke a writer can ask of a kit.
STROKES: dict[str, str] = {
    "boom": _MEMB + "Bass Drum 1/BDrumNew_hit_*.wav",
    "snare": _MEMB + "Snare Drum, Modern 1/Snare2_HitSN_*.wav",
    "crash": _IDIO + "Clash Cymbals 1/cymbal_crash1_[pmf]*.wav",
    "crash2": _IDIO + "Suspended Cymbal 1/susCymb1_hit_[pmf]*.wav",
    "tamb": _IDIO + "Tambourine 1/Tamb1_Hit_*.wav",
    "ting": _IDIO + "Triangles/Triangle1_Hit_v*.wav",
    "clack": _IDIO + "Claps/Clap_rr*.wav",
    "shake": _IDIO + "Shaker, Small/Mid_ShakerDouble_Down_*.wav",
    "jingle": _IDIO + "Sleigh Bells/Sleighbells_Hit_*.wav",
    "castanet": _IDIO + "Woodblock/wood_click3_vl*.wav",
    "tick": _IDIO + "Claves/Claves1_Hit_*.wav",
    "high": _MEMB + "Bongos/BongoH_Hit1_*.wav",
    "low": _MEMB + "Bongos/BongoL_Hit1_*.wav",
    "deep": _MEMB + "Frame Drum/HDrumL_Hit_v*.wav",
    "mute": _MEMB + "Frame Drum/HDrumL_HitMuted_*.wav",
    "conga": _MEMB + "Conga/Conga_HitN_*.wav",
    "conga low": _MEMB + "Conga/Tumba_HitN_*.wav",
    "block": _IDIO + "Woodblock/wood_click_[pmf]*.wav",
    "block low": _IDIO + "Slit Drum/LogDrumLo_*.wav",
    "guiro": _IDIO + "Guiro/Guiro_Hit_*.wav",
    "bell": _IDIO + "Agogo Bells/Agogo_High_*.wav",
    "hat": _IDIO + "Hi-Hat Cymbal/HiHat_HitC_*.wav",
    "hat open": _IDIO + "Hi-Hat Cymbal/HiHat_HitO_rr*.wav",
    "ride": _IDIO + "Suspended Cymbal 1/susCymb1_hit_stick_*.wav",
    "tom": _MEMB + "Tom 1/Stick/TomH_HitS_*.wav",
    "tom low": _MEMB + "Tom 2/Stick/TomL_HitS_*.wav",
    "tom high": _MEMB + "Tom 1/Mallet/TomH_HitM_*.wav",
    "cowbell": _IDIO + "Cowbells/Cowbell1_Hit_*.wav",
}
_RUST = "big-rusty-drums/Samples/"
# Where a kit's stroke is something else than the usual.
KIT_STROKES: dict[str, dict[str, str]] = {
    "march": {"snare": _MEMB + "Snare Drum, Rope Tension/Low/RopeSnare_low_sn_Main_*.wav",
              "clack": _MEMB + "Legacy Snares/drum3_marching/snare3_click_*.wav"},
    "folk": {"boom": _MEMB + "Frame Drum/HDrumL_Hit_v*.wav", "snare": _MEMB + "Frame Drum/HDrumS_Hit_v*.wav",
             "crash": _IDIO + "Suspended Cymbal 1/susCymb1_hit_[pmf]*.wav", "clack": _IDIO + "Claps/Clap_rr*.wav"},
    "hands": {"boom": _MEMB + "Conga/Tumba_HitN_*.wav", "snare": _MEMB + "Conga/Conga_HitN_*.wav",
              "clack": _MEMB + "Conga/Conga_HitFM_*.wav", "ting": _IDIO + "Agogo Bells/Agogo_High_*.wav",
              "shake": _IDIO + "Cabasa/*.wav", "jingle": _IDIO + "Shaker, Small/Mid_ShakerHighFaster_Down_*.wav",
              "crash": _IDIO + "Suspended Cymbal 1/susCymb1_hit_[pmf]*.wav"},
    # Big Rusty Drums, whole (2026-11-23: "too much of the same instrument sounds": four songs in five had one kit): heard over the kit, the kick and the
    # snare close. With sticks, with brushes, and with mallets (a funeral's drums).
    "rusty": {"boom": _RUST + "kick_24/kick/kick/k_vl*_rr*.flac", "snare": _RUST + "snare_14/center/oh/sn_*_rr*.flac", "clack": _RUST + "snare_14/sidestick/oh/sn_*_rr*.flac",
              "hat": _RUST + "hihat_14/tc/oh/ht_*_rr*.flac", "hat open": _RUST + "hihat_14/ho/oh/ht_*_rr*.flac", "ride": _RUST + "ride_22/rd/oh/rd_*_rr*.flac",
              "bell": _RUST + "ride_22/bl/oh/rd_*_rr*.flac", "crash": _RUST + "crash_17/cr/oh/cr_*_rr*.flac", "crash2": _RUST + "china_18/cn/oh/cn_*_rr*.flac",
              "tom": _RUST + "tom_15/center/oh/t15_*_rr*.flac", "tom low": _RUST + "tom_18/center/oh/t18_*_rr*.flac", "tom high": _RUST + "tom_14/center/oh/t14_*_rr*.flac"},
    "brushed": {"boom": _RUST + "kick_24/kick/oh/k_vl*_rr*.flac", "snare": _RUST + "snare_14/brush/oh/sn_*_rr*.flac", "clack": _RUST + "snare_14/sidestick/oh/sn_*_rr*.flac",
                "hat": _RUST + "hihat_14/tc_brush/oh/ht_*_rr*.flac", "hat open": _RUST + "hihat_14/ho_brush/oh/ht_*_rr*.flac", "ride": _RUST + "ride_22/brush/oh/rd_*_rr*.flac",
                "bell": _RUST + "ride_22/brush/oh/rd_*_rr*.flac", "crash": _RUST + "crash_17/brush/oh/cr_*_rr*.flac", "crash2": _RUST + "china_18/brush/oh/cn_*_rr*.flac",
                "tom": _RUST + "tom_15/brush/oh/t15_*_rr*.flac", "tom low": _RUST + "tom_18/brush/oh/t18_*_rr*.flac", "tom high": _RUST + "tom_14/brush/oh/t14_*_rr*.flac"},
    "mallets": {"boom": _RUST + "kick_24_nodamp/kick/oh/k_nodamp_vl*_rr*.flac", "snare": _RUST + "snare_14/mallet/oh/sn_*_rr*.flac", "clack": _RUST + "snare_14/sidestick/oh/sn_*_rr*.flac",
                "hat": _RUST + "hihat_14/chik/oh/ht_*_rr*.flac", "hat open": _RUST + "hihat_14/ho_brush/oh/ht_*_rr*.flac", "ride": _RUST + "ride_22/mallet/oh/rd_*_rr*.flac",
                "bell": _RUST + "ride_22/mallet/oh/rd_*_rr*.flac", "crash": _RUST + "crash_17/mallet/oh/cr_*_rr*.flac", "crash2": _RUST + "china_18/mallet/oh/cn_*_rr*.flac",
                "tom": _RUST + "tom_15/mallet/oh/t15_*_rr*.flac", "tom low": _RUST + "tom_18/mallet/oh/t18_*_rr*.flac", "tom high": _RUST + "tom_14/mallet/oh/t14_*_rr*.flac"},
    # (and "sticks", "felt" and "swept", under this table: the same three, balanced)
    "wood": {"boom": _IDIO + "Slit Drum/LogDrumLo_*.wav", "snare": _IDIO + "Slit Drum/LogDrumHi_*.wav",
             "tamb": _IDIO + "Cabasa/*.wav", "ting": _IDIO + "Woodblock/wood_click_[pmf]*.wav",
             "clack": _IDIO + "Claves/Claves1_Hit_*.wav", "crash": _IDIO + "Suspended Cymbal 1/susCymb1_hit_[pmf]*.wav"},
}


# The Big Rusty Drums held to the house's kit (2026-11-24, 01:30, every stroke of every kit played at four strengths through the band's drums' bus). At the
# strength of a groove the bass drum stood where the house's does and everything else six to nine dB under it, the snare, the hats, the toms and the
# crashes: twenty songs whose drums were a kick and little else, and in their valleys, where time is kept softly, the kick alone, over the tune. The kick
# that goes with them is the half of it the house's is (OWN_BOOM: these kits have a bass drum of their own), and each stroke is brought to where the house's
# rock kit has it against its bass drum (KIT_GAINS, dB). The sets as they were stay for the sheets that name them (rusty, mallets, brushed).
# With brushes ("swept"; Ragged Beat's second theme: its brushed groove at -45 LUFS under a mix of -30) a cymbal is ten to twenty dB under the stick on it,
# and what brushes are for, a snare stirred round and round, nothing played: a stroke given as more than one set of recordings has one for each strength,
# softest first, and KIT_CUTS says where in them a sweep is cut from, in seconds.
KIT_STROKES["sticks"], KIT_STROKES["felt"] = KIT_STROKES["rusty"], KIT_STROKES["mallets"]
KIT_STROKES["swept"] = dict(KIT_STROKES["brushed"], swish=tuple(_RUST + "snare_14/bstir/oh/sn_stir_dl%d_rr*.wav" % strength for strength in (2, 3, 4)))
_BOBO = "found/karoryfer.gogodze-phu-vol-i/Samples/bobobo/bobobo_"
KIT_STROKES["bobobo"] = dict(KIT_STROKES["hands"], boom=_BOBO + "bass_vl*.wav", deep=_BOBO + "bass_vl*.wav", snare=_BOBO + "tenor_s_vl*.wav", clack=_BOBO + "treble_s_vl*.wav", mute=_BOBO + "treble_s2_vl*.wav",
                             high=_BOBO + "treble_l_vl*.wav", low=_BOBO + "treble_l2_vl*.wav")
KIT_STROKES["bobobo"].update({"conga": _BOBO + "tenor_l_vl*.wav", "conga low": _BOBO + "tenor_l2_vl*.wav"})
# The Muldjord kit (Lars Muldjord's Tama Superstar, sampled when he recorded Sepulchrum's record in 2010; DrumGizmo, CC BY 4.0): sixteen microphones to a stroke, mixed
# to one recording each (samples/merged/muldjord), softest first.
_MULD = "merged/muldjord/"
KIT_STROKES["metal"] = {"boom": _MULD + "kick/*.flac", **{stroke: _MULD + stroke + "/*.flac" for stroke in ("snare", "clack", "hat", "hat open", "ride", "bell", "crash", "crash2", "tom", "tom low",
                                                                                                   "tom high")}}
# Three more of that day's (23:10), every microphone mixed to one recording to a stroke, their soft layers brought half way up (a jazz drummer's softest is thirty dB under the hardest, where a groove is a
# third of the way): the Virtuosity Drums (a Boston shop's house kit; CC0) as an engineer mixes one, "club", and through the worn vintage microphone it was recorded by as well, "lofi"; and Unruly Drums
# (Karoryfer; CC0), every drum of it a snare, the kick and the toms with their wires on.
KIT_STROKES.update({kit: {"boom": "merged/%s/boom/*.flac" % kit, **{stroke: "merged/%s/%s/*.flac" % (kit, stroke) for stroke in ("snare", "clack", "hat", "hat open", "ride", "bell", "crash", "crash2", "tom",
                                                                                                                    "tom low", "tom high")}} for kit in ("club", "lofi", "unruly")})
KIT_LEVEL = {"sticks": 5.0, "felt": 1.0, "swept": 1.0, "metal": 4.0, "club": 5.0, "lofi": 6.0, "unruly": 7.0}          # dB for the whole set beside the kick that goes with it
KIT_GAINS: dict[str, dict[str, float]] = {
    "sticks": {"snare": 1.5, "hat": 1.5, "hat open": -5.0, "ride": -1.0, "bell": -0.5, "tom": -0.5, "tom low": 1.0, "tom high": -4.0, "crash": 1.5, "crash2": -2.0},
    "felt": {"snare": -2.0, "clack": -3.0, "hat": -3.0, "hat open": -8.0, "ride": -6.0, "bell": -5.5, "tom high": -4.5, "crash": 1.5, "crash2": -1.5},
    "swept": {"snare": 1.5, "clack": -5.0, "hat open": -9.0, "ride": 7.5, "bell": 8.0, "tom": 9.0, "tom low": 8.5, "tom high": 1.5, "crash": 15.0, "crash2": 7.0,
              "swish": 13.0},
    "metal": {"snare": -1.0, "clack": 2.0, "hat": 9.5, "hat open": 6.5, "ride": 6.0, "bell": 3.0, "tom": 4.0, "tom low": 2.0, "tom high": -1.0, "crash": 2.5, "crash2": -3.0},
    # (every stroke of the three at four strengths through the band's drums' bus, as those were: brought to where the house's rock kit has each)
    "club": {"snare": 0.5, "clack": -3.5, "hat": 3.5, "hat open": -7.5, "ride": -1.5, "bell": -4.0, "tom": -1.5, "tom low": -4.0, "tom high": -5.0, "crash": -8.5, "crash2": -7.5},
    "lofi": {"snare": -2.5, "clack": -4.0, "hat": -5.0, "hat open": -10.5, "ride": -11.5, "bell": -10.5, "tom low": -1.5, "tom high": -3.0, "crash": -10.5, "crash2": -10.5},
    "unruly": {"snare": -4.5, "clack": -2.5, "hat": -1.0, "hat open": -6.5, "ride": 3.0, "bell": -4.5, "tom": 1.5, "tom low": 1.0, "tom high": -5.0, "crash": -5.0, "crash2": -7.5}}
# ...and how many dB each stands at for its strokes to be where the kit's own snare is, at the strength of a groove (the mallets' is 2 dB softer than the sticks'). The rest of
# such a kit is the kit's it is in, and so is its level (`level`).
SNARES = {"poplar": -5.0, "birch": -2.5, "maple": -1.5, "steel": -3.0, "mahogany": 3.0, "shell": -1.0, "thud": -4.0, "ziggurat": -2.5, "aluminium": -0.5, "ash": 0.5, "flyer": -6.0, "wrenches": -1.5,
          "sapele": -2.5, "alder": -3.0, "mystery": -2.0}
KIT_BASE = {"%s %s" % (kit, snare): kit for kit, snares in OWN_SNARES.items() for snare in snares}
KIT_STROKES.update({name: dict(KIT_STROKES[kit], snare="merged/snares/%s/*.flac" % name.split(" ")[1]) for name, kit in KIT_BASE.items()})
KIT_LEVEL.update({name: KIT_LEVEL[kit] for name, kit in KIT_BASE.items()})
KIT_GAINS.update({name: dict(KIT_GAINS[kit], snare=SNARES[name.split(" ")[1]]) for name, kit in KIT_BASE.items()})
KIT_CUTS = {"swept": {"swish": (0.5, 1.35, 2.2, 3.05, 3.9)}}
OWN_BOOM = ("sticks", "felt", "swept", "metal", "club", "lofi", "unruly") + tuple(KIT_BASE)


# Big drums made of several drums struck by several players (studio.sfz.layered): name -> (the
# drums, how many players). Each drum is its strokes, the written note at which it sounds as
# it was recorded, its level in dB, and the lowest and highest written note that strike it.
#
# Every drum is played at the pitch it was recorded at, or within a semitone of it. The first
# war drums had these same drums tuned five to fifteen semitones down, through a low-pass
# filter: measured, nearly all their power lay under 160 Hz and their top was twenty decibels
# short of drums that were liked. No stick, no skin: a thud (2026-11-16).
_RUSTY = "big-rusty-drums/Samples/"            # Karoryfer's Big Rusty Drums (CC0): a 24-inch kick, a 22-inch kick hung as a tom, 18- and 15-inch toms
DRUMS: dict[str, tuple[list[tuple[str, int, float, int, int]], int]] = {
    # Written 36 and 38 are the 22-inch drum, 41 and 43 the 18-inch, 45 and 47 the 15-inch: struck in the middle with
    # sticks, heard over the kit (where the skin and the stick are) with the close microphone under it for the thump.
    "war drums": ([(_RUSTY + "tom_22/center/oh/t22_vl*_rr*.flac", 38, 0.0, 36, 39), (_RUSTY + "tom_22/center/cl/t22_vl*_rr*.flac", 38, -7.0, 36, 39),
                   (_RUSTY + "tom_18/center/oh/t18_vl*_rr*.flac", 42, 0.0, 40, 43), (_RUSTY + "tom_18/center/cl/t18_vl*_rr*.flac", 42, -7.0, 40, 43),
                   (_RUSTY + "tom_15/center/oh/t15_vl*_rr*.flac", 46, -1.0, 44, 47)], 3),
    "frame drums": ([(_MEMB + "Frame Drum/HDrumL_Hit_v*.wav", 46, 0.0, 40, 49), (_MEMB + "Frame Drum/HDrumS_Hit_v*.wav", 55, -2.0, 50, 64)], 2),
    # The deep stroke on an arrival: the undamped 24-inch kick, the 22-inch drum under a mallet and a concert bass drum, as one.
    "boom": ([(_RUSTY + "kick_24_nodamp/kick/oh/k_nodamp_vl*_rr*.flac", 36, 0.0, 24, 50), (_RUSTY + "tom_22/mallet/oh/t22_m_vl*_rr*.flac", 36, -3.0, 24, 50),
              (_MEMB + "Bass Drum 1/BDrumNew_hit_*.wav", 36, -1.0, 24, 50)], 2),
}
# The kick. A recorded studio kick (Wilkinson Audio's Naked Drums, CC BY 4.0: a 22-inch drum, ten takes of each of
# five strengths, each microphone a file of its own) gives the beater's click and the punch; a designed sub from
# the Geonkick drum synthesiser sits under it. Short on purpose: a kick is a stroke, and the bass owns what rings.
# The kick there was before was a 26-inch drum whose body lay at 28 Hz and rang for seven tenths of a second:
# a long soft thud with no stroke in it.
_NAKED = "naked-drums/Wilkinson Audio/Naked Drums/Samples/"
NAKED = {"kick": [("-Bottom_Black", "D2", 0.0), ("-TopOne_Black", "D2", -1.0), ("-CloseRoom_Black", "D2", -9.0)]}      # the microphone inside, the one outside, a little room
KICK_SUB = "geonkick:SPKickPresetsVol1/kick-07"          # 50 Hz, a fifth of a second, with enough above it to be heard on small loudspeakers
_TURNS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def _naked(microphone: str, stroke: str, name: str, note: int) -> Patch:
    """One Naked Drums drum from one microphone: its files are named microphone, stroke, strength (10 to 50) and take."""
    by_layer: dict[int, list[tuple[int, str, str]]] = {}
    for path in sorted((SAMPLES / _NAKED).glob("%s_%s_*.flac" % (microphone, stroke))):
        words = path.name[len(microphone) + len(stroke) + 2:].split("-")[0].split("_")
        if len(words) != 2 or not words[0].isdigit() or words[1] not in _TURNS:
            continue
        by_layer.setdefault(int(words[0]), []).append((_TURNS.index(words[1]), path.name, str(path.relative_to(SAMPLES))))
    if not by_layer:
        raise FileNotFoundError("No Naked Drums recordings of %s %s under %s" % (microphone, stroke, SAMPLES / _NAKED))
    made = Patch(name=name, attack=0.5, release=600.0, held=False, floor=-18.0)
    have = sorted(by_layer)
    for place, layer in enumerate(have):
        soft = 1 if place == 0 else int(round(127 * place / len(have))) + 1
        hard = 127 if place == len(have) - 1 else int(round(127 * (place + 1) / len(have)))
        made.zones.append(samples.Zone(files=tuple(file for _, _, file in sorted(by_layer[layer])), low=note, high=note, root=note, soft=soft, hard=hard))
    return made


# Single things that are struck, each on one written note: name -> (the strokes, the note).
STRUCK: dict[str, tuple[str, int]] = {
    "gong": (_IDIO + "Gong 1/gong_[pmf]*.wav", 48),
    "anvil": (_IDIO + "Anvil/Anvil_Hit1_*.wav", 60),
}
# A cymbal swelling up to a moment: the recordings, by how long each takes to get there.
SWELLS = {1.5: _IDIO + "Suspended Cymbal 1/susCymb1_cresc_1.5s.wav", 2.0: _IDIO + "Suspended Cymbal 1/susCymb1_cresc_2s.wav",
          4.0: _IDIO + "Suspended Cymbal 1/susCymb1_cresc_4s.wav", 7.5: _IDIO + "Suspended Cymbal 1/susCymb1_cresc_7.5s.wav"}


@dataclass(frozen=True)
class Player:
    """One of the real instruments that play a written one, and which of its notes it takes."""
    name: str                  # a recorded instrument, a big drum, or "surge:<patch file under Surge's patch folders>"
    notes: str = "all"         # all | long | short | held (a held note, where its sound has `held`; then not a long one)
    low: int = 0               # only the written notes from here
    high: int = 127            # to here
    over: float = 0.0          # only the notes struck at least this hard (0 to 1)
    under: float = 1.01        # and less hard than this
    gain: float = 0.0          # dB
    octave: int = 0            # played this many octaves away from where it is written
    seat: float | None = None  # where it sits, -1 left to 1 right; None leaves it to the writer
    # For a drum kit, whose every note is a different drum: (the written note, or -1 for any; the kit's note that is
    # struck for it; how much softer it is struck, in dB). A written note may strike several of the kit's drums.
    takes: tuple[tuple[int, int, float], ...] = ()


@dataclass(frozen=True)
class Sound:
    players: tuple[Player, ...]
    short: float = 0.26        # seconds: a note shorter than this is a short note
    held: float = 0.0          # seconds: a note at least this long is a held one, for its "held" player; 0: none


def _bowed(name: str, seat: float, long: str = "long") -> Sound:
    players = (Player("%s %s" % (name, long), "long", seat=seat), Player(name + " short", "short", seat=seat))
    if name == "basses":
        # A recorded double bass has little of its own bottom octave. Where the basses play out, a synth's plain sub
        # sits under them at their pitch, in the middle: felt more than heard, and the only thing down there.
        players += (Player(SUB, "long", over=0.55, gain=-9.0, octave=1, seat=0.0),)
    return Sound(players)


# The harmonica the writers name is a blues harp (the Special 20s: "blues harp long", "short", "wail"); False: the chromatic Super 64
# it was until 2026-11-21.
BLUES_HARP = True


def _blown(name: str, seat: float, long: str = "long") -> Sound:
    return Sound((Player("%s %s" % (name, long), "long", seat=seat), Player(name + " short", "short", seat=seat)), short=0.2)


def _all_strings(way: str) -> Sound:
    """The whole string orchestra under one name: each note goes to the sections it lies well
    for, so the middle of the range is two sections together."""
    return Sound((Player("basses " + way, high=50, gain=-2.0, seat=0.45), Player("celli " + way, low=36, high=64, gain=-2.0, seat=0.3),
                  Player("violas " + way, low=53, high=76, gain=-2.0, seat=0.12), Player("violins " + way, low=62, gain=-2.0, seat=-0.4)))


def _strings(long: str) -> Sound:
    longs, shorts = _all_strings(long).players, _all_strings("short").players
    return Sound(tuple(Player(each.name, "long", each.low, each.high, gain=each.gain, seat=each.seat) for each in longs)
                 + tuple(Player(each.name, "short", each.low, each.high, gain=each.gain, seat=each.seat) for each in shorts))


# Synths. "zyn:<preset>" is a ZynAddSubFX patch by the name REAPER lists it under; "surge:<file>" a Surge XT patch file.
CHOIR = "zyn:Fantasy: 0011-Space Choir1.xiz"            # a wide, diffuse choir (PADsynth)
OOHS = "zyn:Collection: 0121-Breathy Ahh.xiz"
SILK = "zyn:Collection: 0024-Full Strings.xiz"         # a string pad that goes under the recorded sections
SUB = "surge:patches_factory/Basses/Sub 1.fxp"          # a plain sine that sounds an octave under the note it is given (measured): played an octave up, it is at the note
# Drum-kit plug-ins: the AVL drum kits (Glen MacArthur's recordings, CC BY-SA 3.0, in Robin
# Gareus's plug-in). Red Zeppelin is a 1970s rock kit with a 26-inch bass drum, Black Pearl a
# tighter modern kit with a deeper floor tom, Buskman's Holiday hand percussion; every drum was
# recorded at five strengths (the hand percussion at ten). After "#" stands what the kit is
# used as: the same kit is mixed one way as war drums and another behind a band.
#   Both kits: 36 kick, 37 side stick, 38 snare, 40 snare edge, 41 floor tom, 43 floor tom edge, 45 tom, 47 tom edge,
#   42 44 46 48 hi-hat (closed, pedal, half open, swish), 49 57 60 crashes, 51 53 59 ride, 54 tambourine, 56 cowbell, 61 maraca.
#   Buskman's: 35 stick click, 36 cajon thump, 38 40 cajon slaps, 39 claps, 41 43 big conga, 45 47 small conga, 42 shakers,
#   44 46 tambourine, 48 claves, 49 cymbal, 50 its bell, 51 cowbell, 52 foot stomp, 53 bucket.
RED, PEARL, BUSK = "avl:Red Zeppelin Drumkit", "avl:Black Pearl Drumkit", "avl:Buskman's Holiday Percussion"
# The war drums are two drummers at two kits and a third at the big rusty drums. Written 36 is
# everything low at once (the 26-inch bass drum and both floor toms), 38 the deep floor tom,
# 41 the other kit's, 43 the deep one struck at its edge, 45 and 47 the two kits' toms: so a
# roll (38, 41, 38, 41) goes from drummer to drummer, as do the eighths that drive (43, 41).
# ("think we need a little more kick drum", 2026-11-16: three decibels more of both.)
# ("more bass and kick in the intense parts", the same evening: two more.)
_KICK = (Player("kick", takes=((36, 36, 0.0),), gain=6.0, seat=0.0), Player(KICK_SUB, takes=((36, 60, 0.0),), gain=4.0, seat=0.0))
_WAR = (Player(PEARL + "#war", takes=((36, 41, 0.0), (38, 41, 0.0), (43, 43, 0.0), (45, 45, 0.0)), seat=-0.3),
        Player(RED + "#war", takes=((36, 41, -3.0), (41, 41, 0.0), (47, 45, 0.0)), seat=0.3),
        Player("war drums", gain=-3.0, seat=0.0)) + _KICK
# A kit's strokes that a kit plug-in plays (the rest stay with the recordings in the sampler):
# kit -> (the plug-in, the writer's stroke -> the plug-in's note).
_ROCK = {"boom": 36, "snare": 38, "clack": 37, "crash": 49, "crash2": 57, "tamb": 54, "hat": 42, "hat open": 46, "ride": 51, "bell": 53,
         "tom": 45, "tom low": 41, "tom high": 47, "cowbell": 56, "shake": 61}
KIT_PLUGS: dict[str, tuple[str, dict[str, int]]] = {
    "rock": (RED + "#kit", _ROCK), "room": (PEARL + "#kit", _ROCK),
    "hands": (BUSK + "#hands", {"boom": 41, "conga low": 43, "snare": 45, "conga": 47, "clack": 38, "mute": 40, "deep": 36, "shake": 42, "jingle": 44,
                                "tamb": 46, "tick": 48, "crash": 49, "ting": 50, "cowbell": 51}),
    "folk": (BUSK + "#hands", {"clack": 39, "shake": 42, "jingle": 44, "tamb": 46, "tick": 48}),
}
# The kits whose bass-drum stroke ("boom") has the kick with it, beside the kit's own drum. A band's kits have a
# bass drum that is meant to be heard (Red Zeppelin's is 26 inches across and booms): the kick goes with it at half
# the strength, for the stroke and the bottom that drum does not have.
KICKED = ("orchestra", "march", "folk", "wood", "rock", "room", "rusty", "brushed", "mallets", "sticks", "felt", "swept", "metal", "club", "lofi", "unruly") + tuple(KIT_BASE)
SOUNDS: dict[str, Sound] = {
    "violins": _bowed("violins", -0.4), "violins slow": _bowed("violins", -0.4, "slow"),
    "violas": _bowed("violas", 0.12), "celli": _bowed("celli", 0.3), "celli slow": _bowed("celli", 0.3, "slow"),
    "basses": _bowed("basses", 0.45), "basses slow": _bowed("basses", 0.45, "slow"),
    "strings": _strings("long"), "strings slow": _strings("slow"),
    "tremolo": _all_strings("trem"), "pizzicato": _all_strings("pizz"),
    "celli pizz": Sound((Player("celli pizz", seat=0.3),)), "basses pizz": Sound((Player("basses pizz", seat=0.45),)),
    "acoustic bass": Sound((Player("basses pizz", seat=0.1),)),
    "violin": _bowed("violin", -0.25), "fiddle": _bowed("violin", -0.15),
    "viola": Sound((Player("violas long", "long", gain=-2.0, seat=0.1), Player("violas short", "short", gain=-2.0, seat=0.1))),
    "cello": Sound((Player("celli long", "long", gain=-2.0, seat=0.25), Player("celli short", "short", gain=-2.0, seat=0.25))),
    "flute": _blown("flute", -0.15), "piccolo": _blown("piccolo", -0.2), "oboe": _blown("oboe", 0.12),
    "english horn": Sound((Player("oboe plain", "long", low=56, seat=0.15), Player("oboe short", "short", low=56, seat=0.15),
                           Player("bassoon plain", "long", high=55, seat=0.15), Player("bassoon short", "short", high=55, seat=0.15)), short=0.2),
    "clarinet": _blown("clarinet", -0.1), "bassoon": _blown("bassoon", 0.2),
    "recorder": Sound((Player("recorder long", "long", high=83, seat=-0.1), Player("recorder short", "short", high=83, seat=-0.1),
                       Player("recorder high long", "long", low=84, seat=-0.1), Player("recorder high short", "short", low=84, seat=-0.1)), short=0.2),
    "whistle": _blown("recorder high", -0.05),
    "pan flute": Sound((Player("flute plain", "long", seat=-0.1), Player("flute short", "short", seat=-0.1), Player("ocarina long", "long", gain=-9.0, seat=0.1)), short=0.2),
    "shakuhachi": Sound((Player("flute warm", "long", seat=-0.1), Player("flute short", "short", seat=-0.1)), short=0.2),
    "ocarina": _blown("ocarina", 0.05),
    "trumpet": _blown("trumpet", 0.2), "trombone": _blown("trombone", 0.32), "tuba": _blown("tuba", 0.38),
    "horns": _blown("horn", -0.28),
    "brass": Sound((Player("trumpet long", "long", low=58, gain=-2.0, seat=0.2), Player("trumpet short", "short", low=58, gain=-2.0, seat=0.2),
                    Player("trombone long", "long", high=66, gain=-2.0, seat=0.32), Player("trombone short", "short", high=66, gain=-2.0, seat=0.32),
                    Player("horn long", "long", low=41, high=74, gain=-5.0, seat=-0.28)), short=0.2),
    "harp": Sound((Player("harp", seat=-0.45),)),
    # There is no recording of a celesta. Of what there is, a vibraphone under soft mallets is nearest: metal bars over
    # resonators, a soft stroke, a pure note. (A glockenspiel, which stood in before, is glass beside it.)
    "celesta": Sound((Player("vibes", seat=-0.3),)),
    "glock": Sound((Player("glock", seat=0.25),)), "music box": Sound((Player("kalimba", octave=1, seat=-0.1),)),
    "vibes": Sound((Player("vibes", seat=0.3),)), "marimba": Sound((Player("marimba", seat=0.3),)),
    "xylophone": Sound((Player("xylophone", seat=0.3),)),
    "bells": Sound((Player("tubular bells", seat=0.35),)),
    "church bell": Sound((Player("tubular bells", seat=0.1), Player("hand chimes", gain=-8.0, octave=1, seat=0.1))),
    "dulcimer": Sound((Player("psaltery", seat=-0.2),)),
    "organ": Sound((Player("organ quiet", under=0.62, seat=0.0), Player("organ loud", over=0.62, seat=0.0))),
    "harpsichord": Sound((Player("harpsichord", seat=-0.15),)),
    # The accordion is a real one (TinySOL's; until 2026-11-18 the harmonica, the same kind of instrument, played its
    # parts). The banjo's are a strumstick's: three strings and the same twang; there is no banjo here.
    "accordion": _blown("accordion", 0.15),
    # (The blues harp's long notes, a second and a fifth and longer, are its wails: the hand vibrato's take.)
    "harmonica": (Sound((Player("blues harp long", "long", seat=0.1), Player("blues harp short", "short", seat=0.1),
                         Player("blues harp wail", "held", seat=0.1)), short=0.2, held=1.5) if BLUES_HARP else _blown("harmonica", 0.1)),
    "guitar": Sound((Player("folk harp", seat=-0.25),)), "steel guitar": Sound((Player("strumstick", seat=-0.25),)),
    "mandolin": Sound((Player("strumstick", octave=1, seat=0.2),)),
    "twelve string": Sound((Player("strumstick", seat=-0.25), Player("psaltery", octave=1, gain=-7.0, seat=-0.25))),
    "sitar": Sound((Player("zither bent", seat=-0.1),)), "koto": Sound((Player("zither", seat=-0.1),)),
    "kalimba": Sound((Player("kalimba", seat=0.2),)), "banjo": Sound((Player("strumstick", seat=0.25),)),
    "bagpipe": _blown("bagpipe", 0.0),         # FreePats' chanter, for the bagpipe's tunes
    "pipe drone": Sound((Player("oboe plain", seat=0.0), Player("small organ", gain=-8.0, seat=0.0))),   # (MuseScore's english horn where it is there)
    "shenai": Sound((Player("oboe plain", seat=0.05),)),
    "choir": Sound((Player(CHOIR, gain=-3.0, seat=0.0),)), "oohs": Sound((Player(OOHS, gain=-3.0, seat=0.0),)),
    "timpani": Sound((Player("timpani", seat=-0.1),)),
    # A drum written at the chord's note, whatever that is: the deep floor tom and the rusty drums nearest that size.
    "taiko": Sound((Player(PEARL + "#war", takes=((-1, 41, 0.0),), seat=-0.2), Player(RED + "#war", takes=((-1, 41, -2.0),), seat=0.2),
                    Player("war drums", gain=-3.0, seat=0.0))),
    "great drum": Sound((Player("great drum", seat=0.0), Player(RED + "#war", takes=((-1, 36, -2.0),), gain=-4.0, seat=0.0))),
    "melodic tom": Sound((Player("tom mallet", seat=0.15),)),
    "war drums": Sound(_WAR),
    # The frame drums and a cajon with them: its thump under the low strokes, its slaps with the high ones.
    "frame drums": Sound((Player("frame drums", seat=0.1),
                          Player(BUSK + "#hands", takes=((45, 36, 0.0), (47, 36, -2.0), (55, 38, -3.0), (57, 40, -3.0), (50, 38, -8.0), (52, 40, -8.0)),
                                 gain=-5.0, seat=-0.15))),
    # The deep stroke on an arrival: both kits' bass drums and the deep floor tom, the big rusty kick and a concert bass
    # drum, and a synth's sub under them an octave above the bottom of hearing (it used to sit at 33 Hz, where it
    # could not be heard and every loudspeaker had to carry it).
    "boom": Sound((Player(PEARL + "#war", takes=((36, 41, 0.0),), seat=0.0), Player("boom", gain=-2.0, seat=0.0),
                   Player(SUB, gain=-6.0, octave=1, seat=0.0)) + _KICK),
    "kick": Sound(_KICK),
    # What is stacked under MuseScore's double basses where they play out: a plain sub at their pitch.
    "sub": Sound((Player(SUB, "long", over=0.4, gain=-7.0, octave=1, seat=0.0),)),
    # Layers the desk stacks on a piece (studio.build): a deep sub under the bass at the story's moments, and a wide
    # synth pad (ZynAddSubFX's full strings) far under the string pad, for depth: felt as width more than heard.
    "deep": Sound((Player(SUB, gain=-4.0, octave=1, seat=0.0),)),
    "pad": Sound((Player(SILK, gain=-13.0, seat=0.0),)),
    "gong": Sound((Player("gong", seat=0.2),)), "anvil": Sound((Player("anvil", seat=-0.2),)),
    # Found on 2026-11-24 (studio.programs, RECORDED). What goes through an amplifier of the studio's own is in AMPS under its name here. (The studio's own players are at
    # LEVEL; MuseScore's, at the same strength, eight to ten dB over it: a ladder of each read clarinet -21, cello -21, koto -19.5, viola -18, erhu -28, lyre -30. What plays
    # beside them is brought to them.)
    "erhu": Sound((Player("erhu long", "long", gain=7.0, seat=-0.1), Player("erhu short", "short", gain=7.0, seat=-0.1)), short=0.2),
    "lyre": Sound((Player("lyre finger", under=0.62, gain=9.0, seat=-0.25), Player("lyre nail", over=0.62, gain=9.0, seat=-0.25))),
    "growl sax": Sound((Player("bear sax growl", gain=7.0, seat=0.2),)),
    "subtone sax": Sound((Player("bear sax sub", gain=7.0, seat=0.15),)), "saxcordion": Sound((Player("saxcordion", gain=17.0, seat=0.1),)),
    "war tuba": Sound((Player("war tuba", gain=8.0, seat=0.0),)),
    "bass voice": Sound((Player("bass voice", gain=6.0, seat=0.0),)),
    "hollow guitar": Sound((Player("black guitar long", seat=-0.6), Player("green guitar long", seat=0.6))),
    "hollow muted": Sound((Player("black guitar short", seat=-0.6), Player("green guitar short", seat=0.6))),
    "hollow lead": Sound((Player("green guitar long", seat=0.0),)), "archtop guitar": Sound((Player("archtop guitar", seat=0.25),)),
    # (A tagelharpa's strings die in a tenth of a second and their pitch is hard to hear: the riff is the bowed synthesiser's, one each side, and the plucked string its stroke.)
    "riff harpa": Sound((Player("blackheart pluck", seat=-0.5), Player("blackheart pluck", seat=0.5), Player("tagelharpa nail", gain=-4.0, seat=0.0))),
    "tagelharpa": Sound((Player("tagelharpa pluck", under=0.7, gain=15.0, seat=-0.2), Player("tagelharpa nail", over=0.7, gain=15.0, seat=-0.2))),
    "guitar banjo": Sound((Player("guitar banjo", gain=9.0, seat=0.25),)), "growly bass": Sound((Player("growly bass", seat=0.0),)),
    "torn bass": Sound((Player("ironface", seat=0.0),)), "driven bass": Sound((Player("growly bass", seat=0.0),)),
    # (A growl is the player's voice in the horn: two in five of what it sounds are in no key, Scrap Yard's lead 59% in its own. What plays a riff or a song's tune is the plain horn, torn by an
    # amplifier; the growl is a colour.)
    "riff sax": Sound((Player("bear sax plain", seat=-0.45), Player("bear sax duo", seat=0.45))), "torn sax": Sound((Player("bear sax plain", seat=0.0),)),
    "wired erhu": Sound((Player("erhu long", "long", seat=0.0), Player("erhu short", "short", seat=0.0)), short=0.2),
    "heart lead": Sound((Player("blackheart", seat=0.0),)), "heart pluck": Sound((Player("blackheart pluck", seat=0.0),)), "heart stab": Sound((Player("blackheart stab", seat=0.0),)),
    "heart pad": Sound((Player("blackheart pad", seat=0.0),)), "iron bass": Sound((Player("ironface", seat=0.0),)),
}


# ---------------------------------------------------------------------------------------------
# Each recorded instrument as an instrument for the sampler
# ---------------------------------------------------------------------------------------------
# ---- The dance floor (studio.club). What the house writer calls its sounds, played by Surge XT's own patches: a
# real synth in place of the studio's, which was turned down ("figure out how to make house music not suck",
# 2026-11-16). Chosen by what each patch is; the ones that are real instruments (piano, marimba, harp, flute,
# strings, brass) go to Muse Sounds instead (studio.club.PLAYED).
_SURGE = "surge:patches_factory/"
# (2026-11-17, early afternoon, by ear: "your house sounds cheesy bro", the synths heard as stock presets and the tunes'
# instruments as cheesy. 38 of Surge's patches were played alone through House's desk and measured against the liked
# house stems (var/listen/house-sounds): the leads, plucks and pads below came nearest. Before: Classic Lead 1, Super
# Jupiter, Smoothy Hollow, Sine Lead (a bare sine, 30 dB off), Nice Pluck 1, Bell 1, Diamonds (two octaves high),
# MKS-70 Warm Pad, Super, Ooh. Anthemish 1 came nearest of the leads but is 49 cents flat: Oberheim Dreams sings instead.)
HOUSE = {
    "house sub": "Basses/Sub 1", "house bass pluck": "Basses/Fingered", "house bass saw": "Basses/Lord Sawtooth",
    "house bass square": "Basses/Squared", "house bass fm": "Basses/FM Bass 1", "house bass wide": "Basses/Wide Bassline",
    # (2026-11-18, the study of Banners I: its organ chords stood 28.8 dB over the liked house chords at the top. Surge's
    # House Organ is loudest at its fourth harmonic, two octaves over its note: an organ with its two-foot drawbar pulled
    # all the way, a colour, not a wrong octave. Ten organs played Banners I's own chords through House's chord chain:
    # the LinnStrument set's Drawbar Organ 1 stood 4.5 dB from the liked across the octaves, in tune (-0.5 cents), its
    # top a little dark, so the lead keeps the edge; the House Organ 11.7. Surge's Organ 1, 4.4 and 5 cents flat, is the
    # pads' organ already. The House Organ stays for the organ bass, where its brightness is the point.)
    "house bass organ": "Keys/House Organ", "house organ": "3rd:LinnStrument MPE/Organs/Drawbar Organ 1", "house stab": "Polysynths/Smooth Stabs",
    "house pluck": "Plucks/Saw Pluck", "house bell": "Polysynths/Fat Curtis", "house glass": "Plucks/Delay Dancer",
    # (2026-11-18: "the lead is still lame", "it sounds hollow and generic in the synths". Heard against the liked house
    # leads playing the same riff, Argitoth's Trance Lead 1 (one of the patches others made for Surge, and ship with it)
    # stood 4 dB from them across the octaves; Oberheim Dreams and Prophet VS 13.6 and 12.4, 16 to 34 dB short from 80 to
    # 160 Hz: the hollow. It plays 22 cents flat as it comes, so its scene is tuned up that much ("@+22"). Anthemish 1,
    # 6.5 dB from the liked, played 42 cents sharp: Anthemish 2, in tune and 8 dB from them, is the second synth.)
    "house lead saw": "3rd:Argitoth/Leads/Trance Lead 1@+22", "house lead super": "Polysynths/Anthemish 2", "house lead hollow": "Leads/Moogy Saw",
    "house lead sine": "Leads/Crisp PWM", "house pad warm": "Pads/Verb Pad", "house pad super": "Pads/Legacy",
    "house pad glass": "Pads/Sparkly", "house pad hollow": "Pads/Winter Warmer", "house pad organ": "Keys/Organ 1",
}
# How many octaves from where it is written each patch has to be played to sound where it is written. Measured
# 2026-11-16 by playing C3, C4 and C5 on each alone and reading the pitch that came out: Surge's basses sound an
# octave under the key (its wide bassline and its house organ two), as do its Super Jupiter and its MKS-70 pad.
# (Its "Square Bass" does not follow the keys at all, and "Rubber Bass" does not die away as a plucked bass does:
# "Squared" and "Fingered" are used in their places.)
HOUSE_OCTAVE: dict[str, int] = {"house sub": 1, "house bass pluck": 1, "house bass saw": 1, "house bass square": 1, "house bass wide": 2,
                                "house bass organ": 2, "house organ": 0, "house lead saw": 0, "house lead super": 0, "house lead sine": 1,
                                "house bell": 1, "house pad warm": -1, "house pad hollow": -1}
_SURGE_THIRD = "surge:patches_3rdparty/"     # the patches others made for Surge, which ship with it ("3rd:" in HOUSE)
# (2026-11-21: "why does my house sound like generic shit", "i think mainly your instruments suck for house", "and design
# yourself".) House's own instruments, designed as Surge patches in studio/patches.py, in the places of the factory patches
# House leaned on most: the saw bass, the pluck, the super pad, the saw lead and the chord stab. They sound at the note
# written (Surge's empty saw), so their octave is 0. OWN_HOUSE switches them in; False, the factory patches as before.
OWN_HOUSE = True
# (2026-11-22, night: Morning on the Hill III's study, its whistle lead 8.6 dB thin in its middle and 22 under the liked
# stems at its top.) The whistle written for House (the whistle and the flute, a fifth of its takes) played on the whistle
# with its edge (patches "house lead whistle": the sine leaned toward a saw, the octave's triangle louder, more breath, a
# soft saturation, the low-pass at 6 kHz), measured alone with 31 dB more in its top than the pure one and the same middle.
# A template of its own, so the lanes' is not touched until it is judged. False: the pure whistle ("house lead sine").
WHISTLE_EDGE = True
# (2026-11-23, night) The FM bass held lighter (patches "house bass fm light": less feedback toward a saw, less of the
# waveshaper's grit) for the FM bass written for House. LEFT OFF (fmlight2, three songs: under the harsh twin the bass's
# middle 3 to 4 dB nearer the liked stems, alone in a camp a dull thud, its top 16 to 38 dB down from 1.8 kHz; TuneJury with
# the House brief down in all three last drops, Audiobox up: the judges did not agree).
FM_LIGHT = False
OWN_PATCHES = {"house bass saw": "own:house bass", "house pluck": "own:house pluck", "house pad super": "own:house pad",
               "house lead saw": "own:house lead", "house stab": "own:house stab",
               # (The second five, by how much House plays them: the drop's big lead, the glass pluck, three pads, and the
               # harsh twin of club.harsher, a sound of its own where the wide bass had stood unheard.)
               "house lead super": "own:house lead super", "house glass": "own:house glass", "house pad warm": "own:house pad warm",
               "house pad hollow": "own:house pad hollow", "house pad glass": "own:house pad glass", "house bass harsh": "own:house bass harsh",
               # (The third set, that afternoon: the rest of what House played as the factory made it, the sub aside. The plucked
               # bass and the hollow lead were designed too, and the judges kept the factory's: Reedlight I's theme down on every
               # judge with the hollow lead, TuneJury 1.64 to 1.40, Audiobox's enjoyment 7.69 to 7.35, and its drop level to down
               # with the plucked bass. Their designs wait in patches.DESIGNS for another try.)
               "house bass fm": "own:house bass fm light" if FM_LIGHT else "own:house bass fm", "house bass wide": "own:house bass wide",
               "house bass square": "own:house bass square", "house bell": "own:house bell",
               "house lead sine": "own:house lead whistle" if WHISTLE_EDGE else "own:house lead sine"}
if OWN_HOUSE:
    HOUSE.update(OWN_PATCHES)
    HOUSE_OCTAVE.update({name: 0 for name in OWN_PATCHES})
# House's leads (2026-11-24: "house still needs to work on that main synth lead sound"; patches.DESIGNS says what each is), each with what is laid under it: the
# other designs and how far each stands from the first, in dB at one loudness (the levels are measured apart).
HOUSE_LEADS: dict[str, tuple[tuple[str, float], ...]] = {
    "house lead ladder": (("ladder", 0.0),), "house lead stack": (("ladder", 0.0), ("width", -5.0), ("bite", -10.0)),
    "house lead anthem": (("width", 0.0), ("ladder", -6.0), ("bite", -10.0)), "house lead sync": (("sync", 0.0), ("width", -9.0)),
    "house lead pwm": (("pwm", 0.0), ("bite", -12.0)), "house lead vox": (("vox", 0.0), ("width", -11.0)), "house lead metal": (("metal", 0.0),),
    "house lead acid": (("acid", 0.0),), "house lead growl": (("growl", 0.0), ("bite", -12.0)), "house lead pluck": (("pluck", 0.0), ("width", -10.0)),
    "house lead hoover": (("hoover", 0.0),), "house lead reed": (("reed", 0.0),), "house lead fifth": (("fifth", 0.0), ("bite", -12.0)),
    "house lead razor": (("razor", 0.0),), "house lead squelch": (("squelch", 0.0),), "house lead smoke": (("smoke", 0.0),), "house lead horn": (("horn", 0.0),),
    "house lead bow": (("bow", 0.0),), "house lead tape": (("tape", 0.0),),
    "house lead talk": (("talk", 0.0),), "house lead fold": (("fold", 0.0),), "house lead chip": (("chip", 0.0),),
    "house lead scream": (("scream", 0.0),), "house lead reese": (("reese", 0.0),),
    # (2026-11-25, of the wavetables)
    **{"house lead " + name: ((name, 0.0),) for name in ("sweep", "chain", "brick", "gullet", "shard", "maw", "charge", "croak", "shift", "jaw", "droid", "gremlin", "wobble", "murmur", "slide")},
}
# A hard song's stabs and basses (2026-11-24; patches.DESIGNS), in the same way.
HEARTS = ("heart lead", "heart pluck", "heart stab", "heart pad")          # (the bowed synthesiser's, programs.PROGRAMS: shaped in it, as these are in theirs)
HOUSE_HARD = ("house stab rave", "house stab clang", "house stab dub", "house bass acid", "house bass grind", "house pad drone",
              "house keys ash", "house keys bone", "house pad breath", "house bass tube", "house stab slab",      # (...and the calm ones', the same evening; and the monolith's)
              "house stab bone", "house stab chain", "house stab shard", "house bass jaw", "house bass crust", "house bass rasp", "house pad crypt")      # (2026-11-25, of the wavetables)


def _surge_player(patch: str) -> str:
    """A patch in HOUSE as a player's name: "3rd:" the patches others made, "@+N" its scene tuned up N cents (desk.surge)."""
    name, at, tune = patch.partition("@")
    if name.startswith("own:"):
        return "surge:own/" + name[4:]                  # the studio's own design (studio/patches.py)
    return (_SURGE_THIRD + name[4:] if name.startswith("3rd:") else _SURGE + name) + ".fxp" + at + tune


SOUNDS.update({name: Sound((Player(_surge_player(patch), octave=HOUSE_OCTAVE.get(name, 0), seat=0.0),)) for name, patch in HOUSE.items()})
SOUNDS.update({name: Sound(tuple(Player("surge:own/house lead " + design, gain=db, seat=0.0) for design, db in layers)) for name, layers in HOUSE_LEADS.items()})
SOUNDS.update({name: Sound((Player("surge:own/" + name, seat=0.0),)) for name in HOUSE_HARD})


def house_own(written: str) -> bool:
    """Whether a House instrument is one of the studio's own designs (shaped in its synth, not cut at the desk)."""
    return written in HOUSE_LEADS or written in HOUSE_HARD or written in HEARTS or HOUSE.get(written, "").startswith("own:")


def _file(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9 _.-]+", " ", name).strip()


_patches: dict[str, Patch] = {}


def patch(name: str) -> Patch:
    """A recorded instrument by name, read from its folder (and kept, since reading it means
    measuring every recording)."""
    if name not in _patches:
        _patches[name] = _read_patch(name)
    return _patches[name]


def _read_patch(name: str) -> Patch:
    kept = PATCHES / (_file(name) + ".json")
    if kept.is_file():
        had = Patch.load(kept)
        if name not in RECORDED:
            return had
        # A kept reading is good only while the instrument is still read from the same folder in the same way.
        folder, how = RECORDED[name]
        if (had.zones and had.zones[0].files[0].startswith(folder + "/") and had.attack == how.get("attack", 4.0)
                and had.release == how.get("release", 180.0) and had.held == how.get("held", True)):
            return had
    if name in KETTLES:
        made = samples.kettles(SAMPLES / KETTLES[name], name, only="main")
    elif name in RECORDED:
        folder, how = RECORDED[name]
        how = dict(how)
        loops = how.pop("loops", True)
        like = how.pop("like", None)
        if like:
            how["calls"] = patch(like).calls          # it names its octaves as its sister does
        made = samples.pitched(SAMPLES / folder, name, **how)
        if not loops:
            made.zones = [samples.Zone(**dict(zone.__dict__, loop=0.0, until=1.0)) for zone in made.zones]
    elif name in TUNED_DRUMS:
        pattern, root, low, high = TUNED_DRUMS[name]
        made = samples.struck(sorted(SAMPLES.glob(pattern)), name, root, release=900.0)
        made.zones = [samples.Zone(**dict(zone.__dict__, low=low, high=high, root=root)) for zone in made.zones]
    elif name in STRUCK:
        pattern, note = STRUCK[name]
        made = samples.struck(sorted(SAMPLES.glob(pattern)), name, note, release=4000.0)
    else:
        raise KeyError("There is no recorded instrument called %r" % name)
    made.save(kept)
    return made


def _kit_plug(name: str) -> bool:
    """Whether a player is a drum plug-in: a drum kit ("avl:<the plug-in's name>#<what it is
    used as>") or the Geonkick drum synthesiser with one of its presets ("geonkick:<preset>")."""
    return name.startswith(("avl:", "geonkick:"))


def _role(name: str) -> str:
    return name.split("#", 1)[1] if "#" in name else ""


def family(name: str) -> str:
    """Which kind of instrument a recorded one is: it settles how it is written for the sampler
    and what effects go on its channel."""
    first = name.split(" ")[0]
    if name in programs.PROGRAMS:
        return programs.PROGRAMS[name].kind
    if _kit_plug(name) or name in DRUMS or name in NAKED or name in TUNED_DRUMS or name in KETTLES or name in STRUCK or name.startswith("kit "):
        return "drums"
    if first in ("violins", "violas", "celli", "basses"):
        return "strings short" if name.endswith(("short", "pizz")) else "strings"
    if first == "violin":
        return "solo strings short" if name.endswith(("short", "pizz")) else "solo strings"
    if first in ("flute", "piccolo", "oboe", "clarinet", "bassoon", "recorder", "ocarina", "harmonica", "blues", "accordion", "bagpipe"):
        return "woodwind short" if name.endswith("short") else "woodwind"
    if first in ("horn", "trumpet", "trombone", "tuba"):
        return "brass short" if name.endswith("short") else "brass"
    if name.startswith(("organ", "small organ")):
        return "organ"
    if name in ("psaltery bowed", "vibes bowed"):
        return "bowed metal"
    if name in ("glock", "tube glock", "vibes", "tubular bells", "hand chimes", "kalimba", "mbira"):
        return "bells"
    if name in ("xylophone", "marimba", "balafon"):
        return "mallets"
    if name in ("harpsichord", "piano"):
        return "keys"
    if name.startswith(("black guitar", "green guitar", "archtop guitar")):
        return "guitar"
    return "plucked"


def kit_patches(name: str, strokes: dict[str, int]) -> list[tuple[int, Patch]]:
    """A kit's strokes, each as a patch on its note."""
    out, taken = [], set()
    special = KIT_STROKES.get(name, {})
    for stroke, note in strokes.items():
        if note in taken:
            continue
        taken.add(note)
        pattern = special.get(stroke, STROKES.get(stroke))
        if pattern is None:
            raise KeyError("Nothing is set down to be hit for the stroke %r" % stroke)
        made = None
        patterns = pattern if isinstance(pattern, tuple) else (pattern,)
        for place, each in enumerate(patterns):
            files = sorted(SAMPLES.glob(each))
            if not files:
                raise FileNotFoundError("No recordings match %s (for %s of the %s kit)" % (each, stroke, name))
            part = samples.struck(files, "%s %s" % (name, stroke), note, release=1500.0)
            if len(patterns) > 1:
                soft, hard = int(round(127 * place / len(patterns))) + 1, int(round(127 * (place + 1) / len(patterns)))
                part.zones = [samples.Zone(**dict(zone.__dict__, soft=soft, hard=hard)) for zone in part.zones]
            if made is None:
                made = part
            else:
                made.zones += part.zones
        gain = KIT_GAINS.get(name, {}).get(stroke, 0.0)
        if gain:
            made.zones = [samples.Zone(**dict(zone.__dict__, gain=gain)) for zone in made.zones]
        out.append((note, made))
    return out


_written: dict[tuple[str, bool], Path] = {}
# How many play each note of a held instrument, where that is more than the recording itself:
# the brass, whose every semitone was recorded, so that the players beside the first are the
# neighbouring semitones bent to the note (three horns, two trumpets, two trombones, one tuba).
PLAYERS = {"horn": 3, "trombone": 2}
# A vibrato for what was recorded dead straight and is heard alone: (times a second, cents either way, dB). The
# trumpet has the tune as one player; two straight trumpets a few cents apart were heard as "a cheesy synth".
VIBRATO = {"trumpet": (5.3, 9.0, 0.6)}
# How long a slurred note takes to come in over the note before it, in seconds, by family.
SLUR = {"strings": 0.12, "solo strings": 0.09, "woodwind": 0.07, "brass": 0.08}


def _dry(name: str) -> bool:
    """Whether an instrument was recorded with no room about it (TinySOL: one microphone, close)."""
    return name in RECORDED and RECORDED[name][0].startswith(SOL)


def instrument(name: str, slurs: bool = False) -> Path:
    """The sampler instrument (an SFZ file) for a recorded instrument, a big drum or a kit
    ("kit orchestra"). It is written afresh the first time it is asked for in a run, so that a
    change to how instruments are written reaches every one of them. With `slurs`, the
    instrument for a line of single notes: a note begun while the last is held joins it."""
    if (name, slurs) in _written:
        return _written[(name, slurs)]
    if name in programs.PROGRAMS:
        _written[(name, slurs)] = programs.wrapper(name, slurs)
        return _written[(name, slurs)]
    kind = family(name)
    slur = SLUR.get(kind, 0.0) if slurs else 0.0
    if name.startswith("kit "):
        from .orchestra import KITS
        strokes = KITS[name[4:]]
        hats = {strokes[each]: 1 for each in ("hat", "hat open") if each in strokes}
        text = sfz.kit(kit_patches(name[4:], strokes), chokes=hats, cuts={strokes[each]: where for each, where in KIT_CUTS.get(name[4:], {}).items()})
    elif name in DRUMS:
        parts, players = DRUMS[name]
        made_parts = []
        for pattern, centre, level, low, high in parts:
            files = sorted(SAMPLES.glob(pattern))
            if not files:
                raise FileNotFoundError("No recordings match %s (for %s)" % (pattern, name))
            made_parts.append((samples.struck(files, name, centre, release=1500.0), centre, level, low, high))
        text = sfz.layered(made_parts, players=players)
    elif name in NAKED:
        # One drum heard through its microphones at once, as recorded: one player, no shifting.
        text = sfz.layered([(_naked(microphone, stroke, name, 36), 36, level, 24, 60) for microphone, stroke, level in NAKED[name]],
                           players=1, track=0.0)
    else:
        read = patch(name)
        if read.held and any(zone.loop for zone in read.zones):
            first = name.split(" ")[0]
            # Every instrument is its recording as it is: a section that was recorded as a section has its players
            # in it, and a soloist is one player. (Sections used to be three recordings a few cents and a few
            # hundredths of a second apart: that is a chorus, and a chorus on strings is a keyboard's strings.)
            if kind == "strings":
                # (A section swells from its soft recording into its loud one: many players do not change all at once.)
                bite = patch(first + " short") if name.endswith(("long", "slow")) else None
                text = sfz.held(read, blend=True, range_db=14.0, drift=2.0, bite=bite, slur=slur)
            elif kind == "solo strings":
                text = sfz.held(read, range_db=14.0, drift=3.0, slur=slur)
            elif kind == "woodwind" and _dry(name):
                # Three recorded strengths: the note's own strength picks one (one player), and they differ as recorded.
                text = sfz.held(read, blend=False, dark=6000.0, opens=2400.0, range_db=5.0, drift=2.0, slur=slur)
            elif kind == "woodwind":
                text = sfz.held(read, range_db=18.0 if len({zone.soft for zone in read.zones}) == 1 else 13.0, drift=2.5, slur=slur)
            elif kind in ("brass", "brass short") and _dry(name):
                # The three recorded strengths fade into each other as the players swell: that is the whole of a brass
                # section's dynamics, and it is in the recordings. Nothing is added but a few decibels of range.
                count = PLAYERS.get(first, 1)
                text = sfz.held(read, players=count, blend=count > 1, dark=7000.0, opens=2400.0, range_db=4.0, drift=1.5, spread=26.0, slur=slur,
                                vibrato=VIBRATO.get(first) if name.endswith("long") else None)
            elif kind == "brass":
                text = sfz.held(read, dark=2400.0, opens=4000.0, range_db=14.0, drift=2.0, slur=slur)
            elif kind == "organ":
                text = sfz.held(read, dark=8000.0, opens=1800.0, range_db=8.0, drift=0.6)
            else:
                text = sfz.held(read, range_db=14.0, drift=2.5)
        elif kind == "drums":
            text = sfz.struck(read, dull=6000.0, opens=2400.0)
        else:
            text = sfz.struck(read)
    _written[(name, slurs)] = sfz.write(_file(name) + (" slurred" if slur else ""), text)
    return _written[(name, slurs)]


# ---------------------------------------------------------------------------------------------
# The effects on each instrument's channel
# ---------------------------------------------------------------------------------------------
def _db(value: float) -> float:
    return 10 ** (value / 20.0)


def equalise(*, low_cut: float = 0.0, high_cut: float = 0.0, low_shelf: tuple[float, float] | None = None,
             high_shelf: tuple[float, float] | None = None, bands: tuple[tuple[float, float, float], ...] = ()) -> str:
    """The studio's own equaliser (studio/jsfx/channel_eq: six plain filters, cheap enough for
    every channel): cuts in Hz, shelves as (Hz, dB), up to three bands as (Hz, dB, width in octaves)."""
    if len(bands) > 3:
        raise ValueError("The equaliser has three bands; %d were asked for" % len(bands))
    three = list(bands) + [(1000.0, 0.0, 1.0)] * (3 - len(bands))
    low = low_shelf or (100.0, 0.0)
    high = high_shelf or (8000.0, 0.0)
    return desk.js("freerock/channel_eq", low_cut, high_cut, low[0], low[1], *[value for band in three for value in band], high[0], high[1])


def ensemble(amount: float, *, voices: int = 6, rate: float = 0.35, depth: float = 2.5) -> str:
    """A chorus (Calf's multi chorus): for synths. Not for recorded strings."""
    return desk.lv2("Calf Multi Chorus", voices=voices, min_delay=6.0, mod_depth=depth, mod_rate=rate, stereo=180.0, vphase=300.0,
                    amount=amount, dry=1.0 - 0.35 * amount)


def phase(amount: float, *, rate: float = 0.06) -> str:
    """A slow phaser (Calf's): a sound's colour turning over some bars, as a dance floor's chords and pads move
    (at 0.06 Hz once in about eight bars at 110 BPM)."""
    return desk.lv2("Calf Phaser", base_freq=800.0, mod_depth=2500.0, mod_rate=rate, feedback=0.4, stages=4.0, amount=amount, dry=1.0)


def wide(side: float) -> str:
    """More of what differs between left and right (Calf's stereo tools): 1 leaves it as it is."""
    return desk.lv2("Calf Stereo Tools", slev=side)


def warm(amount: float) -> str:
    """Tape (Calf's tape simulator with its hiss and wobble off, and its own top cut out of
    the way): rounds the peaks and thickens what is under them."""
    return desk.lv2("Calf Tape Simulator", level_in=0.33 * (1.0 + 1.6 * amount), level_out=1.0 / (1.0 + 0.9 * amount), mix=min(0.3 + 0.5 * amount, 1.0),
                    lowpass=20000.0, noise=0.0, mechanical=0.0, magnetical=1.0)


def punch(strike: float, body: float) -> str:
    """A transient shaper (Calf's): more of the stroke, more or less of what rings after it."""
    return desk.lv2("Calf Transient Designer", attack_time=20.0, attack_boost=strike, release_time=250.0, release_boost=body, lookahead=0, mix=1.0)


def squeeze(threshold: float, ratio: float, attack: float, release: float, makeup: float = 0.0) -> str:
    """A compressor (Steve Harris's SC4): threshold and make-up in dB, times in milliseconds."""
    return desk.lv2("SC4", rms_peak=0.0, attack=max(attack, 1.5), release=release, threshold=max(threshold, -30.0), ratio=ratio, knee=5.0,
                    makeup_gain=max(makeup, 0.0))


def smash(amount: float, *, threshold: float = -28.0, ratio: float = 8.0, attack: float = 6.0, release: float = 110.0, makeup: float = 10.0) -> str:
    """A compressor laid beside the sound instead of over it (Calf's compressor with its mix
    part-way: what drummers' engineers call parallel compression). The strokes stay as they
    were played; what rings between them, the skin and the room, comes up under them.
    `amount` is how much of the squeezed sound is mixed in, 0 to 1."""
    return desk.lv2("Calf Compressor", threshold=_db(threshold), ratio=ratio, attack=attack, release=release, makeup=_db(makeup), knee=_db(6.0),
                    detection=0, stereo_link=0, mix=amount)


def echo(bpm: float, amount: float, *, left: int = 3, right: int = 3, again: float = 0.35) -> str:
    """A tempo echo from side to side (Calf's vintage delay), counted in sixteenths: three is a dotted eighth."""
    return desk.lv2("Calf Vintage Delay", timing=0, bpm=min(max(bpm, 30.0), 300.0), subdiv=4, time_l=left, time_r=right, feedback=again, amount=amount,
                    dry=1.0, medium=1, mix_mode=1)


def harp_amp(amount: float) -> str:
    """A harp player's amp (Calf's saturator): the bullet microphone's band before it (250 Hz to 5.5 kHz), the tubes driven
    by `amount` (0 to 1) with their even harmonics, a lift where the reed honks, and the speaker's top rolled off after.
    (Pushed 18 dB harder into the tubes, as a harp cupped round a bullet microphone can push an amp, it was tried and left off
    on 2026-11-22: the judges' SongEval 0.11 to 0.14 down where the harp carries the tune, Whiskey Groove's theme, the rest
    level.)"""
    return desk.lv2("Calf Saturator", level_in=1.0 + amount, level_out=1.0 / (1.0 + 0.8 * amount), mix=1.0, drive=2.0 + 7.0 * amount,
                    blend=8.0, hp_pre_freq=250.0, lp_pre_freq=5500.0, hp_post_freq=180.0, lp_post_freq=6000.0, p_freq=1400.0,
                    p_level=1.0 + 0.6 * amount, p_q=0.9)


def burn(amount: float) -> str:
    """A kick or a bass through a saturator with nothing cut before or after it (Calf's): the strokes as tall, and what is under them full of harmonics (0 to 1)."""
    return desk.lv2("Calf Saturator", level_in=1.0 + 0.6 * amount, level_out=1.0 / (1.0 + 0.5 * amount), mix=min(0.35 + 0.5 * amount, 1.0), drive=2.0 + 5.0 * amount, blend=3.0,
                    hp_pre_freq=10.0, lp_pre_freq=20000.0, hp_post_freq=10.0, lp_post_freq=14000.0, p_freq=1000.0, p_level=1.0, p_q=0.7)


def clip(drive: float, *, ceiling: float = -1.0, soft: float = 0.4, mix: float = 1.0) -> str:
    """A sound driven so many dB into a ceiling (studio/jsfx/clip), hard or soft: what a hard kick is made by."""
    return desk.js("freerock/clip", drive, ceiling, soft, mix)


def excite(amount: float) -> str:
    """Air (Calf's exciter): new harmonics made above 7.5 kHz out of what is under them, mixed in a little."""
    return desk.lv2("Calf Exciter", amount=amount, drive=8.5, blend=0.0, freq=7500.0)


def enhance(amount: float) -> str:
    """The bass made audible where a loudspeaker has no bottom (Calf's bass enhancer): harmonics of what lies under 100 Hz."""
    return desk.lv2("Calf Bass Enhancer", amount=amount, drive=8.5, blend=0.0, freq=100.0)


def lift(depth: float = 0.4, high: float = 1.5, *, threshold: float = -27.0) -> str:
    """Three bands held up and down (studio/jsfx/lift): what is under the threshold in each brought up, what is over it held, so that a lead's edge and the tail of
    its notes are heard with its body; `high` is dB on the highest band after it."""
    return desk.js("freerock/lift", depth, 260.0, 2600.0, threshold, 4.0, 1.7, 10.0, 22.0, 130.0, -1.0, 0.0, high, 0.0)


def ceiling(threshold: float = -1.0, push: float = 0.0) -> str:
    """A limiter (x42's): nothing goes over `threshold` dB. With `push`, the sound is turned
    up by so many dB into it, so its peaks are held and its body comes up: denser, louder."""
    return desk.lv2("x42-dpl - Digital Peak Limiter Stereo", gain=push, threshold=threshold, release=0.05)


def row(depth: float, dry: bool = False) -> str:
    """Where on the stage a player sits, front to back (Dragonfly's early reflections): the
    further back, the more of the first echoes off the walls and the bigger they are. The
    player's own sound is left whole and its top is left alone. A recording made close, with
    no room in it (`dry`), is given more of the stage: it has none of its own."""
    more = 1.7 if dry else 1.0
    return desk.lv2("Dragonfly Early Reflections", dry_level=100.0 - 10.0 * depth * more, early_level=min((10.0 + 25.0 * depth) * more, 60.0), program=2,
                    size=14.0 + 18.0 * depth, width=110.0 - 20.0 * depth, low_cut=80.0 - 30.0 * depth, high_cut=16000.0 - 4000.0 * depth)


def drum_room() -> str:
    """A big drum room around the drums themselves (Dragonfly's room reverb)."""
    return desk.lv2("Dragonfly Room Reverb", dry_level=90.0, early_level=20.0, early_send=20.0, late_level=25.0, size=14.0, width=100.0,
                    predelay=16.0, decay=0.7, diffuse=40.0, spin=2.7, wander=10.0, in_high_cut=16000.0, early_damp=10000.0, late_damp=7000.0,
                    low_boost=30.0, boost_freq=300.0, in_low_cut=4.0)


LOW_CUT = {"harmonica": 200.0, "blues": 220.0, "accordion": 110.0, "bagpipe": 220.0, "violins": 170.0, "violas": 115.0, "celli": 58.0, "basses": 30.0, "violin": 175.0, "flute": 230.0, "piccolo": 480.0, "oboe": 210.0,
           "clarinet": 130.0, "bassoon": 52.0, "recorder": 220.0, "ocarina": 400.0, "horn": 60.0, "trumpet": 150.0, "trombone": 55.0, "tuba": 30.0}
VOICING = desk.TEMPLATES / "voicing.json"          # what the ear worked out for each instrument's top (see `levels`)
_voicing: dict[str, dict] | None = None


def voiced(name: str) -> dict:
    """What the equaliser does to an instrument's top so that it stands where the same
    instrument stands in recordings that were liked: {"bands": ..., "high_shelf": ...} for
    `equalise`, worked out by `levels` and kept. Nothing, for an instrument there is no such
    recording of."""
    global _voicing
    if _voicing is None:
        _voicing = json.loads(VOICING.read_text(encoding="utf-8")) if VOICING.is_file() else {}
    found = _voicing.get(template_of(name))
    if not found and name.endswith(" short") and name in RECORDED and RECORDED[name][0] == RECORDED.get(name[:-6] + " long", ("",))[0]:
        found = _voicing.get(template_of(name[:-6] + " long"))          # the same recordings, begun and let go at once
    if not found:
        return {}
    return {"bands": tuple(tuple(band) for band in found["bands"]), "high_shelf": tuple(found["high_shelf"])}


def chain(name: str, bpm: float) -> list[str]:
    """The effects on a recorded instrument's channel, by its family. Less than there was: an
    equaliser that takes away what is under the instrument and sets its top by ear (`voiced`),
    and for a few families one thing more. Each further box used to be there on principle,
    and together they made the orchestra dull and wide and unlike itself."""
    kind = family(name)
    first = name.split(" ")[0]
    cut = programs.PROGRAMS[name].cut if name in programs.PROGRAMS else LOW_CUT.get(first, 0.0)
    tone = voiced(name)
    if name.startswith("geonkick:"):
        return [equalise(low_cut=30.0), warm(0.25)]                 # the sub under the kick: left as it was designed
    if name in NAKED:
        # The kick: its stroke brought out and what rings after it held back, the box at 350 Hz down, the beater up.
        return [punch(0.3, -0.15), equalise(low_cut=38.0, low_shelf=(75.0, 2.0), bands=((350.0, -3.0, 1.2), (3800.0, 3.0, 1.5))), smash(0.35), warm(0.3)]
    if _kit_plug(name):
        role = _role(name)
        if role == "war":
            # The stroke brought out, the box at 260 Hz down, the stick up; then the skin and the room brought up
            # under the strokes, and tape to thicken it.
            return [punch(0.35, 0.2), equalise(low_cut=36.0, bands=((260.0, -2.0, 1.2), (3600.0, 3.0, 1.6)), high_shelf=(9000.0, 2.0)),
                    smash(0.45), warm(0.4)]
        if role == "hands":
            return [punch(0.2, 0.0), equalise(low_cut=45.0, bands=((3500.0, 2.0, 1.6),)), smash(0.3)]
        # A kit behind a band. (Measured in "Lance Cry" against the rock kits that were liked, 2026-11-16: 4.5 dB too
        # much from 320 Hz to 5 kHz, 4 dB too little at 160 to 320 Hz, and strokes that rose 9 dB in ten milliseconds
        # where the liked ones rise 16: more stroke, less of what rings, the box down, the shell up, less tape.)
        # (2026-11-19: the cymbals 3.7 dB under the liked drum stems at the top, Lightning Runner, and the drummer's turn
        # from the hat to the ride moving the top under 3 dB, too little to tell: the top opened from 5 kHz. Measured alone
        # it moves the kits' level 0.1 dB. NB: measured afresh through this chain the two kits come out about 5 dB under
        # their faders in levels.json (-9.8 and -10.2 against -4.7 and -4.5): the band's drums have been heard, liked and
        # balanced against the liked stems at the faders as they are, so `python -m freerock.studio.sounds` is not run on
        # "Drumkit#kit" without bringing the band's drums down 5 dB with it.)
        return [punch(0.5, 0.0), equalise(low_cut=32.0, low_shelf=(200.0, 2.0), bands=((480.0, -4.0, 1.4), (2200.0, -2.0, 1.6)),
                                         high_shelf=(5000.0, 3.5)),
                smash(0.3), warm(0.15)]
    if name.startswith("blues harp"):
        # A harp cupped round a bullet microphone into a small tube amp, as a rock band's harp player plays (John Popper's
        # rig: a mic into a pair of overdriven tube heads, an echo after them): the microphone's band, nothing under 250 Hz
        # or over 5.5 kHz; the amp pushed into its tubes' growl; the reed's honk at 1.4 kHz; a slapback a sixteenth behind.
        return [equalise(low_cut=230.0, bands=((1400.0, 2.5, 1.0),)), harp_amp(0.6), echo(bpm, 0.12, left=1, right=1, again=0.12)]
    if kind == "woodwind" and _dry(name):
        # Recorded close: the keys and the breath are nearer than they are from a seat in the hall.
        return [equalise(low_cut=cut, high_shelf=(7500.0, -3.0))]
    if kind in ("strings", "strings short", "solo strings", "solo strings short", "woodwind", "woodwind short"):
        return [equalise(low_cut=cut, **tone)]
    if kind.startswith("brass"):
        return [equalise(low_cut=cut, **tone), warm(0.3)]
    if kind == "organ":
        return [equalise(low_cut=28.0, bands=((300.0, -2.0, 1.0),))]
    if kind == "bowed metal":
        return [equalise(low_cut=150.0)]
    if kind == "bells":
        return [equalise(low_cut=250.0, **tone), echo(bpm, 0.15)]
    if kind == "mallets":
        return [equalise(low_cut=90.0, **tone)]
    if kind == "keys":
        return [equalise(low_cut=45.0, **tone)]
    if kind == "voice":
        return [equalise(low_cut=max(cut, 110.0), bands=((350.0, -2.0, 1.2),), high_shelf=(9000.0, 2.0)), echo(bpm, 0.14)]
    if kind == "synth strings":
        return [equalise(low_cut=max(cut, 30.0))]
    if kind == "guitar":
        return [equalise(low_cut=max(cut, 60.0))]                   # (what its amplifier is fed: AMPS)
    if kind == "bass":
        return [equalise(low_cut=max(cut, 28.0)), squeeze(-20.0, 3.0, 12.0, 120.0, 2.0)]
    if kind == "plucked":
        return [equalise(low_cut=max(cut, 70.0) if name in programs.PROGRAMS else 70.0, **tone), echo(bpm, 0.1) if name in ("zither", "zither bent", "psaltery", "kalimba", "mbira") else ""]
    if name in ("war drums", "boom"):
        return [punch(0.3, 0.2), equalise(low_cut=34.0, bands=((280.0, -2.5, 1.2), (3200.0, 4.0, 1.8)), high_shelf=(8000.0, 3.0)), smash(0.5), warm(0.45)]
    if name == "frame drums":
        return [punch(0.3, 0.1), equalise(low_cut=45.0, bands=((400.0, -2.0, 1.2), (4000.0, 3.0, 1.6))), smash(0.35), warm(0.3)]
    if name in ("timpani", "great drum", "war drum", "tom mallet", "frame drum"):
        return [punch(0.25, 0.1), equalise(low_cut=32.0, bands=((450.0, -2.5, 1.4), (3500.0, 2.0, 1.6))), smash(0.3)]
    if name in ("gong", "anvil"):
        return [equalise(low_cut=60.0)]
    if name.startswith("kit "):
        # The cymbals and the tambourine were recorded close and are bright enough: the top is eased, not lifted.
        return [punch(0.25, 0.05), equalise(low_cut=30.0, bands=((400.0, -2.0, 1.0),), high_shelf=(8000.0, -4.0)), smash(0.3)]
    return [equalise(low_cut=40.0)]


def synth_chain(player: str, bpm: float) -> list[str]:
    """The effects on a synth's channel."""
    if player in (CHOIR, OOHS):
        return [equalise(low_cut=120.0, bands=((350.0, -2.0, 1.5),), high_shelf=(11000.0, 2.5)), ensemble(0.4, voices=6, rate=0.2, depth=3.0)]
    if player == SILK:
        return [equalise(low_cut=150.0, high_cut=9000.0), wide(1.5), echo(bpm, 0.12)]
    if player == SUB:
        return [equalise(low_cut=28.0, high_cut=260.0), squeeze(-18.0, 4.0, 25.0, 125.0, 2.0)]
    return []


def bus(channel: str, style: str = "") -> list[str]:
    """What is on a whole channel's folder. The drums: their room, a compressor that holds
    them together, tape, and a ceiling. The others: a gentle compressor that only takes the
    edge off the loudest notes, and a ceiling. (2026-11-16, night: "rewrite all music to be
    more dynamic". The compressors began 6 dB lower and every ceiling was pushed 3 dB, which
    flattened what the writer wrote between pianissimo and fortissimo.)"""
    # Under 28 Hz nothing is heard, and what is there uses up the room every loudspeaker and limiter has.
    if style == "house":
        # The house desk's channels, as they were before the orchestra's were held against the liked stems (house has
        # its own liked stems, and has not been held against them yet).
        if channel == "drums":
            return [equalise(low_cut=28.0), drum_room(), squeeze(-12.0, 2.5, 25.0, 180.0, 1.0), warm(0.3), ceiling(-1.5, push=1.0)]
        if channel == "bass":
            return [equalise(low_cut=28.0, low_shelf=(90.0, 2.5)), enhance(0.35), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), warm(0.25),
                    ceiling(-1.5, push=1.0)]
        if channel == "texture":
            return [equalise(low_cut=28.0), wide(1.25), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), warm(0.15), ceiling(-1.5, push=0.5)]
        if channel == "lead":
            return [equalise(low_cut=28.0), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), excite(0.25), warm(0.12), ceiling(-1.5, push=0.5)]
        return [equalise(low_cut=28.0), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), warm(0.15), ceiling(-1.5, push=0.5)]
    if style == "knight":
        # The band's channels (2026-11-17, night, the first Knight Rock piece held against the band stems that were liked:
        # the lead guitar 10 dB short in its middle, the pads 7 dB heavy there; the liked stems have next to nothing above
        # 2.5 kHz, 30 to 60 dB under their middle, more than any guitar or organ, so their top is not followed far).
        if channel == "drums":
            return [equalise(low_cut=28.0, high_shelf=(6000.0, -2.0)), drum_room(), squeeze(-12.0, 2.5, 25.0, 180.0, 1.0), warm(0.3),
                    ceiling(-1.5, push=1.0)]
        if channel == "bass":
            return [equalise(low_cut=28.0, low_shelf=(90.0, 2.5), high_shelf=(2000.0, -4.0)), enhance(0.25), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0),
                    warm(0.3), ceiling(-1.5, push=1.0)]
        if channel == "texture":
            return [equalise(low_cut=28.0, bands=((500.0, -3.0, 1.5),), high_shelf=(3000.0, -6.0)), wide(1.25), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0),
                    warm(0.15), ceiling(-1.5, push=0.5)]
        if channel == "lead":
            # (+3.5 dB, not 5: the heavy pieces' lead guitars were not short there, only the light pieces' fiddles and harmonicas.)
            return [equalise(low_cut=28.0, bands=((900.0, 3.5, 1.6),), high_shelf=(4000.0, -4.0)), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0),
                    warm(0.2), ceiling(-1.5, push=0.5)]
        return [equalise(low_cut=28.0, high_shelf=(4000.0, -2.0)), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), warm(0.2), ceiling(-1.5, push=0.5)]
    # (2026-11-17, night: the first pieces of the night held against the stems that were liked, studio/ear.py: the pads
    # 5 to 9 dB too bright from 2.5 to 10 kHz, the tune 3 to 6 dB too bright and short of its middle, the drums 2 to 7 dB
    # too bright, the accompaniment 1 to 3 dB dull. Half of each is taken back here, and after the second pass (pads still 3 dB
    # bright, the tune 3 dB) half of what was left: the liked stems were separated from
    # whole mixes, and separation dulls the top a little.)
    if channel == "drums":
        return [equalise(low_cut=28.0, high_shelf=(5000.0, -2.5)), drum_room(), squeeze(-12.0, 2.5, 25.0, 180.0, 1.0), warm(0.3),
                ceiling(-1.5, push=1.0)]
    if channel == "bass":
        # More of the bottom, and harmonics of it so that it is heard on small loudspeakers too; tape to thicken it. (Its
        # top a little down, 2026-11-17, night: where the low brass and the contrabassoon join the basses, the channel came
        # out 7 to 13 dB brighter than the liked bass stems; 2 dB, as the lighter pieces' basses were already a little dull.)
        return [equalise(low_cut=28.0, low_shelf=(90.0, 2.5), high_shelf=(2500.0, -2.0)), enhance(0.35), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0),
                warm(0.25), ceiling(-1.5, push=1.0)]
    if channel == "texture":
        return [equalise(low_cut=28.0, high_shelf=(4000.0, -5.5)), wide(1.25), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), warm(0.15),
                ceiling(-1.5, push=0.5)]
    if channel == "lead":
        return [equalise(low_cut=28.0, bands=((600.0, 2.0, 1.5),), high_shelf=(5000.0, -3.5)), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0),
                excite(0.1), warm(0.12), ceiling(-1.5, push=0.5)]
    return [equalise(low_cut=28.0, high_shelf=(5000.0, 1.0)), squeeze(-14.0, 2.0, 30.0, 250.0, 1.0), warm(0.15), ceiling(-1.5, push=0.5)]


def hall(seconds: float, *, top: float = 10000.0, low: float = 80.0, low_ring: float = 1.2) -> str:
    """The hall at the foot of a channel's folder (Dragonfly's hall reverb, giving only what
    the room adds): a concert hall that rings `seconds`, nothing in it above `top` Hz or under `low`,
    its lows (under 400 Hz) ringing `low_ring` times as long as the rest."""
    # Its "Large Bright Hall", with less ring in the bass and less wobble (its maker's advice for an orchestra).
    return desk.bare("hall", [desk.lv2("Dragonfly Hall Reverb", dry_level=0.0, early_level=0.0, late_level=100.0, size=min(24.0 + 7.5 * seconds, 58.0),
                                       width=100.0, delay=28.0, diffuse=90.0, low_cut=low, low_xo=400.0, low_mult=low_ring, high_cut=top,
                                       high_xo=min(5800.0, top * 0.58), high_mult=0.5, spin=1.0, wander=15.0, decay=seconds, early_send=20.0,
                                       modulation=10.0)])


# ---------------------------------------------------------------------------------------------
# Building and measuring
# ---------------------------------------------------------------------------------------------
def template_of(player: str) -> str:
    """What a player's track template is called."""
    if player.startswith("surge:"):
        name, _, tune = player[6:].partition("@")          # a patch tuned up (desk.surge) is a template of its own
        return _file("surge " + Path(name).stem + (" tuned %s cents" % tune.lstrip("+") if tune else ""))
    if player.startswith("zyn:"):
        return _file("zyn " + player[4:].replace(".xiz", "").replace(": ", " "))
    if player.startswith("geonkick:"):
        return _file("geonkick " + player[9:].replace("/", " "))
    if _kit_plug(player):
        return _file("avl " + player[4:].replace("#", " as "))
    return _file(player)


def wanted(names: list[str] | None = None) -> list[str]:
    """Every player the given written instruments need (all of them and the kits' plug-ins,
    if none are given)."""
    out: list[str] = []
    for name in names or list(SOUNDS):
        for player in SOUNDS[name].players:
            if player.name not in out:
                out.append(player.name)
    if not names:
        out += [plug for plug, _ in KIT_PLUGS.values() if plug not in out]
    return out


def _synth(player: str) -> bool:
    return player.startswith(("surge:", "zyn:"))


_tracks: dict[tuple[str, bool], str] = {}


def track_of(player: str, slurs: bool = False) -> str:
    """The text of a player's track: the sampler with its instrument (the one that slurs, for
    a line of single notes), a drum-kit plug-in, or a synth with its patch."""
    if (player, slurs) not in _tracks:
        if _synth(player):
            _tracks[(player, slurs)] = desk.template(template_of(player))
        elif player.startswith("geonkick:"):
            _tracks[(player, slurs)] = desk.bare(template_of(player), [desk.geonkick(player[9:])])
        elif _kit_plug(player):
            _tracks[(player, slurs)] = desk.bare(template_of(player), [desk.lv2(player[4:].split("#")[0])])
        else:
            _tracks[(player, slurs)] = desk.bare(_file(player), [desk.sfizz(instrument(player, slurs))])
    return _tracks[(player, slurs)]


def build(players: list[str], kits: list[str], *, display: str) -> None:
    """Writes the sampler instrument and the track template of each of these players and kits
    (the templates can be put into a project by hand in REAPER: Insert track from template)."""
    desk.TEMPLATES.mkdir(parents=True, exist_ok=True)
    synths = []
    for player in players:
        if player.startswith("surge:"):
            synths.append({"name": template_of(player), "fx": [desk.surge(player[6:])]})
        elif player.startswith("zyn:"):
            synths.append({"name": template_of(player), "fx": [{"kind": "fx", "name": "LV2i: ZynAddSubFX", "preset": player[4:]}]})
        else:
            (desk.TEMPLATES / (_file(player) + ".RTrackTemplate")).write_text(track_of(player), encoding="utf-8")
    for name in kits:
        (desk.TEMPLATES / (_file("kit " + name) + ".RTrackTemplate")).write_text(track_of("kit " + name), encoding="utf-8")
    if synths:
        desk.make_tracks(synths, display=display)


def _trial(name: str) -> tuple[list[Note], list[tuple[float, int, int]]]:
    """A few firm notes for hearing one instrument alone."""
    firm = [(0.0, sfz.DYNAMICS, 100)]
    if name.startswith("kit "):
        from .orchestra import KITS
        strokes = KITS[name[4:]]
        return [Note(beat, 0.5, strokes[stroke], 0.75) for beat, stroke in ((0, "boom"), (2, "snare"), (4, "boom"), (6, "snare"))], firm
    if _synth(name):
        return [Note(beat * 3.0, 2.6, pitch, 0.75) for beat, pitch in enumerate((48, 60, 72))], firm
    if name.startswith("geonkick:") or name in NAKED:
        return [Note(beat * 1.5, 0.5, 60 if name.startswith("geonkick:") else 36, 0.75) for beat in range(4)], firm
    if _kit_plug(name):
        struck = {"war": (41, 45, 36, 41), "hands": (36, 38, 41, 45)}.get(_role(name), (36, 38, 41, 38))
        return [Note(beat * 2.0, 0.5, pitch, 0.75) for beat, pitch in enumerate(struck)], firm
    key = 0
    if name in programs.PROGRAMS:
        low, high = _range(name)
        key = programs.PROGRAMS[name].key
    elif name in DRUMS:
        low, high = _range(name)
    else:
        read = patch(name)
        low, high = read.low, read.high
    low, high = low + key, high + key
    return [Note(beat * 3.0, 2.6, low + int((high - low) * part), 0.75) for beat, part in enumerate((0.25, 0.5, 0.75))], firm


# What a recorded instrument is held against among the recordings that were liked (studio.ear:
# what the stem was asked for, and its strength), by the instrument's first word. Only where
# the same instrument is there at the same strength: a bassoon held against a woodwind choir,
# or a section played firmly against one played softly, is told to be something it is not.
# With each: the most its top may be lifted, and the most it may be cut, in dB.
HEARD_AS = {"violins": ("violins in", "hard", 5.0, 3.0), "violin": ("solo fiddle", "", 5.0, 3.0), "horn": ("french horns in unison", "", 5.0, 3.0),
            "trumpet": ("trumpets in unison", "", 3.0, 6.0), "harp": ("solo harp", "", 0.0, 6.0)}


def _heard_as(name: str) -> tuple[str, str, float, float] | None:
    if _synth(name) or _kit_plug(name) or name not in RECORDED or name.endswith(("short", "pizz", "trem")):
        return None
    return HEARD_AS.get(name.split(" ")[0])


def _whole(path: Path, what: dict) -> None:
    """Keeps a table in its file, put in place whole: a song that is being made beside this reads it as well."""
    fresh = path.with_name("%s.%d.part" % (path.name, os.getpid()))
    fresh.write_text(json.dumps(what, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(fresh, path)


def levels(names: list[str], *, display: str, bpm: float = 120.0) -> dict[str, dict[str, float]]:
    """Plays each player alone, twice, and writes down three things for it. From its bare
    sound: how many dB it has to be turned to come out at LEVEL ("before" in levels.json: this
    is done ahead of its effects, so that every compressor and tape meets the level it is set
    for), and what the equaliser has to do to its top for it to stand where the same
    instrument stands in the recordings that were liked (voicing.json, see `voiced`). Then,
    with its effects on: how many more dB ("after": this is its fader)."""
    from .. import analysis
    from . import ear
    work = desk.TEMPLATES / "levels"
    work.mkdir(parents=True, exist_ok=True)
    each_s = 6.0
    had = json.loads(LEVELS.read_text(encoding="utf-8")) if LEVELS.is_file() else {}
    had = {name: value for name, value in had.items() if isinstance(value, dict)}
    global _voicing
    tones = json.loads(VOICING.read_text(encoding="utf-8")) if VOICING.is_file() else {}
    for stage in ("before", "after"):
        folders, stems = [], []
        for name in names:
            notes, firm = _trial(name)
            effects = []
            if stage == "after":
                effects = [turned(had[template_of(name)]["before"])] + (synth_chain(name, bpm) if _synth(name) else chain(name, bpm))
            stems.append(template_of(name))
            folders.append((desk.Line(template_of(name), track_of(name), notes, controls=firm, effects=[each for each in effects if each]), []))
        rpp = work / ("levels-%s.rpp" % stage)
        rpp.write_text(desk.project_flat(folders, bpm=bpm, seconds=each_s, out=work, tail=1.0), encoding="utf-8")
        desk.render(rpp, display=display, timeout=240.0)
        heard = desk.stems(work, stems, int((each_s + 1.0) * desk.RATE))
        for name, audio in heard.items():
            loud = analysis.loudness_lufs(audio, desk.RATE)
            if loud < -70.0:
                raise RuntimeError("The instrument %s made no sound when it was played alone (%s its effects)" % (name, stage))
            had.setdefault(name, {})[stage] = round(LEVEL - loud, 2)
        if stage == "before":
            for name in names:
                against = _heard_as(name)
                if against is None:
                    tones.pop(template_of(name), None)
                    continue
                mine = ear.profile(heard[template_of(name)], desk.RATE)
                tones[template_of(name)] = ear.top(mine, ear.reference(against[0], strength=against[1]), lift=against[2], cut=against[3])
            _whole(VOICING, tones)
            _voicing = tones
    _whole(LEVELS, had)
    global _levels
    _levels = had
    return had


def turned(amount: float) -> str:
    """A plain turn of the volume by so many dB (REAPER's own), with no ceiling in the way."""
    return desk.js("utility/volume", amount, 60)


_levels: dict[str, dict[str, float]] | None = None


def level(name: str) -> dict[str, float]:
    global _levels
    if _levels is None:
        if not LEVELS.is_file():
            raise FileNotFoundError("The instruments' levels have not been measured yet (%s)" % LEVELS)
        _levels = json.loads(LEVELS.read_text(encoding="utf-8"))
    name = template_of(name)
    if name[4:] in KIT_BASE and name.startswith("kit "):
        name = _file("kit " + KIT_BASE[name[4:]])                # (a kit with another snare in it stands where the kit does)
    if name not in _levels or "after" not in _levels[name]:
        raise KeyError("The level of %s has not been measured" % name)
    return _levels[name]


# ---------------------------------------------------------------------------------------------
# From a written voice to REAPER tracks
# ---------------------------------------------------------------------------------------------
# How far back each player sits, 0 at the front of the stage to 1 at the back wall: the strings
# in front, the woodwind behind them, then the brass, the percussion and the organ at the back.
# The further back, the more of the hall is heard with it and the less of its top.
DEPTHS = (("black guitar", 0.1), ("green guitar", 0.1), ("archtop guitar", 0.2), ("tagelharpa", 0.25), ("guitar banjo", 0.25), ("violin", 0.0), ("viola", 0.0), ("celli", 0.0), ("basses", 0.05), ("strumstick", 0.25), ("harp", 0.3), ("folk harp", 0.3),
          ("psaltery", 0.3), ("zither", 0.3), ("harpsichord", 0.35), ("piano", 0.35), ("kalimba", 0.4), ("mbira", 0.4),
          ("recorder", 0.4), ("ocarina", 0.4), ("harmonica", 0.3), ("blues harp", 0.3), ("accordion", 0.3), ("bagpipe", 0.35), ("flute", 0.45), ("piccolo", 0.45), ("oboe", 0.45), ("clarinet", 0.45), ("bassoon", 0.45),
          ("small organ", 0.5), ("horn", 0.6), ("balafon", 0.6), ("frame drum", 0.6), ("trumpet", 0.65), ("trombone", 0.65), ("tuba", 0.65),
          ("surge", 0.7), ("marimba", 0.7), ("vibes", 0.7), ("glock", 0.75), ("tube glock", 0.75), ("xylophone", 0.75), ("anvil", 0.75),
          ("hand chimes", 0.8), ("organ", 0.85), ("tubular bells", 0.85), ("war drum", 0.85), ("tom mallet", 0.85), ("kit", 0.85), ("avl", 0.85),
          ("timpani", 0.9), ("great drum", 0.9), ("boom", 0.9), ("gong", 0.95), ("swell", 0.95))
# How much of each kind of player goes to the hall, in dB (the hall gives back as much as it is sent).
SENDS = {"strings": -10.0, "strings short": -11.0, "solo strings": -11.0, "solo strings short": -12.0, "woodwind": -13.0, "woodwind short": -13.0,
         "brass": -9.0, "brass short": -10.0, "organ": -7.0, "bowed metal": -8.0, "bells": -8.0, "mallets": -10.0, "keys": -12.0, "plucked": -9.0,
         "drums": -13.0, "synth": -7.0, "voice": -7.0, "guitar": -13.0, "bass": -20.0, "synth strings": -12.0}
WAR_SEND = -8.0                # the war drums are in the hall as well as in their room


def depth_of(template: str) -> float:
    for name, program in programs.PROGRAMS.items():
        if _file(name) == template:
            return program.depth
    found = [(len(name), depth) for name, depth in DEPTHS if template.startswith(name)]
    if not found:
        raise KeyError("Nothing says how far back %r sits" % template)
    return max(found)[1]


def _placed(player: str, room: float) -> tuple[float, list[str]]:
    """How much of a player goes to the hall, and the effect that seats it on the stage."""
    name = template_of(player)
    kind = "synth" if _synth(player) else family(player)
    send = WAR_SEND if player in ("war drums", "boom", "gong") or _role(player) == "war" else SENDS[kind]
    if player.startswith("geonkick:"):
        return 0.0, []                                   # a sub does not ring in a hall
    if player in NAKED:
        return 10 ** (-20.0 / 20.0) * room, []
    if kind == "drums":
        return 10 ** (send / 20.0) * room, []           # the drums have their own room, on their bus
    depth = depth_of("surge" if _synth(player) else name)
    if _dry(player):
        return 10 ** ((send + 2.0) / 20.0) * room, [row(max(depth, 0.3), dry=True)]
    return 10 ** (send / 20.0) * room, [row(depth)] if depth >= 0.25 else []


def _dynamics(notes: list[Note], swells: list[tuple[float, float]], bpm: float) -> list[tuple[float, int, int]]:
    """Controller 1 under a held line: how hard it is being played from moment to moment. It
    sits at each note's strength, leans into a long note and falls away at its end (a held
    note is never still), and follows the writer's swells where there are any."""
    if not notes:
        return []
    ordered = sorted(notes, key=lambda note: note.start)
    step = 0.125
    first, last = ordered[0].start, max(note.start + note.length for note in ordered)
    count = int((last - first) / step) + 2
    curve = np.zeros(count)
    long = 1.0 * bpm / 60.0
    for index, note in enumerate(ordered):
        begin, end = int((note.start - first) / step), min(int((note.start + note.length - first) / step) + 1, count)
        if end <= begin:
            continue
        strength = min(max((note.loud - 0.12) / 0.8, 0.05), 1.0)
        shape = np.full(end - begin, strength)
        if note.length >= long and not swells:
            # A long note leans in, is fullest past its middle and eases off; how far and where differs from note to
            # note (but is the same each time the piece is played), and the last note of a phrase falls away.
            along = np.linspace(0.0, 1.0, end - begin)
            draw = (note.start * 7.31 + note.pitch * 0.37) % 1.0
            peak, depth = 0.55 + 0.2 * draw, 0.2 + 0.12 * ((draw * 3.7) % 1.0)
            climb = np.where(along < peak, along / peak, 1.0 - 0.6 * (along - peak) / (1.0 - peak))
            after = ordered[index + 1] if index + 1 < len(ordered) else None
            ends_phrase = after is None or (after.start - note.start - note.length) * 60.0 / bpm >= 0.4
            fall = np.where(along > 0.75, 1.0 - (0.45 if ends_phrase else 0.12) * (along - 0.75) / 0.25, 1.0)
            shape = strength * (1.0 - depth + depth * np.sin(0.5 * np.pi * np.clip(climb, 0.0, 1.0))) * fall
        curve[begin:end] = np.maximum(curve[begin:end], shape)
    # Between notes it stays where the last note left it, so a note's ringing-on does not jump.
    for index in range(1, count):
        if curve[index] == 0.0:
            curve[index] = curve[index - 1]
    if swells:
        beats = first + np.arange(count) * step
        marks = sorted(swells)
        curve *= np.interp(beats, [beat for beat, _ in marks], [max(amount, 0.0) ** 0.8 for _, amount in marks])
    if count > 4:
        curve = np.convolve(np.pad(curve, 2, mode="edge"), np.ones(5) / 5.0, mode="valid")
    return [(first + index * step, sfz.DYNAMICS, int(round(8 + 119 * min(max(value, 0.0), 1.0)))) for index, value in enumerate(curve)]


def _range(player: str) -> tuple[int, int]:
    if _synth(player):
        return 24, 108
    if _kit_plug(player):
        return 0, 127
    if player in NAKED:
        return 24, 60
    if player in programs.PROGRAMS:
        return programs.PROGRAMS[player].low, programs.PROGRAMS[player].high
    if player in DRUMS:
        return min(part[3] for part in DRUMS[player][0]), max(part[4] for part in DRUMS[player][0])
    read = patch(player)
    return read.low, read.high


def _swell(voice: Voice, title: str, bpm: float, taste: float, room: float) -> list[desk.Line]:
    """A cymbal swelling into a moment: for each written note, the recording that takes about
    as long as the note, laid so that it reaches its height where the note ends."""
    import soundfile
    clips = []
    for note in voice.notes:
        ends = (note.start + note.length) * 60.0 / bpm
        long = note.length * 60.0 / bpm
        took = min(SWELLS, key=lambda each: abs(each - long))
        file = SAMPLES / SWELLS[took]
        info = soundfile.info(str(file))
        # The recording rings on after its height: its height is where it is `took` seconds in.
        clips.append((max(ends - took, 0.0), info.duration, str(file)))
    send = 10 ** (-6.0 / 20.0) * room
    return [desk.Line(title, desk.bare("swell", []), volume=_db(-9.0) * taste, clips=clips, send=send,
                      effects=[equalise(low_cut=300.0), row(0.9)])]


def _slurred(notes: list[Note], beat: float) -> list[Note] | None:
    """If these notes are one line (no two of them sound together), the line as a player
    plays it: each note that is followed at once by a different one is held a moment into it,
    which is what tells the instrument to slur the second to the first. None, if they are not
    one line. A note followed by a gap, or by the same note again, is left as it is: the next
    one starts afresh."""
    ordered = sorted(notes, key=lambda note: (note.start, note.pitch))
    out = []
    for this, after in zip(ordered, ordered[1:] + [None]):
        if after is None:
            out.append(this)
            break
        gap = (after.start - this.start - this.length) * beat          # seconds of silence between them
        if after.start - this.start < 1e-6 or gap < -0.05:
            return None                                                 # together, or one over the other: chords
        if gap <= 0.09 and after.pitch != this.pitch:
            out.append(Note(this.start, after.start - this.start + 0.045 / beat, this.pitch, this.loud))
        else:
            out.append(this)
    return out


MUSE_LEVEL = 6.0               # dB: MuseScore's recordings are laid in this much up (it leaves a lot of room over its sounds)
MUSE_SEND = -12.0              # dB to the hall: Muse Sounds come with a room of their own; this sets them deep in one hall with the rest
MUSE_SENDS = {"Horn in F": -9.0, "Trumpet in B♭": -10.0, "Trombone": -10.0, "Tuba": -12.0, "Women": -8.0, "Men": -8.0, "Harp": -9.0, "Celesta": -8.0,
              "Tubular Bells": -7.0, "Glockenspiel": -8.0, "Contrabasses": -16.0,
              # A band stands close: its amplifiers a little way into the hall, its bass hardly at all, the tune further in.
              "Rhythm Guitar": -19.0, "Muted Guitar": -22.0, "Electric Guitar": -11.0, "Bass Guitar": -26.0, "Hammond Organ": -14.0}
ECHOED = ("Harp", "Celesta", "Glockenspiel", "Marimba", "Vibraphone", "Classical Guitar", "Clean Guitar")       # parts that get a tempo echo from side to side
MUSE_CUT = {"Violins 1": 170.0, "Violin": 170.0, "Violas": 115.0, "Viola": 115.0, "Flute": 230.0, "Piccolo": 480.0, "Oboe": 210.0, "Trumpet in B♭": 150.0,
            "Clarinet in B♭": 130.0, "Women": 150.0, "Celesta": 200.0, "Glockenspiel": 400.0,
            "Rhythm Guitar": 85.0, "Muted Guitar": 85.0, "Electric Guitar": 110.0, "Hammond Organ": 90.0,       # under the guitars and the organ is the bass guitar's
            # A sound given to a part of another size: its own cut, not the part's (a bass flute is not a flute's 230 Hz).
            "Muse Woodwinds/Bass Flute": 90.0, "Muse Woodwinds/Bass Clarinet": 45.0, "Muse Brass/Euphonium": 40.0, "Muse Handbells/Handbells": 180.0,
            "Muse Woodwinds/Contrabassoon": 22.0, "Muse Woodwinds/Contrabass Flute": 40.0, "Muse Choir/Full Choir": 70.0,
            "Muse Handbells/Handchimes": 180.0, "Muse Keys/Dream Piano": 35.0,
            "Muse Woodwinds/Baritone Saxophone": 55.0, "Muse Woodwinds/Tenor Saxophone": 80.0, "Muse Woodwinds/Alto Saxophone": 110.0,
            "Muse Woodwinds/Soprano Saxophone": 170.0, "Muse Keys/Suitcase Piano": 60.0, "Muse Keys/Wurly 200A": 80.0, "Muse Keys/Upright Piano": 60.0}
MUTED_TOP = 3200.0             # Hz: a muted string has nothing above this
# Where the two rhythm guitars sit (one each side, as a record is made), and how far the second is behind the
# first: two takes are never together to the sample, and that is what makes two guitars sound like two.
MUSE_SEATS = {"Muse Guitars Vol 1/Electric LP - Heavy": -0.6, "Muse Guitars Vol 1/Electric SC - Heavy": 0.65}
MUSE_LATE = {"Muse Guitars Vol 1/Electric SC - Heavy": 0.011}
# The band's sounds one at a time against the rock stems that were liked (2026-11-16: the same riff, tune and bass
# line played by each, measured by octave). Played the same riff the Les Paul is 8 dB quieter than the Stratocaster
# (-26 against -18.5 LUFS): they are brought level, the Stratocaster a little under, since it is all middle. The Les
# Paul has 6 dB more than the liked guitars from 1.2 to 5 kHz and 24 dB more fizz over 10 kHz; the Stratocaster has
# 9 dB more at 320 to 640 Hz (a honk); the lead is 9 dB hotter at 2.5 to 5 kHz than the liked leads are; the bass is
# close, with less of the pick; the Hammond is brighter, and so wide that its two sides nearly cancel in the bass.
MUSE_TRIM = {"Muse Guitars Vol 1/Electric LP - Heavy": 4.0, "Muse Guitars Vol 1/Electric SC - Heavy": -5.0,
             # (the same tune on the band's lead guitar stands at -20.5 LUFS, on the tenor saxophone at -13: 2026-11-23, audition_bands)
             "Muse Woodwinds/Tenor Saxophone": -6.0, "Muse Woodwinds/Alto Saxophone": -6.0, "Muse Woodwinds/Baritone Saxophone": 0.0,
             "Muse Woodwinds/Soprano Saxophone": -1.0}
# (The first whole piece, "Lance Cry", measured the same evening: the two guitars together stood where the liked ones
# do from 160 Hz to 10 kHz, 6 dB short under 160 Hz; the lead still had 5 dB too much from 640 Hz to 5 kHz and 8 to
# 20 dB too little under 320 Hz: a thin, bright lead. So: more of the bottom string on the Les Paul, and the lead
# given a body and its top taken down further.)
MUSE_TONE = {"Muse Guitars Vol 1/Electric LP - Heavy": dict(low_shelf=(170.0, 3.0), bands=((1800.0, -3.0, 1.5),), high_shelf=(7500.0, -8.0)),
             "Muse Guitars Vol 1/Electric SC - Heavy": dict(bands=((450.0, -5.0, 1.4),)),
             "Muse Guitars Vol 1/Electric LP - Lead": dict(bands=((260.0, 4.0, 1.6), (3200.0, -7.0, 1.8)), high_shelf=(7500.0, -8.0)),
             "Muse Guitars Vol 1/Electric Bass": dict(bands=((800.0, 3.0, 1.2),)),
             "Muse Keys/Hammond Organ": dict(bands=((1500.0, -3.0, 2.0),))}
MUSE_NARROW = {"Muse Guitars Vol 1/Electric Bass": 0.35, "Muse Keys/Hammond Organ": 0.4}       # how much of what differs between left and right is kept


# The band's other guitars and basses (2026-11-23: "all the knight rock songs sound like the same song", "too much of the same instrument sounds"): Muse's
# clean guitars and its bass, each through an amplifier of the studio's own (studio/jsfx/amp). `seats` is where its parts sit, in the order muse.PARTS
# names them; `level` brings each to where the house band's two guitars stand together (the same riff, three quarters of full strength), the basses to the
# house band's bass, with what it is held by (muse.SQUEEZE) counted in.
@dataclass(frozen=True)
class Amp:
    valve: int                 # 0 clean, 1 crunch, 2 drive, 3 fuzz, 4 torn
    gain: float                # dB into it
    bass: float = 0.0          # dB, the tone stack
    middle: float = 0.0
    treble: float = 0.0
    at: float = 650.0          # Hz: where the middle is
    top: float = 5200.0        # Hz: the loudspeaker's top
    octave: float = 0.0        # the octave under
    tremolo: float = 0.0
    rate: float = 5.2          # Hz
    spring: float = 0.0
    level: float = 0.0         # dB
    tight: float = 80.0        # Hz: what the valve is not given
    bright: float = 0.0        # dB: its top before the valve
    presence: float = 0.0      # dB: 2.8 kHz after it
    seats: tuple[float, ...] = (0.0,)
    chorus: float = 0.0        # an ensemble after it
    hand: float = 0.0          # how far its volume follows the hand after it (1: as a bass straight from its jack): what it holds together is a soft note as loud as a hard one
    echo: float = 0.0          # a dotted eighth after it

    def effects(self, bpm: float) -> list[str]:
        out = [desk.js("freerock/amp", self.valve, self.gain, self.bass, self.middle, self.treble, self.at, self.top, self.octave, self.tremolo, self.rate,
                       self.spring, self.level, self.tight, self.bright, self.presence)]
        if self.chorus:
            out.append(ensemble(self.chorus, voices=4, rate=0.6, depth=3.0))
        if self.echo:
            out.append(echo(bpm, self.echo))
        return out


# What plays as loud with a soft hand as with a hard one by itself, and how far its volume follows the hand for it (2026-11-24, the same bars at 0.9 and at 0.35 of full strength: MuseScore's
# basses through these amplifiers fall 11 and 12 dB, the jazz bass fell 3, the bowed one 2, the tuba 4, and the saxophones' reeds not at all).
HANDS: dict[str, float] = {"war tuba": 0.6, "saxcordion": 1.0, "growl sax": 0.35}
_SIDES = (-0.6, 0.6)
AMPS: dict[str, Amp] = {
    "crunch guitar": Amp(1, 18.0, bass=0.0, middle=3.0, treble=3.0, at=900.0, top=6000.0, seats=_SIDES, tight=260.0, bright=9.0, presence=3.0, level=-26.9),
    "crunch muted": Amp(1, 15.0, bass=2.0, middle=2.0, treble=0.0, at=800.0, top=4200.0, seats=_SIDES, tight=160.0, bright=6.0, level=-22.2),
    "fuzz guitar": Amp(3, 24.0, bass=2.0, middle=-3.0, treble=2.0, at=700.0, top=4800.0, octave=0.1, seats=_SIDES, tight=200.0, bright=9.0, presence=2.0, level=-28.7),
    "fuzz muted": Amp(3, 18.0, bass=3.0, middle=-1.0, treble=-3.0, top=3400.0, tight=140.0, bright=5.0, level=-24.6),
    "doom guitar": Amp(2, 28.0, bass=4.0, middle=-2.0, treble=-1.0, at=900.0, top=3800.0, octave=0.3, seats=_SIDES, tight=130.0, bright=9.0, presence=1.0, level=-29.4),
    "doom muted": Amp(2, 22.0, bass=4.0, middle=-1.0, treble=-4.0, top=3000.0, octave=0.2, tight=110.0, bright=5.0, level=-25.8),
    "chop guitar": Amp(2, 16.0, bass=-2.0, middle=5.0, treble=3.0, at=1300.0, top=5200.0, seats=(-0.35,), tight=320.0, bright=8.0, presence=3.0, level=-23.6),
    "chop muted": Amp(2, 14.0, bass=0.0, middle=3.0, treble=-1.0, at=1100.0, top=3800.0, seats=(0.35,), tight=220.0, bright=5.0, level=-21.8),
    "twang guitar": Amp(0, 6.0, bass=-3.0, middle=-1.0, treble=6.0, at=500.0, top=7500.0, tremolo=0.5, rate=5.6, spring=0.5, seats=(-0.25,), tight=150.0, bright=6.0, presence=4.0, level=-12.6),
    "chime guitar": Amp(0, 5.0, bass=-3.0, middle=-1.0, treble=6.0, top=8000.0, spring=0.2, seats=(0.3,), chorus=0.5, echo=0.28, tight=150.0, bright=6.0, presence=3.0, level=-18.2),
    "sweet lead": Amp(1, 24.0, bass=1.0, middle=4.0, treble=-2.0, at=900.0, top=4600.0, spring=0.15, echo=0.2, tight=110.0, level=-29.0),
    "fuzz lead": Amp(3, 30.0, bass=1.0, middle=1.0, treble=-4.0, at=850.0, top=3800.0, echo=0.22, tight=100.0, level=-30.2),
    # (the amplified cellos and viola: the same riff at -16 LUFS, the same muted string at -17, the same tune at -20.5, as the house band's)
    "riff celli": Amp(2, 14.0, bass=1.0, middle=1.0, treble=1.0, at=900.0, top=5200.0, seats=_SIDES, tight=70.0, bright=4.0, presence=2.0, level=-26.4),
    "muted celli": Amp(2, 12.0, bass=2.0, middle=0.0, treble=-2.0, top=3600.0, seats=_SIDES, tight=70.0, bright=3.0, level=-24.4),
    "fuzz viola": Amp(2, 18.0, bass=1.0, middle=2.0, treble=-2.0, at=900.0, top=4600.0, spring=0.15, echo=0.2, tight=110.0, level=-28.0),
    "torn organ": Amp(2, 14.0, bass=1.0, middle=2.0, treble=-1.0, at=1000.0, top=4800.0, seats=(0.0,), tight=90.0, bright=2.0, presence=1.0, level=-10.6),
    "fuzz wurly": Amp(1, 18.0, bass=1.0, middle=3.0, treble=1.0, at=900.0, top=4800.0, tremolo=0.2, rate=5.0, seats=(0.2,), tight=110.0, bright=4.0, presence=2.0, level=-20.2),
    "fuzz bass": Amp(3, 14.0, bass=3.0, middle=4.0, treble=0.0, at=800.0, top=3600.0, tight=25.0, bright=8.0, level=-19.3),
    # (Found on 2026-11-24: the hollow-bodied guitars, the tagelharpa, the saxophones, the erhu and the jazz bass; fed at sounds.LEVEL, 10 dB under Muse's.)
    "hollow guitar": Amp(1, 26.0, bass=1.0, middle=1.0, treble=3.0, at=800.0, top=6200.0, spring=0.2, seats=_SIDES, tight=180.0, bright=5.0, presence=3.0, level=-21.4),
    "hollow muted": Amp(1, 22.0, bass=2.0, middle=1.0, treble=1.0, top=4600.0, spring=0.1, seats=_SIDES, tight=140.0, bright=4.0, level=-16.0),
    "hollow lead": Amp(1, 28.0, bass=0.0, middle=3.0, treble=1.0, at=900.0, top=5200.0, tremolo=0.35, rate=5.8, spring=0.4, echo=0.18, tight=130.0, bright=4.0, presence=2.0, level=-21.2),
    "archtop guitar": Amp(0, 12.0, bass=1.0, middle=1.0, treble=-2.0, at=500.0, top=4200.0, spring=0.25, seats=(0.25,), tight=90.0, level=-3.0),
    "riff harpa": Amp(2, 24.0, bass=3.0, middle=0.0, treble=0.0, at=900.0, top=4600.0, octave=0.15, seats=(-0.5, 0.5), tight=70.0, bright=4.0, presence=2.0, level=-24.7),
    "riff sax": Amp(1, 20.0, bass=1.0, middle=2.0, treble=1.0, at=900.0, top=5600.0, seats=(-0.45, 0.45), tight=60.0, bright=2.0, presence=2.0, level=-18.0),
    "torn sax": Amp(2, 16.0, bass=0.0, middle=2.0, treble=1.0, at=900.0, top=5600.0, seats=(0.0,), tight=60.0, bright=2.0, presence=2.0, spring=0.1, level=-15.0),
    "wired erhu": Amp(2, 22.0, bass=1.0, middle=2.0, treble=-2.0, at=900.0, top=4600.0, spring=0.15, echo=0.2, tight=120.0, level=-23.9),
    # (Its first songs' basses stood 10 and 14 dB over the liked stems' in their middle and 21 and 30 at their top, 6 thin under 80 Hz: a clank where a bass should be, 2026-11-25. Shut at 1.9 kHz, its middle let down and its
    # bottom up, it stands 6 to 11 over from 320 Hz to 1.2 kHz, which is the growl, and level under that.)
    "growly bass": Amp(1, 12.0, bass=8.0, middle=-5.0, treble=-8.0, at=800.0, top=1900.0, tight=25.0, bright=0.0, level=5.0, hand=1.5),
    # (House's two, at its level: at a rock band's the sub that goes under a House bass stood 17 dB under it, Scrap Yard's 40 to 80 Hz at -19 dB of the whole; and the bowed one without an amplifier
    # was the sub and nothing over it, Meat Locker's 320 Hz up 23 dB down.)
    # (The bowed synthesiser's lead and stabs, 2026-11-24, 17:30: alone they were the dullest things in House, 30 dB down by 2.5 kHz, and Meat Locker the softest of the hard songs: torn.)
    # (The bowed synthesiser's lead, through a fuzz with its top pushed into it and its middle at 1 kHz, had its fifth, ninth and tenth overtones over its own note: Power Cut II's riff, in F minor, was heard as
    # 26 in 100 of an A, 55% in its key. Six settings on F3 and C sharp 3, 2026-11-24, 22:30: through the torn valve, its middle at 450, the note is 4 to 6 dB over its fifth and 10 over what lies past it.)
    "heart lead": Amp(4, 22.0, bass=0.0, middle=4.0, treble=1.0, at=450.0, top=5200.0, seats=(0.0,), tight=90.0, bright=3.0, presence=3.0, hand=0.5, level=-29.9),
    "heart stab": Amp(3, 22.0, bass=1.0, middle=2.0, treble=4.0, at=1100.0, top=7000.0, seats=(0.0,), tight=120.0, bright=10.0, presence=5.0, hand=0.5, level=-18.7),
    "driven bass": Amp(1, 18.0, bass=3.0, middle=2.0, treble=0.0, at=700.0, top=4200.0, tight=25.0, bright=4.0, level=-16.0),
    "iron bass": Amp(1, 20.0, bass=2.0, middle=3.0, treble=0.0, at=700.0, top=4200.0, tight=25.0, bright=5.0, level=-8.0),
    "torn bass": Amp(1, 16.0, bass=3.0, middle=2.0, treble=-1.0, at=700.0, top=3600.0, tight=25.0, bright=4.0, level=-2.5, hand=1.5),
    # (Clean and closed at 1.8 kHz it had nothing over its second overtone: four light songs of one night 8 to 10 dB thin in their middle and 32 to 36 under the liked stems' at their top, and the lift a light
    # band's bass has at 800 Hz is the picked and the fretless one's. On its crunch, a step's middle at 850: -24, -37 and -43 in the octaves from 320, 640 and 1250 Hz where the liked stand at -26, -33 and -38,
    # and it was at -29, -47 and -52; 2026-11-24, 23:20. Darker than they are still: it is the round one.)
    "round bass": Amp(1, 8.0, bass=3.0, middle=4.0, treble=-5.0, at=850.0, top=2800.0, tight=25.0, level=-10.5),
}


def firm_loudness(audio: np.ndarray, rate: int, notes: list[Note], bpm: float) -> float:
    """How loud a performance is where it is played firmest (LUFS): the stretches of its notes
    struck within about 4 dB of its hardest, laid end to end (all of it, where those come to less
    than a second)."""
    from .. import analysis
    top = max(note.loud for note in notes)
    spans: list[list[float]] = []
    for note in sorted(notes, key=lambda each: each.start):
        if note.loud < 0.8 * top:
            continue
        first, last = note.start * 60.0 / bpm, (note.start + note.length) * 60.0 / bpm
        if spans and first <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], last)
        else:
            spans.append([first, last])
    pieces = [audio[int(first * rate):int(last * rate)] for first, last in spans]
    firm = np.concatenate(pieces) if pieces else audio[:0]
    return analysis.loudness_lufs(firm if len(firm) >= rate else audio, rate)


def _muse(voice: Voice, title: str, bpm: float, taste: float, room: float, seed: int, level: float | None = None) -> list[desk.Line]:
    """The tracks of a voice that MuseScore plays (studio.muse): for each part that has some
    of its notes, MuseScore's recording of that part laid on a track of its own. Which Muse
    Sound plays a part that has several is drawn from the piece's `seed`. With `level` (LUFS),
    each recording is turned to play at it where it is played firmest, as the other players are
    measured to (LEVEL); without, Muse Sounds keep their balance among themselves."""
    import soundfile
    out = []
    own = AMPS.get(voice.instrument)
    for index, (part, way, notes, sound) in enumerate(muse.shared(voice.instrument, voice.notes, seed)):
        made = muse.perform(part, notes, bpm=bpm, way=way, sound=sound, swells=voice.swells or None)
        if level is None:
            volume = _db(MUSE_LEVEL + MUSE_TRIM.get(sound or "", 0.0))
        else:
            audio, rate = soundfile.read(str(made), dtype="float32", always_2d=True)
            volume = _db(level - firm_loudness(audio, rate, notes, bpm))
        effects = [equalise(low_cut=MUSE_CUT.get(sound or "", MUSE_CUT.get(part, 28.0)), high_cut=MUTED_TOP if part == "Muted Guitar" else 0.0, **MUSE_TONE.get(sound or "", {}))]
        if sound in MUSE_NARROW:
            effects.append(wide(MUSE_NARROW[sound]))
        if own is not None:
            effects += own.effects(bpm)                        # through an amplifier of its own; its echo is its own too
        elif part in ECHOED or way == "pizz":
            effects.append(echo(bpm, 0.16))                    # plucked and struck things answer themselves, a dotted eighth later
        if part in ("Horn in F", "Trumpet in B♭", "Trombone", "Tuba"):
            effects.append(warm(0.25))                         # brass through tape: rounder at the top of a swell
        if part == "Electric Guitar" and own is None:
            effects += [echo(bpm, 0.22), warm(0.2)]            # a lead guitar's echo, and tape on its top
        if part in ("Rhythm Guitar", "Muted Guitar", "Bass Guitar"):
            effects.append(warm(0.2))
        late = MUSE_LATE.get(sound or "", 0.011 if own is not None and index else 0.0)
        out.append(desk.Line("%s: %s" % (title, part), desk.bare(part, []), volume=volume * taste,
                             pan=own.seats[min(index, len(own.seats) - 1)] if own is not None else MUSE_SEATS.get(sound or "", 0.0),
                             clips=[(late, soundfile.info(str(made)).duration, str(made))], send=_db(MUSE_SENDS.get(part, MUSE_SEND)) * room,
                             effects=effects))
    if voice.instrument in ("basses", "basses slow"):
        # Stacked under the basses where they play out: a synth's plain sub at their pitch, felt more than heard.
        out += lines(Voice(notes=list(voice.notes), instrument="sub"), title + " sub", bpm, taste=taste, room=room, seed=seed)
    return out


# The effect marks the desk plays (score.EFFECTS), and which setting of which of the studio's effects each one draws.
PEDAL_MARKS = {"wah": 0, "wah depth": 2, "wah position": 3, "phaser": 4, "flanger": 7, "flanger depth": 10, "flanger position": 11,
               "echo": 12}
SWEEP_MARKS = {"lowpass": (0, 20.0, 20000.0), "highpass": (2, 20.0, 4000.0)}


def marked(voice: Voice, bpm: float) -> list[str]:
    """The effects a part's marks ask for, as REAPER plays them (2026-11-18: "the music itself should denote the effects
    it shouldnt be standard"): the pedals (studio/jsfx/pedals) and the filters (studio/jsfx/sweep), each mark drawn as
    that effect's envelope, set as the part's settings say. None for a part with no marks."""
    marks, settings = voice.effects, voice.settings
    unknown = set(marks) - set(PEDAL_MARKS) - set(SWEEP_MARKS) - {"bend"}         # (a bend is the wheel's, `bent`, or a recording's envelope)
    if unknown:
        raise ValueError("The desk does not play the effect marks %s" % ", ".join(sorted(unknown)))
    second = 60.0 / bpm

    def first(name: str, default: float) -> float:
        return marks[name][0][1] if marks.get(name) else default
    out = []
    if any(marks.get(name) for name in PEDAL_MARKS):
        effect = desk.js("freerock/pedals", first("wah", 0.0), settings.get("wah beats", 1.0), first("wah depth", 1.0), first("wah position", 0.5),
                         first("phaser", 0.0), settings.get("phaser bars", 2.0), settings.get("phaser feedback", 0.45),
                         first("flanger", 0.0), settings.get("flanger bars", 4.0), settings.get("flanger feedback", 0.6),
                         first("flanger depth", 1.0), first("flanger position", 0.0), first("echo", 0.0), settings.get("echo beats", 0.75),
                         1.0, settings.get("echo feedback", 0.45))
        for name, param in PEDAL_MARKS.items():
            if marks.get(name):
                effect = desk.automated(effect, param, [(at * second, value) for at, value in marks[name]], 0.0, 1.0)
        out.append(effect)
    if any(marks.get(name) for name in SWEEP_MARKS):
        effect = desk.js("freerock/sweep", first("lowpass", 20000.0), settings.get("lowpass resonance", 0.2), first("highpass", 20.0),
                         settings.get("highpass resonance", 0.0))
        for name, (param, low, high) in SWEEP_MARKS.items():
            if marks.get(name):
                effect = desk.automated(effect, param, [(at * second, value) for at, value in marks[name]], low, high)
        out.append(effect)
    return out


def lines(voice: Voice, title: str, bpm: float, *, taste: float = 1.0, room: float = 1.0, seed: int = 0,
          muse_level: float | None = None) -> list[desk.Line]:
    """The REAPER tracks that play one written voice. `taste` turns it up or down as a whole;
    `room` is how much hall the piece has (1 is the usual). Where MuseScore's orchestra is
    there (studio.muse), it plays the instruments it has; the drums, and whatever it has not,
    are the studio's own. `muse_level` measures MuseScore's recordings to a level (see `_muse`):
    for a voice that shares its channel with the studio's own players. What the voice's effect
    marks ask for (`marked`) goes on each of its tracks after the track's own tone, before its
    echo, its tape and its room: where a pedalboard goes. Its bends are the pitch wheel of a
    track that plays notes (`bent`), and the pitch envelope of a recording laid in (desk.Line.bends)."""
    made = _lines(voice, title, bpm, taste=taste, room=room, seed=seed, muse_level=muse_level)
    lift = voice.settings.get("gain db", 0.0)
    if lift:
        for line in made:
            line.volume *= _db(lift)                    # (a part set to stand out from its instrument's level: a solo)
    pedals = marked(voice, bpm)
    if pedals:
        for line in made:
            line.effects = list(line.effects[:1]) + pedals + list(line.effects[1:])
    if voice.effects.get("bend"):
        marks = voice.effects["bend"]
        wheel = bent(marks, bpm)
        for line in made:
            if line.notes:
                line.controls = sorted(line.controls + wheel)       # on each of its players' tracks: whichever plays the note is bent
            if line.clips:
                # (2026-12-09: a recording laid in, MuseScore's, has no wheel, and its bends were dropped without a word: the
                # lead guitar's, the sweet and fuzz leads' and the fuzz viola's solos played straight.) The recording is bent
                # itself, by a pitch envelope on it (desk.pitch_envelope); where it holds several notes at once, they are bent
                # together, as a whammy bar bends them.
                line.bends = list(marks)
    return made


def bent(points: list[tuple[float, float]], bpm: float) -> list[tuple[float, int, int]]:
    """A part's "bend" marks (beat, semitones) as the pitch wheel (desk.PITCH) of the sampler, whose wheel reaches two
    semitones each way: drawn straight from mark to mark, a step every hundredth of a second where it moves."""
    step = 0.01 * bpm / 60.0
    out: list[tuple[float, int, int]] = []

    def wheel(semitones: float) -> int:
        return min(max(int(round(8192 + min(max(semitones, -2.0), 2.0) / 2.0 * 8192)), 0), 16383)
    for (at, value), (to, then) in zip(points, points[1:] + [points[-1]]):
        out.append((at, desk.PITCH, wheel(value)))
        count = int((to - at) / step) if then != value and to > at else 0
        for each in range(1, count):
            out.append((at + each * step, desk.PITCH, wheel(value + (then - value) * each / count)))
    return out


def _lines(voice: Voice, title: str, bpm: float, *, taste: float = 1.0, room: float = 1.0, seed: int = 0,
           muse_level: float | None = None) -> list[desk.Line]:
    if not voice.drums and voice.instrument in muse.PARTS and muse.available():
        return _muse(voice, title, bpm, taste, room, seed, muse_level)
    if voice.drums:
        if not voice.instrument.startswith("kit "):
            raise ValueError("The drum voice %s does not say which kit it is" % title)
        out, left = [], list(voice.notes)
        kit = voice.instrument[4:]
        if kit in KIT_PLUGS:
            # The strokes a drum-kit plug-in has are played by it; the rest stay with the recordings in the sampler.
            from .orchestra import KITS
            plug, table = KIT_PLUGS[kit]
            strokes = KITS[kit]
            to = {strokes[stroke]: note for stroke, note in table.items() if stroke in strokes}
            mine = [Note(note.start, note.length, to[note.pitch], note.loud) for note in left if note.pitch in to]
            left = [note for note in left if note.pitch not in to]
            if mine:
                send, placed = _placed(plug, room)
                out.append(desk.Line("%s: %s" % (title, template_of(plug)), track_of(plug), mine, volume=_db(level(plug)["after"]) * taste, pan=0.0,
                                     send=send, effects=[turned(level(plug)["before"])] + chain(plug, bpm) + placed))
        if left:
            name = _file(voice.instrument)
            send, placed = _placed(name, room)
            out.append(desk.Line(title, track_of(name), left, volume=_db(level(name)["after"] + KIT_LEVEL.get(kit, 0.0)) * taste, pan=0.0, send=send,
                                 effects=[turned(level(name)["before"])] + chain(name, bpm) + placed))
        if kit in KICKED:
            # An orchestra's bass drum is a soft, deep stroke that small loudspeakers do not carry: the kick goes with it.
            from .orchestra import KITS
            boom = KITS[kit]["boom"]
            struck = [Note(note.start, note.length, 36, note.loud) for note in voice.notes if note.pitch == boom]
            if struck:
                own = kit in OWN_BOOM or "boom" in KIT_PLUGS.get(kit, ("", {}))[1]          # the kit has a bass drum of its own
                out += lines(Voice(notes=struck, instrument="kick"), title + " kick", bpm, taste=taste * (_db(-6.0) if own else 1.0), room=room, seed=seed)
        return out
    if voice.instrument == "swell":
        return _swell(voice, title, bpm, taste, room)
    if voice.instrument not in SOUNDS:
        raise KeyError("Nothing is set down to play the written instrument %r (voice %s)" % (voice.instrument, title))
    sound = SOUNDS[voice.instrument]
    beat = 60.0 / bpm
    out = []
    for player in sound.players:
        low, high = _range(player.name)
        notes = []
        for note in voice.notes if not player.takes else ():
            long = note.length * beat >= sound.short
            held = bool(sound.held) and note.length * beat >= sound.held
            if (player.notes == "long" and (not long or held)) or (player.notes == "short" and long) or (player.notes == "held" and not held):
                continue
            if not (player.low <= note.pitch <= player.high and player.over <= note.loud < player.under):
                continue
            pitch = note.pitch + 12 * player.octave
            while pitch < low:
                pitch += 12
            while pitch > high:
                pitch -= 12
            if pitch < low:
                raise ValueError("%s cannot play the note %d that %s asks of it" % (player.name, note.pitch, title))
            notes.append(Note(note.start, note.length, pitch + (programs.PROGRAMS[player.name].key if player.name in programs.PROGRAMS else 0), note.loud))
        for written, struck, softer in player.takes:
            # A kit: each written note strikes the kit's drums that are set down for it.
            notes += [Note(note.start, note.length, struck, min(max(note.loud * _db(softer), 0.03), 1.0))
                      for note in voice.notes if written in (-1, note.pitch)]
        if not notes:
            continue
        name = template_of(player.name)
        synth = _synth(player.name)
        early, held = voice.shift, synth
        if player.name in RECORDED:
            read = patch(player.name)
            held = read.held and any(zone.loop for zone in read.zones)
            if held:
                early = max(early, read.attack / 2000.0)        # an instrument that speaks softly is played that much ahead
        elif player.name in programs.PROGRAMS:
            held, early = programs.PROGRAMS[player.name].held, max(early, programs.PROGRAMS[player.name].early)
        slurs = False
        if held and not synth and family(player.name) in SLUR:
            joined = _slurred(notes, beat)
            if joined is not None:
                notes, slurs = joined, True                     # a line of single notes: played under one bow, in one breath
        send, placed = _placed(player.name, room)
        own = AMPS.get(voice.instrument)                 # (one that goes through an amplifier of the studio's own, held together by it: muse.SQUEEZE)
        hand = own.hand if own else HANDS.get(voice.instrument, 0.0)
        follow = [(note.start, (note.loud / 0.75) ** hand) for note in sorted(notes, key=lambda each: each.start)] if hand else []
        if voice.instrument in muse.SQUEEZE:
            notes = [Note(note.start, note.length, note.pitch, muse.held_together(voice.instrument, note.loud)) for note in notes]
        effects = [turned(level(player.name)["before"])] + (synth_chain(player.name, bpm) if synth else chain(player.name, bpm)) + (own.effects(bpm) if own else []) + placed
        out.append(desk.Line("%s: %s" % (title, name), track_of(player.name, slurs), notes, volume=_db(level(player.name)["after"] + player.gain) * taste,
                             pan=voice.pan if player.seat is None else player.seat,
                             # (Not to Surge: each of its patches puts controller 1 on something of its own, a vibrato, the
                             # pitch, a filter. On 2026-11-17 a new House lead went 49 cents out of tune in the drops, where
                             # the line is played hardest; House's loudness is drawn as its volume instead, club.py.)
                             controls=_dynamics(notes, voice.swells, bpm) if held and not player.name.startswith("surge:") else [],
                             early=early, send=send, moves=_followed(follow),
                             effects=[each for each in effects if each]))
    return out


def _followed(strokes: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """(beat, gain) of a volume that goes where each note's strength is as the note begins, and stays there till the next."""
    out: list[tuple[float, float]] = []
    for at, gain in strokes:
        if out and abs(gain - out[-1][1]) < 0.02:
            continue
        out += [(max(at - 0.03, 0.0), out[-1][1] if out else gain), (at, gain)]
    return out


def main(argv: list[str] | None = None) -> int:
    """Sets the instruments up: writes each one for the sampler, plays each alone in REAPER,
    and keeps how loud it is and what its top needs (`levels`).

        uv run --no-sync python -m freerock.studio.sounds                  every instrument
        uv run --no-sync python -m freerock.studio.sounds --only horn      only those with "horn" in their name
    """
    import argparse
    from .orchestra import KITS
    parser = argparse.ArgumentParser(description="Write every instrument, and measure how loud and how bright each one is.")
    parser.add_argument("--only", default="", help="only the players whose name contains this")
    args = parser.parse_args(argv)
    names = [name for name in wanted() + ["kit " + kit for kit in KITS] if args.only in name]
    if not names:
        print("No instrument has %r in its name" % args.only)
        return 2
    reaper.configure()
    with reaper.Display() as display:
        had = levels(names, display=display)
    for name in names:
        each, tone = had[template_of(name)], voiced(name)
        told = "  top: %+.1f dB at 3.5 kHz, %+.1f dB from 7.5 kHz" % (tone["bands"][0][1], tone["high_shelf"][1]) if tone else ""
        print("%-48s before %+6.1f dB  after %+6.1f dB%s" % (template_of(name), each["before"], each["after"], told))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
