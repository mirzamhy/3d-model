"""Suara miniatur: 48 kHz stereo, dibuat dari sintesis saja, panjang persis sama dengan project.json.
python make_audio.py  -> audio.wav
Tiap miniatur punya latar sendiri (kota, perkotaan, pelabuhan, pedesaan) di atas satu alunan akor yang sama."""
import json, os, wave
import numpy as np
A = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.path.join(A, "../../project.json"), encoding="utf-8"))
SR, T = 48000, float(J["video"]["duration"]); N = int(round(SR * T)); t = np.arange(N) / SR; rng = np.random.default_rng(7); out = np.zeros((N, 2))
SH = J["shots"]; bag = {}
for s in SH: a, b = bag.get(s["peta"], (1e9, 0)); bag[s["peta"]] = (min(a, s["start"]), max(b, s["end"]))

def derau(lo, hi, n=N, benih=1):  # derau pita lewat FFT
    X = np.fft.rfft(np.random.default_rng(benih).standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); X *= np.exp(-((np.log(np.maximum(f, 1)) - np.log(np.sqrt(lo * hi))) / (0.5 * np.log(hi / lo))) ** 2); y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)
def selubung(a, b, m=0.7): return np.clip((t - a + m / 2) / m, 0, 1) * np.clip((b + m / 2 - t) / m, 0, 1)
def tambah(y, v, pan=0.0): out[:, 0] += y * v * np.cos((pan + 1) * np.pi / 4); out[:, 1] += y * v * np.sin((pan + 1) * np.pi / 4)
def nada(mulai, f, d, v, pan=0.0, harm=((1, 1), (2, .35), (3, .12)), serang=0.006, luruh=3.0):
    i = int(mulai * SR); n = min(N - i, int(d * SR))
    if n <= 0 or i < 0: return
    x = np.arange(n) / SR; y = sum(a * np.sin(2 * np.pi * f * k * x) for k, a in harm) * np.minimum(1, x / serang) * np.exp(-x * luruh) * np.minimum(1, (d - x) / 0.05 + 1e-3); p = np.zeros(N); p[i:i + n] = y; tambah(p, v, pan)

# alunan: empat akor, tiap akor 3 detik, petikan lembut mirip kalimba
AK = [(261.63, 329.63, 392.0, 493.88), (220.0, 261.63, 329.63, 392.0), (174.61, 220.0, 261.63, 349.23), (196.0, 246.94, 293.66, 392.0)]
for k in range(int(np.ceil(T / 3))):
    c = AK[k % 4]; a = k * 3.0; e = selubung(a, a + 3, 1.2)
    for i, f in enumerate(c): tambah(np.sin(2 * np.pi * f / 2 * t + 0.6 * np.sin(2 * np.pi * 0.2 * t + i)) * e, 0.026, -0.5 + i / 3)
    for q, i in enumerate((0, 2, 1, 3, 2, 1)): nada(a + q * 0.5, c[i] * 2, 1.4, 0.052 if q else 0.075, (-1) ** q * 0.35, luruh=4.2)
    nada(a, c[0] / 4, 2.6, 0.10, 0, ((1, 1), (2, .2)), 0.02, 1.1)

a, b = bag["kota"]; e = selubung(a, b); tambah(derau(80, 420, benih=2) * e, 0.10, -0.2); s3 = [s for s in SH if s["peta"] == "kota"][-1]["start"]  # kereta dan genta perlintasan
g = np.exp(-((t - (s3 + 2.4)) / 1.7) ** 2); tambah(derau(45, 180, benih=3) * g, 0.34); tambah(derau(900, 3200, benih=4) * g, 0.05, 0.3)
for i in range(16): nada(s3 - 0.2 + i * 0.27, 1320 if i % 2 else 1100, 0.25, 0.035, 0.45, ((1, 1), (2.76, .4)), 0.002, 11)
for i in range(18): nada(s3 + 0.5 + i * 0.21 + (i % 2) * 0.03, 92, 0.12, 0.05, -0.1, ((1, 1), (2.3, .5)), 0.002, 26)
a, b = bag["perkotaan"]; e = selubung(a, b); tambah(derau(60, 380, benih=5) * e * (0.8 + 0.2 * np.sin(2 * np.pi * 0.31 * t)), 0.17, 0.2); tambah(derau(700, 2600, benih=6) * e, 0.018, -0.4)
nada(a + 5.1, 415, 0.28, 0.030, -0.6, ((1, 1), (1.26, .9), (2, .3)), 0.01, 1.5); nada(a + 6.3, 392, 0.16, 0.024, 0.6, ((1, 1), (1.26, .9)), 0.01, 1.5)
g = np.exp(-((t - (a + 10)) / 1.5) ** 2); tambah(derau(250, 900, benih=7) * g, 0.10, 0.1); tambah(np.sin(2 * np.pi * np.cumsum(520 + 60 * np.tanh((t - a - 10) * 1.2)) / SR) * g, 0.012, 0.1)
a, b = bag["pelabuhan"]; e = selubung(a, b); tambah(derau(180, 1500, benih=8) * e * (0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t) ** 2), 0.085, -0.3); tambah(derau(300, 2200, benih=9) * e * (0.55 + 0.45 * np.sin(2 * np.pi * 0.19 * t + 1) ** 2), 0.06, 0.4)
i0 = (t >= a + 8.4) & (t < a + 11.0); h = np.zeros(N); x = t[i0] - a - 8.4; h[i0] = sum(np.sin(2 * np.pi * f * x) / (k + 1) for k, f in enumerate((110, 138.6, 220, 330))) * np.minimum(1, x / 0.35) * np.minimum(1, (2.6 - x) / 0.6); tambah(h, 0.055, -0.3)
def kicau(mulai, f0, f1, d, v, pan): i = int(mulai * SR); n = min(N - i, int(d * SR)); x = np.arange(n) / SR; p = np.zeros(N); p[i:i + n] = np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR) * np.sin(np.pi * x / d) ** 2; tambah(p, v, pan)
for q in (1.2, 1.55, 1.9, 6.4, 6.8, 10.2): kicau(a + q, 1650, 1050, 0.26, 0.022, rng.uniform(-.7, .7))
a, b = bag["pedesaan"]; e = selubung(a, b); tambah(derau(4300, 5600, benih=10) * e * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 14 * t)) * 0.5), 0.016, 0.5); tambah(derau(200, 900, benih=11) * e * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t)), 0.06, -0.2)
for q in np.arange(0.5, b - a - 0.6, 0.83):
    p, f = rng.uniform(-.8, .8), rng.uniform(2300, 3300)
    for m in range(rng.integers(2, 5)): kicau(a + q + m * 0.13, f, f * rng.uniform(1.1, 1.35), 0.09, 0.024, p)
out *= (np.clip(t / 0.4, 0, 1) * np.clip((T - t) / 1.2, 0, 1))[:, None]; out = np.tanh(out * 1.3); out *= 10 ** (-1 / 20) / np.abs(out).max()
with wave.open(os.path.join(A, "audio.wav"), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
print("audio.wav", N / SR, "s, puncak", round(20 * np.log10(np.abs(out).max()), 2), "dBFS, rms", round(20 * np.log10(np.sqrt((out ** 2).mean())), 1))
