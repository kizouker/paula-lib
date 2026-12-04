"""Put Rickard's vocal into channel 4 of base.mod as long 8-bit samples, one per pattern (4 bars = 12 s).
  - vocal: Demucs-separated vocals.wav of the take, high-passed at 100 Hz
  - rate: 3546895 / 678 = 5231 Hz, the rate Paula plays period 678 (D#-1) on a PAL Amiga, so 12 s of
    vocal lasts exactly one pattern at 80 BPM, speed 6
  - offsets (cross-correlation of the take against the render): song pass 1 starts at 20.76 s in the
    take, pass 2 (the app looped) at 127.63 s
  - order 0: kick + clap only (bass muted). Order 1: + bass. Order 2: + the 'bum bum' voice sung
    before the beat (8.76-20.76 s). Orders 3-17: the take. Order 18: instrumental outro.
  uv run --with soundfile --with numpy --with scipy python add_voice.py  -> zouk-final.mod
"""
import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt

PAL = 3546895
PERIOD = 678                              # D#-1: 12 s fits the engine limit of 65534 bytes
RATE = PAL / PERIOD                       # 5231.4 Hz
PATTERN_S = 12.0                          # 64 rows x 6 ticks x 2.5/80 s
P1, P2 = 20.76, 127.63
VOLUME = 48                               # sample volume (0-64), vocal a bit under the drums
FIRST_SLOT = 6

v, sr = sf.read("../../samples/voice-2026-12-04/stems/htdemucs/voice-raw/vocals.wav")
v = v.mean(axis=1) if v.ndim == 2 else v
v = sosfiltfilt(butter(2, 100, "high", fs=sr, output="sos"), v)
v /= abs(v).max()


def chunk(start, end=None):
    end = start + PATTERN_S if end is None else min(end, start + PATTERN_S)
    x = v[int(start * sr):int(end * sr)]
    x = resample_poly(x, 52314, 441000)    # 5231.4 Hz = RATE
    fade = int(0.01 * RATE)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    tpdf = (np.random.default_rng(1).random(len(x)) - np.random.default_rng(2).random(len(x)))
    q = np.clip(np.round(x * 127 + tpdf), -128, 127).astype(np.int8)
    return q.tobytes() if len(q) % 2 == 0 else q.tobytes() + b"\0"


# order -> vocal chunk (start s in the take, optional end)
plan = {2: (P1 - PATTERN_S, None)}
for i in range(9):                         # orders 3-11: pass 1, chunk 8 cut where pass 2 starts
    s = P1 + PATTERN_S * i
    plan[3 + i] = (s, P2 if i == 8 else None)
for j in range(6):                         # orders 12-17: pass 2
    plan[12 + j] = (P2 + PATTERN_S * j, None)

m = bytearray(open("base.mod", "rb").read())
assert m[1080:1084] == b"M.K."
song_len = m[950]
orders = list(m[952:952 + song_len])
n_pat = max(m[952:952 + 128]) + 1
assert orders == list(range(song_len)) == list(range(19)), "expects one unique pattern per order"
pat0 = 1084
data0 = pat0 + n_pat * 1024


def cell(pat, row, ch):
    return pat0 + pat * 1024 + row * 16 + ch * 4


# mute the bass (channel 3) in order 0
for row in range(64):
    o = cell(orders[0], row, 2)
    m[o:o + 4] = b"\0\0\0\0"

new_data = b""
for k, (order, (start, end)) in enumerate(sorted(plan.items())):
    slot = FIRST_SLOT + k
    assert slot <= 31
    data = chunk(start, end)
    assert len(data) <= 65534, (slot, len(data))  # pt2-clone engine limit
    h = 20 + 30 * (slot - 1)
    name = f"voice {order:02d} @{start:6.2f}s".encode()[:22]
    m[h:h + 22] = name.ljust(22, b"\0")
    m[h + 22:h + 24] = (len(data) // 2).to_bytes(2, "big")
    m[h + 24] = 0                          # finetune
    m[h + 25] = VOLUME
    m[h + 26:h + 28] = (0).to_bytes(2, "big")
    m[h + 28:h + 30] = (1).to_bytes(2, "big")   # no loop
    o = cell(orders[order], 0, 3)
    m[o:o + 4] = bytes([(slot & 0xF0) | (PERIOD >> 8), PERIOD & 0xFF, (slot & 0x0F) << 4, 0])
    new_data += data
    print(f"slot {slot}: {name.decode()} ({len(data)} bytes) -> order {order}, channel 4, row 0")

# slots 6.. had no data, so their data goes right after the existing sample data, in slot order
open("zouk-final.mod", "wb").write(bytes(m) + new_data)
print(f"wrote zouk-final.mod ({len(m) + len(new_data)} bytes)")
