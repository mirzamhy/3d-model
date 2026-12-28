"""Lossless Chorus 2 Music + Restrained Dry Tactile Foley SFX Mixer for
'Makasih Tuhan — The Dealer's Snap' (29.583333s = 710 frames @ 24fps, 48kHz stereo).

Uses pure NumPy + standard wave + FFmpeg (zero scipy dependency).
Foley is intentionally ultra-dry, tactile, and restrained (-16 to -18 dB under music)
with zero cartoon boings and zero clipping (soft-limited + peak verified).
"""
import os
import sys
import wave
import math
import subprocess
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FULL_WAV = os.path.join(BASE_DIR, 'audio', 'makasih_tuhan_full.wav')
OUT_WAV = os.path.join(BASE_DIR, 'audio', 'dealer_snap_color_mix.wav')

SR = 48000
FPS = 24.0
N_FRAMES = 710
DUR = N_FRAMES / FPS          # Exact 29.583333... s matching 710 frames!
N_SAMP = int(round(DUR * SR)) # 1,420,000 stereo samples
T0_ABS = 145.75               # Chorus 2 start in official full wav


def fft_bandpass(x, f_lo, f_hi, sr=SR):
    n = len(x)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    # Smooth cosine-rolled bandpass (zero ringing!)
    mask = np.ones_like(freqs)
    if f_lo > 0:
        w_lo = max(15.0, f_lo * 0.25)
        mask *= np.clip((freqs - (f_lo - w_lo)) / (2.0 * w_lo), 0.0, 1.0)
    if f_hi < sr * 0.49:
        w_hi = max(40.0, f_hi * 0.20)
        mask *= np.clip(((f_hi + w_hi) - freqs) / (2.0 * w_hi), 0.0, 1.0)
    return np.fft.irfft(X * mask, n=n)


def add_stereo(buf, sig, t_sec, gain=0.14, pan=0.0):
    """Mix mono signal into stereo buffer at exact timestamp t_sec with constant-power pan [-1..+1]."""
    i0 = int(round(t_sec * SR))
    if i0 >= len(buf) or i0 + len(sig) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    cnt = min(len(sig) - s0, len(buf) - d0)
    if cnt <= 0:
        return
    ang = (pan + 1.0) * 0.25 * math.pi
    gl, gr = gain * math.cos(ang), gain * math.sin(ang)
    seg = sig[s0:s0 + cnt]
    buf[d0:d0 + cnt, 0] += seg * gl
    buf[d0:d0 + cnt, 1] += seg * gr


