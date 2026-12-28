r"""
UNAIR Kampus C — Epic Cinematic Drone Audio Composer & FFmpeg Mastering Pipeline
Generates:
  1. Bespoke 48kHz Stereo Cinematic Orchestral + Drone Ambience Soundtrack (synced to shot dissolves)
  2. Minimalist Cinema Typography Overlays (PIL RGBA PNGs, 1920x1080)
  3. Final Full HD 1920x1080 (2.35:1 Cinemascope) H.264 + AAC MP4 master with smooth 0.50s cross-dissolves

Usage:
  python master_drone_video.py
"""
import math
import os
import subprocess
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt
from PIL import Image, ImageDraw, ImageFont, ImageFilter

VIDEO_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(VIDEO_DIR, "frames")
OVERLAY_DIR = os.path.join(VIDEO_DIR, "overlays")
AUDIO_WAV = os.path.join(VIDEO_DIR, "soundtrack_unair_drone.wav")
OUT_MP4 = os.path.join(VIDEO_DIR, "UNAIR_Kampus_C_Epic_Drone_Cinema.mp4")

FPS = 24
XFD = 0.50  # 0.50s smooth cinema cross-dissolve between shots

SHOT_SPECS = [
    (1, 120),  # 5.00s -> [0.00, 5.00]
    (2, 108),  # 4.50s -> [4.50, 9.00]
    (3, 120),  # 5.00s -> [8.50, 13.50]
    (4, 108),  # 4.50s -> [13.00, 17.50]
    (5, 108),  # 4.50s -> [17.00, 21.50]
    (6, 120),  # 5.00s -> [21.00, 26.00]
]
TOTAL_DUR = sum(f / FPS for _, f in SHOT_SPECS) - XFD * (len(SHOT_SPECS) - 1)  # 26.00s exact!
DISSOLVE_TIMES = [4.75, 8.75, 13.25, 17.25, 21.25]


# ============================================================================
# 1. CINEMATIC ORCHESTRAL + AMBIENT DRONE SOUNDTRACK SYNTHESIS (48 kHz Stereo)
# ============================================================================

def _midi_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _rich_string_voice(t, freq, detune_cents=7.0, phase0=0.0):
    """Warm orchestral string ensemble voice using 4 detuned band-limited harmonics."""
    out = np.zeros_like(t)
    for dc, ph in [(-detune_cents, phase0), (-detune_cents * 0.35, phase0 + 1.3), (detune_cents * 0.35, phase0 + 2.7), (detune_cents, phase0 + 4.1)]:
        f = freq * (2.0 ** (dc / 1200.0))
        # Soft vibrato (4.8 Hz, +-6 cents)
        vib = 0.0032 * np.sin(2.0 * np.pi * 4.8 * t + ph)
        w = 2.0 * np.pi * f * t + vib + ph
        # Saw-like warm harmonic series (1..6 with gentle rolloff)
        out += (
            1.00 * np.sin(w)
            + 0.52 * np.sin(2.0 * w)
            + 0.28 * np.sin(3.0 * w)
            + 0.14 * np.sin(4.0 * w)
            + 0.07 * np.sin(5.0 * w)
            + 0.03 * np.sin(6.0 * w)
        )
    return out * 0.14


def _stereo_hall_reverb(sig_l, sig_r, sr):
    """Lush concert-hall stereo algorithmic reverb via multi-tap prime comb delays + smooth lowpass."""
    taps_l = [(int(0.031 * sr), 0.38), (int(0.059 * sr), 0.31), (int(0.097 * sr), 0.24),
              (int(0.151 * sr), 0.18), (int(0.227 * sr), 0.13), (int(0.331 * sr), 0.09)]
    taps_r = [(int(0.037 * sr), 0.38), (int(0.067 * sr), 0.31), (int(0.109 * sr), 0.24),
              (int(0.163 * sr), 0.18), (int(0.241 * sr), 0.13), (int(0.353 * sr), 0.09)]
    wet_l = np.zeros_like(sig_l)
    wet_r = np.zeros_like(sig_r)
    for d, g in taps_l:
        wet_l[d:] += sig_l[:-d] * g + sig_r[:-d] * (g * 0.25)
    for d, g in taps_r:
        wet_r[d:] += sig_r[:-d] * g + sig_l[:-d] * (g * 0.25)
    # Second reflection pass for rich cinematic tail
    for d, g in [(int(0.419 * sr), 0.28), (int(0.613 * sr), 0.18), (int(0.857 * sr), 0.11)]:
        wet_l[d:] += wet_r[:-d] * g
        wet_r[d:] += wet_l[:-d] * g
    sos_lp = butter(2, 3400.0, btype="low", fs=sr, output="sos")
    wet_l = sosfilt(sos_lp, wet_l)
    wet_r = sosfilt(sos_lp, wet_r)
    return sig_l * 0.68 + wet_l * 0.48, sig_r * 0.68 + wet_r * 0.48


