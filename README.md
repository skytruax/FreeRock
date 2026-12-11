<p align="center">
  <img src="docs/images/banner.png" alt="FreeRock: the five stems of a Warcraft track across its eight minutes, rising twice to a summit" width="100%">
</p>

<h1 align="center">FreeRock</h1>

<p align="center">
  <b>A soundtrack for World of Warcraft: Forever that plays your game.</b><br>
  Original music, written, performed and mixed by its own studio, then conducted live by what you do:<br>
  walk, ride, fight, hide, camp, die.
</p>

<p align="center">
  <img alt="World of Warcraft: Forever 1.60.1" src="https://img.shields.io/badge/WoW%20Forever-1.60.1-3b82c4">
  <img alt="Three styles: Warcraft, Knight Rock, House" src="https://img.shields.io/badge/styles-Warcraft%20%C2%B7%20Knight%20Rock%20%C2%B7%20House-d9a441">
  <img alt="Five stems, lossless" src="https://img.shields.io/badge/audio-5%20stems%2C%2024--bit%20FLAC-7c5cd6">
  <img alt="Played in REAPER" src="https://img.shields.io/badge/studio-REAPER%20%2B%20real%20instruments-e0533d">
  <img alt="Python 3.11 to 3.13" src="https://img.shields.io/badge/python-3.11%E2%80%933.13-3fa55b">
  <img alt="Tests: Python, headless Chrome, Lua" src="https://img.shields.io/badge/tests-1400%2B-3fa55b">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3fa55b"></a>
</p>

<p align="center">
  <a href="#listen">Listen</a> ·
  <a href="#the-catalog">The catalog</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#the-music">The music</a> ·
  <a href="#the-studio">The studio</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#staying-within-the-rules">The rules</a> ·
  <a href="#developing">Developing</a>
</p>

---

Game music has always had to guess. A zone gets a few tracks, a fight gets a sting, and the same
three minutes come round again whatever you are doing.

**FreeRock doesn't guess. It watches.** An addon reports what the game is doing five times a
second. A director turns that into a target: what kind of moment it is, how much is going on, and
what the music should sound like. A player in the browser takes the target and moves five
channels of a written track to meet it. Start walking and the drums come in. Stand still and the
music settles. Put a wolf in your sights and the bass leans in. A dungeon boss gets music of its
own, and afterwards the track you were in carries on where it left off. Wait out of doors long
enough and you are camping, which has its own tunes.

**It isn't loops or stock music either.** Every track is original: written as notes by
FreeRock's own studio, played on recorded instruments (a Muse Sounds orchestra, sampled drums
and guitars, Surge XT synths), mixed in REAPER through real plug-ins, measured octave by octave
against stems that were liked by ear, and kept lossless. The studio writes more every night.

<p align="center">
  <img src="docs/images/demo.gif" alt="Two minutes of play: standing, walking, a wolf in your sights, the fight, a mine, riding, nightfall, the inn. Each channel's level moves as it happens." width="900">
</p>

## Listen

A minute or less of each style, as the studio rendered it (the whole mix, every channel up):

