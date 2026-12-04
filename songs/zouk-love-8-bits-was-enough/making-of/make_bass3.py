"""Bass 3, fully electronic, one sample at A1 (55 Hz), 1.2 s, 44.1 kHz 16-bit mono.
No thump (the falling sine in bass 2 sounded like a 'pip'). Instead:
  sine at the note (the sub) + a saw one octave up through a low-pass that closes fast
  (the 'pluck' of an analog synth bass), soft saturation, and the sidechain dip baked in
  (the level dips right after the attack and swells back, as when the kick ducks it)."""
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 44100
F = 55.0
t = np.arange(int(1.2 * SR)) / SR
sub = np.sin(2 * np.pi * F * t)
saw = 2 * ((2 * F * t) % 1.0) - 1
# low-pass that closes from 1800 Hz to 250 Hz: done in blocks of 5 ms
cut = 250 + 1550 * np.exp(-t / 0.08)
out = np.zeros_like(saw)
zi_len = 512
blk = int(0.005 * SR)
for i in range(0, len(t), blk):
    sos = butter(2, cut[i], "low", fs=SR, output="sos")
    seg = np.concatenate([saw[max(0, i - zi_len):i], saw[i:i + blk]])
    out[i:i + blk] = sosfilt(sos, seg)[-len(saw[i:i + blk]):]
x = 1.0 * sub + 0.45 * out
env = np.minimum(t / 0.004, 1) * (0.55 + 0.45 * np.exp(-t / 0.5))
duck = 1 - 0.6 * np.exp(-np.maximum(t - 0.03, 0) / 0.12) * (t > 0.03)
x = np.tanh(1.6 * x * env * duck) / np.tanh(1.6)
x[-int(0.12 * SR):] *= np.linspace(1, 0, int(0.12 * SR))
x *= 0.9 / abs(x).max()
sf.write("bass3_A1.wav", x.astype(np.float32), SR, subtype="PCM_16")
print("bass3_A1.wav", round(len(x) / SR, 2), "s")
