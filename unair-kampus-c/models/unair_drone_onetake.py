r"""
UNAIR Kampus C — Continuous Unbroken ONE-TAKE Cinematic Drone Flight (30.0s @ 24fps = 720 frames)
Zero cuts, zero place-name text overlays — pure fluid DJI Inspire 3 / CineLifter aerial cinematography!

Modes:
  --preview              Render 10 evenly-spaced keyframes along the 30s one-take path for visual QA
  --render START END     Render frame range [START..END] (inclusive, resumable) into frames_onetake/
  --master               Synthesize 30.0s continuous orchestral score & encode clean 1920x1080 MP4 (ZERO text!)

Example:
  & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b --python-exit-code 1 --python "C:\Mirza Personal\3d-studio-lab\unair-kampus-c\models\unair_drone_onetake.py" -- --preview
"""
import math
import os
import subprocess
import sys
import time
import wave

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DRONE_BLEND = os.path.join(SCRIPT_DIR, "unair_kampus_c_drone.blend")
VIDEO_DIR = os.path.join(SCRIPT_DIR, "drone_video")
PREVIEW_DIR = os.path.join(VIDEO_DIR, "onetake_preview")
FRAMES_DIR = os.path.join(VIDEO_DIR, "frames_onetake")
AUDIO_WAV = os.path.join(VIDEO_DIR, "soundtrack_unair_onetake.wav")
OUT_MP4 = os.path.join(VIDEO_DIR, "UNAIR_Kampus_C_OneTake_Drone_Cinema.mp4")

FPS = 24
TOTAL_FRAMES = 720  # 30.00 seconds exact continuous unbroken one-take!
TOTAL_DUR = TOTAL_FRAMES / float(FPS)


# ============================================================================
# 1. CONTINUOUS ONE-TAKE 3D FLIGHT SPLINE (CENTRIPETAL CATMULL-ROM + AUTO-BANK)
# ============================================================================
# Verified obstacle clearances:
#   - Danau Cinta Bridge crown pergola: (-308, -319, Z=4.6m)
#   - Rektorat V3 center: (-212, -249, Z_peak=36m), flags at (-240..-228, -268..-258)
#   - Masjid V5 center: (-315, -204, Z=14m), Minaret at (-293, -220, Z=29m)
#   - Malioboro center lamps: (-206.5,-138) -> (-169.5,+112), lamp top Z=7.6m
#   - Gedung NANI V4: (-142.7, -44.4, Z=48m), West facade X~-169
#   - GKB NANO V5: (-117.9, +77.1, Z=48m), West facade X~-145
#   - ACC V3: (-233.0, +202.5, Z_peak=32m)

WAYPOINTS = [
    # (u_time, pos_xyz, tgt_xyz, lens_mm, fstop)
    # 0.00 - 0.22: Low golden skim over Danau Cinta mirror, 1-arch brick bridge & falling Tabebuya petals toward Rektorat V3!
    (0.00, (-344.0, -378.0,  15.5), (-276.0, -298.0, 12.0), 24.0, 5.6),
    (0.11, (-302.0, -334.0,  21.0), (-226.0, -258.0, 17.5), 25.0, 5.6),
    (0.21, (-268.0, -296.0,  27.0), (-216.0, -246.0, 19.0), 27.0, 5.6),

    # 0.22 - 0.38: Graceful banking left arc past Rektorat's 18 waving flags & Masjid Ulul 'Azmi V5 (40m clear of minaret!)
    (0.30, (-262.0, -244.0,  28.0), (-296.0, -208.0, 14.5), 26.0, 5.6),
    (0.38, (-238.0, -190.0,  21.0), (-202.0,  -95.0, 12.5), 24.0, 5.6),

    # 0.38 - 0.58: Exhilarating unbroken low-mid FPV glide straight North down 2-sided Jalan Malioboro above 17 glowing central lamps!
    (0.45, (-202.0, -118.0,  13.2), (-188.0,  -12.0, 10.5), 24.0, 5.6),
    (0.53, (-190.0,  -36.0,  15.5), (-166.0,   58.0, 19.0), 25.0, 5.6),
    (0.60, (-188.0,   36.0,  27.0), (-140.0,   78.0, 29.0), 25.0, 6.3),

    # 0.60 - 0.78: Ascending sweeping arc showcasing GKB NANO's full UNAIR crown & curving smoothly over ACC's storefronts + 5-sided diamond pyramid!
    (0.68, (-208.0,  106.0,  42.0), (-224.0,  188.0, 14.5), 25.0, 6.3),
    (0.76, (-280.0,  112.0,  42.0), (-233.0,  200.0, 13.5), 26.0, 6.3),

    # 0.78 - 1.00: Grand sweeping golden-hour aerial pullback along West MERR rim revealing ALL of UNAIR Kampus C in one epic vista!
    (0.84, (-342.0,   42.0,  76.0), (-205.0,   12.0, 16.0), 26.0, 8.0),
    (0.92, (-404.0, -165.0, 122.0), (-200.0,  -85.0, 14.0), 25.0, 8.0),
    (1.00, (-476.0, -458.0, 168.0), (-190.0,  -88.0, 10.0), 24.0, 8.0),
]


