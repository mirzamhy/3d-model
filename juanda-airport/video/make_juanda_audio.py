"""
Procedural 32.000s Surabaya Golden Morning Takeoff soundtrack (48 kHz, 16-bit stereo).

Timeline (120 BPM, BEAT = 0.50s, Bar = 2.00s):
  0.00 - 7.50s  Pass 1 (Pastel Clay + Wireframe Orbit):
                Minimal tech-house pulse (soft punchy kick, crisp 16th hats,
                bright C-major / A-minor plucked synth arp), authentic VHF
                aviation radio squelch/beep cues at t=2.40s and t=5.80s, and a
                smooth rising turbofan whine + airy sweep riser (4.00-7.50s).
  7.50 - 8.00s  Tight breath gap (7.52-7.70s) + cyan wipe whoosh into Bar 5 drop.
  8.00 - 32.00s Pass 2 (Golden Morning Juanda v3 + Takeoff):
                Bar 5 downbeat lands squarely at t=8.00s. Uplifting melodic
                progressive electronic groove (12 bars, Fmaj7 -> G6 -> Em7 -> Am9),
                subtle airport idle turbine warmth (8.50-18.40s), VHF ATC clearance
                radio squelch synced to TWR 118.3 subtitle (16.55-18.20s),
                pre-takeoff lift riser (17.20-18.40s) + impact shimmer (18.40s),
                and twin-CFM56 takeoff audio:
                  18.40 - 21.40s  TOGA spool-up (dual turbine whine + intake hum)
                  21.40 - 26.20s  Jet exhaust roar (60-950 Hz) building to Vr
                  26.20 - 32.00s  Liftoff air rush & Doppler climb sweep
  31.20 - 32.00s Smooth cosine fade-out. Peak normalized to -1.0 dBFS.
"""

from __future__ import annotations

import os
import wave
import numpy as np
from scipy import signal

SR = 48_000
DURATION = 32.0
N_SAMPLES = int(round(SR * DURATION))  # 1,536,000 exact
BPM = 120.0
BEAT = 60.0 / BPM  # 0.50s exact
BAR = BEAT * 4.0   # 2.00s exact
STEP = BEAT / 4.0  # 0.125s exact (16th note)

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")

MIDI_NAMES = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4,
    "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9,
    "A#": 10, "Bb": 10, "B": 11,
}


def midi_hz(note: str | float) -> float:
    if isinstance(note, (int, float)):
        return 440.0 * (2.0 ** ((float(note) - 69.0) / 12.0))
    name = note[:-1]
    octave = int(note[-1])
    midi = (octave + 1) * 12 + MIDI_NAMES[name]
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def add_stereo(buf: np.ndarray, start_s: float, sig: np.ndarray, pan: float = 0.0, gain: float = 1.0) -> None:
    """Mix a mono (N,) or stereo (N, 2) signal into buf at start_s using equal-power pan."""
    idx0 = int(round(start_s * SR))
    if idx0 >= buf.shape[0]:
        return
    if sig.ndim == 1:
        angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi * 0.25)
        l_g = np.cos(angle) * gain
        r_g = np.sin(angle) * gain
        s = sig
        if idx0 < 0:
            s = s[-idx0:]
            idx0 = 0
        length = min(len(s), buf.shape[0] - idx0)
        if length <= 0:
            return
        buf[idx0:idx0 + length, 0] += s[:length] * l_g
        buf[idx0:idx0 + length, 1] += s[:length] * r_g
    else:
        s = sig
        if idx0 < 0:
            s = s[-idx0:]
            idx0 = 0
        length = min(s.shape[0], buf.shape[0] - idx0)
        if length <= 0:
            return
        buf[idx0:idx0 + length] += s[:length] * gain


def butter_filter(x: np.ndarray, kind: str, cutoff, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, cutoff, btype=kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def pink_brown_noise(rng: np.random.Generator, n: int, alpha: float = 1.35) -> np.ndarray:
    """Generate smooth colored noise via FFT spectral shaping (alpha~1 pink, ~2 brown)."""
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs))
    scale = np.where(freqs > 0, (np.maximum(freqs, 18.0)) ** (-alpha * 0.5), 0.0)
    spec *= scale
    y = np.fft.irfft(spec, n=n)
    std = np.std(y)
    return y / (std + 1e-12)


def time_varying_sos(x: np.ndarray, kind: str, cutoff_hz: np.ndarray, order: int = 2, block: int = 512) -> np.ndarray:
    """Apply a smooth time-varying Butterworth filter with continuous filter state."""
    n = x.shape[0]
    out = np.zeros_like(x)
    is_stereo = x.ndim == 2
    n_sections = order // 2 + (order % 2) if kind in ("lowpass", "highpass") else order
    zi = np.zeros((n_sections, 2, 2)) if is_stereo else np.zeros((n_sections, 2))

    # For bandpass cutoff_hz is (n, 2), otherwise (n,)
    for i0 in range(0, n, block):
        i1 = min(i0 + block, n)
        mid = (i0 + i1) // 2
        if kind == "bandpass":
            lo = float(np.clip(cutoff_hz[mid, 0], 25.0, SR * 0.44))
            hi = float(np.clip(cutoff_hz[mid, 1], lo + 25.0, SR * 0.46))
            sos = signal.butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos")
        else:
            fc = float(np.clip(cutoff_hz[mid], 25.0, SR * 0.46))
            sos = signal.butter(order, fc, btype=kind, fs=SR, output="sos")
        if is_stereo:
            y, zi = signal.sosfilt(sos, x[i0:i1], axis=0, zi=zi)
        else:
            y, zi = signal.sosfilt(sos, x[i0:i1], zi=zi)
        out[i0:i1] = y
    return out


