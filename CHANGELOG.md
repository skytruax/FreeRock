# Changelog

Newest first. Words in quotation marks are what was said while listening or playing, as typed or
dictated, where it drove the change.

## 2026-12-11: the catalog

- **"Lets create a catalog system that lets us search and play all our songs"**, "lets move to a db system", "design a
  /listen/catalog which is a nice user interface and player ... search by categories, date, and warcraft locations", "this way
  we can always see the whole catalog and show it off". What a song is and where it stands was spread over a dozen files (its
  sheet, its style's bucket, the resting list, the verdicts, the hearings, the lanes' lists, the listening files).
  `freerock.catalog` reads them all into one database, a row a take (2,679 on the day, 1,463 of them recorded: 173 hours),
  and reads again only what changed: under two seconds, every minute (`tools/catalog.py watch`).
- **The page**, `/listen/catalog`: a home with what is new, the songs called Good, songs close to the listener's taste and not
  heard yet; every zone of the atlas with what the game can play there now, by moment; lists by style, kind of place, moment
  and day; search as it is typed; one song opened to where it stands and why, the zones it plays in, its sheet in a musician's
  words, its family's other takes and its history; a player along the bottom on the whole-track file; Good and Bad. A test
  drives the real page in headless Chrome: it searches, walks a zone, plays a FLAC file and takes a verdict.
- **Its pictures.** The page shows the game's zone icons and Forever's loading-screen drawings where `tools/catalog_art.py` has
  fetched them (Blizzard Entertainment's artwork, from a public mirror of the game's interface art, kept in `var/` and never
  committed); without them it draws tiles in its own colors, one for each kind of place.

## 2026-12-10: Good and Bad teach the choice of new songs

- **"it should think musically, okay this song did some things right, what are they"**, "and over time learn from me, by
  finding patterns", "it should feed back into how songs in the future are created in some way". `freerock.taste` reads each
  song from its sheet in a musician's words (mode, pace, meter, length, who plays it, its tune's range, motion, notes and
  height, its summit, a solo, the swing of its levels, its theme's chords, its writer); takes what was said of it (Good, Bad,
  heard and let be, skipped early); and finds, for each word, how its songs were taken beside all the others, drawn toward
  nothing by how few they are, across the styles and within each. No pattern from fewer than two verdicts.
- **The first reading**, from 14 Good and 5 Bad: no Good yet in 3/4; haunted places one Good to three Bad; Knight Rock themes
  on four or five chords four Good; a choir in the bed four Good.
- **Writing toward it.** The studio writes half again as many songs on paper as it will record (`tools/taste.py --rank`) and
  records two thirds of each batch from those the patterns lean to most and a third by lot. `tools/taste.py --page` says the
  patterns back, and for each Good what it did that other Goods did too. No pattern lets a song into the player or keeps one
  out, and none changes a rule of the composers.

## 2026-12-10: the player says what it plays, and Good matters there

- **"make sure the good bad thing matters on the player thats the only time ill really give feedback."** Good had been shown
  and kept, and the player chose as if nothing had been said. A song called Good now comes back on another evening: once
  nothing of its family has begun for twelve hours it counts half a point ahead of a song never heard that suits the place as
  well, and within that rest it is reckoned as any song is. (A flat pull was tried first on paper: with every song of a place
  heard, the liked one would have come round again at once. The engine's test holds that no song begins twice running.)
- **"lets see what date each song was written on the player."** Each piece carries the day its sheet was first written and,
  for an old song reworked, the day of the rework; the page shows it under the title.
- **"it says some text that feels old."** The music line said "a song that never ends ... written pieces, strung together",
  from before songs were played whole. It says how many songs the style has, each played whole.

## 2026-12-10: the House composer keeps its own two rules

- **A sung hook's development reaches the hook's high point.** The composer's own rule ("never under the hook's high point,
  over it in most") was broken by nine takes of 672 read (Hammerfall II stood two steps under): the call, said over the chords
  of the development's bars, lay too low for anything that climbs from it under the rule to get there. Such a development is
  now made again to reach it: the call lifted to the hook's high point, or the landing lifted a third (a fourth, a step, a
  fifth); where neither keeps the rule, the take's next most catchy hook is taken (one take, Iced Fountain I).
