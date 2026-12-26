r"""
Gedung #2: Masjid Ulul 'Azmi Universitas Airlangga (Kampus MERR-C, Surabaya) — V4 ULTRA-DETAIL MODULAR OVERHAUL
Dikalibrasi 1:1 terhadap Google Satellite Zoom 20 ©2026 (`sat_google_z20_masjid.jpg`, `sat_z20_zoom.jpg`),
koordinat OSM (`way 435198451` & `way 1372589507`), serta 12 referensi drone & Street View (`drone_01`..`drone_11`, `sv_01`).

Struktur modular bersih — TEPAT 14 bagian bernama (`01_...` s/d `14_...`) di bawah `Masjid_Ulul_Azmi_UNAIR`
dalam 5 Outliner Collections:
  [Masjid_01_Tapak]
    01_Tapak_Plaza_Tangga_AirMancur
  [Masjid_02_Drum_Atap_Paviliun]
    02_Drum_Utama_Krawangan_GRC
    03_Atap_Datar_MEP_AC_Toren
    04_Paviliun_Lengkung_Serambi_Depan
    05_Kanopi_Origami_Kabel_Baja
  [Masjid_03_Menara_Sayap]
    06_Menara_Putih_Ramping
    07_Sayap_Kanan_NE_Serambi_Wudhu_Rotunda
    08_Sayap_Kiri_SW_Serambi_MERR_Koridor
  [Masjid_04_Koridor_Signage_Interior_Detail]
    09_Koridor_Selasar_Plaza
    10_Monumen_Signage_Masjid
    11_Interior_Ruang_Sholat_Terlihat
    12_Detail_Mikro_Railing_Lampu_NoShadow   (visible_shadow=False)
  [Masjid_05_Vegetasi_Perabot]
    13_Vegetasi_Palem_Pohon_GLBv2
    14_Perabot_Payung_Pot_GLBv2

Konvensi Koordinat Standalone (`muka = "-Y"`):
  - Origin `(0, 0, 0)` = pusat geometris drum silinder utama (`R = 16.25 m`)
  - `-Y` = Depan / Plaza Utama (real-world ESE ~116° menghadap Danau / Boulevard Kampus C)
  - `+Y` = Belakang (real-world WNW)
  - `-X` = Sisi Kiri (real-world SSW / Jl. MERR & Menara)
  - `+X` = Sisi Kanan (real-world NNE / FKM, Serambi L2 4-Bay, Kompleks Wudhu & Rotunda)
"""
import math
import os
import sys
from pathlib import Path
import numpy as np

THIS_FILE = Path(__file__).resolve()
OUT_DIR = THIS_FILE.parent
UNAIR_DIR = THIS_FILE.parents[2]
TEX_DIR = UNAIR_DIR / "textures" / "masjid"
REK_TEX_DIR = UNAIR_DIR / "textures" / "rektorat"
REF_DIR = UNAIR_DIR / "references" / "masjid_ulul_azmi"
REPO_DIR = THIS_FILE.parents[3]
KOTA_LIB = REPO_DIR / "models" / "kota" / "lib"
GLB_V2_DIR = REPO_DIR / "models" / "kota" / "glb_v2"
sys.path.insert(0, str(KOTA_LIB))

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402
from bangunan import *  # noqa: E402,F403

# ------------------------------------------------------------------ KONSTANTA GEOMETRI
R_DRUM = 16.25
Z_L2 = 4.00
Z_ROOF = 12.08


def _srgb_to_lin(hx: str):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    f = lambda c: ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    return (f(r), f(g), f(b), 1.0)


def buat_pbr(
    nama: str,
    diff_path: Path = None,
    norm_path: Path = None,
    rough_path: Path = None,
    tint_hex: str = "#ffffff",
    rough_val: float = 0.55,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_rough: float = 0.06,
    norm_strength: float = 0.60,
    ubin: float = 2.5,
    ao_mix: float = 0.0,
    ao_dist: float = 0.65,
    alpha_cutout: bool = False,
    alpha_val: float = 1.0,
    emission_hex: str = None,
    emission_strength: float = 0.0,
    dua_sisi: bool = False,
):
    mat = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Alpha"].default_value = alpha_val
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = _srgb_to_lin(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha_cutout:
        mat.surface_render_method = "DITHERED"
    elif alpha_val < 0.999:
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = not dua_sisi

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    sc = 1.0 / max(ubin, 1e-4)
    mp.inputs["Scale"].default_value = (sc, sc, sc)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    if diff_path and diff_path.exists():
        img_d = bpy.data.images.load(str(diff_path), check_existing=True)
        img_d.colorspace_settings.name = 'sRGB'
        img_d.pack()
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = img_d
        nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
        col_out = tex_d.outputs["Color"]
        if alpha_cutout:
            nt.links.new(tex_d.outputs["Alpha"], bsdf.inputs["Alpha"])
        if tint_hex.lower() != "#ffffff":
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = 'RGBA'
            mul.blend_type = 'MULTIPLY'
            mul.inputs["Factor"].default_value = 1.0
            mul.inputs["B"].default_value = _srgb_to_lin(tint_hex)
            nt.links.new(col_out, mul.inputs["A"])
            col_out = mul.outputs["Result"]
    else:
        cn = nt.nodes.new("ShaderNodeRGB")
        cn.outputs["Color"].default_value = _srgb_to_lin(tint_hex)
        col_out = cn.outputs["Color"]

    if ao_mix > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.48, 0.47, 0.45, 1.0)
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

    if rough_path and rough_path.exists():
        img_r = bpy.data.images.load(str(rough_path), check_existing=True)
        img_r.colorspace_settings.name = 'Non-Color'
        img_r.pack()
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = img_r
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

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

    return mat


def daftar_material_masjid():
    # Register ALL MSJ_* materials with tekstur="_custom", ubin=1.0 so kit.mesh()
    # ALWAYS creates 1:1 meter UVMap on every modular mesh part!
    all_names = [
        "MSJ_Putih", "MSJ_Putih_Krem", "MSJ_Krem_Dalam", "MSJ_Interior_Dinding", "MSJ_Interior_Upper",
        "MSJ_Travertine", "MSJ_Slate_Gelap", "MSJ_Plinth_Abu", "MSJ_Recess_Slot",
        "MSJ_Beton_Atap", "MSJ_Beton_Atap_Sayap", "MSJ_Beton_Talang", "MSJ_Plaza_Krem", "MSJ_Tangga_Abu",
        "MSJ_Aspal", "MSJ_Rumput", "MSJ_Tanah",
        "MSJ_Kaca_Arsitektur", "MSJ_Kaca_Drum", "MSJ_Kaca_Pintu",
        "MSJ_Plafon_Kayu", "MSJ_Kanopi_PTFE", "MSJ_Kanopi_Poly", "MSJ_Atap_Gelap",
        "MSJ_Baja_Putih", "MSJ_Galvanis", "MSJ_Stainless", "MSJ_Kusen_Gelap", "MSJ_Kusen_Putih",
        "MSJ_Air", "MSJ_Air_Pancuran", "MSJ_Batu_Mancur", "MSJ_Pot_Keramik",
        "MSJ_Toren_Biru", "MSJ_Toren_Navy", "MSJ_Toren_Kuning", "MSJ_Pipa_PVC", "MSJ_Pipa_Tembaga",
        "MSJ_AC_Body", "MSJ_AC_Tudung", "MSJ_AC_Front", "MSJ_Louver_Vent",
        "MSJ_Karpet_Shaf", "MSJ_LED_Warm", "MSJ_LED_Cool", "MSJ_Sign_Biru",
        "MSJ_Payung_Merah", "MSJ_Payung_Biru", "MSJ_Kayu_Bangku",
        "MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2", "MSJ_Daun_Merah", "MSJ_Daun_Kuning",
        "MSJ_Krawangan_GRC",
    ]
    for nm in all_names:
        bahan(nm, "#cccccc", kasar=0.5, logam=0.0, tekstur="_custom", ubin=1.0)

    # Architectural masonry & plaster
    buat_pbr("MSJ_Putih", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", TEX_DIR / "plester_masjid_r.png",
             norm_strength=0.28, ubin=3.6, ao_mix=0.24, ao_dist=0.75)
    buat_pbr("MSJ_Putih_Krem", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", TEX_DIR / "plester_masjid_r.png",
             tint_hex="#efeae0", norm_strength=0.32, ubin=3.2, ao_mix=0.28)
    buat_pbr("MSJ_Krem_Dalam", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", None,
             tint_hex="#e2dacb", rough_val=0.74, norm_strength=0.30, ubin=3.0, ao_mix=0.28)
    buat_pbr("MSJ_Interior_Dinding", tint_hex="#f4ebd6", rough_val=0.72, ao_mix=0.18, dua_sisi=True)
    buat_pbr("MSJ_Interior_Upper", tint_hex="#8d9194", rough_val=0.82, ao_mix=0.30, dua_sisi=True)
    buat_pbr("MSJ_Travertine", TEX_DIR / "travertine_cream_d.png", TEX_DIR / "travertine_cream_n.png", TEX_DIR / "travertine_cream_r.png",
             norm_strength=0.55, ubin=2.8, ao_mix=0.24, coat=0.10)
    buat_pbr("MSJ_Slate_Gelap", TEX_DIR / "batu_slate_gelap_d.png", TEX_DIR / "batu_slate_gelap_n.png", TEX_DIR / "batu_slate_gelap_r.png",
             norm_strength=0.72, ubin=2.2, ao_mix=0.24)
    buat_pbr("MSJ_Plinth_Abu", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", None,
             tint_hex="#b8babd", rough_val=0.66, norm_strength=0.35, ubin=2.8, ao_mix=0.26)
    buat_pbr("MSJ_Recess_Slot", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", None,
             tint_hex="#ccc9c2", rough_val=0.80, norm_strength=0.25, ubin=2.5, ao_mix=0.45)

    # Roof & paving
    buat_pbr("MSJ_Beton_Atap", TEX_DIR / "beton_atap_d.png", TEX_DIR / "beton_atap_n.png", TEX_DIR / "beton_atap_r.png",
             norm_strength=0.58, ubin=1.0, ao_mix=0.24)
    buat_pbr("MSJ_Beton_Atap_Sayap", TEX_DIR / "beton_atap_d.png", TEX_DIR / "beton_atap_n.png", TEX_DIR / "beton_atap_r.png",
             norm_strength=0.52, ubin=12.0, ao_mix=0.24)
    buat_pbr("MSJ_Beton_Talang", tint_hex="#7c8084", rough_val=0.86, ao_mix=0.35)
    buat_pbr("MSJ_Plaza_Krem", REK_TEX_DIR / "plaza_granit_krem_d.png", REK_TEX_DIR / "plaza_granit_krem_n.png", REK_TEX_DIR / "plaza_granit_krem_r.png",
             tint_hex="#f3efe5", norm_strength=0.40, ubin=3.2, ao_mix=0.18, coat=0.10)
    buat_pbr("MSJ_Tangga_Abu", TEX_DIR / "granit_tangga_abu_d.png", TEX_DIR / "granit_tangga_abu_n.png", None,
             rough_val=0.62, norm_strength=0.46, ubin=2.4, ao_mix=0.22)
    buat_pbr("MSJ_Rumput", REK_TEX_DIR / "rumput_emerald_d.png", REK_TEX_DIR / "rumput_emerald_n.png", None,
             tint_hex="#b8d0a4", rough_val=0.90, norm_strength=0.48, ubin=3.6, ao_mix=0.18)
    buat_pbr("MSJ_Tanah", tint_hex="#3c2f22", rough_val=0.95)
    buat_pbr("MSJ_Aspal", tint_hex="#44484e", rough_val=0.88)

    # Clean translucent architectural glazing (sharp Krawangan contrast + clear warm prayer hall interior!)
    buat_pbr("MSJ_Kaca_Arsitektur", tint_hex="#46687c", rough_val=0.05, metallic=0.12, coat=0.85, coat_rough=0.03,
             alpha_val=0.28, dua_sisi=True)
    # Di foto drone siang hari bidang di balik kerawang terbaca abu sedang, bukan hitam
    buat_pbr("MSJ_Kaca_Drum", tint_hex="#7d8890", rough_val=0.12, metallic=0.06, coat=0.40, coat_rough=0.08,
             alpha_val=0.40, dua_sisi=True)
    buat_pbr("MSJ_Kaca_Pintu", tint_hex="#7298ae", rough_val=0.04, metallic=0.08, coat=0.90, coat_rough=0.02,
             alpha_val=0.26, dua_sisi=True)

    # Canopies, wood, metals
    buat_pbr("MSJ_Plafon_Kayu", tint_hex="#4c3322", rough_val=0.56, ao_mix=0.32)
    buat_pbr("MSJ_Kanopi_PTFE", tint_hex="#f2f5f8", rough_val=0.28, metallic=0.03, coat=0.30, alpha_val=0.92, dua_sisi=True)
    buat_pbr("MSJ_Kanopi_Poly", tint_hex="#dce9f4", rough_val=0.18, metallic=0.06, coat=0.52, alpha_val=0.72, dua_sisi=True)
    buat_pbr("MSJ_Atap_Gelap", tint_hex="#484e56", rough_val=0.62, ao_mix=0.28, dua_sisi=True)
    buat_pbr("MSJ_Baja_Putih", tint_hex="#eef1f4", rough_val=0.30, metallic=0.32)
    buat_pbr("MSJ_Galvanis", tint_hex="#aeb5bc", rough_val=0.38, metallic=0.78)
    buat_pbr("MSJ_Stainless", tint_hex="#d6dbe0", rough_val=0.18, metallic=0.92)
    buat_pbr("MSJ_Kusen_Gelap", tint_hex="#252a30", rough_val=0.34, metallic=0.55)
    buat_pbr("MSJ_Kusen_Putih", tint_hex="#f0f2f4", rough_val=0.28, metallic=0.28)

    # MEP, water tanks, AC condensers & louvers
    buat_pbr("MSJ_Toren_Biru", tint_hex="#1560b4", rough_val=0.30, coat=0.32, ao_mix=0.20)
    buat_pbr("MSJ_Toren_Navy", tint_hex="#17386e", rough_val=0.32, coat=0.28, ao_mix=0.20)
    buat_pbr("MSJ_Toren_Kuning", tint_hex="#deb64c", rough_val=0.34, coat=0.24, ao_mix=0.20)
    buat_pbr("MSJ_Pipa_PVC", tint_hex="#cfd4d8", rough_val=0.40, metallic=0.06)
    buat_pbr("MSJ_Pipa_Tembaga", tint_hex="#a66c48", rough_val=0.36, metallic=0.72)
    buat_pbr("MSJ_AC_Body", tint_hex="#e2dfd8", rough_val=0.46, metallic=0.12, ao_mix=0.22)
    buat_pbr("MSJ_AC_Tudung", tint_hex="#f2f3f0", rough_val=0.38, metallic=0.12, ao_mix=0.18, dua_sisi=True)
    buat_pbr("MSJ_AC_Front", TEX_DIR / "ac_front_d.png", TEX_DIR / "ac_front_n.png", None,
             rough_val=0.48, metallic=0.14, norm_strength=0.65, ubin=1.0, ao_mix=0.20)
    buat_pbr("MSJ_Louver_Vent", TEX_DIR / "louver_vent_d.png", TEX_DIR / "louver_vent_n.png", TEX_DIR / "louver_vent_r.png",
             metallic=0.36, norm_strength=0.75, ubin=0.85, ao_mix=0.26, dua_sisi=True)

    # Interior prayer hall, lights & site details
    buat_pbr("MSJ_Karpet_Shaf", TEX_DIR / "karpet_shaf_d.png", TEX_DIR / "karpet_shaf_n.png", None,
             rough_val=0.88, norm_strength=0.40, ubin=2.6, ao_mix=0.16)
    buat_pbr("MSJ_LED_Warm", tint_hex="#fff0ce", rough_val=0.16, emission_hex="#ffd688", emission_strength=6.8)
    buat_pbr("MSJ_LED_Cool", tint_hex="#eef6ff", rough_val=0.16, emission_hex="#dceeff", emission_strength=2.8)
    buat_pbr("MSJ_Sign_Biru", tint_hex="#185eb8", rough_val=0.32, coat=0.25)

    # Fountain, pots, umbrellas, foliage
    buat_pbr("MSJ_Air", tint_hex="#2d7a90", rough_val=0.05, coat=0.85, alpha_val=0.84, dua_sisi=True)
    buat_pbr("MSJ_Air_Pancuran", tint_hex="#d8eef6", rough_val=0.10, alpha_val=0.55, dua_sisi=True)
    buat_pbr("MSJ_Batu_Mancur", tint_hex="#8c8f82", rough_val=0.72, ao_mix=0.38)
    buat_pbr("MSJ_Pot_Keramik", tint_hex="#eceae2", rough_val=0.34, coat=0.26, ao_mix=0.20)
    buat_pbr("MSJ_Payung_Merah", tint_hex="#b83028", rough_val=0.66, dua_sisi=True)
    buat_pbr("MSJ_Payung_Biru", tint_hex="#1872ba", rough_val=0.66, dua_sisi=True)
    buat_pbr("MSJ_Kayu_Bangku", tint_hex="#8a5a34", rough_val=0.58, ao_mix=0.22)
    buat_pbr("MSJ_Daun_Hijau", tint_hex="#28622c", rough_val=0.58, dua_sisi=True)
    buat_pbr("MSJ_Daun_Hijau_2", tint_hex="#3e7e36", rough_val=0.55, dua_sisi=True)
    buat_pbr("MSJ_Daun_Merah", tint_hex="#942620", rough_val=0.54, dua_sisi=True)
    buat_pbr("MSJ_Daun_Kuning", tint_hex="#92a834", rough_val=0.56, dua_sisi=True)

    # Krawangan GRC filigree with crisp alpha cutout
    buat_pbr("MSJ_Krawangan_GRC", TEX_DIR / "krawangan_star_rgba.png", TEX_DIR / "krawangan_star_n.png", None,
             rough_val=0.68, norm_strength=0.76, ubin=1.0, ao_mix=0.24, alpha_cutout=True, dua_sisi=True)


