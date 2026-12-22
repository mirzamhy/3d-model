"""
build_atc_tower.py
Blender 5.2 (bpy + BLENDER_EEVEE) procedural builder for:
  1. atc_tower_juanda.glb  — AirNav Indonesia Cabang Surabaya, Juanda ATC Tower (63 m roof deck, ~70.5 m spire tip)
  2. gedung_radar.glb      — Gedung Radar (East of T1) concrete ops building + red/white lattice tower + spinning ASR/MSSR scanner
  3. south_smr_tower.glb   — South / Navy secondary control tower + spinning SMR radar bar

Conventions:
  - South / Airside front faces -Y in Blender -> +Z in glTF Y-up.
  - Every exported asset is strictly grounded at Z_min = 0.000 m.
  - All PIL/numpy image textures are generated into renders_atc/_textures/ and packed directly into Blender images before GLB export.
  - Separate rotatable objects centered on their exact pivot origins:
      * Aerodrome_Beacon  -> (0.0, 0.0, 63.4)
      * Radar_Scanner     -> (16.5, -2.5, 26.8)
      * SMR_Bar           -> (0.0, 0.0, 27.3)
"""

import json
import math
import os
import subprocess
import sys
import struct

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = SCRIPT_DIR
RENDER_DIR = os.path.join(OUT_DIR, "renders_atc")
TEX_DIR = os.path.join(RENDER_DIR, "_textures")
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

SCRATCH_SMR_RENDER = (
    r"C:\Users\mirza\.t3\userdata\providers\antigravity"
    r"\e4d159578bfd4c4da9949167df4730be5445e9008f07cc8bcea17d4f34238ecc"
    r"\antigravity-acp\brain\9c311b44-df71-4652-a7aa-a4aca5e01d96\scratch"
    r"\south_smr_tower_check.png"
)

# ---------------------------------------------------------------------------
# Texture Generator (runs via system Python with Pillow if Blender lacks PIL)
# ---------------------------------------------------------------------------
TEXTURE_GEN_CODE = r'''
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

tex_dir = sys.argv[1]
os.makedirs(tex_dir, exist_ok=True)
rng = np.random.default_rng(42)


def load_font(size, bold=True):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def smooth_noise(h, w, scale_y, scale_x, seed=0):
    g = np.random.default_rng(seed)
    gh = max(2, h // scale_y)
    gw = max(2, w // scale_x)
    small = g.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def height_to_normal(height_map, strength=2.5):
    # height_map in [0, 1], wrap-tileable gradients
    dx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL normal (+Y up)
    nz = np.ones_like(height_map)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255, 0, 255).astype(np.uint8)


# 1. Terracotta roof tiles (tileable 1024x1024)
def make_terracotta():
    W = H = 1024
    cols = 16
    rows = 12
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W) * cols
    v = (yy / H) * rows
    row_idx = np.floor(v).astype(np.int32)
    u_shift = u + (row_idx % 2) * 0.0  # Indonesian S-tiles align vertically
    uf = u_shift - np.floor(u_shift)
    vf = v - np.floor(v)
    col_idx = np.floor(u_shift).astype(np.int32) % cols

    # Wave profile across tile (classic curved clay pantile)
    wave = 0.5 + 0.5 * np.sin((uf - 0.15) * 2.0 * math.pi)
    ridge = np.power(np.clip(wave, 0, 1), 0.72)
    # Step overlap shadow along row bottom
    overlap = np.clip(vf / 0.14, 0.0, 1.0)
    height = 0.25 + 0.55 * ridge * (0.65 + 0.35 * np.clip(vf * 1.15, 0, 1))
    height *= (0.45 + 0.55 * overlap)

    # Subtle per-tile color variation
    tile_var = np.zeros((rows, cols), dtype=np.float32)
    tg = np.random.default_rng(101)
    tile_var = tg.normal(0.0, 1.0, (rows, cols)).astype(np.float32)
    tv = tile_var[row_idx % rows, col_idx]
    macro = smooth_noise(H, W, 64, 64, seed=11) - 0.5
    micro = smooth_noise(H, W, 8, 8, seed=12) - 0.5

    # Base terracotta #9E5233 -> rich warm Indonesian clay roof tiles
    r = 166 + 24 * (ridge - 0.5) + 12 * tv + 18 * macro + 8 * micro
    g = 84 + 14 * (ridge - 0.5) + 8 * tv + 11 * macro + 6 * micro
    b = 51 + 9 * (ridge - 0.5) + 6 * tv + 8 * macro + 5 * micro

    # Dark seam under each overlapping tile row & in valleys
    ao = (0.62 + 0.38 * overlap) * (0.82 + 0.18 * ridge)
    # Subtle side groove between tile columns
    edge_groove = np.exp(-((np.minimum(uf, 1.0 - uf)) / 0.035) ** 2)
    ao *= (1.0 - 0.32 * edge_groove)
    height *= (1.0 - 0.30 * edge_groove)

    # Subtle dark tropical weathering in lower crevices
    rgb = np.stack([r * ao, g * ao, b * ao], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "terracotta_tile_color.png"))
    Image.fromarray(height_to_normal(height, strength=7.5)).save(os.path.join(tex_dir, "terracotta_tile_normal.png"))
    rough = 0.72 + 0.16 * (1.0 - ridge) + 0.08 * (1.0 - overlap) + 0.06 * micro
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "terracotta_tile_rough.png"))


# 2. Precast cream concrete (#ECE6D8) for shaft & crown
def make_precast_concrete():
    W = H = 1024
    macro = smooth_noise(H, W, 128, 128, seed=21)
    med = smooth_noise(H, W, 32, 32, seed=22)
    grain = smooth_noise(H, W, 4, 4, seed=23)
    streak = smooth_noise(H, W, 256, 8, seed=24)  # subtle vertical rain wash

    tone = 0.94 + 0.055 * (macro - 0.5) + 0.03 * (med - 0.5) + 0.022 * (grain - 0.5) - 0.035 * (streak - 0.5)
    # Warm cream #ECE6D8 -> (236, 230, 216)
    r = 236 * tone
    g = 230 * tone
    b = 216 * tone

    # Subtle faint horizontal panel seam bands every 256 px
    height = 0.5 + 0.08 * (med - 0.5) + 0.05 * (grain - 0.5)
    for y in [0, 256, 512, 768]:
        r[y:y+3, :] *= 0.84
        g[y:y+3, :] *= 0.84
        b[y:y+3, :] *= 0.83
        height[y:y+3, :] -= 0.25

    rgb = np.stack([r, g, b], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "precast_concrete_color.png"))
    Image.fromarray(height_to_normal(height, strength=3.0)).save(os.path.join(tex_dir, "precast_concrete_normal.png"))
    rough = 0.72 + 0.14 * (1.0 - macro) + 0.08 * (grain - 0.5)
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "precast_concrete_rough.png"))


# 3. AOB weathered stucco concrete (#DCD6C8, rain streaks matching 03_Tower.jpg)
def make_aob_stucco():
    W = H = 1024
    macro = smooth_noise(H, W, 96, 96, seed=31)
    grain = smooth_noise(H, W, 6, 6, seed=32)
    streak = smooth_noise(H, W, 192, 10, seed=33)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    # slight dark weathering at parapet top & splash near bottom
    top_stain = np.exp(-((yy) / 0.11) ** 2) * (0.4 + 0.6 * streak)
    bot_stain = np.exp(-((1.0 - yy) / 0.10) ** 2) * (0.5 + 0.5 * macro)
    stain = 0.16 * top_stain + 0.11 * bot_stain + 0.045 * (streak - 0.5)

    base = 1.0 - stain + 0.05 * (macro - 0.5) + 0.03 * (grain - 0.5)
    r = 224 * base
    g = 218 * base
    b = 205 * base
    rgb = np.stack([r, g, b], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "aob_stucco_color.png"))


# 4. Industrial grey concrete & roof membrane for Gedung Radar
def make_ops_concrete():
    W = H = 1024
    macro = smooth_noise(H, W, 128, 128, seed=41)
    med = smooth_noise(H, W, 32, 32, seed=46)
    grain = smooth_noise(H, W, 4, 4, seed=42)
    streak = smooth_noise(H, W, 256, 32, seed=43)
    val = 0.97 + 0.055 * (macro - 0.5) + 0.03 * (med - 0.5) + 0.025 * (grain - 0.5) - 0.022 * (streak - 0.5)
    rgb = np.stack([154 * val, 160 * val, 166 * val], axis=-1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "ops_concrete_color.png"))

    # Flat bitumen roof membrane
    rmacro = smooth_noise(H, W, 64, 64, seed=44)
    rgrain = smooth_noise(H, W, 4, 4, seed=45)
    rv = 0.92 + 0.14 * (rmacro - 0.5) + 0.05 * (rgrain - 0.5)
    r_rgb = np.stack([96 * rv, 98 * rv, 100 * rv], axis=-1)
    # Tar roll seams
    for x in range(0, W, 128):
        r_rgb[:, x:x+4, :] *= 0.72
    Image.fromarray(np.clip(r_rgb, 0, 255).astype(np.uint8)).save(os.path.join(tex_dir, "ops_roof_color.png"))


# 5. AirNav Indonesia corporate blue fascia sign (2048x384)
def make_airnav_sign():
    W, H = 2048, 384
    img = Image.new("RGBA", (W, H), (19, 94, 164, 255))  # #135EA4
    draw = ImageDraw.Draw(img)

    # Subtle vertical blue gradient + crisp inner frame
    arr = np.asarray(img, dtype=np.float32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    arr[:, :, 0] *= (1.10 - 0.22 * yy[:, :, 0])
    arr[:, :, 1] *= (1.08 - 0.18 * yy[:, :, 0])
    arr[:, :, 2] *= (1.06 - 0.12 * yy[:, :, 0])
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")
    draw = ImageDraw.Draw(img)

    # Outer brushed silver/white hairline frame
    draw.rectangle([10, 10, W - 11, H - 11], outline=(255, 255, 255, 220), width=6)
    draw.rectangle([22, 22, W - 23, H - 23], outline=(255, 255, 255, 70), width=2)

    # Stylized AirNav aviation wing/radar-ring emblem on left
    cx, cy = 220, H // 2
    draw.ellipse([cx - 102, cy - 102, cx + 102, cy + 102], fill=(255, 255, 255, 255))
    draw.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], fill=(19, 94, 164, 255))
    # Inner radar arc sweeps
    draw.arc([cx - 68, cy - 68, cx + 68, cy + 68], start=210, end=350, fill=(255, 255, 255, 255), width=11)
    draw.arc([cx - 46, cy - 46, cx + 46, cy + 46], start=35, end=195, fill=(96, 196, 255, 255), width=9)
    # Minimal white chevron / stylized aircraft wing swoosh
    wing = [(cx - 58, cy + 18), (cx + 12, cy - 44), (cx + 58, cy - 16), (cx + 6, cy + 4), (cx + 34, cy + 36), (cx - 14, cy + 20)]
    draw.polygon(wing, fill=(255, 255, 255, 255))

    # Crisp main typography
    f_main = load_font(126, bold=True)
    f_sub = load_font(56, bold=True)
    draw.text((370, 56), "AirNav Indonesia", font=f_main, fill=(255, 255, 255, 255))
    # Subtle accent divider line
    draw.rectangle([374, 224, 1930, 232], fill=(255, 255, 255, 225))
    draw.text((374, 254), "CABANG SURABAYA  •  BANDARA JUANDA (WARR)", font=f_sub, fill=(224, 240, 255, 255))

    img.convert("RGB").save(os.path.join(tex_dir, "airnav_sign_basecolor.png"))


# 6. SMR Surface Movement Radar screen (1024x1024, inspired by 05_SMR_Radar.jpg)
def make_smr_screen():
    W = H = 1024
    # Authentic vivid SMR green background (#2B9E47)
    img = Image.new("RGB", (W, H), (36, 138, 60))
    draw = ImageDraw.Draw(img)

    # Subtle scanline grid texture
    for y in range(0, H, 6):
        draw.line([(0, y), (W, y)], fill=(30, 124, 53), width=1)

    # Juanda Runway 10/28 (black asphalt band across center)
    draw.rectangle([40, 540, 984, 592], fill=(10, 14, 12))
    # Parallel North Taxiway (NP1/N1-N7) & South Taxiway
    draw.rectangle([80, 466, 944, 492], fill=(12, 16, 14))
    draw.rectangle([160, 628, 860, 650], fill=(12, 16, 14))
    # Rapid exits & connectors
    for x in [120, 260, 390, 520, 660, 790, 910]:
        draw.polygon([(x, 492), (x + 28, 492), (x + 12, 540), (x - 16, 540)], fill=(12, 16, 14))
    for x in [210, 470, 730]:
        draw.rectangle([x, 592, x + 22, 628], fill=(12, 16, 14))

    # Terminal 1 North Apron + Cargo Apron + Terminal 2 South Apron
    draw.rectangle([180, 340, 650, 456], fill=(14, 18, 16))
    draw.rectangle([685, 360, 880, 456], fill=(14, 18, 16))
    draw.rectangle([380, 660, 740, 755], fill=(14, 18, 16))
    # Terminal clutter footprints (pale gold radar returns, just like 05_SMR_Radar.jpg!)
    draw.rectangle([205, 290, 625, 336], fill=(228, 210, 148))
    draw.rectangle([420, 760, 705, 800], fill=(228, 210, 148))
    draw.rectangle([700, 326, 860, 355], fill=(215, 196, 138))
    # Small radar speckle inside building footprints
    for _ in range(180):
        px = int(rng.integers(205, 625))
        py = int(rng.integers(290, 336))
        draw.rectangle([px, py, px + 5, py + 4], fill=(20, 28, 22))
    # Apron taxi leads
    for x in [240, 360, 480, 600, 770]:
        draw.rectangle([x, 450, x + 16, 472], fill=(12, 16, 14))

    # Compass/range rings faint overlay
    for r in [180, 340, 470]:
        draw.ellipse([512 - r, 540 - r, 512 + r, 540 + r], outline=(86, 196, 108), width=1)

    # Labels & scale bar
    f_lbl = load_font(22, bold=True)
    f_tag = load_font(20, bold=True)
    draw.text((52, 550), "10", font=f_lbl, fill=(245, 248, 150))
    draw.text((940, 550), "28", font=f_lbl, fill=(245, 248, 150))
    for i, lbl in enumerate(["N1", "N2", "N3", "N4", "N5", "N6", "N7"]):
        draw.text((112 + i * 130, 498), lbl, font=f_tag, fill=(235, 245, 110))
    draw.text((185, 360), "T1 APRON", font=f_tag, fill=(140, 248, 165))
    draw.text((405, 722), "T2 APRON", font=f_tag, fill=(140, 248, 165))

    # Scale bar
    draw.line([(130, 860), (490, 860)], fill=(245, 245, 115), width=3)
    for x, t in [(130, "0"), (310, "500"), (490, "1000 M")]:
        draw.line([(x, 850), (x, 870)], fill=(245, 245, 115), width=3)
        draw.text((x - 10, 822), t, font=f_tag, fill=(245, 245, 115))

    # Active aircraft targets & yellow callsign datablocks
    targets = [
        (315, 566, "LNI682\nB739 DEP 28", (-40, -76)),
        (560, 478, "GIA308\nA320 NP1", (-10, -72)),
        (255, 405, "BTK6511\nA320 T1", (-105, -24)),
        (505, 705, "CTV910\nA320 T2", (28, -18)),
        (780, 566, "WNI22\nB738 ARR", (-20, 32)),
    ]
    for tx, ty, txt, (ox, oy) in targets:
        draw.line([(tx, ty), (tx + ox + 12, ty + oy + 12)], fill=(245, 250, 210), width=2)
        draw.polygon([(tx, ty - 10), (tx + 10, ty), (tx, ty + 10), (tx - 10, ty)], fill=(255, 255, 235), outline=(20, 20, 20))
        draw.multiline_text((tx + ox, ty + oy), txt, font=f_tag, fill=(248, 252, 162), spacing=2)

    # Status header
    draw.rectangle([0, 0, W, 52], fill=(12, 24, 16))
    draw.text((24, 12), "WARR SMR — SURABAYA JUANDA  |  RWY 28 ACTIVE  |  118.3 / 118.9 MHz", font=load_font(22, bold=True), fill=(110, 255, 145))

    img.save(os.path.join(tex_dir, "smr_radar_screen.png"))


# 7. Secondary AirNav Radar airspace scope (1024x512)
def make_airnav_scope():
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (10, 30, 48))
    draw = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    for r in [80, 160, 240, 340, 440]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(24, 96, 134), width=2)
    draw.line([(0, cy), (W, cy)], fill=(20, 82, 114), width=1)
    draw.line([(cx, 0), (cx, H)], fill=(20, 82, 114), width=1)
    # Runway centerline extended
    draw.line([(cx - 420, cy), (cx + 420, cy)], fill=(45, 210, 150), width=2)
    f_t = load_font(20, bold=True)
    tracks = [
        (330, 170, 50, 22, "JT624\nFL360"),
        (650, 145, -45, 18, "GA315\nA120"),
        (230, 310, 62, -16, "QZ762\nF080"),
        (760, 325, -52, -14, "ID6512\nA095"),
        (515, 215, 42, 6, "SJ260\nA040"),
    ]
    for x, y, vx, vy, label in tracks:
        draw.line([(x, y), (x + vx, y + vy)], fill=(65, 255, 130), width=3)
        draw.rectangle([x - 6, y - 6, x + 6, y + 6], outline=(255, 226, 70), width=2)
        draw.multiline_text((x + 12, y - 24), label, font=f_t, fill=(130, 232, 255), spacing=1)
    draw.text((20, 14), "SURABAYA APP 125.1 MHz — AIRNAV INDONESIA", font=load_font(22, bold=True), fill=(85, 210, 255))
    img.save(os.path.join(tex_dir, "airnav_scope_screen.png"))


# 8. Chain-link security fence texture (RGBA 512x512)
def make_fence_alpha():
    W = H = 512
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    step = 32
    col = (178, 184, 190, 235)
    for k in range(-H, W + H, step):
        draw.line([(k, 0), (k + H, H)], fill=col, width=4)
        draw.line([(k, H), (k + H, 0)], fill=col, width=4)
    img.save(os.path.join(tex_dir, "fence_wire_alpha.png"))


make_terracotta()
make_precast_concrete()
make_aob_stucco()
make_ops_concrete()
make_airnav_sign()
make_smr_screen()
make_airnav_scope()
make_fence_alpha()
print("TEXTURES_GENERATED_OK")
'''


