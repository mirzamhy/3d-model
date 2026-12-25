r"""
Gedung Rektorat / Kantor Manajemen Universitas Airlangga (Kampus MERR-C, Surabaya)
VERSI V2 — HIGH-DETAIL ARCHITECTURAL PBR OVERHAUL (2025-2026)

Diaudit 1:1 terhadap 18 foto drone/ground 1920x1080 (2025-2026) + foto referensi pengguna +
library PBR & asset `models/kota/glb_v2/`:
  - Tekstur PBR custom 1024x1024 (diffuse + normal + roughness + AO crevice):
      * Genteng cokelat-marun tua bergelombang (terkalibrasi AgX, bukan salmon-pink)
      * Marmer Grigio Carnico abu-hitam berurat putih (pedestal bendera, planter, architrave pintu)
      * Paving wajik 45° plaza (abu + nat krem + node sudut) + ubin granit krem 80x80 cm
      * Ornamen kompas bintang 8-penjuru UV-mapped + rumput sintetis emerald rapat
      * Plester halus berbutir dengan AO crevice + kaca reflektif ber-interior backing
  - Arsitektur 1:1:
      * Soffit bawah atap & tritisan PUTIH bersih — lis BIRU UNAIR hanya di tepi fascia vertikal!
      * Serambi lantai 1 dengan 2 kolom sudut depan + kolom sudut dalam + pilaster dinding,
        plafon coffered dengan LED cove hangat 3000K + 10 downlight, architrave marmer gelap,
        pintu ganda French 3x4 + transom logo UNAIR frosted/etched, sidelight 2x7 & jendela 6x7
      * Balustrade baluster beton klasik (lathe vase-profile) di balkon L2, parapet sayap, & tepi serambi sayap
      * Medali perunggu 3D ber-bezel + logo resmi UNAIR + huruf 3D tembaga-emas "UNIVERSITAS AIRLANGGA"
      * 2 lampu taman klasik Victorian 4-bola berlengan S-curve + pot tanaman hias
      * Lantai 2 (H2=4.75m, tidak terpotong balustrade!) + Lantai 3 kaca catur biru-putih presisi
      * Fasad samping (Barat & Timur) bertingkat lengkap dengan balkon samping & tritisan keliling
      * Atap Joglo 4 jurai diagonal menerus + galeri louver 44 bilah rapat + AC + mustaka piramida putih sejajar
      * Massa belakang Balairung/Auditorium beratap limasan marun + jendela clerestory & tritisan samping
      * 17 Bendera kain 3D 18x12 smooth + animasi angin looping 60 frame (Shape Keys glTF)
      * Pohon peneduh detail `models/kota/glb_v2/alam/pohon_peneduh_detail.glb` + semak daun 3D di planter
"""
import math
import sys
from pathlib import Path
import numpy as np

THIS_FILE = Path(__file__).resolve()
OUT_DIR = THIS_FILE.parent
UNAIR_DIR = THIS_FILE.parents[2]
TEX_DIR = UNAIR_DIR / "textures" / "rektorat"
REPO_DIR = THIS_FILE.parents[3]
KOTA_LIB = REPO_DIR / "models" / "kota" / "lib"
GLB_V2_DIR = REPO_DIR / "models" / "kota" / "glb_v2"
sys.path.insert(0, str(KOTA_LIB))

import bpy  # noqa: E402
import bmesh  # noqa: E402
import kit  # noqa: E402
from bangunan import *  # noqa: E402,F403


def _srgb_to_lin(hx: str):
    r = int(hx[1:3], 16) / 255.0
    g = int(hx[3:5], 16) / 255.0
    b = int(hx[5:7], 16) / 255.0
    f = lambda c: ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    return (f(r), f(g), f(b), 1.0)


