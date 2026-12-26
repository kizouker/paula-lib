# App portfolio: which apps, which libraries, which repositories

Status: AGREED by Rickard 2026-12-26 ("Ja, så här"). No issues exist yet and nothing has been moved.
Replaces the first idea "one tool, one repository". Rickard's steers: it need not be one to one; a part
with its own command is not necessarily its own app or repository; and code that is used in several
places is worth a library.

## Terms

- **Job**: something Rickard does with the software ("make an Amiga song", "model a rhythm by tapping
  it against a song").
- **App**: what Rickard starts to do one job. One app can have several front ends and helper programs.
- **Part**: a binary, script or crate that serves an app. A part is not an app.
- **Library**: code that two or more apps use, with no user job of its own.

## Requirements

### RP-001 Two apps, and every part belongs to exactly one of them
The apps are **paula** (make Amiga music) and **tapbeat** (model a rhythm, and play along with a song to
learn it). The portfolio table (design.md) lists every part once. A name in the table is the name Rickard
types or clicks.

```gherkin
Scenario Outline: a part has one home
  Given the part "<part>"
  When the portfolio is read
  Then "<part>" is listed once, under the app "<app>"
  Examples:
    | part                                                   | app     |
    | engine, paula-play, paula-tui, paula-gui               | paula   |
    | paula-lint, paula-mcp                                  | paula   |
    | paula-push (a module's tracker on the Push 2 pads)     | paula   |
    | tapbeat-core, -audio, -input, -gui                     | tapbeat |
    | play along with a song (new, TB-014)                   | tapbeat |
    | bass roll (from paula-bass, TB-015)                    | tapbeat |
    | learn/: harmony.py, bass_scroll.py, bassline.py        | tapbeat |
```
TR-001: a script lists every binary, crate and script in the repositories and fails if one is missing
from, or listed twice in, the portfolio table.

### RP-002 A part gets its own repository only if one of these is true
1. It does a different job than the app it was next to, and Rickard starts it for that job alone.
2. It has a different audience or licence.
3. It has a release cycle of its own: it changes and ships without the other part changing.
4. It is a library that two or more apps depend on.

Otherwise it stays in the repository of its app, as a folder or a crate. A different programming
language is not a reason on its own: the Python analysis stays in `tapbeat/learn/`.
TR-002: each repository in the table names the criterion (1 to 4) that justifies it.

### RP-003 Code that is used in several places becomes a library
Two libraries are made now, because the same code already exists in two places:

| Library | Contents | Used by |
|---|---|---|
| `push2` | the pad grid (note 36 is the bottom-left pad), user mode and palette messages, pad lights with "send only what changed" | tapbeat, `paula-push` |
| `audio-io` | choosing an output by part of its name, the latency the stream reports, a warning for a wireless output, reading WAV files, resampling | tapbeat, paula (`paula::output`, `paula-bass`) |

More libraries only when code is found in a third place. A library repository has its own CI (macOS and
Linux), its own tests, an MIT licence and version tags; the apps depend on a tag, not on a branch. Both
repositories are visible to everyone, because `paula-lib` is, and a visible repository cannot fetch a
hidden one. Neither library depends on paula or on tapbeat.

```gherkin
Scenario Outline: an app uses the library instead of its own copy
  Given the library "<library>" at tag "<tag>"
  When "<app>" is built from a fresh clone
  Then it builds, its tests pass, and the old copy of the code is gone
  Examples:
    | library  | app     |
    | push2    | tapbeat |
    | push2    | paula   |
    | audio-io | tapbeat |
    | audio-io | paula   |
```
TR-003: the tests that covered the old copies move into the library and pass there; the app's own tests
pass unchanged (paula: 165 with the default features; tapbeat: all of them).

### RP-004 Play along with a song is a mode of tapbeat, not an app
Playing a song while the user taps on it is how a rhythm is learned (Multiverso was learned like this).
The requirements are TB-014 (play along and record taps against a song) and TB-015 (the bass roll) in the
tapbeat spec. This portfolio only decides where they live: in tapbeat.
TR-004: TB-014 and TB-015 exist in the tapbeat spec with tests, and the bass roll and the play-along
mode run on one audio clock (no second program to keep in sync).

### RP-005 Moving loses nothing
No file is moved, deleted or renamed, and no repository is created, before the open pull request #112
(it holds `paula-bass`, `paula-push`, the Python tools and the tickets L-1 to L-24) is merged. A moved
file keeps its git history, its documentation and its tickets. Every command in the old README either
still works or says where it went. Nothing is deleted from `paula-lib` before the new place builds and
passes its tests, and Rickard says yes.
TR-005: after a move, `git log --follow` on a moved file shows its old history; the new place builds from
a fresh clone; no command in the old README fails.

### RP-006 The Python in the archive stays until tapbeat does the same
`play_along.py`, `play_menu.py`, `roll.py`, `push2_check.py` and `glow_tui.py` live outside git. They stay
where they are until tapbeat can do what Rickard uses them for: play a song on a chosen output, taps on
the Push pads, the bass roll on the same clock, a loop, the song's own key on the pads, and taps saved.
Then they are retired, on Rickard's yes.
TR-006: a checklist of those functions, each ticked with the tapbeat feature that replaces it.

## Out of scope
Renaming existing repositories, publishing to crates.io, a repository per binary, and the iPad port (a
platform for an app: paula issue #46).
