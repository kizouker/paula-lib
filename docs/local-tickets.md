# Local tickets (Kiroween judging freeze)

From 2026-12-04 22:50 nothing is pushed to GitHub until the jury has judged. Every task gets a
ticket here first; when the freeze ends each one becomes a GitHub issue (label as noted) and this
file is removed.

| ID | Title | Status | Branch |
|---|---|---|---|
| L-1 | Choose the audio output device (e.g. Argon Alto headphones) | CLI done, GUI menu open | `feat/audio-output-device` (local) |
| L-2 | Volume works from the Push 2 | open | `feat/audio-output-device` (local) |
| L-3 | Play the zouk song (any song) over and over | play_along done; paula-gui / paula-tui open | `feat/audio-output-device` (local) |
| L-4 | Show which bass notes a song plays | `.mod` done; audio experimental (below 90 %) | `feat/audio-output-device` (local) |
| L-6 | Sample my own breath, to breathe along with the music | open (recording first) | - |
| L-7 | Sample my Roland piano, note by note | open (recording first) | - |
| L-8 | An electric piano synth for the main theme on Push 2 (replaces one chime-like pad row) | built, waiting for your ear | play_along (paula-archive, local) |
| L-9 | The test: take a pop song, change its tempo, play a zouk beat to it (a zouk remix) | later | - |
| L-10 | See the bass notes scroll by in real time while the song plays (terminal) | built, waiting for your eyes | `feat/audio-output-device` (local) |
| L-11 | Follow the bass of ANY song: separate the bass, track it, scroll it while the song plays, then play along on the Push | `--song` works; Push part open | `feat/audio-output-device` (local) |
| L-12 | Find the harmony (key + chords) of any song automatically and map it to the Push | in progress | `feat/audio-output-device` (local) |
| L-5 | Pair a kick with a bass and sidechain them live (the zouk "pump"), choose the pair in GUI/TUI | engine works; shape + GUI/TUI open | `feat/audio-output-device` (local) |

## L-1 Choose the audio output device

**Why:** Rickard wants to listen in his headphones (Argon Alto) or on another output, not only
on the Mac's default output.

**What:** paula-gui, paula-tui, paula-play and the Push 2 play-along tool can list the audio
outputs and play on the one you pick. The default output stays the default.

**Done when:**
- [x] `--list-devices` prints every output device by name, the default marked (paula-play,
  paula-tui, paula-gui).
- [x] `--device "<part of a name>"` or `PAULA_AUDIO_DEVICE=...`, e.g. `--device argon`, plays on
  the first output whose name contains that text, case does not matter; an unknown name fails with
  a message that lists the outputs (unit tests in `paula/src/output.rs`).
