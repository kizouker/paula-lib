# Zouk love, 8 bits was enough

A Brazilian zouk song made with paula for Kiroween 2026: B-flat minor, 80 BPM, 3 min 48 s.
Every note is played by the ProTracker 2 engine on 4 Amiga channels, in 8-bit, vocal included.

| File | What it is |
|---|---|
| `zouk-love.mod` | The song. Open it in paula-gui or paula-tui, or in any ProTracker player |
| `zouk-love.m4a` | The same song rendered by `paula-play`, for listening without building anything |
| `zouk-love.paula.toml` | The style file the drums and the pad were generated from |
| `making-of/` | The kit, the bass style file and the scripts used to build the song (see below) |

## Play it

From the repository root (Rust toolchain and SDL2 headers installed, see the main README):

```sh
cargo run --release --locked --manifest-path paula-gui/Cargo.toml -- songs/zouk-love-8-bits-was-enough/zouk-love.mod
```

Or render it to a WAV file:

```sh
cargo run --release --locked --manifest-path paula/Cargo.toml --bin paula-play -- \
  songs/zouk-love-8-bits-was-enough/zouk-love.mod --wav zouk-love.wav
```

## Channels

| Channel | Part |
|---|---|
| 1 | kick on steps 1, 7, 9 |
| 2 | clap `xx.x...x........`, Rickard's own pattern from the Push 2 |
| 3 | a pad (minor chord, one per bar, dips under every kick); in the choruses an electronic bass |
| 4 | Rickard's vocal, 16 samples of 4 bars each |

## How it was made

1. **Analysis.** Tempo (80.0 BPM), key (B-flat minor) and the kick positions (steps 1, 7, 9 of 16)
   were measured from a reference zouk track, DJ Kakah "Multiverso". The reference audio is not in
   this repository.
2. **Rhythm by hand.** The clap pattern was played on an Ableton Push 2 along with the reference and
   read back from the taps: 76 claps in 40 s, on average 42 ms ahead of the beat. The hit on step 10
   was dropped: it flammed against the kick on step 9.
3. **Sounds chosen by ear** in a kick browser: a synthesised kick with only its sub and body kept
   (no mid, no click), Rickard's own hand clap, a pad, and "bass 4", a synthesised bass (sine plus a
   little of the 2nd and 3rd harmonic, soft attack). Earlier bass versions had a sidechain dip baked
   into the sound, which made a short "pip" at the start of every note; bass 4 has none.
4. **Drums, pad and bass.** `paula-play --score` builds the song twice from the same kit, once from
   `zouk-love.paula.toml` (pad on channel 3) and once from `making-of/zouk-love-bass.paula.toml`
   (bass on channel 3). `making-of/swap_ch3.py` takes the pad version and copies channel 3 of the bass
   version into the choruses.
5. **Vocal.** Rickard sang along to an earlier render. The voice was separated from the room sound
   with Demucs, cut into 4-bar pieces (12 s each) and stored as 16 samples at 5231 Hz (period 678,
   the longest piece that fits the engine's 64 KB sample limit). `making-of/add_voice.py` puts one
   piece at the start of each pattern on channel 4. The offsets were found by cross-correlating the
   take with the render the mic picked up.

The scripts in `making-of/` read source audio from the author's local sample archive, which is not
part of this repository; they are here to show the method.

## Sound credits

| Kit slot | Sound | Source and licence |
|---|---|---|
| 1 | kick | synthesised for paula (MIT, this repository) |
| 2 | bass 4 | synthesised for paula (MIT, this repository), `making-of/make_bass4.py` |
| 3 | clap | Rickard Åberg, own recording |
| 4 | pad (New Age minor chord) | FreePats project, made with ZynAddSubFX, CC0 1.0 |
| 5 | Rhodes chord (in the kit, not used in the song) | jRhodes3d by jlearman, CC BY 4.0 |
| 6-21 | vocal | Rickard Åberg, own recording |
