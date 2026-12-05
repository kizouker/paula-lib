# Local tickets (Kiroween judging freeze)

From 2026-12-04 22:50 nothing is pushed to GitHub until the jury has judged. Every task gets a
ticket here first; when the freeze ends each one becomes a GitHub issue (label as noted) and this
file is removed.

| ID | Title | Status | Branch |
|---|---|---|---|
| L-1 | Choose the audio output device (e.g. Argon Alto headphones) | CLI done, GUI menu open | `feat/audio-output-device` (local) |
| L-2 | Volume works from the Push 2 | open | `feat/audio-output-device` (local) |
| L-3 | Play the zouk song (any song) over and over | play_along done; paula-gui / paula-tui open | `feat/audio-output-device` (local) |
| L-4 | Show which bass notes a song plays | open | - |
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

**Done when (draft):**
- On `zouk-love.mod` it lists the bass notes that are in the pattern data (exact).
- On a rendered WAV of the same song it finds the same notes on at least 90 % of the bass hits.
- The picture marks notes outside the detected key.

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