| | | |
|---|---|---|
| **Warcraft** | [Twilight Song](docs/samples/twilight-song.mp3) | the build into its first arrival: harp, strings, horns and a wordless choir |
| **Knight Rock** | [Lightning Runner](docs/samples/lightning-runner.mp3) | a storm piece climbing into its moment: riff guitars, a twin lead, the Hammond and the kit |
| **House** | [The King's Road](docs/samples/the-kings-road.mp3) | the breakdown, the build and the drop |
| **Warcraft, camping** | [Watchfire Wait](docs/samples/watchfire-wait.mp3) | what plays while you wait out of doors: a classical guitar, English horn and flute over hushed strings |

In the game you never hear a track quite like this: the five channels move with what you do.

## What you get

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/story.png" alt="One track's nine sections and every channel's loudness through them">
      <b>Tracks that tell a story.</b> A Warcraft or Knight Rock track runs about eight minutes in
      nine sections: an opening, two themes, a build, an arrival, a valley, a climb, a summit and a
      close (House builds and drops in eight). The quiet stretches breathe, the big ones land, and
      the song never stops to loop.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/signals.png" alt="A chart of each channel's level in fourteen situations, from standing still to a dungeon boss">
      <b>Every channel follows the game.</b> Pads, tune, accompaniment, beat and low line are
      five separate recordings, and each has its own fader. A fight brings them all up, stealth
      drops to the bass line, and a cave closes the sound in.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/ear.png" alt="Each channel's octave profile against the stems that were liked">
      <b>Measured, not guessed.</b> The studio's "ear" measures each channel's balance across
      ten octaves and compares it with stems that were liked by ear. Bass that is too heavy, a
      lead with nothing under it, a kit that is too dull: each shows up as a number.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/strip.png" alt="The strip of black and white squares, with its first squares enlarged">
      <b>The whole game state in a strip of squares.</b> A strip a few pixels tall along the top
      of the screen, with a sync pattern and a checksum, readable through gamma, HDR, color
      filters and the dimming you see when you die. The addon uses only documented calls.
    </td>
  </tr>
</table>

## The catalog

<p align="center">
  <img src="docs/images/catalog.png" alt="The catalog page on a zone: Duskwood, the songs the game can play there, listed by moment, with a player along the bottom" width="100%">
</p>

Every song the studio has made is in one place, `http://<music machine>:8765/listen/catalog`: a
page to search as you type (titles, zones, moods, instruments, dates), to walk zone by zone, and
to play any song whole. A zone's page lists what the game can play there right now, by moment:
the road, the night, a storm, an inn, a cave, a fight. Styles, kinds of place, moments and days
have pages of their own, and so do the songs called Good and Bad and what waits to be recorded.

<p align="center">
  <img src="docs/images/catalog-song.png" alt="The catalog's home with one song opened: where the game plays it, its verdict, and its sheet read in a musician's words" width="100%">
</p>

A song opens to where it stands (in the player, coming in at the next build, resting and why),
the zones the game plays it in, what was said and heard of it, its sheet read in a musician's
words (mode, pace, meter, who plays it, how its tune moves, how big its summit is), its family's
other takes, its history, and a way straight into the game's player. Good and Bad work there as
they do on the player.

Behind it is a database (`var/catalog.sqlite3`) that `tools/catalog.py` reads from the studio's
own files, again every minute; nothing in it is kept by hand. The pictures above show the page's
own tiles. On your machine `tools/catalog_art.py` can fetch the game's zone icons and
loading-screen drawings for it from a public mirror of the game's interface art; they are Blizzard
Entertainment's, stay in `var/`, and are never part of this repository.

## Get started

FreeRock needs two machines you probably already have: a **Linux machine** that makes and plays
the music, and the **Windows PC** you play on. The music is not downloaded: your own studio makes
it, so the first run includes setting the studio up. After that, it is four commands and a game.

**1. Get FreeRock** on the Linux machine (you need [uv](https://docs.astral.sh/uv/)):

```
git clone https://github.com/skytruax/FreeRock.git
cd FreeRock/app
uv sync
```

**2. Set up the studio, once.** It plays real instruments, so it needs them: REAPER, MuseScore
Studio with its free Muse Sounds, a few free plug-ins and some sample libraries.
[tools/stems/README.md](tools/stems/README.md) lists every one, where to get it and its license.
Then let the studio meet its instruments. It plays each one alone in REAPER and measures it:

```
uv run --no-sync python -m freerock.studio.sounds
```

**3. Make your first music.** Pick a few tracks from the list, render them, and put them in a
bucket:

```
uv run --no-sync python -m freerock.studio.build --list             # every track the orchestra and the band can write
uv run --no-sync python ../tools/render_some.py --workers 3 pastoral-village-dance-1/1 haunted-requiem-1/1 highland-snowfall-1/1
uv run freerock pieces add warcraft --zone "Elwynn Forest"
```

Each track is several minutes of music and takes a few minutes to render. Leave a long list
rendering overnight and you wake up to hours of it. [docs/songwriting.md](docs/songwriting.md)
covers the rest: Knight Rock and House, and writing tracks of your own.

**4. Play.** Start the server on the Linux machine:

```
uv run freerock serve
```

Open `http://localhost:8765/player` to hear it right away. The page has a **pretend game** panel
(pick a zone, tick cave, fight, night or weather) that moves the music exactly as the game would.

Then, on the gaming PC:

1. Install uv once, in PowerShell:
   `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
2. Put the addon in the game and start reading the screen:
   `uv run http://<music machine>:8765/sensor.py --install-addon`
   It shows the AddOns folder it found and asks before copying anything.
3. Start the game and type `/rock test`. `http://<music machine>:8765/` shows what FreeRock sees,
   and `http://<music machine>:8765/player` plays it.

From then on, `http://<music machine>:8765/FreeRock.cmd` downloads a launcher that does it all in
one click: it opens the player in its own window, with sound allowed to start by itself, and
starts the sensor.

To hear one song for certain, name it in the player's address:
`http://<music machine>:8765/player?cue=knight/pastoral-free-company-1/5&at=climb`. When the music
begins, that track plays from there (`at` is `climb`, `summit`, a piece's place, or left out for
its opening), every part from that take, and on to its end; then the player chooses as it always
does. It works once for each time the page is opened.

**Good and Bad.** Beside the song's title on the player page are **Good** and **Bad**. One press is
a verdict on the whole song that is sounding, and **Undo** takes it back for ten seconds after. Bad
leaves the song at once, and it is not played again until the verdict is taken back. A phone lying
beside the controller does the same at `http://<music machine>:8765/now`, which shows the song
that is sounding and the last five verdicts. In the game, `/rock love` marks the song good and
`/rock ban` calls the whole song bad.

New songs are heard before they are played, on the page of songs to hear,
`http://<music machine>:8765/listen/hear.html` (`tools/hear_page.py` writes it): each song whole,
with its key, tempo, meter and length, and Good, Bad and Undo. Since 9 December 2026 a new song
comes into the player by itself once its recordings pass a check for plain faults; Bad takes it
out. Every song, in the player or not, is in [the catalog](#the-catalog).

## How it works

<p align="center">
  <img src="docs/images/flow.png" alt="The gaming PC (World of Warcraft, the sensor, the player page) and the music machine (the server, the buckets, the studio), with what passes between them" width="100%">
</p>

1. **The addon** (`FreeRock/`, Lua) reads the game every 0.2 s through Blizzard's documented
   API: where you are, whether you are moving, indoors, resting, mounted, on a flight path, in
   stealth, under water, dead, in combat, what you have targeted, how many foes are in view,
   boss encounters, the weather and whether it is day. Moments arrive as they happen: a level
   gained, a quest handed in, a boss beaten.
2. **The strip** (`Beacon.lua`, format in [protocol/beacon.md](protocol/beacon.md)) packs all of
   it into a few dozen bytes with a version and a checksum, and draws them as black and white
   squares on the next frame.
3. **The sensor** (`app/freerock/web/sensor.py`) copies the strip's pixels 20 times a second
   while the game is the window in front, and sends them on. It decodes nothing, so it has
   nothing to get wrong. It is a single file served by the server, so the gaming PC always
   runs the current version.
4. **The server** (`app/freerock/`, Python) decodes the strip. If frames stop coming, it holds
   the last good state. The **director** (`director.py`) turns the state into a target: a
   *place* (what kind of music), an *intensity* (how much is going on), levels for the bed,
   drums and bass, and a tone (filters, reverb, volume). The **mixing desk** (`forever.mix`)
   gives each of the five channels its level.
5. **The player** (`app/freerock/web/player/`, in the browser) plays a piece's five recordings
   together, scheduled ahead on the audio clock and locked to the sample, each at the level the
   game asks for, and moves them like a hand on a fader: up over about 4 s, down over about 6.

A fight is heard starting to come up about a quarter of a second after it begins, and is fully
up after about four. Everything from the game to the speakers is written down, knob by knob, in
[docs/signals-and-channels.md](docs/signals-and-channels.md).

## The music

### Three styles

| Style | What it is | Played by |
|---|---|---|
| **Warcraft** | An orchestral score in the old manner: strings and horns, choir, harp, war drums | Muse Sounds' strings, brass, woodwinds, choir, harp and percussion in MuseScore; war drums, timpani and hand percussion from recorded kits and sample libraries |
| **Knight Rock** | A riff-driven rock band. The riff carries the walking music, and the whole band comes in for the fights | Muse Sounds' electric guitars, bass and Hammond organ; a 1970s rock kit with a 26-inch bass drum |
| **Progressive House** | Builds, drops and long breakdowns, with the pads ducking under every kick | Surge XT's synths; Muse Sounds' piano, electric pianos, marimba, harp, flute, strings and brass; a TR-8 drum machine |

As of 2026-11-25 the buckets hold **1,418 songs**: 624 Warcraft, 474 Knight Rock and 320 House, about 173 hours.
More are made every day and night.

Every style has players of its own, so that two songs in a row are not one sound in two keys. Knight Rock has
**twenty bands** besides the house band: fuzzed and crunch guitars, two cellos through amplifiers, a church organ,
a saloon's upright piano, a torn Hammond, marimbas over felt mallets, two hollow-bodied guitars, saxophones over a
street band's tuba, an archtop and a baritone saxophone over an upright bass, a banjo and a fiddle over a
washtub bass, a line of trombones over a marching tuba. Warcraft has **thirteen companies** besides the full
orchestra: the winds, an iron brass, a monastery's choir and organ, a string quartet, a consort with a
harpsichord, bronze and bells, a caravan, a highland band, a carnival, a horde's drums, a crypt, a silk road's
erhu and koto, a mead hall. House has **thirty-four acts**, each with its own leads, stabs, bass and drum
machine. A band plays the same piece as the others, and is measured and judged, before it is given songs.

### A track is a story

Each track is cut at its sections into **pieces**, and each piece keeps its five channels as
separate recordings in step with each other:

| Channel | What it is | Warcraft | Knight Rock | House |
|---|---|---|---|---|
| texture | the bed: pads, drones, held chords | strings, organ, choir | Hammond, pads | Surge pads, the air |
| lead | the tune | the solo instruments | lead and clean guitar | lead synths, Muse keys and winds |
| rhythm | the accompaniment: figures, riffs, arpeggios | harp, plucked strings, ostinati | the riff guitars | plucks, stabs, keys |
| drums | the beat | war drums, timpani, percussion | the rock kit | the TR-8 kit |
| bass | the low line | cellos and basses, contrabassoon | electric bass | sub, growl, bass synths |

Pieces run straight into each other and the track tells its story. Light and heavy tracks take
turns, so a long stay in one place doesn't keep getting more intense. Takes of the same family
share a form and a key, and each is a song of its own: a take is played whole, every channel
from that take, as it was written and balanced.

### Where you are, and what is going on

A track says what it is for. There are **eleven kinds of place**: pastoral, highland, haunted,
desert, jungle, infernal, regal, mystic, marsh, coast and frozen. Every zone and named subzone belongs to one or two of
them, read from its profile (`app/freerock/kinds.py`, `atlas/`). There are also **kinds of
moment**, and the director picks one, first match wins:

| In the game | The music |
|---|---|
| a dungeon boss | **boss**: its own music, heavy. The track you were in waits for you |
| a battleground or arena | **battleground**: its own family, through every fight and every death |
| a cave or a building | **depths**, within a second of going in, and closed in: low-passed and echoing |
| an inn | **ember**: calm, and quieter |
| a town's streets | **town**: the town's own family |
| a rain storm that has set in | **storm**: the whole band, never muffled |
| a long ride, or fights close together | **full tilt**: the hard-rock part |
| still for 45 s out of doors | **camp**: waiting on a spawn, a rare or a friend, with tunes of its own |
| night, out of doors | **night**: darker, further off, the drums well back |
| anything else | **wander**: the walking music |

### What a place does to the sound

A place changes more than which track plays: it changes how the music sounds. The player has its
own tone controls after the five decks: two low-pass filters one after the other (24 dB an
octave), a high-pass, an echo (a stone room that rings for 1.6 s) and a volume. The director sets
them for every place, and they move over 0.4 s.

<p align="center">
  <img src="docs/images/cave.png" alt="A cave mouth with a lantern inside; beside it the summit of a real track, out in the open and in a cave, closed at 2.5 kHz" width="100%">
</p>

**A cave** closes the music in. The moment you step inside, the top of the sound closes at 2.5 kHz
and 40% of it goes into the stone room; within a second the cave's own music (the depths family)
takes its turn. Step out and the sound opens at once, and the cave's music lets go two seconds
later. A dungeon is not treated as a cave: it is indoors from end
to end, so it gets its own tension and its own pieces, not the muffle.

<p align="center">
  <img src="docs/images/water.png" alt="Under the surface, light falling through the water and bubbles rising; beside it the same summit under water, closed at 500 Hz" width="100%">
</p>

**Water** is about your head, not your feet. Swimming on the surface changes nothing. Go under and
everything above 500 Hz falls away: the bass, the drums' body and the low strings come through,
and the tune and the cymbals blur above you. It happens in 0.15 s instead of 0.4, so you are under
at once, and coming up for air opens the music again just as fast.

<p align="center">
  <img src="docs/images/places.png" alt="Twelve cards, one for each kind of place: out walking, night, a rain storm, snow, a sandstorm, a cave, under water, an inn, a flight path, camping, stealth and dead, each with what is heard and the track's sound there against the open air" width="100%">
</p>

Each card puts the same real track through the player's own filters, at the levels the player
would set there, using the director's numbers for that place. The faint line is the open air.

The place sets which track. **What you do** sets how much of it you hear. One number, the
intensity, climbs a ladder:

| You are | Intensity | The band |
|---|---|---|
| standing a while | 0.10 | every channel about 4 dB down |
| standing | 0.25 | every channel about 1.5 dB down |
| walking | 0.40, building over 20 s | the drums come up, then the bass |
| riding | 0.60, building over 25 s | drums and bass up at once; a long ride goes full tilt |
| a foe in your sights | 0.57; 0.68 for an elite or a rare | leaning in |
| in a fight | 0.80 and climbing; up to 0.96 with more foes; 0.92 for an elite or a rare | the whole band at full |
| a dungeon boss, a world boss | 1.0 | the boss's own music, at full |

Each written piece keeps a floor under its drums and bass, so going from calm to a fight is a
lift, not a switch being thrown. That was asked for after the first evening of play.

Moments get the whole band for a few seconds: a level gained, a boss beaten, an achievement, a
quest handed in. Fights close together keep the band up between them. Stealth drops everything
but the bass line and quiet drums. Under water the sound closes to 500 Hz. A death runs the music
down like a record stopping, and the ghost walks back to calm, far-off music. In a battleground
the music plays on through a death. Every few minutes
the music comes down to a short silence, as the game's own music does, and a fight brings it
straight back.

## The studio

The studio (`app/freerock/studio/`) makes the music, from the first note to the lossless file in
the bucket.

**1. Write.** The writers compose in Python, as notes with dynamics, articulations and a form.
Warcraft and Knight Rock are written by the composer (`studio/compose/`, run by `build.py`). It
writes the material first: a motif, two themes whose long notes sit on their chords, the line under
each, and a riff or a figure with a bass on the kick. Then it writes the form, and only then chooses
the players from the song's own instruments. `orchestra.py` plans the families, and its older writer
still writes on request (`FREEROCK_COMPOSER=take`). Since 9 December 2026 House has been written by its
own composer (`studio/compose/house/`, run by `club.py`) in the same order: its hook, the groove and the
chords under the hook, then the arc of the song, then the act's players. `house.py` plans the House
families, and its older writer is kept for comparison (`FREEROCK_HOUSE_COMPOSER=old`).

**2. Play.** Every part is performed by recorded instruments. The orchestra is MuseScore Studio
with Muse Sounds: 117 recorded instruments covering strings, brass, woodwinds, choir, harp,
keys, guitars and percussion. Sample libraries fill in what MuseScore does not play, through
sfizz inside REAPER: VCSL's mallets, bells and world percussion, Karoryfer's very large drums and
Naked Drums for a kick (VSCO-2 CE and TinySOL stand in where MuseScore is missing). The war drums
and the rock kits are the AVL drum kits. House's synths are Surge XT patches, each at
the octave it was measured to need, and its drums are a TR-8's own recordings.

**3. Mix.** `desk.py` builds a REAPER project for each track and renders every channel on its
own. Each source gets its own equaliser, and there is compression, a hall and a room from
Dragonfly Reverb, parallel compression on the drums, and a limiter at the end of every channel.
House's desk (`club.py`) also rides each synth voice's level in four-bar spans from its loudest
notes, puts a sine sub under the plucked and sawtooth basses on their own notes, and lets the
bass, the pads, the chords and the tune give way under every kick.

**4. Measure.** The studio has no ears, so it measures. `ear.py` takes each channel's balance in
ten octaves from 20 Hz to 20 kHz and sets it against the stems that were liked. House tracks are
also checked as they render: the moment has to be the loudest part, nothing may clip, the chords
and the tune have to be in tune and in the key, and the drums on time.

**5. Judge.** The listener's ear decides (below, "How the songs are judged"). Three judges that listen
can read a take, in every style, on this machine, as a floor for plain faults and a pointer to where
to listen first (`tools/judges.py`, in an environment of its own under `var/tools/judges`; no audio
leaves it):
[TuneJury](https://github.com/yonghyunk1m/TuneJury), which predicts how much a listener would prefer
a piece as music of its kind (each style is judged against its own brief, "instrumental 1970s hard
rock, a riff band...", "orchestral fantasy adventure game soundtrack...", "progressive house...");
[SongEval](https://github.com/ASLP-lab/SongEval)'s musicality, memorability, coherence and clarity of
structure, learned from professional listeners' ratings; and Meta's
[Audiobox Aesthetics](https://github.com/facebookresearch/audiobox-aesthetics) for enjoyment and
production quality. They hear each part of a song's story, so they can point at the weak part as
well as the weak take. None of them was trained on long instrumental game music, and none has been
checked against the listener's liking of any one song: a score never brings a song into the player,
keeps a revision or changes a rule of the writer. `--watch` reads each take as it is made.

**6. Keep.** A finished track is written as a 24-bit FLAC stem for each channel that plays, with
its sections, its kinds of place and moment, its key and its tempo (`track.json`). `freerock
pieces add` cuts new tracks into pieces and puts them in its style's bucket as 16-bit FLAC
(`tools/fresh_bucket.py` rebuilds a bucket from everything staged, takes made again included: beside the
one that plays, a song that did not change linked rather than made again, and put in its place in seconds). What
has been played, loved and banned is kept apart from the buckets, in `var/plays.sqlite3`, part by
part by where each sits in its track: a bucket built again takes it all back, so the player does not
take heard music for new (`freerock/playbook.py`). `tools/listen.py` makes a listening
page for every track: the whole mix to play, and a mixer with a fader for each channel.

**7. Overnight.** Rendering is heavy (REAPER, MuseScore and the sampler for every channel of
every section), so tracks are queued in lists and rendered in lanes, on the efficient processors only: under a
quarter of the whole machine by day, six processors by night.
A bucket is built again beside the one that plays and put in its place in seconds, with the game off.

## How the songs are judged

**The listener's ear decides** what comes into the player and what is changed. FreeRock has one
listener, and nothing it measures has been shown to tell a song they like from one they do not ("the
music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement, the
new arrangements feel random and unmusical", 4 December 2026).

**Only the listener's Good brings a song in.** Since that day ("new fixed songs, so fix them or
delete them") every song is staged and rests until the listener has heard it on the
page of songs to hear and called it good. Before every build, `tools/rest.py heard <style>` takes the
verdicts in: a resting song with a standing Good comes back and is let in (`admitted.txt`, with the
time of the Good), and a song in the player with a standing Bad rests under `[bad]`. A Good given
before the song was performed again brings nothing back: that song is heard again. Where the log of
verdicts cannot be read, nothing moves and the build stops, with the line that could not be read.

**Since 9 December the new composers' songs come in by default** ("im not gonna listen to them
all"): a song written by the composers that started over tune first comes into the player once its
recordings pass a check for plain faults (all its stems there, none at full scale, not silent), and
a Bad takes it out. The old writer's songs rest, and come back only reworked by the new rules, one
for every four new songs.

**Good and Bad teach the choice of new songs.** They are the only word the listener gives on most
songs ("thats the only time ill really give feedback"), so they are made to count ("it should
think musically, okay this song did some things right, what are they", "and over time learn from
me, by finding patterns"). `app/freerock/taste.py` reads every song from its sheet as a musician
would (mode, pace, meter, length, who plays it, how its tune moves, how big its summit is, whether
a solo sings, how many chords its theme turns through), finds what the songs called Good share
and what the Bad ones share, each pattern with the number of songs it rests on, and the studio
records first the songs on paper those patterns lean to; a third of every batch is still chosen
by lot, so that what has not been heard keeps being tried. No pattern lets a song in or keeps one
out. On the player a song called Good comes back on another evening, once it has rested twelve
hours, ahead of songs never heard that suit the place as well.

The server keeps the listener's word in two logs beside its others, one JSON object a line:

- `var/log/verdicts.jsonl`: every verdict, in the order given. `verdict` is `good`, `bad` or
  `clear` (which takes one back); `from` is `page`, `phone`, `listen` (the page of songs to hear) or
  `game`; with it the time (`at`), the song (`track`, `style`, `family`, `take`, `title`), the piece
  of it that was sounding (`piece` of `pieces`, counted from one, and its `story` word; null where
  the song was named) and what the game was doing (`zone`, `kinds`, `moment`; null and `[]` for a
  song not sounding in the player). What stands for a song is its last line, and none after a
  `clear`. The server reads it again when it starts.
- `var/log/hearings-YYYY-MM.jsonl`: a line each time a song stopped sounding on a player page:
  `track` and its parts, `title`, `began`, `ended`, the `seconds` it sounded, the piece it began at
  and the one it got to (`from_piece`, `piece` of `pieces`), `why` it stopped (it ended, a skip, a
  verdict, a silence, another style, the place or the moment changed, the page went away, the server
  stopped; null where that is not known), the take each channel came from (`cast`) and the page's
  address (`page`).

| Route | What it does |
|---|---|
| `POST /api/verdict` | `{"verdict": "good" \| "bad" \| "clear", "from": "page" \| "phone" \| "listen", "track": "<style>/<family>/<take>"}` is a verdict on the whole song; without `track` it is on the song that is sounding. A track may be any staged take, in the player or resting. It answers with the song and the verdict that now stands; with 409 and a sentence when no song is sounding, 404 for a take neither staged nor in the bucket that plays, 400 for a request it cannot read, 500 when the take's `track.json` cannot be read or the verdict cannot be written |
| `GET /api/verdicts` | The verdicts that stand: `{"good": [tracks], "bad": [tracks]}` |
| `GET /now` | The page for a phone |
| `GET /listen/catalog` | The catalog page: every song, searched, browsed and played |
| `GET /api/catalog` | Everything the catalog page lists (songs, zones, the verdicts' patterns, what waits to be recorded), gzipped; with `?since=N` and nothing changed since version N, `{"version": N, "unchanged": true}` |
| `GET /api/catalog/song?track=<style>/<family>/<take>` | One song whole: its traits, its sheet's history, its family's other takes |
| `GET /api/music` | The music's state; `song` is the song sounding (`track`, `title`, `style`, `piece`, `pieces`, `verdict`), and `verdicts` the last five given |

The studio cannot hear, so it measures, and three models that listen can read a take
(`tools/judges.py`; they run on this machine):

| Judge | What it scores | Scale |
|---|---|---|
| [TuneJury](https://github.com/yonghyunk1m/TuneJury) | how much a listener would prefer it, given a brief of what it is meant to be: "instrumental 1970s hard rock, a riff band...", "orchestral fantasy adventure game soundtrack...", "progressive house..." | about -1 to +1 |
| [SongEval](https://github.com/ASLP-lab/SongEval) | musicality, memorability, coherence, clarity of structure | 1 to 5 |
| [Audiobox Aesthetics](https://github.com/facebookresearch/audiobox-aesthetics) | enjoyment of the content (CE) and production quality (PQ) | 1 to 10 |

**A score is a floor and a pointer.** It may turn away what is plainly broken (silence, clipping, a
missing channel) and say where to listen first. It is never the reason a song comes into the player,
a revision of a song is kept or a rule of the writer changes. None of the three was made for long
instrumental game music, and none has been checked against the listener's liking of any one song.

That was the rule from the day the judges came in, 19 November ("voters and pointers, never
targets"), and it was not kept. From 26 November SongEval read alone, two minutes of a song of about
eight, and its number decided what came into the player (the gate, below), which revisions of a song
were kept and what was written next. The audit of 4 December ended that. The readings stay in
`var/passes/judged3.jsonl`, and `var/listen/judges.html` shows them beside the music.

**A song is played whole**, every channel from its own take, so what is read is what is heard. Until
4 December the player gave each channel of a song to any take of its family, and every take has
tunes of its own: no judge and no listening page had heard those mixtures.

## The gate

**Admission by the gate each night is stopped** (4 December 2026). Nothing comes into the player on a
score: a new song waits for the listener's word, as a band's song has since 26 November.

From 26 November ("most of the music we heard last night sucked, the new bands a lot of time just
sound random") every staged take the player did not have rested (`tools/rest.py new`), SongEval read
it (`tools/gate.py read`), and `tools/gate.py check` passed it when its mean and its memorability both
reached the lower quartile of "the liked library" in its style: Knight Rock 3.08 and 3.01, Warcraft
2.71 and 2.65, House 2.82 and 2.77. What passed came back each morning (`tools/rest.py back`), over
three hundred songs in all. The audit found what that stood on: the library is the takes a watch
happened to read between 19 and 23 November, not songs the listener had said they liked, and its
lower quartile passes three of its own four songs by construction.

What stands. A new take still rests (`tools/rest.py new`, run before every build). `gate.py read`
and `gate.py check` still read a song and hold it to that bar, as a pointer. A song that one of the
bands, companies or acts plays waits on the gate's page (`tools/gate_page.py`,
`var/listen/gate.html`), band by band with each band's record, until the listener says; the house's
own players' songs now wait for the same word. After every build `tools/standing.py` checks that
each bucket is whole and that nothing is in it that was not let in.

A song in the player is changed only beside itself, and only on the listener's word. `tools/revise.py`
(with a recipe or `--swap <voice> <instrument>`) keeps the take before every revision, and
`revise.py --back` puts them back one revision at a time. `tools/revisions.py` reads a revision beside
its take of before; a rise of a tenth in both scores used to keep it, and no score keeps one now.
`tools/next_takes.py` lists on paper the families a further song could be written in (a new Knight
Rock song in 4/4, a new Warcraft song in 4/4, 6/8 or 3/4, both in minor, dorian or phrygian), and
`tools/cycle.py` keeps the round's books. Neither puts a song in the player.

An old song is reworked by the composers' rules with `tools/rework.py`, a recipe for `revise.py`
(`--recipe ../tools/rework.py --later`): its tunes, or a House song's hook, are read from its own
sheet and put right by the composer's rule, and everything else is written anew around them; the take
before is kept, and `--back` puts it back. `tools/rework_next.py` says which old songs to rework first
(those in the player on the evening of 24 November, then the most heard), and `--check` reworks each
on paper.

## Commands

**In the game:**

| Command | What it does |
|---|---|
| `/rock` | Opens the settings |
| `/rock on`, `/rock off` | Turns FreeRock on or off. Off puts the game's own music back |
| `/rock skip`, `/rock love`, `/rock ban` | Play something else; mark the song that is playing good; call the whole song bad, which leaves it and keeps it out until the verdict is taken back |
| `/rock volume <0-100>` | How loud FreeRock plays |
| `/rock gamemusic on`, `off` | Leave the game's own music on as well, or off while FreeRock is on |
| `/rock strip top`, `bottom`, `size <1-8>`, `faint`, `bright`, `ink <10-100>`, `inset <left> [edge]` | Where the strip is, how big its squares are and how bright |
| `/rock test` | Sends a test pattern for ten seconds |
| `/rock status` | What the addon sees, the weather values the game reports, and any errors |

**The program and the studio** (from `app/`):

| Command | What it does |
|---|---|
| `freerock serve` | Runs FreeRock |
| `freerock pieces list [style]` | What a style's bucket holds: tracks, minutes, and how they divide by moment, place, light and heavy |
| `freerock pieces add [style]` | Puts every track the studio has staged into its style's bucket. Stop the server first |
| `freerock pieces drop <style> <source>` | Takes every piece whose source begins with `<source>` out of the bucket. Stop the server first |
| `freerock settings [name value]` | `rest_every_minutes` and `rest_seconds` (the silences), and `genre` (warcraft, knight or house) |
| `freerock sim <scenario>` | Plays a scripted session against a running server, drawing and reading the real strip |
| `freerock read <picture>` | Reads the strip out of a saved screenshot |
| `uv run --no-sync python -m freerock.studio.build` | Writes and plays the orchestra's and the band's tracks (`--list` shows what there would be, `--style knight` the band only) |
| `uv run --no-sync --with numba python -m freerock.studio.club <family/take> ...` | Writes and plays House tracks (`--list` shows the House plan) |
| `uv run --no-sync python ../tools/render_some.py <family/take> ...` | Writes and plays a chosen list of tracks, several at a time |
| `uv run --no-sync python ../tools/fresh_bucket.py <style> --beside` | Rebuilds a style's bucket from everything staged now, beside the one that plays, with the server running |
| `uv run --no-sync python ../tools/fresh_bucket.py <style> --swap` | Puts that bucket in its place, or with `--swap-back` the one before it back. Stop the server first: it takes seconds |
| `uv run --no-sync python ../tools/listen.py [style]` | A listening page and a mixer for every staged track, at `/listen/` |
| `uv run --no-sync python ../tools/catalog.py [sync \| watch \| find <words> \| serve]` | The catalog of every song: what it holds; the studio's files read into it (`sync`, and `watch` again every minute); the songs every word is found in; the page alone on a port of its own |
| `uv run --no-sync python ../tools/catalog_art.py` | Fetches the catalog page's pictures (the game's zone icons and loading-screen drawings) into `var/listen/catalog-art/` |
| `uv run --no-sync python ../tools/hear_page.py <tag> [<style>/<family>/<take> ...]` | The page of songs to hear, at `/listen/hear.html`: every take resting under the tag, and the ones named, each whole, with Good, Bad and Undo |
| `uv run --no-sync python ../tools/rest.py heard <style> [--dry]` | Takes the listener's verdicts in, before a build: a resting song called good comes back, a song in the player called bad rests |
| `uv run --no-sync python ../tools/soak.py [style]` | A pretend evening played through the running server and a hidden browser, to see what was chosen and whether it played cleanly |

## Staying within the rules

- The addon calls only functions Blizzard documents and reads only values the game never seals.
  Health, threat and the identity of units outside the group are sealed in combat. They are not
  read, not sent, and not worked out some other way.
- In the game it does two things: it draws the strip, and it switches the game's own music off
  (and back on at logout or `/rock off`).
- The program outside the game only looks at a patch of the screen, and only while the game is
  the window in front. It never reads the game's memory, never sends keys or clicks, and never
  changes game files.
- Blizzard's license has a broad clause against unauthorized software that "reads information
  generated by the Platform", and Blizzard has not said whether passive screen readers are fine.
  The strip was chosen knowing that.

## Developing

```
tools/suite.sh [a folder for its logs]                 # the whole Python suite, and the player in headless Chrome (muted)
cd app && uv run --no-sync --with numba pytest -q tests/test_gate.py    # one file of it
cd app && uv run python ../tools/tests/run.py          # the addon's Lua, against a stand-in for the game client
tools/sim/run.sh                                       # the addon beside Blizzard's real interface code (Docker)
```

`tools/suite.sh` runs the suite the way it is run before a merge, in three parts, in the environment
`uv sync` made: everything but the page and engine tests; the page and server tests, which keep real
time; and the player's engine in headless Chrome. It takes about twenty-five minutes and its last line
is `THE SUITE PASSES` or `THE SUITE DID NOT PASS (A x, B y, C z)`, with a status to match.
`FREEROCK_SUITE_CPUS=12-13` holds it to those processors, `FREEROCK_SUITE_PARTS=B` runs one part, and
on a machine that is rendering as well `FREEROCK_SUITE_FREEZE=1` freezes FreeRock's own readers while
the real-time tests run. `--with numba` is needed however the tests are run: without it House's 89
tests are skipped, and only a count says so.

The player is tested by rendering it offline in headless Chrome: a piece's five channels stay
aligned to the sample, a song plays whole and changes only where the rules say, a fight's rise
comes in on the next bar line, and the output never clips. The director is
tested against scripted sessions, and the strip by a round trip: the real `Beacon.lua` draws it,
the picture is distorted (gamma, contrast, tint, dimming, blur), and the real decoder has to read
it back.

```
FreeRock/          the addon (goes into _forever_\Interface\AddOns\)
protocol/          the strip's format and its test vectors
app/freerock/      the program: the game link (beacon, state, server, web/sensor.py), places
                   (atlas, kinds), what plays (director, conductor, forever, web/player), and
                   the commands (cli, musiccli)
app/freerock/studio/   the studio: writers (compose, orchestra, build, house), players (muse,
                   sounds, sfz, reaper, club), the desk, the ear
app/tests/         the Python tests
tools/             the listening pages, render tools, the Lua tests, the simulator, these pictures
docs/              how signals become music, the places, the plans
var/               everything made at run time: buckets, staged tracks, logs (not in git)
```

| Read more | |
|---|---|
| [docs/songwriting.md](docs/songwriting.md) | The songwriting handbook: the brief, how each style is written, played, mixed and checked, and how to make more |
| [docs/signals-and-channels.md](docs/signals-and-channels.md) | Every signal, rule and knob from the game to the five channels, and what is still to be argued over |
| [docs/places.md](docs/places.md) | Every kind of place and moment, and how many tracks each style has for it |
| [protocol/beacon.md](protocol/beacon.md) | The strip, square by square |
| [tools/stems/README.md](tools/stems/README.md) | Every instrument and plug-in the studio plays, where it came from, and its license |
| [CHANGELOG.md](CHANGELOG.md) | What the evenings in the game changed |

The pictures in this file are drawn from the real code and a real track by
`tools/readme_pictures.py`.

## Credits and licenses

FreeRock's code and documents are under the [MIT license](LICENSE). The music is not in the
repository, apart from the four short samples above: every studio writes and plays its own. It is
played on instruments that others recorded and gave away: MuseScore Studio and Muse Sounds (Muse
Group; music made with them is its maker's, and the sounds themselves are never shared here);
VSCO-2 CE, VCSL and Karoryfer's instruments (CC0), and the erhu, the lyre, the banjo and the jazz kit kept at
sfzinstruments (CC0); the Muldjord kit by Lars Muldjord for DrumGizmo (CC BY 4.0); the AVL drum kits by Glen
MacArthur (CC BY-SA 3.0); Naked Drums by Wilkinson Audio (CC BY 4.0); TinySOL by Cella, Ghisi, Lostanlen, Lévy,
Fineberg and Maresz at IRCAM (CC BY 4.0); the TR-8 recordings from MckAudio (CC0); Surge XT and the
wavetables that come with it (A.Liv's, Emu VSCO's, Layzer's, Philippe Favre's, Qonundrai's, TNMG's, Venus Theory's and
the Waldorf set); sfizz, Dragonfly Reverb, x42, Calf and the other free plug-ins in REAPER. Each one, and its
license, is listed in [tools/stems/README.md](tools/stems/README.md). The judges are fetched, not
shipped: TuneJury (Kim, Lee, Xia, Ma, Koo, Saito, Zhong, Mitsufuji and Donahue; CC BY-NC 4.0) with
LAION-CLAP and MERT, SongEval (ASLP at NPU; CC BY-NC-SA 4.0) with MuQ, and Audiobox Aesthetics (Meta;
CC BY 4.0). Their non-commercial licenses suit music kept for its owner's own playing.

The catalog page can show the game's own zone icons and loading-screen drawings. They are Blizzard
Entertainment's artwork, fetched on your machine from a public mirror of the game's interface art
([Gethe/wow-ui-textures](https://github.com/Gethe/wow-ui-textures)) and never part of this
repository; the pictures of the catalog in this document show the page without them.
