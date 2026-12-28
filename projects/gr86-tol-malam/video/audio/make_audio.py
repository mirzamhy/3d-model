#!/usr/bin/env python3
"""
Master 48 kHz Stereo Cinema Soundtrack Generator
Project: Toyota GR86 Custom — Tol Dalam Kota Night Rain

Generates: video/audio/audio.wav
Specs:
  - Sample Rate : 48000 Hz
  - Channels    : 2 (Stereo), 16-bit PCM
  - Duration    : 16.8000 s EXACTLY (806,400 samples = 504 frames @ 30 fps)
  - Master Peak : -1.0 dBFS (~0.89125), zero clipping, zero DC offset
  - Determinism : 100% deterministic via fixed NumPy PCG64 seeds

Exact sync contract matching video/config.js:
  - FLAME_EVENTS timestamps: 2.34s, 7.82s, 8.20s, 10.12s, 15.05s, 15.52s
  - Speed = 52.0 m/s -> Gantries every 120 m (2.3077s), Expansion joints every 30 m (0.5769s)
  - Close rig shots: 5.15s .. 7.35s
  - Harmonic lift: 7.35s | Climactic octave double: 12.80s
  - Shot 8 Oncoming FPV Whip-Flyby Doppler peak: 14.55s
  - Intro fade-in: 0.25s | Outro fade-out: 16.25s .. 16.80s (0.55s)
"""

from __future__ import annotations

import os
import math
import wave
import numpy as np
from scipy import signal

# =============================================================================
# 1. EXACT SYNC & AUDIO CONTRACT (from video/config.js)
# =============================================================================
SR = 48000
DURATION = 16.8
N = int(round(SR * DURATION))  # 806400 samples EXACTLY
BPM = 135.0
BEAT_SEC = 60.0 / BPM          # 0.4444444... s
STEP_SEC = BEAT_SEC / 4.0      # 0.1111111... s (16th note)
SPEED = 52.0                   # m/s (~187 km/h)
GANTRY_PERIOD = 120.0 / SPEED  # 2.3076923... s
JOINT_PERIOD = 30.0 / SPEED    # 0.5769230... s

# Exact FLAME_EVENTS from video/config.js
FLAME_EVENTS = [
    {"t0": 2.34,  "dur": 0.34, "intensity": 1.00},  # Shot 2 upshift flame pop
    {"t0": 7.82,  "dur": 0.28, "intensity": 0.92},  # Shot 6 upshift flame #1
    {"t0": 8.20,  "dur": 0.36, "intensity": 1.05},  # Shot 6 double backfire pop #2
    {"t0": 10.12, "dur": 0.24, "intensity": 0.78},  # Shot 7 FPV overtake pop
    {"t0": 15.05, "dur": 0.36, "intensity": 1.08},  # Shot 8 finale flame #1
    {"t0": 15.52, "dur": 0.48, "intensity": 1.15},  # Shot 8 finale massive blue-orange flame #2
]

# Time array
T = np.arange(N, dtype=np.float64) / SR


# =============================================================================
# 2. DSP UTILITIES
# =============================================================================
def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def smoothstep(e0: float, e1: float, x: np.ndarray | float) -> np.ndarray | float:
    u = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def pan_gains(pan: float | np.ndarray) -> tuple[np.ndarray | float, np.ndarray | float]:
    """Constant-power stereo panning: pan in [-1 (L), +1 (R)]."""
    p = np.clip(pan, -1.0, 1.0)
    theta = (p + 1.0) * (np.pi * 0.25)
    return np.cos(theta), np.sin(theta)