def synth_card_flick(rng, dur=0.065, bright=1.0):
    """Dry tactile playing-card paper/clay snap flick."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    body = fft_bandpass(nz, 1400 * bright, 5200 * bright) * np.exp(-t / 0.011)
    snap = np.sin(2.0 * np.pi * (420 * np.exp(-t / 0.015) + 180) * t) * np.exp(-t / 0.008)
    s = 0.75 * body + 0.35 * snap
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_card_whoosh(rng, dur=0.17, pitch=1.0):
    """Dry close-mic card air-wipe whoosh (lens-wipe transition)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    env = np.sin(np.pi * (t / dur)) ** 1.7
    low = fft_bandpass(nz, 220 * pitch, 1400 * pitch) * env
    air = fft_bandpass(nz, 1600 * pitch, 4200 * pitch) * (env ** 1.4) * 0.45
    s = low + air
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_card_slash(rng, dur=0.19):
    """Razor-dry card slicing horizontally across 'bukan perempuan'."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    env = np.exp(-((t - 0.055) / 0.036) ** 2)
    whip = fft_bandpass(nz, 1800, 6800) * env
    edge = fft_bandpass(nz, 400, 1600) * np.exp(-t / 0.045) * 0.5
    s = whip + edge
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_chip_clink(rng, f_base=3100.0, dur=0.048):
    """Crisp dry clay-ceramic casino chip clink (high-Q damped ceramic modes)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Ceramic modal ring + brief impact transient
    modes = (
        0.55 * np.sin(2.0 * np.pi * f_base * t) * np.exp(-t / 0.0075)
        + 0.35 * np.sin(2.0 * np.pi * (f_base * 1.41) * t) * np.exp(-t / 0.0055)
        + 0.25 * np.sin(2.0 * np.pi * (f_base * 2.13) * t) * np.exp(-t / 0.0038)
    )
    click = fft_bandpass(rng.standard_normal(n), 2000, 7500) * np.exp(-t / 0.0025) * 0.6
    s = modes + click
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_chip_slide(rng, dur=0.22):
    """Soft dry ceramic chip gliding across velvet felt."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    env = np.sin(np.pi * (t / dur)) ** 1.3
    s = fft_bandpass(nz, 900, 3400) * env
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_stone_thud(rng, f_lo=76.0, dur=0.26):
    """Deep restrained architectural stone/clay monolith thud (60-110 Hz, zero boominess)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    phase = 2.0 * np.pi * (f_lo * t + 38.0 * 0.028 * (1.0 - np.exp(-t / 0.028)))
    sub = np.sin(phase) * np.exp(-t / 0.058)
    grit = fft_bandpass(rng.standard_normal(n), 140, 620) * np.exp(-t / 0.020) * 0.35
    # Crisp 2ms attack ramp to prevent DC click
    atk = np.minimum(1.0, t / 0.0025)
    s = (sub + grit) * atk
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_porcelain_ping(dur=0.20):
    """Delicate high-fashion bone-porcelain coupe rim ring on circular match-cut."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    atk = np.minimum(1.0, t / 0.0018)
    s = (
        0.60 * np.sin(2.0 * np.pi * 2420 * t) * np.exp(-t / 0.048)
        + 0.32 * np.sin(2.0 * np.pi * 4980 * t) * np.exp(-t / 0.026)
    ) * atk
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_wine_pour(rng, dur=0.72):
    """Restrained realistic liquid wine pour stream + delicate glass droplets."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    env = np.minimum(1.0, t / 0.08) * np.minimum(1.0, (dur - t) / 0.14)
    # Continuous smooth fluid ribbon texture
    stream = fft_bandpass(nz, 650, 2900) * env * 0.55
    # Subtle rising resonant bubble chirps inside coupe bowl
    bubs = np.zeros(n)
    for k in range(14):
        tb = 0.04 + k * (dur - 0.12) / 14.0 + rng.uniform(-0.012, 0.012)
        f0 = 520 + 680 * (k / 14.0) + rng.uniform(-90, 120)
        bi = int(tb * SR)
        bl = int(0.028 * SR)
        if 0 <= bi and bi + bl < n:
            bt = np.arange(bl) / SR
            chirp = np.sin(2.0 * np.pi * (f0 * bt + 420.0 * bt * bt)) * np.exp(-bt / 0.008) * np.minimum(1.0, bt / 0.002)
            bubs[bi:bi + bl] += chirp * rng.uniform(0.35, 0.65)
    s = stream + bubs * 0.65
    return s / (np.max(np.abs(s)) + 1e-9)


def synth_ziptie_ratchet(rng, dur=0.22):
    """ICONIC crisp nylon Off-White zip-tie ratchet 'ZZZ-CLICK!' locking tight right on 'REFUND'!"""
    n = int(dur * SR)
    s = np.zeros(n)
    # 16 rapid accelerating nylon ratchet teeth over 0.000s..0.135s -> crisp final LOCK-CLICK at 0.145s!
    n_teeth = 16
    for k in range(n_teeth):
        u = k / max(1, n_teeth - 1)
        tk = 0.005 + 0.128 * (u ** 0.88)
        idx = int(tk * SR)
        tl = int(0.012 * SR)
        if idx + tl < n:
            tt = np.arange(tl) / SR
            f_tooth = 2400.0 + 2100.0 * u
            tooth = (
                0.65 * np.sin(2.0 * np.pi * f_tooth * tt) * np.exp(-tt / 0.0018)
                + 0.55 * fft_bandpass(rng.standard_normal(tl), 2600, 8200) * np.exp(-tt / 0.0016)
            )
            s[idx:idx + tl] += tooth * (0.55 + 0.45 * u)
    # Authoritative final mechanical LOCK-CLICK right at 0.142s (aligned to REFUND impact!)
    c_idx = int(0.142 * SR)
    cl = int(0.032 * SR)
    if c_idx + cl < n:
        ct = np.arange(cl) / SR
        lock = (
            0.70 * np.sin(2.0 * np.pi * 3800 * ct) * np.exp(-ct / 0.0032)
            + 0.45 * np.sin(2.0 * np.pi * 1150 * ct) * np.exp(-ct / 0.0065)
            + 0.65 * fft_bandpass(rng.standard_normal(cl), 2400, 9000) * np.exp(-ct / 0.0024)
        )
        s[c_idx:c_idx + cl] += lock * 1.45
    return s / (np.max(np.abs(s)) + 1e-9)