def ping_pong_delay(x: np.ndarray, delay_s: float = 0.375, feedback: float = 0.38, mix: float = 0.32,
                    hp_hz: float = 280.0, lp_hz: float = 5200.0) -> np.ndarray:
    """Stereo ping-pong delay (dotted-8th default at 120 BPM = 0.375s)."""
    d = int(round(delay_s * SR))
    wet = np.zeros_like(x)
    src = butter_filter(x, "bandpass", [hp_hz, lp_hz], order=2)
    cur_l = src[:, 0].copy()
    cur_r = src[:, 1].copy()
    gain = 1.0
    for tap in range(1, 7):
        off = tap * d
        if off >= x.shape[0]:
            break
        gain *= feedback
        if tap % 2 == 1:
            wet[off:, 0] += cur_r[:x.shape[0] - off] * gain
            wet[off:, 1] += cur_l[:x.shape[0] - off] * gain
        else:
            wet[off:, 0] += cur_l[:x.shape[0] - off] * gain
            wet[off:, 1] += cur_r[:x.shape[0] - off] * gain
    return x + wet * mix


def simple_reverb(x: np.ndarray, mix: float = 0.20, damp_hz: float = 4800.0) -> np.ndarray:
    """Lightweight clean stereo comb + allpass diffusion tail for lush open sky width."""
    comb_ms_l = (29.7, 37.1, 41.1, 43.7)
    comb_ms_r = (31.3, 38.9, 42.3, 45.1)
    wet = np.zeros_like(x)
    mono_l = x[:, 0] * 0.75 + x[:, 1] * 0.25
    mono_r = x[:, 1] * 0.75 + x[:, 0] * 0.25

    for ch, (src, delays) in enumerate(((mono_l, comb_ms_l), (mono_r, comb_ms_r))):
        acc = np.zeros(len(src), dtype=np.float64)
        for ms in delays:
            d = int(round(ms * 0.001 * SR))
            g = 0.72
            b = np.zeros(d + 1)
            b[d] = 1.0
            a = np.zeros(d + 1)
            a[0] = 1.0
            a[d] = -g
            acc += signal.lfilter(b, a, src)
        wet[:, ch] = acc * 0.25

    # One subtle allpass smear stage
    ap_d = int(round(0.0053 * SR))
    ap_g = 0.50
    b_ap = np.zeros(ap_d + 1)
    b_ap[0] = -ap_g
    b_ap[ap_d] = 1.0
    a_ap = np.zeros(ap_d + 1)
    a_ap[0] = 1.0
    a_ap[ap_d] = -ap_g
    wet = signal.lfilter(b_ap, a_ap, wet, axis=0)
    wet = butter_filter(wet, "bandpass", [220.0, damp_hz], order=2)
    return x + wet * mix


# --- Drum & Synth Instruments ---

def synth_kick(dur: float = 0.34, punch: float = 1.0, soft: bool = False) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    f_start = 138.0 if soft else 168.0
    f_end = 49.0 if soft else 44.0
    tau = 0.048 if soft else 0.042
    freq = f_end + (f_start - f_end) * np.exp(-t / tau)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t / (0.145 if soft else 0.175))
    attack = np.minimum(t / 0.003, 1.0)
    body = np.sin(phase) * env * attack
    if soft:
        click = np.sin(2.0 * np.pi * 1200.0 * t) * np.exp(-t / 0.006) * 0.12
        y = np.tanh((body * 1.15 + click) * punch) * 0.90
    else:
        click = np.sin(2.0 * np.pi * 1850.0 * t) * np.exp(-t / 0.0045) * 0.24
        sub_h = np.sin(phase * 0.5) * np.exp(-t / 0.20) * 0.10
        y = np.tanh((body * 1.45 + click + sub_h) * punch) * 0.94
    # micro fade tail
    y[-240:] *= np.linspace(1.0, 0.0, 240)
    return y


def synth_clap(rng: np.random.Generator, dur: float = 0.22) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    out = np.zeros((n, 2), dtype=np.float64)
    for ch in range(2):
        noise = rng.standard_normal(n)
        bursts = (
            np.exp(-np.maximum(t - 0.000, 0.0) / 0.007) * (t >= 0.000)
            + np.exp(-np.maximum(t - 0.011, 0.0) / 0.007) * (t >= 0.011) * 0.85
            + np.exp(-np.maximum(t - 0.022, 0.0) / 0.008) * (t >= 0.022) * 0.72
            + np.exp(-np.maximum(t - 0.032, 0.0) / 0.068) * (t >= 0.032) * 0.95
        )
        crack = butter_filter(noise * bursts, "bandpass", [950.0, 4400.0], order=2)
        air = butter_filter(rng.standard_normal(n) * np.exp(-t / 0.045), "highpass", 4200.0, order=2) * 0.28
        tone = np.sin(2.0 * np.pi * (195.0 + 40.0 * np.exp(-t / 0.015)) * t) * np.exp(-t / 0.032) * 0.26
        out[:, ch] = np.tanh((crack * 1.45 + air + tone) * 1.1) * 0.72
    out[-200:] *= np.linspace(1.0, 0.0, 200)[:, None]
    return out


def synth_hat(rng: np.random.Generator, dur: float = 0.065, open_hat: bool = False) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # Faint metallic shimmer partials
    ratios = (1.0, 1.342, 1.618, 2.094, 2.54)
    metal = sum(np.sin(2.0 * np.pi * 3100.0 * r * t) for r in ratios) * 0.06
    raw = noise * 0.82 + metal
    hp = 6800.0 if not open_hat else 5800.0
    filt = butter_filter(raw, "bandpass", [hp, 14800.0], order=2)
    tau = 0.016 if not open_hat else 0.095
    env = np.minimum(t / 0.0018, 1.0) * np.exp(-t / tau)
    y = filt * env
    y[-120:] *= np.linspace(1.0, 0.0, 120)
    return y


