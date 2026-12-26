# App portfolio: design

Status: AGREED by Rickard 2026-12-26. Follows `requirements.md` (RP-001 to RP-006). Facts were read from
the repositories on 2026-12-26.

## The portfolio

| App | Job | Parts | Repository |
|---|---|---|---|
| **paula** | make Amiga music | engine (`paula` crate), `paula-play`, `paula-tui`, `paula-gui`, `paula-lint`, `paula-mcp`, `paula-push` | `paula-lib` (stays) |
| **tapbeat** | model a rhythm; play along with a song to learn it | core, audio, input, gui; play along with a song (TB-014); bass roll (TB-015); `learn/` with the Python analysis | `tapbeat` (exists, hidden) |

| Library | Used by | Repository |
|---|---|---|
| `push2` | tapbeat, paula | new, visible to everyone (RP-002 criterion 4) |
| `audio-io` | tapbeat, paula | new, visible to everyone (RP-002 criterion 4) |

No third app. Pong on the Push from a phone (L-23) is an idea, not part of this.

## Where each existing part goes

| Part | Today | Goes to | How |
|---|---|---|---|
| `paula-bass` (bass roll) | paula-lib, PR #112 | tapbeat, as a view in the app | rewritten as a view in `tapbeat-gui` on the app's clock; the note JSON stays the interface to the analysis |
| `tools/bass_scroll.py`, `bassline.py`, `harmony.py` | paula-lib, PR #112 | `tapbeat/learn/` | moved with history |
| `paula-push` (a module's tracker on the pads) | paula-lib, PR #112 | stays in paula | uses `push2` |
| `play_along.py`, `play_menu.py`, `roll.py`, ... | archive, outside git | stay | retired when tapbeat covers them (RP-006) |
| docs/local-tickets.md (L-1 to L-24) | paula-lib, PR #112 | stays; the entries for the bass roll, harmony and play-along point to the tapbeat issues | one-line pointers, no copy |

## Libraries: what is in them

Today the same code exists twice:

| Code | Copy 1 | Copy 2 |
|---|---|---|
| Push 2 pad grid, user mode, palette, lights | `paula/src/bin/paula-push.rs` | `tapbeat-input/src/push.rs` and `midi.rs` (the pad grid) |
| Output choice, latency, wireless warning | `paula/src/output.rs` (also used by `paula-bass`) | `tapbeat-audio/src/output.rs` |
| WAV reading and resampling | `paula-bass.rs` | `tapbeat-audio/src/kit.rs` |

**`push2`**: `note_of_pad`, `pad_of_note`; the sysex builders (user mode, palette entry with the 7+1 bit
split, reapply palette), checked against Ableton's manual example; `PadLights::diff` (only changed pads
are sent); `PushOut` (opens the user port, enters user mode, back to live mode when dropped); port
choice. The app decides which colour a pad has, the library only sends it.

**`audio-io`**: `list_devices`, `pick` (part of a name, any case, an error that lists the outputs),
`Output::open(name, fill)` with the stream-reported latency and `is_wireless`, `parse_wav` (own reader:
VCSL files have a 20-byte fmt chunk that `hound` refuses), `resample`. paula keeps what is engine
specific in `paula::output` (`start(engine)`, the `--device` command line option, the
`PAULA_AUDIO_DEVICE` variable) and uses `audio-io` for the rest.

The libraries do not depend on paula, tapbeat or each other.

## How apps depend on a library

A git dependency pinned to a tag, for example
`push2 = { git = "https://github.com/kizouker/push2", tag = "v0.1.0" }`.

| Option | For | Against |
|---|---|---|
| **git dependency on a tag** (chosen) | works from a fresh clone; the pin moves on purpose | the repository must be visible to anyone who builds (so the libraries are visible to everyone) |
| path dependency to a sibling folder | easiest while developing | breaks on a fresh clone |
| copy the code in | no dependency | the copies drift apart: this is the situation now |
| crates.io | the usual way | a project of its own; paula's crate has `publish = false` and a mixed licence |

paula's build compiles the C engine and needs the SDL2 headers; only paula needs that, because the
libraries do not depend on it.

## Order of work

1. Merge PR #112 (Rickard's yes).
2. `push2` and `audio-io`: create the repositories, move the code and its tests from the copies, CI,
   tag `v0.1.0`.
3. tapbeat uses both (delete its copies). paula uses both (delete its copies; `paula-push` is a thin
   program on `push2`). Both apps' tests pass unchanged.
4. tapbeat: play along with a song (TB-014), then the bass roll (TB-015), then `learn/` (moved with
   history).
5. `paula-lib`: remove the moved parts (`paula-bass`, `tools/`), update README and tickets, in one pull
   request, after Rickard's yes.
6. Retire the archive Python when the checklist (RP-006) is complete.

## Risks

- Tapping against a song is timing-critical. The song and the taps must read one audio clock, and the
  output latency must be subtracted (tapbeat already does this for the click). Bluetooth gives 150 to
  250 ms and is warned about.
- A library tag that is moved or deleted breaks every app that pins it. Tags are never moved.
- `audio-io` and `push2` are small. If either turns out to change together with one app all the time,
  fold it back into that app (RP-002 decides).
