"""Unified Colored PBR Benchmark, Lookdev QC & Audio-Synced Full Render Driver for
'Makasih Tuhan — The Dealer's Snap' (Parts 1, 2, 3, 4B).

Usage:
  # 1. Benchmark EEVEE Next vs Cycles HIP (8 spp) on P2 Wine Pour + P4B Monolith/Red Zip-Tie:
  blender -b --factory-startup --python color_pipeline.py -- --benchmark

  # 2. Render 8-frame Colored Lookdev QC Contact Sheet (frame/color_lookdev_qc.png, 4x2 @ 640x360):
  blender -b --factory-startup --python color_pipeline.py -- --lookdev-qc --engine CYCLES --spp 8

  # 3. Render one audio-synced colored part (710 frames total across parts 1..4):
  blender -b --factory-startup --python color_pipeline.py -- \
      --part 1 --engine CYCLES --res 1280x720 --spp 8 --thresh 0.05 --sync-audio --out <dir> [--save <blend>]
"""
import os
import sys
import time
import math
import bpy
import numpy as np

MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.path.join(MODEL_DIR, '..'))
sys.path.insert(0, MODEL_DIR)
import pbr_materials as PBR

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def get_arg(flag, default=None):
    return ARGS[ARGS.index(flag) + 1] if flag in ARGS else default


BLENDS = {
    1: os.path.join(MODEL_DIR, 'dealer_snap_5detik_v1.blend'),
    2: os.path.join(MODEL_DIR, 'dealer_snap_part2_v1.blend'),
    3: os.path.join(MODEL_DIR, 'dealer_snap_part3_v1.blend'),
    4: os.path.join(MODEL_DIR, 'dealer_snap_part4_v2_tag.blend'),
}

UPGRADERS = {
    1: PBR.apply_color_part1,
    2: PBR.apply_color_part2,
    3: PBR.apply_color_part3,
    4: PBR.apply_color_part4b,
}


def assemble_grid(paths, cols, res_w, res_h, out_path):
    rows = math.ceil(len(paths) / cols)
    sheet = np.zeros((rows * res_h, cols * res_w, 4), dtype=np.float32)
    sheet[:, :, 3] = 1.0
    for idx, fp in enumerate(paths):
        img = bpy.data.images.load(fp)
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((res_h, res_w, 4))
        bpy.data.images.remove(img)
        r_idx = idx // cols
        c_idx = idx % cols
        y_top = (rows - 1 - r_idx) * res_h
        sheet[y_top:y_top + res_h, c_idx * res_w:(c_idx + 1) * res_w, :] = arr
        sheet[y_top:y_top + 2, c_idx * res_w:(c_idx + 1) * res_w, :3] = 0.85
        sheet[y_top:y_top + res_h, c_idx * res_w:c_idx * res_w + 2, :3] = 0.85
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    out_img = bpy.data.images.new('Sheet', width=cols * res_w, height=rows * res_h, alpha=False)
    out_img.pixels.foreach_set(sheet.ravel())
    out_img.filepath_raw = os.path.abspath(out_path)
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print('SAVED SHEET:', os.path.abspath(out_path))


def load_colored_part(part_id, sync_audio=False):
    bpy.ops.wm.open_mainfile(filepath=BLENDS[part_id])
    sc = bpy.context.scene
    UPGRADERS[part_id](sc)
    if sync_audio:
        cfg = PBR.AUDIO_SYNC_MAP[part_id]
        PBR.remap_scene_timeline(cfg['knots'], cfg['frames'] - 1, cut_guards=cfg['cut_guards'])
    return sc