def sos_lowpass(x: np.ndarray, cutoff: float, order: int = 4) -> np.ndarray:
    sos = signal.butter(order, np.clip(cutoff, 20.0, SR * 0.45), btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def sos_highpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, np.clip(cutoff, 15.0, SR * 0.45), btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def sos_bandpass(x: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    lo_c = np.clip(lo, 20.0, SR * 0.42)
    hi_c = np.clip(hi, lo_c + 20.0, SR * 0.46)
    sos = signal.butter(order, [lo_c, hi_c], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def biquad_peak(x: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    """Peaking EQ filter for precision acoustic & exhaust formant sculpting."""
    w0 = 2.0 * np.pi * freq / SR
    alpha = np.sin(w0) / (2.0 * q)
    a_amp = 10.0 ** (gain_db / 40.0)
    b0 = 1.0 + alpha * a_amp
    b1 = -2.0 * np.cos(w0)
    b2 = 1.0 - alpha * a_amp
    a0 = 1.0 + alpha / a_amp
    a1 = -2.0 * np.cos(w0)
    a2 = 1.0 - alpha / a_amp
    sos = np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])
    return signal.sosfilt(sos, x, axis=0)


def generate_pink_noise(length: int, rng: np.random.Generator) -> np.ndarray:
    """Deterministic spectral 1/f pink noise via FFT shaping."""
    white = rng.standard_normal(length)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(length, d=1.0 / SR)
    scale = 1.0 / np.sqrt(np.maximum(freqs, 35.0))
    scale[0] = 0.0
    pink = np.fft.irfft(spec * scale, n=length)
    pink /= (np.std(pink) + 1e-12)
    return pink


def make_dark_hall_ir(dur: float = 2.15, rng: np.random.Generator | None = None) -> np.ndarray:
    """
    Sculpted deterministic stereo dark-hall impulse response with EXACT L2 energy
    normalization (unity RMS gain on steady-state convolution) so reverb sends
    behave identically to studio sends (-12 to -6 dB lush hall tail, zero washout!).
    """
    if rng is None:
        rng = np.random.default_rng(77123)
    n_ir = int(SR * dur)
    t_ir = np.arange(n_ir, dtype=np.float64) / SR
    ir = np.zeros((n_ir, 2), dtype=np.float64)

    for ch in range(2):
        noise = rng.standard_normal(n_ir)
        # 20ms pre-delay + smooth density bloom over 65ms
        bloom = smoothstep(0.018, 0.082, t_ir)
        low_band = sos_lowpass(noise, 1750.0, order=2) * np.exp(-t_ir / 0.72) * bloom
        mid_band = sos_bandpass(noise, 700.0, 4400.0, order=2) * np.exp(-t_ir / 0.54) * bloom
        hi_band = sos_bandpass(noise, 3400.0, 9600.0, order=2) * np.exp(-t_ir / 0.30) * bloom
        tail = 0.52 * low_band + 0.44 * mid_band + 0.24 * hi_band

        # Asymmetric stereo early reflections for cinematic width
        er_times = [0.014, 0.023, 0.032, 0.045, 0.059] if ch == 0 else [0.018, 0.027, 0.038, 0.051, 0.065]
        er_amps = [0.32, -0.25, 0.20, -0.15, 0.11]
        for et, ea in zip(er_times, er_amps):
            idx = int(et * SR)
            if idx < n_ir - 48:
                w = np.exp(-np.arange(40) / 10.0) * rng.standard_normal(40)
                tail[idx:idx + 40] += ea * 0.18 * w

        tail = sos_highpass(tail, 160.0, order=2)
        # Exact L2 norm normalization -> unity RMS convolution energy!
        l2_norm = np.sqrt(np.sum(tail ** 2) + 1e-12)
        ir[:, ch] = tail / l2_norm

    return ir


def apply_stereo_reverb(sig: np.ndarray, ir: np.ndarray) -> np.ndarray:
    out = np.zeros_like(sig)
    for ch in range(2):
        out[:, ch] = signal.fftconvolve(sig[:, ch], ir[:, ch], mode="full")[:len(sig)]
    return out


def apply_ping_pong_delay(
    sig: np.ndarray,
    tap1_sec: float = 3.0 * STEP_SEC,  # 3/16 dotted eighth = 0.3333s
    tap2_sec: float = 2.0 * STEP_SEC,  # 1/8 note = 0.2222s
    feedback: float = 0.42,
    num_echoes: int = 6,
) -> np.ndarray:
    """Wide stereo ping-pong delay with 3/16 & 1/8 taps and warm analog darkening."""
    n = len(sig)
    wet = np.zeros((n, 2), dtype=np.float64)
    base_l = sos_bandpass(sig[:, 0], 360.0, 5600.0, order=2)
    base_r = sos_bandpass(sig[:, 1], 360.0, 5600.0, order=2)

    d1 = int(round(tap1_sec * SR))
    d2 = int(round(tap2_sec * SR))

    cur_l = base_l.copy()
    cur_r = base_r.copy()
    gain = 0.48
    for k in range(1, num_echoes + 1):
        shift = k * d1
        if shift >= n:
            break
        if k % 2 == 1:
            wet[shift:, 1] += cur_l[:n - shift] * gain
            wet[shift:, 0] += cur_r[:n - shift] * (gain * 0.25)
        else:
            wet[shift:, 0] += cur_l[:n - shift] * gain
            wet[shift:, 1] += cur_r[:n - shift] * (gain * 0.25)
        cur_l = sos_lowpass(cur_l, max(1300.0, 5200.0 - k * 550.0), order=1)
        cur_r = sos_lowpass(cur_r, max(1300.0, 5200.0 - k * 550.0), order=1)
        gain *= feedback

    # 1/8 secondary rhythmic shimmer tap
    gain2 = 0.26
    for k in range(1, 4):
        shift = k * d2
        if shift >= n:
            break
        if k % 2 == 1:
            wet[shift:, 0] += base_r[:n - shift] * gain2
        else:
            wet[shift:, 1] += base_l[:n - shift] * gain2
        gain2 *= 0.34

    return wet


def layer_stats(name: str, sig: np.ndarray) -> str:
    rms = float(np.sqrt(np.mean(sig ** 2) + 1e-12))
    pk = float(np.max(np.abs(sig)) + 1e-12)
    return f"  {name:16s}: RMS={20.0*math.log10(rms):6.2f} dBFS | Peak={20.0*math.log10(pk):6.2f} dBFS"


# =============================================================================
# 3. LAYER 1: DARK SYNTHWAVE / TRANCE ARPEGGIO, REESE BASS, PAD & DRUMS
# =============================================================================
def synth_bandlimited_arp_note(
    freq: float,
    n_samples: int,
    fc_start: float,
    fc_end: float,
    resonance_q: float,
    rng: np.random.Generator,
    square_mix: float = 0.30,
) -> np.ndarray:
    """
    Razor-clean band-limited 5-voice stereo supersaw + square trance arp pluck
    with analytical resonant lowpass filter envelope (ZERO aliasing, super punchy pluck!).
    """
    t_loc = np.arange(n_samples, dtype=np.float64) / SR
    # Fast plucky filter sweep on every 16th note
    fc = fc_end + (fc_start - fc_end) * np.exp(-t_loc / 0.036)
    fc = np.clip(fc, 220.0, SR * 0.42)

    # Crisp trance pluck amp envelope: 1.8ms attack, snappy 55ms decay, tight release
    attack = np.minimum(t_loc / 0.0018, 1.0)
    decay = 0.14 + 0.86 * np.exp(-t_loc / 0.058)
    release = np.clip((n_samples - np.arange(n_samples)) / (0.014 * SR), 0.0, 1.0)
    amp_env = attack * decay * release

    detune_cents = [-14.0, -6.0, 0.0, 6.0, 14.0]
    voice_pans = [-0.68, -0.34, 0.0, 0.34, 0.68]
    voice_weights = [0.76, 0.90, 1.08, 0.90, 0.76]

    out = np.zeros((n_samples, 2), dtype=np.float64)
    nyq_limit = 0.42 * SR

    for cents, pan, w in zip(detune_cents, voice_pans, voice_weights):
        f_v = freq * (2.0 ** (cents / 1200.0))
        max_k = min(22, int(nyq_limit / max(f_v, 20.0)))
        if max_k < 1:
            continue
        phase0 = rng.uniform(0.0, 2.0 * np.pi)
        v_sig = np.zeros(n_samples, dtype=np.float64)
        for k in range(1, max_k + 1):
            fk = k * f_v
            h_amp = (1.0 / k) * (1.0 + (square_mix * 0.90 if (k % 2 == 1) else -square_mix * 0.32))
            ratio = fk / fc
            r2 = ratio * ratio
            denom = np.sqrt((1.0 - r2) ** 2 + (ratio / resonance_q) ** 2)
            h_filt = 1.0 / np.maximum(denom, 0.24)
            h_filt *= 1.0 / np.sqrt(1.0 + r2 * r2)
            v_sig += h_amp * h_filt * np.sin(2.0 * np.pi * fk * t_loc + k * phase0)

        gl, gr = pan_gains(pan)
        out[:, 0] += v_sig * (w * gl)
        out[:, 1] += v_sig * (w * gr)

    out *= (0.24 * amp_env[:, None])
    return out


def build_music_layer(hall_ir: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """
    Constructs:
      - Soaring 16th-note F-minor dark synthwave/trance arpeggio (135 BPM)
      - Harmonic lift at t=7.35s & climactic octave double at t=12.80s
      - Wide stereo 3/16 & 1/8 ping-pong delay + dark hall shimmer tail
      - Deep pulsing Reese sub-bass (F1 -> C#1 -> D#1 -> C1)
      - Lush dark cinematic pad chords (subtle bed)
      - Punchy sidechained 135 BPM electronic kick, crisp snare/clap, airy 16th hi-hats
    """
    rng = np.random.default_rng(135001)
    n_steps = int(math.ceil(DURATION / STEP_SEC))
    bar_len_sec = 16.0 * STEP_SEC

    # -------------------------------------------------------------------------
    # A. 135 BPM ELECTRONIC KICK, CRISP SNARE/CLAP & AIRY 16TH HI-HATS
    # -------------------------------------------------------------------------
    drums = np.zeros((N, 2), dtype=np.float64)
    sidechain = np.ones(N, dtype=np.float64)

    # Punchy trance/synthwave kick (mono center!)
    kick_len = int(0.24 * SR)
    t_k = np.arange(kick_len, dtype=np.float64) / SR
    f_kick = 47.0 + 130.0 * np.exp(-t_k / 0.019) + 55.0 * np.exp(-t_k / 0.004)
    phi_kick = 2.0 * np.pi * np.cumsum(f_kick) / SR
    env_kick = np.exp(-t_k / 0.088) * np.minimum(t_k / 0.0010, 1.0)
    click_kick = np.exp(-t_k / 0.0028) * np.sin(2.0 * np.pi * 3100.0 * t_k)
    kick_base = np.tanh((np.sin(phi_kick) * env_kick * 1.45 + 0.34 * click_kick) * 1.18)
    kick_base = sos_lowpass(kick_base, 5400.0, order=2)
    kick_intro = sos_lowpass(kick_base, 280.0, order=2) * 0.72

    # Crisp snappy snare + layered stereo clap
    snare_len = int(0.24 * SR)
    t_s = np.arange(snare_len, dtype=np.float64) / SR
    f_sn = 160.0 + 105.0 * np.exp(-t_s / 0.013)
    body_sn = np.sin(2.0 * np.pi * np.cumsum(f_sn) / SR) * np.exp(-t_s / 0.044) * 0.68
    sn_noise_l = sos_bandpass(rng.standard_normal(snare_len), 1200.0, 10500.0, order=2)
    sn_noise_r = sos_bandpass(rng.standard_normal(snare_len), 1200.0, 10500.0, order=2)
    clap_env = (
        np.exp(-t_s / 0.010)
        + 0.80 * np.exp(-np.maximum(t_s - 0.009, 0.0) / 0.011) * (t_s >= 0.009)
        + 0.65 * np.exp(-np.maximum(t_s - 0.019, 0.0) / 0.058) * (t_s >= 0.019)
    ) * np.minimum(t_s / 0.0008, 1.0)
    snare_stereo = np.column_stack([
        body_sn + 0.68 * sn_noise_l * clap_env,
        body_sn + 0.68 * sn_noise_r * clap_env,
    ])
    snare_stereo = np.tanh(snare_stereo * 1.25) * 0.82

    # Airy crisp 16th hi-hats
    hat_c_len = int(0.058 * SR)
    t_hc = np.arange(hat_c_len, dtype=np.float64) / SR
    hat_closed = np.column_stack([
        sos_bandpass(rng.standard_normal(hat_c_len), 7500.0, 16000.0, order=3) * np.exp(-t_hc / 0.014),
        sos_bandpass(rng.standard_normal(hat_c_len), 7500.0, 16000.0, order=3) * np.exp(-t_hc / 0.014),
    ]) * 0.25

    hat_o_len = int(0.15 * SR)
    t_ho = np.arange(hat_o_len, dtype=np.float64) / SR
    hat_open = np.column_stack([
        sos_bandpass(rng.standard_normal(hat_o_len), 7000.0, 15800.0, order=3) * np.exp(-t_ho / 0.050),
        sos_bandpass(rng.standard_normal(hat_o_len), 7000.0, 15800.0, order=3) * np.exp(-t_ho / 0.050),
    ]) * 0.24

    snare_dry = np.zeros((N, 2), dtype=np.float64)
    for step in range(n_steps):
        t0 = step * STEP_SEC
        idx = int(round(t0 * SR))
        if idx >= N:
            break
        in_bar = step % 16
        bar = step // 16
        is_pre_lift_fill = (bar == 3 and in_bar >= 12)

        # KICK on quarter notes (0, 4, 8, 12)
        if in_bar % 4 == 0 and not (bar == 3 and in_bar == 12):
            k_wave = kick_intro if (bar == 0 and in_bar < 12) else kick_base
            k_gain = 0.92 if t0 < 7.10 else (1.02 if t0 < 12.80 else 1.10)
            end = min(N, idx + kick_len)
            m = end - idx
            drums[idx:end, 0] += k_wave[:m] * k_gain
            drums[idx:end, 1] += k_wave[:m] * k_gain

            sc_len = min(N - idx, int(0.18 * SR))
            t_sc = np.arange(sc_len, dtype=np.float64) / SR
            sc_depth = 0.45 if bar == 0 else 0.78
            sc_curve = 1.0 - sc_depth * np.exp(-t_sc / 0.068) * np.minimum(t_sc / 0.003, 1.0)
            sidechain[idx:idx + sc_len] = np.minimum(sidechain[idx:idx + sc_len], sc_curve)

        # SNARE/CLAP on beats 2 & 4 starting Bar 1 (t >= 1.77s)
        if bar >= 1 and in_bar in (4, 12):
            s_gain = 0.80 if t0 < 7.10 else (0.92 if t0 < 12.80 else 1.00)
            end = min(N, idx + snare_len)
            snare_dry[idx:end] += snare_stereo[:end - idx] * s_gain
        if is_pre_lift_fill:
            roll_gain = 0.36 + 0.15 * (in_bar - 12)
            end = min(N, idx + snare_len)
            snare_dry[idx:end] += snare_stereo[:end - idx] * roll_gain

        # AIRY 16TH HI-HATS
        if t0 >= 0.44:
            if in_bar in (2, 6, 10, 14):
                if bar >= 2 and in_bar in (6, 14):
                    h_gain = 0.56 if t0 < 7.35 else (0.76 if t0 < 12.80 else 0.90)
                    end = min(N, idx + hat_o_len)
                    drums[idx:end] += hat_open[:end - idx] * h_gain
                else:
                    h_gain = 0.62 if t0 < 7.35 else 0.85
                    end = min(N, idx + hat_c_len)
                    drums[idx:end] += hat_closed[:end - idx] * h_gain
            else:
                h_gain = (0.24 if in_bar % 2 == 0 else 0.36) * (0.65 if t0 < 3.55 else (1.0 if t0 < 12.80 else 1.25))
                end = min(N, idx + hat_c_len)
                gl, gr = pan_gains(-0.24 if (step % 2 == 0) else 0.24)
                drums[idx:end, 0] += hat_closed[:end - idx, 0] * (h_gain * gl)
                drums[idx:end, 1] += hat_closed[:end - idx, 1] * (h_gain * gr)

    # Crisp subtle gated hall splash on snare (using unity-normalized IR!)
    snare_verb = apply_stereo_reverb(snare_dry, hall_ir[:int(0.85 * SR)]) * 0.28
    drums += snare_dry + snare_verb

    # -------------------------------------------------------------------------
    # B. SOARING 16TH-NOTE DARK SYNTHWAVE / TRANCE ARPEGGIO LEAD (F MINOR)
    # -------------------------------------------------------------------------
    # Signature motif: F4-G4-G#4-C5-G#4-G4-D#5-C5 spanning 2 octaves across bars!
    arp_patterns = {
        0: [65, 67, 68, 72, 68, 67, 75, 72,  65, 67, 68, 72, 77, 75, 72, 68],  # Fm
        1: [65, 68, 72, 73, 72, 68, 77, 73,  61, 65, 68, 72, 77, 73, 72, 68],  # Db
        2: [67, 70, 75, 79, 75, 70, 77, 75,  63, 67, 70, 75, 79, 77, 75, 70],  # Eb
        3: [67, 72, 75, 79, 75, 72, 77, 75,  67, 72, 75, 79, 80, 79, 77, 75],  # Cm
    }
    lift_upper = {
        0: [77, 79, 80, 84, 80, 79, 87, 84,  77, 79, 80, 84, 89, 87, 84, 80],
        1: [77, 80, 84, 85, 84, 80, 89, 85,  73, 77, 80, 84, 89, 85, 84, 80],
        2: [79, 82, 87, 91, 87, 82, 89, 87,  75, 79, 82, 87, 91, 89, 87, 82],
        3: [79, 84, 87, 91, 87, 84, 89, 87,  79, 84, 87, 91, 92, 91, 89, 87],
    }

    arp_dry = np.zeros((N, 2), dtype=np.float64)
    arp_shimmer_send = np.zeros((N, 2), dtype=np.float64)
    # Crisp 16th articulation (1.12x step -> tight, hypnotic, super clear!)
    note_len = int(round(STEP_SEC * 1.12 * SR))

    for step in range(n_steps):
        t0 = step * STEP_SEC
        idx = int(round(t0 * SR))
        if idx >= N:
            break
        bar = step // 16
        in_bar = step % 16
        chord_idx = bar % 4

        midi_note = arp_patterns[chord_idx][in_bar]
        freq = midi_to_hz(midi_note)

        # Dynamic resonant lowpass filter opening smoothly across bars!
        lift_env = float(smoothstep(7.15, 7.60, t0))
        climax_env = float(smoothstep(12.60, 13.05, t0))
        fc_end = 980.0 + 1900.0 * float(smoothstep(0.0, 6.8, t0)) + 2400.0 * lift_env + 2600.0 * climax_env
        fc_start = min(fc_end * 2.85, 13200.0)
        q_val = 2.6 + 0.9 * lift_env + 0.4 * climax_env

        # Velocity accent groove
        vel = 1.05 if (in_bar % 4 == 0) else (0.86 if (in_bar % 2 == 0) else 0.72)
        if in_bar in (6, 12, 13):
            vel *= 1.15

        end = min(N, idx + note_len)
        m = end - idx
        note_sig = synth_bandlimited_arp_note(freq, note_len, fc_start, fc_end, q_val, rng, square_mix=0.30)
        arp_dry[idx:end] += note_sig[:m] * vel

        # Harmonic lift at t=7.35s + Climactic full octave double at t=12.80s!
        oct_blend = 0.30 * float(smoothstep(7.25, 7.55, t0)) + 0.62 * float(smoothstep(12.70, 12.95, t0))
        if oct_blend > 0.01:
            hi_freq = midi_to_hz(lift_upper[chord_idx][in_bar])
            hi_sig = synth_bandlimited_arp_note(
                hi_freq, note_len, min(fc_start * 1.18, 14200.0), min(fc_end * 1.15, 10200.0),
                q_val * 0.85, rng, square_mix=0.20
            )
            arp_dry[idx:end] += hi_sig[:m] * (vel * oct_blend)
            arp_shimmer_send[idx:end] += hi_sig[:m] * (vel * (0.45 + 0.55 * climax_env))

    arp_dry = sos_highpass(arp_dry, 220.0, order=2)
    # Subtle presence sparkle on lead arp
    arp_dry = biquad_peak(arp_dry, 3100.0, q=1.4, gain_db=2.8)

    # Wide stereo ping-pong delay (3/16 & 1/8 taps) + lush dark hall shimmer tail
    arp_delay = apply_ping_pong_delay(arp_dry, tap1_sec=3.0 * STEP_SEC, tap2_sec=2.0 * STEP_SEC, feedback=0.44)
    arp_hall = apply_stereo_reverb(arp_dry * 0.62 + arp_delay * 0.40 + arp_shimmer_send * 0.65, hall_ir)

    # Gentle sidechain breathing on arp (-2.2 dB on kick)
    arp_sc = 1.0 - (1.0 - sidechain) * 0.28
    arp_bus = (arp_dry * 1.05 + arp_delay * 0.46 + arp_hall * 0.42) * arp_sc[:, None]

    # -------------------------------------------------------------------------
    # C. DEEP PULSING CINEMATIC REESE SUB-BASS (F1 -> C#1 -> D#1 -> C1)
    # -------------------------------------------------------------------------
    bass_roots_midi = [29, 25, 27, 24]  # F1, C#1, D#1, C1
    bass_f0 = np.zeros(N, dtype=np.float64)
    for bar in range(int(math.ceil(DURATION / bar_len_sec))):
        i0 = int(round(bar * bar_len_sec * SR))
        i1 = min(N, int(round((bar + 1) * bar_len_sec * SR)))
        if i0 >= N:
            break
        bass_f0[i0:i1] = midi_to_hz(bass_roots_midi[bar % 4])
    bass_f0 = signal.sosfilt(signal.butter(2, 18.0, btype="low", fs=SR, output="sos"), bass_f0)
    bass_f0[:int(0.025 * SR)] = midi_to_hz(bass_roots_midi[0])

    # Pure MONO sub fundamental + warm 2nd harmonic
    phi_sub = 2.0 * np.pi * np.cumsum(bass_f0) / SR
    low_comp = np.clip((44.0 - bass_f0) / 14.0, 0.0, 1.0)
    sub_mono = np.sin(phi_sub) * (0.88 - 0.10 * low_comp) + np.sin(2.0 * phi_sub) * (0.32 + 0.24 * low_comp)
    sub_mono = sos_lowpass(sub_mono, 130.0, order=3)

    # Thick detuned stereo Reese mid-bass (octave up)
    reese_l = np.zeros(N, dtype=np.float64)
    reese_r = np.zeros(N, dtype=np.float64)
    for cents, pan in [(-15.0, -0.58), (-6.5, -0.28), (0.0, 0.0), (6.5, 0.28), (15.0, 0.58)]:
        f_r = (bass_f0 * 2.0) * (2.0 ** (cents / 1200.0))
        phi_r = 2.0 * np.pi * np.cumsum(f_r) / SR + rng.uniform(0.0, 2.0 * np.pi)
        saw = np.zeros(N, dtype=np.float64)
        for k in range(1, 9):
            saw += (1.0 / k) * np.sin(k * phi_r)
        gl, gr = pan_gains(pan)
        reese_l += saw * (0.22 * gl)
        reese_r += saw * (0.22 * gr)

    reese_stereo = np.column_stack([reese_l, reese_r])
    reese_lo = sos_lowpass(np.tanh(reese_stereo * 1.65), 370.0, order=3)
    reese_hi = sos_lowpass(np.tanh(reese_stereo * 1.85), 820.0, order=3)
    reese_open = smoothstep(3.5, 13.0, T)[:, None]
    reese_mid = sos_highpass(reese_lo * (1.0 - reese_open) + reese_hi * reese_open, 85.0, order=2)

    bass_pulse = 0.82 + 0.18 * np.sin(2.0 * np.pi * (T / (2.0 * STEP_SEC)) - np.pi * 0.5)
    bass_sc = sidechain ** 1.35
    bass_bus = (np.column_stack([sub_mono, sub_mono]) * 0.68 + reese_mid * 0.36) * (bass_pulse * bass_sc)[:, None]

    # -------------------------------------------------------------------------
    # D. LUSH DARK CINEMATIC SYNTH PAD (Subtle Atmospheric Chord Glue)
    # -------------------------------------------------------------------------
    pad_chords = [
        [53, 56, 60, 67],  # Fm9
        [49, 53, 56, 60],  # Dbmaj7
        [51, 55, 58, 63],  # Eb
        [48, 51, 55, 62],  # Cm9
    ]
    pad_dry = np.zeros((N, 2), dtype=np.float64)
    for bar in range(int(math.ceil(DURATION / bar_len_sec))):
        i0 = int(round(bar * bar_len_sec * SR))
        i1 = min(N, int(round((bar + 1) * bar_len_sec * SR)))
        if i0 >= N:
            break
        m = i1 - i0
        t_b = np.arange(m, dtype=np.float64) / SR
        ch_env = smoothstep(0.0, 0.14, t_b) * (1.0 - 0.5 * smoothstep(bar_len_sec - 0.14, bar_len_sec, t_b))
        for idx_n, mn in enumerate(pad_chords[bar % 4]):
            f_n = midi_to_hz(mn)
            for det, pn in [(-10.0, -0.75), (0.0, 0.0), (10.0, 0.75)]:
                fv = f_n * (2.0 ** (det / 1200.0))
                ph = 2.0 * np.pi * fv * t_b + rng.uniform(0.0, 2.0 * np.pi)
                w_sig = (np.sin(ph) + 0.45 * np.sin(2.0 * ph) + 0.22 * np.sin(3.0 * ph) + 0.10 * np.sin(4.0 * ph)) * (0.036 * ch_env)
                gl, gr = pan_gains(pn * (0.85 if idx_n % 2 == 0 else -0.85))
                pad_dry[i0:i1, 0] += w_sig * gl
                pad_dry[i0:i1, 1] += w_sig * gr

    pad_dry = sos_bandpass(pad_dry, 220.0, 2900.0, order=2)
    pad_verb = apply_stereo_reverb(pad_dry, hall_ir)
    pad_arc = 0.24 + 0.24 * smoothstep(7.10, 7.80, T) + 0.24 * smoothstep(12.50, 13.10, T)
    pad_sc = 1.0 - (1.0 - sidechain) * 0.58
    pad_bus = (pad_dry * 0.45 + pad_verb * 0.60) * (pad_arc * pad_sc)[:, None]

    sub_buses = {
        "drums": drums * 0.56,
        "reese_bass": bass_bus * 0.46,
        "arp_lead": arp_bus * 0.58,
        "synth_pad": pad_bus * 1.42,
    }
    music = sub_buses["drums"] + sub_buses["reese_bass"] + sub_buses["arp_lead"] + sub_buses["synth_pad"]
    return music, sub_buses


# =============================================================================
# 4. LAYER 2: PHYSICALLY-MODELED GR86 FLAT-4 BOXER + TITANIUM EXHAUST + FLYBY
# =============================================================================
def build_rpm_and_throttle_curve() -> tuple[np.ndarray, np.ndarray]:
    """
    Exact multi-gear GR86 RPM & throttle load curve synced to FLAME_EVENTS upshifts:
      - 0.00 -> 2.34s : 3rd gear pull 4950 -> 7560 RPM -> UPSHIFT #1 (2.34s)
      - 2.44 -> 7.82s : 4th gear screaming pull 5250 -> 7620 RPM -> UPSHIFT #2 (7.82s)
      - 7.92 -> 8.20s : Short overrun pop / throttle blip -> double pop (8.20s)
      - 8.30 -> 10.12s: Hard lane-weave overtake pull 5650 -> 7500 RPM -> UPSHIFT #3 (10.12s)
      - 10.22 -> 15.05s: Screaming 5th gear pull through Shot 8 flyby (14.55s) 5450 -> 7650 RPM -> UPSHIFT #4 (15.05s)
      - 15.15 -> 16.80s: 6th gear overdrive + overrun pop at 15.52s -> receding run
    """
    knots_t = np.array([
        0.00, 1.15, 2.32, 2.35, 2.45,
        4.10, 5.65, 7.25, 7.80, 7.83, 7.93,
        8.18, 8.21, 8.32,
        9.25, 10.10, 10.13, 10.23,
        11.95, 13.75, 14.55, 15.03, 15.06, 15.17,
        15.50, 15.53, 15.68, 16.80
    ], dtype=np.float64)
    knots_rpm = np.array([
        4950, 6350, 7560, 7400, 5250,
        6180, 6850, 7420, 7620, 7460, 5920,
        6120, 5880, 5650,
        6680, 7500, 7350, 5450,
        6420, 7180, 7480, 7650, 7480, 6120,
        6280, 6020, 5800, 6180
    ], dtype=np.float64)

    rpm = np.interp(T, knots_t, knots_rpm)
    rpm = signal.sosfilt(signal.butter(2, 16.0, btype="low", fs=SR, output="sos"), rpm)
    rpm += 18.0 * np.sin(2.0 * np.pi * 4.5 * T) + 10.0 * np.sin(2.0 * np.pi * 12.1 * T)

    throttle = np.ones(N, dtype=np.float64)
    for t_cut, dur_cut, floor_val in [
        (2.33, 0.11, 0.22),
        (7.81, 0.11, 0.20),
        (8.19, 0.12, 0.28),
        (10.11, 0.10, 0.25),
        (15.04, 0.12, 0.18),
        (15.51, 0.16, 0.28),
    ]:
        env_down = smoothstep(t_cut - 0.014, t_cut + 0.010, T)
        env_up = smoothstep(t_cut + dur_cut * 0.55, t_cut + dur_cut, T)
        throttle *= 1.0 - (1.0 - floor_val) * (env_down - env_up)

    return rpm, throttle


def build_engine_layer() -> np.ndarray:
    """
    Physically-modeled Toyota GR86 FA24 Flat-4 Boxer + UEL Header + Quad Burnt-Titanium Exhaust:
      - Two-bank uneven-length (UEL) header exhaust pulse train:
          Left bank (cyl 2 & 4) fires at crank phases 0 & 2*pi;
          Right bank (cyl 1 & 3) fires at crank phases pi + delta_uel & 3*pi + delta_uel,
          creating the unmistakable lumpy flat-4 boxer rumble at low-mid harmonics +
          razor-sharp screaming titanium howl from 4500 -> 7650 RPM!
      - Close rig shot presence boost (5.15s .. 7.35s)
      - True physical acoustic Doppler flyby + rapid stereo whip-whoosh peaking at t = 14.55s!
    """
    rng = np.random.default_rng(862400)
    rpm, throttle = build_rpm_and_throttle_curve()

    # Physical acoustic Doppler & proximity for Shot 8 Oncoming FPV Whip-Flyby (14.55s)
    t_flyby = 14.55
    flyby_window = smoothstep(13.15, 13.70, T) * (1.0 - smoothstep(15.25, 15.85, T))
    dz = (T - t_flyby) * SPEED
    d_lat = 2.50
    r_dist = np.sqrt(dz * dz + d_lat * d_lat)
    v_rad = -SPEED * (dz / r_dist)
    doppler_raw = 343.0 / (343.0 - v_rad)  # ~1.18 -> 1.00 -> ~0.87
    doppler = 1.0 + (doppler_raw - 1.0) * flyby_window

    # Crankshaft revolution frequency & 4-stroke cycle phase (one 4-stroke cycle = 2 crank revs)
    f_rev = (rpm / 60.0) * doppler
    phi_rev = 2.0 * np.pi * np.cumsum(f_rev) / SR
    rpm_norm = np.clip((rpm - 4500.0) / 3150.0, 0.0, 1.0)

    # -------------------------------------------------------------------------
    # A. Two-Bank Uneven-Length (UEL) Header Combustion Pulse Synthesis
    # Bank L fires at phi_rev = 0, 2*pi (order 1 pulse train -> harmonics 1, 2, 3, 4...)
    # Bank R fires at phi_rev = pi + uel_lag (slight uneven runner phase offset ~0.58 rad!)
    # Summing Bank L + Bank R naturally boosts even firing orders (2, 4, 6, 8) AND creates
    # authentic boxer UEL odd/sub-harmonics (1, 1.5, 3, 5) with organic phase beating!
    # -------------------------------------------------------------------------
    uel_lag = 0.56  # radians (~32 deg crank delay from uneven header runner length!)

    def bank_pulse_wave(phi: np.ndarray) -> np.ndarray:
        # Sharp realistic exhaust pressure pulse (skewed resonant impulse train via cosine power + harmonics)
        # Wrapped phase in [0, 2*pi)
        w = np.zeros(N, dtype=np.float64)
        # Crisp combustion harmonics (1..14 crank orders per bank)
        weights = [
            (1, 0.52, -0.10),
            (2, 0.72,  0.15),
            (3, 0.36,  0.22),
            (4, 0.54,  0.34),
            (5, 0.24,  0.24),
            (6, 0.38,  0.40),
            (7, 0.16,  0.22),
            (8, 0.26,  0.36),
            (9, 0.11,  0.18),
            (10, 0.18, 0.30),
            (12, 0.13, 0.26),
            (14, 0.08, 0.20),
        ]
        for k, a0, ahi in weights:
            w += (a0 + ahi * (rpm_norm ** 1.15)) * np.cos(k * phi - 0.18 * k)
        return w

    bank_l = bank_pulse_wave(phi_rev)
    bank_r = bank_pulse_wave(phi_rev + np.pi + uel_lag)
    # Add genuine half-order boxer combustion asymmetry (subtle 0.5x & 1.5x cycle throb)
    boxer_throb = (
        0.32 * np.sin(0.5 * phi_rev + 0.3)
        + 0.42 * np.sin(1.5 * phi_rev + 1.1)
        + 0.24 * np.sin(2.5 * phi_rev + 2.0)
    ) * (1.0 - 0.30 * rpm_norm)

    # Organic cylinder-to-cylinder combustion pressure jitter (removes static oscillator feel!)
    comb_jitter = 1.0 + 0.16 * sos_bandpass(rng.standard_normal(N), 18.0, 95.0, order=2)
    eng_core = (0.56 * bank_l + 0.52 * bank_r + boxer_throb) * comb_jitter
    # Asymmetric manifold saturation -> throaty aggressive flat-4 boxer snarl
    drive = 0.92 + 0.62 * throttle + 0.32 * rpm_norm
    eng_driven = np.tanh((eng_core * 0.40 * drive + 0.11)) - np.tanh(0.11)

    # -------------------------------------------------------------------------
    # B. Pressurized Exhaust Gas Flow & Intake Induction Roar
    # -------------------------------------------------------------------------
    gas_noise = sos_bandpass(rng.standard_normal(N), 240.0, 3400.0, order=2)
    pulse_mod = 0.48 + 0.34 * np.cos(2.0 * phi_rev) + 0.18 * np.cos(phi_rev)
    gas_roar = gas_noise * pulse_mod * (0.40 + 0.48 * rpm_norm) * (0.42 + 0.58 * throttle)

    # -------------------------------------------------------------------------
    # C. Quad Burnt-Titanium Cat-Back Resonator Formant Shaping
    # -------------------------------------------------------------------------
    eng_raw = eng_driven * 0.74 + gas_roar * 0.58
    eng_raw = sos_highpass(eng_raw, 78.0, order=2)  # Leave <75 Hz clean for sub-bass & kick
    eng_raw = sos_lowpass(eng_raw, 3400.0, order=3) # Keep >3.4kHz clean so soaring arp sparkles on top!
    eng_shaped = biquad_peak(eng_raw, 175.0, q=1.4, gain_db=5.2)      # Throaty flat-4 boxer rumble punch
    eng_shaped = biquad_peak(eng_shaped, 480.0, q=1.6, gain_db=4.2)   # Raw header / mid-pipe roar
    eng_shaped = biquad_peak(eng_shaped, 1180.0, q=2.0, gain_db=3.8)  # Aggressive upper-mid scream
    eng_shaped = biquad_peak(eng_shaped, 1950.0, q=2.4, gain_db=2.2)  # Burnt-titanium metallic bite

    # -------------------------------------------------------------------------
    # D. Close Rig Shots (5.15..7.35s) + Shot 8 Flyby Proximity (14.55s) + Stereo
    # -------------------------------------------------------------------------
    close_rig = smoothstep(4.95, 5.25, T) * (1.0 - smoothstep(7.20, 7.55, T))
    flyby_prox = 1.0 / np.sqrt(1.0 + (dz / 12.0) ** 2)
    flyby_gain = (1.0 - flyby_window) + flyby_window * (0.32 + 1.38 * flyby_prox)
    recede = 1.0 - 0.50 * smoothstep(15.65, 16.75, T)

    eng_gain = (0.82 + 0.46 * close_rig + 0.16 * rpm_norm) * flyby_gain * recede

    # Stereo dual-bank quad-exhaust width (subtle micro-offset + harmonic spread)
    d_pipe = int(0.0014 * SR)
    eng_l_src = eng_shaped
    eng_r_src = np.concatenate([np.zeros(d_pipe), eng_shaped[:-d_pipe]])
    eng_r_src = biquad_peak(eng_r_src, 1580.0, q=2.8, gain_db=1.6)

    # Dynamic stereo panning: subtle Shot 7 lane weave + dramatic L -> R whip-flyby at 14.55s!
    weave_pan = 0.22 * (smoothstep(8.7, 9.75, T) - smoothstep(10.75, 11.95, T))
    flyby_pan = np.tanh((T - t_flyby) / 0.14) * 0.90 * flyby_window
    pan_eng = np.clip(weave_pan * (1.0 - flyby_window) + flyby_pan, -0.92, 0.92)
    gl, gr = pan_gains(pan_eng)

    eng_stereo = np.column_stack([
        (eng_l_src * 0.68 + eng_r_src * 0.32) * gl * 1.414,
        (eng_r_src * 0.68 + eng_l_src * 0.32) * gr * 1.414,
    ]) * eng_gain[:, None]

    # -------------------------------------------------------------------------
    # E. Dramatic Oncoming FPV Whip-Flyby Air-Shear Whoosh (Peaking at 14.55s!)
    # -------------------------------------------------------------------------
    whoosh_win = np.exp(-0.5 * ((T - t_flyby) / 0.145) ** 2)
    whoosh_tail = np.exp(-np.maximum(T - t_flyby, 0.0) / 0.24) * smoothstep(t_flyby - 0.24, t_flyby, T)
    w_noise_l = rng.standard_normal(N)
    w_noise_r = rng.standard_normal(N)
    w_hi = np.column_stack([sos_bandpass(w_noise_l, 950.0, 4800.0, order=2),
                            sos_bandpass(w_noise_r, 950.0, 4800.0, order=2)])
    w_lo = np.column_stack([sos_bandpass(w_noise_l, 100.0, 660.0, order=2),
                            sos_bandpass(w_noise_r, 100.0, 660.0, order=2)])
    hi_mix = (1.0 - smoothstep(t_flyby - 0.07, t_flyby + 0.12, T))[:, None]
    flyby_whoosh = (w_hi * hi_mix * 0.72 + w_lo * (1.0 - hi_mix * 0.42) * 1.05)
    wgl, wgr = pan_gains(np.tanh((T - t_flyby) / 0.10) * 0.95)
    flyby_whoosh[:, 0] *= wgl * 1.414
    flyby_whoosh[:, 1] *= wgr * 1.414
    flyby_whoosh *= ((whoosh_win * 0.92 + whoosh_tail * 0.35) * 0.62)[:, None]

    return eng_stereo * 0.40 + flyby_whoosh


# =============================================================================
# 5. LAYER 3: EXPLOSIVE EXHAUST BACKFIRE CRACKLES & FLAME POPS
# =============================================================================
def build_backfire_layer() -> tuple[np.ndarray, np.ndarray]:
    """
    Synced to EXACT FLAME_EVENTS timestamps (2.34, 7.82, 8.20, 10.12, 15.05, 15.52s):
      - Razor-crisp gunshot exhaust crack transient
      - Deep chest-thumping sub-bass detonation
      - Hollow burnt-titanium muffler bark resonance
      - Rapid-fire popcorn crackle overrun tail + fiery flame hiss
      - Subtle highway concrete barrier slapback echo
    """
    rng = np.random.default_rng(555086)
    bf = np.zeros((N, 2), dtype=np.float64)
    duck_env = np.ones(N, dtype=np.float64)

    for ev_idx, ev in enumerate(FLAME_EVENTS):
        t0 = ev["t0"]
        dur = ev["dur"]
        inten = ev["intensity"]
        idx0 = int(round(t0 * SR))

        ev_len = int(round((dur + 0.45) * SR))
        t_ev = np.arange(ev_len, dtype=np.float64) / SR

        # 1. Razor-crisp gunshot-like explosive crack transient (0.6ms attack, sharp blast)
        crack_raw = rng.standard_normal(ev_len)
        crack_bp = sos_bandpass(crack_raw, 480.0, 7400.0, order=2)
        crack_env = np.minimum(t_ev / 0.0006, 1.0) * (
            0.82 * np.exp(-t_ev / 0.010) + 0.34 * np.exp(-t_ev / 0.038)
        )
        crack = np.tanh(crack_bp * crack_env * 4.4) * 1.00

        # 2. Concussive sub-bass thump (155 Hz -> 38 Hz punchy drop)
        f_thump = 38.0 + 118.0 * np.exp(-t_ev / 0.018)
        phi_thump = 2.0 * np.pi * np.cumsum(f_thump) / SR
        thump_env = np.minimum(t_ev / 0.0010, 1.0) * np.exp(-t_ev / 0.062)
        thump = np.tanh(np.sin(phi_thump) * thump_env * 2.1) * 0.88

        # 3. Hollow quad burnt-titanium muffler bark resonance
        pipe_ring = (
            0.46 * np.sin(2.0 * np.pi * (415.0 + 24.0 * (ev_idx % 3)) * t_ev) * np.exp(-t_ev / 0.034)
            + 0.30 * np.sin(2.0 * np.pi * (950.0 + 48.0 * (ev_idx % 2)) * t_ev) * np.exp(-t_ev / 0.022)
        )

        # 4. Fiery blue-orange flame whoosh hiss matching visual flame envelope
        flame_noise_l = sos_bandpass(rng.standard_normal(ev_len), 950.0, 5600.0, order=2)
        flame_noise_r = sos_bandpass(rng.standard_normal(ev_len), 950.0, 5600.0, order=2)
        u_fl = np.clip(t_ev / dur, 0.0, 1.0)
        fl_env = (smoothstep(0.0, 0.14, u_fl) ** 0.7) * (1.0 - smoothstep(0.32, 1.0, u_fl))
        fl_env *= (0.76 + 0.24 * np.sin(u_fl * 36.0 + t0 * 17.0)) * (t_ev <= dur)

        # 5. Rapid-fire crackling titanium overrun micro-pops (popcorn tail!)
        crackle_l = np.zeros(ev_len, dtype=np.float64)
        crackle_r = np.zeros(ev_len, dtype=np.float64)
        n_pops = 5 if dur < 0.30 else (7 if dur < 0.40 else 10)
        pop_times = np.sort(rng.uniform(0.022, dur * 0.88, size=n_pops))
        for pt in pop_times:
            pi0 = int(round(pt * SR))
            plen = min(ev_len - pi0, int(0.036 * SR))
            if plen <= 8:
                continue
            tp = np.arange(plen, dtype=np.float64) / SR
            p_decay = (1.0 - pt / (dur * 1.15)) * rng.uniform(0.50, 0.98)
            p_burst = (
                sos_bandpass(rng.standard_normal(plen), 850.0, 7800.0, order=2) * np.exp(-tp / 0.0052)
                + 0.45 * np.sin(2.0 * np.pi * (170.0 + 75.0 * np.exp(-tp / 0.008)) * tp) * np.exp(-tp / 0.013)
            )
            p_burst = np.tanh(p_burst * 2.6) * p_decay * 0.60
            gl, gr = pan_gains(rng.uniform(-0.46, 0.46))
            crackle_l[pi0:pi0 + plen] += p_burst * gl * 1.35
            crackle_r[pi0:pi0 + plen] += p_burst * gr * 1.35

        ev_l = (crack + thump + pipe_ring) * 0.90 + flame_noise_l * fl_env * 0.38 + crackle_l
        ev_r = (crack + thump + pipe_ring) * 0.90 + flame_noise_r * fl_env * 0.38 + crackle_r

        # Outdoor elevated tollway concrete barrier slapback echo
        slap1 = int(0.056 * SR)
        slap2 = int(0.092 * SR)
        dark_echo_l = sos_bandpass(ev_l, 220.0, 2600.0, order=2)
        dark_echo_r = sos_bandpass(ev_r, 220.0, 2600.0, order=2)
        if slap1 < ev_len:
            ev_l[slap1:] += dark_echo_r[:ev_len - slap1] * 0.22
            ev_r[slap1:] += dark_echo_l[:ev_len - slap1] * 0.16
        if slap2 < ev_len:
            ev_r[slap2:] += dark_echo_l[:ev_len - slap2] * 0.14
            ev_l[slap2:] += dark_echo_r[:ev_len - slap2] * 0.10

        pan_ev = 0.15 if abs(t0 - 10.12) < 0.1 else (0.06 if t0 > 14.8 else 0.0)
        gl, gr = pan_gains(pan_ev)

        end = min(N, idx0 + ev_len)
        m = end - idx0
        bf[idx0:end, 0] += ev_l[:m] * (inten * gl * 1.414)
        bf[idx0:end, 1] += ev_r[:m] * (inten * gr * 1.414)

        # Clean transient ducking (-2.8 dB over 75ms) so every gunshot backfire cuts sharply!
        d_len = min(N - idx0, int(0.11 * SR))
        td = np.arange(d_len, dtype=np.float64) / SR
        d_curve = 1.0 - (0.28 * inten) * np.exp(-td / 0.036) * np.minimum(td / 0.0015, 1.0)
        duck_env[idx0:idx0 + d_len] = np.minimum(duck_env[idx0:idx0 + d_len], d_curve)

    return bf * 0.68, duck_env


# =============================================================================
# 6. LAYER 4: HEAVY NIGHT RAIN, WET TIRE SPRAY HISS & GANTRY/TRAFFIC WHOOSHES
# =============================================================================
def build_atmosphere_layer() -> np.ndarray:
    """
    Hyper-real wet Jakarta elevated tollway night soundscape:
      - Heavy stereo tropical night rain curtain (filtered pink noise + raindrop patter)
      - Wet highway tire water-spray rush (bandpass 800..4500 Hz) + 30m viaduct expansion joints
      - Subtle rhythmic stereo Doppler overhead gantry whooshes every 2.3077s (120m / 52 m/s)
      - Opposing carriageway (LEFT) & overtaken highway traffic (RIGHT) Doppler whooshes
      - Subtly ducked during music climaxes so mix stays razor clean!
    """
    rng = np.random.default_rng(900186)

    # A. Heavy Night Rain Curtain
    pink_l = generate_pink_noise(N, rng)
    pink_r = generate_pink_noise(N, rng)
    rain_bed = np.column_stack([
        sos_bandpass(pink_l, 280.0, 9400.0, order=2),
        sos_bandpass(pink_r, 280.0, 9400.0, order=2),
    ])
    rain_bed = biquad_peak(rain_bed, 900.0, q=0.9, gain_db=-4.5)
    squall = 0.88 + 0.12 * np.sin(2.0 * np.pi * 0.19 * T + 0.6)
    rain_bed *= (squall * 0.115)[:, None]

    # Deterministic stereo raindrop micro-impacts on roof/windshield
    drops = np.zeros((N, 2), dtype=np.float64)
    n_drops = 720
    drop_pos = rng.integers(0, N - 400, size=n_drops)
    drop_amps = rng.uniform(0.018, 0.062, size=n_drops)
    drop_pans = rng.uniform(-0.92, 0.92, size=n_drops)
    d_len = int(0.007 * SR)
    td = np.arange(d_len, dtype=np.float64) / SR
    for pos, amp, pan in zip(drop_pos, drop_amps, drop_pans):
        freq_d = rng.uniform(2500.0, 7200.0)
        tick = np.sin(2.0 * np.pi * freq_d * td) * np.exp(-td / 0.0014) * amp
        gl, gr = pan_gains(pan)
        drops[pos:pos + d_len, 0] += tick * gl
        drops[pos:pos + d_len, 1] += tick * gr

    # B. Wet Highway Tire Water-Spray Hiss (Bandpass 800..4500 Hz) + 30m Viaduct Joints
    spray_l = sos_bandpass(rng.standard_normal(N), 800.0, 4500.0, order=3)
    spray_r = sos_bandpass(rng.standard_normal(N), 800.0, 4500.0, order=3)
    close_rig = smoothstep(4.95, 5.25, T) * (1.0 - smoothstep(7.20, 7.55, T))
    spray_mod = 0.88 + 0.12 * np.sin(2.0 * np.pi * (T / JOINT_PERIOD))
    tire_spray = np.column_stack([spray_l, spray_r]) * ((0.082 + 0.036 * close_rig) * spray_mod)[:, None]

    # Subtle elevated viaduct expansion-joint double-axle wet thuds every 30m (0.5769s)
    joints = np.zeros((N, 2), dtype=np.float64)
    j_len = int(0.055 * SR)
    tj = np.arange(j_len, dtype=np.float64) / SR
    wheelbase_delay = int(round((2.575 / SPEED) * SR))
    j_thud = np.sin(2.0 * np.pi * (108.0 * np.exp(-tj / 0.015)) * tj) * np.exp(-tj / 0.012) * 0.105
    t_j = 0.28
    while t_j < DURATION - 0.12:
        i0 = int(round(t_j * SR))
        for axle_off, ax_g in [(0, 1.0), (wheelbase_delay, 0.78)]:
            ia = i0 + axle_off
            if ia + j_len < N:
                joints[ia:ia + j_len, 0] += j_thud * ax_g
                joints[ia:ia + j_len, 1] += j_thud * ax_g
        t_j += JOINT_PERIOD

    # C. Rhythmic Overhead Toll Gantry Whooshes every 2.3077s (120m / 52 m/s)
    whooshes = np.zeros((N, 2), dtype=np.float64)
    w_noise_l = rng.standard_normal(N)
    w_noise_r = rng.standard_normal(N)
    w_mid_hi = np.column_stack([sos_bandpass(w_noise_l, 420.0, 1650.0, order=2),
                                sos_bandpass(w_noise_r, 420.0, 1650.0, order=2)])
    w_mid_lo = np.column_stack([sos_bandpass(w_noise_l, 120.0, 480.0, order=2),
                                sos_bandpass(w_noise_r, 120.0, 480.0, order=2)])

    for tg in [1.15 + k * GANTRY_PERIOD for k in range(7)]:
        if tg >= DURATION - 0.15:
            continue
        env_g = np.exp(-0.5 * ((T - tg) / 0.115) ** 2)
        bright = (1.0 - smoothstep(tg - 0.12, tg + 0.12, T))[:, None]
        g_sig = (w_mid_hi * bright * 0.58 + w_mid_lo * (1.0 - 0.45 * bright) * 0.98) * (env_g * 0.165)[:, None]
        whooshes += g_sig

    # Opposing highway traffic on LEFT (-X, pan = -0.78)
    for tc in [1.88, 4.62, 6.95, 9.15, 11.72, 13.68]:
        env_c = np.exp(-0.5 * ((T - tc) / 0.075) ** 2)
        bright = (1.0 - smoothstep(tc - 0.08, tc + 0.08, T))[:, None]
        gl, gr = pan_gains(-0.78)
        c_sig = (w_mid_hi * bright * 0.65 + w_mid_lo * (1.0 - 0.4 * bright) * 0.92) * (env_c * 0.155)[:, None]
        whooshes[:, 0] += c_sig[:, 0] * gl * 1.414
        whooshes[:, 1] += c_sig[:, 1] * gr * 1.414

    # Overtaken slower highway traffic on RIGHT (+X, pan = +0.72) during Shot 7 weave
    for to in [9.82, 10.68]:
        env_o = np.exp(-0.5 * ((T - to) / 0.135) ** 2)
        bright = (1.0 - smoothstep(to - 0.14, to + 0.14, T))[:, None]
        gl, gr = pan_gains(0.72)
        o_sig = (w_mid_hi * bright * 0.55 + w_mid_lo * (1.0 - 0.4 * bright) * 0.95) * (env_o * 0.175)[:, None]
        whooshes[:, 0] += o_sig[:, 0] * gl * 1.414
        whooshes[:, 1] += o_sig[:, 1] * gr * 1.414

    # Subtle intro rain highlight + climax ducking (-3.5 dB during lift & climax)
    intro_rain = 1.0 + 0.28 * (1.0 - smoothstep(0.80, 2.20, T))
    climax_duck = 1.0 - 0.24 * smoothstep(7.20, 7.80, T) - 0.14 * smoothstep(12.60, 13.20, T)
    atmos = (rain_bed + drops + tire_spray) * (intro_rain * climax_duck * 1.22)[:, None] + joints + whooshes
    return atmos


# =============================================================================
# 7. MASTER BUS MIXING, FADES, DC REMOVAL & -1.0 dBFS NORMALIZATION
# =============================================================================
def master_mix(
    music: np.ndarray,
    engine: np.ndarray,
    backfire: np.ndarray,
    bf_duck: np.ndarray,
    atmos: np.ndarray,
) -> np.ndarray:
    mix = (
        music * (1.0 - (1.0 - bf_duck) * 0.72)[:, None]
        + engine * (1.0 - (1.0 - bf_duck) * 0.45)[:, None]
        + atmos * bf_duck[:, None]
        + backfire
    )

    # Smooth 0.25s intro fade-in and 0.55s outro fade-out (16.25 -> 16.80s)
    fade_in = np.ones(N, dtype=np.float64)
    n_in = int(round(0.25 * SR))
    fade_in[:n_in] = 0.5 * (1.0 - np.cos(np.pi * np.arange(n_in) / n_in))

    fade_out = np.ones(N, dtype=np.float64)
    n_out = int(round(0.55 * SR))
    fade_out[N - n_out:] = 0.5 * (1.0 + np.cos(np.pi * np.arange(n_out) / max(n_out - 1, 1)))
    fade_out[-1] = 0.0

    mix *= (fade_in * fade_out)[:, None]

    # Remove sub-audible rumble & DC cleanly (< 22 Hz)
    mix = sos_highpass(mix, 22.0, order=2)
    mix -= np.mean(mix, axis=0, keepdims=True)
    mix[:32] *= np.linspace(0.0, 1.0, 32)[:, None]
    mix[-128:] *= np.linspace(1.0, 0.0, 128)[:, None]

    # Gentle transparent bus glue compression (1.7:1 above RMS 0.36)
    env_sq = signal.sosfilt(
        signal.butter(1, 14.0, btype="low", fs=SR, output="sos"),
        np.mean(mix ** 2, axis=1)
    )
    rms_env = np.sqrt(np.maximum(env_sq, 1e-12))
    thresh = 0.36
    over = np.maximum(rms_env / thresh, 1.0)
    mix *= (over ** (1.0 / 1.7 - 1.0))[:, None]

    # Transparent soft-knee mastering limiter (cinema trailer loudness ~-11.5..-12 dBFS RMS, zero clip!)
    peak_pre = float(np.max(np.abs(mix)))
    if peak_pre > 1e-9:
        mix = mix / peak_pre
    mix = np.tanh(mix * 1.72) / np.tanh(1.72)

    # Exact zero DC offset + exact zero tail
    mix -= np.mean(mix, axis=0, keepdims=True)
    mix[-64:] *= np.linspace(1.0, 0.0, 64)[:, None]

    # EXACT peak normalization to -1.0 dBFS (~0.891250938)
    target_peak = 10.0 ** (-1.0 / 20.0)
    peak_now = float(np.max(np.abs(mix)))
    mix *= (target_peak / max(peak_now, 1e-12))
    return mix


def write_wav_pcm16(path: str, stereo_float: np.ndarray) -> dict:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = np.clip(np.round(stereo_float * 32767.0), -32767, 32767).astype(np.int16)

    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    pcm_f = pcm.astype(np.float64) / 32767.0
    peak = float(np.max(np.abs(pcm_f)))
    peak_dbfs = 20.0 * math.log10(max(peak, 1e-12))
    rms = float(np.sqrt(np.mean(pcm_f ** 2)))
    rms_dbfs = 20.0 * math.log10(max(rms, 1e-12))
    dc_l = float(np.mean(pcm_f[:, 0]))
    dc_r = float(np.mean(pcm_f[:, 1]))
    clipped = int(np.sum(np.abs(pcm) >= 32767))

    return {
        "samples": len(pcm),
        "duration_s": len(pcm) / SR,
        "sample_rate": SR,
        "channels": 2,
        "peak_linear": peak,
        "peak_dbfs": peak_dbfs,
        "rms_dbfs": rms_dbfs,
        "dc_l": dc_l,
        "dc_r": dc_r,
        "clipped_samples": clipped,
        "file_bytes": os.path.getsize(path),
    }


def main() -> None:
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")
    print("[make_audio] Building L2-normalized lush dark-hall stereo IR...")
    hall_ir = make_dark_hall_ir(dur=2.15)

    print("[make_audio] Layer 1: Synthesizing 135 BPM F-minor synthwave/trance arp, Reese bass, pad & drums...")
    music, sub_buses = build_music_layer(hall_ir)

    print("[make_audio] Layer 2: Synthesizing two-bank UEL GR86 boxer + titanium exhaust + 14.55s Doppler flyby...")
    engine = build_engine_layer()

    print("[make_audio] Layer 3: Synthesizing 6 synced exhaust backfire crackles & flame pops...")
    backfire, bf_duck = build_backfire_layer()

    print("[make_audio] Layer 4: Synthesizing heavy night rain, wet tire spray & overhead gantry/traffic whooshes...")
    atmos = build_atmosphere_layer()

    print("[make_audio] Pre-master stem balance:")
    for k, v in sub_buses.items():
        print(layer_stats(k, v))
    print(layer_stats("engine+flyby", engine))
    print(layer_stats("backfires", backfire))
    print(layer_stats("rain+atmos", atmos))

    print("[make_audio] Mastering stereo mix -> -1.0 dBFS, zero DC, smooth intro/outro fades...")
    master = master_mix(music, engine, backfire, bf_duck, atmos)
    stats = write_wav_pcm16(out_path, master)

    print(f"[make_audio] DONE -> {out_path}")
    print(f"  Samples     : {stats['samples']} (expected {N})")
    print(f"  Duration    : {stats['duration_s']:.6f} s")
    print(f"  Format      : {stats['sample_rate']} Hz, {stats['channels']} ch, 16-bit PCM ({stats['file_bytes']:,} bytes)")
    print(f"  Peak        : {stats['peak_linear']:.6f} ({stats['peak_dbfs']:.3f} dBFS)")
    print(f"  Integrated  : {stats['rms_dbfs']:.2f} dBFS RMS")
    print(f"  DC Offset   : L={stats['dc_l']:+.6f}, R={stats['dc_r']:+.6f}")
    print(f"  Clipped     : {stats['clipped_samples']} samples")

    print("  Sync Check  : Local peak dBFS around key cues:")
    for ev in FLAME_EVENTS:
        i0 = int(round(ev["t0"] * SR))
        i1 = min(N, int(round((ev["t0"] + 0.08) * SR)))
        lp = 20.0 * math.log10(max(float(np.max(np.abs(master[i0:i1]))), 1e-12))
        print(f"    FLAME t={ev['t0']:5.2f}s (int={ev['intensity']:.2f}) -> peak {lp:6.2f} dBFS")
    i_fly0, i_fly1 = int(14.40 * SR), int(14.70 * SR)
    fly_p = 20.0 * math.log10(max(float(np.max(np.abs(master[i_fly0:i_fly1]))), 1e-12))
    print(f"    FLYBY t=14.55s                -> peak {fly_p:6.2f} dBFS")


if __name__ == "__main__":
    main()
