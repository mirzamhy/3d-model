"""
Generate 20.00s synced electronic / drift-phonk soundtrack (48 kHz 16-bit stereo WAV)
with exact beat drop at t = 7.60s (126 BPM, Bar 5 downbeat aligned to 7.60s).
"""
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 20.0
N = int(SR * DUR)
DROP = 7.60
BPM = 126.0
BEAT = 60.0 / BPM  # 0.47619s -> 16 beats = 7.619s (align bar 5 exactly to 7.60s!)

t = np.arange(N, dtype=np.float64) / SR
rng = np.random.default_rng(2026)

left = np.zeros(N, dtype=np.float64)
right = np.zeros(N, dtype=np.float64)


def add_stereo(sig, start_s, gain_l=1.0, gain_r=1.0):
    i0 = int(start_s * SR)
    if i0 >= N:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    m = min(len(sig), N - i0)
    left[i0:i0 + m] += sig[:m] * gain_l
    right[i0:i0 + m] += sig[:m] * gain_r


def synth_kick(dur=0.28, pitch_hi=150.0, pitch_lo=42.0, drive=2.1):
    ns = int(dur * SR)
    tt = np.arange(ns) / SR
    f = pitch_lo + (pitch_hi - pitch_lo) * np.exp(-tt * 28.0)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-tt * 10.5)
    click = rng.normal(0, 1, ns) * np.exp(-tt * 120.0) * 0.25
    return np.tanh((body + click) * drive) * 0.72


def synth_snare(dur=0.18, tone=195.0):
    ns = int(dur * SR)
    tt = np.arange(ns) / SR
    noise = rng.normal(0, 1, ns)
    sos = butter(3, [1400, 9000], btype='bandpass', fs=SR, output='sos')
    n_filt = sosfilt(sos, noise) * np.exp(-tt * 22.0)
    body = np.sin(2.0 * np.pi * tone * tt) * np.exp(-tt * 28.0) * 0.55
    return np.tanh((n_filt * 0.85 + body) * 1.4) * 0.45


def synth_hat(dur=0.055, open_hat=False):
    ns = int((0.18 if open_hat else dur) * SR)
    tt = np.arange(ns) / SR
    noise = rng.normal(0, 1, ns)
    sos = butter(3, 6800, btype='highpass', fs=SR, output='sos')
    decay = 16.0 if open_hat else 68.0
    return sosfilt(sos, noise) * np.exp(-tt * decay) * (0.16 if open_hat else 0.13)


def synth_cowbell(freq, dur=0.18):
    ns = int(dur * SR)
    tt = np.arange(ns) / SR
    # Classic 808 detuned dual square cowbell motif
    sq1 = np.sign(np.sin(2.0 * np.pi * freq * tt))
    sq2 = np.sign(np.sin(2.0 * np.pi * (freq * 1.498) * tt))
    raw = (sq1 + sq2) * 0.5
    sos = butter(3, [freq * 0.8, min(freq * 4.5, 11000)], btype='bandpass', fs=SR, output='sos')
    return sosfilt(sos, raw) * np.exp(-tt * 14.0) * 0.28


def synth_bass(freq, dur=0.22, drive=2.6):
    ns = int(dur * SR)
    tt = np.arange(ns) / SR
    saw = 2.0 * ((freq * tt) % 1.0) - 1.0
    sub = np.sin(2.0 * np.pi * (freq * 0.5) * tt)
    raw = sub * 0.68 + saw * 0.42
    sos = butter(3, 340, btype='lowpass', fs=SR, output='sos')
    env = np.minimum(1.0, tt / 0.008) * np.exp(-tt * 4.2)
    return np.tanh(sosfilt(sos, raw) * drive) * env * 0.52