def synth_rim(dur: float = 0.045) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    s = (
        np.sin(2.0 * np.pi * 880.0 * t) * np.exp(-t / 0.006)
        + np.sin(2.0 * np.pi * 1940.0 * t) * np.exp(-t / 0.004) * 0.55
    )
    return np.tanh(s * 1.6) * 0.42


def synth_pluck(freq: float, dur: float = 0.34, bright: float = 1.0) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    phase = 2.0 * np.pi * freq * t
    env_amp = np.minimum(t / 0.0035, 1.0) * np.exp(-t / 0.145)
    env_harm = np.exp(-t / (0.042 + 0.035 * bright))
    sig = (
        np.sin(phase) * 0.72
        + np.sin(phase * 2.0) * 0.32 * (0.35 + 0.65 * env_harm) * bright
        + np.sin(phase * 3.0) * 0.16 * env_harm * bright
        + np.sin(phase * 4.0) * 0.08 * (env_harm ** 1.5) * bright
    )
    y = sig * env_amp
    y[-180:] *= np.linspace(1.0, 0.0, 180)
    return y


def synth_sparkle_arp(freq: float, dur: float = 0.24) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.minimum(t / 0.0025, 1.0) * np.exp(-t / 0.095)
    # Soft band-limited saw-bell hybrid
    s1 = signal.sawtooth(2.0 * np.pi * freq * t) * 0.25
    s2 = np.sin(2.0 * np.pi * freq * t) * 0.65
    s3 = np.sin(2.0 * np.pi * freq * 2.0 * t + 0.4) * 0.28 * np.exp(-t / 0.05)
    raw = (s1 + s2 + s3) * env
    y = butter_filter(raw, "lowpass", min(freq * 6.5, 9500.0), order=2)
    y[-140:] *= np.linspace(1.0, 0.0, 140)
    return y


def synth_supersaw_chord(freqs: list[float], dur: float, rng: np.random.Generator) -> np.ndarray:
    """7-voice stereo detuned supersaw pad + subtle bright stab attack."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    out = np.zeros((n, 2), dtype=np.float64)
    detunes_cents = (-16.0, -9.5, -4.0, 0.0, 4.0, 9.5, 16.0)
    pans = (-0.82, -0.52, -0.24, 0.0, 0.24, 0.52, 0.82)
    weights = (0.62, 0.78, 0.90, 1.0, 0.90, 0.78, 0.62)

    for f0 in freqs:
        note_l = np.zeros(n, dtype=np.float64)
        note_r = np.zeros(n, dtype=np.float64)
        for dc, pan, w in zip(detunes_cents, pans, weights):
            f = f0 * (2.0 ** (dc / 1200.0))
            ph0 = rng.uniform(0.0, 2.0 * np.pi)
            wave_saw = signal.sawtooth(2.0 * np.pi * f * t + ph0)
            angle = (pan + 1.0) * (np.pi * 0.25)
            note_l += wave_saw * np.cos(angle) * w
            note_r += wave_saw * np.sin(angle) * w
        out[:, 0] += note_l
        out[:, 1] += note_r

    out /= (len(freqs) * 3.2)
    # Gentle attack & release envelope to avoid clicks at chord changes
    env = np.ones(n, dtype=np.float64)
    att = min(int(0.018 * SR), n // 4)
    rel = min(int(0.060 * SR), n // 4)
    env[:att] = np.linspace(0.0, 1.0, att)
    env[-rel:] = np.linspace(1.0, 0.0, rel)
    # Bright chord transient lift at bar downbeat
    stab = 1.0 + 0.42 * np.exp(-t / 0.14)
    return out * (env * stab)[:, None]


def synth_sub_bass(freq: float, dur: float, warm_saw: bool = False) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    sub = np.sin(2.0 * np.pi * freq * t)
    if warm_saw:
        saw = butter_filter(signal.sawtooth(2.0 * np.pi * freq * 2.0 * t), "lowpass", 480.0, order=2) * 0.34
        sig = np.tanh((sub * 0.88 + saw) * 1.15)
    else:
        sig = sub * 0.82 + np.sin(2.0 * np.pi * freq * 2.0 * t) * 0.18
    env = np.ones(n, dtype=np.float64)
    att = min(int(0.008 * SR), n // 6)
    rel = min(int(0.040 * SR), n // 4)
    env[:att] = np.linspace(0.0, 1.0, att)
    env[-rel:] = np.linspace(1.0, 0.0, rel)
    return sig * env


def synth_vhf_cue(rng: np.random.Generator, variant: int = 0) -> np.ndarray:
    """Subtle authentic VHF aviation radio squelch / mic click / carrier beep."""
    dur = 0.42 if variant == 0 else 0.50
    n = int(round(dur * SR))
    t = np.arange(n) / SR

    # Bandpass VHF voice-band static (300 - 3000 Hz)
    static = butter_filter(rng.standard_normal(n), "bandpass", [300.0, 3000.0], order=3)

    # Squelch open & close PTT transients + AM-modulated carrier cadence
    env = np.zeros(n, dtype=np.float64)
    open_end = int(0.035 * SR)
    tail_start = int((dur - 0.105) * SR)
    env[:open_end] = np.linspace(0.0, 1.0, open_end) * 0.85
    mid = t[open_end:tail_start]
    # Speech-like subtle amplitude dip + static floor
    cadence = 0.28 + 0.18 * np.sin(2.0 * np.pi * (11.0 + variant * 3.0) * mid) ** 2
    env[open_end:tail_start] = cadence
    # Classic squelch tail burst before crisp cutoff
    tail_t = np.linspace(0.0, 1.0, n - tail_start)
    env[tail_start:] = 0.92 * np.exp(-tail_t * 3.8)
    env[-220:] *= np.linspace(1.0, 0.0, 220)

    sig = static * env * 0.34

    # Faint carrier heterodyne hum
    carrier_hz = 1020.0 if variant == 0 else 1180.0
    sig += np.sin(2.0 * np.pi * carrier_hz * t) * env * 0.045

    # Crisp VHF selcal / Morse-style chirp pips
    if variant == 0:
        pips = [(0.055, 0.050, 1320.0), (0.125, 0.050, 1320.0), (0.195, 0.090, 1568.0)]
    else:
        pips = [(0.050, 0.045, 1480.0), (0.115, 0.045, 1175.0), (0.185, 0.045, 1480.0), (0.250, 0.085, 1760.0)]
    for p_start, p_dur, p_hz in pips:
        i0 = int(round(p_start * SR))
        ln = int(round(p_dur * SR))
        pt = np.arange(ln) / SR
        p_env = np.sin(np.pi * np.clip(pt / p_dur, 0.0, 1.0)) ** 0.45
        beep = np.sin(2.0 * np.pi * p_hz * pt) * p_env * 0.22
        sig[i0:i0 + ln] += butter_filter(beep, "bandpass", [300.0, 3000.0], order=2)

    # Hard micro PTT mic click at open & close
    click_on = butter_filter(np.sin(2.0 * np.pi * 2100.0 * t[:240]) * np.exp(-t[:240] / 0.0012), "bandpass", [400.0, 3200.0], order=2) * 0.35
    sig[:240] += click_on
    cl_i = tail_start
    cl_ln = min(260, n - cl_i)
    click_off = np.sin(2.0 * np.pi * 1650.0 * t[:cl_ln]) * np.exp(-t[:cl_ln] / 0.0014) * 0.28
    sig[cl_i:cl_i + cl_ln] += click_off

    return butter_filter(sig, "bandpass", [300.0, 3000.0], order=2)


def synth_impact_downlifter(rng: np.random.Generator, dur: float = 2.4) -> np.ndarray:
    """Warm cinematic morning drop sub impact + airy stereo crash shimmer."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    f = 34.0 + 68.0 * np.exp(-t / 0.19)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.minimum(t / 0.006, 1.0) * np.exp(-t / 0.62) * 0.78

    out = np.zeros((n, 2), dtype=np.float64)
    out[:, 0] += sub
    out[:, 1] += sub
    for ch in range(2):
        shimmer = butter_filter(rng.standard_normal(n), "bandpass", [2600.0, 12800.0], order=2)
        env = np.minimum(t / 0.012, 1.0) * np.exp(-t / 0.78)
        out[:, ch] += shimmer * env * 0.36
    out[-480:] *= np.linspace(1.0, 0.0, 480)[:, None]
    return out