- **The arc rises to one moment, read off the sheet.** A calm song's drops carry the same layers, so 21 of 132 takes of inns
  and camps read had a last drop no more than a fiftieth over their first, or under it, and one night had its busiest eight
  bars in its first drop; a hard storm's (Pressure Drop) were in the block of turned hats of a drop before its last. Where a
  take's arc would not hold, `club.write` writes it again, its hook as it was, with its last drop given what the drops before
  it lack: the hats open (the off-beat open hat a calm song's drops are not given), then both of the place's percussion figures
  through it, then the stabs over its arpeggio. Nothing is taken out of a drop before it; a take that none of the three can
  lift is an error, said with what fell short.
- Of the 672 dark takes read (every family planned before today, takes I and II; the forty new ones, I to V), the 32 that broke
  one of the two rules are the only sheets that change in any note: nine developments made again and 24 last drops lifted (7 by
  the hats, 16 with both percussion figures, 1 with the stabs as well; one take had both). Every other take is written note for
  note as before, and a sheet that was mended says so (`about["lift"]`, `about["mended"]`, its first draft's history). Songs
  already made keep their sheets. Over every family of the plan, light ones too, takes I to V (1,580), the same holds: the 61
  takes that broke a rule (7 busiest bars, 42 last drops, 15 developments) are the only sheets that change, and none breaks
  either rule now.

## 2026-12-10: forty dark House families where the evenings are spent

- **"thats not enough songs in a zone long enough its repetitive and thats how the game works"**: in the zones played in lately (the
  snow round Dalaran in the Alterac Mountains, Stormwind and its harbor, Redridge, Hillsbrad and Elwynn, Duskwood), a town, an inn, a
  cave, a night or a camp had one to three dark House families on the kicks of every House song said Good to (the four on the floor,
  an inn's half time), so their takes came round. Forty families more (`house.PLAN`, 316 in all), each written for two or three of
  those zones' kinds of place (frozen, highland, regal, pastoral, coast, haunted), so that one family serves several zones: eight
  towns, eight inns, seven caves, seven nights, four camps, two storms and four walks. They are what the songs said Good to are (Long
  Road Home IV, Stone and Sky IV, The Deep Road IV, Rain on the Roofs IV, Cellar Door II): at 110, over a loop of four chords in minor,
  dorian or phrygian, on the deep and dark palettes, every take played by an act given out for its moment; six calm ones are after
  hours, at 105 to 110, by the acts that are not sweet. None has the key and changes of another for the same moment and kind of place,
  nothing in them is played by an organ, and 29 of the 40 run six to seven minutes. No family that existed is changed, and no Knight
  Rock or Warcraft title moved (`build.HOUSE_TITLES` has the forty new titles).
- Dark House families on four or half time that suit each zone, before and after: Duskwood's towns 1 to 6, inns 2 to 6, caves 2 to
  6, nights 2 to 5; Redridge, Hillsbrad and Elwynn's towns 1 to 6, inns 1 to 6, caves 1 to 5, nights 1 to 5; Stormwind's towns 3 to
  10, inns 2 to 9, caves 2 to 8, nights 1 to 7; the harbor's towns 5 to 10, inns 3 to 8, nights 1 to 7; the Alterac Mountains' inns,
  caves and nights 2 or 3 to 5.
- The zone planner, in this morning's state (before its lists were queued): one round of every family that may have a new song left
  146 House songs missing of about 246 against its targets; with the new families, 41. Taken round after round to every family's
  fifth take, those zones' towns, inns, caves, nights, camps, storms and walks lack 38 songs with the plan as it was and none with
  these; what is left is fights, bosses and battlegrounds.
- All forty are written on paper through the composer, takes I to V: 200 sheets, no fault. None has been heard yet.

## 2026-12-09: old songs reworked

- **"just keep making 4 new songs for every old one you iterate, with the new composer rules"**: an old song can be reworked by the
  composers' rules (`studio/rework.py`, through `tools/revise.py --recipe ../tools/rework.py --later`). Its two tunes (a House song:
  its hook) are read from its own sheet as the old writer wrote them, its humanized timing and ornaments taken back out, then put
  right by the composer's rule, one note at a time, the rhythm never touched: strong and long notes onto the chord first, then quick
  notes that neither pass nor turn, then a note said three times running. Everything else (the riff or figures, the bass, the lines
  under the tunes, the drums, the arc and the players) is written anew around them by the composer of today. Its family, title and take
  stay; the take before is kept, and `--back` puts it back. Over 80 sampled old songs a rework moves a median 23% of a Knight Rock or
  Warcraft song's tune notes (10 to 12% of a House hook). None has been heard yet.
- `tools/rework_next.py` says which old songs to rework first: those in the player on the evening of 24 November, then the most heard,
  a family's second take after every family's first, in the dark modes and the meters new songs are written in; `--check` reworks each
  on paper.

## 2026-12-09: the composer's second edition

- **"real music, with stories, that rise and come to a moment"**: Knight Rock's and Warcraft's composer is in its second edition
  (`studio/compose/`, edition 2). The orchestra's fights and heavy walks have war drums: low under a plain theme, the whole ensemble
  when it returns, building up each rise to a roll through the breath, every drum on the bar at the arrival and the summit with a
  cymbal swell, the deep stroke and, in the heaviest, a gong; resting in the valley. Where they play, the orchestra's own low drums
  leave room and the timpani stay a third under the tune (timpani strokes at or over the tune at the moments: 88 of 3,432 before,
  none after, over 73 sampled takes).
- A band's guitar solo sings the tune, its strong-beat notes unchanged, with pentatonic and blue-note passing notes on the weak
  eighths, then develops it: a call an octave up, a repeated-note answer, the answer moved up, a run to the peak, and the peak held
  with vibrato. A second singer for the tune harmonizes it in thirds or sixths. Of 86 Knight Rock families, 81 now develop their
  solo (none before). Bends are written on held chord notes, and the peak's vibrato with them.
- A lead MuseScore plays bends: its recording carries the solo's bends and vibrato as a pitch envelope in the REAPER project, through
  élastique Pro (until now the house band's lead guitar, the sweet and fuzz leads and the fuzz viola, 30 of 30 sampled solos, played
  them straight; only the two leads the sampler plays were bent, on its pitch wheel). Rendered and read: the fuzz lead's bent peak
  stands 1.27 semitones under its note 50 ms after it is struck (1.26 written) and is on it 0.15 s after; its vibrato swings 5.5 times
  a second as written. Everything without bends is written byte for byte as before.
- A rise develops the motif as it climbs: in sequence with its answer, then its head twice a bar, then its head at double speed
  near the arrival. 150 of 221 sampled rises develop (5.5 statements of the motif a rise, 2.5 before); the rest are written as
  before.
- A heavy band's second theme has a riff of its own: other strokes on the beat, busier or sparer than the first, an octave up where
  the theme lies higher (the two themes' riffs differ in rhythm in 76 of 82 takes, 15 before).
- A borrowed name is one instrument through a take (in 56 of 111 sampled borrowed takes, one name had come out as two or more).
- Songs already made are unchanged: the composer writes first drafts only, and a sheet says which edition wrote it
  (`about["writer"]`).

## 2026-12-09: House starts over

- **"sounds better house still sucks"**: House is written afresh by a composer of its own (`studio/compose/house/`), as Knight Rock
  and Warcraft were on 4 December. The hook comes first (two bars, sung, a riff of the chord's notes, or a hard song's riff in its
  family's way, every note on a beat or longer than an eighth a note of its chord), said as an eight-bar phrase that comes round as
  the same notes (A A' A B, its development in the second half of the song); then the groove as one, the bass never striking with the
  kick and leading into each new root, and the pad, the stabs or an arpeggio under the hook; then one arc over the family's own
  sections to the last drop (a layer more every eight bars, a breakdown with no kick, every part turning at least every eight bars,
  the layers leaving in reverse at the close); then the act's own players, each line written in its reach. Measured on twenty dark
  families against the writer before it: the lead's strong notes on their chords in every part of the story (the old writer's drops
  41 to 100%), the bass struck with the kick never (the old writer's 44 strokes in a hundred kicks in the middle, up to 94), no part
  playing the same bar more than 15 bars running (the old writer's 38 in the middle, up to 60), and the busiest eight bars in the last
  drop in all twenty. None of it has been heard yet.
- Songs already made are unchanged: the composer writes first drafts only (`club.write`). A sheet says which writer wrote it
  (`about["writer"]`), and `FREEROCK_HOUSE_COMPOSER=old` writes with the writer before it, for a comparison.

## 2026-12-04: a song is played whole

- **"the music sounds really terrible, i think we need to do an overhaul on how we do taste and judgement, the new arrangements feel
  random and unmusical"**: the player had been giving each channel of a song to any take of its family, "the same story, told by another
  band each time". But every take has tunes of its own, with an accompaniment, a bass and drums written and balanced for them, and the
  takes of a family had come to differ in who sings; on the evening before, ten of the eleven Knight Rock songs heard had their five
  channels from two to five takes, mixtures nobody had heard or judged. A take is now played whole, every channel its own. `?lend=1` in
  the player page's address brings the lending back for a comparison by ear.
- **"fix everything"**, after the audit of the code that those words had asked for. What the README and `docs/plan.md` say of taste and
  judgement is true again: the listener's ear decides what comes into the player and what is changed, and a model's score is a floor
  for plain faults and a pointer. Since 26 November one model alone, reading two minutes of a song of eight, had decided what came in
  and which revisions were kept, against the rule the judges came in under ("voters and pointers, never targets"). Admission by the
  gate each night is stopped.
- `tools/revise.py` keeps the take before every revision, not only before the first, and `--back` puts back the take from before the
  last revision that stands, one revision each time it is said, and says which. A song revised twice had lost its kept revision when
  it was put back (Smoking Crown II, 1 December). The take it puts back from is kept as well: a song is changed only beside itself.
- **"just new music should be darker"** (2026-11-23), and no more songs in five or in seven (the audit of 2026-11-26):
  `tools/next_takes.py` holds that itself now, where only a scratch script had. A family a new song may not be written in is left out
  and counted: a new Knight Rock song is in 4/4, a new Warcraft song in 4/4, 6/8 or 3/4, both in minor, dorian or phrygian. And a song
  in 6/8 or 7/8 is said to be in that, not in 3/4.
- `tools/gate.py` no longer ends as if all were well when there was nothing to read or to check: a tag nothing rests under, and a
  label nothing was read under, are said on standard error and end with 2. The night's script had taken a wrong tag for a tag read
  through.
- `tools/suite.sh`: the whole suite's recipe, its three parts and one last line, is in the repository. It had been a script outside
  git, copied for each branch.
- **"new fixed songs, so fix them or delete them"**: every song made so far is out of the player, kept staged, until it is written again
  and the listener has said it is good. A style whose every song rests is now built with none and swapped in, and built again later:
  the swap had refused a bucket with no songs, and a style whose bucket was empty could not be built again.
- **"i think we need to do an overhaul on how we do taste and judgement"**: in three weeks nothing had recorded the listener liking or
  disliking any one song. `/rock love` and `/rock ban` need typing in a game played with a controller, love was read by nothing, and a
  ban marked one section of a song. Good and Bad are now one press for the whole song, beside the title on the player page and on a page
  for a phone at `/now`, with Undo for ten seconds; `/rock love` and `/rock ban` give good and bad for the whole song as well. A song
  called bad is left at once and not played while that stands. Every verdict is a line of `var/log/verdicts.jsonl`, read again when the
  server starts, and every song a player page sounded is a line of `var/log/hearings-YYYY-MM.jsonl`: when it began and ended, how far it
  got, the take of each channel and why it stopped.
- **"new fixed songs"**: a song comes into the player only on the listener's Good. New songs
  are heard on a page of their own, `/listen/hear.html` (`tools/hear_page.py`): each whole, the newest first, with its key, tempo, meter
  and length, and Good, Bad and Undo. Before each build `tools/rest.py heard <style>` brings back every resting song with a standing Good
  and rests every song in the player with a standing Bad. A Good given before the song was performed again brings nothing back, a log of
  verdicts that cannot be read stops it with the line, and no judge's reading is read.
- An opening has its own drums. Since 17 November it had fallen into the close's branch and had the theme's groove on every other bar
  of its first half: in the orchestra's walking openings, which have no drums written, in bands' openings on one guitar before the
  sticks count the band in, and a second time over the drummer's own opening. In 278 openings, 13,986 strokes, 1,428 of them written
  twice at one moment; now 6,734 and 29.
- A band's or a company's instrument takes a line over whole: moved by octaves as a line, phrase by phrase where it does not fit, and
  broken only where a phrase is wider than the instrument. Each note outside the range had gone an octave by itself, so a tune written
  B-flat, C, D was played B-flat, C and the D an octave down. Companies' takes with the fault 101 of 221, now 8; bands' 23 of 250, now 11.
  A bass line stays as low as its new instrument lets it, the notes it cannot reach taken an octave up one by one, as a bass player does.
- A heavy band's bass break in 3/4 plays its riff's first three beats as written, not a four-beat riff stretched over the bar.
- **"the new arrangements feel random and unmusical"**: what the lead sings is now on its chords, in new sheets (songs already made keep
  theirs). A band's lead guitar bends only the notes that lie between its chords' notes, after the line is written, and whoever doubles it
  plays the notes it plays: they had been a semitone apart on three notes in ten at the arrivals and summits, and the twin a third over it
  less than half the time. The bars of the tune quoted in the openings, builds, climbs and closes sit on their chords and end on them
  (a fragment had ended off its chord six times in ten); the rise's run lands a step under the tune's first note, not a seventh over it;
  and the close comes home on the theme's own cadence to the key note, where half the songs ended a step off it.
- The tunes keep the classical rule. A bar's last note had been forced beside the next bar's first whatever the chord, so a fifth
  of a tune's long notes, held up to two and a half seconds in the slow songs, were off their chord. Now a note longer than a beat and
  every note on a strong beat is a chord note, and a note off the chord on a weak beat passes or turns by step the way the motif goes.
  The motif keeps its shape where its rhythm comes back (the third bar keeps the first's in 70% of first themes, 45% before), a second
  theme's notes fall on the beat, and the notes a variation adds fall on the metre's pulses in 3/4 and 6/8 as they do in 4/4.
- House's hook is sung over the chords it was written for. A theme laid the tune's phrases one every four bars while the chord loop went
  round under them, so 63% of its lead bars sounded over another chord: each phrase is now made for the bars it lands on. A theme's lead
  is on its chord 90% of the time (strong notes 97%), where it was 53%; an opening's and a close's 89%. The calm acts no longer get the hard
  bus's lead and chord lift, and `house.measure` checks the lead against its chords in every part, not only the key of the last drop.
- The players MuseScore is given a score are no longer told to play every quick note short: a note has a dot where the writer left a
  silence after it, and quick notes that run on are slurred, as a player bows or breathes them (in six takes a tune's dotted notes went
  from 37% to 5% and its slurred ones from 50% to 88%; a guitar solo had no slur at all). The humanising no longer moves the strength of
  their notes, which MuseScore hears only as one of seven dynamics: one note in five had come under another dynamic than written, and none
  of 74 written accents was left; in new sheets none now, and all 74.
- **"new fixed songs, so fix them or delete them"**: new Knight Rock and Warcraft songs are written by a new composer
  (`app/freerock/studio/compose/`), which writes the material first, then the form, then the players. The material is a motif and two
  themes, each an eight-unit period whose long notes and strong-beat notes are on their chords, with passing notes and neighbors between
  (over 346 themes, 61% of the moves are steps); a line under each tune that moves where it holds; a band's riff or the character's
  figure; and a bass on the kick. The form says each theme whole, plainly and then enriched, rises in rising sequence with a breath
  before the arrival, sings the valley over a low drone of the key note and its fifth (never on a reed), gives everyone at the summit
  one of five roles, and comes home to the key note at the close, then stops. The players are chosen for those tunes from the
  character's, the band's or the company's own instruments, and nothing is moved after it is written. It writes in 4/4, 3/4 and 6/8
  only. The old writer, with the day's mends above, stays beside it for comparison (`FREEROCK_COMPOSER=take`), and a sheet says which
  writer wrote it. No song has been made with the composer yet; the songs already made keep their sheets.

## 2026-12-03: the fiddle takes its turn

- **"make better music, figure out how"**: set against the judges' readings of 739 songs, the house's own songs were sound, and what
  the judges cannot hear was plain: 99 of the house's 189 judged Knight Rock songs shared one lead section, the lead guitar's tune with
  its twin, its solo and the organ ("all the knight rock songs sound like the same song"). Four held guitar-led songs given to a fiddle
  read no worse and one clearly better (+0.17), so every other take of a guitar-led family now has its tune on the fiddle as it is first
  written, the guitar keeping the riff and the solo: a family's takes, the songs most alike, alternate their singer.

## 2026-12-02: a band's song only on the listener's word

- **"some of the new knight rock bands sound like real shit do some more checks and balances"**: eighteen Knight Rock band songs had come
  into the player on 24 November, before there was a gate, and never on the listener's word; fifteen of them had never passed the judges
  (five under the bar, ten never read). They rest (`tools/rest.py these --tag bands-1202`), and `tools/standing.py`, run after every build,
  now says a bucket is not clean when a song that a band, a company or an act plays is in it without being let in, whenever it was written.
  The ten band songs let in on 26 November stay.
- Each band's record, over every take it has staged: the house's own Knight Rock players pass 81 in 100; garage, chop, baroque, cellos
  and jug 80 to 100; tweed 67 and saloon 60; twang 44, cathedral and lounge 33, shanty 25, hammond 20, grit 14, doom 12, and stoner, bones,
  brawl, skald and drumline none so far.
- **The rhythm's ringing bells, measured and kept.** Crowded summits in Warcraft's walking songs went with held songs, and so did the
  rhythm section's bells at them (27 in 100 passed against 84). Six held songs had their bells taken out and all six rose, +0.14 on
  SongEval's mean on average, two of them over the bar; but inside the characters that use the bells, the takes with them pass as often
  as those with another instrument on the figure. What reads low is those heavy characters, so the writer keeps the bells.

## 2026-12-01: a slow trombone tune on the violins, and no new song over an old one

- A slow Warcraft tune that the trombone carries with nothing over G4 is written on the violins, as the horns' is: three such songs
  given to the violins all rose (+0.30, +0.21 and +0.15 on SongEval's mean), all over the bar.
- A take with recordings and no sheet (every take made before 18 November) counts as there: the night's lane had performed a new first
  draft over one such song in the player. `build.stage` refuses to, and `tools/next_takes.py` never offers one.
- `tools/next_takes.py --paper` reads a lane's list as it is written.

## 2026-11-29: the violins on a slow horn tune, and the loop's tools in the repository

- A slow Warcraft song whose tune the horns carry, with no voice over G4, has it on the violins as it is first written
  (`orchestra.lift_low_tune`). Over every song read, such slow songs had passed 13 of 27 against 129 of 179; five given to the
  violins all rose, +0.19 to +0.41 on SongEval's mean.
- Tried the same day and turned down: a slow cello tune on the violins (+0.01 to +0.10), slow-bowed violins' tunes given to the violins
  (+0.04 on average), a slow song's busy bass thinned (+0.01), a tune's repeats played plainly (no change).
- `tools/revise.py` (a revision staged beside the take of before, `--swap <voice> <instrument>`, `--back`), `tools/revisions.py` (a
  revision held to its take of before, kept only when both scores rise a tenth), `tools/next_takes.py` (the night's further takes, on
  paper first) and `tools/standing.py` (every bucket whole and clean after a build), each with tests.
- A reading is dated by when its recordings were read, so a take put back is never stood for by a reading of the one before it.

## 2026-11-28: who sings the tune

- The first theme is sung by a lead that sings over the band (G4 or higher), the low lead doubling it in its own register: six held
  songs whose tune a trombone, horns or a cello had carried low were given so, and all six rose, +0.22 on SongEval's mean on average.
- In Knight Rock the mandolin does not sing a theme where another can (its tunes had passed 1 of 8, the fiddle's 18 of 20), and a slow
  song's whistle gives its tune to the fiddle (seven of seven rose, +0.15 to +0.40).
- `tools/study.py` hears a tune come back by its shape, at any pitch and on any voice.

## 2026-11-26 and 27: the gate

- **"most of the music we heard last night sucked, the new bands a lot of time just sound random, it got worse not better"**: an audit
  found four causes. Themes were told another way each time they came back; a third of the new songs were in 5/4 and 7/8; every night's
  new songs went into the player unjudged; and liked songs had been revised in place.
- **Nothing new is in the player until it has been held to the liked library** (`tools/gate.py`). Every take the player does not have
  rests (`tools/rest.py`); SongEval reads it whole, and it comes back only when its mean and its memorability both reach the lower
  quartile of the liked songs' own readings in its style. A song by a band, a company or an act that passes waits on the gate's page
  (`tools/gate_page.py`, band by band, each with its record) for the listener's word.
- A theme comes back as it was first told, and Knight Rock written again goes to four: of the 34 rewrites, those moved to 4/4 passed
  18 of 28, those written again in their own metre 1 of 6.
- On the same notes, sixteen of twenty bands and all thirteen companies read level with the house players or over them: what read low
  was what had been written for them.
- A company's tenor line had been written into the bass channel; the chair the bass line is written for now decides where the low end sits.

## 2026-11-26: the fourteenth round, and a drummer who turns every eight bars

- **The fourteenth round's twenty characters**: Knight Rock's ten by bands that had five dark songs or fewer, each a moment or a walk it had none for, in a metre it had not, led by what no dark band
  song had been led by (a recorder, a flute, a shenai, an ocarina, a steel guitar, a soprano saxophone, a violin, a growling saxophone, a bagpipe, a shakuhachi); Warcraft's ten by companies that had four dark songs,
  each a place it had none for, sung by a player of its own that had not led for it (a full choir in a storm, a pan flute on a bog road, an ocarina at a sin-eater's supper, a trumpet on a conqueror's avenue).
- Those eight new leaders may take the solo at a summit they lead: six of the ten first takes had none.
- **The fourteenth round's ten House songs**: a town, a storm in three squalls, a cave, four walks, a camp, an inn and a night, where its music comes round most a song.
- House's drums turn every eight bars: the kick rests from the half of each eight's last bar, with two strokes of the backbeat into the next where the fill left room. In thirteen of forty first takes a theme's drums
  had been the same for sixteen bars by the meter, in one for thirty; three played again read eight at the most, and the judges that listen were level to a shade up.
- A House bass has its own tone at the desk: the square's middle eight lighter (it stood 7 to 9 dB over the liked stems in four songs of four), the grinder's shelf deeper (8.5 over at 1.8 kHz in five), the crust's
  middle seven lighter, the pumphouse's soft round bass given a middle (13 under at 453 Hz in three songs); each found on a song played again through the desk.
- The stroke meter gives the heap most of a pitch's strokes are in, not the median between two heaps (a lead in tune was reported 122 cents flat).
- A band's string bass is heard as well as felt: the desk measures the bass that was played and, where it stands more than 4 dB under the liked stems about 450 and 900 Hz, gives it a bell at the mixdown, eight at
  the most. Eleven of nineteen staged songs with the round bass stood 5 to 18 under there, and neither their weight nor how low their lines lie said which.
- An opening is brought up by fifteen at the most, where it was twelve: eight old songs whose revised sheets were performed opened at -33.5 to -34.9, written 51 LUFS down under first themes of -25 to -30.
- A light band's summit turns by taking away: its strummers comp under the solo as a riff band's do, and the band lets one chord ring at the end of each eight. A camp's song had strummed the same twenty notes a
  bar for all 24 bars of its summit; played again, the meter no longer hears it so and the judges are level to a shade up, where two earlier ways (harder after the solo, stop-time) had been judged down.

## 2026-11-25: three bands more

- **"make sure were using unique bands on all genres"**, **"keep up the multiple band concept but make sure to test each bands musicality"**: the noir (an archtop, an upright, a baritone saxophone and a jazz drummer), the jug (a
  banjo, a fiddle, a plucked double bass and a kit through a worn microphone) and the drumline (a trombone and horns over a tuba and a kit whose every drum is a snare), heard by the same two songs as every band before them,
  each held where it fell away. Nine characters have them: two towns, a night, a camp, a fight, a battleground and three walks.
- What comes between a song's first theme and its first arrival is heard (`build.opened`): four minutes of a slow burn had stood at -37 to -31 under a summit of -19. `tools/open_up.py` gives the same ride to songs already staged.
- **"house is a little better keep iterating"**: a riff cut up stroke by stroke among three synths, who hammers, who turns and who answers changing every eight bars (`club.cut_up`); five leads of another kind (a talker, a chip, a
  scream, a fold, a reese) and their acts (chopshop, arcade, kennel, quarry, tunnel); thirteen families more: two towns, two caves, a storm and five walks by them, and a camp, a night and an inn by the mortuary and the switchyard.
- A valley that had gone under hearing is brought half way back (`build.LOW_UNDER`).
- An orchestra's tune is brought up to its accompaniment in every part it sings in (`build.ORCHESTRA_OVER`): in four songs of ten a theme's tune stood 2 to 14 dB under it. `tools/lift_tunes.py` gives songs staged before the same.
- The page of what is new says who plays each song, in what key, metre and shape.
- A band's riff gives way where its tune, lifted as far as it goes, stands under it still (`build.riff_gives`); a dub chord on its fifth has its own third.
- Every family that has no take yet, some seven hundred, tells its themes another way each time they come back (`build.TOLD_ONCE` names those that had one).
- The garage band's bass and the three bands' tubas, 10 to 14 dB over the liked stems' bass in their middle, are basses again; the drumline's marching tuba, 15 over in three songs of three, is played softer and shut, and the
  other two and the garage's growl are let down further.
- **"house is a little better keep iterating"**, **"find more instruments!"**: six ways of making a hard riff besides hammering one note (`house.HOOKS_OF`: a machine's line, a glide, a call and its answer, a power riff, a
  toll, an odd cell); fifteen leads, three stabs, three basses and a pad out of the seven hundred wavetables that came with the synthesiser and had never been played (`patches.table`), chosen by how hard they sound and by how
  much of what they sound is in the key; twelve acts led by them, two of them calm; two kinds of drum set and two kick patterns; **the tenth round's seventeen House songs** by those acts.
- A House story has five shapes, not one (`house.FORMS_OF`: three waves, one long arc, a drop after four bars, no builds at all), and hard songs six more chord loops; **the eleventh round's fifteen House songs**, twelve of them
  in those shapes.
- A calm House act's fretless and double bass are left open at the desk: they had been shut as a synthesiser's bass is.
- **The eleventh round's twenty characters**: ten for the Knight Rock bands and ten for the Warcraft companies that had the fewest, two of them the dark nights Warcraft owed.
- **The twelfth round's twenty characters**: Knight Rock's ten on the drum patterns, the figures and the leads its dark songs had least (a bass clarinet, a steel guitar, a storm in three), Warcraft's ten where its dark music
  was thinnest (two caves, two storms, a night).
- **House's leads are cast by a judge**: forty-two leads on six songs' drops, each song on its own scale. The six acts whose drops were led by the leads at the foot of every song have one from the upper half
  (the jaw, the metal, the pulse, the stack, the growl, the fifths). **The twelfth round's fifteen House songs** are cast from it, each hard one with a riff and a shape of its own.
- A band's tuba is shut at 900 Hz and the garage's growly bass has a tone of its own, both found on the recordings against the liked stems before anything was rendered; the acid bass has a sine under it; a lead's
  strokes are measured for tuning only where they sound alone in their channel.
- **The ninth round's twenty characters**: Knight Rock's ten by the bands that sound furthest from the house's (two inns, two storms, two caves, a town, a camp, two walks), Warcraft's ten by its companies (four towns, two inns,
  two camps, a storm, a walk).
- The marching tuba has a tone of its own: held at half strength it is darker before the desk, and the stomping tuba's shutting left the first song made on it a thump (4 dB under the liked stems at 226 and 453 Hz,
  13.6 at 894, 23.5 at 1768). Performed again through the desk with a gentler tone it stands within 4 from 57 to 894 Hz; the tone is that one, two decibels opener. The war tuba, 7 and 22 under at the same two
  places in the brawl's first song on it, has its own the same way. A tone is found on an instrument as it is played now, through the desk.
- `tools/study.py` reads a take's staged music sheet, not the writer's first draft: a song retold the night before was still read at its first draft's count and marked for the revision it had had.
- A soft song's opening and first theme are heard as well: fifteen of the day's first takes opened at -33 to -36 LUFS, thirteen under a summit that was itself at -22 (`build.OPEN_FLOOR`, `FIRST_FLOOR`). So is its valley, which had stood at -37 in two of the evening's songs (`build.LOW_FLOOR`).
- A company's bass is doubled only by a player who can reach its line: in seven songs a lyre, a xylophone or a kalimba had played it two and three octaves up, inside the bass's channel.
- **The thirteenth round's twenty characters**: Knight Rock's ten by the bands that had four dark songs, where its music comes round most (two inns, two towns, a storm, a camp, a cave) and where it has least (the night,
  the mystic and the haunted walks), led by what its dark songs had barely used (an accordion, a bass clarinet, a mandolin, an oboe, a bassoon); Warcraft's ten by the companies that had three, each sung by
  a player of its own that had not led for it (a shakuhachi in a desert night, a bagpipe in a white squall, an erhu in a teahouse, handbells in a monsoon, a choir humming at a pilgrims' fire).
- **The thirteenth round's ten House songs**: nine hard walks where they were fewest and a night, by the acts whose leads the contest ranked in its upper half, each with a riff and a shape of its own.
- A company's brass in the bass (a trombone, a tuba) has a deeper tone than its reeds: the horde's stood 10 to 11 dB over the liked stems from 894 Hz to 3.5 kHz, and 6 over with it, through the desk.
- A calm House song's rise stands under the moment it leads to: where it came out over it (the mortuary's night, its bass and stabs 3 dB hotter in the build than in the drop), the desk holds it by what it is over.
- A company's reeds in the bass have a deeper tone: where the bass line itself is a bassoon's it stood 8 dB over the liked stems at 453 and 894 Hz, and stands 5 and 3 over with it, through the desk.

## 2026-11-24, night: a tune that is told another way each time, and calm House that is not sweet

- **"all the knight rock songs sound like the same song"**: of 430 Knight Rock songs the middle one has 46% of its tune's bars heard before, and two of the first four slow burns 62 and 76: a song's form said its
  theme again and again in the same two statements. `Character.grows` (`orchestra.retold`) tells it another way each time it comes back, and the summit as it was first heard; 10 to 28 points fewer, on
  the same songs. Families that have no take yet only.
- **The seventh round's twenty-six characters**: Knight Rock's thirteen (three towns, two storms, two inns, a camp, a cave and four walks) for the bands that had a song or two (the garage, the skald, the brawl,
  the saloon, the cathedral, the baroque, the bones, the grit), in 3/4, 5/4, 6/8 and 7/8; Warcraft's thirteen (three towns, two storms, a camp, an inn and six walks), each a company's of its own.
- **"house is a little better keep iterating"**: the soft acts had measured as sweet as the sweetest old songs. Four calm acts that are not (cellar, gallows, switchyard, mortuary) on seven sounds of the
  studio's own (a smoking reed, a foghorn, a bow near the bridge, a worn tape, driven tines, wind across a pipe, a tube's bass); thirteen more hard and after-hours families; two more shapes of drop and
  eight more riff cells for them, and two more loops of one chord and its shadow.
- A House lead is read stroke by stroke (`club.strokes_off`): three songs' saxophone had sounded 90 to 185 cents flat on its short notes while the channel as a whole read as in tune. The found jazz bass is
  tuned group by group (`programs.Program.groups`): its low E had stood 19 cents sharp and its G sharp to C sharp 10 to 30 flat.
- Three kits (a jazz kit, the same through a worn microphone, and one whose every drum is a snare), for bands to come. The round bass of seven bands is heard in its middle. The bowed synthesiser's lead has its own note over its overtones, and the monolith's stabs are its own.
- Openings, and first themes, that were under hearing are brought up (`build.opened`, `tools/open_up.py` for songs already staged).

## 2026-11-23, night: twenty dark characters for where songs come round most, and a riff that is a line

- **"we want to not hear the same music much ... make more options in all genres, make them gritty and darker"**, **"make sure to switch up the
  instruments from song to song so theres variety"**: the third round's twenty characters (seventy families, none made before changed), in the
  towns, inns, camps and storms where the same songs come round most. Knight Rock's are led by the clarinet, the english horn, the church
  organ, the viola, the bass clarinet, the trombone, the cello, the bass flute and the horns (250 of its 383 songs are led by a lead
  guitar), over four new drum patterns; Warcraft's by the low winds and brass.
- **"all the knight rock songs sound like the same song"**, **"too much of the same instrument sounds"**: the same two distorted guitars were on two songs of
  three, one bass recording on all but a few, one kit on four in five. Fourteen bands beside the house's (doom, stoner, tweed, chop, shanty, twang, lounge; the fifth round's cellos, cathedral and saloon; the sixth's hammond, grit, baroque and bones):
  Muse's clean guitars and its bass through an amplifier of the studio's own (`studio/jsfx/amp`, five valves, an octave under, tremolo, spring), the
  Big Rusty Drums with sticks, brushes and mallets, four saxophones, electric pianos and an upright. Every new band character has one
  (`Character.sounds`); from take 7 on a song of any other is played by another band than the house's. What is made stays as it is.
- **The fourth round's ten** Knight Rock characters (forty families): three nights, three caves and the walks of the coast, the desert, the mystic lands
  and the marsh, each in a band of its own, led by a baritone saxophone, the cello, the horns, the bassoon, the english horn, the trombone, the
  mandolin, the viola, the bass flute and the clarinet.
- **Songs of other shapes** (`orchestra.FORMS`): every Knight Rock song told one story in nine parts, 455 to 492 s long, as loud in each part as in every other.
  Four more: verse and chorus, the riff song (loud from its first bar, the lead calling and the riff answering), the jam (a head, solos, the head) and the slow
  burn; 300 to 460 s.
- **Other metres**: 95 of 100 were in four. The riff that is a line moves in 3/4, 6/8, 5/4 and 7/8 too.
- **The fifth round's ten** Knight Rock characters (forty families) have them: a waltz on amplified cellos, a jig, a seven, a five on a church organ, a stranger's
  trumpet over tremolo guitars, a hearse's shuffle on a saloon piano, two slow burns, and for the fights (two battles and two bosses before) a gallop and a five.
- **The bands' amplified instruments are held together** (`muse.SQUEEZE`) and a soft lead is lifted further (`TUNE_MOST_BANDS`, `tools/lift_tunes.py`): in the first songs of
  the new bands a valley's tune read -48 LUFS and an opening riff -40, where the house's recorded distortion never falls. The tune is measured against the bass too,
  and a church organ plays a band's songs on its full stops.
- **"house still needs to work on that main synth lead sound", "and also should use differrent bands"** (2026-11-24): ten leads of House's own (`patches.DESIGNS`; the saw and the supersaw, which
  led 135 of 196 songs, measured as one sound), played with accents, opening over the drop, held in three bands (`jsfx/lift`); and eleven acts (`club.ACTS`), each its lead, chords,
  bass, pad and drum machine, some of them not synths at all. The songs there are stay note for note.
- **"make sure were using unique bands on all genres"** (2026-11-24): Warcraft's eleven companies (`orchestra.COMPANIES`) and a fourth family for each of its 189 characters, a company's; House's acts
  with no sound of Knight Rock's bands; House's ten new songs of round two, each in an act. **"make sure were making new music every night not just iterating"**: new songs stand first in the night's lane.
- **House heard as sweet still** (2026-11-24): the House in the player counted (of 193 songs 76 in major, lydian or mixolydian, 102 light, maracas in 103, glass plucks in 74, all at 110), and twelve hard
  families written against it: 118 to 132 beats a minute, one chord and its shadow, a riff hammered on one note, stabs with no third, nothing that rings or rattles sweetly, drums and bass driven, the drop
  brought over the theme; five stabs and basses and three leads of their own. `var/studio/<style>/resting.txt` (`pieces.resting`) keeps songs staged and out of the player for a while.
- **"house is a little better keep iterating"** (2026-11-24): eleven more hard and after-hours families (bosses, battles, a battleground, storms, caves, a town, a camp, an inn, a night); the hard songs arranged
  (`house.HARD_SCENES`: four ways their layers come and go, rises that keep the riff back, no chord roll, no thirds, a form of its own for each); a riff hammered even, its strokes off the beat no longer 4 to 7 dB
  under the beat's; one synth for a riff (three quarters of it had been played by a second one, 10 dB down); a kick of their own, clipped and tuned to the song, for each kind of drum machine. `tools/hardness.py` measures how hard a song sounds against how sweet.
- **A drop over its theme, an opening that is heard** (2026-11-24, two faults of the whole library found by the study of the day's songs): in all 164 House songs that are not calm the drop stood 0.4 to
  1.4 dB over the theme (themes held under it now, `club.HELD_BACK_SOFTER`); 169 of Warcraft's 521 songs open under -36 LUFS (`build.opened`: within 16 dB of the loudest part). Songs made from here on.
- **A drum set of its own for every Knight Rock band** (2026-11-24): fourteen bands had three kits; fifteen of Frankensnare's snares, each matched to its kit at a groove's strength, and the Muldjord kit.
- **"find more instruments!"** (2026-11-24): an erhu, a lyre, a tagelharpa, a growling baritone saxophone and its subtone, saxophones as an accordion, a war tuba, two hollow-bodied guitars, an archtop, a
  banjo, a jazz bass, a cello and a double bass as a synthesiser, and the Muldjord kit; played by their own programs where they came with one (`studio/programs.py`). Knight Rock's garage, skald and
  brawl, Warcraft's silk and mead hall, House's cyborg and junkyard are made of them.
- **"keep up the multiple band concept but make sure to test each bands musicality"** (2026-11-24): every band plays the same two songs, measured and judged against the house's, before it is
  given more; and the house band's characters' families past their third are another band's songs (`orchestra.fresh`), forty-six that were planned in the house's sounds.
- **The bands' kits are held to the house's** (2026-11-24; `sounds.KIT_GAINS`): their bass drum stood where the house's does and the snare, the hats, the toms and the crashes six to
  nine dB too far under it, so the first twenty songs of the new bands were a kick and little else, and it stood over the tune in their valleys. The kits with sticks and
  with mallets are balanced, the one with brushes as well, and it sweeps the snare on the beat (`swish`) where "brushes" was nearly silent.
- **A tune that is not a distorted guitar's is lifted as far as it needs** (`build.tune_caps`): the desk stopped at 5 dB, which a lead guitar's tune wanted in 9 songs of 259 and a
  fiddle's in half, a steel guitar's in 13 of 17 and an accordion's in all: songs led by somebody else were heard as their guitars. `tools/lift_tunes.py` gives it to the
  songs made before.
- **The sixth round's ten** Knight Rock characters: towns, storms, inns, camps and a night, where its songs come round most, with four bands more (a driven organ, a driven
  Wurlitzer, a harpsichord, a marimba) and moments that turn (`Character.turns`: a summit's guitars had been one colour 27 and 29 bars).
- **Warcraft's fifth round** (thirty families): three dark inns, three towns, a night and three walks, in fives, sevens, six-eight and waltzes, verse and chorus or
  slow burns.
- **Openings**: a heavy song opened on one guitar's riff, always. A new one can open on its drums or on its bass (`Character.opening`).
- **The player keeps songs of the same instruments apart** (`sounds` on a piece, `SOUNDS_ALIKE`), as it keeps songs of the same lead.
- **A band's instrument plays within its range** (`orchestra.given`): the horns that stand for an organ had its top chords, past their highest note.
- **A solo for whoever leads**: in a song sung low the viola, the cello, the clarinet, the trombone, the horns and the saxophones take one too.
- **A riff that is a line** (`low riff`): every band song's riff was one of six rhythms of the bar's one chord. The new one is four bars on the
  scale over the chord's root, drawn afresh for each take and theme, with the heavy band's bass on it; its long notes keep off the tune's,
  whoever sings (the standing riff's check listens to the lead guitar alone).
- **Sung low**: the library's tunes stand at C5 in Knight Rock's heavy songs and F♯5 in its light ones, and the new dark songs' were no lower, whatever
  led them. The twenty's singers stand an octave down wherever the middle of their notes was A4 or over (`Character.low`).
- **A bass line is bowed**: the first round's dark Warcraft towns gave theirs to the contrabassoon alone, 4 to 6 dB over the liked stems in its middle;
  the third round's are the basses' and the celli's.
- `tools/revise.py --later`: a song's sheet is revised now and the next list that comes to the song performs it, so a night's revisions are
  performed with the renders' processors.
- **Heard from the first bar**: nine of Warcraft's twenty songs of the first round opened at -36 to -43 LUFS. The new songs play
  their openings and their valleys louder (`Character.opens`): across the 770 songs studied Warcraft's walks open at -35 to -39, its towns at -35, where
  Knight Rock's open at -27 to -32.
- The riff listens to whoever sings: in songs led by another voice than the lead guitar a quarter of its moved chords sounded an eighth note's length
  or more a semitone from the tune (6 in 100 a beat or more).
- **"we want to not hear the same music much"**: a song heard in the last two hours came back with one song between (Glowworm Cave), where every
  other song for the moment was a sister of one heard tonight: the song itself was not counted as its own sister. It is, so it comes
  after them. It takes effect when the player page is loaded again.
- **Standing about in a town is not camping**: at the mailbox in Menethil Harbor a camp's song came every forty-five seconds and another walking song at
  each step, five songs in three minutes. A camp is out in the country; and a walking song that a camp, an inn or a cave cut into is gone back
  to wherever it suits the place as well as it did when it began (a neighbouring kind's, chosen when the place's own had been heard, never was).
- **A town's roof is not a cave's**: the game says "indoors" of both, and Menethil Keep and two town halls played a cave's music, a third of the week's
  time indoors outside dungeons. Where the place's name says a building (a hall, a keep, a tower, a harbor, a shire...) the music outside goes
  on, muffled (`atlas.building_of`, `Rules.buildings`). It takes effect when the server is next started.
- A bend on the blues scale no longer takes the lead guitar's top note out of its range.
- **The page of what is new lost an evening's new songs**: it took the bucket file's time for the build's, and the server writes that file again as
  it plays, so 104 new songs stood as none. The build's time is its newest piece's.

## 2026-11-23, evening: the page of what is new, and what a light band is led by

- The page of what is new begins with what waits for the next build and the demos, and a list of more than thirty songs is closed until it is
  asked for: what was new today stood under the 383 songs of the last two builds.
- The first round's studies of the light Knight Rock songs: one led by a whistle or a fiddle over a light band reads 10 to 14 dB thin in its
  middle, one led by a steel guitar or a mandolin does not, and a fretless bass reads level where an acoustic or a picked one reads
  thin (`docs/songwriting.md`, "A light band's tune needs a voice with a body"). The two that failed stay as they are.

## 2026-11-23, evening: twelve dark characters led low

- **"make them gritty and darker"**: the first round's new Knight Rock songs, every one in minor, dorian or phrygian, measured no darker to
  the ear than those before them (2,080 Hz against 2,051, the brightness of the whole mix). Twelve characters, forty-two families (six for Knight
  Rock, six for Warcraft, none made before changed): led by the cello, the trombone, the bass clarinet, the horns, the viola
  and the euphonium, in the infernal, coastal, mystic and haunted places with the fewest dark songs. A dark orchestral summit is not
  doubled an octave up by a piccolo or a glockenspiel (`Character.dark`).
- House's mix is bright (6,100 Hz) by its drums alone: at 7 and 14 kHz every other channel is 20 dB and more under them.

## 2026-11-23, afternoon: old songs revised, and a revised sheet kept

- **The cycle's old songs** ("test 10 old songs from each genre, iterate on those"): `tools/revise.py` changes a song's sheet with a
  recipe, says what moved, performs it again and keeps the take before beside it. A revised sheet is now performed wherever the
  song comes up again; until now any list that came to the song wrote a new first draft over it.
- The sheet tool could not be loaded since the harmonica's bends became an effect mark (2026-11-22): its letters had none for it.
- **The page of what is new was five hours old** ("now page is old"): the pass that writes every song to listen to takes the styles in
  turn and reaches the day's songs last. `tools/listen.py --new 24` writes the whole files of the last day's songs, the newest first,
  without the mixer's channels, every twenty minutes beside it, and the page is written after.
- Knight Rock's old harmonica songs were tried with a darker harp lead and left as they are (`build.HARP_LEAD`, harplead1).

## 2026-11-23, afternoon: a song is followed by one led by another instrument

- **"make sure to switch up the instruments from song to song so theres variety"**: the player knew a song's place, mood, shade and when it
  was last heard, and nothing of who plays it. A piece now says which instrument leads its song (`studio.lead_of`, from the music
  sheet, at a build), and a song led like the last one gives way to another where one suits the place as well. It takes effect at the
  next build of each bucket (a song without a sheet says nothing: 130 of Warcraft's of before the sheets).

## 2026-11-23, afternoon: fourteen gritty, dark characters, and the standing cycle

- **"we want to not hear the same music much, thats why 8tb make more options in all genres, make them gritty and darker"**,
  **"make sure to switch up the instruments from song to song"**: fourteen characters, fifty families (thirty-two for Knight Rock, eighteen
  for Warcraft), for the storms, the towns, the inns and the camps, where the same songs came round most (3.5 times each in
  Knight Rock's storms and towns, 4.8 in Warcraft's towns, from four songs). Each leads with instruments its neighbours seldom
  do (handbook 8.7). No family made before is changed.
- **The standing cycle** (docs/plan.md, `tools/cycle.py`): in every round, ten new songs and ten old ones in each style ("there should be
  a standard process, like 10 new songs from each genre, test 10 old songs from each genre, iterate on those", "loop").

## 2026-11-23, afternoon: darker House

- **"need some darker stuff"**: House's walking music was 65 in 100 light, its inns and towns all light and its camps mostly.
  Seventeen dark families (126): a walk for the meadow, the road, the court, the coast, the snow, the hills, the grove, the
  jungle, the graveyard, the forge and the desert, an inn, a camp, a night and a town (minor and phrygian, the deep and dark
  palettes). The test that held House "mostly light" (its first night, 2026-11-15) holds it as dark as it is light now.
- The dark, heavy takes already queued by day go first (92 of 201).

## 2026-11-23, day: a bucket is built beside the one that plays

- **"songs without ends that abruptly cut off and some others the player was looking for that no longer existed, i think the
  player has an old manifest"**, then "fix the builder". A bucket built again gave every piece and part a new id. A page left
  open across the build took the song it played for banned, because its id was gone, and cut it off at the next bar; and it
  asked for parts that were gone. The ids are made from what a song is now (`forever.identity`, `studio.stamp_of`: the track,
  the place, the recordings' own checksums), so one that did not change keeps them, and the player goes on with one that was
  made again by its track and place (`_gone`, `_onward` in `forever.js`). What is left of a song begun before a build is found
  in the bucket as it was, kept until the next.
- **A build no longer takes the server down.** It had, from its beginning to its end: 34 to 117 minutes for Knight Rock's
  bucket and 22 to 126 for Warcraft's, while a player that cannot reach the server for a minute fades out. The new bucket is
  made beside the one that plays, with the server running (`fresh_bucket.py --beside`), and takes its place in the seconds
  the server is stopped for (`--swap`; `--swap-back` undoes it). Songs that did not change are taken as they are, their
  recordings linked; the index is written once, not after each of three thousand pieces.
- A song asked for in the player's address (`?cue=`) leaves it once it has been asked for: every reload had asked for it again.
- What goes wrong in the player while the server is away is told when it is back, and is in the day's log with its time: those
  had stayed on the page.

## 2026-11-23, morning: the page of what is new writes itself

- **The page of what is new is written at every build** (`tools/now_page.py`): `var/listen/now.html` was written by hand
  and had fallen days behind ("now page is old"). It is written again at the end of each bucket build
  (`var/passes/rebuild.sh`: "then make its regen part of the rebuild process for the server"): each style's bucket, when
  it was built, the songs that came into the player with it (against the build before it, kept in
  `var/listen/now-state.json`) and those made again, then what waits for the next build, then the demos and changes,
  still written by hand (`var/listen/now-demos.html`), newest first. A test draws the page in a browser and measures its
  play buttons: the first version gave a song for a long list of places one no pixels wide ("no play buttons on most").

## 2026-11-23, night: a render that waits is stopped sooner

- Tried and left off (`sounds.FM_LIGHT`, the patch "house bass fm light", handbook 5.3): House's FM bass held lighter, its
  feedback and grit less. The switch of 2026-11-22 (`patches.FM_LIGHT`) set the design's numbers in the rendering process,
  which never reach a render (a design is played through its track template, built once): it is gone, and the lighter
  patch is a design and a player of its own. Judged (fmlight2): nearer the liked stems under the harsh twin, a dull thud
  alone in a camp; TuneJury with the House brief down in every last drop, Audiobox up: off.
- Tried and left off (banjo1, handbook 4.1): the banjo played by MuseScore's picked steel-string in place of the strumstick:
  SongEval's coherence up in five windows of six, TuneJury with no brief down in four, Audiobox split; the band would lose a colour.
- A band's harmonica lead darker, a switch (`build.HARP_LEAD`, handbook 4.1), left off (harplead1, 2026-11-23: its top nearer the
  liked stems, no judge for it): the
  harp leading a band 12 to 16 dB over the liked stems at its top in the night's 71 harp takes, a fiddle's solo 7 to 11.
- **A REAPER that writes nothing for fifteen minutes is stopped and tried once more** (`desk.RENDER_STALL`, `reaper.Stalled`,
  handbook 6.6): one met "Can't write to REAPER configuration file" at its start, three renders having begun together, and
  waited on that message for 6,121 s, its whole time limit, holding one of the night's three places all that while. A
  render writes its files as it goes; one that has written nothing for that long is waiting on a message. A second that
  writes nothing is the error, as before.

## 2026-11-22, night: a second inn, camp, cave and night

"lets work on filling that drive with more music for every scenario, following everything weve learned"; and since the
17th, "lots of options of inns camping, caves dungeons and just a not repetative experienxe".

- **Knight Rock: a family more for every character, again** (`build.MORE_FAMILIES`, now by style: Knight Rock two,
  Warcraft one; handbook 2.5): 36 families of two takes, planned after every family before them, so none of those
  changes; each its own key, pace, changes and tunes. Warcraft has its 210 first takes still to make.
- **House: twenty families more** (handbook 5.6), 109 in all: each group of places had one inn, one camp, one cave, one
  night and one boss of House's own (three takes) against five to eight families for walking. Each now has a second, its
  key, chord loop, kick and machine none of its sibling's, the caves and bosses heavy, the camps and nights light where
  their sibling is heavy and heavy where it is light; and a second town for the green lands. A title Warcraft already
  had (Sealed Vault) was changed before it was made.
- **A light band's bass given presence** (`build.LIGHT_BAND_BASS`, handbook 3.6): 4 dB more at 800 Hz on a light Knight band's
  bass, picked or fretless, 3.7 to 13 dB thin in its middle in the day's studies; judged on the whole sound (bass1): the
  light songs a hair up with SongEval and TuneJury's brief, the heavy band's last drop down, so the light band's alone.

## 2026-11-22, day: more music for every scenario

"The drive is still at 11 percent tonight we need new music following everything we learned"; "lets work on filling
that drive with more music for every scenario, following everything weve learned".

- **Every character of Knight Rock and Warcraft has a family more** (`build.MORE_FAMILIES`, handbook 2.5): 36 Knight
  Rock families and 157 Warcraft, two takes each (386 takes, about 50 hours), each its own key, pace, changes and tunes,
  written with everything learned so far; planned after every family before them, so none of those changes. Their
  first takes are made and studied before their second (handbook 8.7). A family numbered ten would take another
  character's seed: `build.plan` refuses it.
- **House: twenty families more** (handbook 5.6), 89 in all: a new one for walking in each of the eleven kinds of
  place, and the marsh, the coast and the snowfields their own town, inn, camp, night, cave, storm, fight and boss
  music, where they had borrowed from the kinds nearest; a third battleground. Every kind of place now has music for
  every moment in all three styles.
- The plan keeps House's titles as a list of its own (`build.HOUSE_TITLES`, the test keeps it House's): for an afternoon it
  had imported the House synthesiser for them, which needs numba, and every study of a Knight or Warcraft take stopped there.
- Tried and left off (`club.BELL_BODY`, handbook 5.3): House's own bell given a body and its top eased (SongEval up in five
  windows of six, TuneJury down in four).
- **House's own FM bass, its middle eased** (`club.FM_MIDDLE`, handbook 5.3): 3 to 8 dB heavy at 450 to 900 Hz in every take
  that drew it, it is cut 4 dB an octave wide at 600 Hz at the desk; TuneJury with the House brief up in all six windows,
  the rest level. Still heavy there: a broader easing is owed.
- **House's sub heard** (`club.SUB_ALONE_GROWL`, handbook 5.3): where the sub plays the bass with nothing over it but its
  harsh twin (camps and inns alone 5.9 to 7.5 dB thin in its middle, walking music under its twin 3.4), its growl comes up
  from 0.45 to 0.8 of the bass: the bass 4 dB fuller in its middle, its bottom unmoved, the judges level.
- Tried and left off (`orchestra.FRETLESS_FIRM`, `PIZZICATO_FLOOR`, handbook 3.6): the fretless struck firmer (its tone
  unchanged, the judges level) and a low pizzicato bass line raised to D2 (Gull's Wind up with every judge; White Hearth,
  its line a whole octave up, lost its lowest octave and came out down).
- Tried and left off (`orchestra.CALM_ARRIVAL_JOINS`, handbook 3.8): a calm piece's rise's two singers on through its arrival
  (three caves whose arrival had not arrived came in over their rise by 0.6 to 1.9 dB; the judges did not agree).
- **A heavy close breaks down before its ending** (`orchestra.HEAVY_CLOSE_BREAK`, `Take.break_span`, handbook 4.9):
  five heavy songs in a night's studies drove the summit's riff on through the close, the rhythm one colour 43 to 56
  bars. In a close of sixteen bars or more the bass takes four bars alone over the drummer, the guitars and the lead
  resting, before the band crashes back in for its last eight and the stop. The judges on each close's last sixteen bars, before and after: Sand Fever I's SongEval up 0.13 to 0.27 on all four of its scores and Audiobox's enjoyment 7.06 to 7.40, TuneJury level; Hammer Thunder IV's TuneJury with the band brief 0.61 to 0.85, its clarity up 0.13, the rest level; nothing down in either.

## 2026-11-22, night: the blues harp, after John Popper; House's room, bass lift and machine kicks left off

"You gotta work on your fucking harmonica. Look up John Popper".

- **The harmonica is a blues harp** (handbook 4.1, `sounds.BLUES_HARP`): VCSL's Hohner Special 20s in C and F, the
  diatonic harp Popper played for years, in the place of the chromatic Super 64 and its canned vibrato; held straight,
  its staccato takes for the quick notes, the hand vibrato's wail for the long ones (`sounds.Sound.held`: a note of a
  second and a half or more goes to the "held" player). Through a harp player's amp (`sounds.harp_amp`: the bullet
  microphone's band, warm tubes, the reed's honk at 1.4 kHz, a slapback). Against the chromatic harp on three songs:
  SongEval up in five windows of six, TuneJury with the brief level.
- **Its solo is a harp player's** (handbook 4.10, `orchestra.SOLOISTS`, `HARP_FLURRIES`): single notes in the place of
  the guitar's double stops, its trill the warble a third wide, its quick figures thirty-seconds in a slow song.
- **And bent** (`orchestra.HARP_BENDS`, `harp_bends`): half its sung notes on the key note, the third or the fifth let
  go up onto from under, now and then a sentence's long last note falling away; written on the sheet as the solo's
  `bend` marks (`score.EFFECTS`), played on the sampler's pitch wheel (`desk.PITCH`, `sounds.bent`), checked by a
  render to bend exactly two semitones at the wheel's foot. Judged level on both solos (SongEval 0.00 to 0.07 up).
- Tried and left off: the harp's amp driven 18 dB harder (SongEval 0.11 to 0.14 down where the harp carries the tune);
  House's room longer and cleaner (`club.ROOM` 2.8 s, 300 Hz to 8 kHz: TuneJury down in four windows of six with the
  brief, five without); a long theme's bass lifting at its half (`house.THEME_BASS_TURNS`: level, the meter unmoved);
  each drum machine its own kick (`club.MACHINE_KICKS`, the 808's, 707's and 606's drawn after the TR-8's in
  `kicks.DESIGNS`: TuneJury down 0.36 to 0.39 in four windows of six, enjoyment down in all six).
- **House's whistle with its edge** (`patches` "house lead whistle", `sounds.WHISTLE_EDGE`): the whistle and the flute
  written for House, a fifth of its songs, had led on a near sine (Morning on the Hill III's lead 22 dB under the liked
  stems at its top); the sine leaned toward a saw, the octave's triangle louder, more breath, a soft saturation, the
  filter at 6 kHz: within 5 dB of the liked stems in every octave from 450 Hz up. The judges on Morning on the Hill III and Larks over the Ridge II, both ways: SongEval up in all four windows on every score (0.05 to 0.31), TuneJury with the House brief mixed (+0.18 and +0.07, -0.06 and -0.31), with none level, Audiobox's enjoyment level.
- No growl under House's own FM bass (`club.FM_GROWL`): it was not heard (the bass within 1 dB in every octave
  without it, the judges level); one track fewer.
- Found by the judges themselves: TuneJury gives the same audio scores 0.1 apart from run to run (it hears through
  LAION-CLAP, which crops at random); SongEval and Audiobox give the same numbers. A demo is read by its judges'
  agreement across windows, not one TuneJury number.
- The re-render ledger: every take with a harmonica (the blues harp, its playing, its bends), and every House take that
  leads on the whistle.

## 2026-11-21, evening: House's own sounds as they were designed, and the rest of them

"Gimme new demos and shit".

- **House's own patches as designed** (handbook 5.7, `studio/patches.py`): Surge's classic oscillator makes a square at its
  Shape -1 (Surge's own "Init Square") and a double saw at +1, an octave over its note at the default widths, and the
  morning's designs had read -1 as a triangle and +1 as a square: their squares were saws an octave up (the leads' body
  under them a saw at the note, the hollow pad saws) and their triangles squares (the glass pad buzzing where it should
  shimmer), found by playing each alone and reading its harmonics. Every design is drawn as written now; a triangle is the
  modern oscillator's (`patches.triangle`), and an oscillator of another kind takes its settings' kinds from a patch that
  has it (`patches.KINDS`). The first takes on the morning's patches had stood 17 to 32 dB over the liked stems at the top
  in their chords and pads; with the patches as designed alone, Glade at Dusk III's drop: TuneJury 1.16 to 1.39.
- **The rest of House's factory sounds are its own** (`sounds.OWN_PATCHES`): the FM bass, the reese, the square bass, the
  whistle's lead (for the whistle and the flute) and the bell, drawn on Surge's FM, sine and modern oscillators as well as
  the classic (`patches.fm2`, `fm3`, `sine`). The factory FM bass had played an octave under its written note; the own one
  is 10 to 12 dB fuller from 320 Hz to 1.25 kHz (Moonwell I's drop TuneJury 1.13 to 1.48, SongEval up 0.2 to 0.34). Against
  the factory patches, with everything of House's own: TuneJury with the House brief up in every window of four songs
  (Larks over the Ridge II 1.12 to 1.50, Night Prowl III 1.06 to 1.45, Snowmelt II's theme 1.48 to 1.87, Hollow Road III
  with the bell 0.63 to 1.24), Audiobox's production up in all and its enjoyment in five of eight; SongEval down 0.1 to 0.5
  in most (the whistle's lead is nearly a sine: a breath more is owed).
- The plucked bass and the hollow lead were designed too and stay the factory's: Reedlight I's theme down on every judge
  with the hollow lead (TuneJury 1.64 to 1.40, enjoyment 7.69 to 7.35), its drop level to down with the plucked bass.
- Switches for the next demos, as they were: House's room (`club.ROOM`, the first night's 1.5 s dark hall) and a long
  theme's bass lifting at its half (`house.THEME_BASS_TURNS`, off; `house.lifted`).
- Tried and left off: a light Knight band's stop-time after its solo (`orchestra.STOP_TIME`, handbook 4): the band striking
  the chord together on each bar's first beat for three bars, the tune alone, then a fill. The judges on Whiskey Groove's
  sixteen bars from four before the solo's end: TuneJury 0.79 to 0.38 (with no brief 1.48 to -0.93), Audiobox's enjoyment
  7.44 to 6.76; Midnight Vigil's level (0.37 to 0.31).
- The re-render ledger: every House take again (the own sounds as designed).

## 2026-11-21, midday: House plays its own instruments and its own kick

"Sounds like you need to listen to like progressive house on beatport and ask yourself why does my house sound like generic
shit", "i think mainly your instruments suck for house", "find more plugins djs actually use that will patch in", "and
design yourself".

- **House's own instruments** (handbook 5.7, `studio/patches.py`, `sounds.OWN_HOUSE`): every guide to the genre names stock
  presets used as they come first among what makes a track generic, and House had played Surge's factory patches as they
  come. Eleven are designed in code now, on Surge's empty saw: a rolling bass (a saw and a square through a 24 dB ladder
  that snaps open on each note, a soft waveshaper after it), a pluck, a glass pluck, a chord stab, four pads (a supersaw
  whose filter breathes on a slow LFO, a warm one, a hollow one whose squares' width moves, a glass one), the theme's lead
  (a nine-voice supersaw, glide, a vibrato that waits) and the drop's big lead (sixteen voices and an octave). They are in
  tune within a few cents, measured by each note's detuned cluster.
- **The desk keeps their tops**: its 2.5 kHz shelves and 4-6 kHz closings had been set to match the liked stems, which were
  separated from whole mixes and are dull up there; the studio's own sounds lose only the lows their part does not need,
  the leads a little presence at 1.2 kHz and their top eased from 6 kHz.
- **The harsh twin is a sound of its own** (handbook 5.3, "house bass harsh", `club.HARSH_OWN`): driven saws high-passed at
  180 Hz, so it adds grit and leaves the low end to the bass. The wide bass it had been added 0.0 to 0.4 dB to the bass in
  five long drops of six; louder, at 0.95, only 0.6.
- **House's own kick** (handbook 5.2, `studio/kicks.py`, `club.OWN_KICK`): designed for Geonkick in the machine's sample's
  place, a sine falling from 240 Hz to 52 Hz with a triangle on the same fall for the punch and a burst of high-passed
  noise for the click, driven; within 3 dB of the 909 in every octave to 2 kHz, its tail tunable.
- The judges on the last drops of five takes, against this morning's on the factory patches: TuneJury with the House brief
  up in four (Hammerfall I 0.89 to 1.04, Night Prowl I 1.32 to 1.54, Mirage I 0.62 to 1.18, Hollow Road III 0.72 to 1.09)
  and level in one, SongEval up or level; Audiobox's enjoyment down in Hollow Road III (7.04 to 6.69), traced to leads 5.5
  dB quiet and thin in their middle and a glass pad 14-16 dB bright, both refined, and the drop's big lead lifted 4 dB
  (`club.OWN_LIFT`: the factory one had played 5.5 dB over the studio's level, measured quiet on three short notes). Night Prowl I whole, everything of
  House's own and the kick: TuneJury 1.32 to 1.48 (1.29 to 1.66 with no brief), SongEval coherence 3.21 to 3.60.
- **New plug-ins** in `var/tools/plugins` (all GPL, Linux-native): Dexed, Odin 2 and Airwindows Consolidated as CLAP,
  ChowTapeModel as VST3 and LV2.
- Every House take is in the re-render ledger.

## 2026-11-21, morning: a heavy dig-in rings; a whistle's solo under A6; the meter hears the hats ring; House's backbeat left alone

- **A heavy band's guitars ring as its long moment digs in** (handbook 4.9, `orchestra.HEAVY_DIG_TURNS`, `Take.dig_way`):
  in a third of the heavy takes, each drawn its own way, the rhythm guitars leave their chords ringing over the drums for
  the first half of the dig-in, and the riff comes back to land the moment. Lightning Runner II's rhythm guitar had been
  one colour all 32 bars of its arrival; the judges level (TuneJury 0.389 to 0.394, enjoyment 7.08 both), the meter's
  run 32 bars to 16. The riff up the neck there (`DIG_UP`) stays off, as judged on 20 November.
- **A whistle's solo sings below A6** (handbook 4.10, `orchestra.SOLO_TOP`): its solos had sung to the whistle's very top,
  all in its shrill second octave (Silver Glade II A5 to D7, Dreaming Ballad II C#6 to C#7, Sunny Wheels I and III E5 to
  C#7). Every take with a whistle's solo is in the re-render ledger, as a solo is laid out within its range.
- **The boredom meter hears the hats ring** (handbook 7.7, `tools/boredom.py`): the drums' ring, how far the quiet
  quarter of the kit's top over 6 kHz sits under its strokes, moving by more than 4.5 dB ends a run. Breakwater I's theme
  turns from the open hats on the off-beats to the closed hats and back every eight bars, 10 to 15 dB apart here; the
  meter had read its drums the same 40 bars, the strokes under the clap within 1 to 3 dB of each other.
- Tried and left off, each behind its switch (handbook 5.2): a turn of House's backbeat every second sixteen bars, to
  give the meter's 40 bars a change in the mids. A snare under the clap (`house.THEME_MIDS`): TuneJury with the House
  brief 1.07 to 0.85, less house to the judges. A finger snap laid on the clap (`house.MIDS_WAY = "snap"`): level, 1.02
  to 1.08. A second clap (`"clap2"`): down, 1.02 to 0.86 with no brief. The drums were turning every eight bars in the
  hats all along.

## 2026-11-20, night: no organs in House; House's drums grow; the bass goes up with the key; a valley's pad under pianissimo

- **A long House drop drops out for a bar before its last eight** (handbook 5.5, `house.DROP_OUT`): the clap and the
  hats carry it with a snare pickup under a bar of rising air, and everything lands on a full crash and the drop's
  thud. The judges up on both songs: The Old Swamp III's last bars TuneJury 0.80 to 0.93 (0.94 to 1.10 with no brief),
  enjoyment 6.84 to 7.11; Mirage I's 0.56 to 0.65.
- **A House fight's drums grow** (handbook 5.2, `house.FIGHT_DRUMS_GROW`): its open is the kick, the backbeat and its
  roll; the hats come in with the theme, the percussion at its ninth bar. Ambush III's open TuneJury 0.98 to 1.31 (0.94
  to 1.43 with no brief), enjoyment 6.89 to 7.36.
- **A House theme's percussion turns eight bars after its hats** (handbook 5.2, `house.THEME_STAGGERS`): the drums
  change every eight bars. The Deep Road III's theme TuneJury 0.69 to 0.78, enjoyment 6.96 to 7.17.
- **A long House drop opens up at its second block** (handbook 5.5, `house.LONG_DROP_GROWS`): a ride on the beat from
  its seventeenth bar where the palette has none. Mill Stream II's last drop, the same 39 bars to the meter, is broken
  by it; the judges level to a shade up (TuneJury 0.64 to 0.71, enjoyment 7.20 to 7.24).
- Tried and left off: a calm House piece's bass building at half the level (`house.CALM_BUILD_SOFT`): the render's
  check passed but the judges heard less lift (TuneJury 0.93 to 0.79).
- **A band's valley's pad goes under pianissimo** (handbook 4.5, `orchestra.VALLEY_SOFT`, `muse.MARKS` from ppp): its
  swell goes to 0.35 of the part's level where it went to 0.55, so MuseScore plays it ppp, and its held notes are struck
  softer, the church organ on its soft stops. A pad written pp still stood 3 to 13 dB over a valley's single soft tune.
  The judges heard the Knight valleys go up: Midnight Mass II's TuneJury 0.27 to 1.01 with the brief and -0.61 to 1.71
  with none, enjoyment 7.08 to 7.54; Throne Parade IV's 0.33 to 0.48, enjoyment 6.88 to 7.32; Thunder Lizard Stomp II's
  level. Warcraft's Bone Rite I rose on TuneJury but fell a whole point on enjoyment there, so an orchestra's valley keeps
  its pad as it was.
- **House has no organ** (handbook 5.6; "No organs in the house music", while playing House): not as its bass, its
  chords or its pad. Each palette's organ became a sound of its own world in the same place among its choices, so only
  the 39 takes of 163 that had drawn one change: a square or FM bass; a piano, an electric piano, a stab, a pluck or a
  harp for the chords; strings, a warm, hollow or glass pad. The 39 were taken out of the player at once
  (`var/passes/house-drop.sh`, the server down seven seconds) and are made again without.
- **The bass follows the key** (handbook 3.6, `orchestra.BASS_FOLLOWS_KEY`, `bass_tonics`): each part's key note for
  the bass is the one nearest the part before's, in the instrument's range, and the part's line is centred on it. A key
  lifted for the summit had taken the bass down about a seventh in 18 of Knight's 71 lifted parts (Frost Hammer's climb
  C#2 to E1), and in Eb the key note alone was lifted over its own line (Blood Machine I's bII a major seventh under its
  key note). The judges hear Glacier Hammer III's climb and summit level (TuneJury 0.468 to 0.480 with the brief, 0.563
  to 0.587 with none; enjoyment 7.00 to 6.98). 78 staged takes change (45 Knight, 33 Warcraft): the 16 Knight and 30
  Warcraft takes waiting in the lanes were held for it, and the re-render ledger keeps the rest.

## 2026-11-20, evening: a groove of the toms fills on the snare

- **A drummer fills with what is not keeping time** (handbook 4.8, `orchestra.TOM_FILLS_ON_SNARE`, `Take.fill_of`): on a
  groove of the toms ("tom rock") the pickups and the moment's fills go on the snare; the long roll up to the summit stays
  on the low tom. The fills had been four sixteenths of the low tom, the drum already playing the beat, and vanished into
  the groove: Downpour Surge II's summit read the same 19 bars on the meter, now nothing longer than 8. The judges hear
  it level (TuneJury 0.553 to 0.543 with the Knight brief, 0.751 to 0.787 with none; enjoyment 7.18 to 7.20): a
  fill is too small a thing for them, as a solo is. Eight characters play the groove (55 takes made again).
- Tried and left off: a heavy band's chorus taking its riff an octave up the neck as it digs in. On Lightning Runner II's
  arrival the judges went down (TuneJury 0.42 to 0.33 with the brief, 0.54 to 0.42 with none), and it was the climb
  heard in too many songs (19 November). The chorus's chords ringing over the drums at the same place is on demo.
- The listening pages' writer takes a scratch file of its own (`tools/listen.py`): the load's page and the half-hourly
  page had written the same take at once and left two rows off the House page.

## 2026-11-20, afternoon: House's build-up keeps the kick; a calm rise stays calm

- **House's rise keeps the kick until its build** (handbook 2.3 and 5.5, `house.RISE_KICK`): the four on the floor stays
  through a rise and goes for its last eight bars, the roll and the sweep alone into the drop. The rises had been House's
  lowest part (TuneJury -0.25 with no brief over sixteen takes). On Harbour Lights II both rises rose, TuneJury with the
  House brief 0.23 to 0.50 and 0.22 to 0.50, with none 0.05 to 0.67 and 0.06 to 0.58, enjoyment level; on The Long Watch
  II, judged after the merge, further: 0.33 to 0.97 and 0.30 to 0.77, with none -0.33 to 0.91 and -0.25 to 0.75,
  enjoyment level. A calm rise (an inn, a camp, a night) has no kick, as before.
- **A calm rise has no closed hat** (`house.RISE_CLOSED_HAT` now for the walking, the towns, the storms and the fights):
  House's calm takes made again this afternoon with it had their rises up to their moments (Embers under Stars I level,
  Cool of the Evening II a dB over, flagged by its render), so an inn's rise is the tune over a shaker stirring again.
- Knight's player was loaded with the 172 takes made since its last build (148 made again, 24 new), only those taken
  out and put in (`var/passes/knight_load.py`, an hour where a whole build is two); every take is at its newest.

## 2026-11-20, morning: a style's bucket is named for no place

- **A style's bucket is `all`** (`forever.ALL`; "why are all the buckets in elywn-forest folders" ... "fix it"). A
  style has had one bucket since the song stopped starting again at a zone's border, but it kept the name of the
  zone it was begun in, so Knight's, House's and Warcraft's were all `elwynn-forest`, which said nothing true about
  them. A style's first bucket is now named `all`, still begun at the tempo and key of the place the player is in
  (`--zone` says which place for `fresh_bucket.py` and `freerock pieces`). Knight's and House's folders on the
  drive were renamed this morning with the server stopped, their `bucket.json` set to match; Warcraft's is renamed
  tonight before its build (its morning build was stopped at 10:26 so that the game could be played, and its
  bucket went back as it was). The play history keys by style and track, so nothing played was lost; a bucket on a
  drive from before is played just the same.

## 2026-11-20, night: a solo peaks where it can; the meter hears the cymbals; a hang between two checkouts mended

- **A solo's peak is the chord's note nearest its top** (handbook 4.10, `orchestra.SOLO_PEAK_NEAR_TOP`): the peak, a
  note of the chord under it, had been looked for only in the octave under the solo's top. Over Sand Fever's flat-two
  chord the one note of the five there was six steps down, so the peak was C5 and the whole solo, kept under it, sat G3
  to C5, a rhythm guitar's register; now D4 to C6. 32 of 165 band solos peaked lower than they could (17 heavy, 15
  light), and the ledger makes just those takes due. The judges' window on the summit falls after the solo, so this one
  is for the ear: Sand Fever I's solo before and after is on the listening page.
- **The boredom meter hears the kit's cymbals** (handbook 7.7, `tools/boredom.py`): the air in the top (its share
  above 16 kHz) moving by more than 6 dB ends a run. The closed hat, the open hat and the ride sit within 1 dB in the
  top's share but 13 to 15 dB apart in its air. Cobra Fever III's drums read one colour 47 bars across their turn to the
  ride before, 22 after; pads, basses and House's synths read as they did.
- **Every checkout names the recordings' folder alike** (`samples.SAMPLES`, the var folder resolved). A second
  checkout's var is a link to the first's; written from both under two names, the instruments' sfz files rewrote each
  other, and a sampler whose file changes while it renders stops dead. A demo's REAPER hung so on Fair Wind Shanty at
  01:04, its stems at 0 bytes until its own timeout stopped it 100 minutes later. Main's files are as they were, byte
  for byte.
- Tried tonight and left off, each kept behind its switch with the judges' numbers (handbook 3.2 and 4.9; the pairs
  are on the listening page): Warcraft's open walking the first theme's changes (`OPEN_WALKS`: on five takes a little up
  on the Warcraft brief, a little down with none, enjoyment level on average, Crooked Round's -0.97); a light band's
  summit coming back harder after its solo (`LIGHT_SUMMIT_TURNS`: Anchor Dog V level, Lazy River Sway I down, still
  down with its octave bass kept); a geared bar's shape an octave up (`GEARED_SHAPE`, not yet heard on its own).
- **House's rise keeps the closed hat ticking** (handbook 2.3 and 5.5, `house.RISE_CLOSED_HAT`, 07:30): through a rise
  the closed hat alone plays the eighths, soft and growing, over the tune whole, with the eight-bar build into the drop.
  The judges on The Long Watch II and Harbour Lights II: the House brief up in all four rises (+0.07 to +0.17), the score
  with none up on Harbour Lights (+0.14, +0.23) and level on The Long Watch, enjoyment within its noise, where the full
  hats tried the night before had cost 0.28. Every House take is made again for it (the ledger).

## 2026-11-19, late: a solo that riffs more like Angus

- **The solo riffs more, and longer, the way Angus plays** (handbook 4.10, `orchestra.ANGUS_MORE`): "gimme a better
  angus", "lets go". Its figures only his own (no octaves, echo, stutter or slide), four of a sixteen-bar solo's
  eight sentences riffing where two or three had, and each lick played again a note higher before it lands and
  breathes. Lightning Runner's solo went from 71 notes and 5 hammered trills to 116 and 24. The judges' window on
  the summit falls after the solo; on the whole take TuneJury without the brief +0.11, the rest level.

## 2026-11-19, night: a band's valley keeps time; a light band goes up a gear; a fiddle's solo sings lower

- **A walking band's valley keeps time** (handbook 4.5, `orchestra.VALLEY_KEEPS_TIME`): the closed hat on the beat
  and the bass drum on the bar under the single player, and from the valley's second half the side stick on the
  backbeat. The drummer had stopped for the whole valley, and the judges scored Knight's valleys lowest of all its
  parts (TuneJury 0.36 with no brief, Audiobox's enjoyment 6.34). On the two takes heard before and after, the
  valley with no brief went +0.08 to +1.05 (Sea Raiders V) and +0.40 to +0.87 (Lazy River Swing V), with the brief
  +0.28 to +0.59 and +0.26 to +0.39, its enjoyment up 0.35 and 0.09: the best-liked part of Sea Raiders where it
  had been among the weakest.
- **A light band's long arrival goes up a gear** (handbook 4.9, `orchestra.LIGHT_GEARS`, `Take.band_geared`): every
  second eight-bar phrase of an arrival of sixteen bars or more, the riff up the neck an octave and the other figure
  with it. Sea Raiders V's rhythm had played the same notes in every eight bars of its 40-bar arrival, Anchor Dog V's
  and Lazy River Swing V's the same; the meter no longer finds the arrival one colour. The judges: the arrival level
  or a little up.
- **A fiddle's or a mandolin's solo sings below its top** (handbook 4.10, `orchestra.SOLO_TOP`): a solo climbs an
  octave and a note over where the tune begins, and a fiddle's tune begins high; Lazy River Swing V's fiddle solo
  sat F5 to C7, now F4 to C6 (E6 the fiddle's top, D6 the mandolin's). Its summit: TuneJury +0.40 to +0.46 with the
  brief, +0.71 to +0.86 without.
- The whole takes: TuneJury with no brief +0.20 (Sea Raiders V) and +0.11 (Lazy River Swing V), SongEval and
  Audiobox level. Every walking band take is made again for it (the ledger).
- **The gear reaches a riff that is the second figure** (22:50): a riff goes up the neck only by its `up`, and the
  second figure's raise had come as the plain raise a riff ignores, so where the riff was the arrival's second
  figure it stayed put (Kinsman's Ballad VI's rhythm guitar 53 in every phrase). Now it climbs with the rest.

## 2026-11-19, night: an organ's bass on its pedals; House's rise heard with a pulse

- **No bass line is centred above A2** (handbook 3.6, `orchestra.BASS_TOP`): a bass line was centred on its
  instrument's home less 5, and an organ's home is middle C and a harp's E4, where they play as a pad and a
  pluck. Stained Glass Choir's organ played its bass A2 to F#4 around A3, and the desk raised it 8.9 dB to its
  place (7 dB over the liked stems in the mids, 16 at the top); Starlit Glade's harp sat around E4. Now an
  organ plays its bass on the pedals and a harp on its low strings (the cathedral's organ around D3). The
  judges, the same take before and after: TuneJury up with the brief and without (+0.11, +0.12) and in nearly
  every part (the valley with no brief −0.47 to −0.06), Audiobox a little up, SongEval a little down (coherence
  −0.16) on the one pair. The cathedral's, the moonwell's and the elven hymn's odd takes are made again for it.
- **House's rise was heard with a pulse and left as it was** (handbook 5.5, `house.RISE_PULSE`, off): the hats
  going on through the rise, the build eight bars with the sweep. On two takes the House brief edged up in all
  eight rises and SongEval rose on one, but Audiobox's enjoyment fell in all eight (−0.28 on average); a quieter
  pulse, the closed hat alone, is the next to try.

## 2026-11-19, evening: the drummer's ride turns to the hat

- **A band's groove that keeps time on the ride turns to the closed hat** for its second sixteen bars of a
  theme (handbook 4.8, `orchestra.TURNS_TO_HAT`): it had had no turn at all. (In the fights the meter still
  hears the drums one colour 40 bars: their grooves turn from the hat to the ride, which the meter cannot
  tell apart; the ear can. Measured on the drum stem alone, Fury Cry IV's open hat, ride and closed hat sit
  within 1 dB of each other in its top, which is all the meter's colour hears: they differ in how they ring.)
- The first Knight takes on 066bbfc: the tune 2.0 dB over the rhythm guitar in the first theme (Blood
  Machine, Lance Cry), the solo needing no lift over the comping guitar. House's second take, the first with
  its theme singing: SongEval memorability 3.00, Knight's own level.

## 2026-11-19, afternoon: the band's tune on top; the guitar comps under the solo; House's theme sings

- **A band's tune stands 2 dB over its rhythm guitars wherever it sings** (handbook 4.1, `build.TUNE_LIFT`):
  measured across all 144 Knight takes it sat level with them in the first theme (median −0.4 dB), the lead's
  place being set where the twin guitars play the theme together at the summit. Each part of the story but the
  open and the solo is lifted until the tune stands over, at most 5 dB; King's Oath: 2.3 dB in the first
  theme, 3.8 at the arrival, 5 in the valley. The judges, against the same take without it: SongEval up a
  little on all four (coherence +0.07), the rest even.
- **Under a solo the rhythm guitar comps** (handbook 4.10, `orchestra.SOLO_COMP`): the chord on the bar's
  first beat, the muted string after it, no fills; on Tiger Stomp 87 chord notes under the solo where the
  riff and its fills had 189. The meter had the guitar one colour 34 to 50 bars from the summit on in three
  of the day's four new heavy takes.
- **House's theme sings from its fifth bar** (handbook 5.4, `house.THEME_SINGS`): the tune's opening phrases
  every four bars, softly, where the theme had been groove alone for its first half (18 bars of 32 with the
  tune, from 12).

## 2026-11-19, afternoon: House's riffs are cells

"your house suck", "remember to study house on the loop with the same scrutiny".

- **A House riff is a cell** of three or four notes of the chord in an order drawn for the tune (no
  note twice running, three at least, within about an octave), said over the riff's rhythm again and
  again, the same shape on each chord's own notes (handbook 5.4, `house.RIFF_CELLS`). Studied bar by
  bar, House's grooves were sound (the bass off the beat, the clap on two and four, the kick's pump)
  but half of every riff's notes were the note before, on three or four pitches: F F F F A A A A A.
  Now F5 F4 D4 (The Forge at Rest I), a high G over B and D (Canopy I). The judges heard the two demos
  as before (SongEval within its noise on both): House's lead plays its hook only every four bars from
  halfway through a theme, which they hear most of. The next House levers are being tried: the
  tempo (every House song is 110 BPM) and how much of a theme the hook sings.
- Every House take is studied as the band's are: its hook counted (notes, pitches, the note before),
  the judges, the meter.

## 2026-11-19, afternoon: solos in most songs, each its own and moving; each writer its own draws

"most songs should have solos", "and they should be original each time", "i think you need the solos to
do some flange shit like move a little".

- **Whoever leads the band's summit takes the solo** (handbook 4.10): the fiddle, the mandolin, the
  harmonica and the whistle as well as the lead guitar. A summit of the theme and a half has room for
  one, and where the theme is eight bars the solo takes two of its turns, sixteen bars. 142 of the
  plan's 144 band takes have one, where 44 of the 50 lead-guitar songs and none of the 22 others had.
  `orchestra.MOST_SOLOS` takes it back.
- **Each solo is its own**: three figures drawn from ten (four new: octaves, the echo, the push in
  threes against the beat, the slide), one of them at least a riff of quick notes; where they fall
  among its sentences, four ways; each figure its own way (in threes or fours, down or up, a step or a
  third...); the call's own rhythm. No two of the 142 are the same. `orchestra.ORIGINAL_SOLOS`.
- **A flanger sweeps under every solo, a little**: in time, one, two or four bars a sweep, opening a
  half again at the peak. Never rocked by hand nor laid on every note (the wah of 18 November was
  "all wammy no chill"). `orchestra.SOLO_FLANGER`.
- **The lead's answers sing the first theme's opening**, quick, into its next phrase; and **the riff
  waits** where its move would strike a chord a semitone from the note the lead holds (handbook 4.3).
- **Each writer draws on its own** (`Take.own`): the rhythm guitar, the drum cycles and each
  instrument's place had drawn from the lead's generator after it, so that a change to the close drew
  every later riff and groove of a take anew, and a change's before and after were two takes (two
  King's Oath demos with the same first two minutes on paper came back 0.08 apart on SongEval). The
  tunes stay as they were; every take's riff and grooves are drawn once more, and from now on a switch
  turned in one part changes that part alone.
- **The band kits' top opened** 3.5 dB from 5 kHz: the cymbals 3.7 dB under the liked drum stems, and
  the drummer's turns from the hat to the ride too quiet to hear (handbook 7.7).
- **The judges**: the watch judges the newest take first; the report counts a fall only on two takes or
  by twice the judge's noise, and keeps what answered a target (the riff moves' falls are within it).

## 2026-11-19, midday: the bass's break, the solo's second round

"angus solo sounds pretty good iterate on those"; "do bass solos too"; "do that on more than one song".

- **The bass leads the band back in after the valley**: the first four bars of a heavy band's climb
  (eight in a long one) are the bass alone over light drums, its riff over each bar's root, an octave
  leap, the octave pumped, and a run up into the band's entry (handbook 4.9). `orchestra.BASS_SOLO`.
- **The solo's middle is three of Angus's figures**, from six: the repeated note, the run down in
  threes, the trill, the double stops, and now the cascade (triplets down from the top) and the pedal
  lick (a high note picked over a falling line).

## 2026-11-19, midday: a rock band's ending

- **A heavy band's close ends as a rock band ends**: the riff drives on through the close, then the
  stop (one chord with the crash), the chord ringing while the drummer rolls around the toms, and the
  last chord together (handbook 4.9). The first pass worked on a judge's target: the close scored
  lowest of the nine parts in every band song. On King's Oath the close went from +0.09 to +0.45 on
  TuneJury (the song +0.29 to +0.32), SongEval and Audiobox within their noise. `orchestra.ROCK_ENDING`
  takes it back.
- **The judges' next target**: with the riff moves and the answers (late morning) King's Oath fell
  just past SongEval's noise on musicality (3.19 to 3.08), coherence (3.50 to 3.41) and clarity
  (3.07 to 2.97): too many figures that are not one idea, the lever is variations of one.

## 2026-11-19, late morning: riffs that move, a lead that answers

"still need more complex leads and riffs"; "looks like your scores went down in some places put into
the loop ways to work on each score with each pass"; "add some of the judge stuff to the readme".

- **Each band take's riff moves its own way inside the bar**: up to the fourth's chord over the root
  (I to IV), down to the flat seventh's at the bar's end, a pedal on the low root between the chords,
  or a push on the last off-beat (handbook 4.3).
- **The second turn is a variation of the first**: the judges' coherence had fallen on King's Oath
  with two unrelated turns.
- **The lead answers itself**: every other long note of the tune, the breath before the next phrase
  takes a quick run of the blues scale into it (handbook 4.10).
- **Every score has its levers, and each pass works on one** (`tools/judges_report.py`): the scores
  that fell after a change, the part of the story each falls lowest in, and the levers that answer
  each (README, "How the songs are judged").

## 2026-11-19, morning: the boredom meter hears the cymbals

- **The meter's colour has a top band of its own**: the share of each bar above 4 kHz, so a drummer's
  turn from the hat to the ride under a kick on every beat is heard (House's Moonwell I: 44 bars of
  one colour before, 16 after). A heavy band's cymbal turns still move its top under 3 dB: too quiet
  in the mix to tell apart, a thing for the desk.

## 2026-11-19, morning: Warcraft's long moments go up a gear

- **An orchestra's arrival or summit of sixteen bars or more goes up a gear every second phrase**: the
  accompaniment an octave up, the lines over the pad given to the horns an octave lower, the drums
  a step busier and the cymbal twice
  as often, then back for the next phrase (handbook 3.4). The meter had heard Warcraft's summits keep
  one colour for 16 to 24 bars in the drums, the accompaniment and the texture. `orchestra.GEARS`
  switches it off.

## 2026-11-19, morning: the solo riffs like Angus

"couldnt you do more complex riffs in the solo part like angus".

- **The solo's middle riffs**: two of Angus Young's figures drawn for each solo (the repeated note
  picked against the one under it, the run down in threes, the hammer-on trill, Chuck Berry's double
  stops), a sung sentence between them, then the quick run to the peak. The call, the peak and the
  way home stay sung, with a breath after every sentence (handbook 4.10). `orchestra.ANGUS` takes it
  back to the sung solo alone.

## 2026-11-19, morning: three judges in the loop

"find out if there are packages python or otherwise that are somehow subjective about music sounding
good for a genre"; "use the best 3 and use the output to improve the songs"; "add the judges to the
readme and other documentation and guides add it to the recursive loop for all genres".

- **Three judges that listen** (`tools/judges.py`): TuneJury, an open reward model that predicts how
  much a listener would prefer a piece of instrumental music against a brief, each style against its
  own; SongEval's musicality, memorability, coherence and clarity of structure; and Audiobox
  Aesthetics' enjoyment and production quality. Each part of a song's story is judged on its own, at one
  level. `--watch` judges every take as it is made, in every style, into `var/passes/judged3.jsonl`.
  They run on this machine; no audio leaves it. Voters and pointers, never targets (handbook 7.7,
  README, plan).

## 2026-11-19, morning: the band's own licks

"hearing that same guitar riff climb in too many knight songs"; "cant you study acdc and do different
licks".

- **Every band take answers its riff with fills of its own**: until now every band song played the
  same walk up to the fifth (b3, 4, b5, 5) at the end of every fourth bar of its riff and the same run
  down at every second, about 32 times a song. From lessons on Malcolm's and Angus Young's playing,
  each take now draws its answer and two turns, used in turn, from pentatonic and blues runs mostly
  falling into the chord, bright major-pentatonic runs in the major keys, the minor third hammered to
  the major, double stops, chords struck on the offbeats, the flat seventh's chord as a turn, or no
  fill at all, the chord left to ring (handbook 4.3). 160 different sets across 167 band takes; the
  old walk-up is gone. `orchestra.OWN_LICKS` brings the old ones back.
- **The long build's climb is one way among three**: a take climbs (as written this morning), drives
  (the muted string on every eighth under the riff, the bass's octaves) or plays on as written, drawn
  for each take, so the climb is not in every song.

## 2026-11-19, morning: better takes while the drive is full

"Since the drive is almost full focus the day on making music better with new takes and renders";
"Clean up any old messes".

- **A heavy band's long rise climbs**: where a rise holds one chord nine bars or more, the second
  half of it has the riff an octave up the neck over the muted string still chugging low, and the
  bass pumping its octaves; in the chord's last bar the bass runs by step into the next one, up where
  the chords rise and down where they step down. The arrival comes in on the low riff (handbook 4.9).
  The meter had found Warlord Fury's bass on one note and Lightning Runner's riff unchanged for 17
  bars of their builds. `orchestra.CLIMBS` switches it off. 22 of the 36 heavy band families have
  such a rise.
- **A heavy band's second theme opens out on the drums, and its long moments dig in**: under the
  second theme, as the guitars ring, the drummer keeps time on the open hat, then on the ride; from
  bar 16 of an arrival or summit of 24 bars or more the crash comes every other bar over the ride's
  bell and the bass pumps its octaves (handbook 4.9). King's Oath and Banner Oath, made again with all
  of the night's changes, still had drums of one colour for 34 to 68 bars and a 32-bar summit's bass
  on the same eighths. `orchestra.OPENS_OUT` and `orchestra.DIGS_IN` switch them off.
- The days' renders make the staged songs again with what the writer and the desk know now (the
  ledger's 681 takes, Knight Rock first, then House and Warcraft); new takes wait until the 8 TB
  drive is in.

## 2026-11-18, evening: guitar solos

"i want fucking guitar solos in my knight rock, study eddie vedder and pearl jam"; "make me one and
show me".

- **A band's lead guitar takes a solo at the summit**, sung rather than shredded: where the summit
  states its theme more than once, the first time round is the lead guitar alone over the band, then
  the theme with the twin guitars. The first version (heard in the game at 21:55) was runs and grace
  note "bends" under a wah rocked through the whole summit: "all wammy no chill", "thats not a guitar
  solo thats a solo effect track", "do better". Now: two-bar sentences with a breath between them,
  the tune's opening as its first words, notes held over the chords, a double stop or two, one
  short run, the peak held near the end and the key note last, in the key's own pentatonic, high on
  the neck, with a tape echo and no pedal, 5 dB over the band (handbook 4.10). `orchestra.SOLOS`
  switches it off.
- **A long opening's bass goes with its chords**: where an opening of 16 bars or more leaves the key
  chord, the held key note moves to that chord's root and back (Gull's Edge's basses had held one note
  27 bars of its 28-bar opening, under its flat-seventh chords as well).
- **A House theme after a drop does not play the drop's groove**: each section counted its sixteen
  bars from its own start, so the theme after a drop began on the drop's hats and percussion (Ambush
  III: the drums the same 32 bars). It now begins on the other figure, and the change lands where the
  drop ends.
- **House's lead is ridden, not turned down**: the desk set each channel by the drop but never let
  another part stand more than 3 dB over its place, so a lead loud in its rises was turned down whole
  and its drop buried (Blades III: the riff 15 dB under its rises). The lead now stands at its place at
  the drop, and only a part that would stand more than 3 dB over it is ridden down, on the lead's own
  volume envelope (`club.ridden`). The chords and stabs (the rhythm channel) are ridden the same way
  (Blades III's were 5 dB louder outside its drops).
- **House's bigger lead voice plays the drops**: a lead's main voice played the drops and the next
  in its palette the quiet places, so a take that drew the hollow square had the seven-saw super in its
  themes and the square at its drops (Hammerfall III: the lead 12 dB louder outside the drop than in
  it). Of the two, the bigger now plays the drops (`house.LEAD_WEIGHT`).
- **House's hats thin as the close begins**: two strokes and an open hat, the first of the band to
  leave; the drop's groove had run on into the close for 20 bars (Mirage I and III).
- **A solo is measured against the rhythm guitars where it plays**, and brought up until it stands
  1.5 dB over them, on the lead stem's own volume envelope in REAPER's mix (Barnyard Jamboree's had
  come out under them: a light band's theme after its solo is played by a fiddle and the twin
  guitars too). `tools/lift_solos.py` does it to a staged take without making it again.
- **The lead is leveled where the summit has no solo**: the desk brings each channel to its place by
  its loudness at the summit; with the solo there, its lift turned the whole lead channel down and the
  solo came out level with the rhythm guitars. Now the lead is measured over the summit after its
  solo, so the solo stands over the band.
- **A part can stand louder than its instrument**: a part's `gain db` setting turns every track that
  plays it up or down by that much (the solo's lift).
- **A heavy band's second theme rings**: the rhythm guitar strikes each chord once and holds it under
  the second theme's singer, and the riff comes back with the rise. The boredom meter had found its
  rhythm guitar one colour through both themes (Free Blades 64 bars, Bastion March 42): a riff and a
  strum on one distorted guitar sound the same. `orchestra.RING_SECOND` switches it off.
- **A song asked for by name, once** ("and then let me restart the player and make sure it plays some
  how this time as a one off"): the player's address can name a track and where to begin
  (`/player?cue=knight/<family>/<take>&at=climb`). When the music begins, that track plays from there
  with every part from its own take (a solo is one take's, where the takes of a family otherwise lend
  each other parts), and on to its end. A track the bucket lacks is said on the page.

## 2026-11-18, afternoon: the pedals on; drums, rises and basses that move

"k keep going"; "some of the instruments get boring figure out how to get more especially in house";
"Rain on the Roofs I is okay i wish i could hear more of that saw synths top end".

- **The band's 1970s pedals and the orchestra's moving effects are on** in every new take (the demos
  were heard). Each is still a switch (`orchestra.BAND_PEDALS`, `ORCHESTRA_MARKS`).
- **House's saw lead keeps its top**: only its very top is eased now (2 dB above 7 kHz), and the
  tune's filter opens further than the band's.
- **A band's long rise opens**: the rhythm guitar's wah is held at the heel as a rise of 16 bars or
  more begins and is brought by hand to the toe by its end, then let go so the moment comes in open.
- **A band's drummer turns the cymbal** every sixteen bars of a theme: the hat, then the ride. A groove
  on the toms takes the ride softly over it. At a heavy band's long moment the drummer rides out its
  second sixteen bars on the ride's bell.
- **House's bass grows harsher through a long drop**: halfway through every drop of 32 bars or more, a
  harsher twin plays the bass's own notes, coming in over eight bars (deadmau5's "Turning Point").
- **House's organ chords are a drawbar organ**: Surge's House Organ, loudest two octaves over its
  note, had put Banners I's chords 23 to 34 dB over the liked at the top. Of ten organs played in its
  own chords, the LinnStrument set's Drawbar Organ 1 came nearest the liked and in tune. The House
  Organ stays for the organ bass.
- **Only the drop's big synths keep the open top**: a calm piece's sung melody and the quiet riff's
  pluck have the gentler top again (an inn's tune had stood 20 dB over the liked leads there).
- **The chords' roll climbs to the drop and no higher**: in the last two bars of a rise each stroke is
  softer as they come faster, swelling across the bar. A calm piece has no roll into its moment, as
  designed (Cold Stars I's bell had rung 6 dB over its own drop).
- **A storm's rain falls under the full band**: hard in the opening, the rises and the close, softer
  in the themes and drops. Over a bright pad it had covered the music (Thunderhead I's texture centred
  at 4.8 kHz; now 1.8, the liked 0.4).
- **A wind player breathes**: a harmonica, the English horn's drone or an accordion no longer holds a
  chord for a whole section as an organ would (Moonshine Blues: a minute on one breath). A long note is
  played as breaths of whole bars, with half a beat to breathe before each bar line.
- **A long opening opens on a wah**: the guitar that carries its riff (a heavy band's lone guitar, or
  the rhythm guitar where the band opens together) is dry for the first half, then the wah opens by hand
  until the band comes in (Cobra Fever's riff had gone 20 bars without a change, Hammer Thunder's 16).
- **A light band's clean guitar shimmers**: where it is the band's whole accompaniment (Lantern Walk had
  no effect at all), the vibe comes in with the second theme and stays through the moments.
- **A play book** ("make a db so nightly bucket builds dont reset our playlist"): every play, love and
  ban also goes into `var/plays.sqlite3`, part by part by where each sits in its track, and every bucket
  takes back what the book has for it when it is loaded or built (`freerock/playbook.py`,
  `Bucket.sync_book`). Nothing a build does resets what has been heard.
- **A whole bucket build keeps what was played, loved and banned** ("make sure whats played is marked
  as played"): it had put every part back at no plays, so the player took them all for new (the
  morning's build had forgotten the night before's), and a love or a ban would have gone the same way.
  Each part now takes back its plays, love and ban by where it sits in its track
  (`pieces.marks_of`, `restore_marks`).
- **A judge that listens** ("find more music judging packages, that will rate a song"): Meta's
  Audiobox Aesthetics scores a take's enjoyment and production quality, whole and part by part
  (`tools/judge.py`), on this machine. It is a gate and a pointer for the sound, not a target.
- All found by the boredom meter (`tools/boredom.py`): a battle piece's rhythm guitar had one colour
  through a 36-bar rise, its drums one groove through a 40-bar theme and 18 bars of its last moment,
  and Moonwell's bass one colour through 44 bars of its last drop. The handbook has the lesson that a
  part can change its notes and still sound the same.

## 2026-11-18, midday: House's lead a riff, its synths bigger; no reed whining in a valley

"still some boring sounds in house, somethings got better the lead is still lame"; "the sounds just need
to be bigger somehow it sounds hollow and generic in the synths".

- **House's lead is a riff**: cells of three sixteenths resolved by two eighths, every note on the chord,
  as a progressive house hook is written. It's a pluck where the track is quiet and a big synth at the
  drops, chosen by each take. Its echo is thrown up on the last note of every four-bar phrase, and in a
  drop's second half a phaser turns on it and a second synth joins an octave up. The calm moments still
  sing their melodies.
- **Bigger synths**: the pads, chords and leads keep their body (cut from 110, 80 and 85 Hz, where they
  had been cut from 200, 110 and 120) and are spread wider: the lead has 2.5 dB more body and about 6 dB
  more width. Bigger Surge XT patches are on a page to choose from by ear.
- **A tape echo among the pedals** (`studio/jsfx/pedals`), its send thrown up by the sheet's marks.
- **No reed whining in a valley.** A valley's drone is no longer held by a reed (the english horn, a
  bagpipe, an accordion, a harmonica): it goes to the organ or the strings, and the english horn's pipe
  drone plays as low as the instrument does. King's Oath's valley drone went from 9 dB over the tune to
  2 under, with 17 dB less whine ("sometimes when one synth stays in when youre sitting its whiny").
- The plan has the study of judges and the rules of the nightly loop (gates, voters, the boredom meter,
  when a take may replace another, Sky's blind comparison), the better performances to come, and two
  licences for Sky to settle.

## 2026-11-18, late morning: every track gets its own music sheet; effects the music asks for

"the music sheet should be a separate concept and asset for every track, and updating it should be the
golden rule, you are a musician were working on music.... the rest is plumbing"; "the music itself
should denote the effects it shouldnt be standard"; "guitars should have effects in the 70s bro".

- **The music sheet** (`score.Sheet`).
  - Every new take is written down whole and kept beside its recordings as `sheet.json`: its form and
    keys, every part's notes, swells and effect marks, who plays each part, and its history of
    revisions with why. The revisions it replaces stay beside it.
  - The writers make the first draft (`build.write`, `club.write`); the desk only performs a sheet
    (`build.perform`, `club.perform`). Making a song better means revising its sheet and performing it
    again.
  - Performed from its sheet, a take makes exactly the REAPER project it did before (shown on three
    takes of both styles, and read back from the file).
  - `python -m freerock.studio.sheet show` lays a sheet out as a part chart, and `perform` plays it
    again.
- **Effects marked by the music.** A part's effect marks are where its own notes ask for them, never
  one rule for every piece.
  - The band's guitars, as a 1970s player works his pedals: a jet flanged by hand across a chord held
    into an arrival, a wah rocked at the pace of a running solo, a cry across a long held note, a vibe
    on a clean guitar ringing in the valley, a phaser on strummed chords where a passage comes back.
    Riffs and chugs stay dry, as on the records. Waiting on the ear before the lanes use them.
  - The studio's own REAPER effects play the marks (`studio/jsfx/pedals`: wah, phaser and flanger, in
    time with the song or swept by hand; `studio/jsfx/sweep`: a resonant low-pass and a high-pass).
    REAPER's bundled phaser starts its sweep again whenever a setting moves.
- **House, from a study of how the records are made** ("too much high hat and not enough dynamic
  sound", "study top dj techniques like deadmau5 and daft punk", "this is boring generic crap"):
  - Each part's filter follows its own notes' brightness, where four fixed cuts had stood: the theme
    darker than the drop, and the breakdown shut down dark. The chords' fixed top, which kept a drop
    as dark as its theme, gave way to it.
  - The sub leaves for each rise and the breakdown (26 dB down there, was 9), the last seven beats of
    a rise are thinned from the bottom, and everything comes back on the drop's first beat.
  - The hats are off the clap's bright chain and on a line of their own: high-passed, dry, 3 dB further
    under the kick, with the sixteenths between the eighths only at a drop.
  - The pump is deeper at a drop (the sub 14 dB, the pads 9) and swells back into the off-beat.
  - Held until its demo passes.
- **The songwriting handbook** opens with the sheet: what it is, how to read, revise and perform one,
  how effects are marked, and what was learned. The nightly loop works on sheets and writes what it
  learns there.

## 2026-11-18, morning: every style on the same ground, a real accordion, a bagpipe chosen by ear

"make sure all our new location, song switch, signal stuff, persists across all genres"; "new horn
sounds better"; "move re-rendering to the end when the drives are full".

- **Ground for every piece.** The player prefers the piece written for the ground underfoot (woods,
  water, heights, ruins...), but 23 Knight Rock characters, 24 Warcraft ones and every House family
  named none. Now all of them do (`orchestra.SETTINGS_OF`, `house.ground`), and the tests hold it.
- **A real accordion**: TinySOL's, every semitone from A1 at three strengths, where a harmonica had
  stood in, stretched below its range. In the Warcraft tavern its pad, 10 to 19 dB over the liked
  stems from 1.8 to 7 kHz, came to between 3 over and 7 under, and the reedy whine went.
- **The bagpipe, by ear.** FreePats' chanter was set aside by its numbers, then heard against
  MuseScore's english horn at one loudness, and the ear chose it: it plays the highland reel's and
  the stone circle's tunes, while a held drone stays the english horn.
- **House's clap and snare knock harder**: 3 dB more at 900 Hz, where each take was 3 to 6 dB short.
- **Effects over time** ("yes you need effects over time"): the desk can move any effect's setting
  through a piece (`desk.automated`, `desk.sweep`), a filter opening into a drop or closing in a
  breakdown; a resonant low-pass opened over ten seconds took a string chord from 680 to 2160 Hz.
- **Knight Rock's towns, a second boss and a battleground**: market square (a light shuffle for any
  town), royal march (for the great cities), warlord (the orc and troll lords) and banner war.
- **Soft war drums for the slower light walks** ("i hope you have been working on those war drums"):
  lighter walking music busy from 0.35 (a snowfall, a mirage, a frozen lake, a desert shrine, the ice
  fields) has them too; dances and the most delicate pieces still go without.
- **New music first, re-renders last.** Until the drive is full the nights make new takes, and each
  change to the writer or the desk goes into the re-render ledger (`tools/rerender_ledger.py`: when
  it came, what it does, which pieces it touches, and every take that still lacks it).
- `tools/new_songs.py` puts the newest songs on one page ("show me the listener with new house
  songs"), and `docs/plan.md` is written again, with how every style is to get better night by night
  once the drive is full ("good iteration, keep that up on every genre").

## 2026-11-18, small hours: more for the moments, rowdy inns, the new rules on a made-up evening

- **More for Knight Rock's moments and Warcraft's storms.** Now that inns, camps, caves and storms
  change the song, Knight Rock's one character for each would have come round and round: barroom
  blues, dwarf hall, road camp, glow cave, low tunnel, midnight ride and downpour run join them.
  Warcraft's fields, jungles, marshes, deserts and haunted woods get storms of their own (field
  storm, monsoon, witch storm). New characters are named last, so no family already made changes.
- **A rowdy inn walks**: a busy inn's music (the tavern, the drinking song, dwarf hall...) keeps its
  opening and middle present, as walking music does; a drinking hall's demo had opened at -38 dB.
- **The new rules on a made-up evening** (`tools/soak.py`): a long ride at full tilt no longer
  changes the song, only a rain storm that has set in does; a song that ends early is followed by
  another from its opening; a cave's song no longer follows you out.
- **No tuba under a rock band**: the low brass the desk lays under an orchestra's moments had
  doubled the band's bass, 8 to 15 dB over the liked stems. The sub at the moments stays.
- **The snow's accompaniment given a middle**: all celesta and glockenspiel, it was 21 dB short
  through the middle, so the ice and snow pieces play pizzicato for the glockenspiel and the frost
  camp a guitar. The celesta stays, for the sparkle.
- **Hillsbrad Foothills is a contested border**, not a gentle place; a test pins the light zones.

## 2026-11-17, evening: whole songs, changed only by big changes of place; harder and darker

"fights shouldnt start new songs"; "for the whole songs to play, for the best song to be chosen
based on the place, and for major place changes to shift the songs"; "the warcraft songs are too
light go a lil darker sometimes"; "go a little harder this is not world of fairy craft".

- **A song plays whole.** Only a new zone (after 15 s; held on a flight path), going into or out of
  an inn, a camp, a cave, a town or a battleground, a storm setting in, or a dungeon's boss changes
  it; a subzone, nightfall or the ground never does. A fight drives the song on to its own rise.
- **Which song comes next**: the moment's own music first, then the kind of land, light and heavy
  one for one, then the round ("for us to hear new songs every night and it not go back to those old
  ones until it finally goes back around"): never heard first, then the one heard longest ago,
  remembered for 60 days. The hour, the weather and the ground choose among those.
- **Sitting is soft and dark, not whiny** ("sometimes when one synth stays in when youre sitting its
  whiny and annoying mix better"): standing still closes the top of the music, more after 15 s; the
  quiet middle's pad goes under the tune, where a band's drone had stood 9 to 11 dB over everything;
  House keeps its bass and some drums under the synths.
- **Heavier, in every style** ("just a bit light and wimpy in general", "dont hear much war drums"):
  a light place hears the nearest heavy piece every other track; lively lighter walking music has
  soft war drums; every desk brings the drums and bass nearer; light pads sit three semitones up,
  not five; four country pieces trade celesta and glockenspiel for mandolin and guitar.
- **More Knight Rock for the hills and fields** ("feel like i hear the same knight rock one over and
  over"): hill country and harvest boogie, light; iron vow and free company, heavy.

## 2026-11-17, afternoon: House's sounds made again, more camps and bosses, three new kinds of place

"your house sounds cheesy bro more effects or something"; "keep cranking on warcraft we want lots of
options of inns camping, caves dungeons and just a not repetative experienxe"; "tonight make more
types or categories of places".

- **House's sounds.** A third pass against the liked stems closed the tops of the pads, risers,
  chords and bass, with a darker hall than the orchestra's; then 38 Surge XT patches were auditioned
  alone: new leads (Oberheim Dreams, Prophet VS, Moogy Saw, Crisp PWM), plucks and pads, synths for
  the tunes the pan flute and marimba sang, tape, chorus, slow phasers, longer echoes.
- **More camps and dungeon bosses**: a camp for each sort of country, one line over a drone
  (shepherds rest, fen fire, oasis embers, crows rest), and two bosses (deep tide, fallen crusade)
  for the kinds that had only the titan's.
- **Tops taken down where they were bright**: brass stabs, tubular bells, xylophone, harpsichord, a
  tavern's banjo. Knight Rock's texture and lead fall away at the top as a guitar's cabinet does
  (the liked band stems are dark), keeping the guitar's bite at 1 to 3 kHz.
- **One pass at each take** ("just do one adversarial pass instead of 3"): every take is studied
  once, and what is found goes into the writer or the desk for the pieces still to come.
- **Three new kinds of place**, each with music of its own: the marsh (the Wetlands, Swamp of
  Sorrows, Dustwallow), the coast (harbours, bays, isles) and the frozen snowfields (Dun Morogh,
  Alterac, Winterspring). Warcraft has 23 new characters for them (bog lights, sea breeze, the
  lighthouse, frog chorus, aurora, sailors rest, tide cave, frost wyrm, whiteout...), Knight Rock
  three (bayou boogie, sea dog, frost hammer), House nine families.

## 2026-11-17, morning: camping, the signals put right, lossless, a handbook, public

"camping should get its own tunes"; "switch it all back to flac"; "make sure we can play tonight
even without re-renders".

- **Camping has music of its own.** 45 s still out of doors, not in a fight, a town or a dungeon,
  nor on a flight path, is a camp: waiting on a spawn, a rare or a friend. Written for all three
  styles (the watchfire, still hunt and uneasy vigil; a campfire band; three House camps).
- **The signals put right**: a flight path never lingers; a rare is an elite in a fight too; a
  smaller moment no longer cuts a bigger one short; a storm ends after 20 s of light rain; snow,
  sandstorm and night are for out of doors; a death in a battleground no longer runs its music down.
- **House plays as loud as it is written.** Surge's patches play a note alike however hard it is
  struck, so each synth voice rides its level four bars at a time, by its loudest note. The tunes go
  a fifth lower (a house hook sits in the middle), and a sine sub plays the basses' notes.
- **Knight Rock's fights break down in their valley**: the riff rests under the clean guitar, the
  drummer keeps time on the cymbal, and the groove comes back with a fill into the climb.
- **Everything lossless.** After one night of MP3, staged takes are 24-bit FLAC, buckets and
  listening pages 16-bit FLAC, and MuseScore's performances 24-bit FLAC (`tools/muse_flac.py`).
- **Playing comes first**: a bucket is rebuilt only with the game off, so the music never waits.
- **The papers**: `docs/signals-and-channels.md` (how the game's signals move the five channels),
  the songwriting handbook (`docs/songwriting.md`), a README that tells FreeRock whole with pictures
  drawn from the real code and four short samples, the MIT licence, and the repository public.

## 2026-11-17, small hours: an orchestra that moves, the band's craft, House in two waves, the mix

"get everything out of muse"; "make sure the individual stem tracks are interesting enough";
"remember to use reaper and plugins for effects and mixing".

- **The orchestra moves as one does**, held against 72 movements of the public-domain repertoire
  (`tools/orchestra_study.py`): the bass moves through the chords, the pad's inner voices move, the
  first theme's third statement is a question from one player and an answer from another, and the
  theme's third time round at the moments is decorated.
- **The rest of Muse Sounds**: Muse Percussion (taikos, tam-tam, mark tree, field drum, rolls) with
  pickups and fills; the contrabassoon under grim music, the contrabass flute in glowing caves, the
  E-flat clarinet in dances, handchimes and the dream piano at night, the full choir for bosses.
- **The band**: the riff answers its chords with licks; the bass leads into each change; the drums
  fill every other phrase. A heavy band opens on one guitar alone and its valley's tune is the clean
  guitar's, so its pieces swing 17 to 20 dB from quietest to loudest, where they swung 8.
- **House in two waves**: open, theme, rise, drop; a breakdown (no kick, the bass one long note to a
  bar), a rise, the last drop, the close. House has towns and battlegrounds too, and its air
  (sweeps, wind, sea, rain, fire, crickets) is played in REAPER by the studio's own instrument.
- **The last of the mix in REAPER** (`mix.rpp`): each channel's stem on its own track, its fader
  where it was measured to go and the story's ride as its volume envelope; no channel so far up that
  another part goes more than 3 dB over it; every instrument measured before anything renders.

## 2026-11-16, night: more Warcraft, fuller pieces, towns, battlegrounds, caves, inns and the night

"need more variety in warcraft first"; "not enough instruments in each track"; "like whenever in an
alliance base should be a family of songs"; "night should feel like night".

- **Fourteen new kinds of Warcraft piece** (a shadowed wood, a border keep, barrow kings, a night
  market...), with new voices: piano, bass flute, bass clarinet, handbells and euphonium.
- **Fuller writing**: both themes' figures where the music grows, a slower line under the theme, the
  bass doubled an octave away, a second strong player at the moments. The opening, valley and close
  stay bare, so a piece swells from three players at the opening to eight to eighteen at the
  moments, each crowned by its kind of place.
- **Heard by family** ("been hearing the same thing over and over"): the player had counted each
  take of a family as a song of its own. Now a family counts as one, and the page keeps the count.
- **Towns and battlegrounds have music of their own**, a battleground's held through fights and
  deaths; nine new caves, five new inns, two more bosses.
- **Ground** ("granularity in locations on all the kinds"): woods, water, heights, fields, wastes,
  ruins, road, settlement, fort, sacred, graves or works, read from a place's name or its zone's;
  seventeen new characters fill the gaps of kind, ground and light.
- **Night is a place of its own**, darker, softer and hushed, with nine more night pieces; standing
  still quiets every channel, more after a while.
- **More dynamic** ("rewrite all music to be more dynamic"): pianissimo to fortissimo, and gentler
  buses. `tools/study.py` measures a set's swing and `tools/score_view.py` engraves a take's score.
- **Knight Rock's lead plays the blues**, and a heavy band's big moments open on a stop.
- **House gets a desk** (`studio/club.py`; "figure out how to make house music not suck"): its notes
  played in REAPER on Surge XT, Muse Sounds and a TR-8's recordings, all ducking the kick.

## 2026-11-16, evening: played for an evening; one song through a fight, fades on everything

"make sure our location changes CHANGE SONGS based on tone ect"; "in normal fights dont play a
separate battle piece dungeon bosses ONLY"; "you gotta fade in and out of everything, new songs, but
even channel changes".

- **The music follows the player**: into another kind of place, a cave or an inn (or out of one),
  the piece written for it takes over on the next bar line, four seconds on.
- **One song through a fight**: a fight brings up the drums and bass of the song that is playing,
  and only a dungeon's boss has music of its own.
- **Subtle and faded** ("it should only be a subtle difference like before"): the afternoon's
  drastic hand is taken back, the drums and bass standing at 55 to 100%; a channel comes up over 4 s
  and goes down over 5 to 6, and a new song is crossfaded in under the last bar of the old.
- **Fewer repeats**: a track heard lately counts against being chosen, and each kind of place has
  neighbours whose music is reached for first.
- **A band for Knight Rock**: Muse's Les Paul and Stratocaster double the riff, one each side; the
  Les Paul's lead tone, electric bass, Hammond and a 1970s rock kit, each set by the liked stems.
- **Players that breathe**: a long bowed, blown or sung note leans in, is fullest past its middle
  and falls away, and the pads follow the writer's swells.
- **A shade from grim to radiant** ("in a dark misty place and music is too light"): -3 to 3 for
  places and pieces, and a place's own name is read before its zone's.

## 2026-11-16, afternoon: an ear, each instrument by itself, and an orchestra given a score

"sounds very low quality", "drums are not good"; "still sounds like a 90s windows demo"; "the music
is well written we just need a good renderer".

- **An ear** (`studio/ear.py`). The studio cannot hear, so it measures each recording octave by
  octave against the stems that were liked: it found the orchestra 10 to 18 dB short above 2.5 kHz
  and the war drums tuned too low. It cannot tell whether an instrument sounds played; ears do that.
- **Each instrument by itself**: recordings played as they were made, slurred lines, war drums from
  the AVL kits and the Big Rusty Drums at their own pitch, a page of every instrument alone
  (`tools/audition.py`), and a real kick ("missing a kickdrum") with a Geonkick sub under it.
- **MuseScore plays the orchestra** (`studio/muse.py`): each voice written out as a score (dynamics,
  slurs, accents, tremolo, pizz.), performed with Muse Sounds and laid on a REAPER track. A part can
  have any of the 117 Muse Sounds by name, and each piece draws its own from its seed.
- **Then, as the first pieces came out** ("sounds much better", "more bass and kick in the intense
  parts", "i better hear harmonica and banjo"): every pitched instrument a Muse Sound, a harmonica,
  a strumstick; at the moments a kick on every bar, a sub and low brass under the bass, a bell, a
  choir; and a drastic hand for the game, no drums when calm ("we want more ... drasticness").
- **A mixing desk** ("can the player show the multiple channels like a mixer"): a take's five
  channels with meters, faders, mute and solo; and 5.1 where there are six loudspeakers.

## 2026-11-16, morning: eight minutes in two waves, played in REAPER

"rewrite all the music using the same concepts, but to 8 minutes"; "Then rerender with reaper".

- **Eight minutes, nine parts, two waves**: an opening, a first theme and a second, a build and an
  arrival; then a valley, where the broader theme is sung by one player over very little, a climb, a
  summit (the first theme from everyone, the second under it) and a close.
- **Written for real instruments**: string chords as a line for each section, the brass resting
  until the arrival, the celli and basses an octave apart with the low brass at the big moments.
- **REAPER plays every take**: a folder for each of the five channels, a track for every line, a
  concert hall at the foot of each folder; recordings in the sfizz sampler, Surge XT and
  ZynAddSubFX, effects by instrument family. The project is kept, to open and change by hand.
- **War drums**: nearly all through a fight and in each rise of heavy walking music; before an
  arrival the tune rests, the drums roll, a cymbal swells, and a deep stroke lands.

## 2026-11-15, night: the first written pieces

"real music, with stories, that rise and come to a moment"; "duskwood is a type of place".

- **Pieces**: music written as a whole and kept as five channels (texture, lead, rhythm, drums,
  bass), played together, each as loud as the game asks, so a piece keeps its own harmony and shape
  while the band comes and goes with the game.
- **A track tells a story**: it opens, states its theme, rises, comes to its moment and closes, each
  piece running into the next without a seam.
- **Kinds of place, not zones**: pastoral, highland, haunted, desert, jungle, infernal, regal and
  mystic, read from the words of each zone's profile. Light and heavy take turns.
- **The writer** (`studio/orchestra.py`): characters (music for each kind of place and for the
  night, an inn, a cave, a storm, a fight, a boss), families (key, tempo, metre, changes) and takes
  (a tune, its accompaniment, bass, drums and players). By morning, 58 characters and 223 takes.
- **Knight Rock and House**: eighteen band characters from the same writer (riffs with room between
  the chords, a lead in thirds at the moment, the bass on the root in eighths), and progressive
  house at 110 beats a minute from `studio/house.py`.
- **The tools**: `freerock pieces add|list|drop`, `tools/listen.py` (every staged take at
  `/listen/`) and `tools/soak.py` (a pretend evening through the real server and a browser nobody
  sees).
