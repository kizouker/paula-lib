<p align="center">
  <img src="docs/assets/banner.svg" alt="paula" width="100%">
</p>

<p align="center">
  <a href="https://github.com/kizouker/paula-lib/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/kizouker/paula-lib/ci.yml?branch=main&label=CI&style=for-the-badge&labelColor=0b0f1a&color=39ff88"></a>
  <a href="https://kizouker.github.io/paula-lib/"><img alt="Website" src="https://img.shields.io/badge/website-glow-00e5ff?style=for-the-badge&labelColor=0b0f1a"></a>
  <img alt="Kiroween" src="https://img.shields.io/badge/Kiroween-2026-ff2e97?style=for-the-badge&labelColor=0b0f1a">
  <img alt="Rust" src="https://img.shields.io/badge/Rust-wasm-ffb02e?style=for-the-badge&labelColor=0b0f1a">
</p>

**paula** brings the Amiga's Paula sound chip back to life: a Rust player and composer for ProTracker
4-channel MOD songs, with an AI agent that writes editable tracker patterns from plain language. You
describe a style, a beat or a bassline; paula writes the notes into the grid, and you hear them exactly
as an Amiga would play them: 8-bit, 4 channels.

Built for the **Kiroween** hackathon (Resurrection track) with Kiro CLI and Kiro Crew.