def _eval_piecewise_catmull(pts, ts, t):
    """Non-uniform smooth Catmull-Rom interpolation honoring waypoint timing ts."""
    import numpy as np
    t = max(ts[0], min(ts[-1], t))
    n = len(ts) - 1
    # Find segment i where ts[i] <= t <= ts[i+1]
    i = 0
    for k in range(n):
        if ts[k] <= t <= ts[k + 1]:
            i = k
            break
    t0, t1 = ts[i], ts[i + 1]
    u = (t - t0) / max(1e-6, t1 - t0)

    def _p(idx):
        return np.array(pts[max(0, min(n, idx))], dtype=float)

    p_m1, p0, p1, p2 = _p(i - 1), _p(i), _p(i + 1), _p(i + 2)
    # Time-weighted tangents for uniform speed across variable spacing (no velocity bumps at knots!)
    dt0 = max(1e-4, ts[i] - ts[max(0, i - 1)]) if i > 0 else (t1 - t0)
    dt1 = max(1e-4, t1 - t0)
    dt2 = max(1e-4, ts[min(n, i + 2)] - ts[i + 1]) if i + 1 < n else (t1 - t0)

    m0 = 0.5 * ((p1 - p0) / dt1 + (p0 - p_m1) / dt0) * dt1 if i > 0 else (p1 - p0)
    m1 = 0.5 * ((p2 - p1) / dt2 + (p1 - p0) / dt1) * dt1 if i + 1 < n else (p1 - p0)

    u2, u3 = u * u, u * u * u
    h00 = 2 * u3 - 3 * u2 + 1
    h10 = u3 - 2 * u2 + u
    h01 = -2 * u3 + 3 * u2
    h11 = u3 - u2
    return h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1