# --- Main Synthesis ---

def build_audio() -> np.ndarray:
    rng = np.random.default_rng(20261221)

    t_all = np.arange(N_SAMPLES) / SR
    music_bus = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    drum_bus = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    sfx_bus = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    jet_bus = np.zeros((N_SAMPLES, 2), dtype=np.float64)

    kick_soft = synth_kick(dur=0.30, punch=1.0, soft=True)
    kick_main = synth_kick(dur=0.38, punch=1.18, soft=False)
    clap = synth_clap(rng)
    rim = synth_rim()

    # =========================================================================
    # PASS 1 (0.00 - 7.80s): Pastel Clay Orbit — crisp minimal tech-house
    # =========================================================================
    p1_bars = [
        # Bar 1: C major
        ("C2", ["C4", "E4", "G4", "B4", "C5", "G4", "E4", "D5"]),
        # Bar 2: A minor 7
        ("A1", ["A3", "C4", "E4", "G4", "A4", "E4", "C5", "G4"]),
        # Bar 3: F major 7
        ("F1", ["F3", "A3", "C4", "E4", "F4", "C4", "A4", "E4"]),
        # Bar 4: G major (lifts into breath gap -> resolves up to Fmaj7 at 8.00s)
        ("G1", ["G3", "B3", "D4", "G4", "A4", "B4", "D5", "G4"]),
    ]

    # Drums Pass 1 (beats 0..14, cut cleanly before 7.50s)
    for beat_i in range(16):
        bt = beat_i * BEAT
        if bt >= 7.45:
            break
        k_gain = 0.68 if beat_i < 12 else 0.62
        add_stereo(drum_bus, bt, kick_soft, pan=0.0, gain=k_gain)
        if beat_i % 2 == 1 and bt + 0.04 < 7.45:
            add_stereo(drum_bus, bt, rim, pan=0.18 if beat_i % 4 == 1 else -0.18, gain=0.22)

    # Crisp 16th hi-hats Pass 1
    for step_i in range(60):  # 60 * 0.125 = 7.50s
        st = step_i * STEP
        pos = step_i % 4
        if pos == 2:
            acc = 0.24
            h = synth_hat(rng, dur=0.075, open_hat=False)
        elif pos == 0:
            acc = 0.09
            h = synth_hat(rng, dur=0.045, open_hat=False)
        else:
            acc = 0.13 + (0.04 if step_i % 8 == 7 else 0.0)
            h = synth_hat(rng, dur=0.052, open_hat=False)
        # Subtle lift during riser
        if st >= 4.0:
            acc *= 1.0 + 0.28 * ((st - 4.0) / 3.5)
        pan = -0.26 if step_i % 2 == 0 else 0.26
        add_stereo(drum_bus, st, h, pan=pan, gain=acc)

    # Plucked synth arp + minimal bass pulse Pass 1
    p1_mel = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    p1_bass = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    for bar_i, (root, notes) in enumerate(p1_bars):
        b_start = bar_i * BAR
        # Minimal warm bass hits on off-beats and downbeat
        for off_b, b_dur, b_g in ((0.0, 0.42, 0.34), (0.75, 0.22, 0.22), (1.0, 0.40, 0.30), (1.5, 0.32, 0.24)):
            t_b = b_start + off_b
            if t_b >= 7.42:
                continue
            d_b = min(b_dur, 7.48 - t_b)
            if d_b > 0.04:
                add_stereo(p1_bass, t_b, synth_sub_bass(midi_hz(root), d_b, warm_saw=False), pan=0.0, gain=b_g)
        # 16th-note bright plucked arp
        for s_i in range(16):
            t_n = b_start + s_i * STEP
            if t_n >= 7.44:
                break
            note = notes[s_i % len(notes)]
            # Brighten smoothly over Pass 1
            br = 0.52 + 0.58 * (t_n / 7.5)
            vel = 0.24 if s_i % 4 == 0 else (0.17 if s_i % 2 == 0 else 0.13)
            plk = synth_pluck(midi_hz(note), dur=0.30, bright=br)
            pan = 0.34 * np.sin(s_i * 0.85 + bar_i)
            add_stereo(p1_mel, t_n, plk, pan=pan, gain=vel)

    # Filter Pass 1 arp gently opening from 1.2 kHz -> 6.8 kHz
    p1_cut = 1200.0 + 5600.0 * np.clip(t_all / 7.4, 0.0, 1.0) ** 1.35
    p1_mel = time_varying_sos(p1_mel, "lowpass", p1_cut, order=2)
    p1_mel = ping_pong_delay(p1_mel, delay_s=0.375, feedback=0.34, mix=0.28)
    p1_mel = simple_reverb(p1_mel, mix=0.16, damp_hz=5600.0)
    music_bus += p1_mel + p1_bass

    # Pass 1 VHF aviation radio squelch/beep cues around t=2.40s and t=5.80s
    add_stereo(sfx_bus, 2.40, synth_vhf_cue(rng, variant=0), pan=-0.16, gain=0.46)
    add_stereo(sfx_bus, 5.80, synth_vhf_cue(rng, variant=1), pan=0.16, gain=0.48)

    # Pass 1 rising turbofan whine + airy sweep riser (4.00 - 7.50s)
    r_i0 = int(round(4.00 * SR))
    r_i1 = int(round(7.50 * SR))
    rn = r_i1 - r_i0
    rt = np.arange(rn) / SR
    ru = rt / 3.50  # 0 -> 1

    # Rising turbine whistle (dual slightly detuned blades + faint 2nd harmonic)
    f_whine1 = 420.0 * (4.65 ** (ru ** 1.15))  # 420 Hz -> ~1953 Hz
    f_whine2 = f_whine1 * 1.016
    ph1 = 2.0 * np.pi * np.cumsum(f_whine1) / SR
    ph2 = 2.0 * np.pi * np.cumsum(f_whine2) / SR
    w_env = (ru ** 1.85) * np.minimum(rt / 0.35, 1.0)
    w_env[-int(0.03 * SR):] *= np.linspace(1.0, 0.0, int(0.03 * SR))
    whine_l = (np.sin(ph1) * 0.72 + np.sin(ph1 * 2.0) * 0.14) * w_env
    whine_r = (np.sin(ph2) * 0.72 + np.sin(ph2 * 2.0) * 0.14) * w_env

    # Airy stereo sweep riser
    noise_r = np.column_stack([rng.standard_normal(rn), rng.standard_normal(rn)])
    lo_r = 320.0 + 2100.0 * (ru ** 1.9)
    hi_r = 950.0 + 5600.0 * (ru ** 1.45)
    riser_bp = time_varying_sos(noise_r, "bandpass", np.column_stack([lo_r, hi_r]), order=2)
    riser_env = (ru ** 1.6) * np.minimum(rt / 0.25, 1.0)
    riser_env[-int(0.035 * SR):] *= np.linspace(1.0, 0.0, int(0.035 * SR))
    sfx_bus[r_i0:r_i1, 0] += whine_l * 0.11 + riser_bp[:, 0] * riser_env * 0.22
    sfx_bus[r_i0:r_i1, 1] += whine_r * 0.11 + riser_bp[:, 1] * riser_env * 0.22

    # Clean breath gap across 7.52 - 7.70s + futuristic cyan wipe whoosh (7.70 -> 8.00s)
    g_start = int(round(7.46 * SR))
    g_end = int(round(7.52 * SR))
    drop_idx = int(round(8.00 * SR))
    fade_gap = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, g_end - g_start)))
    for bus in (music_bus, drum_bus, sfx_bus):
        bus[g_start:g_end] *= fade_gap[:, None]
        bus[g_end:drop_idx] = 0.0

    # Futuristic cyan scan-line wipe whoosh sweeping left -> right (7.70 - 8.02s)
    ww_i0 = int(round(7.70 * SR))
    ww_i1 = int(round(8.02 * SR))
    ww_n = ww_i1 - ww_i0
    ww_u = np.linspace(0.0, 1.0, ww_n)
    ww_raw = np.column_stack([rng.standard_normal(ww_n), rng.standard_normal(ww_n)])
    ww_lo = 500.0 + 3800.0 * (ww_u ** 1.5)
    ww_hi = 1800.0 + 9200.0 * (ww_u ** 1.2)
    ww_bp = time_varying_sos(ww_raw, "bandpass", np.column_stack([ww_lo, ww_hi]), order=2)
    ww_env = np.sin(np.pi * ww_u) ** 0.85
    ww_pan_l = np.cos(ww_u * np.pi * 0.5)
    ww_pan_r = np.sin(ww_u * np.pi * 0.5)
    sfx_bus[ww_i0:ww_i1, 0] += ww_bp[:, 0] * ww_env * ww_pan_l * 0.42
    sfx_bus[ww_i0:ww_i1, 1] += ww_bp[:, 1] * ww_env * ww_pan_r * 0.42

    # =========================================================================
    # PASS 2 (8.00 - 32.00s): Golden Morning Juanda v3 + Takeoff (12 bars!)
    # =========================================================================
    chords_p2 = [
        # (root bass, supersaw voicing, sparkling top arp notes)
        ("F1", ["F3", "A3", "C4", "E4", "A4"], ["C5", "E5", "A5", "G5", "E5", "C5", "A5", "F5"]),  # Fmaj7
        ("G1", ["G3", "B3", "D4", "E4", "B4"], ["D5", "E5", "B5", "G5", "E5", "D5", "A5", "G5"]),  # G6
        ("E1", ["E3", "G3", "B3", "D4", "G4"], ["B4", "D5", "G5", "E5", "D5", "B4", "G5", "F#5"]), # Em7
        ("A1", ["A3", "C4", "E4", "G4", "B4"], ["E5", "G5", "B5", "A5", "G5", "E5", "C6", "B5"]),  # Am9
    ]

    # Warm sub impact + airy shimmer at t=8.00s (wipe drop), t=18.40s (TOGA roll!), and t=26.20s (liftoff!)
    add_stereo(sfx_bus, 8.00, synth_impact_downlifter(rng, dur=2.6), gain=0.62)
    add_stereo(sfx_bus, 18.40, synth_impact_downlifter(rng, dur=2.2), gain=0.44)
    add_stereo(sfx_bus, 26.20, synth_impact_downlifter(rng, dur=2.0), gain=0.34)

    # VHF ATC clearance radio squelch + carrier cadence synced to #radio-bar (16.55 - 18.20s)
    add_stereo(sfx_bus, 16.55, synth_vhf_cue(rng, variant=1), pan=-0.12, gain=0.52)
    add_stereo(sfx_bus, 17.68, synth_vhf_cue(rng, variant=0), pan=0.14, gain=0.44)

    # Subtle pre-takeoff lift riser (17.20 - 18.40s)
    pr_i0 = int(round(17.20 * SR))
    pr_i1 = int(round(18.40 * SR))
    pr_n = pr_i1 - pr_i0
    pr_u = np.linspace(0.0, 1.0, pr_n)
    pr_raw = np.column_stack([rng.standard_normal(pr_n), rng.standard_normal(pr_n)])
    pr_bp = time_varying_sos(pr_raw, "bandpass", np.column_stack([450.0 + 1800.0 * pr_u, 1600.0 + 6000.0 * pr_u]), order=2)
    pr_env = (pr_u ** 1.65) * 0.24
    pr_env[-int(0.025 * SR):] *= np.linspace(1.0, 0.0, int(0.025 * SR))
    sfx_bus[pr_i0:pr_i1] += pr_bp * pr_env[:, None]

    # 4-on-the-floor kick, claps on 2 & 4, crisp 16th hats + open off-beat hats (48 beats!)
    for beat_i in range(48):
        bt = 8.00 + beat_i * BEAT
        if bt >= 31.60:
            break
        add_stereo(drum_bus, bt, kick_main, pan=0.0, gain=0.80)
        if beat_i % 2 == 1:
            add_stereo(drum_bus, bt, clap, gain=0.56)
        # Open off-beat hat
        oh = synth_hat(rng, dur=0.175, open_hat=True)
        add_stereo(drum_bus, bt + BEAT * 0.5, oh, pan=0.22 if beat_i % 2 == 0 else -0.22, gain=0.20)

    for step_i in range(190):  # up to 31.625s
        st = 8.00 + step_i * STEP
        if st >= 31.60:
            break
        pos = step_i % 4
        if pos == 2:
            acc = 0.21
        elif pos == 0:
            acc = 0.08
        else:
            acc = 0.14
        ch_h = synth_hat(rng, dur=0.048, open_hat=False)
        add_stereo(drum_bus, st, ch_h, pan=-0.30 if step_i % 2 == 0 else 0.30, gain=acc)

    # Supersaw chords, sidechained bass, sparkling top arp (12 bars!)
    p2_chords = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    p2_bass = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    p2_arp = np.zeros((N_SAMPLES, 2), dtype=np.float64)

    for idx_bar in range(12):
        b_start = 8.00 + idx_bar * BAR
        root, voicing, arp_notes = chords_p2[idx_bar % 4]
        freqs = [midi_hz(n) for n in voicing]
        add_stereo(p2_chords, b_start, synth_supersaw_chord(freqs, BAR + 0.03, rng), gain=0.66)

        # Warm rhythmic octave bass
        f_root = midi_hz(root)
        f_oct = f_root * 2.0
        add_stereo(p2_bass, b_start, synth_sub_bass(f_root, BAR, warm_saw=True), gain=0.44)
        for off_s, f_b, g_b in ((0.75, f_oct, 0.20), (1.75, f_oct, 0.18)):
            add_stereo(p2_bass, b_start + off_s, synth_sub_bass(f_b, 0.20, warm_saw=True), gain=g_b)

        # Sparkling 16th-note top arpeggio (lush brightness rising into takeoff & climb!)
        lift = 0.94 if idx_bar < 5 else (1.10 if idx_bar < 9 else 1.22)
        for s_i in range(16):
            t_n = b_start + s_i * STEP
            if t_n >= 31.60:
                break
            note = arp_notes[s_i % len(arp_notes)]
            hz = midi_hz(note)
            vel = (0.20 if s_i % 4 == 0 else (0.14 if s_i % 2 == 0 else 0.11)) * lift
            pan = 0.48 * np.sin((idx_bar * 16 + s_i) * 0.72)
            add_stereo(p2_arp, t_n, synth_sparkle_arp(hz, dur=0.26), pan=pan, gain=vel)

    # Progressive filter sweep on supersaw chords (breathes across life tour, opens wide for climb!)
    u2 = np.clip((t_all - 8.00) / 24.00, 0.0, 1.0)
    chord_cut = 2100.0 + 3800.0 * np.sin(np.pi * np.clip(u2 * 0.92, 0.0, 1.0)) ** 0.72
    p2_chords = time_varying_sos(p2_chords, "lowpass", chord_cut, order=2)

    # Sidechain pump keyed to every 4-on-the-floor beat from 8.00s onward
    sc_phase = np.mod(np.maximum(t_all - 8.00, 0.0), BEAT)
    sc_chords = np.where(t_all >= 8.00, 0.26 + 0.74 * (1.0 - np.exp(-sc_phase / 0.125)), 1.0)
    sc_bass = np.where(t_all >= 8.00, 0.16 + 0.84 * (1.0 - np.exp(-sc_phase / 0.110)), 1.0)
    sc_arp = np.where(t_all >= 8.00, 0.48 + 0.52 * (1.0 - np.exp(-sc_phase / 0.100)), 1.0)

    p2_chords *= sc_chords[:, None]
    p2_bass *= sc_bass[:, None]
    p2_arp *= sc_arp[:, None]
    p2_arp = ping_pong_delay(p2_arp, delay_s=0.375, feedback=0.38, mix=0.34, hp_hz=450.0, lp_hz=8500.0)

    p2_mix = simple_reverb(p2_chords + p2_arp * 0.88, mix=0.22, damp_hz=6800.0) + p2_bass
    music_bus += p2_mix

    # =========================================================================
    # SUBTLE AIRPORT IDLE TURBINE WARMTH (8.50 - 18.40s)
    # =========================================================================
    id0 = int(round(8.50 * SR))
    id1 = int(round(18.40 * SR))
    id_n = id1 - id0
    id_t = np.arange(id_n) / SR
    id_env = np.minimum(id_t / 1.2, 1.0) * (0.65 + 0.35 * np.clip((id_t - 6.0) / 3.9, 0.0, 1.0))
    id_hum = (np.sin(2.0 * np.pi * 102.0 * id_t) * 0.5 + np.sin(2.0 * np.pi * 612.0 * id_t) * 0.18) * id_env * 0.042
    id_air = butter_filter(pink_brown_noise(rng, id_n, alpha=1.4), "bandpass", [90.0, 420.0], order=2) * id_env * 0.038
    jet_bus[id0:id1, 0] += id_hum + id_air
    jet_bus[id0:id1, 1] += id_hum * 0.96 + id_air

    # =========================================================================
    # CFM56 TWIN-TURBOFAN TAKEOFF SOUND LAYER (18.40 - 32.00s)
    #   18.40 - 21.40s  TOGA spool-up (dual turbine whine ~850 -> 2420 Hz + hum)
    #   21.40 - 26.20s  Thunderous jet exhaust roar (60-950 Hz) building to Vr
    #   26.20 - 32.00s  Liftoff air rush & smooth Doppler climb sweep
    # =========================================================================
    j0 = int(round(18.40 * SR))
    jn = N_SAMPLES - j0
    jt = np.arange(jn) / SR + 18.40  # absolute time 18.40..32.00

    f_t1 = np.empty(jn, dtype=np.float64)
    f_hum = np.empty(jn, dtype=np.float64)
    m_spool = jt < 21.40
    m_roll = (jt >= 21.40) & (jt < 26.20)
    m_climb = jt >= 26.20

    u_sp = (jt[m_spool] - 18.40) / 3.00
    f_t1[m_spool] = 850.0 + (2420.0 - 850.0) * (u_sp ** 0.88)
    f_hum[m_spool] = 108.0 + (218.0 - 108.0) * (u_sp ** 0.85)

    u_ro = (jt[m_roll] - 21.40) / 4.80
    f_t1[m_roll] = 2420.0 + 110.0 * np.sin(np.pi * u_ro * 0.65)
    f_hum[m_roll] = 218.0 + 22.0 * u_ro

    u_cl = (jt[m_climb] - 26.20) / 5.80
    f_t1[m_climb] = 2520.0 * (0.44 + 0.56 * np.exp(-u_cl / 0.42))
    f_hum[m_climb] = 240.0 * (0.64 + 0.36 * np.exp(-u_cl / 0.55))

    f_t2 = f_t1 * 1.019
    ph_t1 = 2.0 * np.pi * np.cumsum(f_t1) / SR
    ph_t2 = 2.0 * np.pi * np.cumsum(f_t2) / SR
    ph_h1 = 2.0 * np.pi * np.cumsum(f_hum) / SR
    ph_h2 = 2.0 * np.pi * np.cumsum(f_hum * 1.014) / SR

    whine_env = np.empty(jn, dtype=np.float64)
    whine_env[m_spool] = np.minimum((jt[m_spool] - 18.40) / 0.30, 1.0) * (0.28 + 0.72 * (u_sp ** 1.1))
    whine_env[m_roll] = 1.0 - 0.14 * u_ro
    whine_env[m_climb] = 0.86 * np.exp(-u_cl / 0.48)

    hum_env = np.empty(jn, dtype=np.float64)
    hum_env[m_spool] = np.minimum((jt[m_spool] - 18.40) / 0.35, 1.0) * (0.25 + 0.75 * u_sp)
    hum_env[m_roll] = 1.0
    hum_env[m_climb] = 1.0 * np.exp(-u_cl / 0.72)

    t1 = np.sin(ph_t1) * 0.62 + np.sin(ph_t1 * 2.0) * 0.14
    t2 = np.sin(ph_t2) * 0.62 + np.sin(ph_t2 * 2.0) * 0.14
    h1 = np.tanh((np.sin(ph_h1) + 0.45 * np.sin(ph_h1 * 2.0)) * 1.35)
    h2 = np.tanh((np.sin(ph_h2) + 0.45 * np.sin(ph_h2 * 2.0)) * 1.35)

    roar_l_raw = pink_brown_noise(rng, jn, alpha=1.45)
    roar_r_raw = pink_brown_noise(rng, jn, alpha=1.45)
    roar_stereo = np.column_stack([roar_l_raw, roar_r_raw])

    r_lo = np.empty(jn, dtype=np.float64)
    r_hi = np.empty(jn, dtype=np.float64)
    r_lo[m_spool] = 70.0
    r_hi[m_spool] = 360.0 + 380.0 * u_sp
    r_lo[m_roll] = 60.0
    r_hi[m_roll] = 740.0 + 210.0 * (u_ro ** 1.1)
    r_lo[m_climb] = 75.0 + 60.0 * u_cl
    r_hi[m_climb] = 950.0 * (0.48 + 0.52 * np.exp(-u_cl / 0.55))
    roar_filt = time_varying_sos(roar_stereo, "bandpass", np.column_stack([r_lo, r_hi]), order=2)

    roar_env = np.empty(jn, dtype=np.float64)
    roar_env[m_spool] = 0.10 + 0.36 * (u_sp ** 1.7)
    roar_env[m_roll] = 0.46 + 0.54 * (u_ro ** 0.90)  # peaks into Vr (26.20s)
    roar_env[m_climb] = 0.96 * (0.28 + 0.72 * np.exp(-u_cl / 0.48))

    air_raw = np.column_stack([pink_brown_noise(rng, jn, alpha=0.85), pink_brown_noise(rng, jn, alpha=0.85)])
    a_lo = 1100.0 + 800.0 * np.exp(-np.maximum(jt - 26.20, 0.0) / 3.2)
    a_hi = 3600.0 + 3200.0 * np.exp(-np.maximum(jt - 26.20, 0.0) / 3.6)
    air_filt = time_varying_sos(air_raw, "bandpass", np.column_stack([a_lo, a_hi]), order=2)

    air_env = np.empty(jn, dtype=np.float64)
    air_env[m_spool] = 0.05 * u_sp
    air_env[m_roll] = 0.05 + 0.42 * (u_ro ** 1.5)
    air_env[m_climb] = 0.48 * (1.0 + 0.36 * np.exp(-((jt[m_climb] - 27.0) / 1.15) ** 2)) * (0.28 + 0.72 * np.exp(-u_cl / 0.55))

    pan_curve = np.clip((jt - 25.8) / 5.0, 0.0, 1.0) * 0.28
    g_l = np.cos((pan_curve + 1.0) * (np.pi * 0.25)) * 1.414
    g_r = np.sin((pan_curve + 1.0) * (np.pi * 0.25)) * 1.414

    jet_l = (t1 * whine_env * 0.070 + h1 * hum_env * 0.090 + roar_filt[:, 0] * roar_env * 0.32 + air_filt[:, 0] * air_env * 0.17) * g_l
    jet_r = (t2 * whine_env * 0.070 + h2 * hum_env * 0.090 + roar_filt[:, 1] * roar_env * 0.32 + air_filt[:, 1] * air_env * 0.17) * g_r
    jet_bus[j0:, 0] += jet_l
    jet_bus[j0:, 1] += jet_r
    jet_duck = np.where(t_all >= 8.00, 0.74 + 0.26 * (1.0 - np.exp(-sc_phase / 0.10)), 1.0)
    jet_bus *= jet_duck[:, None]

    # =========================================================================
    # Master Sum, Cleanup, Fade-Out, Normalize (-1.0 dBFS)
    # =========================================================================
    mix = music_bus * 0.88 + drum_bus * 0.92 + sfx_bus * 0.90 + jet_bus * 0.88

    # Clean sub-rumble below 28 Hz to keep headroom clean
    mix = butter_filter(mix, "highpass", 28.0, order=2)

    # Gentle analog glue saturation (preserves dynamics & avoids harsh peaks)
    mix = np.tanh(mix * 1.12) / np.tanh(1.12)

    # Tiny 12 ms fade-in to eliminate start click
    fi = int(round(0.012 * SR))
    mix[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]

    # Smooth cosine fade-out 31.20 - 32.00s
    fo0 = int(round(31.20 * SR))
    fo_len = N_SAMPLES - fo0
    fo_curve = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fo_len)))
    mix[fo0:] *= fo_curve[:, None]

    # Peak-normalize cleanly to -1.0 dBFS
    target_peak = 10.0 ** (-1.0 / 20.0)  # ~0.89125
    cur_peak = float(np.max(np.abs(mix)))
    if cur_peak > 0.0:
        mix *= target_peak / cur_peak

    return mix


