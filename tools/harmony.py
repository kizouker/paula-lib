#!/usr/bin/env python3
"""Find the key and the chords of any song (ticket L-12).

  uv run --with numpy --with scipy --with librosa tools/harmony.py song.wav [--bpm 80] [--start 0] [--json out.json]

The tonal part of the mix (HPSS) is turned into chroma (12 pitch classes per frame). The key is the
best Krumhansl-Kessler profile; each bar (16 sixteenths at the tempo) gets the major or minor triad
whose template fits its chroma best, with a small bonus for chords that belong to the key and for
keeping the previous chord, so one noisy bar does not flip the chord. Prints the key, the chord of
every bar and the most common 4-bar progression; --json writes them for play_along (--harmony).
"""
import argparse
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bassline import FLAT, MAJOR, MINOR, NAMES  # noqa: E402

PC = [FLAT.get(n, n) for n in NAMES]  # flats: C Db D Eb E F Gb G Ab A Bb B


def chord_templates():
    out = []
    for root in range(12):
        for quality, third in (("", 4), ("m", 3)):
            t = np.zeros(12)
            t[[root, (root + third) % 12, (root + 7) % 12]] = [1.0, 0.8, 0.9]
            out.append((f"{PC[root]}{quality}", root, quality, t / np.linalg.norm(t)))
    return out


def key_of(chroma_sum):
    best = None
    for tonic in range(12):
        for mode, prof in (("major", MAJOR), ("minor", MINOR)):
            r = np.corrcoef(chroma_sum, [prof[(i - tonic) % 12] for i in range(12)])[0, 1]
            if best is None or r > best[0]:
                best = (r, tonic, mode)
    return best


def in_key_chords(tonic, mode):
    """The diatonic triads of the key, as chord names."""
    steps = [0, 2, 4, 5, 7, 9, 11] if mode == "major" else [0, 2, 3, 5, 7, 8, 10]
    quals = ["", "m", "m", "", "", "m", "dim"] if mode == "major" else ["m", "dim", "", "m", "m", "", ""]
    names = {f"{PC[(tonic + s) % 12]}{q}" for s, q in zip(steps, quals) if q != "dim"}
    if mode == "minor":  # harmonic minor: the major V is common (F in B-flat minor)
        names.add(f"{PC[(tonic + 7) % 12]}")
    return names


def main():
    ap = argparse.ArgumentParser(description="Key and chords of a song.")
    ap.add_argument("file")
    ap.add_argument("--bpm", type=float, help="tempo (estimated if left out)")
    ap.add_argument("--start", type=float, default=None, help="time of beat 1 in seconds")
    ap.add_argument("--per", type=int, default=16, help="sixteenths per chord (16 = one per bar, 8 = half bar)")
    ap.add_argument("--json", help="write the result as JSON (for play_along --harmony)")
    a = ap.parse_args()

    import librosa

    y, sr = librosa.load(a.file, sr=22050, mono=True)
    if a.bpm is None:
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
        a.bpm = float(np.atleast_1d(tempo)[0])
        if a.start is None and len(beats):
            a.start = float(librosa.frames_to_time(beats[0], sr=sr))
    start = a.start or 0.0
    yh = librosa.effects.harmonic(y, margin=3.0)
    hop = 512
    chroma = librosa.feature.chroma_cqt(y=yh, sr=sr, hop_length=hop, bins_per_octave=36)
    times = librosa.times_like(chroma, sr=sr, hop_length=hop)

    r, tonic, mode = key_of(chroma.sum(axis=1))
    key = f"{PC[tonic]} {mode}"
    diatonic = in_key_chords(tonic, mode)
    temps = chord_templates()
    seg = 60 / a.bpm / 4 * a.per
    chords = []
    prev = None
    n = int((times[-1] - start) // seg)
    for i in range(n):
        sel = (times >= start + i * seg) & (times < start + (i + 1) * seg)
        c = chroma[:, sel].mean(axis=1)
        if c.max() < 0.15:
            chords.append("N")
            continue
        c = c / (np.linalg.norm(c) or 1)
        best = max(temps, key=lambda t: float(c @ t[3]) + (0.05 if t[0] in diatonic else 0)
                   + (0.03 if t[0] == prev else 0))
        prev = best[0]
        chords.append(best[0])

    # the most common progression of 4 chord CHANGES (repeats collapsed: Bbm Bbm Gb -> Bbm Gb)
    changes = [c for i, c in enumerate(chords) if c != "N" and (i == 0 or c != chords[i - 1])]
    grams = Counter(tuple(changes[i:i + 4]) for i in range(len(changes) - 3))
    prog = list(grams.most_common(1)[0][0]) if grams else changes[:4]
    order = []
    for ch in chords:
        if ch != "N" and ch not in order:
            order.append(ch)

    # sharp keys get sharp names (E minor: F#m, not Gbm); flat keys keep flats; never mixed
    sharp_keys = {("major", p) for p in (7, 2, 9, 4, 11, 6)} | {("minor", p) for p in (4, 11, 6, 1, 8)}
    if (mode, tonic) in sharp_keys:
        to_sharp = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}

        def sharp(ch):
            for f, s in to_sharp.items():
                if ch.startswith(f):
                    return s + ch[len(f):]
            return ch
        chords, prog, order = [sharp(c) for c in chords], [sharp(c) for c in prog], [sharp(c) for c in order]
        key = f"{sharp(PC[tonic])} {mode}"
        tonic_name = sharp(PC[tonic])
    else:
        tonic_name = PC[tonic]
    print(f"{a.file}: {a.bpm:.2f} BPM, beat 1 at {start:.2f} s")
    print(f"key: {key} (r = {r:.2f})")
    print(f"most common progression: {' | '.join(prog)}")
    per = "bar" if a.per == 16 else f"{a.per}/16 bar"
    for i in range(0, len(chords), 8):
        print(f"  {per} {i + 1:3d}-{min(i + 8, len(chords)):3d}: " + "  ".join(f"{c:4s}" for c in chords[i:i + 8]))
    counts = Counter(c for c in chords if c != "N")
    print("chords by how often: " + ", ".join(f"{k} x{v}" for k, v in counts.most_common(8)))
    if a.json:
        json.dump({"file": os.path.basename(a.file), "bpm": round(a.bpm, 3), "start_s": round(start, 3),
                   "key": key, "tonic": tonic_name, "mode": mode, "progression": prog,
                   "chords_in_order": order[:8], "per_sixteenths": a.per, "chords": chords},
                  open(a.json, "w"), indent=1)
        print(f"wrote {a.json}")


if __name__ == "__main__":
    main()