def _build_smoothed_camera_track(n_frames):
    """Precompute ultra-silky Gaussian-smoothed position, target, automatic DJI banking roll & lens arrays."""
    import numpy as np
    ts = [w[0] for w in WAYPOINTS]
    pos_w = [w[1] for w in WAYPOINTS]
    tgt_w = [w[2] for w in WAYPOINTS]
    lens_w = [[w[3], w[4]] for w in WAYPOINTS]

    # Sample frames 0 .. n_frames+1 (extra padding frames for accurate Blender motion blur at start & end!)
    nf_all = n_frames + 2
    raw_pos = np.zeros((nf_all, 3))
    raw_tgt = np.zeros((nf_all, 3))
    raw_cam = np.zeros((nf_all, 2))

    for k in range(nf_all):
        # Gentle launch & landing ease over first/last 5% only; fluid continuous motion throughout!
        lin = max(0.0, min(1.0, (k - 1) / float(n_frames - 1)))
        # Subtle S-curve blend (18% strength) so launch & finale feel silk-smooth without slowing the middle
        s_curve = lin * lin * (3.0 - 2.0 * lin)
        t_u = lin * 0.82 + s_curve * 0.18
        raw_pos[k] = _eval_piecewise_catmull(pos_w, ts, t_u)
        raw_tgt[k] = _eval_piecewise_catmull(tgt_w, ts, t_u)
        raw_cam[k] = _eval_piecewise_catmull(lens_w, ts, t_u)

    # Apply subtle reflective Gaussian smoothing kernel (sigma=5 frames for pos, sigma=9 frames for gimbal target!)
    # Guarantees ZERO sudden head-whip or jitter anywhere in the 30-second one-take!
    def _smooth(arr, sigma):
        rad = int(sigma * 3)
        kx = np.arange(-rad, rad + 1, dtype=float)
        ker = np.exp(-0.5 * (kx / sigma) ** 2)
        ker /= ker.sum()
        out = np.zeros_like(arr)
        for col in range(arr.shape[1]):
            padded = np.pad(arr[:, col], rad, mode="edge")
            out[:, col] = np.convolve(padded, ker, mode="valid")
        return out

    s_pos = _smooth(raw_pos, sigma=4.5)
    s_tgt = _smooth(raw_tgt, sigma=9.5)
    s_cam = _smooth(raw_cam, sigma=6.0)

    # Compute authentic subtle DJI Inspire 3 banking roll from horizontal flight-path curvature!
    vel = np.gradient(s_pos[:, :2], axis=0)
    acc = np.gradient(vel, axis=0)
    spd = np.maximum(0.25, np.linalg.norm(vel, axis=1))
    # Signed lateral turn rate: cross(vel, acc) / speed^2
    cross_z = vel[:, 0] * acc[:, 1] - vel[:, 1] * acc[:, 0]
    turn_rate = cross_z / (spd ** 2)
    raw_roll = np.clip(-turn_rate * 26.0, -3.6, 3.6)  # max +-3.6 deg cinema gimbal bank!
    # Taper roll smoothly to 0 at start & end
    fade_r = np.sin(np.linspace(0.0, math.pi, nf_all)) ** 0.5
    roll_deg = _smooth(raw_roll[:, None] * fade_r[:, None], sigma=8.0)[:, 0]

    return s_pos, s_tgt, s_cam, roll_deg


# ============================================================================
# 2. BLENDER SCENE ANIMATION (30s CONTINUOUS FLAGS + WRAPPING PETALS + WATER)
# ============================================================================