# ------------------------------------------------------------------ HIERARCHY & MESH HELPERS
def _new_coll(name: str, parent_coll):
    c = bpy.data.collections.new(name)
    parent_coll.children.link(c)
    return c


def _link_obj(ob, coll):
    for old_c in list(ob.users_collection):
        old_c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob


def _make_part(name: str, g: Geo, parent, coll, shadow=True):
    ob = objek(name, g, parent)
    ob.visible_shadow = shadow
    _link_obj(ob, coll)
    return ob


def horseshoe_arch_pts(cx, cy, z_base, w_neck, w_belly, h_arch, n_side=16):
    pts = []
    for k in range(n_side + 1):
        t = k / n_side
        if t < 0.38:
            u = t / 0.38
            r_x = (w_neck * 0.5) + ((w_belly - w_neck) * 0.5) * math.sin(u * math.pi * 0.5)
            z = z_base + h_arch * 0.36 * u
        else:
            u = (t - 0.38) / 0.62
            r_x = (w_belly * 0.5) * ((1.0 - u) ** 0.72) * math.cos(u * math.pi * 0.5 * 0.45)
            z = z_base + h_arch * (0.36 + 0.64 * math.sin(u * math.pi * 0.5) ** 0.92)
        pts.append((cx - r_x, cy, z))
    for k in range(1, n_side + 1):
        px_l, py_l, pz_l = pts[n_side - k]
        pts.append((2.0 * cx - px_l, py_l, pz_l))
    return pts


def buat_silinder_krawangan(nama, induk, coll, radius, z0, z1, segs=64, u_reps=24.0, v_reps=0.917):
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    bot = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f.smooth = True
        u0, u1 = (i / segs) * u_reps, ((i + 1) / segs) * u_reps
        for loop, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, v_reps), (u0, v_reps))):
            loop[uv_layer].uv = uv
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials["MSJ_Krawangan_GRC"])
    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    coll.objects.link(ob)
    return ob


def buat_tympanum_horseshoe(nama, induk, coll, cx, cy, z_base, arc_pts, y_dir=-1):
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    center_v = bm.verts.new((cx, cy, z_base + 0.95))
    ring_v = [bm.verts.new((p[0], cy, p[2])) for p in arc_pts]
    for i in range(len(ring_v)):
        j = (i + 1) % len(ring_v)
        verts = (center_v, ring_v[i], ring_v[j]) if y_dir < 0 else (center_v, ring_v[j], ring_v[i])
        f = bm.faces.new(verts)
        for loop in f.loops:
            vx, _, vz = loop.vert.co
            loop[uv_layer].uv = ((vx - (cx - 2.0)) / 4.25, (vz - z_base) / 4.25)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials["MSJ_Krawangan_GRC"])
    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    coll.objects.link(ob)
    return ob


def buat_disk_uv(nama, induk, coll, radius, z_top, mat_name, segs=64, uv_span=32.0):
    """Planar top-down circular disk with clean [0..1] planar UVs (zero radial stretch)."""
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vc = bm.verts.new((0.0, 0.0, z_top))
    ring = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), z_top)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((vc, ring[i], ring[j]))
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_layer].uv = (co.x / uv_span + 0.5, co.y / uv_span + 0.5)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mat_name])
    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    coll.objects.link(ob)
    return ob


def buat_ac_unit_bank(g: Geo, bm_front, uv_front, cx, cy, z0, rot_deg, n_units=6):
    """Build a detailed rooftop bank of n_units 3D outdoor AC condensers on steel rails
    with copper/insulated piping, galvanized cable tray, UV-mapped front fan grilles,
    and an angled white protective canopy hood overhead (1:1 drone_09 & sat_z20_zoom).
    """
    ang = math.radians(rot_deg)
    ux, uy = math.cos(ang), math.sin(ang)     # along row (+u)
    vx, vy = -math.sin(ang), math.cos(ang)    # facing front (+v)

    def _pt(u, v, z):
        return (cx + ux * u + vx * v, cy + uy * u + vy * v, z)

    def _box_loc(u0, u1, v0, v1, za, zb, mat):
        pts = np.array([
            _pt(u0, v0, za), _pt(u1, v0, za), _pt(u1, v1, za), _pt(u0, v1, za),
            _pt(u0, v0, zb), _pt(u1, v0, zb), _pt(u1, v1, zb), _pt(u0, v1, zb),
        ], float)
        faces = [
            [0, 3, 2, 1], [4, 5, 6, 7],
            [0, 1, 5, 4], [2, 3, 7, 6],
            [3, 0, 4, 7], [1, 2, 6, 5],
        ]
        g.tambah(pts, faces, mat)

    pitch = 0.78
    row_len = n_units * pitch
    u_start = -0.5 * row_len

    # Galvanized steel mounting rail skid lifting condensers off waterproof roof
    for vr in (-0.16, 0.16):
        _box_loc(u_start - 0.10, -u_start + 0.10, vr - 0.04, vr + 0.04, z0, z0 + 0.12, "MSJ_Galvanis")
    for k in range(n_units + 1):
        uk = u_start + k * pitch
        _box_loc(uk - 0.03, uk + 0.03, -0.22, 0.22, z0, z0 + 0.10, "MSJ_Galvanis")

    # Individual 3D AC outdoor condenser units
    for k in range(n_units):
        uc = u_start + (k + 0.5) * pitch
        # Casing body + dark top louver cap + rear condenser coil louver
        _box_loc(uc - 0.34, uc + 0.34, -0.20, 0.18, z0 + 0.12, z0 + 0.88, "MSJ_AC_Body")
        _box_loc(uc - 0.35, uc + 0.35, -0.21, 0.19, z0 + 0.88, z0 + 0.92, "MSJ_Kusen_Gelap")
        _box_loc(uc - 0.32, uc + 0.32, -0.22, -0.19, z0 + 0.18, z0 + 0.84, "MSJ_Louver_Vent")
        # Crisp UV-mapped front fan grille quad on +v face
        q_bl = bm_front.verts.new(_pt(uc - 0.33, 0.186, z0 + 0.14))
        q_br = bm_front.verts.new(_pt(uc + 0.33, 0.186, z0 + 0.14))
        q_tr = bm_front.verts.new(_pt(uc + 0.33, 0.186, z0 + 0.86))
        q_tl = bm_front.verts.new(_pt(uc - 0.33, 0.186, z0 + 0.86))
        f = bm_front.faces.new((q_bl, q_br, q_tr, q_tl))
        for lp, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            lp[uv_front].uv = uv
        # Insulated copper & grey refrigerant riser pipes at rear of each condenser
        g.silinder(_pt(uc + 0.22, -0.24, z0 + 0.22), _pt(uc + 0.22, -0.24, z0 + 0.56), 0.018, "MSJ_Pipa_Tembaga", 6)
        g.silinder(_pt(uc + 0.16, -0.26, z0 + 0.20), _pt(uc + 0.16, -0.26, z0 + 0.52), 0.022, "MSJ_Pipa_PVC", 6)

    # Rear horizontal insulated refrigerant header & galvanized cable tray + roof penetration curb
    g.silinder(_pt(u_start, -0.34, z0 + 0.26), _pt(-u_start + 0.25, -0.34, z0 + 0.26), 0.032, "MSJ_Pipa_PVC", 8)
    g.silinder(_pt(u_start, -0.38, z0 + 0.34), _pt(-u_start + 0.25, -0.38, z0 + 0.34), 0.022, "MSJ_Pipa_Tembaga", 6)
    _box_loc(-u_start + 0.18, -u_start + 0.56, -0.52, -0.18, z0, z0 + 0.42, "MSJ_Beton_Talang")

    # 4 galvanized steel support posts + sloped white protective canopy hood (hugs units tightly per sat_z20_zoom!)
    u_h = 0.5 * row_len + 0.20
    v_back, v_front = -0.68, 0.78
    z_back, z_front = z0 + 1.22, z0 + 1.04
    for up in (-u_h + 0.18, 0.0, u_h - 0.18):
        g.silinder(_pt(up, v_back + 0.15, z0), _pt(up, v_back + 0.15, z_back - 0.02), 0.032, "MSJ_Galvanis", 8)
        g.silinder(_pt(up, v_front - 0.15, z0), _pt(up, v_front - 0.15, z_front - 0.02), 0.032, "MSJ_Galvanis", 8)
        g.batang(_pt(up, v_back + 0.15, z_back - 0.04), _pt(up, v_front - 0.15, z_front - 0.04), 0.030, 0.030, "MSJ_Galvanis")
    # Sloped thick white protective hood panel (closed solid slab!)
    thick = 0.07
    hood_pts = np.array([
        _pt(-u_h, v_back, z_back - thick), _pt(u_h, v_back, z_back - thick),
        _pt(u_h, v_front, z_front - thick), _pt(-u_h, v_front, z_front - thick),
        _pt(-u_h, v_back, z_back), _pt(u_h, v_back, z_back),
        _pt(u_h, v_front, z_front), _pt(-u_h, v_front, z_front),
    ], float)
    g.tambah(hood_pts, [
        [0, 3, 2, 1], [4, 5, 6, 7],
        [0, 1, 5, 4], [2, 3, 7, 6],
        [3, 0, 4, 7], [1, 2, 6, 5],
    ], "MSJ_AC_Tudung")


def buat_toren_bergaris(g: Geo, cx, cy, z_roof, r_tank, h_tank, z_stand, mat_tank):
    """Realistic ribbed cylindrical water tank (toren) on raised cross-braced steel frame + PVC manifold."""
    hs = z_stand - z_roof
    # Raised 4-leg cross-braced steel stand + concrete pad feet
    off = r_tank * 0.72
    corners = [(-off, -off), (off, -off), (off, off), (-off, off)]
    for dx, dy in corners:
        g.kotak((cx + dx, cy + dy, z_roof + 0.04), (0.20, 0.20, 0.08), "MSJ_Beton_Talang")
        g.silinder((cx + dx, cy + dy, z_roof + 0.06), (cx + dx, cy + dy, z_stand), 0.036, "MSJ_Kusen_Gelap", 8)
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        g.batang((cx + a[0], cy + a[1], z_stand - 0.04), (cx + b[0], cy + b[1], z_stand - 0.04), 0.038, 0.038, "MSJ_Kusen_Gelap")
        g.batang((cx + a[0], cy + a[1], z_roof + hs * 0.45), (cx + b[0], cy + b[1], z_roof + hs * 0.45), 0.022, 0.022, "MSJ_Kusen_Gelap")
    g.silinder((cx, cy, z_stand - 0.04), (cx, cy, z_stand + 0.02), r_tank * 1.02, "MSJ_Galvanis", 20)

    # Ribbed tank profile via lathe (bubut): base bevel, 4 structural horizontal stiffening ribs, shoulder dome, screw cap!
    h_cyl = h_tank * 0.78
    prof = [(r_tank * 0.96, 0.0), (r_tank, 0.06)]
    for ri in range(4):
        zb = h_cyl * (0.16 + ri * 0.21)
        prof.extend([
            (r_tank, zb - 0.04),
            (r_tank * 1.035, zb),
            (r_tank * 0.965, zb + 0.035),
            (r_tank, zb + 0.07),
        ])
    prof.extend([
        (r_tank, h_cyl),
        (r_tank * 0.88, h_cyl + h_tank * 0.10),
        (r_tank * 0.62, h_cyl + h_tank * 0.16),
        (r_tank * 0.28, h_tank - 0.08),
        (r_tank * 0.28, h_tank),
        (0.0, h_tank),
    ])
    g.bubut(prof, mat_tank, 24, (cx, cy, z_stand + 0.02))
    # Dark screw manhole cap on top
    g.silinder((cx, cy, z_stand + h_tank), (cx, cy, z_stand + h_tank + 0.08), r_tank * 0.29, "MSJ_Kusen_Gelap", 16)
    # Outlet & overflow PVC riser pipes
    g.silinder((cx + r_tank + 0.10, cy, z_roof + 0.04), (cx + r_tank + 0.10, cy, z_stand + h_cyl * 0.85), 0.034, "MSJ_Pipa_PVC", 8)
    g.batang((cx + r_tank * 0.92, cy, z_stand + 0.14), (cx + r_tank + 0.12, cy, z_stand + 0.14), 0.032, 0.032, "MSJ_Pipa_PVC")
    g.batang((cx + r_tank * 0.92, cy, z_stand + h_cyl * 0.85), (cx + r_tank + 0.12, cy, z_stand + h_cyl * 0.85), 0.026, 0.026, "MSJ_Pipa_PVC")


def buat_jendela_berbingkai(g: Geo, g_int: Geo, axis: str, pos_fixed: float, c0: float, c1: float,
                            z0: float, z1: float, n_cols: int = 3, n_rows: int = 2,
                            outward_sign: float = 1.0, frame_mat: str = "MSJ_Kusen_Putih",
                            glass_mat: str = "MSJ_Kaca_Arsitektur", add_room: bool = True):
    """Architectural framed multi-pane window mounted cleanly on an X- or Y-aligned facade
    with outer reveal casing, sill drip, mullions, transoms, translucent glass & warm lit interior backing!
    axis = 'X' means facade is perpendicular to X (fixed X = pos_fixed, span along Y = c0..c1).
    axis = 'Y' means facade is perpendicular to Y (fixed Y = pos_fixed, span along X = c0..c1).
    """
    s = outward_sign

    def _b(depth0, depth1, u0, u1, za, zb, mat):
        d0, d1 = pos_fixed + s * depth0, pos_fixed + s * depth1
        if d0 > d1:
            d0, d1 = d1, d0
        if axis == 'X':
            g.balok((d0, u0, za), (d1, u1, zb), mat)
        else:
            g.balok((u0, d0, za), (u1, d1, zb), mat)

    def _b_int(depth0, depth1, u0, u1, za, zb, mat):
        d0, d1 = pos_fixed + s * depth0, pos_fixed + s * depth1
        if d0 > d1:
            d0, d1 = d1, d0
        if axis == 'X':
            g_int.balok((d0, u0, za), (d1, u1, zb), mat)
        else:
            g_int.balok((u0, d0, za), (u1, d1, zb), mat)

    # Warm interior room backing right behind the glazing (NEVER pitch-black!)
    if add_room:
        _b_int(0.005, 0.045, c0 + 0.04, c1 - 0.04, z0 + 0.04, z1 - 0.04, "MSJ_Interior_Dinding")
        # Subtle warm interior light band near window top
        _b_int(0.045, 0.060, c0 + 0.25, c1 - 0.25, z1 - 0.26, z1 - 0.14, "MSJ_LED_Warm")

    # Translucent glass pane
    _b(0.065, 0.090, c0 + 0.04, c1 - 0.04, z0 + 0.04, z1 - 0.04, glass_mat)

    # Deep outer frame perimeter & protruding sill
    _b(-0.02, 0.18, c0 - 0.07, c1 + 0.07, z0 - 0.07, z0 + 0.05, frame_mat)
    _b(-0.02, 0.15, c0 - 0.07, c1 + 0.07, z1 - 0.05, z1 + 0.06, frame_mat)
    _b(-0.02, 0.15, c0 - 0.07, c0 + 0.05, z0, z1, frame_mat)
    _b(-0.02, 0.15, c1 - 0.05, c1 + 0.07, z0, z1, frame_mat)

    # Vertical mullions & horizontal transoms
    for i in range(1, n_cols):
        um = c0 + (c1 - c0) * (i / n_cols)
        _b(0.075, 0.135, um - 0.032, um + 0.032, z0 + 0.04, z1 - 0.04, frame_mat)
    for j in range(1, n_rows):
        zm = z0 + (z1 - z0) * (j / n_rows)
        _b(0.075, 0.135, c0 + 0.04, c1 - 0.04, zm - 0.030, zm + 0.030, frame_mat)


def buat_pintu_kaca_berbingkai(g: Geo, g_int: Geo, g_micro: Geo, axis: str, pos_fixed: float,
                               c_mid: float, w_door: float, z0: float, h_door: float = 2.45,
                               outward_sign: float = 1.0, frame_mat: str = "MSJ_Kusen_Gelap"):
    """Recessed aluminum-framed double glass door with transom, stainless pull handles,
    mini canopy overhang, granite threshold & warm lit interior backing."""
    s = outward_sign
    c0, c1 = c_mid - w_door * 0.5, c_mid + w_door * 0.5
    z1 = z0 + h_door
    z_tr = z0 + h_door * 0.78

    def _b(target, depth0, depth1, u0, u1, za, zb, mat):
        d0, d1 = pos_fixed + s * depth0, pos_fixed + s * depth1
        if d0 > d1:
            d0, d1 = d1, d0
        if axis == 'X':
            target.balok((d0, u0, za), (d1, u1, zb), mat)
        else:
            target.balok((u0, d0, za), (u1, d1, zb), mat)

    # Warm interior hallway backing
    _b(g_int, 0.005, 0.045, c0 + 0.05, c1 - 0.05, z0 + 0.04, z1 - 0.04, "MSJ_Interior_Dinding")
    _b(g_int, 0.045, 0.058, c0 + 0.20, c1 - 0.20, z1 - 0.30, z1 - 0.18, "MSJ_LED_Warm")
    # Translucent glass door leaves
    _b(g, 0.065, 0.095, c0 + 0.06, c1 - 0.06, z0 + 0.06, z1 - 0.05, "MSJ_Kaca_Pintu")
    # Crisp aluminum door frame + center meeting stile + transom bar + bottom kickplate
    _b(g, -0.02, 0.16, c0 - 0.06, c0 + 0.06, z0, z1 + 0.06, frame_mat)
    _b(g, -0.02, 0.16, c1 - 0.06, c1 + 0.06, z0, z1 + 0.06, frame_mat)
    _b(g, -0.02, 0.16, c0 - 0.06, c1 + 0.06, z1 - 0.06, z1 + 0.06, frame_mat)
    _b(g, 0.07, 0.14, c0 + 0.05, c1 - 0.05, z_tr - 0.035, z_tr + 0.035, frame_mat)
    _b(g, 0.07, 0.14, c_mid - 0.035, c_mid + 0.035, z0 + 0.04, z_tr, frame_mat)
    _b(g, 0.07, 0.13, c0 + 0.05, c1 - 0.05, z0 + 0.02, z0 + 0.18, frame_mat)
    # Mini architectural entrance overhang + granite step
    _b(g, -0.02, 0.72, c0 - 0.28, c1 + 0.28, z1 + 0.12, z1 + 0.26, "MSJ_Putih")
    _b(g, 0.00, 0.55, c0 - 0.22, c1 + 0.22, z0 - 0.14, z0 + 0.02, "MSJ_Tangga_Abu")
    # Stainless door pull handles (no-shadow micro detail)
    for dh in (-0.12, 0.12):
        _b(g_micro, 0.13, 0.17, c_mid + dh - 0.015, c_mid + dh + 0.015, z0 + 0.92, z0 + 1.48, "MSJ_Stainless")


