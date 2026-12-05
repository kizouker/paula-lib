#!/usr/bin/env python3
"""See the bass notes scroll by while a song plays (ticket L-10).

  uv run --with numpy --with sounddevice --with soundfile tools/bass_scroll.py songs/zouk-love-8-bits-was-enough/zouk-love.mod --channel 3
  uv run --with numpy --with sounddevice --with soundfile --with librosa --with scipy tools/bass_scroll.py bass.wav --bpm 80 --play song.wav
  uv run --with numpy --with sounddevice --with soundfile --with librosa --with scipy tools/bass_scroll.py --song any-song.m4a [--bpm 96]
      (any song: Demucs separates its bass once, cached in .paula-stems/ next to the song)

The roll: one row per note that occurs (low at the bottom), one column per 16th step, the playhead
fixed in the middle (past to the left, coming notes to the right), | = bar line. The note sounding
now is shown in large letters. space = pause, q = quit. --device argon plays on that output.
"""
import argparse
import json
import os
import select
import subprocess
import sys
import tempfile
import termios
import threading
import time
import tty

import numpy as np
import sounddevice as sd
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bassline  # noqa: E402  (same folder)

PINK, CYAN, GOLD, DIM, LIGHT, RESET = ("\033[38;5;213m", "\033[38;5;51m", "\033[38;5;227m",
                                       "\033[38;5;240m", "\033[38;5;252m", "\033[0m")
RED = "\033[38;5;88m"  # dark red: the bass (Rickard 2026-12-05)
BOLD, INV = "\033[1m", "\033[7m"


def render_mod(path):
    """Render a .mod with paula-play (the real engine) and return the WAV path."""
    here = os.path.dirname(os.path.abspath(__file__))
    play = os.path.join(here, "..", "paula", "target", "release", "paula-play")
    if not os.path.exists(play):
        sys.exit("build paula-play first: cargo build --release --manifest-path paula/Cargo.toml")
    out = os.path.join(tempfile.mkdtemp(), "song.wav")
    subprocess.run([play, path, "--wav", out], check=True, capture_output=True)
    return out