def write_wav_16bit(path: str, data: np.ndarray) -> None:
    pcm = np.round(np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    mix = build_audio()
    write_wav_16bit(OUT_PATH, mix)

    # Compute verification metrics from the actual 16-bit quantized range
    pcm_peak = float(np.max(np.abs(mix)))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    peak_db = 20.0 * np.log10(max(pcm_peak, 1e-12))
    rms_db = 20.0 * np.log10(max(rms, 1e-12))
    clipped = int(np.sum(np.abs(mix) >= 0.9999))

    p1 = mix[:int(7.45 * SR)]
    gap = mix[int(7.53 * SR):int(7.69 * SR)]
    p2 = mix[int(8.00 * SR):int(31.20 * SR)]
    p1_rms_db = 20.0 * np.log10(max(float(np.sqrt(np.mean(p1 ** 2))), 1e-12))
    gap_peak_db = 20.0 * np.log10(max(float(np.max(np.abs(gap))), 1e-12))
    p2_rms_db = 20.0 * np.log10(max(float(np.sqrt(np.mean(p2 ** 2))), 1e-12))

    print(f"Wrote {OUT_PATH}")
    print(f"Duration: {mix.shape[0] / SR:.3f}s ({mix.shape[0]} samples @ {SR} Hz, 2ch 16-bit PCM)")
    print(f"Peak: {peak_db:.2f} dBFS | RMS: {rms_db:.2f} dBFS | Clipped: {clipped}")
    print(f"Pass 1 RMS: {p1_rms_db:.2f} dBFS | Breath Gap (7.82-7.98s) Peak: {gap_peak_db:.2f} dBFS | Pass 2 RMS: {p2_rms_db:.2f} dBFS")


if __name__ == "__main__":
    main()