# ----------------------------------------------------------------------------
# 1. INTRO (0.00 -> 7.42s) — Filtered breakbeat + pulsing dark bass + riser
# ----------------------------------------------------------------------------
intro_grid = np.arange(0.0, DROP - 0.18, BEAT)
for idx, bt in enumerate(intro_grid):
    step = idx % 8
    # Kick pattern
    if step in (0, 3, 6):
        k = synth_kick(0.24, 130.0, 46.0, 1.5) * (0.48 + 0.025 * idx)
        add_stereo(k, bt, 1.0, 1.0)
    # Tight crisp hats
    add_stereo(synth_hat(open_hat=(step == 4)) * 0.72, bt + BEAT * 0.5, 0.85, 1.15)
    # Pulsing intro bass (F1 / G#1 / C#2)
    bnotes = [43.65, 43.65, 51.91, 43.65, 49.00, 49.00, 38.89, 43.65]
    add_stereo(synth_bass(bnotes[step], BEAT * 0.9, 1.8) * 0.55, bt, 0.95, 0.95)
    # Rising snare buildup near drop (5.6 -> 7.42s)
    if bt >= 5.6:
        add_stereo(synth_snare(0.14, 210) * (0.55 + 0.45 * ((bt - 5.6) / 1.8)), bt, 1.0, 1.0)
        if bt >= 6.4:
            add_stereo(synth_snare(0.10, 225) * 0.55, bt + BEAT * 0.5, 1.05, 0.95)
        if bt >= 6.95:
            add_stereo(synth_snare(0.08, 240) * 0.65, bt + BEAT * 0.25, 0.9, 1.1)
            add_stereo(synth_snare(0.08, 240) * 0.65, bt + BEAT * 0.75, 1.1, 0.9)

# Turbo/noise riser peaking at t = 7.40s -> tight silence gap (7.42..7.60s)
riser_mask = (t >= 3.2) & (t < 7.42)
rt = (t[riser_mask] - 3.2) / (7.42 - 3.2)
riser_noise = rng.normal(0, 1, riser_mask.sum())
sos_hi = butter(3, 1800, btype='highpass', fs=SR, output='sos')
riser_f = sosfilt(sos_hi, riser_noise) * (rt ** 2.3) * 0.26
riser_sweep = np.sin(2.0 * np.pi * np.cumsum(260 + 2400 * (rt ** 2.6)) / SR) * (rt ** 2.0) * 0.14
left[riser_mask] += riser_f * 0.9 + riser_sweep
right[riser_mask] += riser_f * 1.1 + riser_sweep

# ----------------------------------------------------------------------------
# 2. DROP & MAIN SECTION (7.60 -> 20.00s) — Heavy Drift-Phonk / Electronic
# ----------------------------------------------------------------------------
# Massive sub-bass impact drop at 7.60s
imp_len = int(1.6 * SR)
it = np.arange(imp_len) / SR
imp_sub = np.sin(2.0 * np.pi * np.cumsum(115 * np.exp(-it * 6.5) + 34.0) / SR) * np.exp(-it * 2.2)
imp_hit = rng.normal(0, 1, imp_len) * np.exp(-it * 14.0) * 0.35
sos_imp = butter(3, 2800, btype='lowpass', fs=SR, output='sos')
impact = np.tanh((imp_sub * 0.95 + sosfilt(sos_imp, imp_hit)) * 1.7) * 0.78
add_stereo(impact, DROP, 1.0, 1.0)