def synthesize_cinema_soundtrack(wav_path):
    sr = 48000
    n = int(round(TOTAL_DUR * sr))
    t = np.linspace(0.0, TOTAL_DUR, n, endpoint=False)
    rng = np.random.default_rng(20261228)

    # Chord progression in D Major / B Minor synced to the 6 cinematic shots!
    # (start_s, end_s, bass_midi, chord_midis, swell_gain)
    chords = [
        (0.00,  4.75, 35, [47, 54, 59, 62, 66], 0.58),  # Shot 1: Bm9 (golden dawn mystery over Danau Cinta)
        (4.75,  8.75, 31, [43, 50, 54, 59, 62], 0.72),  # Shot 2: Gmaj9 (soaring Rektorat & Masjid)
        (8.75, 13.25, 38, [50, 57, 62, 64, 66], 0.80),  # Shot 3: Dadd9 (gliding Malioboro boulevard)
        (13.25, 17.25, 33, [45, 52, 57, 61, 64], 0.90), # Shot 4: A6/9 (climbing Twin Towers NANI & NANO)
        (17.25, 21.25, 31, [43, 50, 55, 59, 66], 0.96), # Shot 5: Gmaj7#11 (sweeping epic ACC crown)
        (21.25, 26.00, 38, [50, 57, 62, 66, 69], 1.00), # Shot 6: Dmaj9 triumphant golden finale!
    ]

    pad_l = np.zeros(n)
    pad_r = np.zeros(n)
    bass_m = np.zeros(n)

    for idx, (t0, t1, b_m, notes, gain) in enumerate(chords):
        # Soft crossfaded chord window (0.9s overlap fade for seamless orchestral legato!)
        pad = 0.85
        i0 = max(0, int((t0 - pad) * sr))
        i1 = min(n, int((t1 + pad) * sr))
        ts = t[i0:i1]
        env = np.ones_like(ts)
        # Smooth raised-cosine fade in & out
        fi_mask = ts < (t0 + pad)
        if np.any(fi_mask):
            u = np.clip((ts[fi_mask] - (t0 - pad)) / (2.0 * pad), 0.0, 1.0)
            env[fi_mask] *= 0.5 - 0.5 * np.cos(np.pi * u)
        fo_mask = ts > (t1 - pad)
        if np.any(fo_mask):
            u = np.clip(((t1 + pad) - ts[fo_mask]) / (2.0 * pad), 0.0, 1.0)
            env[fo_mask] *= 0.5 - 0.5 * np.cos(np.pi * u)

        # Warm sub-bass + cello pedal
        fb = _midi_hz(b_m)
        sub = 0.60 * np.sin(2.0 * np.pi * fb * ts) + 0.30 * np.sin(4.0 * np.pi * fb * ts) + 0.14 * np.sin(6.0 * np.pi * fb * ts)
        bass_m[i0:i1] += sub * env * gain * 0.42

        # Lush stereo string/brass ensemble voices panned gently across the stereo field
        for vi, nm in enumerate(notes):
            pan = (vi / max(1, len(notes) - 1)) * 0.72 + 0.14  # 0.14..0.86 stereo spread
            v_sig = _rich_string_voice(ts, _midi_hz(nm), detune_cents=7.5, phase0=idx * 1.1 + vi * 0.7) * env * gain
            pad_l[i0:i1] += v_sig * math.sqrt(1.0 - pan)
            pad_r[i0:i1] += v_sig * math.sqrt(pan)

    # Dynamic warm filter sweep (mysterious soft opening -> glorious bright climax on Shot 4-6!)
    sos_dark = butter(2, 720.0, btype="low", fs=sr, output="sos")
    sos_bright = butter(2, 2700.0, btype="low", fs=sr, output="sos")
    open_curve = np.clip((t - 2.0) / 18.0, 0.0, 1.0)
    open_curve = open_curve * open_curve * (3.0 - 2.0 * open_curve)
    # Gently soften final 3.5s outro
    outro_soft = np.clip((TOTAL_DUR - t) / 4.2, 0.25, 1.0)
    bright_mix = open_curve * outro_soft

    pl_d, pr_d = sosfilt(sos_dark, pad_l), sosfilt(sos_dark, pad_r)
    pl_b, pr_b = sosfilt(sos_bright, pad_l), sosfilt(sos_bright, pad_r)
    str_l = pl_d * (1.0 - bright_mix) + pl_b * bright_mix
    str_r = pr_d * (1.0 - bright_mix) + pr_b * bright_mix

    # Layer 3: Delicate Felt-Piano Heroic Motif (gentle soaring arpeggio floating over strings)
    piano_l = np.zeros(n)
    piano_r = np.zeros(n)
    motif = [
        (0.9, 66), (1.8, 69), (2.8, 74), (3.8, 73),
        (5.1, 71), (6.0, 74), (7.0, 78), (8.0, 74),
        (9.2, 76), (10.2, 74), (11.3, 69), (12.3, 74),
        (13.6, 73), (14.6, 76), (15.6, 81), (16.5, 78),
        (17.7, 79), (18.7, 78), (19.7, 74), (20.6, 76),
        (21.7, 74), (22.8, 78), (23.9, 81),
    ]
    for k, (tp, m_note) in enumerate(motif):
        i0 = int(tp * sr)
        dur = 2.8
        i1 = min(n, i0 + int(dur * sr))
        if i1 <= i0:
            continue
        tn = np.linspace(0.0, (i1 - i0) / sr, i1 - i0, endpoint=False)
        fp = _midi_hz(m_note)
        # Soft hammer attack (12ms) + warm felt exponential decay
        a_env = np.minimum(1.0, tn / 0.015) * np.exp(-tn * 1.45)
        tone = (
            1.00 * np.sin(2.0 * np.pi * fp * tn)
            + 0.26 * np.sin(4.0 * np.pi * fp * tn) * np.exp(-tn * 2.4)
            + 0.08 * np.sin(6.0 * np.pi * fp * tn) * np.exp(-tn * 4.0)
        ) * a_env * 0.14
        pan = 0.35 if (k % 2 == 0) else 0.65
        piano_l[i0:i1] += tone * math.sqrt(1.0 - pan)
        piano_r[i0:i1] += tone * math.sqrt(pan)

    # Layer 4: Subtle High-Altitude Wind Ambience & Cinema Sub-Boom Transitions on Dissolves!
    white = rng.standard_normal(n)
    sos_wind = butter(2, [160.0, 560.0], btype="band", fs=sr, output="sos")
    wind_l = sosfilt(sos_wind, white) * 0.032 * (0.75 + 0.25 * np.sin(2.0 * np.pi * 0.12 * t))
    wind_r = sosfilt(sos_wind, rng.standard_normal(n)) * 0.032 * (0.75 + 0.25 * np.cos(2.0 * np.pi * 0.11 * t))

    fx_m = np.zeros(n)
    # Soft warm low-end cinematic booms on Opening Reveal (0.9s), Dissolves, and Grand Finale (21.25s)
    for bt, amp in [(0.9, 0.22), (4.75, 0.24), (8.75, 0.26), (13.25, 0.30), (17.25, 0.32), (21.25, 0.42)]:
        i0 = max(0, int((bt - 0.55) * sr))
        i1 = min(n, int((bt + 1.85) * sr))
        ts = t[i0:i1] - bt
        # Pre-swell whoosh + deep 52Hz->36Hz resonant sub boom
        pre = np.exp(-((ts + 0.12) / 0.26) ** 2) * 0.18
        post = np.where(ts >= 0.0, np.exp(-ts * 2.6), 0.0)
        f_inst = 54.0 * np.exp(-np.maximum(0.0, ts) * 0.65) + 32.0
        phase = 2.0 * np.pi * np.cumsum(f_inst) / sr
        fx_m[i0:i1] += (np.sin(phase) * post + np.sin(phase * 1.5) * pre) * amp

    # Combine & process through Stereo Concert Hall Reverb
    dry_l = str_l + piano_l + bass_m * 0.72 + fx_m * 0.65 + wind_l
    dry_r = str_r + piano_r + bass_m * 0.72 + fx_m * 0.65 + wind_r
    out_l, out_r = _stereo_hall_reverb(dry_l, dry_r, sr)

    # Gentle master fade-in (0.8s) & fade-out (2.0s) + analog soft-clip warmth
    fi_n = int(0.8 * sr)
    fo_n = int(2.0 * sr)
    out_l[:fi_n] *= np.linspace(0.0, 1.0, fi_n)
    out_r[:fi_n] *= np.linspace(0.0, 1.0, fi_n)
    out_l[-fo_n:] *= np.linspace(1.0, 0.0, fo_n)
    out_r[-fo_n:] *= np.linspace(1.0, 0.0, fo_n)

    stereo = np.stack([out_l, out_r], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    stereo = np.tanh((stereo / peak) * 1.15) * 0.88  # warm analog glue & -1.1 dBFS ceiling
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"[Audio] Synthesized {wav_path} ({TOTAL_DUR:.2f}s, 48kHz stereo)")


