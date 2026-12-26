# App portfolio: design and recommendation

Status: DRAFT (2026-12-26). Follows `requirements.md` (RP-001 to RP-004). Facts were read from the
repositories on 2026-12-26.

## What exists today

| Part | Where | What it does |
|---|---|---|
| paula engine (`paula` crate, C engine inside) | paula-lib | plays and edits ProTracker modules |
| `paula-play`, `paula-tui`, `paula-gui` | paula-lib | three front ends to the same engine |
| `paula-lint`, `paula-mcp` | paula-lib | check style files; let an agent drive paula |
| `paula-bass` + `tools/bass_scroll.py`, `bassline.py` | PR #112 (not on main) | bass roll that scrolls while a song plays |
| `tools/harmony.py` | PR #112 | key and chords of any song |
| `paula-push` | PR #112 | the tracker of a module on the Push 2 pads |
| `play_along.py`, `play_menu.py`, `roll.py`, `push2_check.py` | paula-archive (not in git) | play along on the Push 2, menu, roll |
| `tapbeat-core`, `-audio`, `-input`, `-gui` | tapbeat | rhythm modelling by tapping |
| `tapbeat-learn` (planned, T11 to T13) | not started | learn a rhythm from a song |

## What Rickard actually does (the jobs)

1. **Make Amiga music** with the module engine, the players, and the agent that writes patterns.
2. **Model a rhythm** by tapping it (keyboard, MIDI, Push 2), keep it as a template, learn one from a song.
3. **Play along with a song** on the Push 2: see the bass and the chords coming, play them on the pads
   (he said the roll and the playing must be one program, so they sync).
4. Later, for fun: Pong on the Push from a phone (L-23). Not an app yet.

## Proposed portfolio: three apps, two repositories today

| App | Job | Parts | Repository |
|---|---|---|---|
| **paula** | 1 | engine, `paula-play/tui/gui/lint/mcp` | `paula-lib` (stays) |
| **tapbeat** | 2 | core, audio, input, gui, and `learn/` (Python analysis, T11 to T13) | `tapbeat` (exists) |
| **play-along** (name open) | 3 | `paula-bass`, `bass_scroll.py`, `bassline.py`, `harmony.py`, `paula-push`, and later the play menu rewritten in Rust (L-16) | new repository |

Why this and not one repository per command:

- `paula-bass`, `bass_scroll.py`, `harmony.py` and `paula-push` serve one job, and Rickard wants them in
  one program. Seven small repositories would split exactly what must stay together. The separate
  `paula-bass` binary was a step on the way to one program (the play menu, L-15 and L-16), not an app.
- `tapbeat-learn` stays inside `tapbeat` as `learn/`: same job, same templates, one release. It was
  planned as its own repository only because it is Python. By RP-002 that is not a reason.
- `paula-lint` and `paula-mcp` are front ends of paula, with the same engine and the same releases.
- Play-along gets its own repository because it is a different job (criterion 1), it needs a Push 2 and
  MIDI (the engine does not), and it should be able to change quickly. It depends on `paula-lib` for the
  engine and the output.

Not proposed: a repository per binary; renaming `paula-lib`; publishing to crates.io (the crate has
`publish = false` and bundles the C engine under a mixed licence).

## Duplicated code today (RP-003)

| Code | Copy 1 | Copy 2 | Decision proposed |
|---|---|---|---|
| Push 2 pad grid, user mode, palette (sysex), role colours | `paula-lib/paula/src/bin/paula-push.rs` | `tapbeat/crates/tapbeat-input/src/push.rs` | A small library `push2` (pad grid, user mode, palette, lights) used by both, **once the play-along repository exists**. Two apps already need it and it has been written twice. |
| Choosing an output device by part of its name, latency | `paula-lib/paula/src/output.rs` | `tapbeat/crates/tapbeat-audio/src/output.rs` | Leave as it is. It is about 100 lines, the two have different needs (the engine pulls frames; tapbeat mixes), and a shared library would tie two release cycles for little. Revisit if a third app needs it. |
| WAV reading | `paula-bass.rs` | `tapbeat-audio/src/kit.rs` | Leave. Small, and the two differ (stereo buffer vs mono kit sounds). |

## How a moved part reaches paula (if the portfolio is agreed)

Play-along needs the engine (`paula::Engine`, `paula::output`, `paula::modfile`) from `paula-lib`.
Options:

| Option | For | Against |
|---|---|---|
| **A. git dependency pinned to a tag** (recommended) | works from a fresh clone; no sibling folder; the pin moves on purpose | `paula-lib`'s `build.rs` compiles the C engine and needs the SDL2 headers, so the CI of the new repository installs SDL2, as paula-lib's CI does |
| B. path dependency (`../paula-lib`) | simplest while developing | breaks on a fresh clone |
| C. copy the engine in | no dependency | the copies drift apart |
| D. publish to crates.io | the usual way | `publish = false`; the C engine and the mixed licence make it a project of its own |

## Order of work (after the decision)

1. Merge PR #112 (it holds `paula-bass`, `paula-push`, the tools and the tickets L-1 to L-24). Today
   none of those files is on `main`.
2. Tag `paula-lib` (for example `v0.1.0`) and check that a tiny test crate can depend on it from a
   fresh clone.
3. Create the play-along repository. Move the parts with their history (for example with
   `git filter-repo --path ...`) and their tickets (the L-numbers for bass roll, harmony, play-along
   and Push pads). CI on macOS and Linux.
4. Remove the moved parts from `paula-lib` in one pull request, with the README and the ticket file
   updated, only after step 3 is green and Rickard says yes.
5. Extract `push2` when both apps are on `main` and the duplicated Push 2 code can be replaced by it.

`tasks.md` is written after Rickard has decided the open points below.

## Decisions (for Rickard)

1. Is the portfolio right: **three apps** (paula, tapbeat, play-along)? Or should anything else be
   its own app (for example Pong, later)?
2. The name of the play-along app and repository. Suggestions: `playalong`, `push-play`, `bassroll`.
3. Visible to everyone, or only to Rickard, for the new repository? (`paula-lib` is visible to
   everyone; `tapbeat` is only visible to Rickard.)
4. `harmony.py`: with play-along (proposed, it feeds the pads and the roll), or somewhere else?
5. `play_along.py`, `play_menu.py`, `roll.py` live in the archive, outside git. Move them into the
   play-along repository as they are (Python) until the Rust version exists (L-16)? This is proposed.