# Bar-aligned groove from 7.60s to 19.60s
drop_beats = np.arange(DROP, 19.55, BEAT)
cowbell_mel = [
    523.25, 0, 523.25, 622.25, 587.33, 0, 466.16, 0,
    523.25, 0, 622.25, 698.46, 622.25, 0, 587.33, 466.16,
]
bass_prog = [43.65, 43.65, 43.65, 43.65, 38.89, 38.89, 51.91, 49.00]
for idx, bt in enumerate(drop_beats):
    # 4-on-the-floor punchy kick
    add_stereo(synth_kick(0.32, 165.0, 38.0, 2.3), bt, 1.0, 1.0)
    # Crisp snare on beats 2 & 4
    if idx % 2 == 1:
        add_stereo(synth_snare(0.20, 192.0) * 0.95, bt, 0.96, 1.04)
    # Driving 16th-note hats
    for sub in (0.0, 0.25, 0.5, 0.75):
        h = synth_hat(open_hat=(sub == 0.5 and idx % 2 == 0))
        pan = 0.75 if sub in (0.25, 0.75) else 1.0
        add_stereo(h * (0.78 if sub in (0.25, 0.75) else 1.0), bt + BEAT * sub, pan, 1.75 - pan)
    # Rolling dark synth bassline (sidechained slightly off the kick)
    bf = bass_prog[(idx // 2) % len(bass_prog)]
    add_stereo(synth_bass(bf, BEAT * 0.46, 2.7), bt + 0.04, 1.0, 1.0)
    add_stereo(synth_bass(bf, BEAT * 0.42, 2.5) * 0.85, bt + BEAT * 0.5, 1.0, 1.0)
    # Dark rhythmic cowbell synth hook (8th grid)
    m1 = cowbell_mel[(idx * 2) % len(cowbell_mel)]
    m2 = cowbell_mel[(idx * 2 + 1) % len(cowbell_mel)]
    if m1 > 0:
        add_stereo(synth_cowbell(m1, 0.17) * 0.82, bt, 0.78, 1.18)
    if m2 > 0:
        add_stereo(synth_cowbell(m2, 0.15) * 0.74, bt + BEAT * 0.5, 1.18, 0.78)

# ----------------------------------------------------------------------------
# 3. RB26 INLINE-6 ENGINE HUM + WET ROAD RAIN HISS (7.60 -> 20.00s)
# ----------------------------------------------------------------------------
rain_mask = t >= DROP
rt_full = t[rain_mask] - DROP
# Wet asphalt rain hiss
raw_rain = rng.normal(0, 1, rain_mask.sum())
sos_rain = butter(2, [900, 6200], btype='bandpass', fs=SR, output='sos')
rain_l = sosfilt(sos_rain, raw_rain) * 0.065
rain_r = sosfilt(sos_rain, rng.normal(0, 1, rain_mask.sum())) * 0.065
left[rain_mask] += rain_l
right[rain_mask] += rain_r

# Deep RB26 inline-6 rumble with gear shift rpm rise
rpm = 4800 + 2100 * ((rt_full % 4.1) / 4.1)
f0 = (rpm / 60.0) * 3.0  # 3 firing events per rev on inline-6
ph_eng = 2.0 * np.pi * np.cumsum(f0) / SR
eng = (
    np.sin(ph_eng) * 0.45
    + np.sin(ph_eng * 2.0) * 0.28
    + np.sin(ph_eng * 0.5) * 0.35
    + np.sin(ph_eng * 3.0) * 0.14
)
sos_eng = butter(3, 520, btype='lowpass', fs=SR, output='sos')
eng_f = np.tanh(sosfilt(sos_eng, eng) * 2.0) * 0.11
left[rain_mask] += eng_f
right[rain_mask] += eng_f

# ----------------------------------------------------------------------------
# 4. MASTER LIMITING, SMOOTH FADE-OUT & WAV WRITE
# ----------------------------------------------------------------------------
fade_out = np.ones(N, dtype=np.float64)
fo_start = int(19.25 * SR)
fade_out[fo_start:] = np.linspace(1.0, 0.0, N - fo_start) ** 1.6
left *= fade_out
right *= fade_out

# Gentle soft clip & normalize to -1.0 dBFS
left = np.tanh(left * 1.05)
right = np.tanh(right * 1.05)
peak = max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-9)
target_peak = 10 ** (-1.0 / 20.0)  # ~0.891
gain = target_peak / peak
left *= gain
right *= gain

rms_db = 20.0 * np.log10(np.sqrt(np.mean(0.5 * (left**2 + right**2))) + 1e-12)
peak_db = 20.0 * np.log10(max(np.max(np.abs(left)), np.max(np.abs(right))) + 1e-12)

interleaved = np.empty((N, 2), dtype=np.int16)
interleaved[:, 0] = np.clip(left * 32767.0, -32767, 32767).astype(np.int16)
interleaved[:, 1] = np.clip(right * 32767.0, -32767, 32767).astype(np.int16)

out_path = "audio.wav"
with wave.open(out_path, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(interleaved.tobytes())

print(f"Wrote {out_path} | duration={N/SR:.3f}s | peak={peak_db:.2f} dBFS | rms={rms_db:.2f} dBFS")