def main():
    ap = argparse.ArgumentParser(description="Scrolling bass notes while a song plays.")
    ap.add_argument("file", nargs="?", help=".mod, or an audio file to take the bass notes from")
    ap.add_argument("--song", help="any song (wav/m4a/mp3): separate its bass with Demucs (cached), "
                                   "follow the bass while the whole song plays")
    ap.add_argument("--channel", type=int, default=3, help=".mod: the bass channel (default 3)")
    ap.add_argument("--bpm", type=float, help="audio: tempo")
    ap.add_argument("--start", type=float, help="audio: time of beat 1")
    ap.add_argument("--play", help="audio: play this file instead (e.g. the full song while the notes come from its bass stem)")
    ap.add_argument("--clean", action="store_true", help="audio: drop glides, fold to one octave")
    ap.add_argument("--device", help="sound output, part of its name (e.g. argon)")
    ap.add_argument("--export", help="write the notes as JSON for paula-bass (Rust) and exit")
    a = ap.parse_args()
    if a.song:
        a.file, a.play, a.clean = bass_stem(a.song), a.song, True
    elif not a.file:
        ap.error("give a file, or --song <any song>")

    if a.file.lower().endswith(".mod"):
        notes, bar, tracker = bassline.mod_notes(a.file, a.channel)
        origin = 0.0
        wav = render_mod(a.file)
    else:
        notes, bar, tracker, origin = bassline.audio_notes(a.file, a.bpm, a.start)
        if a.clean:
            step0 = bar / 16
            kept = []
            for t, midi, length in notes:
                if length < 1.5 * step0:
                    continue
                midi = 28 + (midi - 28) % 12
                if kept and kept[-1][1] == midi and t - (kept[-1][0] + kept[-1][2]) < 2.5 * step0:
                    kept[-1][2] = t + length - kept[-1][0]
                else:
                    kept.append([t, midi, length])
            notes = kept
        wav = a.play or a.file
    if not notes:
        sys.exit("no bass notes found")
    step = bar / 16
    used = sorted({n[1] for n in notes})
    if a.export:  # for paula-bass (the Rust roll, ticket L-13): the notes and the file to play
        with open(a.export, "w") as f:
            json.dump({"wav": os.path.abspath(as_wav(wav)), "step": step, "origin": origin,
                       "notes": [[float(s), int(m), float(n)] for s, m, n in notes],
                       "names": {str(m): bassline.name(m, tracker) for m in used}}, f)
        return
    audio, sr = sf.read(as_wav(wav), dtype="float32", always_2d=True)
    if audio.shape[1] == 1:
        audio = np.repeat(audio, 2, axis=1)

    pos = [0]
    paused = [False]
    stop = threading.Event()

    def callback(out, frames, _t, _s):
        if paused[0]:
            out[:] = 0
            return
        p = pos[0]
        chunk = audio[p:p + frames]
        out[:len(chunk)] = chunk
        out[len(chunk):] = 0
        pos[0] = p + frames
        if pos[0] >= len(audio):
            stop.set()

    def note_at(t):
        for s, midi, length in notes:
            if s <= t < s + length:
                return midi
        return None

    def draw(t):
        cols = max(40, os.get_terminal_size().columns - 10)
        half = cols // 2
        k_now = int((t - origin) // step)
        lines = []
        now = note_at(t)
        big = bassline.name(now, tracker) if now is not None else "-"
        bar_no = k_now // 16 + 1
        lines.append(f"{BOLD}{PINK}  NOW  {big:6s}{RESET}{DIM}   bar {bar_no:3d}  step {k_now % 16 + 1:2d}   "
                     f"{t:6.1f} s   space pause  q quit{RESET}")
        for midi in reversed(used):
            row = []
            for c in range(cols):
                k = k_now - half + c
                ts = origin + k * step + step / 2
                on = any(s <= ts < s + length and m == midi for s, m, length in notes)
                ch = "█" if on else ("|" if k % 16 == 0 else ("·" if k % 4 == 0 else " "))
                if c == half:
                    row.append((PINK + INV if on else GOLD) + ("█" if on else "┃") + RESET)
                elif on:
                    row.append((RED if c > half else DIM) + "█" + RESET)
                else:
                    row.append(DIM + ch + RESET)
            label = f"{BOLD}{PINK if midi == now else LIGHT}{bassline.name(midi, tracker):>5s}{RESET} "
            lines.append(label + "".join(row))
        sys.stdout.write("\033[H" + "\n".join(l + "\033[K" for l in lines) + "\033[J")
        sys.stdout.flush()

    old = termios.tcgetattr(sys.stdin) if sys.stdin.isatty() else None
    sys.stdout.write("\033[2J\033[?25l")
    try:
        if old:
            tty.setcbreak(sys.stdin)
        with sd.OutputStream(samplerate=sr, channels=2, dtype="float32", callback=callback, device=device(a.device)):
            while not stop.is_set():
                draw(pos[0] / sr)
                if old and select.select([sys.stdin], [], [], 0.05)[0]:
                    k = sys.stdin.read(1)
                    if k in ("q", "Q", "\x1b", ""):
                        break
                    if k == " ":
                        paused[0] = not paused[0]
                elif not old:
                    time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        if old:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)
        sys.stdout.write(RESET + "\033[?25h\n")


def as_wav(path):
    """WAV and FLAC are read directly; anything else (m4a, mp3, ...) is converted once with ffmpeg
    into .paula-stems/ next to the file."""
    if path.lower().endswith((".wav", ".flac")):
        return path
    cache = os.path.join(os.path.dirname(os.path.abspath(path)), ".paula-stems")
    os.makedirs(cache, exist_ok=True)
    out = os.path.join(cache, os.path.splitext(os.path.basename(path))[0] + ".wav")
    if not os.path.exists(out):
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-ar", "44100", out],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"could not read {path}: install ffmpeg (brew install ffmpeg)\n{r.stderr[-400:]}")
    return out


def bass_stem(song):
    """The bass of any song, separated by Demucs once and cached in .paula-stems/ next to the song."""
    song = os.path.abspath(song)
    base = os.path.splitext(os.path.basename(song))[0]
    cache = os.path.join(os.path.dirname(song), ".paula-stems")
    stem = os.path.join(cache, "htdemucs", base, "bass.wav")
    if os.path.exists(stem):
        return stem
    print(f"separating the bass of {os.path.basename(song)} with Demucs (first time only, about 30 s)...", flush=True)
    cmd = ["uv", "run", "--python", "3.11", "--with", "demucs", "--with", "soundfile", "--with", "torchaudio<2.9",
           "--with", "torch<2.9", "python", "-m", "demucs", "--two-stems", "bass", "-n", "htdemucs", "-o", cache, song]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(stem):
        sys.exit("Demucs failed:\n" + r.stderr[-800:])
    return stem


def device(part):
    """The sounddevice output whose name contains `part` (any case), or None = default."""
    if not part:
        return None
    for i, d in enumerate(sd.query_devices()):
        if d["max_output_channels"] > 0 and part.lower() in d["name"].lower():
            return i
    names = [d["name"] for d in sd.query_devices() if d["max_output_channels"] > 0]
    sys.exit(f"no output matches {part!r}; outputs: {', '.join(names)}")


if __name__ == "__main__":
    main()