def run_benchmark():
    out_dir = os.path.join(BASE_DIR, 'frame', 'color_bench')
    os.makedirs(out_dir, exist_ok=True)
    tests = [
        (2, 94, 'p2_wine'),
        (4, 114, 'p4b_tag'),
    ]
    tiles = []
    # Top row: EEVEE Next Raytraced | Bottom row: Cycles HIP 8 spp adaptive 0.05
    for eng, spp in (('EEVEE', 8), ('CYCLES', 8)):
        for pid, fnum, lbl in tests:
            sc = load_colored_part(pid, sync_audio=False)
            PBR.configure_render_engine(sc, engine=eng, res_w=1280, res_h=720, spp=spp, thresh=0.05)
            # Warmup 1 frame (fnum-1) so persistent/shader compile overhead is separated from steady-state s/frame!
            fp_warm = os.path.join(out_dir, f'warm_{eng}_{lbl}.png')
            sc.frame_set(max(0, fnum - 1))
            sc.render.filepath = fp_warm
            t0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            t_warm = time.perf_counter() - t0

            fp = os.path.join(out_dir, f'{eng.lower()}_{lbl}.png')
            sc.frame_set(fnum)
            sc.render.filepath = fp
            t1 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            t_steady = time.perf_counter() - t1
            print(f'[BENCH] {eng:<6} {lbl:<8} 1280x720  warmup={t_warm:.2f}s  steady={t_steady:.2f}s/f')
            tiles.append(fp)

    sheet_out = os.path.join(BASE_DIR, 'frame', 'color_bench_compare.png')
    assemble_grid(tiles, cols=2, res_w=1280, res_h=720, out_path=sheet_out)


def run_lookdev_qc():
    eng = get_arg('--engine', 'CYCLES').upper()
    spp = int(get_arg('--spp', '8'))
    thresh = float(get_arg('--thresh', '0.05'))
    res_w, res_h = map(int, get_arg('--res', '640x360').split('x'))
    out_dir = os.path.join(BASE_DIR, 'frame', 'color_lookdev_tiles')
    os.makedirs(out_dir, exist_ok=True)

    # Exact 8 hero shots covering ALL 4 Parts per @taste-critic spec!
    shots = [
        (1, 18,  '01_p1_taruhan'),
        (1, 52,  '02_p1_uang'),
        (1, 114, '03_p1_susah'),
        (2, 26,  '04_p2_peluang'),
        (2, 94,  '05_p2_wine_pour'),
        (3, 35,  '06_p3_kerja_redstrike'),
        (3, 66,  '07_p3_cuan_kayapuan'),
        (4, 114, '08_p4b_monolith_redtag'),
    ]
    paths = []
    cur_part = None
    for pid, fnum, lbl in shots:
        if pid != cur_part:
            sc = load_colored_part(pid, sync_audio=False)
            PBR.configure_render_engine(sc, engine=eng, res_w=res_w, res_h=res_h, spp=spp, thresh=thresh)
            cur_part = pid
        sc = bpy.context.scene
        sc.frame_set(fnum)
        fp = os.path.join(out_dir, f'{lbl}.png')
        sc.render.filepath = fp
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f'[QC] {lbl:<22} ({eng}) {time.perf_counter() - t0:.2f}s')
        paths.append(fp)

    sheet_out = get_arg('--contact', os.path.join(BASE_DIR, 'frame', 'color_lookdev_qc.png'))
    assemble_grid(paths, cols=4, res_w=res_w, res_h=res_h, out_path=sheet_out)


PART_GLOBAL_OFFSET = {1: 0, 2: 121, 3: 247, 4: 508}


