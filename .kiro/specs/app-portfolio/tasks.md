# App portfolio: tasks

Status: DRAFT (2026-12-26), after Rickard agreed to the portfolio. One GitHub issue per task once he
agrees to this list. Order is the order of work. "Repo" says where the issue is made.

| # | Task | Repo | Requirements | Test |
|---|---|---|---|---|
| S1 | Merge PR #112 | paula-lib | RP-005 | PR #112 shows MERGED; `paula-bass`, `paula-push`, `tools/*.py` are on `main` |
| S2 | Create `push2`: the pad grid, user mode and palette messages, pad lights, port choice, with tests from both copies; CI; tag `v0.1.0` | new `push2` | RP-003 | the manual's example message; 48 lit pads; only changed pads sent; CI green on macOS and Linux |
| S3 | Create `audio-io`: output choice, latency, wireless warning, WAV reader, resampler, with tests from both copies; CI; tag `v0.1.0` | new `audio-io` | RP-003 | device pick tests; a WAV with a 20-byte fmt chunk is read; CI green |
| S4 | tapbeat uses `push2` and `audio-io`; its own copies are deleted | tapbeat | RP-003 | tapbeat tests pass unchanged (92) |
| S5 | paula uses `push2` and `audio-io`; `paula-push` becomes a thin program; copies deleted | paula-lib | RP-003 | paula tests pass unchanged (165 default, 147 without default features); CI green |
| S6 | tapbeat: play along with a song (TB-014) | tapbeat | RP-004, TB-014 | see the tapbeat spec |
| S7 | tapbeat: the bass roll as a view (TB-015) | tapbeat | RP-004, TB-015 | see the tapbeat spec |
| S8 | Move `bass_scroll.py`, `bassline.py`, `harmony.py` into `tapbeat/learn/` with their history | tapbeat | RP-001, RP-005 | `git log --follow` shows the old history; the scripts run from the new place |
| S9 | Remove the moved parts (`paula-bass`, `tools/`) from `paula-lib`; README and tickets updated | paula-lib | RP-001, RP-005 | paula builds and passes its tests; no README command fails |
| S10 | Retire the archive Python (checklist, then Rickard's yes) | archive | RP-006 | every function on the checklist is ticked |

S1 first. S2 and S3 can be done in either order. S4 and S5 need S2 and S3 tagged. S6 to S8 need only
tapbeat and can run beside S2 to S5. S9 needs S1, S7 and S8. S10 needs S6 and S7.
