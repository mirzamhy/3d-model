"""
clay2final pure-stdlib + NumPy procedural 48 kHz stereo audio generator.
Produces an exact DURATION-second soundtrack with a soft pulse & mid-point swell.

Usage:
    python make_audio.py [output.wav] [duration_sec]
"""

import os
import sys
import wave
import numpy as np

SR = 48000
OUT_PATH = os.path.abspath(
    sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")
)
DURATION = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0
N = int(round(SR * DURATION))

t = np.linspace(0.0, DURATION, N, endpoint=False, dtype=np.float64)

# Warm ambient pad chord (Fmaj9)
freqs = (174.61, 220.00, 261.63, 329.63, 392.00)
pad_l = np.zeros(N, dtype=np.float64)
pad_r = np.zeros(N, dtype=np.float64)
for idx, f in enumerate(freqs):
    detune = 0.002 * (idx - 2)
    lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * (0.18 + 0.05 * idx) * t)
    pad_l += np.sin(2.0 * np.pi * (f * (1.0 - detune)) * t) * lfo / len(freqs)
    pad_r += np.sin(2.0 * np.pi * (f * (1.0 + detune)) * t) * lfo / len(freqs)

# Subtle 120 BPM kick/pulse envelope
beat = (t * 2.0) % 1.0
sub = np.sin(2.0 * np.pi * (52.0 + 48.0 * np.exp(-beat * 18.0)) * t) * np.exp(-beat * 7.5) * 0.42

# Mid-point cinematic transition riser/impact at DURATION * 0.5
drop_t = DURATION * 0.5
riser = np.exp(-((np.minimum(t, drop_t) - drop_t) ** 2) / 1.4) * (t < drop_t) * np.sin(
    2.0 * np.pi * (120.0 + 260.0 * (t / max(drop_t, 0.1)) ** 2) * t
) * 0.18
impact = np.exp(-np.maximum(t - drop_t, 0.0) * 3.8) * (t >= drop_t) * np.sin(2.0 * np.pi * 64.0 * t) * 0.45

# Smooth cosine fade-in/out
fade = np.ones(N, dtype=np.float64)
fi = int(SR * 0.25)
fo = int(SR * 0.45)
fade[:fi] = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0, 1, fi)))
fade[-fo:] = 0.5 * (1.0 + np.cos(np.pi * np.linspace(0, 1, fo)))

left = (pad_l * 0.55 + sub + riser + impact) * fade
right = (pad_r * 0.55 + sub + riser + impact) * fade

# Peak normalize to -1.0 dBFS
peak = max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-9)
gain = (10.0 ** (-1.0 / 20.0)) / peak
stereo = np.stack([left * gain, right * gain], axis=1)
pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
with wave.open(OUT_PATH, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

print(f"Wrote {OUT_PATH} ({N} samples, {DURATION:.3f}s, 48kHz stereo, peak=-1.0 dBFS)")