def run_revision_qc():
    """Render 12-tile (4x3 @ 640x360) audio-synced QC contact sheet inspecting ALL V3 upgrades."""
    eng = get_arg('--engine', 'EEVEE').upper()
    spp = int(get_arg('--spp', '8'))
    thresh = float(get_arg('--thresh', '0.05'))
    res_w, res_h = map(int, get_arg('--res', '640x360').split('x'))
    out_dir = os.path.join(BASE_DIR, 'frame', 'v3_rev_qc_tiles')
    os.makedirs(out_dir, exist_ok=True)

    # 12 targeted audio-synced local frames across Parts 1, 2, 3 (focus on PELUANG smooth glide + Gen-Image Silhouette + Ambience!):
    shots = [
        (1, 61,  '01_p1_uang_blur'),
        (1, 114, '02_p1_susah_ambience'),
        (2, 14,  '03_p2_open_corridor'),
        (2, 22,  '04_p2_kejar_bloom'),
        (2, 32,  '05_p2_peluang_glide'),
        (2, 42,  '06_p2_peluang_exit'),
        (3, 30,  '07_p3_kerja_beam_in'),
        (3, 44,  '08_p3_fem_silh_fadein'),
        (3, 54,  '09_p3_fem_silh_PEAK'),
        (3, 61,  '10_p3_slash_motionblur'),
        (3, 66,  '11_p3_silh_OFF_beamON'),
        (3, 74,  '12_p3_kerja_focus_hold'),
    ]
    paths = []
    cur_part = None
    for pid, fnum, lbl in shots:
        if pid != cur_part:
            sc = load_colored_part(pid, sync_audio=True)
            PBR.configure_render_engine(sc, engine=eng, res_w=res_w, res_h=res_h, spp=spp, thresh=thresh)
            cur_part = pid
        sc = bpy.context.scene
        sc.frame_set(fnum)
        fp = os.path.join(out_dir, f'{lbl}.png')
        sc.render.filepath = fp
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f'[V3-QC] {lbl:<22} ({eng}) {time.perf_counter() - t0:.2f}s')
        paths.append(fp)

    sheet_out = get_arg('--contact', os.path.join(BASE_DIR, 'frame', 'v3_rev_qc.png'))
    assemble_grid(paths, cols=4, res_w=res_w, res_h=res_h, out_path=sheet_out)


def run_part_render():
    """Render one colored part. With --sync-audio frames are named by GLOBAL index (offset per part) and
    existing PNGs are skipped (resume-safe). --list renders only given LOCAL frames; --contact builds a sheet."""
    pid = int(get_arg('--part', '1'))
    eng = get_arg('--engine', 'EEVEE').upper()
    spp = int(get_arg('--spp', '8'))
    thresh = float(get_arg('--thresh', '0.05'))
    res_w, res_h = map(int, get_arg('--res', '1280x720').split('x'))
    sync_audio = '--sync-audio' in ARGS
    out_dir = get_arg('--out', os.path.join(BASE_DIR, 'frame', 'color_final'))
    save_blend = get_arg('--save', None)
    skip_existing = '--no-skip' not in ARGS
    offset = PART_GLOBAL_OFFSET[pid] if sync_audio else 0

    sc = load_colored_part(pid, sync_audio=sync_audio)
    PBR.configure_render_engine(sc, engine=eng, res_w=res_w, res_h=res_h, spp=spp, thresh=thresh)

    if save_blend:
        os.makedirs(os.path.dirname(os.path.abspath(save_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save_blend))

    os.makedirs(out_dir, exist_ok=True)
    if '--list' in ARGS:
        frames = [int(v) for v in get_arg('--list').split(',') if v.strip()]
    else:
        f0 = int(get_arg('--fstart', str(sc.frame_start)))
        f1 = int(get_arg('--fend', str(sc.frame_end)))
        frames = list(range(f0, f1 + 1))

    t_all = time.perf_counter()
    n_done = 0
    paths = []
    for f in frames:
        fp = os.path.join(out_dir, f'f_{f + offset:04d}.png')
        paths.append(fp)
        if skip_existing and os.path.exists(fp) and os.path.getsize(fp) > 1024:
            continue
        sc.frame_set(f)
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        n_done += 1
    dt = time.perf_counter() - t_all
    print(f'[DONE PART {pid}] rendered {n_done}/{len(frames)} frames ({eng} {res_w}x{res_h}) in {dt:.1f}s ({dt/max(1,n_done):.2f}s/f)')

    contact = get_arg('--contact', None)
    if contact:
        assemble_grid(paths, cols=int(get_arg('--cols', '4')), res_w=res_w, res_h=res_h, out_path=contact)


if '--benchmark' in ARGS:
    run_benchmark()
elif '--lookdev-qc' in ARGS:
    run_lookdev_qc()
elif '--revision-qc' in ARGS:
    run_revision_qc()
else:
    run_part_render()
