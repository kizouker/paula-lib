# App portfolio: which apps, and which repositories

Status: DRAFT for Rickard's decision (2026-12-26). Replaces the first idea "one tool, one repository".
Rickard's steer: it need not be one to one; decide which apps we have and what each is for. A part
that has its own command does not have to be its own app, or its own repository.

## Terms

- **Job**: something Rickard does with the software ("make an Amiga song", "model a rhythm by
  tapping", "play along with a song on the Push 2").
- **App**: what Rickard starts to do one job. One app can have several front ends (a terminal view, a
  window) and helper programs.
- **Part**: a binary, script or crate that serves an app. A part is not an app.
- **Library**: code two apps need, with no user job of its own.

## Requirements

### RP-001 Every part belongs to exactly one app, and every app has one job
The portfolio is a table: app, its job, its parts, its repository. No part is listed twice and no part
is left out. A name in the table is the name Rickard types or clicks.

```gherkin
Scenario Outline: a part has one home
  Given the part "<part>"
  When the portfolio is read
  Then "<part>" is listed once, under the app "<app>"
  Examples:
    | part                          | app                       |
    | paula-play, paula-tui         | paula                     |
    | paula-gui, paula-lint         | paula                     |
    | paula-mcp                     | paula                     |
    | paula-bass, bass_scroll.py    | play-along                |
    | paula-push                    | play-along                |
    | harmony.py, bassline.py       | play-along                |
    | tapbeat-core, -audio, -input  | tapbeat                   |
    | tapbeat-gui                   | tapbeat                   |
    | tapbeat-learn (analysis)      | tapbeat                   |
```
TR-001: a script lists every binary, crate and script in the repositories and fails if one is missing
from, or listed twice in, `portfolio.md`.

### RP-002 A part gets its own repository only if one of these is true
1. It does a different job than the app it was next to, and Rickard starts it for that job alone.
2. It has a different audience or licence (for example something that can be shown to everyone
   while the rest stays hidden).
3. It has a release cycle of its own: it changes and ships without the other part changing.
4. It is a library that two or more apps depend on.

Otherwise it stays in the repository of its app, as a folder or a crate. A different programming
language is not a reason on its own (tapbeat keeps its Python analysis in a `learn/` folder).
TR-002: each repository in the table names the criterion (1 to 4) that justifies it; a part with no
criterion is in its app's repository.

### RP-003 Shared code is extracted only when it is actually duplicated
A library is made when the same code exists in two apps and has had to be changed in both. A guess
that code might be shared later is not enough.
TR-003: the portfolio lists the duplicated code today (with file names) and the decision for each.

### RP-004 Nothing moves before Rickard has decided, and a move loses nothing
No file is moved, deleted or renamed, and no repository is created, before Rickard agrees to the
table. Open pull requests are merged or carried over first. A moved file keeps its git history, its
documentation and its tickets, and every command in the old README either still works or says where it
went.
TR-004: after a move, `git log --follow` on a moved file shows its old history; the new repository
builds and passes its tests from a fresh clone; the old README has no command that fails.

## Out of scope
Renaming existing repositories, publishing to crates.io, and the iPad port (a platform for an app, not
an app of its own: see paula issue #46).

## Open questions for Rickard
See `design.md`, "Decisions".
