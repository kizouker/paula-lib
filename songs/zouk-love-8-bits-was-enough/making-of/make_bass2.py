"""Bass 2 as one sample at A1 (55 Hz): the Karoryfer A1 note with a synth thump at its own pitch and the
sidechain 'suck' baked in, the same recipe as play_along.py bass2_note. 1.2 s, 44.1 kHz 16-bit mono."""
import numpy as np
import soundfile as sf

SR = 44100
SUCK, SWELL, THUMP = 0.9, 0.12, 0.9
b, sr = sf.read("../../samples/free-heavy-2026-11-21/originals/karoryfer_darkblack_a2_f.wav")
b = b.mean(axis=1) if b.ndim == 2 else b
assert sr == SR
b = b[: int(1.2 * SR)]
t = np.arange(len(b)) / SR
f = 55.0
thump = np.sin(2 * np.pi * np.cumsum(f + f * np.exp(-t / 0.02)) / SR) * np.exp(-t / 0.035)
swell = 1 - SUCK * np.exp(-np.maximum(t - 0.04, 0) / SWELL)
x = THUMP * thump + 1.2 * (b / abs(b).max()) * swell
x = 0.9 * np.tanh(1.8 * x) / np.tanh(1.8 * abs(x).max())
x[-int(0.1 * SR):] *= np.linspace(1, 0, int(0.1 * SR))
sf.write("bass2_A1.wav", x.astype(np.float32), SR, subtype="PCM_16")
print("bass2_A1.wav", len(x) / SR, "s")
