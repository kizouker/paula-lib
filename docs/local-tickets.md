# Local tickets (Kiroween judging freeze)

From 2026-12-04 22:50 nothing is pushed to GitHub until the jury has judged. Tickets live here
instead of as GitHub issues; when the freeze ends each one becomes a GitHub issue (label as noted)
and this file is removed.

| ID | Title | Status | Branch |
|---|---|---|---|
| L-1 | Choose the audio output device (headphones such as Argon Alto, or any other output) | open | `feat/audio-output-device` (local) |
| L-2 | Volume works from the Push 2 | open | `feat/audio-output-device` (local) |

## L-1 Choose the audio output device

**Why:** Rickard wants to listen in his headphones (Argon Alto) or on another output, not only
on the Mac's default output.

**What:** paula-gui, paula-play and the Push 2 play-along tool can list the audio outputs and play
on the one you pick. The default output stays the default.

**Done when (draft, to be turned into Gherkin with Rickard):**
- `--list-devices` prints every output device by name.
- `--device "<part of a name>"`, e.g. `--device argon`, plays on the first output whose name
  contains that text (not case sensitive); an unknown name fails with a clear message that lists
  the devices.
- paula-gui shows the outputs in a menu and switches without a restart.
- Without `--device` everything plays on the system default, as today.

Label when it becomes an issue: `enhancement`.

## L-2 Volume works from the Push 2

**Why:** while playing on the Push 2, Rickard wants to change the volume on the Push itself instead
of the computer's keyboard.

**What:** the Push 2 Master encoder sets the whole mix, and each of the 8 track encoders above the
display sets the volume of one instrument (the instrument shown in that column / the last tapped
pad), with the level shown in the terminal. Touching an encoder shows its name and value.

**Done when (draft):**
- Turning Master changes the whole mix in 1 dB steps, between -30 and +12 dB, heard at once.
- Turning a track encoder changes that instrument only.
- The values are saved in the taps file (`volumes_db`), as the keyboard `+ / -` already does.
- Works on the user port (play_along takes the Push out of Live mode).

Open question for Rickard: which instrument goes on which of the 8 encoders.

Label when it becomes an issue: `enhancement`.