- [x] Bluetooth and built-in outputs work: cpal 0.15 could not read them ("Invalid property
  value" for ARGON ALTO, the MacBook speakers and HDMI); cpal 0.16 lists and opens them.
- [ ] paula-gui shows the outputs in a menu and switches without a restart.
- [ ] play_along: `--device argon` (sounddevice takes a name the same way).
- [x] Without `--device` everything plays on the system default, as before.

Tested 2026-12-05: paula 165 tests (default) and 147 (`--no-default-features`), paula-gui 50,
paula-mcp 8, all pass; `paula-play --list-devices` shows ARGON ALTO.

Note L-1 (2026-12-05): play_along.py (archive, not in git) also takes `--device argon`; before, it
always played on the system default output. paula-bass (L-13) takes `--device` too.

Label when it becomes an issue: `enhancement`.

## L-2 Volume works from the Push 2

**Why:** while playing on the Push 2, Rickard wants to change the volume on the Push itself instead
of the computer's keyboard.

**What:** the Push 2 Master encoder sets the whole mix, and the 8 track encoders above the display
set the volume of one instrument each, with the level shown in the terminal.

**Done when (draft):**
- Turning Master changes the whole mix in 1 dB steps, between -30 and +12 dB, heard at once.
- Turning a track encoder changes that instrument only.
- The values are saved in the taps file (`volumes_db`), as the keyboard `+ / -` already does.

Open question for Rickard: which instrument goes on which of the 8 encoders.

Label when it becomes an issue: `enhancement`.

## L-3 Play a song over and over

**Why:** Rickard wants the zouk song to keep playing while he plays along or works.

**What:** a loop mode: when the song ends it starts again from the beginning, until you stop it.

**Done when:**
- [x] play_along: `--loop` (or `PLAY_LOOP=1`) starts in loop mode; the key `l` turns it on and off
  while playing. Fixed at the same time: when the song had ended, the audio callback crashed with
  `ValueError: operands could not be broadcast together` (a negative slice past the end); now it
  stays silent, or loops.
- [ ] paula-gui: a Loop toggle; the song restarts at position 0 instead of stopping.
- [ ] paula-tui / paula-play: `--loop`.

Label when it becomes an issue: `enhancement`.

## L-4 Show which bass notes a song plays

**Why:** to learn a style from a real song (and check our own), Rickard wants to see the bass line:
which notes, when, and how long.

**What:** a tool that takes an audio file, keeps the bass band (below about 250 Hz), tracks the
pitch, and shows the notes per beat: a piano roll picture (time across, note names down, one bar
per row of 16 steps) plus a text list (`bar 3 step 1  Bb1  0.40 s`), and the key it fits best.
For a `.mod` file it can read the notes straight from the bass channel instead.

Tool: `tools/bassline.py` (`uv run --with numpy --with matplotlib tools/bassline.py song.mod --channel 3 --png out.png`;
audio needs `--with librosa --with scipy` and `--bpm`, `--start`).

**Done when:**
- [x] On `zouk-love.mod` it lists the bass notes that are in the pattern data (exact): 120 notes on
  channel 3, pad roots A#2 D#2 F-2 one per bar, bass A#1 D#1 F-1 on steps 1, 7, 9 in the choruses.
- [ ] On a rendered WAV of the same song it finds the same notes on at least 90 % of the bass hits.
  **Not met yet.** Tried 2026-12-05 on `bass-duck.wav`: pYIN, then HPSS + 200 Hz low-pass +
  per-step median + sub-octave folding, then bass chroma (CQT). The kick's tail (about 65 Hz) sits
  under the bass on the same steps, and the sidechain makes the bass quietest exactly when the
  kick is loudest, so the kick is read as C2/B1. Next ideas: measure only the steps after a hit
  where the bass still rings and the kick has died; or separate the bass first (Demucs "bass"
  stem), then track it.
- [x] The key the notes fit best, plus the runner-up, with a note when a bass line alone cannot
  tell them apart (here Bb major r = 0.85, Bb minor r = 0.71: three roots fit both).
- [x] The picture (piano roll) marks notes outside the detected key in pink.

Label when it becomes an issue: `enhancement`.

## L-5 Pair a kick with a bass and sidechain them live

**Why:** the zouk bass "pumps": it dips on every kick and sweeps back up, faster and faster. Our
first try baked that dip into the bass sample, which gave a "pip" at the start of every note.
Rickard wants to pick any kick (e.g. kick tight) and any bass and get the pump without the pip,
first in the style file, later by choosing the two instruments in the GUI and TUI.

**What:**
1. Style file: `duck = "kick"` on the bass role (already works for any role): on every kick row
   paula writes `C20` (half volume) on the bass channel and then `A40` volume slides back to full
   (`C40`). The dip lives in the pattern, not in the sample, so any bass sample works.
2. New: the shape of the pump is configurable: `duck_depth` (how low, e.g. 0.5 = half volume) and
   `duck_release` (how fast it comes back, in rows), plus a curve that starts slow and speeds up
   (the "accelerating sweep") by using larger `Axy` steps on later rows.
3. paula-gui and paula-tui: pick one kick and one bass from the kit, press "sidechain", hear the
   pair loop with the pump; the choice is written to the style file.

**Done when (draft):**
- [x] Checked 2026-12-05: `zouk-bass-duck.paula.toml` (bass with `duck = "kick"`) gives `C20` on
  each kick row and `A40 A40 C40` after it on channel 3 (pattern 3).
- [ ] `duck_depth` and `duck_release` in the schema and the linter; default = today's behaviour.
- [ ] The release curve speeds up (larger volume steps per row) and can be heard as a sweep.
- [ ] GUI and TUI: choose kick + bass, toggle the sidechain, hear it at once.

Label when it becomes an issue: `enhancement`.

## L-6 Sample my own breath

**Why:** Rickard wants to sample his own breathing: breathing along with the music has a special
feel (in, out, on the beat), like the breath in many zouk and R&B tracks.

**What:** record breaths (in and out, short and long) the same way as the claps (`rec.py`, Rickard
starts the recording himself and checks the peak), cut them into single breaths, check each one is
clean, convert to 8-bit with dither, and put them on Push 2 pads and in a kit slot so a style role
can play them (for example an in-breath on the last step before the chorus).

**Done when (draft):**
- At least 4 clean breaths (in short, in long, out short, out long), each one breath, no clipping.
- They play on Push 2 pads in play_along and from a style file role in paula.
- An 8-bit version is checked by ear (breath is mostly noise above 1 kHz, which 8363 Hz cuts:
  try a higher sample rate / note so the breath keeps its air).

Label when it becomes an issue: `enhancement`.

## L-7 Sample my Roland piano

**Why:** Rickard wants his own piano sound in paula and on the Push 2 (chords and melody), from his
Roland digital piano. This is a new source; the earlier microphone piano recording stays discarded.

**What:** record the Roland straight into the Mac (line out / headphone out to the audio
interface, or USB audio if the model has it), so there is no room sound and no noise. Record one
note at a time, held about 3 s, at one velocity (mf), every 3 semitones over the range we use
(C, Eb, F#, A in octaves 2 to 5), plus a few minor and major chords in B-flat minor. Rickard starts
each recording himself and checks the peak. Then cut each note, check it is one note (spectrum:
partials at whole multiples of one fundamental), tune-check it, convert to 8-bit with dither, and
map it: one sample per 3 semitones so pitch shifting stays small.

**Done when (draft):**
- Every recorded note is one clean note, in tune within 10 cents, no clipping, Rickard says yes by ear.
- The piano plays on a Push 2 row in play_along (in key, B-flat minor) and as a keys role in a
  style file, with the chord samples available for the chord role.
- 8-bit check by ear: the piano keeps its attack at the chosen sample rate.

Open question for Rickard: which Roland model, and does it have line out or USB audio?

Label when it becomes an issue: `enhancement`.

## L-8 Electric piano synth for the main theme

**Why:** the song needs a main theme on an electric piano. On the Push 2 three rows (pads and stabs)
all sound alike, like chimes; one of them should become a playable synth instead.

**What:** row 1 (the top row, sweep pads) in play_along becomes an FM electric piano in the style
of the classic DX7 "E.Piano": a sine carrier, a modulator at the same frequency whose brightness
dies away fast, and a short "tine" overtone (14x) at the attack. One note per pad, the B-flat minor
scale from Bb3 to Bb4 (Bb C Db Eb F Gb Ab Bb), so a melody can be played. Holding a pad holds the
note; letting go makes it ring out (like a sustain pedal released).

**Done when (draft):**
- Row 1 plays the 8 scale notes, in tune within 10 cents (checked from the spectrum).
- Hold = sustain, release = the note fades out in about 0.3 s.
- Rickard says by ear that it sounds like an electric piano, not a chime.
- Later: the same sound as a kit sample (8-bit) for a keys role in a style file.

Label when it becomes an issue: `enhancement`.

## L-9 The test: a zouk remix of a pop song

**Why:** Brazilian zouk is mostly danced to remixes of pop and R&B songs. The real test of the flow
(measure, play the feel, pick sounds, style file) is to take another song, a pop song, bring it to
zouk tempo and play a zouk beat to it.

**What:**
1. Measure the pop song with the same analysis as Multiverso: tempo, key, chords, bass notes
   (`tools/bassline.py` on a Demucs bass stem).
2. Change the tempo to zouk tempo (about 76-96 BPM) without changing the key: time-stretch, not
   resample (e.g. Rubber Band or librosa `time_stretch`), so the vocal keeps its pitch.
3. Play along in play_along with the zouk kit (kick on 1, 7, 9; clap; bass with live sidechain,
   L-5) in the song's key, using the Scale mode on the Push for that key.
4. Turn the take into a style file (REQ-008) and render it in paula.

**Done when (draft):**
- The stretched song keeps its key (checked with the chroma key estimate) and lands within 0.5 BPM
  of the target tempo.
- Rickard plays a zouk beat to it on the Push and says it works.
- The reference song stays local only, like Multiverso; only our own beat goes into the repo.

Open question for Rickard: which pop song.

Label when it becomes an issue: `enhancement`.

## L-10 Bass notes scrolling in real time

**Why:** Rickard wants to see, while a song plays, which bass note is sounding right now, and what
comes next, to learn the line and play along.

**What:** `tools/bass_scroll.py` plays a song and draws a scrolling piano roll in the terminal:
one row per note that occurs (low at the bottom), one column per 16th step, a fixed playhead in the
middle with the past to the left and the coming notes to the right, bar lines, and the current note
in large letters. Notes come from `tools/bassline.py` (exact for `.mod`, tracked for audio).
Works for a `.mod` (rendered with paula-play first) and for audio files (e.g. a Demucs bass stem
together with the full song for listening). `--device` picks the output (L-1). `q` quits, space
pauses.

**Done when (draft):**
- The playhead and the sound stay in sync within one 16th step over the whole song.
- The current note shown matches the pattern data of a `.mod` at every bass hit.
- Redraws without flicker at about 20 frames per second in a normal terminal window.

Label when it becomes an issue: `enhancement`.

## L-11 Follow the bass of any song

**Why:** Rickard wants to learn and play the bass line of any song (not only Multiverso): see which
bass note sounds right now while the song plays, and play along on the Push 2. On 2026-12-05 his
Multiverso take hit the bass note on 48 % of the taps; the rest were chord notes (fifths, thirds),
because he could not see the bass line.

**What:**
1. `tools/bass_scroll.py --song any.wav|.m4a|.mp3`: on the first run Demucs separates the bass
   (`--two-stems bass`) into a cache folder next to the song (`.paula-stems/`), so later runs start
   at once.
2. The bass notes come from the stem (`bassline.audio_notes`, cleaned: no glides, one octave);
   the tempo is estimated unless `--bpm` is given.
3. The full song plays while the bass roll scrolls (L-10), on the chosen output (`--device`).
4. Next step: the same roll inside play_along, so the Push 2 bass row can be played against it,
   and a score: how many taps hit the sounding bass note.

**Done when (draft):**
- Works on at least 3 different songs Rickard picks, first run under 1 minute for a 3-minute song.
- The roll follows the song within one 16th step.
- The songs and stems stay local (never committed).

Label when it becomes an issue: `enhancement`.

Note L-11 (2026-12-05): `--song` works end to end (Demucs once, cached; m4a/mp3 converted with
ffmpeg; full song plays while the roll scrolls). Where a song has no bass (our own song, bars 1-24:
pad only), the bass stem holds the kick's tail and the roll shows it as C2/B1. Next: hide notes
whose pitch falls during the note (a kick sweeps down, a bass note does not).

## L-12 Harmony of any song, mapped to the Push automatically

**Why:** to play along with any song without working out its key and chords by ear first: paula
finds them and lays them out on the Push 2.

**What:**
1. `tools/harmony.py song`: chroma of the tonal part (HPSS), the key (Krumhansl profiles), and one
   chord per bar (or half bar) by matching the 24 major / minor triads, smoothed; prints the key,
   the chord per bar and the most common progression, and writes `<song>.harmony.json`.
2. play_along `--harmony <song>.harmony.json`: the bass rows use that key's scale (Scale mode),
   and a chord row gets the song's chords in order of first appearance (FM electric piano chords,
   L-8), so the Push is laid out for that song at once.

**Done when (draft):**
- On Multiverso (reference, local) it finds B-flat minor and the progression Bbm - Gb - Ebm - F.
- On 2 other songs Rickard picks, he says the chords on the Push fit by ear.
- The JSON is small and readable: key, tempo, chords per bar, top progression.

Label when it becomes an issue: `enhancement`.

## L-13 The bass roll in Rust (paula-bass)

**Why:** Rickard: "it's in python and its slow; better with rust". bass_scroll.py redraws the whole
roll with a Python loop over every note for every cell, and it flickers.

**What:**
1. `paula-bass` (new binary in `paula`, needs the `audio` and `tui` features): plays the song with
   cpal on the chosen output (`--device`, L-1) and draws the roll with ratatui (only changed cells
   are redrawn, about 60 frames a second).
2. The note analysis stays in Python (Demucs, pYIN): `tools/bass_scroll.py ... --export notes.json`
   writes the notes, step, start and note names. paula-bass runs it once; for `--song` the JSON is
   cached in `.paula-stems/<song>[.<bpm>bpm].bass.json`, so later starts are instant.
3. Colours: the coming bass notes are dark red (Rickard 2026-12-05), past notes grey, the playhead
   gold, the note sounding now pink. The same dark red in bass_scroll.py.
4. Files at any sample rate (e.g. 22050 Hz mono) are resampled to the output's rate; before, such a
   file played silently.
5. bassline.py: when the beat tracker finds 0 BPM on a bass stem, it retries on the unfiltered file.

**Done when (draft):**
- `paula-bass --song multiverso-mono.wav --bpm 80 --device argon` starts at once (cached) and
  scrolls smoothly. Tested 2026-12-05 on BlackHole: 5.6 s shown after 6 s, Bb1/A1/Gb1/F1 rows.
- Rickard says it is smooth enough on his terminal.

Label when it becomes an issue: `enhancement`.

## L-14 See the bass notes while playing along on the Push

**Why:** Rickard: "I want to see the bass notes, so I can play them" while play_along plays the
song and his Push pads. Running paula-bass next to it played the song twice and out of step.

**What:**
1. play_along.py writes where it is in the song (seconds) to `play_along.pos` in its folder, about
   20 times a second, and removes the file when it stops.
2. `paula-bass --follow play_along.pos`: plays no audio; the roll follows that position, so it is
   in step with play_along (also after a loop or a pause).

**Done when (draft):**
- With play_along and `paula-bass --follow` side by side, the note under the playhead is the bass
  note heard in the song, and the roll restarts with play_along's loop.

Label when it becomes an issue: `enhancement`.

## L-15 The bass roll and the new options in the play menu

**Why:** Rickard plays from his Glow menu (`play_menu.py`, archive). He wants to see the bass
notes in the same program he plays in ("it must be the same program, otherwise it won't sync"),
and the menu did not pass the new options (`--harmony`, `--device`, `--loop`).

**What:**
1. play_along.py `--roll notes.json` (the JSON from `bass_scroll.py --export` / paula-bass's
   cache): the top of the terminal shows the bass roll (dark red coming notes, pink = now, gold
   playhead), drawn from play_along's own song position, about 20 times a second. Messages
   (taps, volume) scroll in the part below it.
2. play_menu.py: new choices for sound output (default, wired headphones, MacBook speakers,
   Argon Alto with a Bluetooth lag warning), harmony on/off, loop on/off, bass roll on/off.

**Done when (draft):**
- From the menu, one start gives the song, the Push laid out for its key, and the roll in step.
- Rickard says the roll is smooth and the notes match what he hears.

Label when it becomes an issue: `enhancement`.

Note L-15 (2026-12-05): done in the archive. `roll.py` (new) draws the roll; play_along
`--roll` uses it and shifts the roll by the output latency; play_menu has `u` sound output, `h`
harmony, `l` loop, `b` bass roll (all on by default except output = wired headphones). Tested with
the Push connected, on BlackHole, the 40-100 s excerpt for 8 s: the roll stopped at 48.0 s, the
messages scrolled below it, `play_along.pos` was removed at the end.

## L-16 The play menu and play-along in Rust (later)

**Why:** Rickard: "maybe the play menu should be rewritten later in Rust ... or make it in
paula-tui; we'll see". The Python version (play_menu, play_along, roll.py) works, but Rust is
faster and would put everything in one program with paula's engine.

**What (to decide with Rickard):** either a new Rust play menu, or a play-along view in
paula-tui. Either needs Push 2 MIDI in and out (`midir`), a WAV/m4a backing track mixed with the
pads, the pad sounds (kit samples through the engine, or synths), and the roll from paula-bass.

**Done when (draft):** the same session as today's Python play menu (choose song, output, harmony,
loop, roll; play on the Push; taps saved) works from the Rust program.