def ensure_textures():
    required = [
        "terracotta_tile_color.png",
        "terracotta_tile_normal.png",
        "terracotta_tile_rough.png",
        "precast_concrete_color.png",
        "precast_concrete_normal.png",
        "precast_concrete_rough.png",
        "aob_stucco_color.png",
        "ops_concrete_color.png",
        "ops_roof_color.png",
        "airnav_sign_basecolor.png",
        "smr_radar_screen.png",
        "airnav_scope_screen.png",
        "fence_wire_alpha.png",
    ]
    py_exe = r"C:\Python314\python.exe"
    if not os.path.exists(py_exe):
        py_exe = "python"
    gen_script = os.path.join(TEX_DIR, "_gen_textures.py")
    with open(gen_script, "w", encoding="utf-8") as f:
        f.write(TEXTURE_GEN_CODE)
    res = subprocess.run([py_exe, gen_script, TEX_DIR], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Texture generation failed:\n{res.stdout}\n{res.stderr}")
    print("[textures]", res.stdout.strip())
    for name in required:
        p = os.path.join(TEX_DIR, name)
        if not os.path.exists(p):
            raise FileNotFoundError(f"Missing texture: {p}")


# ---------------------------------------------------------------------------
# Blender Helpers
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_packed_image(filename, colorspace="sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except RuntimeError:
        pass
    return img


def make_mat(name, color=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.65,
             emission=None, emission_strength=0.0, alpha=1.0,
             color_tex=None, normal_tex=None, normal_strength=1.0,
             rough_tex=None, emission_tex=None, uv_scale=(1.0, 1.0),
             blend=False, alpha_clip=False, double_sided=False, specular=0.5):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    mapping = None
    if any([color_tex, normal_tex, rough_tex, emission_tex]):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-760, 0)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-560, 0)
        mapping.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    if color_tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.location = (-280, 260)
        t.image = load_packed_image(color_tex, "sRGB")
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if blend or alpha_clip:
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])

    if rough_tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.location = (-280, 0)
        t.image = load_packed_image(rough_tex, "Non-Color")
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.location = (-280, -260)
        t.image = load_packed_image(normal_tex, "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (0, -260)
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if emission_tex:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.location = (-280, -520)
        t.image = load_packed_image(emission_tex, "sRGB")
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength if emission_strength > 0 else 2.2

    if blend and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = not double_sided
    return mat


def hex_rgba(hex_str, a=1.0):
    h = hex_str.lstrip("#")
    return tuple((int(h[i:i+2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (a,)


def get_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def apply_box_uv(bm, scale=0.25):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def new_mesh_obj(name, bm, mat, col, smooth=False, uv_scale=0.22, auto_uv=True, origin=(0.0, 0.0, 0.0), recalc_normals=True):
    if auto_uv:
        apply_box_uv(bm, scale=uv_scale)
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def bm_add_box(bm, center, size, mat_index=0, rot_euler=None):
    sx, sy, sz = size
    mat = Matrix.Translation(Vector(center))
    if rot_euler is not None:
        mat = mat @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_index
    return verts


def bm_add_cyl(bm, p0, p1, r0, r1=None, segs=12, mat_index=0, cap=True):
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-6:
        return []
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=mat
    )
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_index
    return ret["verts"]


def bm_add_frustum_oct(bm, z0, z1, apothem0, apothem1, cap_bottom=True, cap_top=True,
                       sides=8, angle_offset=math.pi / 8.0, cx=0.0, cy=0.0, mat_index=0):
    """Regular polygon frustum with flat faces aligned along cardinal axes when sides=8 and angle_offset=pi/8."""
    r0 = apothem0 / math.cos(math.pi / sides)
    r1 = apothem1 / math.cos(math.pi / sides)
    ring0 = []
    ring1 = []
    for i in range(sides):
        ang = angle_offset + i * (2.0 * math.pi / sides)
        ca, sa = math.cos(ang), math.sin(ang)
        ring0.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
        ring1.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z1)))
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_index
        faces.append(f)
    if cap_bottom:
        fb = bm.faces.new(list(reversed(ring0)))
        fb.material_index = mat_index
        faces.append(fb)
    if cap_top:
        ft = bm.faces.new(ring1)
        ft.material_index = mat_index
        faces.append(ft)
    return faces


def bm_add_hollow_oct_ring(bm, z0, z1, a_in0, a_out0, a_in1=None, a_out1=None, sides=8,
                           angle_offset=math.pi / 8.0, mat_index=0):
    if a_in1 is None:
        a_in1 = a_in0
    if a_out1 is None:
        a_out1 = a_out0
    c = math.cos(math.pi / sides)
    ri0, ro0, ri1, ro1 = a_in0 / c, a_out0 / c, a_in1 / c, a_out1 / c
    vi0, vo0, vi1, vo1 = [], [], [], []
    for i in range(sides):
        ang = angle_offset + i * (2.0 * math.pi / sides)
        ca, sa = math.cos(ang), math.sin(ang)
        vi0.append(bm.verts.new((ri0 * ca, ri0 * sa, z0)))
        vo0.append(bm.verts.new((ro0 * ca, ro0 * sa, z0)))
        vi1.append(bm.verts.new((ri1 * ca, ri1 * sa, z1)))
        vo1.append(bm.verts.new((ro1 * ca, ro1 * sa, z1)))
    for i in range(sides):
        j = (i + 1) % sides
        for quad in [
            (vo0[i], vo0[j], vo1[j], vo1[i]),  # outer
            (vi0[j], vi0[i], vi1[i], vi1[j]),  # inner
            (vi1[i], vo1[i], vo1[j], vi1[j]),  # top
            (vo0[i], vi0[i], vi0[j], vo0[j]),  # bottom
        ]:
            f = bm.faces.new(quad)
            f.material_index = mat_index


def finalize_multi_obj(name, bm, mats, col, uv_scale=0.20, origin=(0.0, 0.0, 0.0), smooth_mats=None, auto_uv=True):
    if auto_uv:
        apply_box_uv(bm, scale=uv_scale)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    if smooth_mats:
        for p in mesh.polygons:
            if p.material_index in smooth_mats:
                p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    col.objects.link(obj)
    return obj


def bm_add_hipped_roof(bm, cx, cy, z_eave, z_ridge, wx, wy, eave_overhang=0.95, mat_tile=0, mat_ridge=1):
    """Indonesian terracotta hipped roof with overhanging eaves and raised ridge caps."""
    hx = wx * 0.5 + eave_overhang
    hy = wy * 0.5 + eave_overhang
    if hx >= hy:
        ridge_half = max(0.25, hx - hy)
        r0 = bm.verts.new((cx - ridge_half, cy, z_ridge))
        r1 = bm.verts.new((cx + ridge_half, cy, z_ridge))
        c0 = bm.verts.new((cx - hx, cy - hy, z_eave))
        c1 = bm.verts.new((cx + hx, cy - hy, z_eave))
        c2 = bm.verts.new((cx + hx, cy + hy, z_eave))
        c3 = bm.verts.new((cx - hx, cy + hy, z_eave))
        slopes = [(c0, c1, r1, r0), (c2, c3, r0, r1), (c1, c2, r1), (c3, c0, r0)]
        hips = [(r0, r1), (c0, r0), (c3, r0), (c1, r1), (c2, r1)]
    else:
        ridge_half = max(0.25, hy - hx)
        r0 = bm.verts.new((cx, cy - ridge_half, z_ridge))
        r1 = bm.verts.new((cx, cy + ridge_half, z_ridge))
        c0 = bm.verts.new((cx - hx, cy - hy, z_eave))
        c1 = bm.verts.new((cx + hx, cy - hy, z_eave))
        c2 = bm.verts.new((cx + hx, cy + hy, z_eave))
        c3 = bm.verts.new((cx - hx, cy + hy, z_eave))
        slopes = [(c1, c2, r1, r0), (c3, c0, r0, r1), (c0, c1, r0), (c2, c3, r1)]
        hips = [(r0, r1), (c0, r0), (c1, r0), (c2, r1), (c3, r1)]

    # Underside soffit cap
    f_bot = bm.faces.new((c3, c2, c1, c0))
    f_bot.material_index = mat_ridge

    uv_layer = bm.loops.layers.uv.verify()
    for verts in slopes:
        f = bm.faces.new(verts)
        f.material_index = mat_tile
        # Slope-aligned UVs so clay tile rows run horizontally parallel to eaves!
        if len(verts) == 4:
            e0 = verts[1].co - verts[0].co
            u_dir = e0.normalized()
            v_len = (verts[3].co - verts[0].co).length
            up_dir = (verts[3].co - verts[0].co)
            up_dir = (up_dir - u_dir * up_dir.dot(u_dir)).normalized()
            for loop in f.loops:
                rel = loop.vert.co - verts[0].co
                loop[uv_layer].uv = (rel.dot(u_dir) * 0.28, rel.dot(up_dir) * 0.34)
        else:
            e0 = verts[1].co - verts[0].co
            u_dir = e0.normalized()
            up_dir = (verts[2].co - verts[0].co)
            up_dir = (up_dir - u_dir * up_dir.dot(u_dir)).normalized()
            for loop in f.loops:
                rel = loop.vert.co - verts[0].co
                loop[uv_layer].uv = (rel.dot(u_dir) * 0.28, rel.dot(up_dir) * 0.34)

    # Raised clay ridge cap rolls along hips & ridge
    for va, vb in hips:
        bm_add_cyl(bm, va.co + Vector((0, 0, 0.06)), vb.co + Vector((0, 0, 0.06)), 0.14, 0.14, segs=6, mat_index=mat_ridge)


# ---------------------------------------------------------------------------
# Asset 1: Juanda ATC Control Tower (63.0 m deck, ~70.5 m spire tip)
# ---------------------------------------------------------------------------
def build_atc_tower():
    col = get_collection("ATC_Tower_Juanda")

    # Shared PBR Materials
    m_precast = make_mat(
        "ATC_Precast_Cream", color=hex_rgba("#ECE6D8"), roughness=0.78,
        color_tex="precast_concrete_color.png", normal_tex="precast_concrete_normal.png",
        normal_strength=0.45, rough_tex="precast_concrete_rough.png", uv_scale=(1.0, 1.0),
    )
    m_stucco = make_mat(
        "ATC_AOB_Stucco", color=hex_rgba("#DCD6C8"), roughness=0.84,
        color_tex="aob_stucco_color.png", uv_scale=(1.0, 1.0),
    )
    m_plinth = make_mat("ATC_Concrete_Plinth", color=hex_rgba("#9A9890"), roughness=0.90)
    m_terracotta = make_mat(
        "ATC_Terracotta_Roof", color=hex_rgba("#98563A"), roughness=0.78,
        color_tex="terracotta_tile_color.png", normal_tex="terracotta_tile_normal.png",
        normal_strength=0.85, rough_tex="terracotta_tile_rough.png", uv_scale=(1.0, 1.0),
    )
    m_ridge = make_mat("ATC_Terracotta_Ridge", color=hex_rgba("#763F29"), roughness=0.82)
    m_louver = make_mat("ATC_Dark_Louver", color=hex_rgba("#20242A"), metallic=0.45, roughness=0.48)
    m_seam = make_mat("ATC_Concrete_Seam", color=hex_rgba("#76726A"), roughness=0.88)
    m_mullion = make_mat("ATC_Mullion_Steel", color=hex_rgba("#1A1F26"), metallic=0.65, roughness=0.38)
    m_win_dark = make_mat("ATC_Window_Dark", color=hex_rgba("#0E1A22"), metallic=0.35, roughness=0.09, specular=0.85)
    m_yellow_vent = make_mat("ATC_Yellow_Vent", color=hex_rgba("#D8B43C"), metallic=0.12, roughness=0.48)
    m_pipe = make_mat("ATC_Pipe_White", color=hex_rgba("#E4E2DC"), roughness=0.45)
    m_red_cage = make_mat("ATC_Red_Cage", color=hex_rgba("#BC382E"), metallic=0.40, roughness=0.42)
    m_cab_glass = make_mat(
        "ATC_VCR_Glass", color=hex_rgba("#0D313F", a=0.36), metallic=0.14,
        roughness=0.04, alpha=0.36, blend=True, double_sided=True, specular=0.92,
    )
    m_white_rail = make_mat("ATC_White_Steel", color=hex_rgba("#F2F3F5"), metallic=0.35, roughness=0.36)
    m_sign = make_mat(
        "ATC_AirNav_Sign", color=(1, 1, 1, 1), roughness=0.32,
        color_tex="airnav_sign_basecolor.png", emission_tex="airnav_sign_basecolor.png",
        emission_strength=1.1,
    )
    m_smr_screen = make_mat(
        "ATC_SMR_Screen", color=(1, 1, 1, 1), roughness=0.18,
        color_tex="smr_radar_screen.png", emission_tex="smr_radar_screen.png",
        emission_strength=4.5,
    )
    m_scope_screen = make_mat(
        "ATC_Scope_Screen", color=(1, 1, 1, 1), roughness=0.18,
        color_tex="airnav_scope_screen.png", emission_tex="airnav_scope_screen.png",
        emission_strength=4.2,
    )
    m_cyan_strip = make_mat(
        "ATC_Cyan_Strip", color=hex_rgba("#18B8FF"), roughness=0.2,
        emission=hex_rgba("#18B8FF"), emission_strength=4.0,
    )
    m_red_lamp = make_mat(
        "ATC_Night_Lamp_Red", color=hex_rgba("#FF2A1A"), roughness=0.25,
        emission=hex_rgba("#FF2A1A"), emission_strength=8.0,
    )
    m_beacon_red = make_mat(
        "ATC_Beacon_Red", color=hex_rgba("#FF1E14"), roughness=0.15,
        emission=hex_rgba("#FF2018"), emission_strength=18.0,
    )
    m_beacon_green = make_mat(
        "ATC_Beacon_Green", color=hex_rgba("#22FF70"), roughness=0.08,
        emission=hex_rgba("#22FF70"), emission_strength=16.0,
    )
    m_beacon_white = make_mat(
        "ATC_Beacon_White", color=hex_rgba("#F4FAFF"), roughness=0.08,
        emission=hex_rgba("#F4FAFF"), emission_strength=18.0,
    )
    m_console = make_mat("ATC_Console_Dark", color=hex_rgba("#252B33"), metallic=0.25, roughness=0.50)
    m_interior_core = make_mat("ATC_Core_Wall", color=hex_rgba("#8A8E92"), roughness=0.78)
    m_interior_floor = make_mat("ATC_Interior_Floor", color=hex_rgba("#1E2228"), roughness=0.88)
    m_metal_mast = make_mat("ATC_Mast_Silver", color=hex_rgba("#BFC5CC"), metallic=0.78, roughness=0.30)

    # ------------------------------------------------------------------
    # 1A. ATC_AOB_Base (Z: 0.0 – 11.4 m)
    # ------------------------------------------------------------------
    bm = bmesh.new()
    # Indices: 0 stucco, 1 plinth, 2 win_dark, 3 yellow_vent, 4 pipe, 5 louver, 6 terracotta, 7 ridge, 8 precast
    aob_mats = [m_stucco, m_plinth, m_win_dark, m_yellow_vent, m_pipe, m_louver, m_terracotta, m_ridge, m_precast]

    # Concrete podium curb grounded strictly at Z = 0.000
    bm_add_box(bm, (0, 0, 0.25), (25.2, 19.2, 0.50), mat_index=1)
    # Central podium body (24 × 18 × 8.5 m -> top at 9.0 m)
    bm_add_box(bm, (0, 0, 4.75), (24.0, 18.0, 8.50), mat_index=0)
    # Parapet coping cap + subtle thin roof rail (03_Tower.jpg!)
    bm_add_box(bm, (0, 0, 9.10), (24.3, 18.3, 0.22), mat_index=8)
    for rx in (-11.7, 11.7):
        bm_add_cyl(bm, (rx, -8.8, 9.2), (rx, 8.8, 9.2), 0.04, segs=6, mat_index=5)
    bm_add_cyl(bm, (-11.7, -8.8, 9.48), (11.7, -8.8, 9.48), 0.035, segs=6, mat_index=5)
    for rx in range(-11, 12, 2):
        bm_add_cyl(bm, (rx, -8.8, 9.2), (rx, -8.8, 9.5), 0.025, segs=6, mat_index=5)

    # Airside (-Y) podium windows (upper floor, matching 03_Tower.jpg)
    for wx in (-9.6, -4.4, 0.0, 4.4, 9.6):
        bm_add_box(bm, (wx, -8.98, 6.95), (2.25, 0.28, 1.15), mat_index=5)
        bm_add_box(bm, (wx, -8.92, 6.95), (2.05, 0.16, 0.98), mat_index=2)
        # sill
        bm_add_box(bm, (wx, -9.12, 6.32), (2.38, 0.22, 0.10), mat_index=8)
    # Rear (+Y) podium windows
    for wx in (-8.5, -4.2, 4.2, 8.5):
        bm_add_box(bm, (wx, 8.95, 6.95), (2.15, 0.22, 1.10), mat_index=2)

    # Airside (-Y) lower ground entrance recessed glass lobby + steel canopy
    bm_add_box(bm, (0, -9.55, 2.75), (8.6, 1.50, 0.20), mat_index=8)
    bm_add_box(bm, (0, -8.96, 1.35), (6.4, 0.22, 2.40), mat_index=2)
    for mx in (-3.2, -1.6, 0.0, 1.6, 3.2):
        bm_add_box(bm, (mx, -9.05, 1.35), (0.10, 0.12, 2.42), mat_index=5)

    # Signature mustard-YELLOW HOODED UTILITY LOUVER VENTS + vertical downpipes (03_Tower.jpg!)
    for vx in (-11.2, -7.0, 7.0, 11.2):
        # Louver recess box
        bm_add_box(bm, (vx, -9.04, 6.95), (0.98, 0.18, 1.05), mat_index=5)
        # Slanted yellow hood awning
        hood_verts = bm_add_box(bm, (vx, -9.28, 7.02), (1.06, 0.56, 0.92), mat_index=3, rot_euler=(0.30, 0, 0))
        # Side cheek plates
        bm_add_box(bm, (vx - 0.50, -9.18, 6.95), (0.06, 0.42, 0.98), mat_index=3)
        bm_add_box(bm, (vx + 0.50, -9.18, 6.95), (0.06, 0.42, 0.98), mat_index=3)
        # White vertical PVC/steel downpipe beside outer vents
        if abs(vx) > 9.0:
            px = vx + (0.66 if vx > 0 else -0.66)
            bm_add_cyl(bm, (px, -9.14, 0.05), (px, -9.14, 7.80), 0.095, segs=10, mat_index=4)
            bm_add_cyl(bm, (px, -9.14, 7.80), (px, -8.85, 7.90), 0.095, segs=10, mat_index=4)

    # Subtle twin exterior security/utility bollards & concrete roof HVAC units on podium
    for hx in (-7.2, 7.2):
        bm_add_box(bm, (hx, 5.2, 9.75), (2.4, 1.6, 1.1), mat_index=4)
        bm_add_box(bm, (hx, 4.38, 9.75), (1.9, 0.1, 0.72), mat_index=5)
    # Cylindrical white rooftop water tank visible in 04_Tower.jpg!
    bm_add_cyl(bm, (-8.8, -4.8, 9.21), (-8.8, -4.8, 10.65), 0.72, segs=16, mat_index=4)
    bm_add_cyl(bm, (-8.8, -4.8, 10.65), (-8.8, -4.8, 10.95), 0.72, 0.25, segs=16, mat_index=4)

    # Apply UV before creating sloped hipped roofs (we preserve hipped roof custom tile UVs!)
    apply_box_uv(bm, scale=0.14)

    # Two Symmetric East / West Rectangular AOB Wings with terracotta hipped roofs (Z: 0.0 -> 11.4 m)
    for side in (-1, 1):
        wx_len = 16.5
        wy_len = 13.8
        cx = side * (12.0 + wx_len * 0.5 - 0.5)  # ±19.75 m (slight overlap into podium)
        cy = 0.2
        # Concrete plinth
        bm_add_box(bm, (cx, cy, 0.22), (wx_len + 0.6, wy_len + 0.6, 0.44), mat_index=1)
        # Ground floor wall (Z: 0.44 -> 3.60)
        bm_add_box(bm, (cx, cy, 2.02), (wx_len, wy_len, 3.16), mat_index=0)
        # Ground floor ribbon windows (-Y, +Y, outer end)
        for wy_s in (-1, 1):
            bm_add_box(bm, (cx, cy + wy_s * (wy_len * 0.5 - 0.05), 2.25), (wx_len - 2.6, 0.26, 1.45), mat_index=2)
            for mx in range(-6, 7, 2):
                bm_add_box(bm, (cx + mx, cy + wy_s * (wy_len * 0.5 + 0.04), 2.25), (0.09, 0.14, 1.48), mat_index=5)
        bm_add_box(bm, (cx + side * (wx_len * 0.5 - 0.05), cy, 2.25), (0.26, wy_len - 3.2, 1.45), mat_index=2)
        # Crisp projecting cream mid-floor fascia band (seen in 04_Tower.jpg!)
        bm_add_box(bm, (cx, cy, 3.92), (wx_len + 1.5, wy_len + 1.5, 0.72), mat_index=8)
        # Upper floor recessed wall (Z: 4.28 -> 6.35)
        bm_add_box(bm, (cx, cy, 5.31), (wx_len, wy_len, 2.07), mat_index=0)
        for wy_s in (-1, 1):
            bm_add_box(bm, (cx, cy + wy_s * (wy_len * 0.5 - 0.04), 5.35), (wx_len - 2.2, 0.26, 1.38), mat_index=2)
            for mx in range(-6, 7, 2):
                bm_add_box(bm, (cx + mx, cy + wy_s * (wy_len * 0.5 + 0.05), 5.35), (0.09, 0.14, 1.40), mat_index=5)
        bm_add_box(bm, (cx + side * (wx_len * 0.5 - 0.04), cy, 5.35), (0.26, wy_len - 2.6, 1.38), mat_index=2)
        for my in range(-4, 5, 2):
            bm_add_box(bm, (cx + side * (wx_len * 0.5 + 0.05), cy + my, 5.35), (0.14, 0.09, 1.40), mat_index=5)
        # Upper projecting cream eave fascia (Z: 6.35 -> 7.28)
        bm_add_box(bm, (cx, cy, 6.82), (wx_len + 1.7, wy_len + 1.7, 0.96), mat_index=8)
        # Dark recessed soffit lip
        bm_add_box(bm, (cx, cy, 7.36), (wx_len + 0.6, wy_len + 0.6, 0.16), mat_index=5)
        # Terracotta tiled hipped roof (Z: 7.42 -> 11.45 m)
        bm_add_hipped_roof(bm, cx, cy, 7.42, 11.45, wx_len + 0.5, wy_len + 0.5,
                           eave_overhang=1.15, mat_tile=6, mat_ridge=7)

    # Rear (+Y) terracotta hipped wing (authentic T-cross silhouette from sat_z19_atc_tower_aob.jpg)
    nw_x, nw_y = 15.8, 7.8
    bm_add_box(bm, (0, 12.2, 0.22), (nw_x + 0.5, nw_y + 0.5, 0.44), mat_index=1)
    bm_add_box(bm, (0, 12.2, 3.60), (nw_x, nw_y, 6.35), mat_index=0)
    bm_add_box(bm, (0, 12.2, 3.92), (nw_x + 1.3, nw_y + 1.3, 0.68), mat_index=8)
    bm_add_box(bm, (0, 12.2, 6.75), (nw_x + 1.5, nw_y + 1.5, 0.88), mat_index=8)
    bm_add_box(bm, (0, 16.06, 5.25), (nw_x - 3.0, 0.22, 1.32), mat_index=2)
    bm_add_hipped_roof(bm, 0, 12.2, 7.18, 10.45, nw_x + 0.4, nw_y + 0.4,
                       eave_overhang=1.0, mat_tile=6, mat_ridge=7)

    # Add AirNav blue fascia box frame onto AOB base (sign face added as exact-UV thin solid box below)
    bm_add_box(bm, (0, -9.08, 4.35), (12.15, 0.24, 2.34), mat_index=5)
    finalize_multi_obj("ATC_AOB_Base", bm, aob_mats, col, auto_uv=False)

    # Dedicated crisp UV-mapped AirNav Sign Face facing -Y airside!
    # Solid thin slab (front face at Y = -9.28, well clear of backing frame at -9.20!)
    # Facing -Y: viewer stands at (0, -25, 4.35) looking toward +Y -> left is -X, right is +X.
    bm_s = bmesh.new()
    sx_h, sz_h = 5.90, 1.09
    sy_front = -9.28
    sy_back = -9.18
    cz = 4.35
    vf0 = bm_s.verts.new((-sx_h, sy_front, cz - sz_h))  # bottom-left from front view
    vf1 = bm_s.verts.new((sx_h, sy_front, cz - sz_h))   # bottom-right
    vf2 = bm_s.verts.new((sx_h, sy_front, cz + sz_h))   # top-right
    vf3 = bm_s.verts.new((-sx_h, sy_front, cz + sz_h))  # top-left
    vb0 = bm_s.verts.new((-sx_h, sy_back, cz - sz_h))
    vb1 = bm_s.verts.new((sx_h, sy_back, cz - sz_h))
    vb2 = bm_s.verts.new((sx_h, sy_back, cz + sz_h))
    vb3 = bm_s.verts.new((-sx_h, sy_back, cz + sz_h))
    f_front = bm_s.faces.new((vf0, vf1, vf2, vf3))  # normal strictly -Y
    bm_s.faces.new((vb1, vb0, vb3, vb2))  # back +Y
    bm_s.faces.new((vf0, vb0, vb1, vf1))  # bottom
    bm_s.faces.new((vf3, vf2, vb2, vb3))  # top
    bm_s.faces.new((vb0, vf0, vf3, vb3))  # left
    bm_s.faces.new((vf1, vb1, vb2, vf2))  # right
    uv = bm_s.loops.layers.uv.verify()
    for f in bm_s.faces:
        for loop in f.loops:
            loop[uv].uv = (0.02, 0.02)
    for loop, coord in zip(f_front.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv].uv = coord
    new_mesh_obj("ATC_AirNav_Sign", bm_s, m_sign, col, auto_uv=False, recalc_normals=False)

    # ------------------------------------------------------------------
    # 1B. ATC_Shaft (Z: 9.0 – 46.0 m) — Regular Octagonal Precast Shaft
    # ------------------------------------------------------------------
    bm = bmesh.new()
    # Indices: 0 precast, 1 louver (dark groove interior), 2 win_dark, 3 seam
    shaft_mats = [m_precast, m_louver, m_win_dark, m_seam]
    a_shaft = 3.00  # 6.0 m across flats

    # Main solid octagonal shaft prism (Z: 9.0 -> 46.0 m)
    bm_add_frustum_oct(bm, 9.0, 46.0, a_shaft, a_shaft, cap_bottom=True, cap_top=True, mat_index=0)

    # 10 subtle architectural horizontal precast panel seam grooves (~3.45 m spacing)
    for k in range(10):
        sz = 12.2 + k * 3.45
        bm_add_hollow_oct_ring(bm, sz - 0.028, sz + 0.028, a_shaft - 0.04, a_shaft + 0.012, mat_index=3)

    # 4-slot dark vertical fluted louver grooves on cardinal front (-Y) and rear (+Y) faces (03_Tower.jpg!)
    slot_offsets = (-0.34, -0.115, 0.115, 0.34)
    for face_y in (-1, 1):
        for sx in slot_offsets:
            # Dark recessed shadow channel
            bm_add_box(bm, (sx, face_y * (a_shaft + 0.01), 27.5), (0.105, 0.09, 36.8), mat_index=1)
        # Raised cream vertical rib edges framing the 4 slots
        for rx in (-0.455, -0.228, 0.0, 0.228, 0.455):
            bm_add_box(bm, (rx, face_y * (a_shaft + 0.055), 27.5), (0.095, 0.07, 36.8), mat_index=0)

    # 11 stacked dark rectangular stairwell window slits on West (-X) and East (+X) faces (04_Tower.jpg!)
    for side_x in (-1, 1):
        for k in range(11):
            wz = 11.4 + k * 3.22
            # Placed slightly off-center (matching 04_Tower.jpg real rhythm!)
            wy = 0.72 if side_x == -1 else -0.72
            # Deep dark frame
            bm_add_box(bm, (side_x * (a_shaft + 0.005), wy, wz), (0.09, 0.56, 1.18), mat_index=1)
            # Reflective dark slit glass
            bm_add_box(bm, (side_x * (a_shaft + 0.03), wy, wz), (0.05, 0.44, 1.02), mat_index=2)
            # Subtle precast sill
            bm_add_box(bm, (side_x * (a_shaft + 0.06), wy, wz - 0.62), (0.12, 0.64, 0.08), mat_index=0)

    finalize_multi_obj("ATC_Shaft", bm, shaft_mats, col, uv_scale=0.14)

    # ------------------------------------------------------------------
    # 1C. ATC_Crown_Tiers (Z: 46.0 – 56.0 m) + Twin Red Exterior Cages
    # ------------------------------------------------------------------
    bm = bmesh.new()
    # Indices: 0 precast, 1 louver, 2 win_dark, 3 red_cage, 4 mullion, 5 white_steel
    crown_mats = [m_precast, m_louver, m_win_dark, m_red_cage, m_mullion, m_white_rail]

    # TIER 1 (46.0 – 51.4 m): Closed manifold solids so every soffit normal points strictly outward!
    bm_add_frustum_oct(bm, 46.0, 47.4, 3.00, 4.60, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_frustum_oct(bm, 47.4, 49.45, 4.60, 4.60, cap_bottom=True, cap_top=True, mat_index=0)
    # Subtle recessed dark panel slot on Tier 1 West/East faces (seen in 04_Tower.jpg!)
    for sx in (-1, 1):
        bm_add_box(bm, (sx * 4.61, 0.65, 48.35), (0.10, 0.56, 1.05), mat_index=1)
    # Recessed dark mechanical louver ring (49.45 – 50.90 m) — CLOSED manifold!
    bm_add_frustum_oct(bm, 49.45, 50.90, 4.28, 4.28, cap_bottom=True, cap_top=True, mat_index=1)
    # Horizontal louver slats + corner divider mullions on the dark band
    for lz in (49.68, 49.94, 50.20, 50.46, 50.72):
        bm_add_hollow_oct_ring(bm, lz - 0.04, lz + 0.04, 4.22, 4.38, mat_index=4)
    for i in range(8):
        ang = math.pi / 8.0 + i * math.pi / 4.0
        r = 4.36 / math.cos(math.pi / 8.0)
        bm_add_cyl(bm, (r * math.cos(ang), r * math.sin(ang), 49.42),
                   (r * math.cos(ang), r * math.sin(ang), 50.92), 0.11, segs=6, mat_index=4)
    # Underside soffit transition (50.90 – 51.40 m) — CLOSED manifold!
    bm_add_frustum_oct(bm, 50.90, 51.40, 4.28, 4.72, cap_bottom=True, cap_top=True, mat_index=0)

    # TIER 2 (51.4 – 54.4 m): Sub-cab equipment / rest floor + continuous dark ribbon window strip
    bm_add_frustum_oct(bm, 51.40, 52.35, 4.72, 5.32, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_frustum_oct(bm, 52.35, 53.30, 5.32, 5.32, cap_bottom=True, cap_top=True, mat_index=0)
    # Continuous recessed dark ribbon window strip (53.30 – 54.25 m) — CLOSED manifold!
    bm_add_frustum_oct(bm, 53.30, 54.25, 5.10, 5.10, cap_bottom=True, cap_top=True, mat_index=2)
    # Slim vertical window mullions (3 panes per octagonal face)
    for i in range(8):
        ang0 = math.pi / 8.0 + i * math.pi / 4.0
        ang1 = ang0 + math.pi / 4.0
        r = 5.13 / math.cos(math.pi / 8.0)
        p0 = Vector((r * math.cos(ang0), r * math.sin(ang0), 53.30))
        p1 = Vector((r * math.cos(ang1), r * math.sin(ang1), 53.30))
        for t in (0.0, 0.333, 0.667):
            p = p0.lerp(p1, t)
            bm_add_cyl(bm, p, p + Vector((0, 0, 0.96)), 0.065 if t > 0 else 0.11, segs=6, mat_index=4)

    # TIER 3 (54.25 – 56.0 m): Outer catwalk deck & parapet fascia (~12.2 m across flats)
    bm_add_frustum_oct(bm, 54.25, 54.88, 5.10, 6.12, cap_bottom=True, cap_top=True, mat_index=0)
    # Hollow parapet outer rim around recessed catwalk walkway (walkway floor at 54.88 m)
    bm_add_hollow_oct_ring(bm, 54.88, 55.95, 5.90, 6.12, mat_index=0)
    # Crisp coping cap + thin white perimeter safety handrail
    bm_add_hollow_oct_ring(bm, 55.95, 56.05, 5.86, 6.16, mat_index=5)
    for i in range(8):
        ang0 = math.pi / 8.0 + i * math.pi / 4.0
        ang1 = ang0 + math.pi / 4.0
        r = 6.02 / math.cos(math.pi / 8.0)
        p0 = Vector((r * math.cos(ang0), r * math.sin(ang0), 56.05))
        p1 = Vector((r * math.cos(ang1), r * math.sin(ang1), 56.05))
        bm_add_cyl(bm, p0 + Vector((0, 0, 0.42)), p1 + Vector((0, 0, 0.42)), 0.032, segs=6, mat_index=5)
        for t in (0.0, 0.25, 0.5, 0.75):
            ps = p0.lerp(p1, t)
            bm_add_cyl(bm, ps, ps + Vector((0, 0, 0.44)), 0.028, segs=6, mat_index=5)

    # Inner dark sill plinth supporting VCR glass
    bm_add_frustum_oct(bm, 54.88, 56.40, 4.92, 4.92, cap_bottom=False, cap_top=True, mat_index=4)

    # Twin Protruding RED-FRAMED Exterior Steel Maintenance Cages (#BC382E, iconic in 03_Tower.jpg!)
    # Positioned symmetrically on West (-X) and East (+X) faces!
    for side in (-1, 1):
        x_in = side * 5.96
        x_out = side * 7.22
        y_half = 1.05
        z_bot = 55.55
        z_mid = 56.60
        z_top = 57.62
        # Steel grating floor tray
        bm_add_box(bm, ((x_in + x_out) * 0.5, 0.0, z_bot), (1.30, y_half * 2.0, 0.11), mat_index=3)
        # Heavy outer floor & top rails
        corners_bot = [(x_in, -y_half, z_bot), (x_out, -y_half, z_bot), (x_out, y_half, z_bot), (x_in, y_half, z_bot)]
        corners_mid = [(x_in, -y_half, z_mid), (x_out, -y_half, z_mid), (x_out, y_half, z_mid), (x_in, y_half, z_mid)]
        corners_top = [(x_in, -y_half, z_top), (x_out, -y_half, z_top), (x_out, y_half, z_top), (x_in, y_half, z_top)]
        # Corner vertical posts
        for cb, ct in zip(corners_bot, corners_top):
            bm_add_cyl(bm, cb, ct, 0.055, segs=8, mat_index=3)
        # Horizontal perimeter frame bars
        for ring in (corners_bot, corners_mid, corners_top):
            for idx in range(4):
                bm_add_cyl(bm, ring[idx], ring[(idx + 1) % 4], 0.045, segs=6, mat_index=3)
        # Vertical lattice bars along outer & side faces
        for ly in (-0.70, -0.35, 0.0, 0.35, 0.70):
            bm_add_cyl(bm, (x_out, ly, z_bot), (x_out, ly, z_top), 0.028, segs=6, mat_index=3)
        for lx_t in (0.33, 0.66):
            lx = x_in + (x_out - x_in) * lx_t
            for ly in (-y_half, y_half):
                bm_add_cyl(bm, (lx, ly, z_bot), (lx, ly, z_top), 0.028, segs=6, mat_index=3)
        # Angled steel diagonal knee braces supporting cage down to Tier 3 soffit!
        for ly in (-y_half + 0.12, y_half - 0.12):
            bm_add_cyl(bm, (side * 5.75, ly, 54.62), (x_out - side * 0.12, ly, z_bot), 0.068, segs=8, mat_index=3)
        # Dark steel cross bar / gantry hook detail inside cage
        bm_add_box(bm, ((x_in + x_out) * 0.5, 0.0, z_top - 0.12), (1.15, 0.16, 0.12), mat_index=4)

    finalize_multi_obj("ATC_Crown_Tiers", bm, crown_mats, col, uv_scale=0.18)

    # ------------------------------------------------------------------
    # 1D. ATC_VCR_Cab (Z: 55.8 – 60.0 m) — 15° Outward Slant, 16 Panes + Interior!
    # ------------------------------------------------------------------
    # Glass apothems: true 15° slant! tan(15°) = 0.26795; dZ = 3.45 m -> dA = 0.924 m
    z_g0 = 56.38
    z_g1 = 59.83
    a_g0 = 4.88   # 9.76 m across flats
    a_g1 = a_g0 + (z_g1 - z_g0) * math.tan(math.radians(15.0))  # ~5.804 m -> 11.61 m across flats

    # Separate clean transparent glass object so BLENDED sorting is spotless in EEVEE & Three.js
    bm_glass = bmesh.new()
    bm_add_frustum_oct(bm_glass, z_g0, z_g1, a_g0, a_g1, cap_bottom=False, cap_top=False, mat_index=0)
    glass_obj = new_mesh_obj("ATC_VCR_Glass", bm_glass, m_cab_glass, col, smooth=False, uv_scale=0.25)

    # Structural mullions + VCR Interior
    bm = bmesh.new()
    # Indices: 0 mullion, 1 interior_core, 2 interior_floor, 3 console, 4 smr_screen, 5 scope_screen, 6 cyan_strip, 7 red_lamp
    cab_mats = [m_mullion, m_interior_core, m_interior_floor, m_console, m_smr_screen, m_scope_screen, m_cyan_strip, m_red_lamp]

    # Top & bottom steel glazing transoms
    bm_add_hollow_oct_ring(bm, z_g0 - 0.10, z_g0 + 0.08, a_g0 - 0.12, a_g0 + 0.08, mat_index=0)
    bm_add_hollow_oct_ring(bm, z_g1 - 0.08, z_g1 + 0.10, a_g1 - 0.14, a_g1 + 0.10, mat_index=0)

    # 8 thick angled corner columns + 8 slim mid-face mullions = 16 glass panes!
    r0_c = (a_g0 + 0.04) / math.cos(math.pi / 8.0)
    r1_c = (a_g1 + 0.04) / math.cos(math.pi / 8.0)
    for i in range(8):
        ang0 = math.pi / 8.0 + i * math.pi / 4.0
        ang1 = ang0 + math.pi / 4.0
        b0 = Vector((r0_c * math.cos(ang0), r0_c * math.sin(ang0), z_g0 - 0.05))
        t0 = Vector((r1_c * math.cos(ang0), r1_c * math.sin(ang0), z_g1 + 0.05))
        b1 = Vector((r0_c * math.cos(ang1), r0_c * math.sin(ang1), z_g0 - 0.05))
        t1 = Vector((r1_c * math.cos(ang1), r1_c * math.sin(ang1), z_g1 + 0.05))
        # Structural corner column
        bm_add_cyl(bm, b0, t0, 0.135, 0.135, segs=6, mat_index=0)
        # Center vertical mullion splitting each face into 2 panes (16 total!)
        bm_add_cyl(bm, b0.lerp(b1, 0.5), t0.lerp(t1, 0.5), 0.068, 0.068, segs=6, mat_index=0)

    # Interior floor & dark acoustic ceiling
    bm_add_frustum_oct(bm, 55.88, 56.38, 4.78, 4.78, cap_bottom=True, cap_top=True, mat_index=2)
    bm_add_frustum_oct(bm, 59.75, 59.95, 5.72, 5.72, cap_bottom=True, cap_top=True, mat_index=2)

    # Central octagonal lift/stair core (~2.8 m across flats -> apothem 1.40 m)
    bm_add_frustum_oct(bm, 56.38, 59.76, 1.40, 1.40, cap_bottom=True, cap_top=True, mat_index=1)
    # Dark elevator door on North side (+Y)
    bm_add_box(bm, (0, 1.42, 57.45), (1.15, 0.08, 2.05), mat_index=0)

    # Curved ATCO Console Ring facing -Y airside (GND / TWR / CLR arcs) + Supervisor/SMR facing +Y
    uv_layer = bm.loops.layers.uv.verify()

    def add_screen_quad(center, width, height, yaw_rad, pitch_rad, mat_idx):
        rot = Euler((pitch_rad, 0.0, yaw_rad), "XYZ").to_matrix()
        hw, hh = width * 0.5, height * 0.5
        local = [Vector((-hw, 0, -hh)), Vector((hw, 0, -hh)), Vector((hw, 0, hh)), Vector((-hw, 0, hh))]
        c = Vector(center)
        verts = [bm.verts.new(c + rot @ p) for p in local]
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        for loop, uv_c in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop[uv_layer].uv = uv_c

    def add_console_desk(ang_deg, radius=3.25, desk_w=1.85):
        ang = math.radians(ang_deg)
        cx, cy = radius * math.cos(ang), radius * math.sin(ang)
        yaw = ang + math.pi * 0.5  # local -Y faces outward
        # Desk base cabinet & cantilevered worktop
        bm_add_box(bm, (cx, cy, 56.82), (desk_w, 0.72, 0.88), mat_index=3, rot_euler=(0, 0, yaw))
        bm_add_box(bm, (cx, cy, 57.30), (desk_w + 0.12, 0.94, 0.09), mat_index=3, rot_euler=(0, 0, yaw))
        # Monitor hood backshell (facing outward so silhouettes show cleanly through cab glass)
        hood_c = (cx + math.cos(ang) * 0.28, cy + math.sin(ang) * 0.28, 57.68)
        bm_add_box(bm, hood_c, (desk_w * 0.92, 0.14, 0.62), mat_index=0, rot_euler=(0, 0, yaw))
        # Operator ergonomic chair behind desk
        ch_x, ch_y = (radius - 0.88) * math.cos(ang), (radius - 0.88) * math.sin(ang)
        bm_add_cyl(bm, (ch_x, ch_y, 56.38), (ch_x, ch_y, 56.88), 0.08, segs=8, mat_index=0)
        bm_add_box(bm, (ch_x, ch_y, 56.92), (0.50, 0.50, 0.09), mat_index=3, rot_euler=(0, 0, yaw))
        bm_add_box(bm, (ch_x - math.cos(ang) * 0.22, ch_y - math.sin(ang) * 0.22, 57.32),
                   (0.48, 0.10, 0.68), mat_index=3, rot_euler=(0, 0, yaw))
        # Glowing outward-visible status bar / overhead SMR repeater AND inward-facing main screens
        # Inward main SMR screen
        scr_in = (cx + math.cos(ang) * 0.18, cy + math.sin(ang) * 0.18, 57.68)
        add_screen_quad(scr_in, 0.72, 0.52, yaw + math.pi, -0.18, 4)  # SMR green!
        # Outward-facing subtle status repeater / glowing side monitor (so close-up exteriors clearly show glowing green SMR & cyan strips!)
        scr_out = (cx + math.cos(ang) * 0.37, cy + math.sin(ang) * 0.37, 57.68)
        add_screen_quad(scr_out, 0.82, 0.54, yaw, 0.15, 4 if ang_deg in (-90, -135, 90) else 5)
        # Cyan flight data strip beside it
        fl_c = Vector(scr_out) + Euler((0, 0, yaw), "XYZ").to_matrix() @ Vector((0.60, 0.01, -0.05))
        add_screen_quad(fl_c, 0.34, 0.42, yaw, 0.20, 6)
        # Red night-vision gooseneck lamp over desk!
        lamp_base = Vector((cx - math.sin(ang) * 0.65, cy + math.cos(ang) * 0.65, 57.35))
        lamp_tip = lamp_base + Vector((math.cos(ang) * 0.15, math.sin(ang) * 0.15, 0.44))
        bm_add_cyl(bm, lamp_base, lamp_tip, 0.022, segs=6, mat_index=0)
        bm_add_box(bm, lamp_tip, (0.14, 0.14, 0.09), mat_index=7, rot_euler=(0, 0, yaw))

    # Airside (-Y) arc: GND (-135°), TWR (-90°), CLR (-45°) + side repeaters (0°, 180°) + SUPV/SMR (+90°, +135°)
    for deg in (-135, -90, -45, -18, 18, 90, 135):
        add_console_desk(deg, radius=3.32, desk_w=1.82)

    # Also mount a crisp suspended ceiling-hung giant green SMR display facing -Y over TWR desk!
    add_screen_quad((0.0, 2.25, 58.65), 1.72, 1.05, 0.0, 0.12, 4)

    # Subtle compact red night-vision ceiling downlight accents along inner perimeter ring
    for i in range(8):
        ang = i * math.pi / 4.0
        px, py = 4.65 * math.cos(ang), 4.65 * math.sin(ang)
        bm_add_cyl(bm, (px, py, 59.66), (px, py, 59.75), 0.10, 0.08, segs=8, mat_index=0)
        bm_add_cyl(bm, (px, py, 59.62), (px, py, 59.66), 0.07, 0.07, segs=8, mat_index=7)

    cab_obj = finalize_multi_obj("ATC_VCR_Cab", bm, cab_mats, col, auto_uv=False)
    # Box-UV only non-screen faces would be nicer; keep screen faces clean by setting UVs above
    # (auto_uv=False preserves our exact [0,1] SMR/scope screen UVs!)
    glass_obj.parent = cab_obj

    # ------------------------------------------------------------------
    # 1E. ATC_Roof_Antennas (Z: 59.8 – 70.55 m; roof deck datum = 63.0 m)
    # ------------------------------------------------------------------
    bm = bmesh.new()
    # Indices: 0 precast, 1 louver/dark, 2 white_steel, 3 mast_silver, 4 beacon_red, 5 pipe_white
    roof_mats = [m_precast, m_louver, m_white_rail, m_metal_mast, m_beacon_red, m_pipe]

    # Overhanging dark soffit transition (59.8 – 60.25 m) — CLOSED manifold!
    bm_add_frustum_oct(bm, 59.80, 60.25, a_g1, 6.12, cap_bottom=True, cap_top=True, mat_index=1)
    # Sleek beveled cream concrete/ACP fascia (~12.6 m across flats -> apothem 6.32 m) — CLOSED manifold!
    bm_add_frustum_oct(bm, 60.25, 61.18, 6.12, 6.32, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_frustum_oct(bm, 61.18, 62.08, 6.32, 6.24, cap_bottom=True, cap_top=True, mat_index=0)
    # Recessed roof equipment plinth / upper deck stepping up to EXACT Z = 63.000 m!
    bm_add_frustum_oct(bm, 62.08, 63.00, 4.95, 4.95, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_hollow_oct_ring(bm, 62.08, 62.28, 5.95, 6.24, mat_index=0)

    # White perimeter steel safety guardrail around roof edge
    for i in range(8):
        ang0 = math.pi / 8.0 + i * math.pi / 4.0
        ang1 = ang0 + math.pi / 4.0
        r = 6.08 / math.cos(math.pi / 8.0)
        p0 = Vector((r * math.cos(ang0), r * math.sin(ang0), 62.28))
        p1 = Vector((r * math.cos(ang1), r * math.sin(ang1), 62.28))
        bm_add_cyl(bm, p0 + Vector((0, 0, 0.92)), p1 + Vector((0, 0, 0.92)), 0.036, segs=6, mat_index=2)
        bm_add_cyl(bm, p0 + Vector((0, 0, 0.46)), p1 + Vector((0, 0, 0.46)), 0.026, segs=6, mat_index=2)
        for t in (0.0, 0.333, 0.667):
            ps = p0.lerp(p1, t)
            bm_add_cyl(bm, ps, ps + Vector((0, 0, 0.94)), 0.032, segs=6, mat_index=2)

    # Aerodrome beacon fixed pedestal column rising from 63.0 -> 63.26 m at (0, 0)
    bm_add_cyl(bm, (0, 0, 62.98), (0, 0, 63.22), 0.34, 0.24, segs=12, mat_index=1)

    # Central tall VHF / lightning spire (tip ~70.5 m!) offset slightly +Y behind beacon yoke for zero collision
    sx, sy = 0.0, 1.38
    bm_add_cyl(bm, (sx, sy, 62.98), (sx, sy, 64.80), 0.16, 0.11, segs=10, mat_index=3)
    bm_add_cyl(bm, (sx, sy, 64.80), (sx, sy, 70.40), 0.085, 0.022, segs=10, mat_index=3)
    # Guy struts at spire base
    for gx, gy in ((-0.75, sy - 0.55), (0.75, sy - 0.55), (0.0, sy + 0.85)):
        bm_add_cyl(bm, (gx, gy, 63.0), (sx, sy, 64.65), 0.035, segs=6, mat_index=3)
    # Emissive red aviation obstruction light at spire tip (70.5 m!)
    bm_add_cyl(bm, (sx, sy, 70.36), (sx, sy, 70.58), 0.12, 0.08, segs=10, mat_index=4)
    # Secondary roof-edge red obstruction lights (visible right in 03_Tower.jpg!)
    for bx, by in ((0.0, -4.55), (-3.8, -3.1), (3.8, 3.1)):
        bm_add_cyl(bm, (bx, by, 63.0), (bx, by, 63.48), 0.045, segs=8, mat_index=1)
        bm_add_cyl(bm, (bx, by, 63.48), (bx, by, 63.70), 0.115, 0.085, segs=10, mat_index=4)

    # 8 Peripheral VHF/UHF Whip Antennas around roof deck
    for i in range(8):
        ang = i * math.pi / 4.0 + math.pi / 8.0
        ax, ay = 5.35 * math.cos(ang), 5.35 * math.sin(ang)
        h_ant = 3.2 + (i % 3) * 0.65
        bm_add_cyl(bm, (ax, ay, 62.08), (ax, ay, 63.0), 0.09, 0.06, segs=8, mat_index=1)
        bm_add_cyl(bm, (ax, ay, 63.0), (ax, ay, 63.0 + h_ant), 0.042, 0.015, segs=8, mat_index=5)
        if i % 2 == 0:
            # Tiny UHF dipole crossbar
            dx, dy = -math.sin(ang) * 0.35, math.cos(ang) * 0.35
            bm_add_cyl(bm, (ax - dx, ay - dy, 63.0 + h_ant * 0.62), (ax + dx, ay + dy, 63.0 + h_ant * 0.62), 0.02, segs=6, mat_index=3)

    # Small white parabolic microwave dish (seen on left edge of 03_Tower.jpg!)
    dx, dy, dz = -4.15, -1.65, 63.65
    bm_add_cyl(bm, (dx, dy, 62.98), (dx, dy, dz + 0.15), 0.08, segs=8, mat_index=1)
    # Dish bowl facing outward SW
    bm_add_cyl(bm, (dx, dy, dz), (dx - 0.32, dy - 0.28, dz + 0.06), 0.56, 0.52, segs=16, mat_index=5)
    bm_add_cyl(bm, (dx - 0.32, dy - 0.28, dz + 0.06), (dx - 0.62, dy - 0.52, dz + 0.12), 0.035, 0.05, segs=8, mat_index=3)

    # Rooftop HVAC condenser unit
    bm_add_box(bm, (2.6, 2.3, 63.48), (1.8, 1.3, 0.96), mat_index=5)
    bm_add_box(bm, (2.6, 1.63, 63.48), (1.3, 0.08, 0.62), mat_index=1)

    finalize_multi_obj("ATC_Roof_Antennas", bm, roof_mats, col, uv_scale=0.22, smooth_mats={4})

    # ------------------------------------------------------------------
    # 1F. Aerodrome_Beacon — SEPARATE ROTATING OBJECT centered at (0, 0, 63.4)
    # ------------------------------------------------------------------
    bm_b = bmesh.new()
    # Local origin = (0, 0, 63.4)! Twin opposing lens drums: Green (+X) & White (-X)!
    b_mats = [m_louver, m_beacon_green, m_beacon_white, m_metal_mast]
    # Central yoke / drum housing
    bm_add_box(bm_b, (0, 0, 0.0), (0.62, 0.44, 0.46), mat_index=0)
    bm_add_cyl(bm_b, (0, 0, -0.28), (0, 0, 0.28), 0.22, segs=12, mat_index=3)
    # Green lens drum (+X side)
    bm_add_cyl(bm_b, (0.26, 0, 0.04), (0.56, 0, 0.04), 0.24, 0.20, segs=16, mat_index=3)
    bm_add_cyl(bm_b, (0.54, 0, 0.04), (0.66, 0, 0.04), 0.20, 0.16, segs=16, mat_index=1)
    # White lens drum (-X side)
    bm_add_cyl(bm_b, (-0.26, 0, 0.04), (-0.56, 0, 0.04), 0.24, 0.20, segs=16, mat_index=3)
    bm_add_cyl(bm_b, (-0.54, 0, 0.04), (-0.66, 0, 0.04), 0.20, 0.16, segs=16, mat_index=2)
    finalize_multi_obj("Aerodrome_Beacon", bm_b, b_mats, col, origin=(0.0, 0.0, 63.4), smooth_mats={1, 2, 3})

    return col


# ---------------------------------------------------------------------------
# Asset 2: Gedung Radar (Flat Grey Ops Bldg + Red/White Lattice Tower + ASR/MSSR Scanner)
# ---------------------------------------------------------------------------
def build_gedung_radar():
    col = get_collection("Gedung_Radar")

    m_ops = make_mat(
        "GR_Ops_Concrete", color=hex_rgba("#8E9398"), roughness=0.84,
        color_tex="ops_concrete_color.png", uv_scale=(1.0, 1.0),
    )
    m_roof = make_mat(
        "GR_Roof_Membrane", color=hex_rgba("#5C6064"), roughness=0.90,
        color_tex="ops_roof_color.png", uv_scale=(1.0, 1.0),
    )
    m_plinth = make_mat("GR_Plinth", color=hex_rgba("#6E7275"), roughness=0.92)
    m_trim = make_mat("GR_Light_Trim", color=hex_rgba("#D6D8DA"), roughness=0.65)
    m_louver = make_mat("GR_Dark_Louver", color=hex_rgba("#22262C"), metallic=0.45, roughness=0.48)
    m_white = make_mat("GR_White_Cabinet", color=hex_rgba("#ECEFF2"), roughness=0.45, metallic=0.15)
    m_terra = make_mat(
        "GR_Terracotta", color=hex_rgba("#98563A"), roughness=0.80,
        color_tex="terracotta_tile_color.png", normal_tex="terracotta_tile_normal.png",
        normal_strength=0.75, uv_scale=(1.0, 1.0),
    )
    m_ridge = make_mat("GR_Terra_Ridge", color=hex_rgba("#763F29"), roughness=0.82)
    m_red = make_mat("GR_Lattice_Red", color=hex_rgba("#CC2922"), metallic=0.42, roughness=0.40)
    m_galv = make_mat("GR_Galv_Steel", color=hex_rgba("#AEB4BC"), metallic=0.78, roughness=0.35)
    m_beacon = make_mat(
        "GR_Beacon_Red", color=hex_rgba("#FF1E14"), roughness=0.15,
        emission=hex_rgba("#FF2018"), emission_strength=16.0,
    )
    m_fence = make_mat(
        "GR_Fence_Mesh", color=(0.8, 0.82, 0.84, 1.0), metallic=0.7, roughness=0.45,
        color_tex="fence_wire_alpha.png", blend=True, double_sided=True, uv_scale=(1.0, 1.0),
    )
    m_radar_dish = make_mat("GR_Radar_Dish_White", color=hex_rgba("#F1F4F7"), metallic=0.32, roughness=0.36)
    m_radar_accent = make_mat("GR_Radar_Orange_Trim", color=hex_rgba("#DC5426"), metallic=0.25, roughness=0.42)

    # ------------------------------------------------------------------
    # 2A. Radar_Building (34 × 28 × 7.5 m + fenced pad + white shelters)
    # ------------------------------------------------------------------
    bm = bmesh.new()
    # 0 ops, 1 roof, 2 plinth, 3 trim, 4 louver, 5 white, 6 terra, 7 ridge, 8 galv
    b_mats = [m_ops, m_roof, m_plinth, m_trim, m_louver, m_white, m_terra, m_ridge, m_galv]

    # Grounded concrete compound pad (strictly Z_min = 0.000!)
    bm_add_box(bm, (4.0, 0.0, 0.06), (48.0, 36.0, 0.12), mat_index=2)

    # Main technical ops block centered slightly west so lattice tower sits beside it on +X (matching sat_z19!)
    bx, by = -4.0, -1.0
    bw, bd, bh = 23.0, 19.0, 7.2
    bm_add_box(bm, (bx, by, 0.25), (bw + 0.6, bd + 0.6, 0.50), mat_index=2)
    bm_add_box(bm, (bx, by, 0.50 + (bh - 0.50) * 0.5), (bw, bd, bh - 0.50), mat_index=0)
    # Flat bitumen roof slab recessed inside low parapet wall (top 7.5 m)
    bm_add_box(bm, (bx, by, bh + 0.02), (bw - 0.9, bd - 0.9, 0.14), mat_index=1)
    for px_s in (-1, 1):
        bm_add_box(bm, (bx + px_s * (bw * 0.5 - 0.25), by, bh + 0.20), (0.50, bd, 0.62), mat_index=3)
    for py_s in (-1, 1):
        bm_add_box(bm, (bx, by + py_s * (bd * 0.5 - 0.25), bh + 0.20), (bw, 0.50, 0.62), mat_index=3)

    # Attached western single-story generator annex (matches sat_z19_gedung_radar.jpg!)
    bm_add_box(bm, (bx - 13.8, by - 1.5, 2.2), (5.2, 12.2, 4.4), mat_index=0)
    bm_add_box(bm, (bx - 13.8, by - 1.5, 4.48), (5.5, 12.5, 0.22), mat_index=1)
    bm_add_box(bm, (bx - 16.42, by - 1.5, 2.3), (0.16, 4.6, 2.3), mat_index=4)

    # Northern small entrance wing with terracotta hipped roof (matches sat_z19_gedung_radar.jpg!)
    bm_add_box(bm, (bx + 1.0, by + bd * 0.5 + 3.2, 2.25), (13.6, 6.4, 4.5), mat_index=0)
    bm_add_box(bm, (bx + 1.0, by + bd * 0.5 + 3.2, 4.62), (14.2, 7.0, 0.28), mat_index=3)
    apply_box_uv(bm, scale=0.14)
    bm_add_hipped_roof(bm, bx + 1.0, by + bd * 0.5 + 3.2, 4.76, 6.45, 7.2, 5.8,
                       eave_overhang=0.65, mat_tile=6, mat_ridge=7)

    # Airside/South (-Y) dark equipment louver doors & hoods
    for dx in (-7.5, -2.5, 3.0):
        bm_add_box(bm, (bx + dx, by - bd * 0.5 - 0.05, 1.55), (2.2, 0.20, 2.75), mat_index=4)
        bm_add_box(bm, (bx + dx, by - bd * 0.5 - 0.35, 3.00), (2.6, 0.65, 0.16), mat_index=3)
    # Upper exhaust louvers & cable tray
    for dx in (-9.0, -4.0, 1.0, 6.0):
        bm_add_box(bm, (bx + dx, by - bd * 0.5 - 0.04, 5.40), (2.0, 0.18, 1.15), mat_index=4)
    bm_add_box(bm, (bx + 11.55, by - 2.0, 1.6), (0.18, 5.0, 2.6), mat_index=4)

    # Rooftop AC condenser / chiller units + ductwork
    for ax in (-7.0, -3.5, 1.8):
        bm_add_box(bm, (bx + ax, by - 3.0, bh + 0.72), (2.2, 1.5, 1.3), mat_index=5)
        bm_add_box(bm, (bx + ax, by - 3.78, bh + 0.72), (1.7, 0.10, 0.90), mat_index=4)
        # Top fan ring
        bm_add_cyl(bm, (bx + ax, by - 3.0, bh + 1.38), (bx + ax, by - 3.0, bh + 1.48), 0.52, segs=12, mat_index=4)
    bm_add_box(bm, (bx - 2.0, by + 2.5, bh + 0.55), (10.5, 0.75, 0.65), mat_index=8)
    # Roof access hatch
    bm_add_box(bm, (bx + 8.0, by + 4.5, bh + 0.45), (1.5, 1.5, 0.75), mat_index=3)

    # 3 crisp white technical shelters / utility tanks south of building (visible in sat_z19!)
    for tx, ty, r_t, h_t in ((bx - 2.0, by - 13.0, 1.05, 2.4), (bx + 3.0, by - 13.2, 1.15, 2.1), (bx + 8.2, by - 13.0, 0.95, 2.0)):
        bm_add_cyl(bm, (tx, ty, 0.12), (tx, ty, h_t), r_t, segs=24, mat_index=5)
        bm_add_cyl(bm, (tx, ty, h_t), (tx, ty, h_t + 0.42), r_t, 0.35, segs=24, mat_index=5)
    # Small white cabinet beside tower base
    bm_add_box(bm, (11.6, -7.2, 1.35), (3.4, 2.2, 2.5), mat_index=5)
    bm_add_box(bm, (11.6, -8.32, 1.25), (1.2, 0.12, 1.9), mat_index=4)

    # Perimeter security fence steel posts & top/bottom rails around pad
    fx0, fx1, fy0, fy1 = -19.8, 27.8, -17.8, 17.8
    fz0, fz1 = 0.12, 2.45
    post_pts = []
    for x in range(-19, 28, 4):
        post_pts.append((float(x), fy0))
        post_pts.append((float(x), fy1))
    for y in range(-17, 18, 4):
        post_pts.append((fx0, float(y)))
        post_pts.append((fx1, float(y)))
    for px, py in post_pts:
        bm_add_cyl(bm, (px, py, fz0), (px, py, fz1), 0.048, segs=6, mat_index=8)
    for z_rail in (fz0 + 0.12, fz1 - 0.05):
        bm_add_cyl(bm, (fx0, fy0, z_rail), (fx1, fy0, z_rail), 0.036, segs=6, mat_index=8)
        bm_add_cyl(bm, (fx0, fy1, z_rail), (fx1, fy1, z_rail), 0.036, segs=6, mat_index=8)
        bm_add_cyl(bm, (fx0, fy0, z_rail), (fx0, fy1, z_rail), 0.036, segs=6, mat_index=8)
        bm_add_cyl(bm, (fx1, fy0, z_rail), (fx1, fy1, z_rail), 0.036, segs=6, mat_index=8)

    finalize_multi_obj("Radar_Building", bm, b_mats, col, auto_uv=False)

    # Chain-link translucent mesh fence panels
    bm_f = bmesh.new()
    uv_f = bm_f.loops.layers.uv.verify()
    panels = [
        ((fx0, fy0), (fx1, fy0), 14.0),
        ((fx1, fy0), (fx1, fy1), 10.0),
        ((fx1, fy1), (fx0, fy1), 14.0),
        ((fx0, fy1), (fx0, fy0), 10.0),
    ]
    for (x0, y0), (x1, y1), urep in panels:
        vs = [
            bm_f.verts.new((x0, y0, fz0 + 0.1)),
            bm_f.verts.new((x1, y1, fz0 + 0.1)),
            bm_f.verts.new((x1, y1, fz1 - 0.06)),
            bm_f.verts.new((x0, y0, fz1 - 0.06)),
        ]
        f = bm_f.faces.new(vs)
        for loop, uv_c in zip(f.loops, [(0, 0), (urep, 0), (urep, 0.9), (0, 0.9)]):
            loop[uv_f].uv = uv_c
    fence_obj = new_mesh_obj("Radar_Fence_Mesh", bm_f, m_fence, col, auto_uv=False)

    # ------------------------------------------------------------------
    # 2B. Radar_Lattice_Tower (26.0 m tall red-and-white painted steel lattice!)
    # ------------------------------------------------------------------
    tcx, tcy = 16.5, -2.5
    bm_t = bmesh.new()
    # 0 red, 1 white, 2 plinth, 3 galv, 4 beacon_red
    t_mats = [m_red, m_white, m_plinth, m_galv, m_beacon]

    n_bays = 8
    z_start = 0.70
    z_top = 26.0
    bay_h = (z_top - z_start) / n_bays
    hw_bot = 2.30
    hw_top = 1.05

    def half_w(z):
        t = (z - z_start) / (z_top - z_start)
        return hw_bot + (hw_top - hw_bot) * t

    def corner(z, sx, sy):
        hw = half_w(z)
        return Vector((tcx + sx * hw, tcy + sy * hw, z))

    # 4 concrete pier footings grounded at Z = 0.000
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        c0 = corner(z_start, sx, sy)
        bm_add_box(bm_t, (c0.x, c0.y, 0.42), (1.15, 1.15, 0.84), mat_index=2)

    # Alternating Red / White bays (Red at top for aviation visibility!)
    signs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for b in range(n_bays):
        za = z_start + b * bay_h
        zb = za + bay_h
        mi = 0 if (n_bays - 1 - b) % 2 == 0 else 1  # top bay RED, alternating down
        r_leg = 0.145 - (b / n_bays) * 0.045
        r_girt = 0.075 - (b / n_bays) * 0.015
        r_diag = 0.058 - (b / n_bays) * 0.010

        for idx in range(4):
            s0 = signs[idx]
            s1 = signs[(idx + 1) % 4]
            pa0 = corner(za, *s0)
            pb0 = corner(zb, *s0)
            pa1 = corner(za, *s1)
            pb1 = corner(zb, *s1)
            # Corner leg
            bm_add_cyl(bm_t, pa0, pb0, r_leg, r_leg * 0.94, segs=8, mat_index=mi)
            # Bottom & top horizontal girts
            if b == 0:
                bm_add_cyl(bm_t, pa0, pa1, r_girt, segs=6, mat_index=mi)
            bm_add_cyl(bm_t, pb0, pb1, r_girt, segs=6, mat_index=mi)
            # Crisp X-diagonal cross-bracing on every face!
            bm_add_cyl(bm_t, pa0, pb1, r_diag, segs=6, mat_index=mi)
            bm_add_cyl(bm_t, pa1, pb0, r_diag, segs=6, mat_index=mi)

    # Intermediate maintenance grating platform (mid-height) & top turret deck
    for zp, w_extra in ((z_start + 4 * bay_h, 0.35), (z_top - 0.55, 1.35)):
        pw = half_w(zp) * 2.0 + w_extra
        bm_add_box(bm_t, (tcx, tcy, zp), (pw, pw, 0.16), mat_index=3)
        rh = pw * 0.5 - 0.06
        pts = [(tcx - rh, tcy - rh, zp + 1.05), (tcx + rh, tcy - rh, zp + 1.05),
               (tcx + rh, tcy + rh, zp + 1.05), (tcx - rh, tcy + rh, zp + 1.05)]
        for idx in range(4):
            bm_add_cyl(bm_t, pts[idx], pts[(idx + 1) % 4], 0.036, segs=6, mat_index=0)
            bm_add_cyl(bm_t, (pts[idx][0], pts[idx][1], zp + 0.08), pts[idx], 0.036, segs=6, mat_index=0)
            mid_x = (pts[idx][0] + pts[(idx + 1) % 4][0]) * 0.5
            mid_y = (pts[idx][1] + pts[(idx + 1) % 4][1]) * 0.5
            bm_add_cyl(bm_t, (mid_x, mid_y, zp + 0.08), (mid_x, mid_y, zp + 1.05), 0.028, segs=6, mat_index=0)

    # Corner red obstruction beacons on top platform railing
    rw = half_w(z_top - 0.55) + 0.62
    for sx, sy in signs:
        bm_add_cyl(bm_t, (tcx + sx * rw, tcy + sy * rw, z_top + 0.50), (tcx + sx * rw, tcy + sy * rw, z_top + 0.72), 0.09, 0.07, segs=8, mat_index=4)

    # Central rotary turret pedestal (25.45 -> 26.80 m)
    bm_add_cyl(bm_t, (tcx, tcy, z_top - 0.55), (tcx, tcy, 26.80), 0.78, 0.56, segs=16, mat_index=1)
    bm_add_cyl(bm_t, (tcx, tcy, 26.55), (tcx, tcy, 26.82), 0.62, 0.62, segs=16, mat_index=3)

    # Vertical interior access ladder up the tower
    for s_l in (-0.26, 0.26):
        bm_add_cyl(bm_t, (tcx + s_l, tcy, 0.2), (tcx + s_l, tcy, z_top - 0.45), 0.032, segs=6, mat_index=3)
    for rz_i in range(0, 58):
        rz = 0.6 + rz_i * 0.43
        bm_add_cyl(bm_t, (tcx - 0.26, tcy, rz), (tcx + 0.26, tcy, rz), 0.018, segs=6, mat_index=3)

    finalize_multi_obj("Radar_Lattice_Tower", bm_t, t_mats, col, uv_scale=0.35, smooth_mats={4})

    # ------------------------------------------------------------------
    # 2C. Radar_Scanner — SEPARATE ROTATING OBJECT centered at (16.5, -2.5, 26.8)
    # ------------------------------------------------------------------
    bm_r = bmesh.new()
    # 0 radar_dish_white, 1 radar_orange, 2 galv, 3 louver, 4 beacon_red
    r_mats = [m_radar_dish, m_radar_accent, m_galv, m_louver, m_beacon]

    # Local origin = (0, 0, 0) corresponds to world pivot (16.5, -2.5, 26.8)
    bm_add_cyl(bm_r, (0, 0, 0.0), (0, 0, 0.68), 0.52, 0.42, segs=16, mat_index=3)
    bm_add_box(bm_r, (0, 0.15, 0.92), (1.35, 1.15, 0.52), mat_index=0)

    # Curved parabolic ASR primary radar dish (~5.6 m wide × 2.85 m tall, concave toward -Y!)
    nx_seg = 18
    nz_seg = 10
    w_dish = 5.60
    h_dish = 2.85
    z_base_d = 0.65
    grid = []
    for iz in range(nz_seg + 1):
        vz = iz / nz_seg
        z = z_base_d + vz * h_dish
        row = []
        for ix in range(nx_seg + 1):
            ux = (ix / nx_seg) * 2.0 - 1.0  # -1..+1
            x = ux * (w_dish * 0.5)
            # Elliptical top/bottom edge trim
            edge_curve = 1.0 - 0.14 * (ux * ux)
            zc = z_base_d + (vz - 0.5) * h_dish * edge_curve + h_dish * 0.5
            # Parabolic concave forward toward -Y
            y = 0.48 - 0.78 * (ux * ux) - 0.52 * ((vz - 0.45) * 2.0) ** 2 * 0.55
            row.append(bm_r.verts.new((x, y, zc)))
        grid.append(row)

    # Continuous authentic horizontal parabolic reflector bands + vertical truss ribs on ASR dish
    for iz in range(nz_seg):
        for ix in range(nx_seg):
            v00 = grid[iz][ix]
            v10 = grid[iz][ix + 1]
            v11 = grid[iz + 1][ix + 1]
            v01 = grid[iz + 1][ix]
            if iz % 2 == 0 or iz in (0, nz_seg - 1) or ix in (0, nx_seg - 1):
                f = bm_r.faces.new((v00, v10, v11, v01))
                f.material_index = 1 if ix in (0, nx_seg - 1) else 0
    # Horizontal stiffener ribs across dish front/back
    for iz in range(0, nz_seg + 1, 2):
        for ix in range(nx_seg):
            bm_add_cyl(bm_r, grid[iz][ix].co, grid[iz][ix + 1].co, 0.042, segs=6, mat_index=0)
    # Vertical truss ribs + rear depth struts
    for ix in range(0, nx_seg + 1, 3):
        for iz in range(nz_seg):
            bm_add_cyl(bm_r, grid[iz][ix].co, grid[iz + 1][ix].co, 0.040, segs=6, mat_index=2)
        if abs(ix - nx_seg // 2) <= 6:
            mid_v = grid[nz_seg // 2][ix].co
            bm_add_cyl(bm_r, mid_v, (0.0, 0.55, 0.98), 0.055, segs=6, mat_index=2)

    # Forward feed horn boom protruding toward -Y + orange feed box
    bm_add_cyl(bm_r, (0, 0.0, 0.85), (0, -2.55, 1.85), 0.075, 0.055, segs=8, mat_index=2)
    bm_add_cyl(bm_r, (-1.1, 0.0, 0.92), (0, -2.55, 1.85), 0.036, segs=6, mat_index=2)
    bm_add_cyl(bm_r, (1.1, 0.0, 0.92), (0, -2.55, 1.85), 0.036, segs=6, mat_index=2)
    bm_add_box(bm_r, (0, -2.62, 1.90), (0.58, 0.42, 0.46), mat_index=1)

    # Piggybacked MSSR wide linear phased-array bar mounted above ASR dish (7.6 × 1.25 m!)
    for sx in (-1.4, 0.0, 1.4):
        bm_add_cyl(bm_r, (sx, 0.35, 3.25), (sx, 0.25, 3.92), 0.055, segs=8, mat_index=2)
    bm_add_box(bm_r, (0, 0.20, 4.38), (7.60, 0.34, 1.08), mat_index=0)
    # Orange hazard tips on MSSR bar
    for sx in (-3.68, 3.68):
        bm_add_box(bm_r, (sx, 0.20, 4.38), (0.38, 0.38, 1.12), mat_index=1)
    # Dark front dipole array row
    bm_add_box(bm_r, (0, 0.01, 4.38), (6.95, 0.06, 0.62), mat_index=3)
    # Tiny red top warning beacon
    bm_add_cyl(bm_r, (0, 0.20, 4.92), (0, 0.20, 5.14), 0.08, 0.06, segs=8, mat_index=4)

    finalize_multi_obj("Radar_Scanner", bm_r, r_mats, col, origin=(tcx, tcy, 26.8), uv_scale=0.35, smooth_mats={4})
    return col


# ---------------------------------------------------------------------------
# Asset 3: South / Navy Secondary SMR Radar Tower (~26 m deck + spinning SMR_Bar)
# ---------------------------------------------------------------------------
def build_south_smr_tower():
    col = get_collection("South_SMR_Tower")

    m_body = make_mat("SMR_BlueGrey_Concrete", color=hex_rgba("#768695"), roughness=0.78,
                      color_tex="ops_concrete_color.png", uv_scale=(1.0, 1.0))
    m_dark_bg = make_mat("SMR_Dark_BlueGrey", color=hex_rgba("#384856"), metallic=0.35, roughness=0.48)
    m_plinth = make_mat("SMR_Plinth", color=hex_rgba("#646C74"), roughness=0.90)
    m_mullion = make_mat("SMR_Mullion", color=hex_rgba("#1A222A"), metallic=0.62, roughness=0.36)
    m_glass = make_mat(
        "SMR_Glass", color=hex_rgba("#122E3D", a=0.52), metallic=0.14,
        roughness=0.05, alpha=0.52, blend=True, double_sided=True, specular=0.88,
    )
    m_white = make_mat("SMR_White", color=hex_rgba("#EDF1F4"), metallic=0.25, roughness=0.34)
    m_rail = make_mat("SMR_Rail", color=hex_rgba("#C9D2DA"), metallic=0.62, roughness=0.38)
    m_beacon = make_mat(
        "SMR_Beacon_Red", color=hex_rgba("#FF1E14"), roughness=0.15,
        emission=hex_rgba("#FF2018"), emission_strength=16.0,
    )
    m_console_glow = make_mat(
        "SMR_Interior_Glow", color=hex_rgba("#22E87A"), roughness=0.2,
        emission=hex_rgba("#22E87A"), emission_strength=3.0,
    )

    bm = bmesh.new()
    # 0 body, 1 dark_bg, 2 plinth, 3 mullion, 4 white, 5 rail, 6 beacon, 7 glow
    s_mats = [m_body, m_dark_bg, m_plinth, m_mullion, m_white, m_rail, m_beacon, m_console_glow]

    # Lower square/chamfered base building pad grounded strictly at Z_min = 0.000
    bm_add_box(bm, (0, 0, 0.20), (10.6, 10.6, 0.40), mat_index=2)
    bm_add_box(bm, (0, 0, 2.40), (9.6, 9.6, 4.00), mat_index=0)
    bm_add_box(bm, (0, 0, 4.50), (10.1, 10.1, 0.28), mat_index=1)
    # Equipment door & louvers on -Y airside
    bm_add_box(bm, (-2.0, -4.84, 1.45), (1.8, 0.16, 2.3), mat_index=3)
    bm_add_box(bm, (2.2, -4.84, 2.65), (2.2, 0.16, 1.1), mat_index=1)

    # Octagonal blue-grey concrete/steel shaft (4.6 -> 19.2 m, ~4.8 m across flats)
    bm_add_frustum_oct(bm, 4.50, 19.20, 2.42, 2.42, cap_bottom=True, cap_top=True, mat_index=0)
    # Panel seam bands (slim architectural reveals)
    for k in range(5):
        z = 7.4 + k * 2.85
        bm_add_hollow_oct_ring(bm, z - 0.025, z + 0.025, 2.38, 2.45, mat_index=1)
    # Vertical corner steel ribs
    for i in range(8):
        ang = math.pi / 8.0 + i * math.pi / 4.0
        r = 2.44 / math.cos(math.pi / 8.0)
        bm_add_cyl(bm, (r * math.cos(ang), r * math.sin(ang), 4.6),
                   (r * math.cos(ang), r * math.sin(ang), 19.2), 0.08, segs=6, mat_index=1)
    # Narrow stairwell windows on -X / +X
    for sx in (-1, 1):
        for k in range(5):
            bm_add_box(bm, (sx * 2.43, 0.0, 6.8 + k * 2.75), (0.08, 0.56, 1.05), mat_index=3)

    # Upper corbel flare + mechanical louver tier (19.2 – 21.4 m) — CLOSED manifolds!
    bm_add_frustum_oct(bm, 19.20, 20.15, 2.42, 3.85, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_frustum_oct(bm, 20.15, 21.25, 3.85, 3.85, cap_bottom=True, cap_top=True, mat_index=1)

    # Outer catwalk gallery deck (21.25 – 22.0 m, ~9.2 m across flats -> a = 4.60 m)
    bm_add_frustum_oct(bm, 21.25, 21.85, 3.85, 4.62, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_hollow_oct_ring(bm, 21.85, 22.08, 4.46, 4.64, mat_index=1)
    # Catwalk open steel perimeter safety guardrail
    for i in range(8):
        ang0 = math.pi / 8.0 + i * math.pi / 4.0
        ang1 = ang0 + math.pi / 4.0
        r = 4.56 / math.cos(math.pi / 8.0)
        p0 = Vector((r * math.cos(ang0), r * math.sin(ang0), 22.08))
        p1 = Vector((r * math.cos(ang1), r * math.sin(ang1), 22.08))
        bm_add_cyl(bm, p0 + Vector((0, 0, 1.00)), p1 + Vector((0, 0, 1.00)), 0.036, segs=6, mat_index=5)
        bm_add_cyl(bm, p0 + Vector((0, 0, 0.50)), p1 + Vector((0, 0, 0.50)), 0.025, segs=6, mat_index=5)
        for t in (0.0, 0.33, 0.67):
            ps = p0.lerp(p1, t)
            bm_add_cyl(bm, ps, ps + Vector((0, 0, 1.02)), 0.032, segs=6, mat_index=5)

    # Slanted glass cab sill, mullions, interior core & glowing radar console
    bm_add_frustum_oct(bm, 21.85, 22.35, 3.45, 3.45, cap_bottom=False, cap_top=True, mat_index=1)
    z_g0, z_g1 = 22.35, 24.85
    a_g0 = 3.40
    a_g1 = a_g0 + (z_g1 - z_g0) * math.tan(math.radians(13.5))  # ~4.00 m
    bm_add_hollow_oct_ring(bm, z_g0 - 0.08, z_g0 + 0.06, a_g0 - 0.12, a_g0 + 0.08, mat_index=3)
    bm_add_hollow_oct_ring(bm, z_g1 - 0.06, z_g1 + 0.08, a_g1 - 0.12, a_g1 + 0.08, mat_index=3)
    r0_c = (a_g0 + 0.04) / math.cos(math.pi / 8.0)
    r1_c = (a_g1 + 0.04) / math.cos(math.pi / 8.0)
    for i in range(8):
        ang0 = math.pi / 8.0 + i * math.pi / 4.0
        ang1 = ang0 + math.pi / 4.0
        b0 = Vector((r0_c * math.cos(ang0), r0_c * math.sin(ang0), z_g0))
        t0 = Vector((r1_c * math.cos(ang0), r1_c * math.sin(ang0), z_g1))
        b1 = Vector((r0_c * math.cos(ang1), r0_c * math.sin(ang1), z_g0))
        t1 = Vector((r1_c * math.cos(ang1), r1_c * math.sin(ang1), z_g1))
        bm_add_cyl(bm, b0, t0, 0.10, segs=6, mat_index=3)
        bm_add_cyl(bm, b0.lerp(b1, 0.5), t0.lerp(t1, 0.5), 0.055, segs=6, mat_index=3)

    # Interior small core & desk
    bm_add_frustum_oct(bm, 22.35, 24.85, 1.05, 1.05, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_box(bm, (0, -2.1, 22.85), (2.4, 0.72, 0.85), mat_index=3)
    bm_add_box(bm, (0, -2.42, 23.45), (1.05, 0.08, 0.48), mat_index=7)

    # Overhanging flat blue-grey roof fascia & deck (24.85 – 26.00 m) — CLOSED manifolds!
    bm_add_frustum_oct(bm, 24.85, 25.15, a_g1, 4.30, cap_bottom=True, cap_top=True, mat_index=1)
    bm_add_frustum_oct(bm, 25.15, 26.00, 4.30, 4.22, cap_bottom=True, cap_top=True, mat_index=0)
    bm_add_hollow_oct_ring(bm, 25.95, 26.15, 4.02, 4.24, mat_index=1)
    # Roof whip antenna & red obstruction light (matches 15_PK_LEI_SUB.jpg!)
    bm_add_cyl(bm, (2.6, 1.4, 26.0), (2.6, 1.4, 30.2), 0.045, 0.018, segs=8, mat_index=5)
    bm_add_cyl(bm, (2.6, 1.4, 30.18), (2.6, 1.4, 30.38), 0.09, 0.07, segs=8, mat_index=6)
    bm_add_cyl(bm, (-2.8, -1.8, 26.0), (-2.8, -1.8, 28.4), 0.036, 0.016, segs=8, mat_index=4)

    # Central SMR radar mounting pedestal (26.0 -> 27.3 m)
    bm_add_cyl(bm, (0, 0, 26.0), (0, 0, 27.05), 0.62, 0.42, segs=12, mat_index=1)
    bm_add_cyl(bm, (0, 0, 27.05), (0, 0, 27.30), 0.36, 0.36, segs=12, mat_index=5)

    body_obj = finalize_multi_obj("SMR_Tower_Body", bm, s_mats, col, uv_scale=0.20, smooth_mats={6})

    # Slanted glass shell
    bm_g = bmesh.new()
    bm_add_frustum_oct(bm_g, z_g0, z_g1, a_g0, a_g1, cap_bottom=False, cap_top=False, mat_index=0)
    g_obj = new_mesh_obj("SMR_Tower_Glass", bm_g, m_glass, col, uv_scale=0.25)
    g_obj.parent = body_obj

    # ------------------------------------------------------------------
    # 3B. SMR_Bar — SEPARATE ROTATING OBJECT centered at (0.0, 0.0, 27.3)
    # ------------------------------------------------------------------
    bm_bar = bmesh.new()
    bar_mats = [m_white, m_dark_bg, m_beacon]
    # Drive gearbox collar
    bm_add_cyl(bm_bar, (0, 0, 0.0), (0, 0, 0.45), 0.36, 0.30, segs=16, mat_index=1)
    # Support yoke
    bm_add_box(bm_bar, (0, 0, 0.62), (1.35, 0.56, 0.36), mat_index=1)
    # Wide rectangular white/grey SMR scanner bar (~5.8 m wide × 0.88 m tall × 0.62 m deep)
    bm_add_box(bm_bar, (0, 0, 1.12), (5.20, 0.62, 0.86), mat_index=0)
    # Rounded aerodynamic end caps
    for sx in (-2.60, 2.60):
        bm_add_cyl(bm_bar, (sx, 0, 0.69), (sx, 0, 1.55), 0.31, 0.31, segs=12, mat_index=0)
    # Dark slotted-waveguide radiator front aperture strip (-Y face)
    bm_add_box(bm_bar, (0, -0.32, 1.12), (4.85, 0.06, 0.38), mat_index=1)
    # Top stiffening rib & tiny red beacon
    bm_add_box(bm_bar, (0, 0, 1.57), (4.60, 0.24, 0.07), mat_index=1)
    bm_add_cyl(bm_bar, (0, 0, 1.60), (0, 0, 1.78), 0.08, 0.06, segs=8, mat_index=2)
    finalize_multi_obj("SMR_Bar", bm_bar, bar_mats, col, origin=(0.0, 0.0, 27.3), smooth_mats={0, 2})

    return col


# ---------------------------------------------------------------------------
# Studio Lighting, Sky Backdrop & Camera Rendering (BLENDER_EEVEE)
# ---------------------------------------------------------------------------
def setup_studio_render(engine_name="BLENDER_EEVEE"):
    scene = bpy.context.scene
    scene.render.engine = engine_name
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 64
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [
        e.identifier for e in scene.view_settings.bl_rna.properties["look"].enum_items
    ] else "None"
    scene.view_settings.exposure = -0.35

    # Crisp tropical Surabaya blue-sky gradient world
    world = bpy.data.worlds.new("StudioSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.95
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.42, 0.56, 0.72, 1.0)
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = (0.14, 0.34, 0.64, 1.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm afternoon sun from SW (-X, -Y) casting crisp architectural shadows matching 03/04_Tower.jpg!
    light_col = get_collection("_StudioLights")
    sun_data = bpy.data.lights.new("KeySun", type="SUN")
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.95, 0.87)
    sun_data.angle = math.radians(1.2)
    sun = bpy.data.objects.new("KeySun", sun_data)
    sun.rotation_euler = Euler((math.radians(52), 0.0, math.radians(-38)), "XYZ")
    light_col.objects.link(sun)

    # Cool sky fill from SE/back-right so shadow facets keep rich precast detail
    fill_data = bpy.data.lights.new("SkyFill", type="SUN")
    fill_data.energy = 1.05
    fill_data.color = (0.76, 0.87, 1.0)
    fill_data.use_shadow = False
    fill = bpy.data.objects.new("SkyFill", fill_data)
    fill.rotation_euler = Euler((math.radians(66), 0.0, math.radians(128)), "XYZ")
    light_col.objects.link(fill)

    # Subtle ground disc purely for studio renders (never exported!)
    bm_g = bmesh.new()
    bm_add_cyl(bm_g, (0, 0, -0.05), (0, 0, -0.004), 220.0, segs=48)
    m_gnd = make_mat("Studio_Ground", color=hex_rgba("#5E6659"), roughness=0.95)
    gnd = new_mesh_obj("_StudioGround", bm_g, m_gnd, light_col, auto_uv=False)
    return light_col


def render_view(out_path, cam_pos, target_pos, lens=42, res=(1200, 1400)):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("TempCam")
    cam_data.lens = lens
    cam_data.clip_end = 1000.0
    cam = bpy.data.objects.new("TempCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector(cam_pos)
    direction = Vector(target_pos) - Vector(cam_pos)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    print(f"[rendered] {out_path}")


# ---------------------------------------------------------------------------
# Export & GLB Inspection
# ---------------------------------------------------------------------------
def set_collection_visible(col, visible):
    col.hide_render = not visible
    col.hide_viewport = not visible
    for obj in col.objects:
        obj.hide_render = not visible
        obj.hide_viewport = not visible


def export_collection_glb(col, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.objects:
        if obj.type == "MESH":
            obj.hide_viewport = False
            obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_image_format="AUTO",
    )
    print(f"[exported] {filepath} ({os.path.getsize(filepath):,} bytes)")


def inspect_glb_stats(glb_path, blender_col):
    # World bbox & tris from Blender collection
    deps = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    tris = 0
    for obj in blender_col.objects:
        if obj.type != "MESH":
            continue
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        eo.to_mesh_clear()
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    # Parse GLB JSON chunk for node pivot verification & image count
    with open(glb_path, "rb") as f:
        magic, ver, length = struct.unpack("<4sII", f.read(12))
        clen, ctype = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(clen).decode("utf-8"))
    nodes_info = {n.get("name"): n.get("translation", [0, 0, 0]) for n in gltf.get("nodes", [])}
    return {
        "file": os.path.basename(glb_path),
        "bytes": os.path.getsize(glb_path),
        "tris": tris,
        "bbox_blender_xyz": [
            [round(min(xs), 3), round(max(xs), 3)],
            [round(min(ys), 3), round(max(ys), 3)],
            [round(min(zs), 3), round(max(zs), 3)],
        ],
        "dims_xyz": [
            round(max(xs) - min(xs), 2),
            round(max(ys) - min(ys), 2),
            round(max(zs) - min(zs), 2),
        ],
        "images_embedded": len(gltf.get("images", [])),
        "materials": len(gltf.get("materials", [])),
        "nodes_gltf_yup": nodes_info,
    }


def main():
    ensure_textures()
    clear_scene()

    atc_col = build_atc_tower()
    gr_col = build_gedung_radar()
    smr_col = build_south_smr_tower()

    # Export GLBs cleanly (before adding studio ground/lights)
    atc_glb = os.path.join(OUT_DIR, "atc_tower_juanda.glb")
    gr_glb = os.path.join(OUT_DIR, "gedung_radar.glb")
    smr_glb = os.path.join(OUT_DIR, "south_smr_tower.glb")

    export_collection_glb(atc_col, atc_glb)
    export_collection_glb(gr_col, gr_glb)
    export_collection_glb(smr_col, smr_glb)

    stats = {
        "atc_tower_juanda": inspect_glb_stats(atc_glb, atc_col),
        "gedung_radar": inspect_glb_stats(gr_glb, gr_col),
        "south_smr_tower": inspect_glb_stats(smr_glb, smr_col),
    }
    print("[STATS_JSON]", json.dumps(stats, indent=2))

    # Studio Verification Renders (BLENDER_EEVEE)
    setup_studio_render("BLENDER_EEVEE")

    # 1–3: ATC Tower views
    set_collection_visible(atc_col, True)
    set_collection_visible(gr_col, False)
    set_collection_visible(smr_col, False)

    # Full airside 3/4 view showing AOB wings, yellow vents, AirNav sign, 4-slot flutes, red cages, crown
    render_view(
        os.path.join(RENDER_DIR, "atc_full.png"),
        cam_pos=(-14.0, -98.0, 17.5),
        target_pos=(0.0, 0.0, 31.5),
        lens=35,
        res=(1100, 1450),
    )
    # Cab close-up showing 15° slanted 16-pane glass, interior SMR radar, twin red cages, beacon, closed fascia
    render_view(
        os.path.join(RENDER_DIR, "atc_cab_closeup.png"),
        cam_pos=(-9.8, -28.5, 61.5),
        target_pos=(0.0, 0.0, 59.8),
        lens=42,
        res=(1400, 1050),
    )
    # West side profile matching 04_Tower.jpg (11 stairwell slits, terracotta hipped wings, crown!)
    render_view(
        os.path.join(RENDER_DIR, "atc_side.png"),
        cam_pos=(-105.0, -12.0, 25.0),
        target_pos=(0.0, 0.0, 33.5),
        lens=38,
        res=(1050, 1400),
    )

    # Extra scratch render of AirNav sign & AOB front close-up to verify spelling/orientation
    render_view(
        os.path.join(os.path.dirname(SCRATCH_SMR_RENDER), "atc_sign_check.png"),
        cam_pos=(0.0, -28.0, 5.2),
        target_pos=(0.0, -9.2, 4.8),
        lens=42,
        res=(1280, 640),
    )

    # 4: Gedung Radar showcase (ops building + terracotta porch + white shelters + fence + lattice tower + dish)
    set_collection_visible(atc_col, False)
    set_collection_visible(gr_col, True)
    set_collection_visible(smr_col, False)
    render_view(
        os.path.join(RENDER_DIR, "gedung_radar.png"),
        cam_pos=(10.0, -64.0, 22.0),
        target_pos=(3.5, -1.0, 11.5),
        lens=35,
        res=(1400, 1000),
    )

    # Extra scratch render to visually verify South SMR Radar Tower before reporting back
    os.makedirs(os.path.dirname(SCRATCH_SMR_RENDER), exist_ok=True)
    set_collection_visible(atc_col, False)
    set_collection_visible(gr_col, False)
    set_collection_visible(smr_col, True)
    render_view(
        SCRATCH_SMR_RENDER,
        cam_pos=(-16.0, -48.0, 13.0),
        target_pos=(0.0, 0.0, 16.0),
        lens=40,
        res=(1000, 1200),
    )

    print("[DONE] All GLBs and renders generated.")


if __name__ == "__main__":
    main()