def buat_louver_panel(g: Geo, axis: str, pos_fixed: float, c0: float, c1: float,
                      z0: float, z1: float, outward_sign: float = 1.0):
    """Framed architectural horizontal metal ventilation louver panel (Wudhu / service wings)."""
    s = outward_sign

    def _b(depth0, depth1, u0, u1, za, zb, mat):
        d0, d1 = pos_fixed + s * depth0, pos_fixed + s * depth1
        if d0 > d1:
            d0, d1 = d1, d0
        if axis == 'X':
            g.balok((d0, u0, za), (d1, u1, zb), mat)
        else:
            g.balok((u0, d0, za), (u1, d1, zb), mat)

    _b(0.02, 0.08, c0 + 0.04, c1 - 0.04, z0 + 0.04, z1 - 0.04, "MSJ_Louver_Vent")
    _b(-0.02, 0.14, c0 - 0.05, c1 + 0.05, z0 - 0.05, z0 + 0.04, "MSJ_Kusen_Gelap")
    _b(-0.02, 0.14, c0 - 0.05, c1 + 0.05, z1 - 0.04, z1 + 0.05, "MSJ_Kusen_Gelap")
    _b(-0.02, 0.14, c0 - 0.05, c0 + 0.04, z0, z1, "MSJ_Kusen_Gelap")
    _b(-0.02, 0.14, c1 - 0.04, c1 + 0.05, z0, z1, "MSJ_Kusen_Gelap")


def buat_segmen_koridor(g: Geo, x_center: float, w_corr: float, y0: float, y1: float,
                        z_floor_0: float, z_floor_1: float, h_clear: float = 2.78,
                        pitch_dz: float = 0.16, post_y_coords=None):
    """High-detail stepped covered plaza corridor segment:
    bolted square steel base plates, tubular white columns, longitudinal steel RHS edge beams,
    transverse structural purlins every ~1.25 m, slight roof drainage slope, and translucent
    frosted white/ice polycarbonate panels (1:1 drone_02, drone_05, drone_11).
    """
    hw = w_corr * 0.5
    z_r0 = max(z_floor_0, z_floor_1) + h_clear
    z_r1 = z_r0 + pitch_dz
    if post_y_coords is None:
        post_y_coords = [(y0 + 0.36, z_floor_0), (y1 - 0.36, z_floor_1)]

    # Columns with bolted steel base plates sitting solidly on exact floor elevation
    for py, zf in post_y_coords:
        for side_x in (-1, 1):
            px = x_center + side_x * (hw - 0.12)
            z_top = z_r0 if side_x < 0 else z_r1
            g.kotak((px, py, zf + 0.025), (0.24, 0.24, 0.05), "MSJ_Galvanis")
            g.silinder((px, py, zf + 0.04), (px, py, z_top - 0.04), 0.062, "MSJ_Baja_Putih", 10)
        # Cross-tie beam between column pair
        g.batang((x_center - hw + 0.12, py, z_r0 - 0.06), (x_center + hw - 0.12, py, z_r1 - 0.06),
                 0.048, 0.048, "MSJ_Baja_Putih")

    # Longitudinal steel side fascia beams
    g.kotak((x_center - hw + 0.05, 0.5 * (y0 + y1), z_r0), (0.10, y1 - y0, 0.13), "MSJ_Baja_Putih")
    g.kotak((x_center + hw - 0.05, 0.5 * (y0 + y1), z_r1), (0.10, y1 - y0, 0.13), "MSJ_Baja_Putih")
    # End fascia trims
    for ye in (y0 + 0.04, y1 - 0.04):
        g.batang((x_center - hw, ye, z_r0 + 0.02), (x_center + hw, ye, z_r1 + 0.02), 0.055, 0.055, "MSJ_Baja_Putih")

    # Transverse steel purlins every ~1.25 m
    n_purlin = max(3, int(round((y1 - y0) / 1.25)) + 1)
    for yp in np.linspace(y0 + 0.12, y1 - 0.12, n_purlin):
        g.batang((x_center - hw + 0.08, float(yp), z_r0 + 0.01), (x_center + hw - 0.08, float(yp), z_r1 + 0.01),
                 0.032, 0.032, "MSJ_Baja_Putih")

    # Slightly sloped solid thin translucent polycarbonate roof sheet (top + bottom + edges)
    th = 0.036
    xL, xR = x_center - hw + 0.06, x_center + hw - 0.06
    p_pts = np.array([
        (xL, y0 + 0.04, z_r0 + 0.03), (xR, y0 + 0.04, z_r1 + 0.03),
        (xR, y1 - 0.04, z_r1 + 0.03), (xL, y1 - 0.04, z_r0 + 0.03),
        (xL, y0 + 0.04, z_r0 + 0.03 + th), (xR, y0 + 0.04, z_r1 + 0.03 + th),
        (xR, y1 - 0.04, z_r1 + 0.03 + th), (xL, y1 - 0.04, z_r0 + 0.03 + th),
    ], float)
    g.tambah(p_pts, [
        [0, 3, 2, 1], [4, 5, 6, 7],
        [0, 1, 5, 4], [2, 3, 7, 6],
        [3, 0, 4, 7], [1, 2, 6, 5],
    ], "MSJ_Kanopi_Poly")


def railing_stainless_3bar(g_micro: Geo, x0, y0, z0, x1, y1, z1, h=0.95):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.hypot(dx, dy)
    n_post = max(2, int(round(L / 1.65)) + 1)
    for i in range(n_post):
        t = i / (n_post - 1)
        px, py, pz = x0 + dx * t, y0 + dy * t, z0 + dz * t
        g_micro.silinder((px, py, pz), (px, py, pz + h), 0.022, "MSJ_Stainless", 8)
    for hz, rad in [(h, 0.026), (h * 0.68, 0.014), (h * 0.44, 0.014), (h * 0.22, 0.014)]:
        g_micro.batang((x0, y0, z0 + hz), (x1, y1, z1 + hz), rad, rad, "MSJ_Stainless")


def semak_tropis_halus(g: Geo, pos, radius=0.44, tinggi=0.48, mat_a="MSJ_Daun_Hijau", mat_b="MSJ_Daun_Hijau_2",
                       n_leaf=48, seed=1):
    rng = np.random.default_rng(seed)
    cx, cy, cz = pos
    # Compact rooted base foliage core seated cleanly in soil (ZERO floating gap!)
    g.bola((cx, cy, cz + tinggi * 0.22), (radius * 0.52, radius * 0.52, tinggi * 0.26), mat_a, 8, 5)
    for i in range(n_leaf):
        th = rng.uniform(0, 2 * math.pi)
        u = (i / max(n_leaf - 1, 1)) ** 0.70
        rr = u * radius * rng.uniform(0.72, 1.06)
        h_env = math.sqrt(max(0.04, 1.0 - (rr / max(radius * 1.12, 0.1)) ** 2))
        lz = cz + (0.02 + 0.96 * h_env * rng.uniform(0.45, 1.0)) * tinggi
        lx = cx + math.cos(th) * rr * 0.84
        ly = cy + math.sin(th) * rr * 0.84
        w = rng.uniform(0.11, 0.20)
        g.kotak(
            (lx, ly, lz), (w, w * 0.60, 0.016),
            mat_a if i % 2 == 0 else mat_b,
            R=(rng.uniform(-45, 45), rng.uniform(-45, 45), math.degrees(th)),
        )


def pot_keramik_semak(g: Geo, x, y, z0, seed=1):
    g.bubut([(0.22, 0.0), (0.35, 0.22), (0.38, 0.44), (0.32, 0.54), (0.29, 0.56)], "MSJ_Pot_Keramik", 16, (x, y, z0))
    semak_tropis_halus(g, (x, y, z0 + 0.48), 0.46, 0.50, "MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2", n_leaf=48, seed=seed)


def payung_taman_set(g: Geo, x, y, z0, mat="MSJ_Payung_Biru", r=1.40):
    """Patio umbrella + weighted base + round café table + 3 patio stools (drone_01, drone_07, sat_z20)."""
    # Weighted granite base & stainless pole
    g.silinder((x, y, z0), (x, y, z0 + 0.10), 0.34, "MSJ_Tangga_Abu", 12)
    g.silinder((x, y, z0 + 0.08), (x, y, z0 + 2.52), 0.036, "MSJ_Stainless", 8)
    # Round patio table
    g.silinder((x, y, z0 + 0.72), (x, y, z0 + 0.77), 0.56, "MSJ_Putih", 16)
    # 3 patio stools around table
    for k in range(3):
        a = math.radians(k * 120.0 + 25.0)
        sx, sy = x + math.cos(a) * 0.82, y + math.sin(a) * 0.82
        g.silinder((sx, sy, z0), (sx, sy, z0 + 0.44), 0.025, "MSJ_Kusen_Gelap", 6)
        g.silinder((sx, sy, z0 + 0.42), (sx, sy, z0 + 0.47), 0.20, "MSJ_Kayu_Bangku", 10)
    # Umbrella canopy + subtle finial
    g.bubut([(r, 0.0), (r * 0.68, 0.34), (0.12, 0.54), (0.0, 0.58)], mat, 8, (x, y, z0 + 2.08))


def _decimate_object(ob, ratio: float):
    """Apply Collapse Decimate modifier cleanly to a template mesh object."""
    mod = ob.modifiers.new("Decimate_Foliage", "DECIMATE")
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = ratio
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me_eval = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old_me = ob.data
    ob.modifiers.clear()
    ob.data = me_eval
    if old_me.users == 0:
        bpy.data.meshes.remove(old_me)


def instance_glb_prop(glb_path: Path, parent, coll, placements, decimate_tajuk_ratio: float = None):
    if not glb_path.exists():
        print(f"[WARN] GLB asset not found: {glb_path}")
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_obs = [o for o in imported if o.type == 'MESH']
    if not mesh_obs:
        return
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass
    if decimate_tajuk_ratio is not None:
        for o in mesh_obs:
            if "tajuk" in o.name.lower() or len(o.data.polygons) > 10000:
                _decimate_object(o, decimate_tajuk_ratio)
    templates = [(o.data, o.matrix_world.copy()) for o in mesh_obs]
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for m_i, (me, rel_m) in enumerate(templates):
            ob = bpy.data.objects.new(f"{glb_path.stem}_{idx:02d}_{m_i}", me)
            ob.matrix_world = root_m @ rel_m
            ob.parent = parent
            coll.objects.link(ob)


def instance_bushy_plaza_palms(glb_path: Path, parent, coll, placements):
    """Customize `palem_raja_detail.glb` into realistic shorter, fuller, wide-canopy
    date/fan plaza palms (height ~5.8-7.2 m, stocky ~3.4 m trunk, double-tier lush wide crown)
    matching drone_02, drone_05, drone_07 & sat_z20_zoom — NEVER skinny towering poles!
    """
    if not glb_path.exists():
        print(f"[WARN] Palm GLB not found: {glb_path}")
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_obs = [o for o in imported if o.type == 'MESH']
    if not mesh_obs:
        return
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    trunk_tpl = None
    crown_tpl = None
    for o in mesh_obs:
        if "batang" in o.name.lower():
            trunk_tpl = (o.data, o.matrix_world.copy())
        elif "tajuk" in o.name.lower():
            crown_tpl = (o.data, o.matrix_world.copy())
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)

    if trunk_tpl is None or crown_tpl is None:
        return

    me_tr, m_tr = trunk_tpl
    me_cr, m_cr = crown_tpl

    # Batang spans Z=[0, 10.0] (green crownshaft top at 8.4..10.0), Tajuk spans Z=[8.58, 11.60].
    # Shorten Batang Z to 0.30 (top = 3.00 m, natural XY = 0.98), and wrap TWO lush rotated Tajuk frond tiers
    # cleanly down over the crownshaft collar (Z = 3.05 & 2.66) like real bushy date palms in drone_05 & drone_07!
    tr_adj = Matrix.Diagonal((0.98, 0.98, 0.30, 1.0)) @ m_tr
    cr_origin_z = 8.95
    cr_adj_upper = (
        Matrix.Translation((0.0, 0.0, 3.06))
        @ Matrix.Diagonal((1.14, 1.14, 1.04, 1.0))
        @ Matrix.Translation((0.0, 0.0, -cr_origin_z))
        @ m_cr
    )
    cr_adj_lower = (
        Matrix.Translation((0.0, 0.0, 2.66))
        @ Matrix.Rotation(math.radians(34.0), 4, 'Z')
        @ Matrix.Diagonal((1.08, 1.08, 0.90, 1.0))
        @ Matrix.Translation((0.0, 0.0, -cr_origin_z))
        @ m_cr
    )

    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for tag, me, adj_m in [
            ("Batang", me_tr, tr_adj),
            ("TajukA", me_cr, cr_adj_upper),
            ("TajukB", me_cr, cr_adj_lower),
        ]:
            ob = bpy.data.objects.new(f"Palem_Plaza_{idx:02d}_{tag}", me)
            ob.matrix_world = root_m @ adj_m
            ob.parent = parent
            coll.objects.link(ob)