def _setup_onetake_scene():
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.open_mainfile(filepath=DRONE_BLEND)
    sc = bpy.context.scene
    cam_o = sc.camera
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96

    # 1. Animate Danau Cinta water ripples smoothly across full 720 frames
    w_mat = bpy.data.materials.get("M_Water_Danau")
    if w_mat and w_mat.node_tree:
        ma = w_mat.node_tree.nodes.get("WaterDriftA")
        mb = w_mat.node_tree.nodes.get("WaterDriftB")
        if ma:
            ma.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            ma.inputs["Location"].keyframe_insert("default_value", frame=1)
            ma.inputs["Location"].default_value = (18.0, 12.8, 1.4)
            ma.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)
        if mb:
            mb.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mb.inputs["Location"].keyframe_insert("default_value", frame=1)
            mb.inputs["Location"].default_value = (-30.0, 21.6, 3.6)
            mb.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)

    # 2. Drifting golden clouds across 30s
    c_mat = bpy.data.materials.get("M_Golden_Clouds")
    if c_mat and c_mat.node_tree:
        mp = c_mat.node_tree.nodes.get("CloudDrift")
        if mp:
            mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=1)
            mp.inputs["Location"].default_value = (0.95, 0.45, 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)

    # 3. Animated Danau Cinta fountain pulse across 30s
    ob_f = bpy.data.objects.get("Danau_Fountain_Spray")
    if ob_f:
        ob_f.animation_data_clear()
        for f in range(1, TOTAL_FRAMES + 4, 8):
            sc_z = 0.92 + 0.14 * math.sin(f * 0.45)
            ob_f.scale = (1.0, 1.0, sc_z)
            ob_f.keyframe_insert("scale", frame=f)

    # 4. Animate all 240 Tabebuya petals continuously across 30s (with smooth altitude/drift recycling so Danau Cinta
    #    stays rich with gently falling petals BOTH during the opening 0-10s AND the grand finale return 25-30s!)
    col_pet = bpy.data.collections.get("06b_Tabebuya_Falling_Petals")
    if col_pet:
        step = 6
        frames_k = list(range(0, TOTAL_FRAMES + step + 1, step))
        for ob in col_pet.objects:
            if "p_x0" not in ob:
                continue
            ob.animation_data_clear()
            x0, y0, z0 = ob["p_x0"], ob["p_y0"], ob["p_z0"]
            vz, vx, vy = ob["p_vz"], ob["p_vx"], ob["p_vy"]
            amp, freq, ph = ob["p_amp"], ob["p_freq"], ob["p_ph"]
            rx, ry, rz = ob["p_rx"], ob["p_ry"], ob["p_rz"]
            # Cycle period ~14s per petal so it gently drifts down over Danau/Rektorat, then cycles smoothly back aloft
            cycle_t = 12.0 + (ph / math.tau) * 5.0
            for f in frames_k:
                t_sec = (f - 1) / float(FPS)
                tc = (t_sec + ph * 2.0) % cycle_t
                # Fade-in aloft & gently sink to ground
                z_cur = max(0.38, (z0 + 8.0) - vz * tc)
                sway = amp * math.sin(freq * t_sec + ph)
                sway_y = amp * 0.65 * math.cos(freq * 0.85 * t_sec + ph * 1.3)
                ob.location = (x0 + vx * tc + sway, y0 + vy * tc + sway_y, z_cur)
                ob.rotation_euler = (ph + rx * t_sec, ph * 0.7 + ry * t_sec, ph * 1.3 + rz * t_sec)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)

    # 5. Bake ultra-silky 1-per-frame one-take camera track (guarantees flawless motion blur & zero quaternion flips!)
    s_pos, s_tgt, s_cam, roll_deg = _build_smoothed_camera_track(TOTAL_FRAMES)
    cam_o.animation_data_clear()
    cam_o.data.animation_data_clear()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.data.dof.use_dof = True

    prev_q = None
    for k in range(len(s_pos)):
        fr = k  # frames 0 .. TOTAL_FRAMES + 1
        pos = Vector(s_pos[k])
        tgt = Vector(s_tgt[k])
        dvec = tgt - pos
        dist = max(1.0, dvec.length)
        q = dvec.to_track_quat("-Z", "Y")
        q_bank = q @ Matrix.Rotation(math.radians(float(roll_deg[k])), 3, "Z").to_quaternion()
        # Keep quaternion hemisphere continuous so motion blur NEVER flips 360 deg!
        if prev_q is not None and prev_q.dot(q_bank) < 0.0:
            q_bank = -q_bank
        prev_q = q_bank.copy()

        cam_o.location = pos
        cam_o.rotation_quaternion = q_bank
        cam_o.data.lens = float(s_cam[k, 0])
        cam_o.data.dof.focus_distance = dist
        cam_o.data.dof.aperture_fstop = float(s_cam[k, 1])

        cam_o.keyframe_insert("location", frame=fr)
        cam_o.keyframe_insert("rotation_quaternion", frame=fr)
        cam_o.data.keyframe_insert("lens", frame=fr)
        cam_o.data.dof.keyframe_insert("focus_distance", frame=fr)
        cam_o.data.dof.keyframe_insert("aperture_fstop", frame=fr)

    return sc


def run_preview():
    import bpy
    sc = _setup_onetake_scene()
    sc.render.use_motion_blur = False
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    # 10 evenly-spaced keyframes spanning 0s -> 30s of the continuous one-take!
    sample_frames = [12, 84, 156, 222, 294, 366, 438, 510, 594, 708]
    t0 = time.time()
    for idx, fr in enumerate(sample_frames, start=1):
        sc.frame_set(fr)
        t_s = (fr - 1) / float(FPS)
        fn = f"ot_{idx:02d}_f{fr:03d}_{t_s:04.1f}s.jpg"
        sc.render.filepath = os.path.join(PREVIEW_DIR, fn)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"  [OneTake Preview] {fn} ({time.time()-t1:.2f}s)")
    print(f"=== One-Take 10-frame preview DONE in {time.time()-t0:.1f}s -> {PREVIEW_DIR} ===")