def buat_pbr_custom(
    nama: str,
    diff_path: Path = None,
    norm_path: Path = None,
    rough_path: Path = None,
    tint_hex: str = "#ffffff",
    rough_val: float = 0.5,
    metallic: float = 0.0,
    coat: float = 0.0,
    norm_strength: float = 0.65,
    ubin: float = 2.0,
    ao_mix: float = 0.0,
    ao_dist: float = 0.65,
    emission_hex: str = None,
    emission_strength: float = 0.0,
    dua_sisi: bool = False,
):
    """Create rich Blender 5.2 PBR material with packed textures + optional AO grime & register into kit."""
    mat = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_val
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = _srgb_to_lin(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.use_backface_culling = not dua_sisi

    # Shared UV mapping
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    sc = 1.0 / max(ubin, 1e-4)
    mp.inputs["Scale"].default_value = (sc, sc, sc)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Base color chain
    if diff_path and diff_path.exists():
        img_d = bpy.data.images.load(str(diff_path), check_existing=True)
        img_d.pack()
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = img_d
        nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
        col_out = tex_d.outputs["Color"]
        if tint_hex.lower() != "#ffffff":
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = 'RGBA'
            mul.blend_type = 'MULTIPLY'
            mul.inputs["Factor"].default_value = 1.0
            mul.inputs["B"].default_value = _srgb_to_lin(tint_hex)
            nt.links.new(col_out, mul.inputs["A"])
            col_out = mul.outputs["Result"]
    else:
        col_node = nt.nodes.new("ShaderNodeRGB")
        col_node.outputs["Color"].default_value = _srgb_to_lin(tint_hex)
        col_out = col_node.outputs["Color"]

    # Optional Ambient Occlusion crevice grime for architectural realism
    if ao_mix > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.48, 0.46, 0.44, 1.0)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.inputs["Factor"].default_value = ao_mix
        nt.links.new(col_out, mix_ao.inputs["A"])
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["B"])
        col_out = mix_ao.outputs["Result"]

    nt.links.new(col_out, bsdf.inputs["Base Color"])

    # Roughness map
    if rough_path and rough_path.exists():
        img_r = bpy.data.images.load(str(rough_path), check_existing=True)
        img_r.colorspace_settings.name = 'Non-Color'
        img_r.pack()
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = img_r
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    # Normal map
    if norm_path and norm_path.exists():
        img_n = bpy.data.images.load(str(norm_path), check_existing=True)
        img_n.colorspace_settings.name = 'Non-Color'
        img_n.pack()
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = norm_strength
        nt.links.new(tex_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    # Register in kit cache so Geo() can use this material by name!
    if hasattr(kit, "_MAT"):
        kit._MAT[nama] = mat
    return mat


def daftar_material_rektorat():
    """Register all high-res custom PBR materials after kit.bersih()."""
    # Register fallback kit materials first, then override with rich custom PBR materials
    for nm, hx, rgh in [
        ("REK_Putih", "#f3f2ec", 0.80),
        ("REK_Putih_Krem", "#e8e3d8", 0.82),
        ("REK_Marmer_Grigio", "#3c4046", 0.20),
        ("REK_Marmer_Border", "#6c7076", 0.34),
        ("REK_Granit_Krem", "#ebe5d8", 0.30),
        ("REK_Paving_Wajik", "#9ea2a6", 0.62),
        ("REK_Rumput_Emerald", "#2b6e3c", 0.88),
        ("REK_Genteng_Maroon", "#482520", 0.68),
        ("REK_Genteng_Maroon_B", "#3d1f1b", 0.72),
        ("REK_Genteng_Maroon_C", "#542c26", 0.66),
        ("REK_Bubungan", "#2e1916", 0.70),
        ("REK_Kemuncak", "#f4f3ee", 0.32),
        ("REK_Biru_Lis", "#184285", 0.38),
        ("REK_Biru_Catur", "#1e4b94", 0.14),
        ("REK_Kaca_Catur_Putih", "#eef3f7", 0.12),
        ("REK_Kaca_Gelap", "#0b141c", 0.04),
        ("REK_Interior_Gelap", "#141619", 0.90),
        ("REK_Kusen_Hitam", "#1b1e22", 0.34),
        ("REK_Tembaga", "#c9884e", 0.26),
        ("REK_Perunggu_Gelap", "#4e2a18", 0.36),
        ("REK_Kuning_UNAIR", "#f2bd1d", 0.28),
        ("REK_LED_Warm", "#ffe4b5", 0.20),
        ("REK_Lampu_Globe", "#fffdf7", 0.18),
        ("REK_Grate_Gelap", "#2a2d32", 0.55),
        ("REK_Aspal", "#32353a", 0.86),
        ("REK_Daun_Semak", "#2a5d2e", 0.65),
        ("REK_Daun_Semak_2", "#3b7537", 0.62),
        ("REK_Pot_Putih", "#e8e4da", 0.68),
    ]:
        bahan(nm, hx, rgh)

    buat_pbr_custom(
        "REK_Putih",
        TEX_DIR / "plester_halus_d.png", TEX_DIR / "plester_halus_n.png", TEX_DIR / "plester_halus_r.png",
        tint_hex="#fcfbf7", norm_strength=0.35, ubin=3.2, ao_mix=0.30, ao_dist=0.65,
    )
    buat_pbr_custom(
        "REK_Putih_Krem",
        TEX_DIR / "plester_halus_d.png", TEX_DIR / "plester_halus_n.png", TEX_DIR / "plester_halus_r.png",
        tint_hex="#eae4d8", norm_strength=0.40, ubin=3.0, ao_mix=0.35, ao_dist=0.60,
    )
    buat_pbr_custom(
        "REK_Marmer_Grigio",
        TEX_DIR / "marmer_grigio_d.png", TEX_DIR / "marmer_grigio_n.png", TEX_DIR / "marmer_grigio_r.png",
        tint_hex="#ffffff", coat=0.35, norm_strength=0.35, ubin=1.6, ao_mix=0.20,
    )
    buat_pbr_custom(
        "REK_Marmer_Border",
        TEX_DIR / "plaza_granit_krem_d.png", TEX_DIR / "plaza_granit_krem_n.png", TEX_DIR / "plaza_granit_krem_r.png",
        tint_hex="#7d8186", norm_strength=0.45, ubin=2.4, ao_mix=0.20,
    )
    buat_pbr_custom(
        "REK_Granit_Krem",
        TEX_DIR / "plaza_granit_krem_d.png", TEX_DIR / "plaza_granit_krem_n.png", TEX_DIR / "plaza_granit_krem_r.png",
        tint_hex="#ffffff", coat=0.18, norm_strength=0.45, ubin=3.2, ao_mix=0.18,
    )
    buat_pbr_custom(
        "REK_Paving_Wajik",
        TEX_DIR / "paving_wajik_d.png", TEX_DIR / "paving_wajik_n.png", TEX_DIR / "paving_wajik_r.png",
        tint_hex="#ffffff", norm_strength=0.60, ubin=4.4, ao_mix=0.15,
    )
    buat_pbr_custom(
        "REK_Rumput_Emerald",
        TEX_DIR / "rumput_emerald_d.png", TEX_DIR / "rumput_emerald_n.png", None,
        tint_hex="#ffffff", rough_val=0.88, norm_strength=0.55, ubin=3.5, ao_mix=0.18,
    )
    buat_pbr_custom(
        "REK_Genteng_Maroon",
        TEX_DIR / "genteng_maroon_d.png", TEX_DIR / "genteng_maroon_n.png", TEX_DIR / "genteng_maroon_r.png",
        tint_hex="#ffffff", norm_strength=0.68, ubin=2.6, ao_mix=0.32, ao_dist=0.80,
    )
    buat_pbr_custom(
        "REK_Genteng_Maroon_B",
        TEX_DIR / "genteng_maroon_d.png", TEX_DIR / "genteng_maroon_n.png", TEX_DIR / "genteng_maroon_r.png",
        tint_hex="#d8d0ce", norm_strength=0.68, ubin=2.6, ao_mix=0.35, ao_dist=0.80,
    )
    buat_pbr_custom(
        "REK_Genteng_Maroon_C",
        TEX_DIR / "genteng_maroon_d.png", TEX_DIR / "genteng_maroon_n.png", TEX_DIR / "genteng_maroon_r.png",
        tint_hex="#f2e6e4", norm_strength=0.68, ubin=2.6, ao_mix=0.30, ao_dist=0.80,
    )
    buat_pbr_custom("REK_Bubungan", tint_hex="#331d19", rough_val=0.62, ao_mix=0.35)
    buat_pbr_custom("REK_Kemuncak", tint_hex="#f5f4ef", rough_val=0.30, coat=0.20, ao_mix=0.22)
    buat_pbr_custom("REK_Biru_Lis", tint_hex="#184285", rough_val=0.36, coat=0.15, ao_mix=0.20)
    buat_pbr_custom("REK_Biru_Catur", tint_hex="#1e4d98", rough_val=0.06, metallic=0.18, coat=0.65)
    buat_pbr_custom("REK_Kaca_Catur_Putih", tint_hex="#eef4f9", rough_val=0.08, metallic=0.10, coat=0.55)
    buat_pbr_custom("REK_Kaca_Gelap", tint_hex="#0b151e", rough_val=0.04, metallic=0.14, coat=0.70)
    buat_pbr_custom("REK_Interior_Gelap", tint_hex="#14171c", rough_val=0.92)
    buat_pbr_custom("REK_Kusen_Hitam", tint_hex="#1c1f24", rough_val=0.32, metallic=0.55)
    buat_pbr_custom("REK_Tembaga", tint_hex="#cf8d50", rough_val=0.24, metallic=0.88, coat=0.20)
    buat_pbr_custom("REK_Perunggu_Gelap", tint_hex="#4e2a17", rough_val=0.36, metallic=0.78, ao_mix=0.30)
    buat_pbr_custom("REK_Kuning_UNAIR", tint_hex="#f2be22", rough_val=0.22, metallic=0.85)
    buat_pbr_custom("REK_LED_Warm", tint_hex="#fff0d4", rough_val=0.20, emission_hex="#ffdfaa", emission_strength=3.2)
    buat_pbr_custom("REK_Lampu_Globe", tint_hex="#fffef8", rough_val=0.18, coat=0.40, emission_hex="#fff5de", emission_strength=1.4)
    buat_pbr_custom("REK_Grate_Gelap", tint_hex="#26292e", rough_val=0.50, metallic=0.60)
    buat_pbr_custom("REK_Aspal", tint_hex="#34373c", rough_val=0.86)
    buat_pbr_custom("REK_Daun_Semak", tint_hex="#275c2b", rough_val=0.58, dua_sisi=True)
    buat_pbr_custom("REK_Daun_Semak_2", tint_hex="#3a7836", rough_val=0.55, dua_sisi=True)
    buat_pbr_custom("REK_Pot_Putih", tint_hex="#eae6dc", rough_val=0.65, ao_mix=0.25)


# ------------------------------------------------------------------ Helper Geometri Arsitektural Detail

def baluster_klasik(g: Geo, x0, y0, x1, y1, z0, h=0.95, jarak=0.19, pier_step=4.4, mat="REK_Putih", mat_cap="REK_Putih_Krem"):
    """Balustrade beton klasik dengan baluster vase-profile (bubut), rel bawah, handrail profil, & pilar pembagi."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 0.2:
        return
    ang = math.degrees(math.atan2(dy, dx))
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5

    # Plinth bawah & handrail profil atas
    g.kotak((cx, cy, z0 + 0.06), (L, 0.22, 0.12), mat_cap, R=(0, 0, ang))
    g.kotak((cx, cy, z0 + h - 0.05), (L + 0.06, 0.26, 0.10), mat_cap, R=(0, 0, ang))
    g.kotak((cx, cy, z0 + h - 0.12), (L, 0.20, 0.04), mat, R=(0, 0, ang))

    # Profil baluster klasik (vase / botol beton)
    bh = h - 0.22
    prof = [
        (0.058, 0.0),
        (0.058, bh * 0.10),
        (0.036, bh * 0.20),
        (0.062, bh * 0.42),
        (0.052, bh * 0.62),
        (0.032, bh * 0.80),
        (0.052, bh * 0.90),
        (0.056, bh),
    ]

    # Pilar pembagi (newel piers)
    n_seg = max(1, int(round(L / pier_step)))
    pier_ts = [i / n_seg for i in range(n_seg + 1)]
    for pt in pier_ts:
        px, py = x0 + dx * pt, y0 + dy * pt
        g.kotak((px, py, z0 + h * 0.5), (0.34, 0.34, h), mat, R=(0, 0, ang))
        g.kotak((px, py, z0 + h + 0.045), (0.42, 0.42, 0.09), mat_cap, R=(0, 0, ang))

    # Isi baluster di antara pilar
    n_bal = max(2, int(L / jarak))
    for i in range(1, n_bal):
        t_pos = i / n_bal
        # Lewati yang terlalu dekat dengan pilar pembagi
        if any(abs(t_pos - pt) * L < 0.24 for pt in pier_ts):
            continue
        bx, by = x0 + dx * t_pos, y0 + dy * t_pos
        g.bubut(prof, mat, 8, (bx, by, z0 + 0.12))


def kolom_klasik(g: Geo, x, y, z_bot, z_top, r_bot=0.38, r_top=0.34):
    """Kolom silinder klasik dengan umpak bertingkat, cincin torus, batang tapered, & kapital Dorik."""
    # Umpak persegi bertingkat
    g.kotak((x, y, z_bot + 0.36), (r_bot * 2.55, r_bot * 2.55, 0.72), "REK_Putih_Krem")
    g.kotak((x, y, z_bot + 0.76), (r_bot * 2.30, r_bot * 2.30, 0.10), "REK_Putih")
    # Cincin torus dasar (bubut)
    g.bubut([(r_bot * 1.24, 0.0), (r_bot * 1.28, 0.06), (r_bot * 1.12, 0.13), (r_bot, 0.18)], "REK_Putih_Krem", 20, (x, y, z_bot + 0.81))
    # Batang silinder halus
    g.silinder((x, y, z_bot + 0.98), (x, y, z_top - 0.52), r_bot, "REK_Putih", 24, r_top)
    # Kapital: necking + echinus + abacus
    g.bubut([(r_top, 0.0), (r_top * 1.10, 0.06), (r_top * 1.05, 0.11), (r_top * 1.32, 0.24), (r_top * 1.36, 0.30)], "REK_Putih_Krem", 20, (x, y, z_top - 0.52))
    g.kotak((x, y, z_top - 0.11), (r_top * 2.85, r_top * 2.85, 0.22), "REK_Putih_Krem")


def lampu_victorian_4bola(g: Geo, x, y, z0):
    """Lampu taman klasik putih Victorian 4-bola dengan lengan lengkung S-curve (persis foto balkon L2!)."""
    # Pedestal & tiang berprofil
    g.bubut([(0.20, 0.0), (0.19, 0.12), (0.14, 0.22), (0.12, 0.65), (0.085, 0.80)], "REK_Putih_Krem", 12, (x, y, z0))
    g.silinder((x, y, z0 + 0.78), (x, y, z0 + 2.48), 0.068, "REK_Putih", 12, 0.045)
    g.bubut([(0.09, 0.0), (0.11, 0.05), (0.06, 0.12)], "REK_Putih_Krem", 12, (x, y, z0 + 2.46))
    # Bola puncak tengah
    g.bola((x, y, z0 + 2.74), 0.165, "REK_Lampu_Globe", 14, 10)
    # 3 lengan lengkung S-curve menyebar 120 derajat
    for ang_deg in (30, 150, 270):
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        pts = [
            (0.04, 2.02),
            (0.20, 2.08),
            (0.36, 2.24),
            (0.46, 2.38),
            (0.48, 2.46),
        ]
        for k in range(len(pts) - 1):
            r0, h0 = pts[k]
            r1, h1 = pts[k + 1]
            g.batang(
                (x + ca * r0, y + sa * r0, z0 + h0),
                (x + ca * r1, y + sa * r1, z0 + h1),
                0.024, 0.020, "REK_Putih",
            )
        # Scrollwork cincin kecil di bawah lengan
        g.batang((x + ca * 0.05, y + sa * 0.05, z0 + 2.22), (x + ca * 0.28, y + sa * 0.28, z0 + 2.18), 0.014, 0.014, "REK_Putih")
        g.bubut([(0.065, 0.0), (0.08, 0.04), (0.045, 0.08)], "REK_Putih_Krem", 10, (x + ca * 0.48, y + sa * 0.48, z0 + 2.44))
        g.bola((x + ca * 0.48, y + sa * 0.48, z0 + 2.63), 0.145, "REK_Lampu_Globe", 14, 10)


def semak_daun_3d(g: Geo, pos, radius=0.48, tinggi=0.55, seed=1):
    """Semak hias 3D dari klaster daun-daun miring (bukan bola icosphere polos!)."""
    rng = np.random.default_rng(seed)
    cx, cy, cz = pos
    # Inti gelap kecil supaya padat di tengah
    g.bola((cx, cy, cz + tinggi * 0.45), radius * 0.55, "REK_Daun_Semak", 8, 6)
    # 28 kartu daun bersilang menyebar keluar
    for i in range(28):
        th = rng.uniform(0, 2 * math.pi)
        ph = rng.uniform(0.15, 0.85) * math.pi * 0.5
        rr = rng.uniform(0.45, 1.0) * radius
        lx = cx + math.cos(th) * math.cos(ph) * rr
        ly = cy + math.sin(th) * math.cos(ph) * rr
        lz = cz + tinggi * 0.22 + math.sin(ph) * tinggi * 0.78
        w = rng.uniform(0.14, 0.24)
        mat = "REK_Daun_Semak" if i % 2 == 0 else "REK_Daun_Semak_2"
        g.kotak((lx, ly, lz), (w, w * 0.65, 0.025), mat, R=(rng.uniform(-45, 45), rng.uniform(-45, 45), math.degrees(th)))


def jendela_french(t, w, h, nx=6, ny=7, transom_row=4):
    """Jendela French putih berpetak (6x7 persis foto 2026_nov_veranda_floor_steps_doors.jpg)
    dengan balok transom lebih tebal & backing ruang gelap di belakang kaca."""
    g = Geo()
    x0, x1 = -w / 2, w / 2
    d = 0.22
    # Backing ruang gelap 0.45 m di belakang kaca supaya ada kedalaman nyata!
    g.bidang((x0, 0.0, -0.42), (x1, 0.0, -0.42), (x1, h, -0.42), (x0, h, -0.42), "REK_Interior_Gelap")
    # Kaca reflektif
    g.bidang((x0 + 0.05, 0.05, -d), (x1 - 0.05, 0.05, -d), (x1 - 0.05, h - 0.05, -d), (x0 + 0.05, h - 0.05, -d), "REK_Kaca_Gelap")
    # Bingkai luar putih
    bingkai(g, x0, 0.0, x1, h, 0.085, -d + 0.05, 0.08, "REK_Putih")
    # Ambang bawah menonjol
    g.balok((x0 - 0.06, -0.05, -d - 0.02), (x1 + 0.06, 0.02, 0.07), "REK_Putih_Krem")
    # Kisi vertikal & horizontal
    for i in range(1, nx):
        xm = x0 + 0.08 + (w - 0.16) * i / nx
        g.balok((xm - 0.018, 0.06, -d + 0.01), (xm + 0.018, h - 0.06, -d + 0.055), "REK_Putih")
    for j in range(1, ny):
        ym = 0.08 + (h - 0.16) * j / ny
        thk = 0.048 if j == transom_row else 0.018
        g.balok((x0 + 0.06, ym - thk, -d + 0.01), (x1 - 0.06, ym + thk, -d + 0.065), "REK_Putih")
    return g


def pintu_utama_rektorat_v2(t, w=5.2, h=4.35):
    """Pintu utama persis 2026_nov_veranda_floor_steps_doors.jpg:
      - Architrave marmer Grigio Carnico gelap mengapit pintu ganda & transom
      - Pintu ganda kaca berkisi putih 3x4 petak per daun + gagang pipa krom panjang
      - Transom 2-baris berkisi putih (tempat logo UNAIR frosted/etched menempel di tengah)
    """
    g = Geo()
    x0, x1 = -w / 2, w / 2
    d = 0.24
    h_pintu = 2.95

    # Backing interior gelap
    g.bidang((x0, 0.0, -0.55), (x1, 0.0, -0.55), (x1, h, -0.55), (x0, h, -0.55), "REK_Interior_Gelap")

    # Architrave / bingkai lebar marmer Grigio Carnico gelap (38 cm kiri/kanan + atas)
    arch_w = 0.36
    g.balok((x0 - arch_w, 0.0, -d - 0.02), (x0 + 0.08, h + 0.26, 0.08), "REK_Marmer_Grigio")
    g.balok((x1 - 0.08, 0.0, -d - 0.02), (x1 + arch_w, h + 0.26, 0.08), "REK_Marmer_Grigio")
    g.balok((x0 - arch_w, h - 0.06, -d - 0.02), (x1 + arch_w, h + 0.26, 0.08), "REK_Marmer_Grigio")

    # Bingkai dalam putih + balok transom
    bingkai(g, x0 + 0.08, 0.0, x1 - 0.08, h - 0.06, 0.09, -d + 0.06, 0.08, "REK_Putih")
    g.balok((x0 + 0.08, h_pintu - 0.055, -d), (x1 - 0.08, h_pintu + 0.055, -d + 0.09), "REK_Putih")

    # Kaca penuh reflektif
    g.bidang((x0 + 0.10, 0.04, -d - 0.01), (x1 - 0.10, 0.04, -d - 0.01), (x1 - 0.10, h - 0.10, -d - 0.01), (x0 + 0.10, h - 0.10, -d - 0.01), "REK_Kaca_Gelap")

    # 2 daun pintu kaca berkisi putih 3x4 petak per daun
    inner_w = (w - 0.34) / 2.0
    for sisi in (-1, 1):
        ax = 0.03 if sisi == 1 else -0.03 - inner_w
        bx = ax + inner_w
        bingkai(g, ax, 0.04, bx, h_pintu - 0.06, 0.075, -d + 0.06, 0.06, "REK_Putih")
        for i in range(1, 3):
            xm = ax + inner_w * i / 3.0
            g.balok((xm - 0.022, 0.08, -d + 0.01), (xm + 0.022, h_pintu - 0.10, -d + 0.055), "REK_Putih")
        for j in range(1, 4):
            ym = 0.08 + (h_pintu - 0.18) * j / 4.0
            g.balok((ax + 0.06, ym - 0.022, -d + 0.01), (bx - 0.06, ym + 0.022, -d + 0.055), "REK_Putih")
        # Gagang pipa krom vertikal panjang
        gx = ax + 0.14 if sisi == 1 else bx - 0.14
        g.silinder((gx, 0.85, -d + 0.09), (gx, 1.55, -d + 0.09), 0.018, "BG_Logam", 10)
        g.balok((gx - 0.015, 0.90, -d + 0.03), (gx + 0.015, 0.94, -d + 0.09), "BG_Logam")
        g.balok((gx - 0.015, 1.46, -d + 0.03), (gx + 0.015, 1.50, -d + 0.09), "BG_Logam")

    # Kisi transom atas (3 bay: kiri, tengah untuk logo frosted, kanan) + 1 baris horizontal
    y_mid_tr = (h_pintu + h - 0.10) * 0.5
    g.balok((x0 + 0.12, y_mid_tr - 0.02, -d + 0.01), (x1 - 0.12, y_mid_tr + 0.02, -d + 0.05), "REK_Putih")
    for xm in (-1.05, 1.05):
        g.balok((xm - 0.03, h_pintu + 0.05, -d + 0.01), (xm + 0.03, h - 0.12, -d + 0.06), "REK_Putih")
    return g


def jendela_bay_l2(t, w=5.4, h=2.50, nx=4):
    """Bay jendela kaca gelap lantai 2 dengan transom atas di 78% tinggi + interior backing."""
    g = Geo()
    x0, x1 = -w / 2, w / 2
    d = 0.24
    g.bidang((x0, 0.0, -0.55), (x1, 0.0, -0.55), (x1, h, -0.55), (x0, h, -0.55), "REK_Interior_Gelap")
    g.bidang((x0 + 0.04, 0.04, -d), (x1 - 0.04, 0.04, -d), (x1 - 0.04, h - 0.04, -d), (x0 + 0.04, h - 0.04, -d), "REK_Kaca_Gelap")
    bingkai(g, x0, 0.0, x1, h, 0.065, -d + 0.05, 0.07, "REK_Kusen_Hitam")
    for i in range(1, nx):
        xm = x0 + w * i / nx
        g.balok((xm - 0.025, 0.05, -d + 0.01), (xm + 0.025, h - 0.05, -d + 0.06), "REK_Kusen_Hitam")
    yt = h * 0.78
    g.balok((x0 + 0.05, yt - 0.025, -d + 0.01), (x1 - 0.05, yt + 0.025, -d + 0.06), "REK_Kusen_Hitam")
    return g


def uv_plane_object(nama, induk, p0, p1, p2, p3, img_path: Path, norm_path: Path = None, rough=0.32, metal=0.0, alpha_blend=False):
    """Create a clean UV-mapped quad object (for compass inlays, frosted transom logo, etc.)."""
    if not img_path.exists():
        return None
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv_layer].uv = uv
    bm.to_mesh(me)
    bm.free()

    mat = bpy.data.materials.new(f"MAT_{nama}")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = 'CLIP'
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_blend:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if norm_path and norm_path.exists():
        img_n = bpy.data.images.load(str(norm_path), check_existing=True)
        img_n.colorspace_settings.name = 'Non-Color'
        img_n.pack()
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img_n
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.55
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    me.materials.append(mat)

    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    bpy.context.scene.collection.objects.link(ob)
    return ob


def buat_kain_bendera_3d(nama, induk, origin, w_f, h_f, stripes_uv, phase=0.0, droop=0.72):
    """Kain bendera 3D beresolusi tinggi (18x12 smooth-shaded) + tekstur kanvas_n.jpg +
    animasi angin looping 60 frame (glTF Shape Keys) + properti berkibar=1."""
    nu, nv = 18, 12

    def cloth_pos(u, v, t_phase):
        x = 0.04 + u * w_f * (1.0 - 0.36 * droop * (1.0 - 0.4 * v))
        amp = (u ** 1.25) * 0.14
        wave1 = math.sin(u * 5.8 - t_phase + v * 2.1)
        wave2 = 0.45 * math.sin(u * 10.5 - t_phase * 2.0 - v * 3.2)
        y = amp * (wave1 + wave2)
        sag = droop * h_f * 0.62 * (u ** 1.15)
        z = -(1.0 - v) * h_f - sag + 0.035 * (u ** 1.2) * math.cos(u * 6.5 - t_phase + v * 2.5)
        return (x, y, z)

    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    verts = [[bm.verts.new(cloth_pos(i / (nu - 1), j / (nv - 1), phase)) for j in range(nv)] for i in range(nu)]

    mat_idx_map = {}
    kanvas_n = REPO_DIR / "models" / "kota" / "tekstur" / "kanvas_n.jpg"
    for _, _, _, _, hx in stripes_uv:
        if hx not in mat_idx_map:
            mname = f"Kain_{hx.lstrip('#')}"
            mat = bpy.data.materials.get(mname)
            if mat is None:
                mat = bpy.data.materials.new(mname)
                nt = mat.node_tree
                bsdf = nt.nodes.get("Principled BSDF")
                bsdf.inputs["Base Color"].default_value = _srgb_to_lin(hx)
                bsdf.inputs["Roughness"].default_value = 0.78
                if "Sheen Weight" in bsdf.inputs:
                    bsdf.inputs["Sheen Weight"].default_value = 0.35
                if kanvas_n.exists():
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    mp = nt.nodes.new("ShaderNodeMapping")
                    mp.inputs["Scale"].default_value = (8.0, 8.0, 8.0)
                    img_n = bpy.data.images.load(str(kanvas_n), check_existing=True)
                    img_n.colorspace_settings.name = 'Non-Color'
                    img_n.pack()
                    tn = nt.nodes.new("ShaderNodeTexImage")
                    tn.image = img_n
                    nm = nt.nodes.new("ShaderNodeNormalMap")
                    nm.inputs["Strength"].default_value = 0.35
                    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
                    nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
                    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
                    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            mat.use_backface_culling = False
            mat_idx_map[hx] = len(me.materials)
            me.materials.append(mat)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for i in range(nu - 1):
        for j in range(nv - 1):
            uc = (i + 0.5) / (nu - 1)
            vc = (j + 0.5) / (nv - 1)
            chosen_mat = 0
            for u0, u1, v0, v1, hx in stripes_uv:
                if u0 - 1e-4 <= uc <= u1 + 1e-4 and v0 - 1e-4 <= vc <= v1 + 1e-4:
                    chosen_mat = mat_idx_map[hx]
                    break
            f = bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]))
            f.material_index = chosen_mat
            f.smooth = True
            for loop, (ui, vj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[uv_layer].uv = (ui / (nu - 1), vj / (nv - 1))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    ob.location = origin
    ob["berkibar"] = 1
    bpy.context.scene.collection.objects.link(ob)

    ob.shape_key_add(name="Basis", from_mix=False)
    sk_names = []
    for k_i in range(1, 4):
        sk = ob.shape_key_add(name=f"Wind_{k_i}", from_mix=False)
        sk_names.append(sk.name)
        ph_k = phase + k_i * (2.0 * math.pi / 4.0)
        idx_v = 0
        for i in range(nu):
            for j in range(nv):
                sk.data[idx_v].co = cloth_pos(i / (nu - 1), j / (nv - 1), ph_k)
                idx_v += 1

    kb = me.shape_keys.key_blocks
    for fr, (w1, w2, w3) in zip([1, 16, 31, 46, 61], [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0)]):
        for sn, val in zip(sk_names, (w1, w2, w3)):
            kb[sn].value = val
            kb[sn].keyframe_insert(data_path="value", frame=fr)
    return ob


def instance_glb_prop(glb_path: Path, induk, placements):
    """Import a high-detail GLB prop once and instance its meshes at all (x, y, z, rot_deg, scale) placements."""
    if not glb_path.exists():
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_obs = [o for o in imported if o.type == 'MESH']
    if not mesh_obs:
        return

    # Pack imported textures
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    # Store world transforms relative to origin before removing template empties
    templates = [(o.data, o.matrix_world.copy()) for o in mesh_obs]
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)

    from mathutils import Matrix
    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for m_i, (me, rel_m) in enumerate(templates):
            ob = bpy.data.objects.new(f"{glb_path.stem}_{idx}_{m_i}", me)
            ob.matrix_world = root_m @ rel_m
            ob.parent = induk
            bpy.context.scene.collection.objects.link(ob)


def buat_rektorat_unair_2026(t=DETAIL):
    """Muka utama menghadap -Y (menghadap Plaza Upacara & Danau Cinta)."""
    daftar_material_rektorat()
    akar = akar_bangunan("Gedung_Rektorat_UNAIR_2026", lantai=3, tinggi_lantai=4.75)
    g = Geo()

    # ================================================================== 1. PLAZA UPACARA (1:1 DRONE TOP-DOWN 2026)
    # Tapak dasar plaza & jalan lingkar
    tapak(g, t, persegi(-42.0, -44.0, 42.0, 38.0), 0.10, "REK_Aspal", "BG_Beton", z0=0.0)
    # Bidang utama plaza krem (bingkai terluar)
    tapak(g, t, persegi(-39.0, -42.0, 39.0, 20.0), 0.14, "REK_Granit_Krem", "BG_Beton", z0=0.08)

    # Twin 45-degree diagonal-grid ('wajik') forecourts (Utara dekat gedung & Selatan dekat danau)
    for y0_w, y1_w in ((-23.2, -16.8), (-40.5, -31.8)):
        for x0_w, x1_w in ((-37.2, -6.4), (6.4, 37.2)):
            tapak(g, t, persegi(x0_w, y0_w, x1_w, y1_w), 0.155, "REK_Paving_Wajik", "REK_Granit_Krem", z0=0.13)
    # Grate drainase persegi gelap merata di tepi utara & selatan forecourt wajik (persis 2026_aug_plaza_topdown_drone!)
    for gx_gr in list(np.linspace(-34.0, -9.0, 6)) + list(np.linspace(9.0, 34.0, 6)):
        for gy_gr in (-16.1, -23.9):
            g.kotak((gx_gr, gy_gr, 0.148), (0.65, 0.45, 0.02), "REK_Grate_Gelap")

    # Jalur upacara tengah: granit krem + bingkai pita granit abu + bingkai kotak tiang bendera
    tapak(g, t, persegi(-5.6, -41.5, 5.6, -15.4), 0.158, "REK_Marmer_Border", "BG_Beton", z0=0.13)
    tapak(g, t, persegi(-4.6, -41.5, 4.6, -15.4), 0.166, "REK_Granit_Krem", "BG_Beton", z0=0.14)
    # Bingkai melintang pembatas zona tiang bendera
    for gy_bar in (-16.6, -24.0):
        g.kotak((0.0, gy_bar, 0.169), (10.2, 0.72, 0.014), "REK_Marmer_Border")

    # 2 hamparan rumput sintetis emerald + strip batu abu melintang di tengah + 2 planter pohon bundar
    for x0_r, x1_r in ((-37.5, -5.8), (5.8, 37.5)):
        tapak(g, t, persegi(x0_r, -30.8, x1_r, -24.4), 0.172, "REK_Rumput_Emerald", "REK_Marmer_Border", z0=0.13)
        g.kotak(((x0_r + x1_r) * 0.5, -27.6, 0.178), (x1_r - x0_r - 0.1, 0.35, 0.015), "REK_Marmer_Border")
    # Planter pohon bundar berbingkai beton putih di ujung kiri & kanan rumput
    for cx_tr in (-32.5, 32.5):
        g.silinder((cx_tr, -27.6, 0.14), (cx_tr, -27.6, 0.40), 2.15, "REK_Putih_Krem", 28)
        g.silinder((cx_tr, -27.6, 0.16), (cx_tr, -27.6, 0.42), 1.92, "REK_Rumput_Emerald", 28)
        semak_daun_3d(g, (cx_tr + 0.7, -27.2, 0.42), 0.65, 0.55, seed=int(abs(cx_tr)))
        semak_daun_3d(g, (cx_tr - 0.6, -28.0, 0.42), 0.58, 0.50, seed=int(abs(cx_tr)) + 7)

    # Apron rumput emerald di depan tangga + 2 planter marmer Grigio Carnico kiri-kanan
    tapak(g, t, persegi(-11.4, -18.2, 11.4, -15.4), 0.172, "REK_Rumput_Emerald", "REK_Marmer_Border", z0=0.13)
    for px0, px1 in ((-35.0, -11.4), (11.4, 35.0)):
        tapak(g, t, persegi(px0, -18.0, px1, -15.0), 0.56, "REK_Rumput_Emerald", "REK_Marmer_Grigio", z0=0.14)
        # Coping batu abu muda di tepi atas planter marmer
        g.lempeng(persegi(px0 - 0.06, -18.06, px1 + 0.06, -17.80), 0.55, 0.62, "REK_Granit_Krem")
        g.lempeng(persegi(px0 - 0.06, -15.26, px1 + 0.06, -14.96), 0.55, 0.62, "REK_Granit_Krem")
        # Semak hias 3D + batu taman di dalam planter
        for s_i, sx in enumerate(np.linspace(px0 + 2.0, px1 - 1.6, 6)):
            semak_daun_3d(g, (sx, -16.8, 0.56), 0.52, 0.48, seed=100 + s_i + int(px0 > 0) * 50)

    # 2 ornamen kompas bintang 8-penjuru UV-mapped (persis 2026_aug_plaza_topdown_drone.jpg!)
    kompas_d = TEX_DIR / "kompas_inlay_d.png"
    kompas_n = TEX_DIR / "kompas_inlay_n.png"
    for kx, ky, kr in [(0.0, -27.8, 1.30), (0.0, -36.5, 1.30), (-21.8, -36.2, 1.85), (21.8, -36.2, 1.85)]:
        uv_plane_object(
            f"Kompas_Inlay_{int(kx)}_{int(ky)}", akar,
            (kx - kr, ky - kr, 0.174), (kx + kr, ky - kr, 0.174),
            (kx + kr, ky + kr, 0.174), (kx - kr, ky + kr, 0.174),
            kompas_d, kompas_n, rough=0.36,
        )

    # Plinth gedung & 4 anak tangga granit krem lebar penuh
    z0 = 0.72
    tapak(g, t, persegi(-31.5, -14.8, 31.5, 14.0), z0, "REK_Granit_Krem", "REK_Marmer_Grigio", z0=0.14)
    tangga(g, (0.0, -15.95, 0.14), (0, 1), 22.8, 4, "REK_Granit_Krem", tanjak=0.145, injak=0.30)

    # ================================================================== 2. LANTAI 1 — SERAMBI KOLONADE PUTIH (2025-2026)
    H1 = 5.45
    z2 = z0 + H1  # 6.17 m
    d_l1 = persegi(-29.5, -11.0, 29.5, 13.0)
    m1_dep, m1_kan, m1_bel, m1_kir = muka_semua(g, t, d_l1, z0)

    lub_1 = [
        (26.9, 32.1, 0.0, 4.35),   # Pintu utama ganda + architrave marmer gelap + transom logo frosted
        (25.1, 26.2, 0.20, 4.30),  # Sidelight kiri 2x7
        (32.8, 33.9, 0.20, 4.30),  # Sidelight kanan 2x7
        (20.8, 23.9, 0.25, 4.25), (16.7, 19.8, 0.25, 4.25),
        (35.1, 38.2, 0.25, 4.25), (39.2, 42.3, 0.25, 4.25),
        (11.4, 14.3, 0.30, 4.05), (7.0, 9.9, 0.30, 4.05), (2.6, 5.5, 0.30, 4.05),
        (44.7, 47.6, 0.30, 4.05), (49.1, 52.0, 0.30, 4.05), (53.5, 56.4, 0.30, 4.05),
    ]
    m1_dep.dinding(lub_1, 0.0, H1, "REK_Putih", d=0.28)
    m1_dep.pasang(pintu_utama_rektorat_v2(t, 5.2, 4.35), [(29.5, 0.0)])
    m1_dep.pasang(jendela_french(t, 1.1, 4.10, nx=2, ny=7, transom_row=4), [(25.65, 0.20), (33.35, 0.20)])
    m1_dep.pasang(jendela_french(t, 3.1, 4.00, nx=6, ny=7, transom_row=4), [(22.35, 0.25), (18.25, 0.25), (36.65, 0.25), (40.75, 0.25)])
    m1_dep.pasang(jendela_french(t, 2.9, 3.75, nx=5, ny=7, transom_row=4), [(12.85, 0.30), (8.45, 0.30), (4.05, 0.30), (46.15, 0.30), (50.55, 0.30), (54.95, 0.30)])

    # Logo UNAIR frosted/etched UV-mapped pada transom pintu utama!
    uv_plane_object(
        "Transom_Logo_UNAIR_Frosted", akar,
        (-0.56, -11.21, z0 + 3.06), (0.56, -11.21, z0 + 3.06),
        (0.56, -11.21, z0 + 4.18), (-0.56, -11.21, z0 + 4.18),
        TEX_DIR / "emblem_transom_frosted.png", rough=0.35, alpha_blend=True,
    )

    # 2 pilaster klasik dinding belakang mengapit pintu utama (X = ±4.9 m -> u = 24.6, 34.4)
    for pu in (15.6, 24.5, 34.5, 43.4):
        m1_dep.balok(pu - 0.44, pu + 0.44, 0.0, 0.82, 0.0, 0.38, "REK_Putih_Krem")
        m1_dep.balok(pu - 0.33, pu + 0.33, 0.82, H1 - 0.58, 0.0, 0.28, "REK_Putih")
        m1_dep.balok(pu - 0.44, pu + 0.44, H1 - 0.58, H1, 0.0, 0.38, "REK_Putih_Krem")

    # Dinding samping & belakang lantai 1
    fasad(m1_bel, t, 0.0, H1, 1, 10, 2.6, 3.3, 0.5, "REK_Putih", jendela_french(t, 2.6, 3.3, 4, 6, 4), tepi=2.5, d=0.22, benih=20)
    for ms, bn in ((m1_kan, 21), (m1_kir, 22)):
        fasad(ms, t, 0.0, H1, 1, 5, 2.5, 3.3, 0.5, "REK_Putih", jendela_french(t, 2.5, 3.3, 4, 6, 4), tepi=2.0, d=0.22, benih=bn)

    # Kolom kolonade depan serambi: 2 kolom sudut utama (X=±12.5) + 2 kolom sudut mundur + balustrade sudut
    for px in (-12.5, 12.5):
        kolom_klasik(g, px, -14.5, z0, z2 - 0.45, r_bot=0.40, r_top=0.35)
        kolom_klasik(g, px, -12.6, z0, z2 - 0.45, r_bot=0.36, r_top=0.32)
        baluster_klasik(g, px, -14.1, px, -12.9, z0, h=0.88, jarak=0.18, pier_step=2.5)
    # Kolom sayap kiri & kanan + balustrade rendah antar kolom di tepi serambi sayap!
    wing_cols_l = [-29.0, -23.5, -18.0]
    wing_cols_r = [18.0, 23.5, 29.0]
    for px in wing_cols_l + wing_cols_r:
        kolom_klasik(g, px, -13.9, z0, z2 - 0.55, r_bot=0.32, r_top=0.28)
    for c_a, c_b in [(-28.6, -23.9), (-23.1, -18.4), (-17.6, -13.1), (13.1, 17.6), (18.4, 23.1), (23.9, 28.6)]:
        baluster_klasik(g, c_a, -13.9, c_b, -13.9, z0, h=0.84, jarak=0.19, pier_step=5.5)

    # Plafon Coffered Serambi + LED Cove hangat 3000K + 10 downlight bundar!
    z_ceil = z2 - 0.46
    # Bingkai coffer tengah menjorok ke bawah
    for bx0, by0, bx1, by1 in [
        (-12.2, -14.3, 12.2, -13.7), (-12.2, -11.6, 12.2, -11.1),
        (-12.2, -13.7, -11.5, -11.6), (11.5, -13.7, 12.2, -11.6),
        (-5.2, -13.7, -4.6, -11.6), (4.6, -13.7, 5.2, -11.6),
    ]:
        g.lempeng(persegi(bx0, by0, bx1, by1), z_ceil - 0.18, z_ceil, "REK_Putih")
    # LED cove strip hangat di ceruk tengah plafon
    g.kotak((0.0, -13.65, z_ceil - 0.04), (9.0, 0.08, 0.04), "REK_LED_Warm")
    g.kotak((0.0, -11.65, z_ceil - 0.04), (9.0, 0.08, 0.04), "REK_LED_Warm")
    # 10 downlight bundar tertanam sepanjang serambi
    for dlx in np.linspace(-10.5, 10.5, 7):
        g.silinder((dlx, -12.65, z_ceil - 0.03), (dlx, -12.65, z_ceil), 0.12, "REK_LED_Warm", 12)
    for dlx in (-26.0, -20.5, 20.5, 26.0):
        g.silinder((dlx, -12.5, z_ceil - 0.12), (dlx, -12.5, z_ceil - 0.09), 0.11, "REK_LED_Warm", 12)

    # ================================================================== 3. FRIEZE, MEDALI PERUNGGU + LOGO, BALUSTRADE KLASIK & LAMPU VICTORIAN
    dak(g, persegi(-13.8, -15.1, 13.8, -10.8), z2 - 0.46, z2 + 1.56, "REK_Putih", "REK_Putih")
    # Profil entablature / architrave bawah & cornice bertingkat atas (menghasilkan bayangan tajam!)
    g.lempeng(persegi(-14.08, -15.42, 14.08, -10.8), z2 - 0.50, z2 - 0.30, "REK_Putih_Krem")
    g.lempeng(persegi(-13.95, -15.26, 13.95, -10.8), z2 - 0.30, z2 - 0.16, "REK_Putih")
    g.lempeng(persegi(-13.98, -15.28, 13.98, -10.8), z2 + 1.34, z2 + 1.46, "REK_Putih")
    g.lempeng(persegi(-14.12, -15.44, 14.12, -10.8), z2 + 1.46, z2 + 1.62, "REK_Putih_Krem")

    # Huruf timbul 3D tembaga-emas "UNIVERSITAS" & "AIRLANGGA" (proporsi & jarak dekat medali persis foto!)
    m_frieze = Muka(g, t, (-13.8, -15.1), (13.8, -15.1), z2)
    m_frieze.tulis("UNIVERSITAS", 8.8, 0.46, 0.72, "REK_Tembaga", tebal=0.09, n=0.06, lebar_maks=6.6)
    m_frieze.tulis("AIRLANGGA", 18.8, 0.46, 0.72, "REK_Tembaga", tebal=0.09, n=0.06, lebar_maks=6.2)

    # Medali perunggu 3D ber-bezel bertingkat + cincin manik (beaded rim) + Logo Resmi UNAIR
    # Diposisikan tepat di depan cornice (-15.46) agar tidak terpotong lis atas!
    cz_logo = z2 + 1.02
    emb_c = m_frieze.titik(13.8, 1.02, 0.34)
    g.silinder(emb_c - m_frieze.N * 0.22, emb_c + m_frieze.N * 0.08, 0.96, "REK_Perunggu_Gelap", 36)
    g.silinder(emb_c + m_frieze.N * 0.02, emb_c + m_frieze.N * 0.12, 0.88, "REK_Tembaga", 36)
    # 28 manik-manik perunggu melingkari bezel medali
    for bi in range(28):
        ba = 2.0 * math.pi * bi / 28.0
        g.bola((0.915 * math.cos(ba), -15.54, cz_logo + 0.915 * math.sin(ba)), 0.036, "REK_Tembaga", 8, 6)

    # Balustrade beton klasik vase-profile di balkon lantai 2
    baluster_klasik(g, -13.5, -14.82, 13.5, -14.82, z2 + 1.62, h=0.96, jarak=0.17, pier_step=4.5)
    baluster_klasik(g, -13.5, -14.82, -13.5, -11.1, z2 + 1.62, h=0.96, jarak=0.18, pier_step=3.8)
    baluster_klasik(g, 13.5, -14.82, 13.5, -11.1, z2 + 1.62, h=0.96, jarak=0.18, pier_step=3.8)

    # 2 Lampu Victorian 4-bola berlengan S-curve + pot putih dengan semak daun 3D
    for lx in (-4.4, 4.4):
        lampu_victorian_4bola(g, lx, -13.35, z2 + 1.56)
        px_pot = lx + (-1.35 if lx < 0 else 1.35)
        g.bubut([(0.24, 0.0), (0.34, 0.45), (0.38, 0.50), (0.32, 0.50)], "REK_Pot_Putih", 14, (px_pot, -13.55, z2 + 1.56))
        semak_daun_3d(g, (px_pot, -13.55, z2 + 2.04), 0.42, 0.48, seed=int(abs(lx) * 17))

    # Sayap kiri & kanan (1 lantai + cornice + balustrade beton klasik + atap limasan marun curam 38°)
    for sx0, sx1 in ((-30.0, -13.8), (13.8, 30.0)):
        dak(g, persegi(sx0, -14.3, sx1, 13.0), z2 - 0.55, z2 + 0.52, "REK_Putih", "BG_Dak")
        g.lempeng(persegi(sx0 - 0.15, -14.48, sx1 + 0.15, 13.15), z2 + 0.42, z2 + 0.58, "REK_Putih_Krem")
        baluster_klasik(g, sx0 + 0.2, -14.1, sx1 - 0.2, -14.1, z2 + 0.58, h=0.90, jarak=0.18, pier_step=5.2)
        limas(g, t, sx0 + 1.0, -10.8, sx1 - 1.0, 12.2, z2 + 0.58, miring=38, teritis=1.15,
              mat=("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"),
              bub="REK_Bubungan", bawah="REK_Putih")

    # ================================================================== 4. TOWER TENGAH LANTAI 2 & 3 (PROPORSI TERKOREKSI!)
    H2 = 4.75  # Dipertinggi supaya jendela L2 + jendela sudut tidak tenggelam di balik balustrade!
    H3 = 4.45
    z3 = z2 + H2  # 10.92 m
    z4 = z3 + H3  # 15.37 m
    d_t23 = persegi(-14.2, -11.0, 14.2, 12.0)
    m2_dep, m2_kan, m2_bel, m2_kir = muka_semua(g, t, d_t23, z2)

    # Apron genteng marun rapi di belakang balustrade L2 (di bawah ambang jendela L2, Z = z2+1.60..z2+2.18)
    atap_bidang(
        g, t,
        [(-12.2, -13.1, z2 + 1.60), (12.2, -13.1, z2 + 1.60), (11.5, -11.0, z2 + 2.18), (-11.5, -11.0, z2 + 2.18)],
        ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"), bawah="REK_Putih", benih=71,
    )

    # Lantai 2 Depan: 3 bay kaca gelap lebar (2.30m tinggi, mulai di v=2.15..4.45 -> penuh terlihat di atas balustrade!)
    lub_2 = [
        (5.0, 10.6, 2.15, 4.45),
        (11.4, 17.0, 2.15, 4.45),
        (17.8, 23.4, 2.15, 4.45),
        (1.6, 3.0, 2.35, 3.55),
        (25.4, 26.8, 2.35, 3.55),
    ]
    m2_dep.dinding(lub_2, 0.0, H2, "REK_Putih", d=0.28)
    j_bay2 = jendela_bay_l2(t, 5.6, 2.30, nx=4)
    m2_dep.pasang(j_bay2, [(7.8, 2.15), (14.2, 2.15), (20.6, 2.15)])
    j_sm = jendela_bay_l2(t, 1.4, 1.20, nx=2)
    m2_dep.pasang(j_sm, [(2.3, 2.35), (26.1, 2.35)])

    # Tritisan Lantai 2: SOFFIT PUTIH bersih + LIS BIRU UNAIR hanya di tepi fascia vertikal luar!
    P_tr_bot = [(-12.2, -13.2, z3 + 0.08), (12.2, -13.2, z3 + 0.08), (10.5, -11.0, z3 + 1.12), (-10.5, -11.0, z3 + 1.12)]
    # Soffit putih tipis di bawah tritisan
    g.lempeng(persegi(-12.0, -13.0, 12.0, -11.0), z3 - 0.08, z3 + 0.06, "REK_Putih", mat_sisi="REK_Putih")
    # Lisplang biru tipis HANYA di tepi vertikal depan & samping tritisan!
    g.kotak((0.0, -13.18, z3 + 0.02), (24.4, 0.14, 0.22), "REK_Biru_Lis")
    g.kotak((-12.15, -12.1, z3 + 0.02), (0.14, 2.2, 0.22), "REK_Biru_Lis")
    g.kotak((12.15, -12.1, z3 + 0.02), (0.14, 2.2, 0.22), "REK_Biru_Lis")
    atap_bidang(g, t, P_tr_bot, ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"), bawah="REK_Putih", benih=70)
    bubungan(g, t, P_tr_bot[0], P_tr_bot[3], 0.11, "REK_Bubungan")
    bubungan(g, t, P_tr_bot[1], P_tr_bot[2], 0.11, "REK_Bubungan")

    # Lantai 3 Depan: Kaca papan catur biru-putih presisi (14 kolom x 3 baris) + panel tengah bercoping + 2 jendela sudut
    lub_3 = [
        (5.2, 23.2, H2 + 1.25, H2 + 3.65),
        (1.6, 3.0, H2 + 1.35, H2 + 2.55),
        (25.4, 26.8, H2 + 1.35, H2 + 2.55),
    ]
    m2_dep.dinding(lub_3, H2, H2 + H3, "REK_Putih", d=0.28)
    m2_dep.pasang(j_sm, [(2.3, H2 + 1.35), (26.1, H2 + 1.35)])

    nx_c, ny_c = 14, 3
    cw_c, ch_c = 18.0 / nx_c, 2.40 / ny_c
    # Interior backing di belakang kaca L3
    m2_dep.balok(5.2, 23.2, H2 + 1.25, H2 + 3.65, -0.45, -0.40, "REK_Interior_Gelap")
    for ix in range(nx_c):
        for iy in range(ny_c):
            u0_c = 5.2 + ix * cw_c
            v0_c = H2 + 1.25 + iy * ch_c
            if ix in (0, 1, 12, 13):
                cmat = "REK_Kaca_Gelap"
            else:
                cmat = "REK_Kaca_Catur_Putih" if (ix + iy) % 2 == 0 else "REK_Biru_Catur"
            m2_dep.balok(u0_c + 0.025, u0_c + cw_c - 0.025, v0_c + 0.025, v0_c + ch_c - 0.025, -0.22, -0.15, cmat)
    for ix in range(nx_c + 1):
        u_m = 5.2 + ix * cw_c
        m2_dep.balok(u_m - 0.024, u_m + 0.024, H2 + 1.25, H2 + 3.65, -0.20, -0.11, "REK_Kusen_Hitam")
    for iy in range(ny_c + 1):
        v_m = H2 + 1.25 + iy * ch_c
        m2_dep.balok(5.2, 23.2, v_m - 0.024, v_m + 0.024, -0.20, -0.11, "REK_Kusen_Hitam")
    # Parapet putih bawah kaca L3 + panel tengah naik 2 baris dengan coping rapi
    m2_dep.balok(4.6, 23.8, H2 + 0.88, H2 + 1.28, 0.0, 0.34, "REK_Putih")
    m2_dep.balok(4.5, 23.9, H2 + 1.26, H2 + 1.34, 0.0, 0.38, "REK_Putih_Krem")
    m2_dep.balok(12.9, 15.5, H2 + 0.88, H2 + 2.38, 0.0, 0.42, "REK_Putih")
    m2_dep.balok(12.82, 15.58, H2 + 2.38, H2 + 2.48, 0.0, 0.46, "REK_Putih_Krem")

    # Fasad Samping (Timur & Barat) 1:1 foto drone `2025_dec_aerial_rear_side_nw_2.jpg`!
    # Lantai 2: pita jendela kaca gelap lebar + tritisan genteng marun keliling berlis biru
    # Lantai 3: 5-panel kaca gelap lebar + 2 jendela sudut kecil + balkon samping putih berpagar
    for ms, side_sign in ((m2_kan, 1), (m2_kir, -1)):
        lub_s = [
            (3.8, 19.2, 1.85, 4.15),              # Pita kaca L2
            (5.2, 17.8, H2 + 1.25, H2 + 3.65),    # Bay kaca 5-panel L3
            (1.6, 3.0, H2 + 1.35, H2 + 2.55),     # Jendela sudut depan L3
            (20.0, 21.4, H2 + 1.35, H2 + 2.55),   # Jendela sudut belakang L3
        ]
        ms.dinding(lub_s, 0.0, H2 + H3, "REK_Putih", d=0.26)
        ms.pasang(jendela_bay_l2(t, 15.4, 2.30, nx=8), [(11.5, 1.85)])
        ms.pasang(jendela_bay_l2(t, 12.6, 2.40, nx=5), [(11.5, H2 + 1.25)])
        ms.pasang(j_sm, [(2.3, H2 + 1.35), (20.7, H2 + 1.35)])

        # Tritisan samping L2 (soffit putih + lis biru tepi luar + genteng marun)
        sx_in = side_sign * 14.2
        sx_out = side_sign * 16.4
        g.lempeng(persegi(min(sx_in, sx_out), -10.4, max(sx_in, sx_out), 11.4), z3 - 0.08, z3 + 0.06, "REK_Putih")
        g.kotak((sx_out, 0.5, z3 + 0.02), (0.14, 21.8, 0.22), "REK_Biru_Lis")
        if side_sign == 1:
            Ps = [(sx_out, -10.5, z3 + 0.08), (sx_out, 11.5, z3 + 0.08), (sx_in, 10.6, z3 + 1.05), (sx_in, -9.6, z3 + 1.05)]
        else:
            Ps = [(sx_out, 11.5, z3 + 0.08), (sx_out, -10.5, z3 + 0.08), (sx_in, -9.6, z3 + 1.05), (sx_in, 10.6, z3 + 1.05)]
        atap_bidang(g, t, Ps, ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"), bawah="REK_Putih", benih=74 + side_sign)
        # Balkon samping putih tipis + pagar di L3
        g.lempeng(persegi(min(sx_in, side_sign * 15.5), -6.5, max(sx_in, side_sign * 15.5), 7.5), z3 + 1.02, z3 + 1.18, "REK_Putih_Krem")
        pagar(g, t, [(side_sign * 15.4, -6.3, z3 + 1.18), (side_sign * 15.4, 7.3, z3 + 1.18)], h=0.92, gaya="besi", mat="REK_Putih", jarak=0.20, r=0.024)

    # Fasad belakang tower (sebagian menempel ke Balairung)
    fasad(m2_bel, t, 0.0, H2, 2, 7, 2.5, 2.1, 1.2, "REK_Putih", jendela_bay_l2(t, 2.5, 2.1, 2), tepi=1.8, d=0.22, benih=30)

    # ================================================================== 5. ATAP PUNCAK JOGLO (1:1 DRONE 2025-2026!)
    dak(g, d_t23, z4 - 0.25, z4 + 0.14, "REK_Putih", "BG_Dak")
    # SOFFIT PUTIH keliling di bawah tritisan Joglo (BUKAN biru!)
    g.lempeng(persegi(-16.6, -13.4, 16.6, 14.4), z4 + 0.02, z4 + 0.34, "REK_Putih", mat_sisi="REK_Putih")
    # Lisplang BIRU UNAIR tipis HANYA di keliling tepi vertikal luar (26 cm tinggi)!
    g.kotak((0.0, -13.46, z4 + 0.24), (33.5, 0.16, 0.28), "REK_Biru_Lis")
    g.kotak((0.0, 14.46, z4 + 0.24), (33.5, 0.16, 0.28), "REK_Biru_Lis")
    g.kotak((-16.66, 0.5, z4 + 0.24), (0.16, 28.0, 0.28), "REK_Biru_Lis")
    g.kotak((16.66, 0.5, z4 + 0.24), (0.16, 28.0, 0.28), "REK_Biru_Lis")

    z_cl = z4 + 2.05
    P_out = [(-17.0, -13.8, z4 + 0.38), (17.0, -13.8, z4 + 0.38), (17.0, 14.8, z4 + 0.38), (-17.0, 14.8, z4 + 0.38)]
    P_in = [(-12.2, -9.2, z_cl), (12.2, -9.2, z_cl), (12.2, 10.2, z_cl), (-12.2, 10.2, z_cl)]
    for i in range(4):
        j = (i + 1) % 4
        atap_bidang(g, t, [P_out[i], P_out[j], P_in[j], P_in[i]],
                    ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"),
                    bawah="REK_Putih", benih=80 + i)

    # Galeri louver / teras mekanikal rapat (44 bilah vertikal tipis + rel horizontal + unit AC outdoor)
    d_cl = persegi(-12.2, -9.2, 12.2, 10.2)
    g.lempeng(d_cl, z_cl - 0.15, z_cl + 0.12, "BG_Dak")
    g.lempeng(geser_dalam(d_cl, 0.85), z_cl + 0.12, z_cl + 1.50, "BG_Beton_Gelap")
    for ux in np.linspace(-11.8, 11.8, 44):
        g.kotak((ux, -9.12, z_cl + 0.82), (0.048, 0.10, 1.38), "REK_Putih")
        g.kotak((ux, 10.12, z_cl + 0.82), (0.048, 0.10, 1.38), "REK_Putih")
    for uy in np.linspace(-8.8, 9.8, 34):
        g.kotak((-12.12, uy, z_cl + 0.82), (0.10, 0.048, 1.38), "REK_Putih")
        g.kotak((12.12, uy, z_cl + 0.82), (0.10, 0.048, 1.38), "REK_Putih")
    for hz in (0.32, 0.82, 1.32):
        g.kotak((0.0, -9.12, z_cl + hz), (24.0, 0.12, 0.045), "REK_Putih")
        g.kotak((0.0, 10.12, z_cl + hz), (24.0, 0.12, 0.045), "REK_Putih")
        g.kotak((-12.12, 0.5, z_cl + hz), (0.12, 19.2, 0.045), "REK_Putih")
        g.kotak((12.12, 0.5, z_cl + hz), (0.12, 19.2, 0.045), "REK_Putih")
    # AC outdoor units di dalam teras louver
    for acx in (-5.5, -2.5, 2.5, 5.5):
        kotak_atap(g, t, (acx, -8.35, z_cl + 0.12), (1.35, 0.65, 0.82))

    # Piramida atap Joglo atas (TRUE 4-sided pointed pyramid + seamless white mustaka cap persis foto drone 2025-2026!)
    # TANPA balok/tali melayang di udara, dan TANPA bubungan horizontal yang bikin ujung mustaka terpotong!
    z_t2 = z_cl + 1.52
    g.lempeng(persegi(-12.6, -9.6, 12.6, 10.6), z_t2 - 0.10, z_t2 + 0.06, "REK_Putih")
    g.kotak((0.0, -9.66, z_t2 + 0.04), (25.4, 0.14, 0.20), "REK_Biru_Lis")
    g.kotak((0.0, 10.66, z_t2 + 0.04), (25.4, 0.14, 0.20), "REK_Biru_Lis")
    g.kotak((-12.66, 0.5, z_t2 + 0.04), (0.14, 20.4, 0.20), "REK_Biru_Lis")
    g.kotak((12.66, 0.5, z_t2 + 0.04), (0.14, 20.4, 0.20), "REK_Biru_Lis")

    # 4 sudut eave atas + 4 sudut pangkal mustaka putih (sebangun 1:1 menuju 1 titik puncak tunggal!)
    cy_pyr = 0.5
    hx_e, hy_e = 13.4, 10.9
    z_eave_top = z_t2 - 0.22
    h_pyr = 9.2
    frac_cap = 0.24  # 24% teratas adalah mahkota/mustaka piramida putih mulus
    z_cap = z_eave_top + h_pyr * (1.0 - frac_cap)
    z_apex = z_eave_top + h_pyr

    P_pyr_bot = [
        (-hx_e, cy_pyr - hy_e, z_eave_top),
        ( hx_e, cy_pyr - hy_e, z_eave_top),
        ( hx_e, cy_pyr + hy_e, z_eave_top),
        (-hx_e, cy_pyr + hy_e, z_eave_top),
    ]
    P_pyr_cap = [
        (-hx_e * frac_cap, cy_pyr - hy_e * frac_cap, z_cap),
        ( hx_e * frac_cap, cy_pyr - hy_e * frac_cap, z_cap),
        ( hx_e * frac_cap, cy_pyr + hy_e * frac_cap, z_cap),
        (-hx_e * frac_cap, cy_pyr + hy_e * frac_cap, z_cap),
    ]
    mk_apex = (0.0, cy_pyr, z_apex)

    # 4 bidang genteng marun (bawah -> pangkal mustaka) + bubungan jurai rapi menempel di genteng
    for i in range(4):
        j = (i + 1) % 4
        atap_bidang(
            g, t,
            [P_pyr_bot[i], P_pyr_bot[j], P_pyr_cap[j], P_pyr_cap[i]],
            ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"),
            bawah="REK_Putih", benih=85 + i,
        )
        bubungan(g, t, P_pyr_bot[i], P_pyr_cap[i], 0.14, "REK_Bubungan")
        bubungan(g, t, P_out[i], P_in[i], 0.13, "REK_Bubungan")
        # 4 bidang mustaka piramida putih mulus menyambung sempurna ke puncak
        g.bidang(P_pyr_cap[i], P_pyr_cap[j], mk_apex, mk_apex, "REK_Kemuncak")

    # Spire penangkal petir puncak + 2 penangkal petir sudut kiri-kanan
    g.silinder((0.0, cy_pyr, z_apex - 0.10), (0.0, cy_pyr, z_apex + 2.10), 0.065, "REK_Kemuncak", 12, 0.015)
    for rx_p in (-15.2, 15.2):
        g.silinder((rx_p, -11.5, z4 + 0.40), (rx_p, -11.5, z4 + 3.40), 0.032, "BG_Logam", 8, 0.012)
        g.kotak((rx_p, -11.5, z4 + 2.85), (0.35, 0.04, 0.04), "BG_Logam")

    # ================================================================== 6. MASSA BELAKANG: BALAIRUNG / AUDITORIUM HALL (2025_dec_aerial_rear_side_nw_2.jpg!)
    d_rear = persegi(-16.5, 13.0, 16.5, 34.5)
    H_rear_body = 8.4
    H_rear_tot = 10.6
    mr_dep, mr_kan, mr_bel, mr_kir = muka_semua(g, t, d_rear, z0)
    # 2 lantai jendela utama (Z = z0 .. z0 + 8.4)
    fasad(mr_bel, t, 0.0, H_rear_body * 0.5, 2, 7, 2.4, 2.1, 1.0, "REK_Putih", jendela_bay_l2(t, 2.4, 2.1, 2), tepi=2.2, d=0.22, benih=40)
    for ms, bn in ((mr_kan, 41), (mr_kir, 42)):
        fasad(ms, t, 0.0, H_rear_body * 0.5, 2, 5, 2.6, 2.1, 1.0, "REK_Putih", jendela_bay_l2(t, 2.6, 2.1, 3), tepi=2.0, d=0.22, benih=bn)
    # Pita cornice pemisah + lantai clerestory atas (Z = z0 + 8.4 .. z0 + 10.6, TIDAK menumpuk jendela L2!)
    g.lempeng(persegi(-16.65, 13.0, 16.65, 34.65), z0 + H_rear_body - 0.08, z0 + H_rear_body + 0.14, "REK_Putih_Krem")
    fasad(mr_bel, t, H_rear_body, H_rear_tot - H_rear_body, 1, 7, 2.4, 1.15, 0.45, "REK_Putih", jendela_bay_l2(t, 2.4, 1.15, 2), tepi=2.2, d=0.22, benih=43)
    for ms, bn in ((mr_kan, 44), (mr_kir, 45)):
        fasad(ms, t, H_rear_body, H_rear_tot - H_rear_body, 1, 5, 2.6, 1.15, 0.45, "REK_Putih", jendela_bay_l2(t, 2.6, 1.15, 3), tepi=2.0, d=0.22, benih=bn)
    # Slab dak atap inset di dalam dinding supaya tidak tembus genteng miring!
    g.lempeng(geser_dalam(d_rear, 0.25), z0 + H_rear_tot - 0.18, z0 + H_rear_tot + 0.02, "REK_Putih")
    # Atap limasan besar marun tua Balairung + tritisan samping bawah
    limas(
        g, t, -16.5, 13.0, 16.5, 34.5, z0 + H_rear_tot + 0.05, miring=35, teritis=1.35,
        mat=("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"),
        bub="REK_Bubungan", bawah="REK_Putih",
    )
    for side_s in (-1, 1):
        sx_a = side_s * 16.5
        sx_b = side_s * 19.2
        if side_s == 1:
            P_rs = [(sx_b, 13.0, z2 - 0.4), (sx_b, 34.5, z2 - 0.4), (sx_a, 34.0, z2 + 1.1), (sx_a, 13.5, z2 + 1.1)]
        else:
            P_rs = [(sx_b, 34.5, z2 - 0.4), (sx_b, 13.0, z2 - 0.4), (sx_a, 13.5, z2 + 1.1), (sx_a, 34.0, z2 + 1.1)]
        atap_bidang(g, t, P_rs, ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C"), bawah="REK_Putih", benih=95 + side_s)

    objek("Gedung_Rektorat_2026_Mesh", g, akar)

    # ================================================================== 7. TIANG BENDERA UTAMA (MARMER GRIGIO CARNICO!) + 16 BENDERA FAKULTAS 3D
    gt = Geo()
    # Plinth dasar tipis + blok pedestal marmer Grigio Carnico + topi cornice miring (persis 2026_nov_flagpole_pedestal_closeup.jpg!)
    gt.kotak((0.0, -20.4, 0.21), (1.02, 1.02, 0.10), "REK_Marmer_Border")
    gt.kotak((0.0, -20.4, 0.80), (0.72, 0.72, 1.10), "REK_Marmer_Grigio")
    gt.kotak((0.0, -20.4, 1.38), (0.82, 0.82, 0.08), "REK_Marmer_Grigio")
    gt.kotak((0.0, -20.4, 1.44), (0.76, 0.76, 0.05), "REK_Granit_Krem")
    # Flensa dasar + tiang putih tapered + bola emas puncak
    gt.silinder((0.0, -20.4, 1.46), (0.0, -20.4, 1.54), 0.20, "BG_Logam", 16)
    gt.silinder((0.0, -20.4, 1.54), (0.0, -20.4, 19.65), 0.135, "REK_Putih", 20, 0.052)
    gt.bola((0.0, -20.4, 19.76), 0.13, "REK_Kuning_UNAIR", 14, 10)
    objek("Tiang_Bendera_Utama", gt, akar)

    buat_kain_bendera_3d(
        "Bendera_MerahPutih", akar, (0.0, -20.4, 19.50), w_f=2.40, h_f=1.60,
        stripes_uv=[(0.0, 1.0, 0.5, 1.0, "#cc1c1c"), (0.0, 1.0, 0.0, 0.5, "#f5f5f2")],
        phase=0.4, droop=0.72,
    )

    # 17 Bendera Resmi UNAIR 2025-2026: 16 Fakultas (termasuk FIKKIA Banyuwangi) + 1 Sekolah Pascasarjana
    # Layout persis foto drone Des 2025: 9 kiri + 8 kanan, ujung tiang sejajar tepi bawah frieze L2!
    HOIST = [(0.00, 0.08, "#f2bd1d"), (0.08, 0.16, "#184696"), (0.16, 0.24, "#f2bd1d")]
    FAK_LIST = [
        ("01_FK",     [(0.24, 1.0, 0.0, 1.0, "#d62828")]),
        ("02_FKG",    [(0.24, 1.0, 0.0, 1.0, "#3b7a57")]),
        ("03_FH",     [(0.24, 1.0, 0.0, 1.0, "#7f1d1d")]),
        ("04_FEB",    [(0.24, 1.0, 0.0, 1.0, "#e63926")]),
        ("05_FF",     [(0.24, 1.0, 0.0, 1.0, "#4ea8de")]),
        ("06_FKH",    [(0.24, 1.0, 0.0, 0.5, "#d95d24"), (0.24, 1.0, 0.5, 1.0, "#2f52a0")]),
        ("07_FISIP",  [(0.24, 1.0, 0.0, 1.0, "#f4b41a")]),
        ("08_FST",    [(0.24, 1.0, 0.0, 0.5, "#181a1d"), (0.24, 1.0, 0.5, 1.0, "#2f52a0")]),
        ("09_FKM",    [(0.24, 1.0, 0.0, 1.0, "#741c74")]),
        ("10_FPsi",   [(0.24, 1.0, 0.0, 1.0, "#262930")]),
        ("11_FIB",    [(0.24, 1.0, 0.0, 1.0, "#f0eee8")]),
        ("12_FKp",    [(0.24, 1.0, 0.0, 1.0, "#2e8b57")]),
        ("13_FPK",    [(0.24, 1.0, 0.0, 0.34, "#65c2be"), (0.24, 1.0, 0.34, 0.67, "#741c74"), (0.24, 1.0, 0.67, 1.0, "#2f52a0")]),
        ("14_FV",     [(0.24, 1.0, 0.0, 0.34, "#76c945"), (0.24, 1.0, 0.34, 0.67, "#184696"), (0.24, 1.0, 0.67, 1.0, "#e61c7c")]),
        ("15_FTMM",   [(0.24, 1.0, 0.0, 0.34, "#612158"), (0.24, 1.0, 0.34, 0.67, "#b8bfc7"), (0.24, 1.0, 0.67, 1.0, "#2f52a0")]),
        ("16_FIKKIA", [(0.24, 1.0, 0.0, 0.34, "#f2bd1d"), (0.24, 1.0, 0.34, 0.67, "#184696"), (0.24, 1.0, 0.67, 1.0, "#f2bd1d")]),
        ("17_Pasca",  [(0.24, 1.0, 0.0, 1.0, "#f59e0b")]),
    ]
    gf = Geo()
    xs_f = list(np.linspace(-33.8, -11.8, 9)) + list(np.linspace(11.8, 33.8, 8))
    h_pole_fak = 5.50
    for idx, (fx, (fname, fstripes)) in enumerate(zip(xs_f, FAK_LIST)):
        gf.silinder((fx, -16.5, 0.56), (fx, -16.5, 0.56 + h_pole_fak), 0.040, "BG_Logam", 10, 0.024)
        gf.bola((fx, -16.5, 0.56 + h_pole_fak + 0.05), 0.058, "REK_Kuning_UNAIR", 10, 8)
        full_stripes = [(u0, u1, 0.0, 1.0, hx) for (u0, u1, hx) in HOIST] + fstripes
        buat_kain_bendera_3d(
            f"Bendera_{fname}", akar, (fx, -16.5, 0.56 + h_pole_fak - 0.10),
            w_f=1.25, h_f=0.83, stripes_uv=full_stripes,
            phase=idx * 0.85, droop=0.78,
        )
    objek("Tiang_17_Fakultas", gf, akar)

    # ================================================================== 8. LOGO RESMI UNAIR DI MEDALI PERUNGGU TENGAH
    logo_path = UNAIR_DIR / "references" / "logo_unair.png"
    if logo_path.exists():
        me = bpy.data.meshes.new("Emblem_Logo_UNAIR")
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        r_logo = 0.84
        segs = 36
        cy_logo = -15.58
        vc = bm.verts.new((0.0, cy_logo, cz_logo))
        ring = [bm.verts.new((r_logo * math.cos(2.0 * math.pi * i / segs), cy_logo, cz_logo + r_logo * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
        for i in range(segs):
            f = bm.faces.new((vc, ring[(i + 1) % segs], ring[i]))
            for loop in f.loops:
                vx, _, vz = loop.vert.co
                loop[uv_layer].uv = (0.5 + vx / (2.0 * r_logo), 0.5 + (vz - cz_logo) / (2.0 * r_logo))
        bm.to_mesh(me)
        bm.free()

        mat_logo = bpy.data.materials.new("REK_Logo_UNAIR")
        nt = mat_logo.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        img = bpy.data.images.load(str(logo_path), check_existing=True)
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = 'CLIP'
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        bsdf.inputs["Roughness"].default_value = 0.30
        bsdf.inputs["Metallic"].default_value = 0.20
        me.materials.append(mat_logo)

        ob_logo = bpy.data.objects.new("Emblem_Logo_UNAIR", me)
        ob_logo.parent = akar
        bpy.context.scene.collection.objects.link(ob_logo)

    # ================================================================== 9. POHON PENEDUH DETAIL `glb_v2` (FRAMING KIRI-KANAN & PLANTER PLAZA!)
    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    instance_glb_prop(
        pohon_glb, akar,
        [
            (-32.5, -27.6, 0.36, 25.0, 0.72),   # Planter bundar kiri plaza
            (32.5, -27.6, 0.36, 145.0, 0.75),   # Planter bundar kanan plaza
            (-23.0, -16.6, 0.52, 65.0, 0.85),   # Pohon framing sayap kiri (persis PKIP8080!)
            (23.5, -16.6, 0.52, 210.0, 0.82),   # Pohon framing sayap kanan
            (-34.5, -8.0, 0.10, 110.0, 1.05),   # Pohon besar sisi barat
            (34.5, -8.0, 0.10, 310.0, 1.02),    # Pohon besar sisi timur
        ],
    )

    return akar


def export_and_render():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    buat_rektorat_unair_2026(DETAIL)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 60
    scene.frame_set(16)

    out_glb = OUT_DIR / "rektorat_unair_detail.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format='GLB',
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_apply=False,
        export_morph=True,
        export_animations=True,
    )
    print(f"[UNAIR] Exported {out_glb} ({out_glb.stat().st_size / 1024:.0f} KB)")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "rektorat_unair_detail.blend"))

    render_dir = OUT_DIR / "renders" / "rektorat"
    render_dir.mkdir(parents=True, exist_ok=True)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -0.45
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass

    # Realistic sky dome gradient using Sky Texture (Multiple Scattering) for authentic glass reflections!
    world = bpy.data.worlds.new("Sky_UNAIR")
    scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.24
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(40)
    sky.sun_rotation = math.radians(32)
    wnt.links.new(sky.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", type='SUN')
    sun.energy = 3.0
    sun.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("Sun", sun)
    sun_o.rotation_euler = (math.radians(44), math.radians(14), math.radians(-30))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam")
    cam.lens = 28
    cam.clip_end = 1000
    cam_o = bpy.data.objects.new("Cam", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    from mathutils import Vector
    def shoot(pos, tgt, name, lens=28):
        cam.lens = lens
        cam_o.location = Vector(pos)
        cam_o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / name)
        bpy.ops.render.render(write_still=True)
        print(f"[UNAIR] Rendered {scene.render.filepath}")

    shoot((0.0, -50.0, 3.6), (0.0, -8.0, 10.5), "01_front_plaza_match.png", lens=28)
    shoot((-42.0, -48.0, 19.0), (0.0, 2.0, 10.0), "02_three_quarter_hero.png", lens=28)
    shoot((4.8, -28.5, 8.8), (0.0, -11.0, 10.8), "03_closeup_facade_signage.png", lens=32)
    shoot((-6.5, -24.5, 3.2), (0.0, -12.0, 4.2), "04_closeup_flags_door.png", lens=32)
    shoot((-46.0, 34.0, 22.0), (0.0, 8.0, 10.0), "05_rear_side_aerial.png", lens=26)
    shoot((54.0, -6.0, 14.0), (0.0, 4.0, 9.5), "06_east_side_check.png", lens=26)
    shoot((0.0, 62.0, 16.0), (0.0, 14.0, 9.5), "07_rear_back_check.png", lens=26)


if __name__ == "__main__":
    export_and_render()