# ------------------------------------------------------------------ BUILDER UTAMA V4
def buat_masjid_ulul_azmi_v4(t=DETAIL):
    """Masjid Ulul 'Azmi UNAIR Kampus C — V4 Modular Ultra-Detail Architecture."""
    daftar_material_masjid()
    scene = bpy.context.scene

    # 5 Clean Outliner Collections
    c_tapak = _new_coll("Masjid_01_Tapak", scene.collection)
    c_utama = _new_coll("Masjid_02_Drum_Atap_Paviliun", scene.collection)
    c_sayap = _new_coll("Masjid_03_Menara_Sayap", scene.collection)
    c_det = _new_coll("Masjid_04_Koridor_Signage_Interior_Detail", scene.collection)
    c_veg = _new_coll("Masjid_05_Vegetasi_Perabot", scene.collection)

    akar = akar_bangunan("Masjid_Ulul_Azmi_UNAIR", lantai=3, tinggi_lantai=4.2)

    # Shared accumulators for interior (`11`) & micro no-shadow details (`12`)
    g11 = Geo()
    g12 = Geo()

    # ================================================================== 01. TAPAK, PLAZA, TANGGA & AIR MANCUR
    g01 = Geo()
    # Site asphalt perimeter & cream granite apron
    tapak(g01, t, persegi(-36.5, -46.5, 36.5, 26.5), 0.08, "MSJ_Aspal", "MSJ_Tangga_Abu", z0=0.0)
    tapak(g01, t, persegi(-28.5, -44.0, 31.5, 21.5), 0.14, "MSJ_Plaza_Krem", "MSJ_Tangga_Abu", z0=0.06)

    # 3 Stepped Plaza Terraces facing ESE (-Y): Z = 1.45 -> 2.75 -> 4.00
    tapak(g01, t, persegi(-15.5, -36.5, 15.5, -18.0), 1.45, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    tangga(g01, (0.0, -38.9, 0.14), (0, 1), 27.0, 8, "MSJ_Tangga_Abu", tanjak=0.164, injak=0.30)

    tapak(g01, t, persegi(-15.5, -29.5, 15.5, -16.0), 2.75, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=1.45)
    tangga(g01, (0.0, -31.9, 1.45), (0, 1), 27.0, 8, "MSJ_Tangga_Abu", tanjak=0.162, injak=0.30)

    # L2 Grand Serambi Platform (Y = -22.5..-8.0, beneath origami front canopy)
    tapak(g01, t, persegi(-16.5, -22.5, 16.5, -8.0), Z_L2, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=2.75)
    tangga(g01, (-0.4, -24.8, 2.75), (0, 1), 14.8, 8, "MSJ_Tangga_Abu", tanjak=0.156, injak=0.29)

    # Stepped right side ramp/walkway podium supporting the 4-tier Far-Right Corridor (X = 14.7..17.7)
    for y_a, y_b, z_r in [(-19.8, -14.6, 3.60), (-25.0, -19.8, 2.75), (-30.5, -25.0, 1.85), (-36.4, -30.5, 0.95)]:
        tapak(g01, t, persegi(14.7, y_a, 17.7, y_b), z_r, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    # Connecting stairs between right side stepped walkway terraces
    tangga(g01, (16.2, -37.6, 0.14), (0, 1), 2.6, 5, "MSJ_Tangga_Abu", tanjak=0.162, injak=0.28)
    tangga(g01, (16.2, -31.7, 0.95), (0, 1), 2.6, 5, "MSJ_Tangga_Abu", tanjak=0.180, injak=0.26)
    tangga(g01, (16.2, -26.2, 1.85), (0, 1), 2.6, 5, "MSJ_Tangga_Abu", tanjak=0.180, injak=0.26)
    tangga(g01, (16.2, -21.0, 2.75), (0, 1), 2.6, 5, "MSJ_Tangga_Abu", tanjak=0.170, injak=0.26)
    tangga(g01, (16.2, -15.4, 3.60), (0, 1), 2.6, 3, "MSJ_Tangga_Abu", tanjak=0.133, injak=0.28)

    # Under-plaza access tunnel portal left of upper stairs (drone_11 — warm lit alcove + blue sign!)
    g01.balok((-11.8, -22.75, 1.45), (-11.35, -22.20, 3.92), "MSJ_Slate_Gelap")
    g01.balok((-8.95, -22.75, 1.45), (-8.50, -22.20, 3.92), "MSJ_Slate_Gelap")
    g01.balok((-11.8, -22.80, 3.48), (-8.50, -22.20, 3.96), "MSJ_Slate_Gelap")
    g11.balok((-11.35, -22.30, 1.45), (-8.95, -20.50, 3.48), "MSJ_Krem_Dalam")
    g11.balok((-11.30, -22.25, 1.45), (-9.00, -20.60, 1.52), "MSJ_Tangga_Abu")
    g12.balok((-10.8, -22.15, 3.36), (-9.5, -21.95, 3.44), "MSJ_LED_Warm")
    g01.kotak((-10.15, -22.82, 3.70), (0.62, 0.04, 0.28), "MSJ_Sign_Biru")

    # Granite accent inlay bands on plaza terraces
    for sy_b, sz_b in [(-34.6, 1.46), (-32.4, 1.46), (-27.8, 2.76), (-25.5, 2.76), (-20.4, 4.01)]:
        g01.kotak((0.0, sy_b, sz_b), (28.0, 0.48, 0.02), "MSJ_Tangga_Abu")

    # Stair railings -> g12 (visible_shadow=False!)
    for rx_r in (-7.9, 7.1):
        railing_stainless_3bar(g12, rx_r, -24.9, 2.75, rx_r, -22.5, Z_L2, h=0.95)
    for rx_r in (-13.4, -2.0, 13.4):
        railing_stainless_3bar(g12, rx_r, -32.0, 1.45, rx_r, -29.5, 2.75, h=0.95)
        railing_stainless_3bar(g12, rx_r, -39.0, 0.14, rx_r, -36.5, 1.45, h=0.95)
    railing_stainless_3bar(g12, -11.5, -22.8, 4.00, -8.0, -22.8, 4.00, h=0.95)

    # Classical Tiered Stone Fountain & Lawn Garden right of upper stairs (X=11.4, Y=-23.0, drone_04 & drone_08)
    fx, fy, fz = 11.4, -23.0, 2.75
    tapak(g01, t, persegi(8.4, -26.2, 14.5, -19.8), fz + 0.14, "MSJ_Rumput", "MSJ_Slate_Gelap", z0=fz)
    g01.silinder((fx, fy, fz + 0.12), (fx, fy, fz + 0.64), 1.68, "MSJ_Batu_Mancur", 32)
    g01.bubut([(1.74, 0.0), (1.76, 0.08), (1.46, 0.10), (1.44, 0.0)], "MSJ_Batu_Mancur", 32, (fx, fy, fz + 0.60))
    g01.silinder((fx, fy, fz + 0.44), (fx, fy, fz + 0.64), 1.46, "MSJ_Air", 32)
    g01.bubut([
        (0.48, 0.0), (0.36, 0.24), (0.24, 0.90), (0.86, 1.16), (1.02, 1.38),
        (0.90, 1.48), (0.24, 1.42), (0.20, 2.18), (0.52, 2.40), (0.58, 2.56),
        (0.44, 2.62), (0.14, 2.70), (0.05, 2.94), (0.0, 2.96),
    ], "MSJ_Batu_Mancur", 28, (fx, fy, fz + 0.56))
    # Delicate parabolic water cascade arcs in g12 (no-shadow)
    for k in range(8):
        a = math.radians(k * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        p0 = (fx + 0.44 * ca, fy + 0.44 * sa, fz + 3.06)
        p1 = (fx + 0.68 * ca, fy + 0.68 * sa, fz + 2.66)
        p2 = (fx + 0.86 * ca, fy + 0.86 * sa, fz + 2.00)
        p3 = (fx + 1.02 * ca, fy + 1.02 * sa, fz + 1.44)
        p4 = (fx + 1.12 * ca, fy + 1.12 * sa, fz + 0.64)
        for qa, qb in ((p0, p1), (p1, p2), (p2, p3), (p3, p4)):
            g12.batang(qa, qb, 0.007, 0.007, "MSJ_Air_Pancuran")

    # 6 Square Slate Palm Planters on plaza terraces (aligned cleanly with corridors & stairs)
    palm_spots = [
        (-2.8, -33.0, 1.45), ( 2.2, -33.2, 1.45), ( 9.8, -33.4, 1.45),
        (-1.6, -27.2, 2.75), ( 3.2, -27.4, 2.75), ( 9.6, -28.0, 2.75),
    ]
    for px_p, py_p, pz_p in palm_spots:
        g01.balok((px_p - 0.90, py_p - 0.90, pz_p), (px_p + 0.90, py_p + 0.90, pz_p + 0.46), "MSJ_Slate_Gelap")
        g01.balok((px_p - 0.78, py_p - 0.78, pz_p + 0.40), (px_p + 0.78, py_p + 0.78, pz_p + 0.48), "MSJ_Rumput")

    _make_part("01_Tapak_Plaza_Tangga_AirMancur", g01, akar, c_tapak)

    # ================================================================== 02. DRUM UTAMA & KRAWANGAN GRC
    g02 = Geo()

    def _is_l2_open_arc(ang_d):
        a = ang_d % 360.0
        return (235.0 <= a <= 305.0) or (a <= 36.0 or a >= 342.0) or (158.0 <= a <= 218.0)

    # L1 Ground Floor Drum: open framed colonnade bays + translucent multi-pane windows showing warm L1 interior!
    # Build L1 drum wall as 16 vertical piers + spandrels so glass opens cleanly into L1 prayer hall (11)!
    n_l1 = 16
    r_w1 = 13.80
    for i in range(n_l1):
        a0 = 2.0 * math.pi * i / n_l1
        a1 = 2.0 * math.pi * (i + 1) / n_l1
        am = 0.5 * (a0 + a1)
        rdeg = math.degrees(am) + 90.0
        px, py = r_w1 * math.cos(am), r_w1 * math.sin(am)
        # Wall piers between bays
        px0, py0 = r_w1 * math.cos(a0), r_w1 * math.sin(a0)
        g02.kotak((px0, py0, 2.05), (1.35, 0.36, 3.85), "MSJ_Krem_Dalam", R=(0, 0, math.degrees(a0) + 90.0))
        # Upper lintel & lower apron sill
        g02.kotak((px, py, 3.56), (3.45, 0.36, 0.88), "MSJ_Krem_Dalam", R=(0, 0, rdeg))
        g02.kotak((px, py, 0.38), (3.45, 0.36, 0.52), "MSJ_Krem_Dalam", R=(0, 0, rdeg))
        # Translucent multi-pane glass window/door + crisp white mullions
        g02.kotak((px, py, 1.88), (2.40, 0.08, 2.48), "MSJ_Kaca_Arsitektur", R=(0, 0, rdeg))
        g02.kotak((px, py, 3.12), (2.52, 0.20, 0.12), "MSJ_Putih", R=(0, 0, rdeg))
        g02.kotak((px, py, 0.64), (2.52, 0.20, 0.10), "MSJ_Putih", R=(0, 0, rdeg))
        g02.kotak((px, py, 1.88), (0.08, 0.16, 2.48), "MSJ_Putih", R=(0, 0, rdeg))
        g02.kotak((px, py, 1.88), (2.44, 0.16, 0.07), "MSJ_Putih", R=(0, 0, rdeg))

    # 24 Sculpted White Perimeter Ground Columns + Rear Slate Feature Piers (drone_06 & sv_01)
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        cx_c, cy_c = 15.60 * math.cos(ang), 15.60 * math.sin(ang)
        if not (-13.4 < cy_c < -6.3 and abs(cx_c) > 9.0):
            g02.silinder((cx_c, cy_c, 0.14), (cx_c, cy_c, Z_L2), 0.30, "MSJ_Putih", 16)
            g02.silinder((cx_c, cy_c, 0.14), (cx_c, cy_c, 0.42), 0.36, "MSJ_Putih_Krem", 16)
            g02.kotak((cx_c, cy_c, 3.84), (0.78, 0.78, 0.24), "MSJ_Putih_Krem", R=(0, 0, math.degrees(ang)))
            if cy_c > 4.0 and i % 2 == 0:
                g02.kotak((cx_c, cy_c, 2.00), (0.94, 0.94, 3.85), "MSJ_Slate_Gelap", R=(0, 0, math.degrees(ang)))

    # L2 Serambi Drum Wall with Open Pointed-Arch Double Glass Doors (drone_04 & drone_11!)
    # Built bay-by-bay so doorways open cleanly into the warm lit L2 prayer hall (`11`)!
    n_l2 = 24
    r_w2 = 14.35
    door_arcs = list(np.linspace(-116, -64, 5)) + list(np.linspace(-8, 28, 3)) + list(np.linspace(174, 206, 3))

    def _near_door(ang_deg):
        for da in door_arcs:
            diff = (ang_deg - da + 180.0) % 360.0 - 180.0
            if abs(diff) < 5.5:
                return True
        return False

    for i in range(n_l2):
        ang_deg = -180.0 + (i + 0.5) * (360.0 / n_l2)
        if _near_door(ang_deg):
            continue
        ang = math.radians(ang_deg)
        rdeg = ang_deg + 90.0
        px, py = r_w2 * math.cos(ang), r_w2 * math.sin(ang)
        g02.kotak((px, py, 5.72), (2.95, 0.34, 3.44), "MSJ_Krem_Dalam", R=(0, 0, rdeg))

    for ang_deg in door_arcs:
        ang = math.radians(ang_deg)
        rdeg = ang_deg + 90.0
        px, py = r_w2 * math.cos(ang), r_w2 * math.sin(ang)
        tx, ty = -math.sin(ang), math.cos(ang)  # tangent
        # Flanking wall piers & upper lintel around open doorway
        for sd in (-1, 1):
            g02.kotak((px + tx * sd * 1.45, py + ty * sd * 1.45, 5.72), (0.85, 0.34, 3.44), "MSJ_Krem_Dalam", R=(0, 0, rdeg))
        g02.kotak((px, py, 7.26), (2.40, 0.34, 0.38), "MSJ_Krem_Dalam", R=(0, 0, rdeg))
        # Crisp white double glass door leaves (translucent — reveals warm illuminated prayer hall!)
        g02.kotak((px, py, 5.22), (2.10, 0.08, 2.38), "MSJ_Kaca_Pintu", R=(0, 0, rdeg))
        g02.kotak((px, py, 5.22), (0.08, 0.16, 2.40), "MSJ_Putih", R=(0, 0, rdeg))
        for sd in (-1, 1):
            g02.kotak((px + tx * sd * 1.06, py + ty * sd * 1.06, 5.22), (0.10, 0.18, 2.42), "MSJ_Putih", R=(0, 0, rdeg))
            # Stainless door pull handle in g12
            g12.kotak((px + tx * sd * 0.12 + math.cos(ang) * 0.10, py + ty * sd * 0.12 + math.sin(ang) * 0.10, 5.15),
                      (0.03, 0.06, 0.55), "MSJ_Stainless", R=(0, 0, rdeg))
        g02.kotak((px, py, 6.44), (2.30, 0.20, 0.12), "MSJ_Putih", R=(0, 0, rdeg))
        # Pointed Islamic arch transom window above double doors (drone_04 & drone_11!)
        g02.kotak((px, py, 6.80), (1.36, 0.08, 0.64), "MSJ_Kaca_Pintu", R=(0, 0, rdeg))
        g02.kotak((px + tx * (-0.72), py + ty * (-0.72), 6.82), (0.14, 0.22, 0.66), "MSJ_Putih", R=(0, 0, rdeg))
        g02.kotak((px + tx * (0.72), py + ty * (0.72), 6.82), (0.14, 0.22, 0.66), "MSJ_Putih", R=(0, 0, rdeg))
        g02.kotak((px, py, 7.14), (1.56, 0.22, 0.10), "MSJ_Putih", R=(0, 0, rdeg))
        # Wall-mounted dark acoustic speakers between front serambi doors (drone_04)
        if -118 <= ang_deg <= -62:
            ang_sp = math.radians(ang_deg + 6.5)
            g02.kotak((14.58 * math.cos(ang_sp), 14.58 * math.sin(ang_sp), 6.84), (0.32, 0.22, 0.46),
                      "MSJ_Kusen_Gelap", R=(0, 0, ang_deg + 96.5))

    # Rich dark wood-slat serambi ceiling soffit + warm recessed downlights in g12!
    g02.silinder((0.0, 0.0, 7.38), (0.0, 0.0, 7.48), 16.05, "MSJ_Plafon_Kayu", 56)
    for ang_l in np.linspace(-115, -65, 7):
        al = math.radians(ang_l)
        g12.silinder((15.25 * math.cos(al), 15.25 * math.sin(al), 7.35),
                     (15.25 * math.cos(al), 15.25 * math.sin(al), 7.38), 0.14, "MSJ_LED_Warm", 10)

    # Drum floor/gallery fascia belts & translucent tinted perimeter glazing behind Krawangan
    g02.silinder((0.0, 0.0, 3.82), (0.0, 0.0, 4.36), R_DRUM + 0.18, "MSJ_Putih", 64)
    g02.silinder((0.0, 0.0, 7.35), (0.0, 0.0, 7.80), R_DRUM + 0.08, "MSJ_Putih", 64)
    g02.silinder((0.0, 0.0, 7.50), (0.0, 0.0, 11.55), 15.72, "MSJ_Kaca_Drum", 56)
    for i in range(48):
        ang_mid = math.degrees(2 * math.pi * (i + 0.5) / 48)
        if _is_l2_open_arc(ang_mid):
            continue
        a0, a1 = 2 * math.pi * i / 48, 2 * math.pi * (i + 1) / 48
        r_gk = 15.72
        g02.bidang(
            (r_gk * math.cos(a0), r_gk * math.sin(a0), 4.35),
            (r_gk * math.cos(a1), r_gk * math.sin(a1), 4.35),
            (r_gk * math.cos(a1), r_gk * math.sin(a1), 7.55),
            (r_gk * math.cos(a0), r_gk * math.sin(a0), 7.55),
            "MSJ_Kaca_Drum",
        )

    # 24 vertical white pilasters dividing Krawangan bays
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        px, py = (R_DRUM + 0.04) * math.cos(ang), (R_DRUM + 0.04) * math.sin(ang)
        ang_d = math.degrees(ang)
        z_bot_p = 7.45 if _is_l2_open_arc(ang_d) else 4.35
        g02.kotak((px, py, (z_bot_p + 11.50) * 0.5), (0.22, 0.30, 11.50 - z_bot_p), "MSJ_Putih", R=(0, 0, ang_d))

    # Crisp clean parapet ring & bevelled coping (Z = 11.40..12.88)
    g02.silinder((0.0, 0.0, 11.40), (0.0, 0.0, 12.06), R_DRUM + 0.14, "MSJ_Putih", 64)
    n_par = 48
    r_mid = R_DRUM - 0.12
    seg_w = 2.0 * math.pi * r_mid / n_par + 0.06
    for i in range(n_par):
        ang = 2.0 * math.pi * (i + 0.5) / n_par
        px, py = r_mid * math.cos(ang), r_mid * math.sin(ang)
        g02.kotak((px, py, 12.43), (0.42, seg_w, 0.78), "MSJ_Putih", R=(0, 0, math.degrees(ang)))
        g02.kotak((px, py, 12.85), (0.50, seg_w, 0.08), "MSJ_Putih_Krem", R=(0, 0, math.degrees(ang)))

    p02 = _make_part("02_Drum_Utama_Krawangan_GRC", g02, akar, c_utama)
    # Nest lacy Krawangan GRC screens cleanly under `02_Drum_Utama_Krawangan_GRC`
    buat_silinder_krawangan("02b_Drum_Krawangan_Upper", p02, c_utama, R_DRUM + 0.01, 7.52, 11.42, segs=64, u_reps=24.0, v_reps=0.917)
    me_kb = bpy.data.meshes.new("02c_Drum_Krawangan_SideBack")
    bm_kb = bmesh.new()
    uv_kb = bm_kb.loops.layers.uv.new("UVMap")
    for i in range(64):
        ang_mid = math.degrees(2 * math.pi * (i + 0.5) / 64)
        if _is_l2_open_arc(ang_mid):
            continue
        a0, a1 = 2 * math.pi * i / 64, 2 * math.pi * (i + 1) / 64
        r_kb = R_DRUM + 0.01
        v0 = bm_kb.verts.new((r_kb * math.cos(a0), r_kb * math.sin(a0), 4.40))
        v1 = bm_kb.verts.new((r_kb * math.cos(a1), r_kb * math.sin(a1), 4.40))
        v2 = bm_kb.verts.new((r_kb * math.cos(a1), r_kb * math.sin(a1), 7.52))
        v3 = bm_kb.verts.new((r_kb * math.cos(a0), r_kb * math.sin(a0), 7.52))
        f = bm_kb.faces.new((v0, v1, v2, v3))
        f.smooth = True
        u0, u1 = (i / 64) * 24.0, ((i + 1) / 64) * 24.0
        for loop, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 0.734), (u0, 0.734))):
            loop[uv_kb].uv = uv
    bm_kb.normal_update()
    bm_kb.to_mesh(me_kb)
    bm_kb.free()
    me_kb.materials.append(bpy.data.materials["MSJ_Krawangan_GRC"])
    ob_kb = bpy.data.objects.new("02c_Drum_Krawangan_SideBack", me_kb)
    ob_kb.parent = p02
    c_utama.objects.link(ob_kb)

    # ================================================================== 03. ATAP DATAR & MEP ROOFTOP (24 AC + 4 HOODS + TOREN + HATCH + GUTTER)
    g03 = Geo()
    # Structural roof concrete substrate + perimeter drainage gutter curb & 8 rainwater drain scuppers
    g03.silinder((0.0, 0.0, 11.95), (0.0, 0.0, Z_ROOF - 0.01), R_DRUM - 0.30, "MSJ_Beton_Talang", 64)
    # Recessed perimeter concrete gutter channel formed by subtle inner curb ring (R = 15.20 m)
    n_gut = 48
    r_gut = 15.22
    gw_seg = 2.0 * math.pi * r_gut / n_gut + 0.04
    for i in range(n_gut):
        ang = 2.0 * math.pi * (i + 0.5) / n_gut
        g03.kotak((r_gut * math.cos(ang), r_gut * math.sin(ang), Z_ROOF + 0.05), (0.14, gw_seg, 0.10),
                  "MSJ_Beton_Talang", R=(0, 0, math.degrees(ang)))
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0 + 0.25
        g03.kotak((15.56 * math.cos(ang), 15.56 * math.sin(ang), Z_ROOF + 0.01), (0.34, 0.34, 0.04),
                  "MSJ_Kusen_Gelap", R=(0, 0, math.degrees(ang)))

    # 4 Banks totaling 24 Detailed 3D AC Outdoor Condensers + 4 Angled White Canopy Hoods
    # EXACT 1:1 satellite z=20 (rotated front=-Y) & drone_09 positions & near-horizontal orientation!
    bm_acf = bmesh.new()
    uv_acf = bm_acf.loops.layers.uv.new("UVMap")
    ac_banks = [
        (-9.8, -7.8,  -4.0, 6),   # SSW bank  (6 units)
        (-5.0,  8.6,  -4.0, 6),   # WNW bank  (6 units)
        ( 2.0,  8.2,  -4.0, 6),   # NNW bank  (6 units)
        ( 8.2, -7.2,  -4.0, 6),   # SE-E bank (6 units)
    ]
    for sx_a, sy_a, rot_a, n_u in ac_banks:
        buat_ac_unit_bank(g03, bm_acf, uv_acf, sx_a, sy_a, Z_ROOF, rot_a, n_units=n_u)

    # 2 Large Realistic Ribbed Blue/Navy Water Tanks on raised steel frames + 1 Cream/Yellow Tank (exact 1:1 sat_z20 & drone_09!)
    buat_toren_bergaris(g03,  4.2, -1.6, Z_ROOF, r_tank=0.88, h_tank=2.15, z_stand=Z_ROOF + 0.52, mat_tank="MSJ_Toren_Biru")
    buat_toren_bergaris(g03,  5.6, -0.3, Z_ROOF, r_tank=0.78, h_tank=1.88, z_stand=Z_ROOF + 0.46, mat_tank="MSJ_Toren_Navy")
    buat_toren_bergaris(g03, 11.6,  1.8, Z_ROOF, r_tank=0.76, h_tank=1.68, z_stand=Z_ROOF + 0.38, mat_tank="MSJ_Toren_Kuning")
    # Interconnecting PVC water manifold line + rooftop conduit runs (visible in drone_09!)
    g03.batang((4.2, -1.6, Z_ROOF + 0.24), (5.6, -0.3, Z_ROOF + 0.24), 0.036, 0.036, "MSJ_Pipa_PVC")
    g03.batang((5.6, -0.3, Z_ROOF + 0.10), (11.6, 1.8, Z_ROOF + 0.10), 0.034, 0.034, "MSJ_Pipa_PVC")
    g03.batang((4.2, -1.6, Z_ROOF + 0.08), (-9.2, -7.6, Z_ROOF + 0.08), 0.028, 0.028, "MSJ_Galvanis")
    g03.batang((4.2, -1.6, Z_ROOF + 0.08), ( 8.0, -7.0, Z_ROOF + 0.08), 0.028, 0.028, "MSJ_Galvanis")
    g03.batang((4.2, -1.6, Z_ROOF + 0.08), ( 2.0,  7.8, Z_ROOF + 0.08), 0.026, 0.026, "MSJ_Galvanis")

    # Rooftop Waterproof Access Hatch with Curb, Hinged Steel Lid & Grab Handle
    hx_r, hy_r = -1.6, 4.2
    g03.balok((hx_r - 0.72, hy_r - 0.62, Z_ROOF), (hx_r + 0.72, hy_r + 0.62, Z_ROOF + 0.38), "MSJ_Putih_Krem")
    g03.balok((hx_r - 0.78, hy_r - 0.68, Z_ROOF + 0.38), (hx_r + 0.78, hy_r + 0.68, Z_ROOF + 0.48), "MSJ_Galvanis")
    g03.batang((hx_r - 0.22, hy_r - 0.56, Z_ROOF + 0.54), (hx_r + 0.22, hy_r - 0.56, Z_ROOF + 0.54), 0.018, 0.018, "MSJ_Stainless")

    p03 = _make_part("03_Atap_Datar_MEP_AC_Toren", g03, akar, c_utama)
    # Planar weathered mossy/streaked circular concrete disk + AC fan grille mesh nested under `03`!
    buat_disk_uv("03b_Atap_Beton_Weathered_Disk", p03, c_utama, R_DRUM - 0.34, Z_ROOF + 0.004, "MSJ_Beton_Atap", segs=64, uv_span=31.0)
    me_acf = bpy.data.meshes.new("03c_AC_Front_Grilles")
    bm_acf.normal_update()
    bm_acf.to_mesh(me_acf)
    bm_acf.free()
    me_acf.materials.append(bpy.data.materials["MSJ_AC_Front"])
    ob_acf = bpy.data.objects.new("03c_AC_Front_Grilles", me_acf)
    ob_acf.parent = p03
    c_utama.objects.link(ob_acf)

    # ================================================================== 04. 2 PAVILIUN TRAVERTINE LENGKUNG (EXACT OSM)
    g04 = Geo()
    tymp_specs = []
    for side, px0, px1, py_front, py_back in [
        (-1, -16.45, -9.20, -13.40, -6.40),
        ( 1,   9.25, 16.30, -13.35, -6.30),
    ]:
        px_c = (px0 + px1) * 0.5
        z_pav_top = 11.40

        # Build Travertine pavilion with REAL CARVED WINDOW/TYMPANUM OPENING on front face (`py_front`)
        # so the 3x3 translucent glass & tympanum open DIRECTLY into the warm lit prayer hall (`11`)!
        # Lower ground plinth wall (Z=0.14..4.65)
        g04.balok((px0, py_front, 0.14), (px1, py_back, 4.65), "MSJ_Travertine")
        # Rear & side walls full height (Z=4.65..11.40), leaving center front recessed interior chamber OPEN!
        g04.balok((px0, py_front, 4.65), (px_c - 2.05, py_back, z_pav_top), "MSJ_Travertine")
        g04.balok((px_c + 2.05, py_front, 4.65), (px1, py_back, z_pav_top), "MSJ_Travertine")
        g04.balok((px_c - 2.05, py_front + 2.8, 4.65), (px_c + 2.05, py_back, z_pav_top), "MSJ_Travertine")
        # Upper front header above horseshoe arch
        g04.balok((px_c - 2.05, py_front, 10.35), (px_c + 2.05, py_front + 2.8, z_pav_top), "MSJ_Travertine")
        # Coping & recessed flat concrete roof
        g04.lempeng(persegi(px0 - 0.10, py_front - 0.10, px1 + 0.10, py_back + 0.10), z_pav_top - 0.12, z_pav_top + 0.14, "MSJ_Putih")
        g04.lempeng(persegi(px0 + 0.30, py_front + 0.30, px1 - 0.30, py_back - 0.30), z_pav_top - 0.28, z_pav_top - 0.12, "MSJ_Beton_Atap_Sayap")

        # Warm illuminated prayer hall chamber visible right behind the pavilion window! (`g11` + `g12`)
        g11.balok((px_c - 2.05, py_front + 0.18, 4.62), (px_c + 2.05, py_front + 2.82, 4.68), "MSJ_Karpet_Shaf")
        g11.balok((px_c - 2.05, py_front + 2.68, 4.68), (px_c + 2.05, py_front + 2.82, 10.35), "MSJ_Interior_Dinding")
        g11.balok((px_c - 2.05, py_front + 0.18, 4.68), (px_c - 1.92, py_front + 2.75, 10.35), "MSJ_Interior_Dinding")
        g11.balok((px_c + 1.92, py_front + 0.18, 4.68), (px_c + 2.05, py_front + 2.75, 10.35), "MSJ_Interior_Dinding")
        g11.balok((px_c - 2.00, py_front + 0.18, 10.22), (px_c + 2.00, py_front + 2.75, 10.35), "MSJ_Putih")
        # Interior white column + warm recessed ceiling LED bars inside pavilion hall
        g11.silinder((px_c, py_front + 1.95, 4.65), (px_c, py_front + 1.95, 10.24), 0.22, "MSJ_Putih", 12)
        g12.balok((px_c - 1.55, py_front + 1.05, 7.15), (px_c + 1.55, py_front + 1.25, 7.26), "MSJ_LED_Warm")
        g12.balok((px_c - 1.55, py_front + 1.65, 9.85), (px_c + 1.55, py_front + 1.85, 9.96), "MSJ_LED_Warm")

        y_f = py_front - 0.04
        # Sculpted white plaster portal frame + twin slender engaged columns + turned capitals
        g04.balok((px_c - 2.65, y_f - 0.16, Z_L2), (px_c - 2.25, y_f + 0.06, 10.75), "MSJ_Putih")
        g04.balok((px_c + 2.25, y_f - 0.16, Z_L2), (px_c + 2.65, y_f + 0.06, 10.75), "MSJ_Putih")
        g04.balok((px_c - 2.65, y_f - 0.16, 10.35), (px_c + 2.65, y_f + 0.06, 10.75), "MSJ_Putih")
        for kx in (-2.04, 2.04):
            g04.silinder((px_c + kx, y_f - 0.12, Z_L2), (px_c + kx, y_f - 0.12, 7.15), 0.19, "MSJ_Putih", 16)
            g04.bubut([(0.20, 0.0), (0.26, 0.10), (0.22, 0.18), (0.28, 0.28)], "MSJ_Putih_Krem", 14, (px_c + kx, y_f - 0.12, 7.12))
            g04.kotak((px_c + kx, y_f - 0.12, 7.45), (0.50, 0.44, 0.12), "MSJ_Putih")

        # Pointed Horseshoe Arch Molding + Spandrel Relief
        z_ab = 7.48
        arc_pts = horseshoe_arch_pts(px_c, y_f - 0.14, z_ab, w_neck=2.88, w_belly=4.02, h_arch=2.78, n_side=16)
        for k in range(len(arc_pts) - 1):
            p0, p1 = arc_pts[k], arc_pts[k + 1]
            g04.batang(p0, p1, 0.16, 0.16, "MSJ_Putih")
            cx_sp = px_c - 2.28 if k < 16 else px_c + 2.28
            cz_sp = 10.38 if (p0[2] + p1[2]) * 0.5 > z_ab + 0.70 else z_ab
            g04.bidang((p0[0], y_f - 0.03, p0[2]), (p1[0], y_f - 0.03, p1[2]),
                       (cx_sp, y_f - 0.03, cz_sp), (cx_sp, y_f - 0.03, cz_sp), "MSJ_Putih_Krem")
        g04.balok((px_c - 2.28, y_f - 0.16, z_ab - 0.10), (px_c - 1.40, y_f + 0.04, z_ab + 0.08), "MSJ_Putih")
        g04.balok((px_c + 1.40, y_f - 0.16, z_ab - 0.10), (px_c + 2.28, y_f + 0.04, z_ab + 0.08), "MSJ_Putih")
        g04.balok((px_c - 2.28, y_f - 0.04, z_ab), (px_c - 1.98, y_f + 0.02, 10.38), "MSJ_Putih_Krem")
        g04.balok((px_c + 1.98, y_f - 0.04, z_ab), (px_c + 2.28, y_f + 0.02, 10.38), "MSJ_Putih_Krem")

        # Clean translucent 3x3 window glass + crisp white mullions (reveals warm interior!)
        g04.balok((px_c - 1.96, y_f + 0.04, 4.68), (px_c + 1.96, y_f + 0.10, 10.18), "MSJ_Kaca_Arsitektur")
        w_w, z_wb, z_wt = 3.56, 4.66, 7.40
        g04.balok((px_c - w_w / 2, y_f - 0.08, z_wb), (px_c + w_w / 2, y_f + 0.04, z_wb + 0.10), "MSJ_Putih")
        g04.balok((px_c - w_w / 2, y_f - 0.08, z_wt - 0.10), (px_c + w_w / 2, y_f + 0.04, z_wt), "MSJ_Putih")
        for i in range(4):
            xm = px_c - w_w / 2 + w_w * i / 3.0
            g04.balok((xm - 0.045, y_f - 0.08, z_wb), (xm + 0.045, y_f + 0.04, z_wt), "MSJ_Putih")
        for j in range(1, 3):
            zm = z_wb + (z_wt - z_wb) * j / 3.0
            g04.balok((px_c - w_w / 2, y_f - 0.08, zm - 0.04), (px_c + w_w / 2, y_f + 0.04, zm + 0.04), "MSJ_Putih")

        tymp_specs.append((f"04{'b' if side < 0 else 'c'}_Tympanum_Krawangan_{'L' if side < 0 else 'R'}", px_c, y_f - 0.06, z_ab, arc_pts))

        # Stacked dark-slate front planter box right under pavilion window (drone_04)
        g04.balok((px0 + 0.25, py_front - 1.35, Z_L2), (px1 - 0.25, py_front - 0.05, Z_L2 + 0.62), "MSJ_Slate_Gelap")
        g04.balok((px0 + 0.38, py_front - 1.24, Z_L2 + 0.56), (px1 - 0.38, py_front - 0.16, Z_L2 + 0.64), "MSJ_Tanah")

    p04 = _make_part("04_Paviliun_Lengkung_Serambi_Depan", g04, akar, c_utama)
    for t_nm, px_c, y_pos, z_ab, arc_pts in tymp_specs:
        buat_tympanum_horseshoe(t_nm, p04, c_utama, px_c, y_pos, z_ab, arc_pts, y_dir=-1)

    # ================================================================== 05. KANOPI ORIGAMI BERLIAN + TULIP COLUMNS
    g05 = Geo()
    z_kan = 7.42
    xs_v = [-9.4, -7.0, -4.4, -2.2, 0.0, 2.2, 4.4, 7.0, 9.4]
    proj_v = [5.2, 6.2, 5.4, 6.4, 7.2, 6.4, 5.4, 6.2, 5.2]
    pts_b, pts_m, pts_f = [], [], []
    for xv, pv in zip(xs_v, proj_v):
        yb = -math.sqrt(max(1.0, (R_DRUM - 0.08) ** 2 - xv ** 2))
        yf = yb - pv
        zf = z_kan + (0.44 if xv == 0.0 else (0.20 if pv >= 6.0 else -0.04))
        zm = z_kan + (0.68 if abs(xv) <= 2.2 else 0.32)
        pts_b.append((xv, yb, z_kan + 0.56))
        pts_m.append((xv, (yb + yf) * 0.52, zm))
        pts_f.append((xv, yf, zf))

    for i in range(len(xs_v) - 1):
        xm_seg = (xs_v[i] + xs_v[i + 1]) * 0.5
        m_pan = "MSJ_Kanopi_PTFE" if abs(xm_seg) < 4.5 else "MSJ_Kanopi_Poly"
        g05.bidang(pts_f[i], pts_f[i + 1], pts_m[i + 1], pts_m[i], m_pan)
        g05.bidang(pts_m[i], pts_m[i + 1], pts_b[i + 1], pts_b[i], "MSJ_Kanopi_Poly")
        # Full 3D triangulated tubular white steel diamond space-frame ribs
        g05.batang(pts_f[i], pts_f[i + 1], 0.085, 0.085, "MSJ_Baja_Putih")
        g05.batang(pts_m[i], pts_m[i + 1], 0.072, 0.072, "MSJ_Baja_Putih")
        g05.batang(pts_b[i], pts_f[i], 0.078, 0.078, "MSJ_Baja_Putih")
        g05.batang(pts_f[i], pts_m[i + 1], 0.056, 0.056, "MSJ_Baja_Putih")
        g05.batang(pts_m[i], pts_f[i + 1], 0.056, 0.056, "MSJ_Baja_Putih")
    g05.batang(pts_b[-1], pts_f[-1], 0.078, 0.078, "MSJ_Baja_Putih")

    # Parapet brackets in `05`, slender diagonal tension cables + turnbuckles in `12` (visible_shadow=False!)
    for idx_k in (0, 1, 2, 6, 7, 8):
        pf, pb = pts_f[idx_k], pts_b[idx_k]
        p_att = (pf[0], pf[1] * 0.78 + pb[1] * 0.22, pf[2] * 0.78 + pb[2] * 0.22)
        p_top = (pb[0], pb[1] - 0.12, 12.22)
        g05.kotak(p_top, (0.24, 0.24, 0.24), "MSJ_Baja_Putih")
        g05.kotak(p_att, (0.16, 0.16, 0.16), "MSJ_Baja_Putih")
        g12.batang(p_att, p_top, 0.028, 0.028, "MSJ_Stainless")
        # Turnbuckle sleeve near lower third
        p_tb0 = tuple(p_att[j] * 0.72 + p_top[j] * 0.28 for j in range(3))
        p_tb1 = tuple(p_att[j] * 0.65 + p_top[j] * 0.35 for j in range(3))
        g12.batang(p_tb0, p_tb1, 0.048, 0.048, "MSJ_Stainless")

    # 2 pairs of signature 3-branch tulip / Y-tree white columns with bolted base plates & collar hubs (drone_07, drone_11)
    for cx_t in (-4.4, 4.4):
        yb_t = -math.sqrt(max(1.0, R_DRUM ** 2 - cx_t ** 2))
        cy_t = yb_t - 4.2
        g05.silinder((cx_t, cy_t, Z_L2), (cx_t, cy_t, Z_L2 + 0.08), 0.26, "MSJ_Galvanis", 14)
        g05.silinder((cx_t, cy_t, Z_L2 + 0.06), (cx_t, cy_t, Z_L2 + 1.52), 0.135, "MSJ_Baja_Putih", 14)
        g05.silinder((cx_t, cy_t, Z_L2 + 1.38), (cx_t, cy_t, Z_L2 + 1.56), 0.175, "MSJ_Baja_Putih", 14)
        for dx_b, dy_b in [(-0.75, -0.85), (0.75, -0.85), (0.0, 0.95)]:
            g05.batang((cx_t, cy_t, Z_L2 + 1.44), (cx_t + dx_b, cy_t + dy_b, z_kan + 0.16), 0.056, 0.056, "MSJ_Baja_Putih")

    _make_part("05_Kanopi_Origami_Kabel_Baja", g05, akar, c_utama)

    # ================================================================== 06. MENARA PUTIH RAMPING (SLEEK 2.45 x 2.85 m!)
    g06 = Geo()
    mx, my = -5.5, -26.5
    mw, md = 2.45, 2.85  # Sleeker, slimmer refined proportions matching drone_02, drone_05, drone_07!
    hw_m, hd_m = mw * 0.5, md * 0.5

    # Granite plinth (Z = 0.00..5.85) with bevelled water-table coping ledge
    g06.balok((mx - hw_m - 0.06, my - hd_m - 0.06, 0.00), (mx + hw_m + 0.06, my + hd_m + 0.06, 5.82), "MSJ_Plinth_Abu")
    g06.balok((mx - hw_m - 0.10, my - hd_m - 0.10, 5.80), (mx + hw_m + 0.10, my + hd_m + 0.10, 5.92), "MSJ_Putih_Krem")

    # Clean recessed dark aluminum service doorway + frame + louvers on front (-Y) plinth face (Z = 2.75..5.05)
    y_mp = my - hd_m - 0.06
    g06.balok((mx - 0.58, y_mp - 0.08, 2.75), (mx + 0.58, y_mp + 0.04, 5.05), "MSJ_Kusen_Gelap")
    g06.balok((mx - 0.48, y_mp - 0.04, 2.80), (mx + 0.48, y_mp + 0.02, 4.50), "MSJ_Louver_Vent")
    g06.balok((mx - 0.48, y_mp - 0.04, 4.56), (mx + 0.48, y_mp + 0.02, 4.96), "MSJ_Louver_Vent")
    g06.balok((mx - 0.52, y_mp - 0.10, 4.50), (mx + 0.52, y_mp + 0.02, 4.56), "MSJ_Kusen_Gelap")
    g06.balok((mx - 0.02, y_mp - 0.06, 2.80), (mx + 0.02, y_mp + 0.02, 4.50), "MSJ_Kusen_Gelap")
    g06.balok((mx - 0.64, y_mp - 0.24, 2.75), (mx + 0.64, y_mp + 0.02, 2.86), "MSJ_Tangga_Abu")
    g12.kotak((mx + 0.09, y_mp - 0.08, 3.68), (0.025, 0.05, 0.36), "MSJ_Stainless")

    # Sleek Main White Shaft (Z = 5.92..26.20):
    # Right/core solid white shaft (`X = mx - hw_m + 0.38 .. mx + hw_m`)
    g06.balok((mx - hw_m + 0.38, my - hd_m, 5.92), (mx + hw_m, my + hd_m, 26.20), "MSJ_Putih")
    # Signature sleek narrow vertical recessed slot on Left (-X) face ONLY (0.90 m wide, ZERO giant blue windows!)
    slot_hw = 0.45
    g06.balok((mx - hw_m, my - hd_m, 5.92), (mx - hw_m + 0.40, my - slot_hw, 26.20), "MSJ_Putih")
    g06.balok((mx - hw_m, my + slot_hw, 5.92), (mx - hw_m + 0.40, my + hd_m, 26.20), "MSJ_Putih")
    g06.balok((mx - hw_m + 0.34, my - slot_hw, 5.92), (mx - hw_m + 0.40, my + slot_hw, 26.00), "MSJ_Recess_Slot")
    # Subtle recessed architectural louver fins inside narrow left vertical slot (deep recessed, never a ladder!)
    for hz_f in np.linspace(6.8, 25.2, 22):
        g06.balok((mx - hw_m + 0.22, my - slot_hw + 0.02, float(hz_f)),
                  (mx - hw_m + 0.35, my + slot_hw - 0.02, float(hz_f) + 0.045), "MSJ_Putih_Krem")

    # Subtle horizontal architectural concrete reveal groove trims around Front/Right/Rear faces every ~3.4 m
    for hz_g in (9.3, 12.7, 16.1, 19.5, 22.9):
        g06.balok((mx - hw_m - 0.012, my - hd_m - 0.012, hz_g), (mx + hw_m + 0.012, my - hd_m + 0.02, hz_g + 0.04), "MSJ_Putih_Krem")
        g06.balok((mx + hw_m - 0.02, my - hd_m - 0.012, hz_g), (mx + hw_m + 0.012, my + hd_m + 0.012, hz_g + 0.04), "MSJ_Putih_Krem")
        g06.balok((mx - hw_m - 0.012, my + hd_m - 0.02, hz_g), (mx + hw_m + 0.012, my + hd_m + 0.012, hz_g + 0.04), "MSJ_Putih_Krem")

    # Crisp Top Cap + Aviation Beacon + 4 Small Corner Finials + Tapered Lightning Spire
    g06.lempeng(persegi(mx - hw_m - 0.09, my - hd_m - 0.09, mx + hw_m + 0.09, my + hd_m + 0.09), 26.15, 26.42, "MSJ_Putih")
    g06.lempeng(persegi(mx - hw_m - 0.05, my - hd_m - 0.05, mx + hw_m + 0.05, my + hd_m + 0.05), 26.42, 26.52, "MSJ_Putih_Krem")
    for sx_f in (-1, 1):
        for sy_f in (-1, 1):
            fx_c = mx + sx_f * (hw_m - 0.14)
            fy_c = my + sy_f * (hd_m - 0.14)
            g06.kotak((fx_c, fy_c, 26.68), (0.20, 0.20, 0.34), "MSJ_Putih")
            g06.silinder((fx_c, fy_c, 26.85), (fx_c, fy_c, 27.06), 0.045, "MSJ_Stainless", 8, r2=0.014)
    # White spherical beacon + slender central lightning spire
    g06.silinder((mx + 0.56, my - 0.65, 26.52), (mx + 0.56, my - 0.65, 26.72), 0.05, "MSJ_Stainless", 8)
    g06.bola((mx + 0.56, my - 0.65, 26.90), 0.22, "MSJ_Putih", 14, 10)
    g06.silinder((mx, my, 26.52), (mx, my, 28.80), 0.036, "MSJ_Stainless", 10, r2=0.010)

    _make_part("06_Menara_Putih_Ramping", g06, akar, c_sayap)

    # ================================================================== 07. SAYAP KANAN (NE): L2 SERAMBI 4-BAY + WUDHU WINGS + OPEN ROTUNDA
    g07 = Geo()

    # 7A. L2 Prayer Terrace (Z = 4.00 m) + 4-Bay Barrel-Vault Canopy (drone_08, drone_09, sat_z20)
    tapak(g07, t, persegi(14.5, -6.0, 24.2, 9.0), Z_L2, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    # Ground floor (Z = 0.14..3.85) beneath NE L2 terrace: architectural colonnade + real multi-pane windows!
    g07.balok((15.0, -5.4, 0.14), (22.6, 8.2, Z_L2 - 0.18), "MSJ_Putih_Krem")
    g07.balok((15.0, -5.45, 0.14), (22.65, 8.25, 0.72), "MSJ_Plinth_Abu")
    for py_c1 in np.linspace(-4.5, 7.8, 5):
        g07.silinder((23.8, float(py_c1), 0.14), (23.8, float(py_c1), Z_L2), 0.24, "MSJ_Putih", 14)
    for wy0, wy1 in [(-4.2, -1.6), (0.2, 2.8), (4.6, 7.2)]:
        buat_jendela_berbingkai(g07, g11, 'X', 22.60, wy0, wy1, 1.05, 3.10, n_cols=2, n_rows=2, outward_sign=1.0)
    # Prayer shaf floor lines & 3-bar stainless railings in `g12` (visible_shadow=False!)
    for gx_sh in (17.6, 19.0, 20.4, 21.8, 23.0):
        g12.kotak((gx_sh, 1.5, Z_L2 + 0.012), (0.07, 13.8, 0.01), "MSJ_Tangga_Abu")
    railing_stainless_3bar(g12, 24.1, -5.8, Z_L2, 24.1, 8.9, Z_L2, h=0.98)
    railing_stainless_3bar(g12, 14.8, 8.9, Z_L2, 24.1, 8.9, Z_L2, h=0.98)

    # 4-Bay Barrel-Vault Translucent PTFE Canopy on L2 Steel Columns (Z = 4.00 -> 7.08 m)
    n_vault = 4
    n_arc_v = 10
    for vb in range(n_vault):
        y0_v = -5.6 + vb * 3.6
        y1_v = y0_v + 3.55
        ym_v = (y0_v + y1_v) * 0.5
        ry_v = (y1_v - y0_v) * 0.5
        for k in range(n_arc_v):
            a0 = math.pi * k / n_arc_v
            a1 = math.pi * (k + 1) / n_arc_v
            ya, za = ym_v - ry_v * math.cos(a0), 7.05 + 0.95 * math.sin(a0)
            yb, zb = ym_v - ry_v * math.cos(a1), 7.05 + 0.95 * math.sin(a1)
            x_in_a = max(11.5, math.sqrt(max(0.0, R_DRUM ** 2 - ya ** 2)) - 0.5)
            x_in_b = max(11.5, math.sqrt(max(0.0, R_DRUM ** 2 - yb ** 2)) - 0.5)
            g07.bidang((x_in_a, ya, za + 0.20), (24.2, ya, za), (24.2, yb, zb), (x_in_b, yb, zb + 0.20), "MSJ_Kanopi_PTFE")
            g07.batang((24.2, ya, za), (24.2, yb, zb), 0.055, 0.055, "MSJ_Baja_Putih")
            if k in (2, 5, 8):
                g07.batang((x_in_a, ya, za + 0.16), (24.1, ya, za - 0.02), 0.030, 0.030, "MSJ_Baja_Putih")
        g07.kotak((24.0, y0_v, Z_L2 + 0.025), (0.30, 0.30, 0.05), "MSJ_Galvanis")
        g07.silinder((24.0, y0_v, Z_L2 + 0.04), (24.0, y0_v, 7.08), 0.11, "MSJ_Baja_Putih", 12)
        g07.batang((16.2, y0_v, 7.25), (24.0, y0_v, 7.05), 0.072, 0.072, "MSJ_Baja_Putih")
    g07.kotak((24.0, -5.6 + n_vault * 3.6, Z_L2 + 0.025), (0.30, 0.30, 0.05), "MSJ_Galvanis")
    g07.silinder((24.0, -5.6 + n_vault * 3.6, Z_L2 + 0.04), (24.0, -5.6 + n_vault * 3.6, 7.08), 0.11, "MSJ_Baja_Putih", 12)

    # Wide front granite terrace stairs descending from NE L2 Prayer Terrace (drone_08 & sat_z20)
    tapak(g07, t, persegi(16.2, -11.4, 24.5, -5.8), 2.75, "MSJ_Plaza_Krem", "MSJ_Putih_Krem", z0=0.14)
    tangga(g07, (20.3, -8.4, 2.75), (0, 1), 7.6, 8, "MSJ_Plaza_Krem", tanjak=0.156, injak=0.30)

    # 7B. Upgraded Architectural Wudhu / Sekretariat / Serbaguna Wings (X = 18.0..25.8, Y = -28.4..-10.6)
    # Completely clear of right Travertine arch & fountain garden; real windows, louvers, glass doors, plinths & cornices!
    # Wing 1 (North 2-story Wudhu / Sekretariat block: X = 18.0..25.8, Y = -18.4..-10.6, Z = 0.14..7.25)
    g07.balok((18.0, -18.4, 0.14), (25.8, -10.6, 7.12), "MSJ_Putih")
    g07.balok((17.92, -18.48, 0.14), (25.88, -10.52, 0.84), "MSJ_Plinth_Abu")  # granite plinth
    # Perimeter cornice + parapet walls enclosing weathered concrete flat roof!
    g07.lempeng(persegi(17.72, -18.68, 26.08, -10.32), 7.04, 7.22, "MSJ_Putih_Krem")
    g07.balok((17.90, -18.50, 7.22), (25.90, -18.18, 7.46), "MSJ_Putih")
    g07.balok((17.90, -10.82, 7.22), (25.90, -10.50, 7.46), "MSJ_Putih")
    g07.balok((17.90, -18.50, 7.22), (18.22, -10.50, 7.46), "MSJ_Putih")
    g07.balok((25.58, -18.50, 7.22), (25.90, -10.50, 7.46), "MSJ_Putih")
    g07.balok((18.20, -18.20, 7.20), (25.60, -10.80, 7.28), "MSJ_Beton_Atap_Sayap")
    # Rooftop exhaust ventilator cowls on Wing 1 flat roof
    for ex_x, ex_y in [(20.2, -13.0), (23.4, -15.8)]:
        g07.kotak((ex_x, ex_y, 7.42), (0.68, 0.68, 0.48), "MSJ_Galvanis")
        g07.kotak((ex_x, ex_y, 7.70), (0.82, 0.82, 0.08), "MSJ_Putih")
    # Architectural multi-pane windows, Wudhu louvers & framed glass doors on Wing 1!
    buat_jendela_berbingkai(g07, g11, 'X', 25.80, -17.4, -11.6, 4.45, 6.45, n_cols=4, n_rows=2, outward_sign=1.0)
    buat_louver_panel(g07, 'X', 25.80, -17.2, -14.8, 1.80, 3.15, outward_sign=1.0)
    buat_pintu_kaca_berbingkai(g07, g11, g12, 'X', 25.80, -12.8, 1.90, 0.28, 2.45, outward_sign=1.0)
    buat_jendela_berbingkai(g07, g11, 'Y', -18.40, 19.2, 24.6, 4.45, 6.45, n_cols=4, n_rows=2, outward_sign=-1.0)
    buat_jendela_berbingkai(g07, g11, 'X', 18.00, -17.2, -11.8, 4.55, 6.40, n_cols=3, n_rows=2, outward_sign=-1.0)

    # Small dark-roofed courtyard connector niche tucked cleanly BESIDE (NOT in front of!) the NE Travertine pavilion
    g07.lempeng(persegi(16.35, -14.6, 18.20, -10.6), 6.62, 6.82, "MSJ_Atap_Gelap")
    for gy_c in (-14.4, -10.8):
        g07.silinder((16.55, gy_c, 2.75), (16.55, gy_c, 6.64), 0.075, "MSJ_Baja_Putih", 8)

    # Wing 2 (South stepped Wudhu / Serbaguna / Kantin block: X = 18.0..24.8, Y = -28.2..-18.4, Z = 0.14..5.25)
    g07.balok((18.0, -28.2, 0.14), (24.8, -18.4, 5.12), "MSJ_Putih")
    g07.balok((17.92, -28.28, 0.14), (24.88, -18.32, 0.80), "MSJ_Plinth_Abu")
    g07.lempeng(persegi(17.72, -28.48, 25.08, -18.18), 5.04, 5.22, "MSJ_Putih_Krem")
    g07.balok((17.90, -28.30, 5.22), (24.90, -27.98, 5.46), "MSJ_Putih")
    g07.balok((17.90, -28.30, 5.22), (18.22, -18.30, 5.46), "MSJ_Putih")
    g07.balok((24.58, -28.30, 5.22), (24.90, -18.30, 5.46), "MSJ_Putih")
    g07.balok((18.20, -28.00, 5.20), (24.60, -18.45, 5.28), "MSJ_Beton_Atap_Sayap")
    # Real recessed glass doors, multi-pane windows & Wudhu louvers facing West (toward plaza) & East (toward patio)!
    buat_pintu_kaca_berbingkai(g07, g11, g12, 'X', 18.00, -21.2, 2.00, 2.15, 2.38, outward_sign=-1.0)
    buat_jendela_berbingkai(g07, g11, 'X', 18.00, -26.8, -23.6, 2.25, 4.30, n_cols=3, n_rows=2, outward_sign=-1.0)
    buat_pintu_kaca_berbingkai(g07, g11, g12, 'X', 24.80, -21.8, 2.00, 0.28, 2.45, outward_sign=1.0)
    buat_louver_panel(g07, 'X', 24.80, -27.0, -24.2, 1.75, 3.25, outward_sign=1.0)
    buat_jendela_berbingkai(g07, g11, 'Y', -28.20, 19.2, 23.6, 1.55, 3.85, n_cols=3, n_rows=2, outward_sign=-1.0)

    # 7C. Authentic Open-Column Circular Gazebo / Rotunda (rx=25.4, ry=-32.2, R=3.05 m — drone_01, drone_02, drone_07!)
    rx_rot, ry_rot = 25.4, -32.2
    r_rot = 3.05
    # Two-step raised circular granite plinth & cream patterned floor
    g07.silinder((rx_rot, ry_rot, 0.14), (rx_rot, ry_rot, 0.34), r_rot + 0.22, "MSJ_Tangga_Abu", 32)
    g07.silinder((rx_rot, ry_rot, 0.34), (rx_rot, ry_rot, 0.52), r_rot, "MSJ_Plaza_Krem", 32)
    # 8 slender open white perimeter columns (100% open & airy — ZERO closed solid drum!)
    n_col_r = 8
    r_col_ring = r_rot - 0.24
    for i in range(n_col_r):
        ang = 2.0 * math.pi * i / n_col_r + math.pi / 8.0
        cx_r, cy_r = rx_rot + r_col_ring * math.cos(ang), ry_rot + r_col_ring * math.sin(ang)
        g07.silinder((cx_r, cy_r, 0.52), (cx_r, cy_r, 0.72), 0.18, "MSJ_Putih_Krem", 12)
        g07.silinder((cx_r, cy_r, 0.52), (cx_r, cy_r, 3.16), 0.13, "MSJ_Putih", 14)
        g07.silinder((cx_r, cy_r, 2.98), (cx_r, cy_r, 3.16), 0.17, "MSJ_Putih_Krem", 12)
        # Low curved balustrade & built-in warm wood bench on 5 bays (leaving 3 open entrance walkways!)
        if i not in (0, 3, 5):
            ang2 = 2.0 * math.pi * (i + 1) / n_col_r + math.pi / 8.0
            for k in range(3):
                aa = ang + (ang2 - ang) * (k + 0.5) / 3.0
                bx, by = rx_rot + r_col_ring * math.cos(aa), ry_rot + r_col_ring * math.sin(aa)
                seg_l = (2.0 * math.pi * r_col_ring / (n_col_r * 3)) + 0.04
                g07.kotak((bx, by, 0.90), (0.16, seg_l, 0.74), "MSJ_Putih", R=(0, 0, math.degrees(aa)))
                g07.kotak((bx, by, 1.30), (0.22, seg_l, 0.06), "MSJ_Putih_Krem", R=(0, 0, math.degrees(aa)))
                # Inner slatted bench seat
                ix, iy = rx_rot + (r_col_ring - 0.34) * math.cos(aa), ry_rot + (r_col_ring - 0.34) * math.sin(aa)
                g07.kotak((ix, iy, 0.92), (0.44, seg_l * 0.92, 0.07), "MSJ_Kayu_Bangku", R=(0, 0, math.degrees(aa)))
                g07.kotak((ix, iy, 0.72), (0.30, seg_l * 0.45, 0.36), "MSJ_Putih_Krem", R=(0, 0, math.degrees(aa)))

    # Open circular white ring fascia beam (hollow ring built from 32 segments!)
    n_ring = 32
    r_rb = r_rot - 0.14
    seg_rb = 2.0 * math.pi * r_rb / n_ring + 0.04
    for i in range(n_ring):
        ang = 2.0 * math.pi * (i + 0.5) / n_ring
        px, py = rx_rot + r_rb * math.cos(ang), ry_rot + r_rb * math.sin(ang)
        g07.kotak((px, py, 3.30), (0.34, seg_rb, 0.42), "MSJ_Putih", R=(0, 0, math.degrees(ang)))
        g07.kotak((px, py, 3.54), (0.42, seg_rb, 0.07), "MSJ_Putih_Krem", R=(0, 0, math.degrees(ang)))

    # Ribbed Radial & Crossed Dome Frame + Translucent Polycarbonate Skylight Sectors (drone_01 & drone_07!)
    z_dome_base, z_dome_top = 3.44, 4.18
    r_oc = 0.56
    # Center circular oculus ring
    for i in range(16):
        ang = 2.0 * math.pi * (i + 0.5) / 16.0
        ox, oy = rx_rot + r_oc * math.cos(ang), ry_rot + r_oc * math.sin(ang)
        g07.kotak((ox, oy, z_dome_top), (0.14, 0.26, 0.16), "MSJ_Putih", R=(0, 0, math.degrees(ang)))
    # 8 arched white structural ribs + translucent dome panels between ribs
    for i in range(8):
        a0 = 2.0 * math.pi * i / 8.0 + math.pi / 8.0
        a1 = 2.0 * math.pi * (i + 1) / 8.0 + math.pi / 8.0
        p_out = (rx_rot + r_rb * math.cos(a0), ry_rot + r_rb * math.sin(a0), z_dome_base)
        p_mid = (rx_rot + 1.75 * math.cos(a0), ry_rot + 1.75 * math.sin(a0), 3.92)
        p_in = (rx_rot + r_oc * math.cos(a0), ry_rot + r_oc * math.sin(a0), z_dome_top)
        g07.batang(p_out, p_mid, 0.085, 0.085, "MSJ_Putih")
        g07.batang(p_mid, p_in, 0.085, 0.085, "MSJ_Putih")
        # Translucent skylight sector
        p_out2 = (rx_rot + r_rb * math.cos(a1), ry_rot + r_rb * math.sin(a1), z_dome_base + 0.05)
        p_in2 = (rx_rot + r_oc * math.cos(a1), ry_rot + r_oc * math.sin(a1), z_dome_top + 0.04)
        g07.bidang((p_out[0], p_out[1], p_out[2] + 0.05), p_out2, p_in2, (p_in[0], p_in[1], p_in[2] + 0.04), "MSJ_Kanopi_Poly")
    # Crisp crossed tie beams matching drone_01 & drone_07 top-down visual signature!
    g07.kotak((rx_rot, ry_rot, 3.40), (r_rb * 1.94, 0.22, 0.18), "MSJ_Putih", R=(0, 0, 45))
    g07.kotak((rx_rot, ry_rot, 3.40), (r_rb * 1.94, 0.22, 0.18), "MSJ_Putih", R=(0, 0, -45))

    _make_part("07_Sayap_Kanan_NE_Serambi_Wudhu_Rotunda", g07, akar, c_sayap)

    # ================================================================== 08. SAYAP KIRI (SW / MERR — SERAMBI L2 + KANOPI + TANGGA MERR)
    g08 = Geo()
    tapak(g08, t, persegi(-21.2, -11.5, -14.8, 1.8), Z_L2, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    # L1 ground annex beneath SW terrace — upgraded with granite plinth, real framed windows & louvers!
    g08.balok((-20.4, -10.8, 0.14), (-15.0, -1.0, Z_L2 - 0.18), "MSJ_Putih_Krem")
    g08.balok((-20.46, -10.86, 0.14), (-14.95, -0.94, 0.72), "MSJ_Plinth_Abu")
    buat_jendela_berbingkai(g08, g11, 'X', -20.40, -9.6, -5.6, 1.15, 3.15, n_cols=3, n_rows=2, outward_sign=-1.0)
    buat_louver_panel(g08, 'X', -20.40, -4.6, -2.0, 1.55, 3.10, outward_sign=-1.0)

    # Prayer shaf lines & stainless railings on SW terrace -> g12 (visible_shadow=False!)
    for gx_sh in (-19.8, -18.5, -17.2):
        g12.kotak((gx_sh, -5.0, Z_L2 + 0.012), (0.07, 11.6, 0.01), "MSJ_Tangga_Abu")
    railing_stainless_3bar(g12, -21.1, -11.4, Z_L2, -21.1, 1.7, Z_L2, h=0.98)
    railing_stainless_3bar(g12, -21.1, -11.4, Z_L2, -16.4, -11.4, Z_L2, h=0.98)

    # Solid sloped protective canopy over SW L2 prayer terrace
    g08.bidang((-21.4, 1.8, 6.98), (-21.4, -11.4, 6.98), (-15.6, -11.4, 7.48), (-15.6, 1.8, 7.48), "MSJ_Atap_Gelap")
    g08.bidang((-21.4, -11.4, 6.92), (-21.4, 1.8, 6.92), (-15.6, 1.8, 7.42), (-15.6, -11.4, 7.42), "MSJ_Baja_Putih")
    g08.kotak((-21.4, -4.8, 6.94), (0.14, 13.3, 0.14), "MSJ_Baja_Putih")
    g08.kotak((-18.5, 1.8, 7.20), (5.8, 0.14, 0.14), "MSJ_Baja_Putih", R=(0, -4.9, 0))
    g08.kotak((-18.5, -11.4, 7.20), (5.8, 0.14, 0.14), "MSJ_Baja_Putih", R=(0, -4.9, 0))
    for py_sw in (-11.0, -6.8, -2.5, 1.5):
        g08.kotak((-21.1, py_sw, Z_L2 + 0.025), (0.26, 0.26, 0.05), "MSJ_Galvanis")
        g08.silinder((-21.1, py_sw, Z_L2 + 0.04), (-21.1, py_sw, 6.95), 0.088, "MSJ_Baja_Putih", 10)
        g08.batang((-21.1, py_sw, 6.92), (-15.8, py_sw, 7.42), 0.060, 0.060, "MSJ_Baja_Putih")

    # Wide 18-step MERR granite staircase (sv_01!)
    tangga(g08, (-18.8, 7.4, 0.14), (0, -1), 4.8, 18, "MSJ_Tangga_Abu", tanjak=0.214, injak=0.31)
    railing_stainless_3bar(g12, -21.2, 7.4, 0.14, -21.2, 1.8, Z_L2, h=0.95)
    railing_stainless_3bar(g12, -16.4, 7.4, 0.14, -16.4, 1.8, Z_L2, h=0.95)

    _make_part("08_Sayap_Kiri_SW_Serambi_MERR_Koridor", g08, akar, c_sayap)

    # ================================================================== 09. KORIDOR SELASAR PLAZA BERTINGKAT (NO BOTTOM BLOCKING BAR!)
    g09 = Geo()
    # 1. Left Stepped Corridor passing cleanly alongside the Left (-X) face of the Minaret (X = -9.4, W = 2.6 m)
    # Matches drone_02, drone_03, drone_05, drone_07 — descends straight past minaret & extends cleanly forward (NO horizontal bar across stairs!)
    buat_segmen_koridor(g09, -9.4, 2.60, -22.2, -15.4, Z_L2, Z_L2, h_clear=2.82, pitch_dz=-0.16)
    buat_segmen_koridor(g09, -9.4, 2.60, -29.2, -22.3, 2.75, 2.75, h_clear=2.82, pitch_dz=-0.16)
    buat_segmen_koridor(g09, -9.4, 2.60, -36.2, -29.3, 1.45, 1.45, h_clear=2.82, pitch_dz=-0.16)
    # Lower walkway continuation past bottom stairs cleanly toward parking/driveway (drone_02 & drone_03!)
    buat_segmen_koridor(
        g09, -9.4, 2.60, -43.8, -36.3, 0.14, 1.45, h_clear=2.76, pitch_dz=-0.16,
        post_y_coords=[(-43.4, 0.14), (-39.2, 0.14), (-36.4, 1.45)],
    )

    # 2. Center-Right Stepped Corridor (X = +6.1, W = 2.15 m — weaving between center palms & fountain per drone_05, drone_07, drone_11!)
    buat_segmen_koridor(g09, 6.1, 2.15, -22.3, -18.5, Z_L2, Z_L2, h_clear=2.72, pitch_dz=0.14)
    buat_segmen_koridor(g09, 6.1, 2.15, -29.3, -22.6, 2.75, 2.75, h_clear=2.76, pitch_dz=0.14)
    buat_segmen_koridor(g09, 6.1, 2.15, -36.2, -29.6, 1.45, 1.45, h_clear=2.76, pitch_dz=0.14)

    # 3. Far-Right 4-Tier Cascading Stepped Corridor along right flank of fountain garden (X = +16.2, W = 2.55 m — drone_02, drone_05, drone_08!)
    buat_segmen_koridor(g09, 16.2, 2.55, -19.7, -14.7, 3.60, 3.60, h_clear=2.78, pitch_dz=0.16)
    buat_segmen_koridor(g09, 16.2, 2.55, -24.9, -19.8, 2.75, 2.75, h_clear=2.78, pitch_dz=0.16)
    buat_segmen_koridor(g09, 16.2, 2.55, -30.4, -25.0, 1.85, 1.85, h_clear=2.78, pitch_dz=0.16)
    buat_segmen_koridor(g09, 16.2, 2.55, -36.2, -30.5, 0.95, 0.95, h_clear=2.78, pitch_dz=0.16)
    # Railing along outer left edge of right stepped walkway (g12)
    railing_stainless_3bar(g12, 14.8, -36.2, 0.95, 14.8, -19.8, 3.60, h=0.92)

    _make_part("09_Koridor_Selasar_Plaza", g09, akar, c_det)

    # ================================================================== 10. MONUMEN SIGNAGE MASJID & MENARA LAMPU 6-BINTANG (drone_10!)
    g10 = Geo()
    sx_m, sy_m, sz_m = -17.8, -39.8, 0.14
    # Stacked dark-slate stone monument wall + bevelled granite top coping
    g10.balok((sx_m - 3.25, sy_m, sz_m), (sx_m + 3.25, sy_m + 0.48, sz_m + 2.38), "MSJ_Slate_Gelap")
    g10.balok((sx_m - 3.30, sy_m - 0.04, sz_m + 2.38), (sx_m + 3.30, sy_m + 0.52, sz_m + 2.46), "MSJ_Tangga_Abu")
    # Crisp raised 3D stainless steel lettering "MASJID ULUL 'AZMI"
    m_sign = Muka(g10, t, (sx_m - 3.25, sy_m), (sx_m + 3.25, sy_m), sz_m)
    m_sign.tulis("MASJID ULUL 'AZMI", 3.25, 1.56, 0.46, "MSJ_Stainless", tebal=0.065, n=0.035, lebar_maks=5.65)
    # Low slate planter curb in front of signage wall
    g10.balok((sx_m - 3.10, sy_m - 0.85, sz_m), (sx_m + 3.10, sy_m - 0.02, sz_m + 0.24), "MSJ_Slate_Gelap")
    g10.balok((sx_m - 2.98, sy_m - 0.74, sz_m + 0.18), (sx_m + 2.98, sy_m - 0.08, sz_m + 0.26), "MSJ_Tanah")

    # Iconic 6-Star White Lattice Light Pylon left of monument wall (matching drone_10!)
    lx_t, ly_t = sx_m - 3.72, sy_m + 0.14
    # 4 corner white steel vertical posts + horizontal lattice cage bars
    for dx_p in (-0.30, 0.30):
        for dy_p in (-0.30, 0.30):
            g10.silinder((lx_t + dx_p, ly_t + dy_p, sz_m), (lx_t + dx_p, ly_t + dy_p, sz_m + 2.68), 0.028, "MSJ_Putih", 8)
    for hz_l in np.linspace(sz_m + 0.12, sz_m + 2.62, 18):
        g10.kotak((lx_t, ly_t - 0.30, float(hz_l)), (0.62, 0.025, 0.022), "MSJ_Putih")
        g10.kotak((lx_t - 0.30, ly_t, float(hz_l)), (0.025, 0.62, 0.022), "MSJ_Putih")
        g10.kotak((lx_t + 0.30, ly_t, float(hz_l)), (0.025, 0.62, 0.022), "MSJ_Putih")
    g10.kotak((lx_t, ly_t, sz_m + 2.68), (0.68, 0.68, 0.07), "MSJ_Putih")
    # Warm glowing inner light diffuser core (in g12 no-shadow!)
    g12.balok((lx_t - 0.22, ly_t - 0.22, sz_m + 0.10), (lx_t + 0.22, ly_t + 0.22, sz_m + 2.60), "MSJ_LED_Warm")
    # 6 crisp 8-pointed white Islamic star medallions mounted up the front face
    for s_k in range(6):
        zc_s = sz_m + 0.32 + s_k * 0.41
        g10.kotak((lx_t, ly_t - 0.32, zc_s), (0.28, 0.032, 0.28), "MSJ_Putih", R=(0, 0, 0))
        g10.kotak((lx_t, ly_t - 0.325, zc_s), (0.28, 0.032, 0.28), "MSJ_Putih", R=(0, 45, 0))

    _make_part("10_Monumen_Signage_Masjid", g10, akar, c_det)

    # ================================================================== 11. INTERIOR RUANG SHOLAT TERLIHAT (WARM LIT!)
    # L1 Ground Prayer / Aula Hall Interior (visible through L1 drum glass!)
    g11.silinder((0.0, 0.0, 0.15), (0.0, 0.0, 0.22), 13.55, "MSJ_Karpet_Shaf", 48)
    g11.silinder((0.0, 0.0, 3.72), (0.0, 0.0, 3.84), 13.55, "MSJ_Interior_Dinding", 48)
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        g11.silinder((10.6 * math.cos(ang), 10.6 * math.sin(ang), 0.20),
                     (10.6 * math.cos(ang), 10.6 * math.sin(ang), 3.76), 0.28, "MSJ_Putih", 12)
        # Warm glowing L1 ceiling light segments in g12
        ang2 = 2.0 * math.pi * (i + 0.5) / 12.0
        g12.kotak((11.6 * math.cos(ang2), 11.6 * math.sin(ang2), 3.68), (1.8, 0.26, 0.06),
                  "MSJ_LED_Warm", R=(0, 0, math.degrees(ang2) + 90.0))

    # L2 + L3 Grand Main Prayer Hall Interior (visible through L2 doors, pavilion windows, & Krawangan glass!)
    g11.silinder((0.0, 0.0, 4.02), (0.0, 0.0, 4.08), 14.15, "MSJ_Karpet_Shaf", 56)
    # Mezzanine gallery ring slab (Z = 7.42..7.65) + warm illuminated main hall coffered ceiling (Z = 11.12)
    g11.silinder((0.0, 0.0, 11.12), (0.0, 0.0, 11.24), 15.40, "MSJ_Interior_Dinding", 56)
    # 12 tall interior prayer hall white columns + perimeter warm inner cylinder backdrop (R = 11.2 m)
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        cx_i, cy_i = 10.8 * math.cos(ang), 10.8 * math.sin(ang)
        g11.silinder((cx_i, cy_i, 4.06), (cx_i, cy_i, 11.14), 0.34, "MSJ_Putih", 14)
        g11.silinder((cx_i, cy_i, 10.82), (cx_i, cy_i, 11.14), 0.46, "MSJ_Putih_Krem", 14)
    # Warm-lit interior mezzanine wall ring & warm cove ceiling LED ring (g12!) visible through Krawangan!
    n_ir = 32
    for i in range(n_ir):
        ang = 2.0 * math.pi * (i + 0.5) / n_ir
        r_m = 13.6
        seg_l = 2.0 * math.pi * r_m / n_ir + 0.05
        g11.kotak((r_m * math.cos(ang), r_m * math.sin(ang), 7.56), (1.20, seg_l, 0.28),
                  "MSJ_Interior_Dinding", R=(0, 0, math.degrees(ang)))
        # Continuous warm recessed LED cove ring at L2 ceiling (Z=7.30) and L3 ceiling (Z=10.85)
        g12.kotak((14.2 * math.cos(ang), 14.2 * math.sin(ang), 7.28), (0.28, seg_l * 0.85, 0.08),
                  "MSJ_LED_Warm", R=(0, 0, math.degrees(ang)))
        g12.kotak((14.6 * math.cos(ang), 14.6 * math.sin(ang), 10.82), (0.34, seg_l * 0.85, 0.10),
                  "MSJ_LED_Warm", R=(0, 0, math.degrees(ang)))

    # Warm cream inner mihrab backdrop wall (lower L2) + seamless 360-deg shadowed upper gallery wall (R=14.85 m)
    # so EVERY Krawangan bay around all 360 deg pops cleanly with warm golden ceiling cove lights above!
    g11.silinder((0.0, 0.0, 4.08), (0.0, 0.0, 7.50), 7.2, "MSJ_Interior_Dinding", 32)
    g11.silinder((0.0, 0.0, 7.52), (0.0, 0.0, 11.14), 14.85, "MSJ_Interior_Upper", 56)
    g12.silinder((0.0, 0.0, 10.75), (0.0, 0.0, 10.88), 5.6, "MSJ_LED_Warm", 28)
    _make_part("11_Interior_Ruang_Sholat_Terlihat", g11, akar, c_det)

    # ================================================================== 12. DETAIL MIKRO NO-SHADOW (visible_shadow=False!)
    _make_part("12_Detail_Mikro_Railing_Lampu_NoShadow", g12, akar, c_det, shadow=False)

    # ================================================================== 13. VEGETASI PALEM PENDEK RIMBUN & POHON PENEDUH (GLB v2)
    p13 = bpy.data.objects.new("13_Vegetasi_Palem_Pohon_GLBv2", None)
    p13.parent = akar
    c_veg.objects.link(p13)

    # 3D ornamental shrubs in pavilion slate planters, signage bed & fountain garden corners
    g13_shrub = Geo()
    for side, px0, px1, py_front in [(-1, -16.45, -9.20, -13.40), (1, 9.25, 16.30, -13.35)]:
        for s_i, sx in enumerate(np.linspace(px0 + 0.95, px1 - 0.95, 6)):
            ma, mb = ("MSJ_Daun_Merah", "MSJ_Daun_Hijau") if s_i % 2 == 1 else ("MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2")
            semak_tropis_halus(g13_shrub, (float(sx), py_front - 0.70, Z_L2 + 0.62), 0.44, 0.50, ma, mb,
                               n_leaf=48, seed=200 + s_i + int(side > 0) * 30)
    for s_i, rx_s in enumerate(np.linspace(sx_m - 2.55, sx_m + 2.55, 6)):
        ma, mb = ("MSJ_Daun_Kuning", "MSJ_Daun_Hijau") if s_i % 2 == 1 else ("MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2")
        semak_tropis_halus(g13_shrub, (float(rx_s), sy_m - 0.42, sz_m + 0.24), 0.40, 0.42, ma, mb,
                           n_leaf=44, seed=350 + s_i)
    for fx_s, fy_s, sd_f in [(9.2, -20.6, 401), (13.6, -20.6, 402), (9.2, -25.4, 403), (13.6, -25.4, 404)]:
        semak_tropis_halus(g13_shrub, (fx_s, fy_s, 2.89), 0.46, 0.44, "MSJ_Daun_Hijau", "MSJ_Daun_Merah",
                           n_leaf=42, seed=sd_f)
    _make_part("13b_Semak_Planter_3D", g13_shrub, p13, c_veg)

    # 6 Shorter, Fuller, Wide-Canopy Plaza Palms (5.6-6.8 m total height — NEVER skinny poles!)
    palem_glb = GLB_V2_DIR / "alam" / "palem_raja_detail.glb"
    palm_scales = [0.94, 1.00, 0.96, 0.90, 0.96, 0.92]
    instance_bushy_plaza_palms(
        palem_glb, p13, c_veg,
        [(px, py, pz + 0.42, (idx * 67 + 15) % 360, palm_scales[idx]) for idx, (px, py, pz) in enumerate(palm_spots)],
    )

    # Lush Perimeter Broadleaf Trees (pohon_peneduh_detail.glb with Tajuk decimated ratio=0.30!)
    # Positioned strictly per sat_google_z20_masjid.jpg with ZERO wall clipping & ZERO blocked close-up cameras!
    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    instance_glb_prop(
        pohon_glb, p13, c_veg,
        [
            (-26.8, -24.5, 0.08,  32.0, 1.00),  # SW front-left MERR shade tree
            (-27.6, -10.0, 0.08, 145.0, 1.04),  # West MERR main shade tree (clear of SW terrace -21.2)
            (-29.5,  16.5, 0.08, 225.0, 1.02),  # NW MERR tree (keeps camera 10 crystal clear!)
            (-17.5,  21.8, 0.08, 310.0, 1.04),  # Rear-NW shade tree
            ( -2.0,  23.8, 0.08,  72.0, 1.02),  # Rear-North shade tree (per sat_google_z20)
            ( 15.8,  22.0, 0.08, 195.0, 1.04),  # Rear-NE shade tree (keeps camera 09 crystal clear!)
            ( 33.8,  -2.5, 0.08, 280.0, 0.96),  # Far-East tree clear of camera 09 NE terrace!
            ( 32.8, -15.5, 0.08,  88.0, 1.02),  # Far-East lush tree behind NE Wudhu wing
            ( 35.8, -38.5, 0.08, 170.0, 0.96),  # SE corner tree clear of rotunda & camera 05!
        ],
        decimate_tajuk_ratio=0.30,
    )

    # ================================================================== 14. PERABOT, PAYUNG, POT & LAMPU PLAZA (GLB v2)
    p14 = bpy.data.objects.new("14_Perabot_Payung_Pot_GLBv2", None)
    p14.parent = akar
    c_veg.objects.link(p14)

    g14 = Geo()
    # Sculpted white ceramic plaza pots with lush green shrubs flanking grand stairs (drone_11!)
    for px_c, py_c, pz_c, sd in [
        (-7.4, -25.3, 2.75, 501), (6.6, -25.3, 2.75, 502),
        (-3.2, -32.4, 1.45, 503), (3.2, -32.4, 1.45, 504),
        (-13.8, -39.4, 0.14, 505), (13.8, -39.4, 0.14, 506),
    ]:
        pot_keramik_semak(g14, px_c, py_c, pz_c, seed=sd)

    # Colored outdoor patio umbrellas + tables + stools clustered around open rotunda & East patio (drone_01, drone_07, sat_z20!)
    payung_taman_set(g14, 27.6, -21.2, 0.14, "MSJ_Payung_Merah", 1.38)
    payung_taman_set(g14, 28.2, -24.6, 0.14, "MSJ_Payung_Merah", 1.35)
    payung_taman_set(g14, 30.2, -29.2, 0.14, "MSJ_Payung_Biru", 1.38)
    payung_taman_set(g14, 29.8, -33.6, 0.14, "MSJ_Payung_Biru", 1.38)
    payung_taman_set(g14, 25.0, -37.2, 0.14, "MSJ_Payung_Biru", 1.34)

    # Sleek modern architectural plaza bollard lamps neatly lining the outer plaza curb
    for bx_l, by_l in [(-13.5, -43.2), (-6.8, -43.2), (0.0, -43.2), (6.8, -43.2), (13.5, -43.2), (21.2, -37.8)]:
        g14.silinder((bx_l, by_l, 0.14), (bx_l, by_l, 0.92), 0.065, "MSJ_Kusen_Gelap", 10)
        g14.silinder((bx_l, by_l, 0.72), (bx_l, by_l, 0.86), 0.068, "MSJ_LED_Warm", 10)
        g14.silinder((bx_l, by_l, 0.86), (bx_l, by_l, 0.94), 0.075, "MSJ_Kusen_Gelap", 10)
    _make_part("14b_Pot_Payung_Bollard_Plaza", g14, p14, c_veg)

    # Campus benches (`bangku_detail.glb`: rot=0 backrest -Y facing +Y; rot=180 backrest +Y facing -Y;
    # rot=+90 backrest +X facing -X; rot=-90 backrest -X facing +X).
    # EVERY bench sits backed cleanly against a solid architectural wall or slate garden curb, facing open space!
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "bangku_detail.glb", p14, c_veg,
        [
            # Pair backed against Wing 2 South wall (Y=-28.28), facing -Y toward open circular rotunda & patio
            ( 19.60, -28.70, 0.14, 180.0, 1.0),
            ( 21.85, -28.70, 0.14, 180.0, 1.0),
            # Fountain garden viewing bench backed against slate garden curb (Y=-26.20), facing -Y over plaza
            ( 12.60, -26.62, 2.75, 180.0, 1.0),
            # Shaded West walkway pair backed against Terrace 2 slate retaining wall (X=-15.50), facing -X garden
            (-16.02, -27.20, 0.14,  90.0, 1.0),
            (-16.02, -24.70, 0.14,  90.0, 1.0),
        ],
    )
    # Campus 3-bin sorting stations (`tempat_sampah_detail.glb`: rot=0 back +Y facing -Y; rot=+90 back -X facing +X;
    # rot=-90 back +X facing -X). Tucked discreetly flush against side walls, clear of all formal stairs & pots!
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "tempat_sampah_detail.glb", p14, c_veg,
        [
            # Flush against Wing 2 East wall (X=24.88) near Wudhu/kantin patio, openings facing +X toward patio
            ( 25.18, -24.50, 0.14,  90.0, 1.0),
            # Flush against Terrace 1 West slate retaining wall (X=-15.50), openings facing -X toward side walkway
            (-15.82, -32.80, 0.14, -90.0, 1.0),
            # Flush against NE Terrace East slate retaining wall (X=24.20) along FKM service walkway, facing +X
            ( 24.52,   2.50, 0.14,  90.0, 1.0),
        ],
    )
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "lampu_jalan_detail.glb", p14, c_veg,
        [
            (-32.5, -42.0, 0.08,   0.0, 0.95),
            ( 32.5, -42.0, 0.08, 180.0, 0.95),
            (-32.5,  18.0, 0.08,   0.0, 0.95),
            ( 32.5,  18.0, 0.08, 180.0, 0.95),
        ],
    )

    # Verify clean 14-part top-level hierarchy under Masjid_Ulul_Azmi_UNAIR (preserving matrix_world!)
    bpy.context.view_layer.update()
    parents_by_num = {}
    for ch in list(akar.children):
        nm = ch.name
        if len(nm) >= 3 and nm[:2].isdigit() and nm[2] == "_":
            parents_by_num[nm[:2]] = ch
    for ch in list(akar.children):
        nm = ch.name
        if len(nm) >= 3 and nm[:2].isdigit() and nm[2] in ("b", "c", "d"):
            par = parents_by_num.get(nm[:2])
            if par is not None:
                mw = ch.matrix_world.copy()
                ch.parent = par
                ch.matrix_world = mw
    bpy.context.view_layer.update()
    top_names = sorted(c.name for c in akar.children)
    print(f"[MASJID V4] Top-level named parts under Masjid_Ulul_Azmi_UNAIR ({len(top_names)}): {top_names}")
    return akar