Label when it becomes an issue: `enhancement`.

(L-17 is kept for the stada clean-up: bass.png, tools/__pycache__/, 4 merged local branches.)

## L-18 Circle of fifths: play the chord with a single-note sound

**Why:** Rickard 2026-12-05: in paula-gui with zouk-love, clicking another key on the circle
of fifths gives "only chimes, in disharmony". The audition took sample 4, which in zouk-love is
`newage_bbm`, a recorded B-flat minor chord; playing it on three notes stacks three chords.

**What:** the chord audition uses its own single-note sound: a short looped 8-bit triangle wave
added to the temporary audition module (the song's samples are not changed), one note per
channel. 32 bytes per cycle, so at period 428 (C-2) it sounds at about 259 Hz, in tune with the
note names.

**Done when (draft):**
- A unit test: the audition module's notes all use the synthetic sample, which is looped and is
  not any of the song's samples.
- Rickard clicks keys on the circle with zouk-love loaded and hears clean triads.

Label when it becomes an issue: `bug`.

## L-19 Play the Push 2 with our sounds, no song

**Why:** Rickard 2026-12-07: "a mode where I can play on the Push with our sounds without
hearing any song".

**What:** play_along `--no-song`: no backing track, the pads play as usual, and it runs until
`q`. The play menu gets a song choice "bara Push-ljuden (ingen låt)". The bass roll and the
song's harmony are off in this mode (they belong to a song); the Push keeps its default
B-flat minor layout.

**Done when (draft):** from the menu, choosing the no-song option and pressing 1 gives silence
until a pad is hit, every pad sounds, and `q` saves the taps as usual.

Label when it becomes an issue: `enhancement`.

## L-20 paula-player: play MOD files on Linux (future)

**Why:** Rickard 2026-12-08: he wants a MOD player for Linux, "paula-player", and thinks
most of it exists already.

**What exists today:** `paula-play` (CLI: plays a .mod to the sound output, `--wav`, `--raw`,
`--spectrum`, `--diesel`, `--device`) and `paula-tui` (terminal player with tracker view).
cpal uses ALSA on Linux. The release workflow (`.github/workflows/release.yml`) already builds
both for `ubuntu-22.04` and macOS, and `install.sh` installs them.

**Open, to decide with Rickard:**
1. Name and scope: a renamed/aliased `paula-play`, or a new player (playlist, folder of .mod
   files, next/previous, shuffle).
2. Linux audio: test on a real Linux box (mx13, hp15 or ak11) with ALSA and PipeWire/Pulse,
   including `--device` and `--list-devices`.
3. Packaging: the install script, maybe a `.deb` or a Flatpak, and a desktop entry so .mod
   files open in the player.

**Done when (draft):** on a fresh Linux machine, one install command, then `paula-player
song.mod` plays it with sound, and `--list-devices` shows the machine's outputs.

Label when it becomes an issue: `enhancement`.

## L-21 Circle of fifths: move the whole song to the clicked key

**Why:** Rickard 2026-12-08: clicking a key on the circle of fifths should change the harmony
of the song (bass, chords) to that key, not only play a chord (L-18 misunderstood this).

**What:**
1. Click a key: the tonal parts (bass, chord samples) move by the distance from the song's key
   to the clicked key (-6..+5 semitones, nearest way); drums and the vocal stay as they are.
   ProTracker's range is C-1..B-3, so a note pushed outside moves an octave.
2. Minor to minor (inner ring): the recorded chord samples (`newage_bbm`, `rhodes_bbm`) are
   transposed as they are.
3. Minor to major (outer ring): the bass changes scale degrees (in B-flat: Db->D, Gb->G,
   Ab->A), and the chords must become major. Two ways, compared by ear first (experiment):
   a. spectral: STFT of the chord sample, move only the third's partials (Db, k x 277 Hz) up by
      2^(1/12), keep Bb and F, resynthesise (offline, at kit build time);
   b. built: each chord from three single-note tones (the L-18 tone or a pad sample).
4. The L-18 chord preview is replaced by this.

Decision 2026-12-08: Rickard listened to `paula-archive/experiments/chord-major/all-three.wav`
and picked (b), the built chord ("the last chord sounded quite ok"). Measured: the spectral
version moved the third (Db 0.88 -> 0.05) but D came out at 0.39, weaker than the other notes.

**Done when (draft):**
- [x] Experiment: Rickard hears `newage_bbm` original, the spectral B-flat major and the built
  B-flat major side by side and picks one.
- Clicking C minor plays zouk-love 2 semitones up with bass and chords, drums unchanged.
- Clicking B-flat major plays it in major; Rickard says it sounds in tune.

Label when it becomes an issue: `enhancement`.

## L-22 Scroll the tracker notes onto the Push 2 (future)

**Why:** Rickard 2026-12-08: a feature talked about earlier: the song's notes scroll across the
Push 2, so he sees on the pads what comes next and can play it.

**What (to decide with Rickard):**
1. Pads (8 x 8 LEDs over MIDI): each column is a step, the notes move one column left per
   16th; the column at the left edge is "now". Rows = the pad layout's notes, so the lit pad is
   the pad to hit. Colours per role (bass dark red, chords, drums).
2. Or the Push 2 display (960 x 160 px over USB): a small piano roll like paula-bass.
3. Source: the tracker rows of a .mod (exact), or the bass roll JSON for any song (L-11).
4. Rickard's layout idea 2026-12-08: the tracker itself on the pads. 8 columns = 4 channels x
   2 fields, 8 rows = 8 tracker rows (top row = the row playing now, the 7 below = coming, it
   scrolls up like the tracker). Pads only show colour, so proposed fields per channel:
   - left pad: the note, colour = pitch class (12 colours), dark = no new note;
   - right pad: the sample, colour = the instrument (kick, clap, bass, chord, voice), brightness
     = volume from `Cxx`.
   The effect field (third field) only fits on the Push 2 display as text.

**Done when (draft):** with zouk-love playing, the bass notes light the right bass pads in time,
and Rickard can follow them by hitting the lit pad.

Note L-22 (2026-12-08): first version built as `paula-push` (feature `push`, crate midir):
layout 4 below, pads only (no display), own palette slots 64-75 (pitch) and 80-95 (samples),
which play_along does not use. 3 unit tests (grid, song end, pad numbers). Ran 6 s with the Push
connected and BlackHole as output: no error, pads off at the end. Not yet seen by Rickard.
Not done: brightness from volume (`Cxx`), the effect field, the display.

Label when it becomes an issue: `enhancement`.

## L-23 Pong on the Push 2, played from the phone (idea)

**Why:** Rickard 2026-12-08: play Pong with the phone as the paddle control, the Push 2 pads as
the board where the ball bounces. Worry: too much lag?

**Lag estimate:** phone -> Mac over Wi-Fi (WebSocket on 127.0.0.1-bound server behind the local
network, or Bluetooth) about 10-40 ms; Mac -> Push 2 pad over USB MIDI about 1-2 ms. On an 8 x 8
board the ball moves one pad every ~100-150 ms, so 40 ms of lag is under one move: playable.

**What (draft):** `paula-pong`: a small web page on the phone (two buttons or tilt) sends the
paddle position; the Mac runs the game loop and lights the pads (ball, two paddles); optional
blip sounds through paula's engine.

**Done when (draft):** Rickard plays a round on the Push from his phone and does not feel lag.

Label when it becomes an issue: `enhancement`.

## L-24 Release the tools as one suite (names to decide)

**Why:** Rickard 2026-12-08: release the programs as a suite, e.g. "paula_push_player",
"paula_cli_player", "push_pong"; the names are open.

**Today's programs:** paula-play (CLI player), paula-tui (terminal player), paula-gui (studio),
paula-bass (bass roll), paula-push (tracker on the Push 2 pads), paula-lint, paula-mcp; later
paula-pong (L-23) and the Linux player (L-20).

**Name proposal (draft, one prefix, verb or device after it):**
| today | proposal |
|---|---|
| paula-play | paula-play (CLI player) |
| paula-tui | paula-tracker |
| paula-gui | paula-studio |
| paula-bass | paula-bassroll |
| paula-push | paula-push-player |
| (L-23) | paula-push-pong |

**What:** one release with all binaries (the release workflow already packs paula-play and
paula-tui for Linux and macOS), one install script, one README table "the paula suite".

**Done when (draft):** Rickard has picked the names; one install command on macOS and Linux
installs the whole suite.

Label when it becomes an issue: `enhancement`.
