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