def _buat_perbandingan_sat_topdown(render_dir: Path):
    """Generate side-by-side `v4_sat_vs_topdown.jpg` comparing rotated Google Satellite z=20
    (aligned front=-Y down) against `08_topdown_satellite_match.png`."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("[MASJID V4] PIL not available in Blender Python — skip side-by-side collage here.")
        return

    sat_path = REF_DIR / "sat_google_z20_masjid.jpg"
    zoom_path = REF_DIR / "sat_z20_zoom.jpg"
    td_path = render_dir / "08_topdown_satellite_match.png"
    if not td_path.exists():
        return
    src_sat = zoom_path if zoom_path.exists() else sat_path
    if not src_sat.exists():
        return

    img_sat = Image.open(src_sat).convert("RGB")
    # Rotate Google Satellite clockwise by 64 deg so the ESE front plaza (~116 deg azimuth)
    # aligns straight DOWN (-Y), matching `08_topdown_satellite_match.png` 1:1!
    w_s, h_s = img_sat.size
    pad = max(w_s, h_s)
    canvas = Image.new("RGB", (w_s + pad, h_s + pad), (42, 48, 44))
    canvas.paste(img_sat, (pad // 2, pad // 2))
    rot = canvas.rotate(-64.0, resample=Image.BICUBIC, expand=False)
    cx, cy = rot.size[0] // 2, rot.size[1] // 2
    crop_r = int(min(w_s, h_s) * 0.46)
    sat_crop = rot.crop((cx - crop_r, cy - crop_r, cx + crop_r, cy + crop_r))

    img_td = Image.open(td_path).convert("RGB")
    # Square-crop top-down render around center for matched 1:1 side-by-side framing
    wt, ht = img_td.size
    sq = min(wt, ht)
    td_crop = img_td.crop(((wt - sq) // 2, (ht - sq) // 2, (wt + sq) // 2, (ht + sq) // 2))

    side = 900
    sat_res = sat_crop.resize((side, side), Image.LANCZOS)
    td_res = td_crop.resize((side, side), Image.LANCZOS)

    out = Image.new("RGB", (side * 2 + 24, side + 64), (24, 28, 32))
    out.paste(sat_res, (8, 52))
    out.paste(td_res, (side + 16, 52))
    dr = ImageDraw.Draw(out)
    dr.text((20, 16), "GOOGLE SATELLITE Z=20 (2026) — Aligned Front = Down (-Y)", fill=(240, 244, 248))
    dr.text((side + 28, 16), "MASJID ULUL 'AZMI V4 — 08_topdown_satellite_match.png (ORTHO)", fill=(160, 230, 190))
    out_path = render_dir / "v4_sat_vs_topdown.jpg"
    out.save(out_path, quality=92)
    print(f"[MASJID V4] Saved side-by-side satellite comparison: {out_path}")


def export_and_render():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    buat_masjid_ulul_azmi_v4(DETAIL)

    total_v = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == 'MESH')
    total_t = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    print(f"[MASJID V4] Scene mesh stats: {total_v:,} verts, {total_t:,} tris")

    # Pack all images strictly BEFORE GLB export & .blend save
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    out_glb = Path(os.environ.get("MASJID_OUT", OUT_DIR / "masjid_ulul_azmi_detail.glb"))
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format='GLB',
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_apply=True,
    )
    print(f"[MASJID V4] Exported {out_glb} ({out_glb.stat().st_size / (1024 * 1024):.2f} MB)")

    out_blend = out_glb.with_suffix(".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"[MASJID V4] Saved {out_blend}")

    # ================================================================== RENDER-ONLY HORIZON PLANE (STRICTLY AFTER EXPORT & SAVE!)
    render_dir = Path(os.environ.get("MASJID_RENDER_DIR", OUT_DIR / "renders" / "masjid_v5"))
    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene

    bm_h = bmesh.new()
    sh = 2000.0  # 4000 x 4000 m procedural Surabaya terrain horizon plane
    bm_h.faces.new((
        bm_h.verts.new((-sh, -sh, -0.14)), bm_h.verts.new((sh, -sh, -0.14)),
        bm_h.verts.new((sh, sh, -0.14)), bm_h.verts.new((-sh, sh, -0.14)),
    ))
    me_h = bpy.data.meshes.new("RenderOnly_HorizonPlane")
    bm_h.to_mesh(me_h)
    bm_h.free()
    mat_h = bpy.data.materials.new("RenderOnly_HorizonMat")
    nth = mat_h.node_tree
    nth.nodes.clear()
    oh = nth.nodes.new("ShaderNodeOutputMaterial")
    bh = nth.nodes.new("ShaderNodeBsdfPrincipled")
    bh.inputs["Roughness"].default_value = 0.94
    tch = nth.nodes.new("ShaderNodeTexCoord")
    ns = nth.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 0.003
    ns.inputs["Detail"].default_value = 3.5
    rmp = nth.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.28
    rmp.color_ramp.elements[0].color = _srgb_to_lin("#566650")
    rmp.color_ramp.elements[1].position = 0.72
    rmp.color_ramp.elements[1].color = _srgb_to_lin("#6e746a")
    nth.links.new(tch.outputs["Object"], ns.inputs["Vector"])
    nth.links.new(ns.outputs["Fac"], rmp.inputs["Fac"])
    nth.links.new(rmp.outputs["Color"], bh.inputs["Base Color"])
    nth.links.new(bh.outputs["BSDF"], oh.inputs["Surface"])
    me_h.materials.append(mat_h)
    ob_h = bpy.data.objects.new("RenderOnly_HorizonPlane", me_h)
    ob_h.visible_shadow = False
    scene.collection.objects.link(ob_h)

    # EEVEE AgX Pipeline V2 Setup (1440x900, shadow_pool_size='1024')
    scene.render.engine = 'BLENDER_EEVEE'
    if hasattr(scene.eevee, "shadow_pool_size"):
        try:
            scene.eevee.shadow_pool_size = '1024'
        except Exception:
            pass
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -0.45
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass

    world = bpy.data.worlds.new("Sky_Masjid_V4")
    scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.25
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(40)
    sky.sun_rotation = math.radians(38)
    sky.air_density = 1.35
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.5
    elif hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.5
    wnt.links.new(sky.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", type='SUN')
    sun.energy = 2.95
    sun.color = (1.0, 0.97, 0.91)
    sun.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("Sun", sun)
    sun_o.rotation_euler = (math.radians(40), math.radians(14), math.radians(-34))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam")
    cam.clip_end = 10000
    cam_o = bpy.data.objects.new("Cam", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    only_views = {v.strip() for v in os.environ.get("MASJID_ONLY", "").split(",") if v.strip()}

    def shoot(pos, tgt, name, lens=28, ortho_scale=None, rot_z_deg=None):
        if only_views and name not in only_views:
            return
        if ortho_scale is not None:
            cam.type = 'ORTHO'
            cam.ortho_scale = ortho_scale
            cam_o.location = Vector(pos)
            cam_o.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg or 0.0))
        else:
            cam.type = 'PERSP'
            cam.lens = lens
            cam_o.location = Vector(pos)
            cam_o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / name)
        bpy.ops.render.render(write_still=True)
        print(f"[MASJID V4] Rendered {name}")

    # 10 Crisp 1440x900 EEVEE AgX QA Views
    shoot((0.0, -56.0, 5.8), (0.0, -9.0, 9.2), "01_front_plaza.png", lens=28)
    shoot((-34.0, -56.0, 27.5), (2.5, -12.0, 7.2), "02_aerial_34_hero.png", lens=28)
    shoot((13.6, -26.8, 5.0), (12.4, -14.5, 6.4), "03_closeup_arch_krawangan.png", lens=34)
    shoot((-18.7, -47.6, 2.0), (-18.7, -39.8, 1.45), "04_closeup_signage.png", lens=35)
    shoot((48.0, -38.0, 23.5), (12.0, -14.0, 5.5), "05_east_right_complex.png", lens=26)
    shoot((-46.0, -14.0, 19.5), (-4.0, -10.0, 8.0), "06_west_left_side.png", lens=26)
    shoot((2.0, 40.0, 27.5), (0.0, -1.0, 10.5), "07_rear_roof_top_check.png", lens=26)
    shoot((3.0, -13.5, 130.0), (3.0, -13.5, 0.0), "08_topdown_satellite_match.png", ortho_scale=98.0, rot_z_deg=0.0)
    shoot((31.5, 14.5, 11.2), (16.5, 0.5, 5.6), "09_closeup_ne_prayer_terrace.png", lens=32)
    shoot((-33.0, 12.0, 9.5), (-16.8, -4.5, 5.2), "10_closeup_sw_prayer_terrace.png", lens=32)

    _buat_perbandingan_sat_topdown(render_dir)


if __name__ == "__main__":
    export_and_render()