def run_render(f_start, f_end):
    import bpy
    sc = _setup_onetake_scene()
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.45
    os.makedirs(FRAMES_DIR, exist_ok=True)

    todo = [f for f in range(f_start, f_end + 1) if not os.path.exists(os.path.join(FRAMES_DIR, f"f_{f:04d}.jpg"))]
    if not todo:
        print(f"[OneTake] Frames {f_start}..{f_end} already complete, skipping.")
        return

    t0 = time.time()
    print(f"=== Rendering One-Take frames {min(todo)}..{max(todo)} ({len(todo)} frames) ===")
    sc.frame_start = min(todo)
    sc.frame_end = max(todo)
    sc.render.filepath = os.path.join(FRAMES_DIR, "f_")
    bpy.ops.render.render(animation=True)
    dt = time.time() - t0
    print(f"=== One-Take {min(todo)}..{max(todo)} DONE in {dt:.1f}s ({dt/max(1,len(todo)):.2f}s/frame) ===")


# ============================================================================
# 3. CONTINUOUS 30s CINEMATIC ORCHESTRAL SCORE + PURE ZERO-TEXT MASTER MP4
# ============================================================================

def run_master():
    import numpy as np
    from scipy.signal import butter, sosfilt

    # Verify all 720 frames exist
    missing = [f for f in range(1, TOTAL_FRAMES + 1) if not os.path.exists(os.path.join(FRAMES_DIR, f"f_{f:04d}.jpg"))]
    if missing:
        raise FileNotFoundError(f"Missing {len(missing)} one-take frames (first: {missing[0]}) in {FRAMES_DIR}")

    # Synthesize 30.0s continuous unbroken orchestral crescendo synced to the flight arc (zero cut booms!)
    sr = 48000
    n = int(round(TOTAL_DUR * sr))
    t = np.linspace(0.0, TOTAL_DUR, n, endpoint=False)
    rng = np.random.default_rng(202612289)

    def _hz(m):
        return 440.0 * (2.0 ** ((m - 69) / 12.0))

    def _str_voice(ts, freq, det=7.5, ph0=0.0):
        out = np.zeros_like(ts)
        for dc, ph in [(-det, ph0), (-det * 0.35, ph0 + 1.2), (det * 0.35, ph0 + 2.5), (det, ph0 + 3.9)]:
            f = freq * (2.0 ** (dc / 1200.0))
            vib = 0.0032 * np.sin(2.0 * np.pi * 4.7 * ts + ph)
            w = 2.0 * np.pi * f * ts + vib + ph
            out += (np.sin(w) + 0.50 * np.sin(2 * w) + 0.26 * np.sin(3 * w) + 0.13 * np.sin(4 * w) + 0.06 * np.sin(5 * w))
        return out * 0.14

    # Seamless 6-phase harmonic journey mirroring the single unbroken flight:
    # 0-6s Danau & Tabebuya -> 6-11.5s Rektorat & Masjid -> 11.5-17.5s Malioboro glide ->
    # 17.5-23s NANO & ACC climb -> 23-30s Grand Kampus C golden panorama resolution!
    chords = [
        (0.0,   6.0, 35, [47, 54, 59, 62, 66], 0.55),  # Bm9
        (6.0,  11.5, 31, [43, 50, 54, 59, 62], 0.72),  # Gmaj9
        (11.5, 17.0, 38, [50, 57, 62, 64, 66], 0.84),  # Dadd9
        (17.0, 22.0, 33, [45, 52, 57, 61, 64], 0.94),  # A6/9
        (22.0, 25.5, 31, [43, 50, 55, 59, 66], 0.98),  # Gmaj7#11 (ACC crest)
        (25.5, 30.0, 38, [50, 57, 62, 66, 69], 1.00),  # Dmaj9 grand golden resolution!
    ]
    pad_l, pad_r, bass_m = np.zeros(n), np.zeros(n), np.zeros(n)
    for idx, (t0, t1, bm, notes, gain) in enumerate(chords):
        ov = 1.15  # Long lush legato crossfade for unbroken continuous flow!
        i0, i1 = max(0, int((t0 - ov) * sr)), min(n, int((t1 + ov) * sr))
        ts = t[i0:i1]
        env = np.ones_like(ts)
        fi = ts < (t0 + ov)
        if np.any(fi):
            u = np.clip((ts[fi] - (t0 - ov)) / (2.0 * ov), 0.0, 1.0)
            env[fi] *= 0.5 - 0.5 * np.cos(np.pi * u)
        fo = ts > (t1 - ov)
        if np.any(fo):
            u = np.clip(((t1 + ov) - ts[fo]) / (2.0 * ov), 0.0, 1.0)
            env[fo] *= 0.5 - 0.5 * np.cos(np.pi * u)

        fb = _hz(bm)
        sub = 0.60 * np.sin(2 * np.pi * fb * ts) + 0.30 * np.sin(4 * np.pi * fb * ts) + 0.14 * np.sin(6 * np.pi * fb * ts)
        bass_m[i0:i1] += sub * env * gain * 0.42
        for vi, nm in enumerate(notes):
            pan = (vi / max(1, len(notes) - 1)) * 0.72 + 0.14
            vs = _str_voice(ts, _hz(nm), ph0=idx * 1.1 + vi * 0.7) * env * gain
            pad_l[i0:i1] += vs * math.sqrt(1.0 - pan)
            pad_r[i0:i1] += vs * math.sqrt(pan)

    sos_d = butter(2, 700.0, btype="low", fs=sr, output="sos")
    sos_b = butter(2, 2800.0, btype="low", fs=sr, output="sos")
    open_c = np.clip((t - 1.5) / 19.0, 0.0, 1.0)
    open_c = open_c * open_c * (3.0 - 2.0 * open_c) * np.clip((TOTAL_DUR - t) / 4.5, 0.28, 1.0)
    str_l = sosfilt(sos_d, pad_l) * (1.0 - open_c) + sosfilt(sos_b, pad_l) * open_c
    str_r = sosfilt(sos_d, pad_r) * (1.0 - open_c) + sosfilt(sos_b, pad_r) * open_c

    # Flowing felt-piano aerial motif
    p_l, p_r = np.zeros(n), np.zeros(n)
    motif = [
        (1.0, 66), (2.2, 69), (3.4, 74), (4.8, 73),
        (6.4, 71), (7.6, 74), (8.9, 78), (10.2, 74),
        (11.8, 76), (12.8, 74), (13.9, 69), (15.0, 74), (16.1, 76),
        (17.4, 73), (18.5, 76), (19.6, 81), (20.8, 78),
        (22.2, 79), (23.4, 78), (24.6, 74),
        (25.9, 74), (27.1, 78), (28.3, 81),
    ]
    for k, (tp, mn) in enumerate(motif):
        i0 = int(tp * sr)
        i1 = min(n, i0 + int(3.0 * sr))
        if i1 <= i0:
            continue
        tn = np.linspace(0.0, (i1 - i0) / sr, i1 - i0, endpoint=False)
        fp = _hz(mn)
        a_env = np.minimum(1.0, tn / 0.015) * np.exp(-tn * 1.40)
        tone = (np.sin(2 * np.pi * fp * tn) + 0.25 * np.sin(4 * np.pi * fp * tn) * np.exp(-tn * 2.3)) * a_env * 0.14
        pan = 0.34 if k % 2 == 0 else 0.66
        p_l[i0:i1] += tone * math.sqrt(1.0 - pan)
        p_r[i0:i1] += tone * math.sqrt(pan)

    # Gentle high-altitude breeze + subtle deep swell when cresting NANO & ACC (18s) and grand pullback (24s)
    sos_w = butter(2, [150.0, 520.0], btype="band", fs=sr, output="sos")
    w_l = sosfilt(sos_w, rng.standard_normal(n)) * 0.032 * (0.75 + 0.25 * np.sin(2 * np.pi * 0.10 * t))
    w_r = sosfilt(sos_w, rng.standard_normal(n)) * 0.032 * (0.75 + 0.25 * np.cos(2 * np.pi * 0.09 * t))

    fx = np.zeros(n)
    for bt, amp in [(1.2, 0.22), (11.5, 0.24), (17.5, 0.30), (24.0, 0.38)]:
        i0, i1 = max(0, int((bt - 0.6) * sr)), min(n, int((bt + 2.0) * sr))
        ts = t[i0:i1] - bt
        pre = np.exp(-((ts + 0.12) / 0.30) ** 2) * 0.16
        post = np.where(ts >= 0.0, np.exp(-ts * 2.2), 0.0)
        f_inst = 52.0 * np.exp(-np.maximum(0.0, ts) * 0.60) + 32.0
        ph = 2.0 * np.pi * np.cumsum(f_inst) / sr
        fx[i0:i1] += (np.sin(ph) * post + np.sin(ph * 1.5) * pre) * amp

    dry_l = str_l + p_l + bass_m * 0.72 + fx * 0.60 + w_l
    dry_r = str_r + p_r + bass_m * 0.72 + fx * 0.60 + w_r

    # Stereo concert hall reverb
    wet_l, wet_r = np.zeros(n), np.zeros(n)
    for d, g in [(int(0.031 * sr), 0.38), (int(0.059 * sr), 0.31), (int(0.097 * sr), 0.24), (int(0.151 * sr), 0.18), (int(0.227 * sr), 0.13), (int(0.331 * sr), 0.09)]:
        wet_l[d:] += dry_l[:-d] * g + dry_r[:-d] * (g * 0.25)
    for d, g in [(int(0.037 * sr), 0.38), (int(0.067 * sr), 0.31), (int(0.109 * sr), 0.24), (int(0.163 * sr), 0.18), (int(0.241 * sr), 0.13), (int(0.353 * sr), 0.09)]:
        wet_r[d:] += dry_r[:-d] * g + dry_l[:-d] * (g * 0.25)
    for d, g in [(int(0.419 * sr), 0.28), (int(0.613 * sr), 0.18), (int(0.857 * sr), 0.11)]:
        wet_l[d:] += wet_r[:-d] * g
        wet_r[d:] += wet_l[:-d] * g
    sos_rlp = butter(2, 3400.0, btype="low", fs=sr, output="sos")
    out_l = dry_l * 0.68 + sosfilt(sos_rlp, wet_l) * 0.48
    out_r = dry_r * 0.68 + sosfilt(sos_rlp, wet_r) * 0.48

    fi_n, fo_n = int(0.8 * sr), int(2.2 * sr)
    out_l[:fi_n] *= np.linspace(0.0, 1.0, fi_n); out_r[:fi_n] *= np.linspace(0.0, 1.0, fi_n)
    out_l[-fo_n:] *= np.linspace(1.0, 0.0, fo_n); out_r[-fo_n:] *= np.linspace(1.0, 0.0, fo_n)

    stereo = np.stack([out_l, out_r], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    stereo = np.tanh((stereo / peak) * 1.15) * 0.88
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(AUDIO_WAV, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())
    print(f"[Audio] Synthesized continuous 30.0s score -> {AUDIO_WAV}")

    # Pure ZERO-TEXT 1920x1080 (2.35:1 Cinemascope) H.264 TV-range BT.709 master encode!
    pat = os.path.join(FRAMES_DIR, "f_%04d.jpg")
    vf = f"scale=in_range=full:out_range=tv,pad=1920:1080:0:132:black,fade=t=in:st=0.0:d=0.80,fade=t=out:st={TOTAL_DUR-1.40:.2f}:d=1.40,format=yuv420p"
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS), "-i", pat,
        "-i", AUDIO_WAV,
        "-vf", vf,
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1", "-preset", "slow", "-crf", "16",
        "-r", str(FPS), "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    print("[FFmpeg] Mastering pure ZERO-TEXT One-Take 1920x1080 Cinema MP4...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[-2500:])
        raise RuntimeError(f"FFmpeg failed: {res.returncode}")
    sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"=== ONE-TAKE MASTER READY: {OUT_MP4} ({sz:.2f} MB, {TOTAL_DUR:.2f}s @ {FPS}fps Full HD, ZERO TEXT) ===")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if "--preview" in args:
        run_preview()
    if "--render" in args:
        idx = args.index("--render")
        fs = int(args[idx + 1])
        fe = int(args[idx + 2])
        run_render(fs, fe)
    if "--master" in args:
        run_master()


if __name__ == "__main__":
    main()
