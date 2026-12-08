#!/usr/bin/env python3
"""Show which bass notes a song plays (ticket L-4).

  uv run --with numpy --with matplotlib tools/bassline.py song.mod --channel 3 [--png out.png]
  uv run --with numpy --with matplotlib --with librosa tools/bassline.py song.wav --bpm 80 [--start 0.0] [--png out.png]

.mod: the notes are read straight from the pattern data of one channel (exact). Note names are the
      tracker's names (C-2 = period 428), so they match what paula-gui and paula-tui show.
audio: the bass band (below 250 Hz) is pitch-tracked with pYIN and quantised to 16 steps per bar;
      --bpm and --start (the time of beat 1, in seconds) place the grid. Without --bpm the tempo
      is estimated. Note names are concert pitch (A4 = 440 Hz).
Prints one line per note (bar, step, note, length), the key the notes fit best, and draws a piano
roll: time across, notes up, bars as vertical lines, notes outside the key in pink.
"""
import argparse
import math
import sys
from collections import Counter

import numpy as np

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT = {"C#": "Db", "D#": "Eb", "F#": "Gb", "G#": "Ab", "A#": "Bb"}
# Krumhansl-Kessler key profiles
MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
MAJOR_STEPS, MINOR_STEPS = [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 8, 10]


def name(midi, tracker=False):
    """Note name with flats (Bb, Eb, Gb, Ab, Db), as in B-flat minor; never mixed with sharps.
    tracker=True: ProTracker octave numbers (C-2 = period 428) and the 3-character form (F-1, Bb1)."""
    n = FLAT.get(NAMES[midi % 12], NAMES[midi % 12])
    if tracker:
        return f"{n if len(n) == 2 else n + '-'}{midi // 12 - 3}"
    return f"{n}{midi // 12 - 1}"


# ---------------------------------------------------------------- .mod
PAL = 3546895


def mod_notes(path, channel):
    """[(time s, midi-like note number, length s)] for one channel, following the order list,
    Fxx speed/BPM, Dxx pattern break and Bxx position jump (each position played once)."""
    m = open(path, "rb").read()
    if m[1080:1084] not in (b"M.K.", b"M!K!", b"FLT4", b"4CHN"):
        sys.exit(f"{path}: not a 4-channel ProTracker MOD")
    song_len = m[950]
    orders = list(m[952:952 + song_len])
    speed, bpm, t = 6, 125, 0.0
    notes = []
    pos = 0
    seen = set()
    start_row = 0
    while pos < song_len and pos not in seen:
        seen.add(pos)
        pat = orders[pos]
        nxt, row_next = pos + 1, 0
        for row in range(start_row, 64):
            cells = [m[1084 + pat * 1024 + row * 16 + c * 4:1084 + pat * 1024 + row * 16 + c * 4 + 4] for c in range(4)]
            brk = None
            for c, b in enumerate(cells):
                eff, prm = b[2] & 0x0F, b[3]
                if eff == 0xF and prm:
                    speed, bpm = (prm, bpm) if prm < 32 else (speed, prm)
                elif eff == 0xD:
                    brk = ("D", (prm >> 4) * 10 + (prm & 15))
                elif eff == 0xB:
                    brk = ("B", prm)
            b = cells[channel - 1]
            period = ((b[0] & 0x0F) << 8) | b[1]
            if period:
                semis = 12 * math.log2(428 / period)
                notes.append([t, int(round(semis)) + 60, None])  # 60 = C-2 in tracker naming
            t += speed * 2.5 / bpm
            if brk:
                kind, val = brk
                if kind == "D":
                    row_next = val
                else:
                    nxt = val
                break
        pos, start_row = nxt, row_next
    for i, n in enumerate(notes):  # a note lasts until the next note on the channel
        n[2] = (notes[i + 1][0] if i + 1 < len(notes) else t) - n[0]
    return notes, 4 * speed * 2.5 / bpm * 16 / 4, True  # bar = 16 rows