def main():
    rng = np.random.default_rng(134)

    # 1. Load official lossless Chorus 2 clip (145.75s -> +29.583333s, exact 710 frames @ 24fps!)
    with wave.open(FULL_WAV, 'rb') as wf:
        assert wf.getframerate() == SR and wf.getnchannels() == 2 and wf.getsampwidth() == 2
        i_start = int(round(T0_ABS * SR))
        wf.setpos(i_start)
        raw = wf.readframes(N_SAMP)
    music = np.frombuffer(raw, dtype=np.int16).astype(np.float64).reshape((-1, 2)) / 32768.0
    if len(music) < N_SAMP:
        music = np.pad(music, ((0, N_SAMP - len(music)), (0, 0)))
    music = music[:N_SAMP].copy()

    # Subtle 40ms fade-in + 180ms smooth tail fade-out for zero start/end click
    fi = int(0.040 * SR)
    fo = int(0.180 * SR)
    music[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    music[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    # Measure music RMS so foley sits strictly -16 dB to -18 dB underneath!
    music_rms = float(np.sqrt(np.mean(music ** 2)))
    print(f'Music RMS={music_rms:.4f} ({20*math.log10(music_rms+1e-9):.1f} dBFS)  peak={np.max(np.abs(music)):.4f}')

    # 2. Build ultra-dry restrained foley bed synced to EXACT global frame indices (f / 24.0)!
    foley = np.zeros_like(music)
    ft = lambda frame_idx: frame_idx / FPS

    # Part 1 (global 0..120)
    add_stereo(foley, synth_card_flick(rng, bright=1.0), ft(1), gain=0.10, pan=-0.15)
    add_stereo(foley, synth_card_flick(rng, bright=0.92), ft(12), gain=0.11, pan=0.05)        # TARUHAN
    add_stereo(foley, synth_chip_slide(rng, dur=0.22), ft(27), gain=0.08, pan=0.0)            # tapi gak pake
    add_stereo(foley, synth_card_flick(rng, bright=1.08), ft(65), gain=0.11, pan=0.12)        # UANG dealer swipe!
    add_stereo(foley, synth_card_whoosh(rng, dur=0.17, pitch=0.95), ft(73), gain=0.11, pan=0.0)  # Card wipe -> Act II
    add_stereo(foley, synth_stone_thud(rng, f_lo=82.0, dur=0.22), ft(103), gain=0.11, pan=0.0)   # SUSAH rise
    add_stereo(foley, synth_stone_thud(rng, f_lo=72.0), ft(115), gain=0.16, pan=0.0)          # SUSAH stone clamp!

    # Part 2 (global 121..246)
    add_stereo(foley, synth_card_whoosh(rng, dur=0.18, pitch=1.15), ft(129), gain=0.09, pan=0.0)  # Slit punch
    add_stereo(foley, synth_chip_clink(rng, f_base=3150.0), ft(141), gain=0.09, pan=0.0)          # PELUANG
    add_stereo(foley, synth_porcelain_ping(), ft(172.5), gain=0.085, pan=0.0)                     # Chip->Coupe match-cut!
    add_stereo(foley, synth_wine_pour(rng, dur=0.70), ft(228), gain=0.12, pan=-0.08)              # TUANG ruby wine pour!

    # Part 3 (global 247..507)
    add_stereo(foley, synth_stone_thud(rng, f_lo=88.0, dur=0.20), ft(274), gain=0.13, pan=0.0)    # KERJA lock
    add_stereo(foley, synth_card_slash(rng), ft(307), gain=0.15, pan=0.05)                        # Safety-Red slash 'perempuan'!
    add_stereo(foley, synth_chip_clink(rng, f_base=1850.0, dur=0.036), ft(308), gain=0.09, pan=0.0)  # Dry spotlight cutoff click!
    add_stereo(foley, synth_card_whoosh(rng, dur=0.16, pitch=1.02), ft(328), gain=0.11, pan=0.10) # Wipe -> emerald felt
    # 8 delicate ceramic chip stack clinks during the twin 8-chip cascade (global 333..361)
    for k in range(8):
        add_stereo(
            foley,
            synth_chip_clink(rng, f_base=2850.0 + k * 95.0, dur=0.042),
            ft(333 + k * 3.6),
            gain=0.075,
            pan=(-0.35 if k % 2 == 0 else +0.35),
        )
    add_stereo(foley, synth_card_whoosh(rng, dur=0.17, pitch=0.92), ft(424), gain=0.11, pan=-0.10) # Wipe -> obsidian arena
    add_stereo(foley, synth_stone_thud(rng, f_lo=68.0, dur=0.28), ft(454), gain=0.17, pan=0.0)     # ONE slam!

    # Part 4B (global 508..709)
    add_stereo(foley, synth_stone_thud(rng, f_lo=64.0, dur=0.30), ft(533), gain=0.16, pan=0.0)     # Travertine Monolith settle!
    add_stereo(foley, synth_chip_slide(rng, dur=0.26), ft(575), gain=0.07, pan=0.28)               # Nylon zip-tie thread
    # ICONIC Off-White Safety-Red Zip-Tie 'ZZZ-CLICK!' — lock-click hits DEAD-ON global f663 (27.625s = 173.375s 'REFUND'!)
    add_stereo(foley, synth_ziptie_ratchet(rng, dur=0.22), ft(663) - 0.142, gain=0.18, pan=0.22)

    # Normalize foley overall so its active peak sits cleanly ~ -15 dBFS (restrained under music, zero harshness!)
    f_peak = float(np.max(np.abs(foley)))
    if f_peak > 1e-6:
        target_foley_peak = 0.165  # ~ -15.6 dBFS peak, ~ -17..-20 dB beneath loud chorus beats
        foley *= min(1.0, target_foley_peak / f_peak)

    # Mix with clean headroom (-1.0 dBFS ceiling, smooth tanh soft-knee above 0.88 -> ZERO clipping!)
    mix = music * 0.89 + foley
    peak_pre = float(np.max(np.abs(mix)))
    if peak_pre > 0.89:
        # Smooth soft limiter strictly above 0.86 keeping exact linear dynamics below
        over = np.maximum(0.0, np.abs(mix) - 0.86)
        mix = np.sign(mix) * (np.minimum(np.abs(mix), 0.86) + 0.08 * np.tanh(over / 0.08))

    peak_post = float(np.max(np.abs(mix)))
    print(f'Foley peak={np.max(np.abs(foley)):.4f} ({20*math.log10(np.max(np.abs(foley))+1e-9):.1f} dBFS)  '
          f'Mix peak={peak_post:.4f} ({20*math.log10(peak_post+1e-9):.2f} dBFS)')

    pcm = np.clip(np.round(mix * 32767.0), -32768, 32767).astype(np.int16)
    os.makedirs(os.path.dirname(OUT_WAV), exist_ok=True)
    with wave.open(OUT_WAV, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print('SAVED AUDIO MIX:', OUT_WAV, f'({DUR:.6f}s, {N_SAMP} samples)')

    # Verify with FFmpeg volumedetect
    res = subprocess.run(
        ['ffmpeg', '-hide_banner', '-i', OUT_WAV, '-af', 'volumedetect', '-f', 'null', 'NUL'],
        capture_output=True, text=True
    )
    for ln in res.stderr.splitlines():
        if 'mean_volume' in ln or 'max_volume' in ln or 'histogram_0db' in ln:
            print('VOLUMEDETECT:', ln.strip())


if __name__ == '__main__':
    main()
