"""Bass 4, electronic and smooth, one sample at A1 (55 Hz), 1.2 s, 44.1 kHz 16-bit mono.
Bass 2 and 3 had a sidechain dip baked in 30-40 ms after the attack: a short blip, then a dip,
which is the 'pip' Rickard heard on channel 3. Bass 4 has no dip, a 10 ms attack and no filter sweep:
sine at the note plus a little of the 2nd and 3rd harmonic so it is heard on small speakers."""
import numpy as np
import soundfile as sf

SR = 44100
F = 55.0
t = np.arange(int(1.2 * SR)) / SR
x = np.sin(2 * np.pi * F * t) + 0.25 * np.sin(2 * np.pi * 2 * F * t) + 0.08 * np.sin(2 * np.pi * 3 * F * t)
env = np.minimum(t / 0.010, 1) * np.exp(-t / 0.9)
x = np.tanh(1.3 * x * env) / np.tanh(1.3)
x[-int(0.15 * SR):] *= np.linspace(1, 0, int(0.15 * SR))
x *= 0.9 / abs(x).max()
sf.write("bass4_A1.wav", x.astype(np.float32), SR, subtype="PCM_16")
print("bass4_A1.wav", round(len(x) / SR, 2), "s")