# ============================================================================
# 2. MINIMALIST CINEMA TITLE & LANDMARK CALLOUT OVERLAYS (1920x1080 RGBA)
# ============================================================================

def _load_font(name, size):
    for p in [os.path.join(r"C:\Windows\Fonts", name), r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_tracked_text(draw, cx, y, text, font, fill, tracking=6, anchor="center"):
    chars = list(text)
    widths = [draw.textbbox((0, 0), ch, font=font)[2] for ch in chars]
    total_w = sum(widths) + tracking * max(0, len(chars) - 1)
    x = cx - total_w * 0.5 if anchor == "center" else cx
    for ch, w in zip(chars, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking
    return total_w


def _soft_shadow_layer(w, h, draw_fn, blur=8, alpha=145):
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    draw_fn(ds, (0, 0, 0, alpha))
    return sh.filter(ImageFilter.GaussianBlur(blur))


def build_title_overlays():
    os.makedirs(OVERLAY_DIR, exist_ok=True)
    W, H = 1920, 1080
    f_hero = _load_font("bahnschrift.ttf", 62)
    f_sub = _load_font("segoeuil.ttf", 22)
    f_tag = _load_font("segoeuib.ttf", 18)
    f_call_title = _load_font("bahnschrift.ttf", 28)
    f_call_sub = _load_font("segoeui.ttf", 17)
    GOLD = (242, 201, 118, 255)
    WHITE = (252, 252, 250, 255)
    MUTED = (224, 228, 234, 230)

    paths = {}

    # A. Intro Title (positioned high in upper sky clear of Rektorat peak + feathered cinema scrim for 100% crisp readability!)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    scrim_in = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(scrim_in).ellipse((W // 2 - 580, 125, W // 2 + 580, 365), fill=(8, 12, 20, 118))
    img = Image.alpha_composite(img, scrim_in.filter(ImageFilter.GaussianBlur(48)))
    def _draw_intro(d, col_main, col_gold=None, col_sub=None):
        _draw_tracked_text(d, W // 2, 168, "KAMPUS C · MERR SURABAYA", f_tag, col_gold or col_main, tracking=9)
        _draw_tracked_text(d, W // 2, 204, "UNIVERSITAS AIRLANGGA", f_hero, col_main, tracking=14)
        d.rectangle((W // 2 - 145, 286, W // 2 + 145, 289), fill=col_gold or col_main)
        _draw_tracked_text(d, W // 2, 304, "AERIAL ARCHITECTURAL SHOWCASE", f_sub, col_sub or col_main, tracking=7)
    sh = _soft_shadow_layer(W, H, lambda d, c: _draw_intro(d, c), blur=10, alpha=215)
    img = Image.alpha_composite(img, sh)
    _draw_intro(ImageDraw.Draw(img), WHITE, GOLD, WHITE)
    p_intro = os.path.join(OVERLAY_DIR, "ov_intro.png")
    img.save(p_intro)
    paths["intro"] = p_intro

    # B. Lower-left minimalist landmark callouts (sitting cleanly in lower cinema band above bottom letterbox!)
    callouts = [
        ("shot2", "01", "REKTORAT & MASJID ULUL 'AZMI", "Danau Cinta Ceremonial Precinct"),
        ("shot3", "02", "BOULEVARD MALIOBORO", "Central Campus Spine · FKM & FST"),
        ("shot4", "03", "GEDUNG NANI & GKB NANO", "10-Story Twin Academic Towers"),
        ("shot5", "04", "AIRLANGGA CONVENTION CENTER", "Five-Sided Landmark Pavilion"),
    ]
    for key, num, title, sub in callouts:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        x0, y0 = 74, 836  # Sits neatly inside bottom-left of active 1920x816 cinema frame (y=132..948)!
        # Measure exact tracked title width & subtitle width so frosted backing plate ALWAYS fits with generous padding!
        tmp_d = ImageDraw.Draw(ov)
        tw_title = sum(tmp_d.textbbox((0, 0), ch, font=f_call_title)[2] for ch in title) + 3 * max(0, len(title) - 1)
        tw_sub = tmp_d.textbbox((0, 0), sub, font=f_call_sub)[2]
        plate_right = x0 + 54 + max(tw_title, tw_sub) + 28
        plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dp = ImageDraw.Draw(plate)
        dp.rounded_rectangle((x0 - 16, y0 - 10, plate_right, y0 + 74), radius=6, fill=(8, 12, 20, 148))
        plate = plate.filter(ImageFilter.GaussianBlur(3))
        ov = Image.alpha_composite(ov, plate)
        d = ImageDraw.Draw(ov)
        # Gold vertical cinema accent rule
        d.rectangle((x0, y0, x0 + 4, y0 + 62), fill=GOLD)
        d.text((x0 + 18, y0 + 2), num, font=f_tag, fill=GOLD)
        _draw_tracked_text(d, x0 + 54, y0 + 0, title, f_call_title, WHITE, tracking=3, anchor="left")
        d.text((x0 + 54, y0 + 38), sub, font=f_call_sub, fill=MUTED)
        p_c = os.path.join(OVERLAY_DIR, f"ov_{key}.png")
        ov.save(p_c)
        paths[key] = p_c

    # C. Outro Cinema Card (soft feathered dark vignette halo so white/gold motto pops cleanly over golden campus!)
    ov_o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    scrim_o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(scrim_o).ellipse((W // 2 - 640, 415, W // 2 + 640, 650), fill=(8, 12, 20, 140))
    ov_o = Image.alpha_composite(ov_o, scrim_o.filter(ImageFilter.GaussianBlur(52)))
    def _draw_outro(d, col_main, col_gold=None, col_sub=None):
        _draw_tracked_text(d, W // 2, 464, "EXCELLENCE WITH MORALITY", f_hero, col_main, tracking=11)
        d.rectangle((W // 2 - 135, 546, W // 2 + 135, 549), fill=col_gold or col_main)
        _draw_tracked_text(d, W // 2, 566, "UNIVERSITAS AIRLANGGA · KAMPUS C SURABAYA", f_sub, col_sub or col_main, tracking=7)
    sh_o = _soft_shadow_layer(W, H, lambda d, c: _draw_outro(d, c), blur=11, alpha=220)
    ov_o = Image.alpha_composite(ov_o, sh_o)
    _draw_outro(ImageDraw.Draw(ov_o), WHITE, GOLD, WHITE)
    p_outro = os.path.join(OVERLAY_DIR, "ov_outro.png")
    ov_o.save(p_outro)
    paths["outro"] = p_outro
    print(f"[Overlays] Built {len(paths)} crisp 1920x1080 RGBA title cards in {OVERLAY_DIR}")
    return paths


# ============================================================================
# 3. FFMPEG MASTER ASSEMBLY (CROSS-DISSOLVES + LETTERBOX + OVERLAYS + AUDIO)
# ============================================================================

def assemble_master_mp4(overlays):
    # Verify all shot frame sequences exist
    for sid, nf in SHOT_SPECS:
        d = os.path.join(FRAMES_DIR, f"shot_{sid:02d}")
        missing = [f for f in range(1, nf + 1) if not os.path.exists(os.path.join(d, f"f_{f:04d}.jpg"))]
        if missing:
            raise FileNotFoundError(f"Shot {sid:02d} missing {len(missing)} frames (first: {missing[0]}) in {d}")

    cmd = ["ffmpeg", "-y"]
    # Inputs 0..5: the 6 shot sequences
    for sid, _ in SHOT_SPECS:
        pat = os.path.join(FRAMES_DIR, f"shot_{sid:02d}", "f_%04d.jpg")
        cmd += ["-framerate", str(FPS), "-i", pat]
    # Inputs 6..11: the 6 PNG title overlays (looped statically)
    ov_keys = ["intro", "shot2", "shot3", "shot4", "shot5", "outro"]
    for k in ov_keys:
        cmd += ["-loop", "1", "-t", f"{TOTAL_DUR:.2f}", "-i", overlays[k]]
    # Input 12: 48kHz stereo orchestral soundtrack
    cmd += ["-i", AUDIO_WAV]

    # Build filter_complex:
    # 1. Pad each 1920x816 Cinemascope shot symmetrically into 1920x1080 Full HD matte cinema letterbox (132px top/bottom)
    # 2. Chain smooth 0.50s xfade dissolves across all 6 shots
    # 3. Fade in from black (0.7s) & fade out to black (1.2s)
    # 4. Composite smoothly faded RGBA cinema titles & landmark callouts!
    fc = []
    for i in range(6):
        fc.append(f"[{i}:v]scale=in_range=full:out_range=tv,pad=1920:1080:0:132:black,format=yuv420p,settb=1/24000[s{i}]")

    offsets = [4.50, 8.50, 13.00, 17.00, 21.00]
    prev = "s0"
    for idx, off in enumerate(offsets, start=1):
        nxt = f"x{idx}"
        fc.append(f"[{prev}][s{idx}]xfade=transition=fade:duration={XFD:.2f}:offset={off:.2f}[{nxt}]")
        prev = nxt

    # Smooth fade-in from black + subtle cinema fade-out to black
    fc.append(f"[{prev}]fade=t=in:st=0.0:d=0.75,fade=t=out:st={TOTAL_DUR-1.25:.2f}:d=1.25[basev]")

    # Overlay timing windows (input_idx, start_s, end_s, fade_s)
    ov_windows = [
        (6,  0.55,  3.95, 0.50),  # Intro Title
        (7,  5.10,  8.15, 0.40),  # Shot 2: Rektorat & Masjid
        (8,  9.15, 12.60, 0.40),  # Shot 3: Boulevard Malioboro
        (9, 13.65, 16.65, 0.40),  # Shot 4: Gedung NANI & GKB NANO
        (10, 17.65, 20.65, 0.40), # Shot 5: Airlangga Convention Center
        (11, 22.00, 25.30, 0.60), # Outro Motto
    ]
    cur = "basev"
    for k_i, (in_idx, t_s, t_e, fd) in enumerate(ov_windows):
        ov_lbl = f"ovf{k_i}"
        out_lbl = f"v{k_i}"
        fc.append(
            f"[{in_idx}:v]format=rgba,"
            f"fade=t=in:st={t_s:.2f}:d={fd:.2f}:alpha=1,"
            f"fade=t=out:st={t_e - fd:.2f}:d={fd:.2f}:alpha=1[{ov_lbl}]"
        )
        fc.append(f"[{cur}][{ov_lbl}]overlay=0:0:enable='between(t,{t_s:.2f},{t_e:.2f})':shortest=1[{out_lbl}]")
        cur = out_lbl

    fc.append(f"[{cur}]scale=out_range=tv,format=yuv420p[vout]")

    cmd += [
        "-filter_complex", ";".join(fc),
        "-map", "[vout]",
        "-map", "12:a",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level:v", "4.1",
        "-preset", "slow",
        "-crf", "16",
        "-r", str(FPS),
        "-pix_fmt", "yuv420p",
        "-color_range", "tv",
        "-colorspace", "bt709",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-c:a", "aac",
        "-b:a", "256k",
        "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        OUT_MP4,
    ]
    print("[FFmpeg] Mastering final 1920x1080 Cinema MP4...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[-2500:])
        raise RuntimeError(f"FFmpeg failed with exit code {res.returncode}")
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"=== MASTER READY: {OUT_MP4} ({sz_mb:.2f} MB, {TOTAL_DUR:.2f}s @ {FPS}fps Full HD) ===")


if __name__ == "__main__":
    synthesize_cinema_soundtrack(AUDIO_WAV)
    ovs = build_title_overlays()
    if "--audio-only" not in sys.argv:
        assemble_master_mp4(ovs)