**Website:** [kizouker.github.io/paula-lib](https://kizouker.github.io/paula-lib/)

![paula-tui playing a 4-channel MOD, with Diesel dancing in the corner](docs/assets/screenshots/paula-tui.png)

## The song

[`songs/zouk-love-8-bits-was-enough/`](songs/zouk-love-8-bits-was-enough/): a Brazilian zouk song in
B-flat minor at 80 BPM, made with paula. Drums and bass come from a paula style file, the clap pattern
was played on an Ableton Push 2, and the vocal is sung by the author and stored as 8-bit samples on
channel 4. Listen to [`zouk-love.m4a`](songs/zouk-love-8-bits-was-enough/zouk-love.m4a), or open
`zouk-love.mod` in paula-gui. The folder README tells how it was made.

## What is in it

| Program | What it does |
|---|---|
| `paula-gui` | Graphical player and studio (egui): tracker view, channels, spectrum, circle of fifths, groove grid, ask the agent |
| `paula-tui` | Terminal player with the Diesel cat |
| `paula-play` | Command line: play or render a MOD to WAV, compose from text, build a song from a style file |
| `paula-lint` | Checks a style file (`*.paula.toml`): key, chords, registers, grooves |
| `paula-mcp` | Model Context Protocol server, so an agent can load, play and edit songs |

A **style file** (`*.paula.toml`) describes a music style: tempo, key, chord progression and one role
per channel (kick, clap, bass, keys) with its groove, timing and sidechain duck. Examples are in
[`paula/examples/`](paula/examples/), the schema in [`paula/schema/`](paula/schema/).

## Build and run

You need Rust, `pkg-config` and the SDL2 headers (headers only, libSDL2 is not linked):

- macOS: `brew install sdl2 pkg-config`
- Debian/Ubuntu: `sudo apt install libsdl2-dev libasound2-dev pkg-config`

```sh
cargo run --release --locked --manifest-path paula-gui/Cargo.toml -- songs/zouk-love-8-bits-was-enough/zouk-love.mod
cargo run --release --locked --manifest-path paula/Cargo.toml --bin paula-tui -- path/to/song.mod
```

Prebuilt `paula-tui` for Linux x86_64 or macOS Apple silicon:

```sh
curl -fsSL https://github.com/kizouker/paula-lib/releases/latest/download/install.sh | sh
```

More in [`paula/README.md`](paula/README.md).

### paula-mcp

```sh
cargo build --release --locked --manifest-path paula-mcp/Cargo.toml
paula-mcp/target/release/paula-mcp
```

Example MCP client configuration (run the server from the repository root):

```json
{
  "mcpServers": {
    "paula": {
      "command": "cargo",
      "args": ["run", "--locked", "--manifest-path", "paula-mcp/Cargo.toml"]
    }
  }
}
```

<img src="docs/assets/readme/h-goals.svg" alt="Goals" width="100%">

- **Creative co-pilot, not a jukebox.** The agent produces pattern data you can edit, never flat audio renders or copies of existing songs.
- **The real chip sound.** The ProTracker 2 engine from pt2-clone is compiled as-is and driven from Rust, so what you hear is what an Amiga plays.
- **Own sounds.** Kits are built from the author's own recordings and free sample libraries, converted to 8-bit with dither.

<img src="docs/assets/readme/h-conversion.svg" alt="8-bit sample conversion" width="100%">

ProTracker plays 8-bit mono samples, and 8363 Hz is the rate that plays back at the note C-2. Modern recordings (24-bit, 48 kHz, often stereo) are converted in four steps:

1. **Stereo to mono.** Average the channels: $x_m = \tfrac12(x_L + x_R)$.
2. **Low-pass, then resample to 8363 Hz.** Everything above the Nyquist frequency of 4181.5 Hz is filtered out first. Otherwise it folds down as aliasing: a 7000 Hz tone becomes $|7000 - 8363| = 1363$ Hz.
3. **Normalise** the peak to −0.3 dBFS, so the 256 levels are used fully.
4. **TPDF dither, then round to 8 bits.** Adding triangular noise of about ±1 step makes the rounding error independent of the signal. Distortion becomes a steady noise floor, at a cost of about 4.8 dB (SNR ≈ 45 dB for a full-scale sine instead of ≈ 50 dB).

<p align="center">
  <img src="docs/sample-conversion/figures/1_alias.png" alt="Aliasing when resampling to 8363 Hz" width="32%">
  <img src="docs/sample-conversion/figures/2_quantize.png" alt="8-bit quantisation with dither" width="32%">
  <img src="docs/sample-conversion/figures/3_moments.png" alt="Error moments" width="32%">
</p>

What is lost: everything above about 4 kHz, some attack sharpness, and the noise floor. Kick and bass keep most of their character because their energy sits below 1 kHz.

The full derivation, with formulas and figures, is on the [sample conversion page](https://kizouker.github.io/paula-lib/sample-conversion/). Sources: [`docs/sample-conversion/`](docs/sample-conversion/).

<img src="docs/assets/readme/h-layout.svg" alt="Repository layout" width="100%">

| Path | Contents |
|---|---|
| `paula/` | The engine crate (Rust over the C engine), `paula-tui`, `paula-play`, `paula-lint`, style files and schema |
| `paula-gui/` | The graphical player and studio |
| `paula-mcp/` | The MCP server |
| `crates/` | `pt2-dsp` (8-bit conversion math, also compiled to WebAssembly) and `pt2-viz` |
| `songs/` | Songs made with paula, with how they were made |
| `src/` | The ProTracker 2 engine from `pt2-clone`, kept unmodified |
| `pt_pal_editor/` | The palette editor from `pt2-clone` |
| `assets/starter-kit/` | The author's own starter samples and their provenance |
| `docs/` | Vision, requirements, process and the project website |

<img src="docs/assets/readme/h-specs.svg" alt="Planning and specs" width="100%">

- [Vision](docs/vision.md)
- [Non-functional requirements](docs/non-functional-requirements.md)
- [UX requirements](docs/ux-requirements.md)
- Requirements are GitHub issues labelled [`req`](https://github.com/kizouker/paula-lib/issues?q=label%3Areq)

<a id="credits-and-licence"></a>
<img src="docs/assets/readme/h-credits.svg" alt="Credits and licence" width="100%">

paula is MIT licensed, © 2026 Rickard Åberg (see [`LICENSE`](LICENSE)). It is built on the ProTracker 2
clone by Olav "8bitbubsy" Sørensen, [`8bitbubsy/pt2-clone`](https://github.com/8bitbubsy/pt2-clone): the
engine in `src/` keeps its own BSD-3-Clause licence ([`src/LICENSE.txt`](src/LICENSE.txt)). All
third-party licences are listed in [`LICENSES.txt`](LICENSES.txt). Sound credits are in
[`assets/starter-kit/PROVENANCE.md`](assets/starter-kit/PROVENANCE.md) and in each song's README.