# ---------------------------------------------------------------- audio
def audio_notes(path, bpm, start):
    import librosa

    from scipy.signal import butter, sosfiltfilt

    y, sr = librosa.load(path, sr=22050, mono=True)
    # keep the tonal part (drops kick and clap, which are percussive), then only the bass band
    y = librosa.effects.harmonic(y, margin=4.0)
    y = sosfiltfilt(butter(4, 200, "low", fs=sr, output="sos"), y).astype(np.float32)
    if bpm is None:
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
        bpm = float(np.atleast_1d(tempo)[0])
        if bpm <= 0:  # a bass stem can be too smooth for the beat tracker: use the unfiltered file
            tempo, beats = librosa.beat.beat_track(y=librosa.load(path, sr=22050, mono=True)[0], sr=sr)
            bpm = float(np.atleast_1d(tempo)[0])
        if bpm <= 0:
            sys.exit("could not find the tempo: give --bpm")
        if start is None and len(beats):
            start = float(librosa.frames_to_time(beats[0], sr=sr))
        print(f"tempo estimated: {bpm:.1f} BPM, beat 1 at {start or 0:.2f} s (give --bpm/--start to fix)")
    start = start or 0.0
    hop = 256
    f0, voiced, prob = librosa.pyin(y, fmin=30, fmax=200, sr=sr, frame_length=4096, hop_length=hop)
    times = librosa.times_like(f0, sr=sr, hop_length=hop)
    step = 60 / bpm / 4
    spec = np.abs(librosa.stft(y, n_fft=8192, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=8192)

    def energy(frames, hz):
        k = int(np.argmin(np.abs(freqs - hz)))
        return float(spec[max(k - 1, 0):k + 2, frames].mean())

    # one pitch per 16th step: median of the voiced frames from 40 % to 100 % of the step, so the
    # kick that starts the step is not measured; then fold octave errors down when the
    # sub-octave holds clear energy (pYIN often locks onto the 2nd harmonic of a bass)
    # bass chroma: which of the 12 pitch classes the bass band holds, frame by frame. A kick sweeps
    # in pitch and smears across classes; a bass note stays on one. The pitch class comes from the
    # chroma, the octave from pYIN.
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, fmin=librosa.note_to_hz("C1"),
                                        n_octaves=3, bins_per_octave=36)
    per_step = []
    n_steps = int((times[-1] - start) / step)
    for s in range(n_steps):
        sel = np.nonzero((times >= start + (s + 0.25) * step) & (times < start + (s + 1) * step))[0]
        if len(sel) == 0:
            per_step.append(None)
            continue
        c = chroma[:, sel].mean(axis=1)
        if c.max() < 0.5 or c.max() < 1.6 * np.median(c):  # no clear pitch class: rest
            per_step.append(None)
            continue
        pc = int(np.argmax(c))
        f = f0[sel][voiced[sel] & ~np.isnan(f0[sel])]
        octave_ref = float(np.median(f)) if len(f) else 55.0
        ref = librosa.hz_to_midi(octave_ref)
        # the note of class pc nearest to pYIN's estimate, kept in the bass range (C1-B2)
        midi = min((m for m in range(24, 48) if m % 12 == pc), key=lambda m: abs(m - ref))
        per_step.append(midi)
    if per_step:
        notes = []
        for s, midi in enumerate(per_step):
            if midi is None:
                continue
            if notes and notes[-1][1] == midi and s > 0 and per_step[s - 1] == midi:
                notes[-1][2] += step
            else:
                notes.append([start + s * step, midi, step])
        return notes, 16 * step, False, start
    for s in range(n_steps):
        t0 = start + (s + 0.4) * step
        sel = np.nonzero((times >= t0) & (times < start + (s + 1) * step))[0]
        f = f0[sel][voiced[sel] & ~np.isnan(f0[sel])]
        if len(f) < max(2, len(sel) // 3):
            per_step.append(None)
            continue
        hz = float(np.median(f))
        if hz / 2 >= 30 and energy(sel, hz / 2) > 0.5 * energy(sel, hz):
            hz /= 2
        per_step.append(int(round(librosa.hz_to_midi(hz))))
    notes = []
    for s, midi in enumerate(per_step):
        if midi is None:
            continue
        if notes and notes[-1][1] == midi and per_step[s - 1] == midi:
            notes[-1][2] += step  # same note held over the next step
        else:
            notes.append([start + s * step, midi, step])
    return notes, 16 * step, False, start


# ---------------------------------------------------------------- key, listing, picture
def best_key(notes):
    hist = [0.0] * 12
    for _, midi, length in notes:
        hist[midi % 12] += length
    scores = []
    for tonic in range(12):
        for mode, prof, steps in (("major", MAJOR, MAJOR_STEPS), ("minor", MINOR, MINOR_STEPS)):
            rot = [prof[(i - tonic) % 12] for i in range(12)]
            r = np.corrcoef(hist, rot)[0, 1] if sum(hist) else 0
            scores.append((r, tonic, mode, {(tonic + s) % 12 for s in steps}))
    scores.sort(key=lambda s: -s[0])
    return scores[0], scores[1]


def main():
    ap = argparse.ArgumentParser(description="Show the bass notes of a song (.mod or audio).")
    ap.add_argument("file")
    ap.add_argument("--channel", type=int, default=3, help="MOD channel with the bass (1-4, default 3)")
    ap.add_argument("--bpm", type=float, help="audio: tempo (estimated if left out)")
    ap.add_argument("--start", type=float, help="audio: time of beat 1 in seconds")
    ap.add_argument("--png", help="write the piano roll to this file")
    ap.add_argument("--bars", type=int, default=0, help="only the first N bars (0 = all)")
    ap.add_argument("--clean", action="store_true",
                    help="audio: drop one-step blips (glides, vibrato) and fold notes into one octave "
                         "(E1-D#2), so the line itself shows; merges repeats")
    a = ap.parse_args()

    if a.file.lower().endswith(".mod"):
        notes, bar, tracker = mod_notes(a.file, a.channel)
        origin = 0.0
        src = f"{a.file}, channel {a.channel} (pattern data)"
    else:
        notes, bar, tracker, origin = audio_notes(a.file, a.bpm, a.start)
        src = f"{a.file} (pitch-tracked bass band)"
    if a.bars:
        notes = [n for n in notes if n[0] - origin < a.bars * bar]
    if a.clean and not tracker:
        step0 = bar / 16
        kept = []
        for t, midi, length in notes:
            if length < 1.5 * step0:  # one-step blips: glides and vibrato between notes
                continue
            midi = 28 + (midi - 28) % 12  # fold into E1 (28) .. D#2 (39)
            if kept and kept[-1][1] == midi and t - (kept[-1][0] + kept[-1][2]) < 2.5 * step0:
                kept[-1][2] = t + length - kept[-1][0]  # same note again right after: one long note
            else:
                kept.append([t, midi, length])
        notes = kept
        src += ", cleaned"
    if not notes:
        sys.exit("no bass notes found")

    (r, tonic, mode, in_key), (r2, tonic2, mode2, _) = best_key(notes)
    tname = FLAT.get(NAMES[tonic], NAMES[tonic])
    t2 = FLAT.get(NAMES[tonic2], NAMES[tonic2])
    close = "  (a bass line alone often cannot tell these apart)" if r - r2 < 0.05 else ""
    print(f"{src}: {len(notes)} notes; key: {tname} {mode} (r = {r:.2f}), next {t2} {mode2} (r = {r2:.2f}){close}")
    count = Counter(name(n[1], tracker) for n in notes)
    print("most played: " + ", ".join(f"{k} x{v}" for k, v in count.most_common(8)))
    step = bar / 16
    for t, midi, length in notes:
        k = int(round((t - origin) / step))  # the 16th step this note starts on, counted from 0
        b, s = k // 16 + 1, k % 16 + 1
        flag = "" if midi % 12 in in_key else "   <- outside the key"
        print(f"bar {b:3d} step {s:2d}  {name(midi, tracker):5s} {length:5.2f} s{flag}")

    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        BG, GRID, CYAN, PINK, LIGHT = "#0b0f1a", "#1c2438", "#00e5ff", "#ff2e97", "#e4e4e7"
        # only the notes that are played get a row, low to high, with thick bars
        used = sorted({n[1] for n in notes})
        row = {m: i for i, m in enumerate(used)}
        fig, ax = plt.subplots(figsize=(16, 1.2 + 0.55 * len(used)), facecolor=BG)
        ax.set_facecolor(BG)
        for t, midi, length in notes:
            col = CYAN if midi % 12 in in_key else PINK
            ax.add_patch(plt.Rectangle(((t - origin) / bar, row[midi] - 0.42), max(length / bar, 0.04), 0.84,
                                       color=col, ec=BG, lw=0.8))
        end = max((n[0] - origin + n[2]) / bar for n in notes)
        for b in range(int(end) + 2):
            ax.axvline(b, color=GRID, lw=1, zorder=0)
        for i in range(len(used)):
            ax.axhspan(i - 0.5, i + 0.5, color="#11182a" if i % 2 else BG, zorder=0)
        ax.set_xlim(0, end + 0.1)
        ax.set_ylim(-0.5, len(used) - 0.5)
        ax.set_yticks(range(len(used)))
        ax.set_yticklabels([name(m, tracker) for m in used], color=LIGHT, fontsize=13, fontweight="bold")
        ax.set_xlabel("bar", color=LIGHT)
        ax.tick_params(colors=LIGHT)
        for s in ax.spines.values():
            s.set_color(GRID)
        ax.set_title(f"bass notes: {src}   key: {tname} {mode}   (pink = outside the key)", color=PINK, loc="left")
        fig.tight_layout()
        fig.savefig(a.png, dpi=120, facecolor=BG)
        print(f"wrote {a.png}")


if __name__ == "__main__":
    main()
