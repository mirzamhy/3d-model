r"""
Gedung #1: Rektorat (Kantor Manajemen) Universitas Airlangga (Kampus MERR-C, Surabaya)
VERSI V3 (26 Des 2026) - massa dibangun ulang dari ukuran, bukan perkiraan.

Ukuran diperoleh dengan mencocokkan kamera tiga foto drone (`2025_aug_full_facade_wings_elevated_drone`,
`2025_dec_aerial_front_oblique`, `2025_dec_aerial_rear_side_nw_3`) dan satelit z=20 sekaligus; galat rata-rata
3 piksel. Tinggi paviliun dan Balairung diukur dari `2025_dec_aerial_rear_side_nw_2`. Hasil utama (meter):
  - Menara 31,0 x 31,2; tritisan utama 35,4 x 35,6 di Z 23,6; piramida mulai Z 27,8; puncak mustaka 41,9.
  - Lantai: teras papan nama 9,04; lantai 3 13,3; lantai 4 17,7. Tiga sayap teras identik (depan, barat, timur).
  - Empat paviliun sudut: teritisan 7,55, puncak 13,6. Balairung: nok 27,8, teritisan 17,0, sayap rendah 5,1-12,6.
  - Kedalaman dari kanopi depan sampai belakang Balairung 100 m.
Bagian yang masih taksiran: jendela sisi belakang dan sisi timur (tidak ada foto dekat), isi ruang, carport.

Sebelas bagian bernomor di bawah `Gedung_Rektorat_UNAIR_2026`:
  01_Tapak_Plaza_Jalan_Danau, 02_Struktur_Utama_Beranda_Kolom, 03_Atap_Joglo_Mustaka_4Sudut,
  04_Sayap_Belakang_Balairung, 05_Fasad_Signage_Medali_UNAIR, 06_Interior_Ruang_Lobi_Terlihat,
  07_MEP_Dak_AC_Ducting, 08_Detail_Mikro_Balustrade_Lampu_NoShadow, 09_Bendera_18_Animasi_3D,
  10_Vegetasi_Pohon_Semak_GLBv2, 11_Perabot_Lampu_Bangku_GLBv2

Koordinat lokal: muka utama menghadap -Y (plaza dan danau), +X = timur (kanan dari depan).
Untuk dipasang di peta: rot_z = -55 derajat, titik asal di (-212,0; -249,2) koordinat masterplan (dicocokkan ke satelit).
"""
import math
import os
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
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402
from bangunan import *  # noqa: E402,F403


def _srgb_to_lin(hx: str):
    hx = hx.lstrip("#")
    r = int(hx[0:2], 16) / 255.0
    g = int(hx[2:4], 16) / 255.0
    b = int(hx[4:6], 16) / 255.0
    f = lambda c: ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    return (f(r), f(g), f(b), 1.0)


def buat_pbr_custom(
    nama: str,
    diff_path: Path = None,
    norm_path: Path = None,
    rough_path: Path = None,
    tint_hex: str = "#ffffff",
    rough_val: float = 0.50,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_rough: float = 0.06,
    norm_strength: float = 0.60,
    ubin: float = 2.0,
    ao_mix: float = 0.0,
    ao_dist: float = 0.65,
    alpha_val: float = 1.0,
    alpha_from_tex: bool = False,
    emission_hex: str = None,
    emission_strength: float = 0.0,
    dua_sisi: bool = False,
    clip_uv: bool = False,
):
    """Create rich Blender 5.2 PBR material with packed textures, translucency & optional AO crevice."""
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
    if alpha_val < 0.999 or alpha_from_tex:
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = not dua_sisi

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    sc = 1.0 / max(ubin, 1e-4)
    mp.inputs["Scale"].default_value = (sc, sc, sc)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    if diff_path and diff_path.exists():
        img_d = bpy.data.images.load(str(diff_path), check_existing=True)
        img_d.pack()
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = img_d
        if clip_uv:
            tex_d.extension = 'CLIP'
        nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
        col_out = tex_d.outputs["Color"]
        if alpha_from_tex:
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
        col_node = nt.nodes.new("ShaderNodeRGB")
        col_node.outputs["Color"].default_value = _srgb_to_lin(tint_hex)
        col_out = col_node.outputs["Color"]

    if ao_mix > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.24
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

    if hasattr(kit, "_MAT"):
        kit._MAT[nama] = mat
    return mat


def daftar_material_rektorat():
    """Register all V2 calibrated PBR materials after kit.bersih()."""
    for nm, hx, rgh in [
        ("REK_Putih", "#f4f3ed", 0.78),
        ("REK_Putih_Krem", "#e8e3d8", 0.80),
        ("REK_Dak_Beton", "#c9ccc8", 0.78),
        ("REK_Apron_Beton", "#9da0a2", 0.76),
        ("REK_Marmer_Grigio", "#3c4046", 0.20),
        ("REK_Marmer_Border", "#6c7076", 0.34),
        ("REK_Granit_Krem", "#ebe5d8", 0.30),
        ("REK_Paving_Wajik", "#9ea2a6", 0.62),
        ("REK_Rumput_Emerald", "#2b6e3c", 0.88),
        ("REK_Rumput_Site", "#446a3f", 0.90),
        ("REK_Air_Danau", "#224640", 0.08),
        ("REK_Genteng_Maroon", "#764035", 0.68),
        ("REK_Genteng_Maroon_B", "#6b382e", 0.72),
        ("REK_Genteng_Maroon_C", "#80473b", 0.66),
        ("REK_Bubungan", "#522b23", 0.68),
        ("REK_Kemuncak", "#f4f3ee", 0.32),
        ("REK_Biru_Lis", "#184285", 0.36),
        ("REK_Biru_Catur", "#1c4a94", 0.12),
        ("REK_Kaca_Catur_Putih", "#eef4f8", 0.10),
        ("REK_Kaca_Fasad", "#2c4458", 0.04),
        ("REK_Kaca_Pintu", "#3f5e75", 0.04),
        ("REK_Kaca_Gelap", "#141b22", 0.06),
        ("REK_Kusen_Hitam", "#1f2329", 0.32),
        ("REK_Interior_Dinding", "#f3ecdc", 0.82),
        ("REK_Interior_Lantai", "#e8e0cf", 0.24),
        ("REK_Interior_Kayu", "#a67144", 0.48),
        ("REK_Interior_Tirai", "#e2ddd0", 0.76),
        ("REK_Interior_Plafon", "#f6f3eb", 0.80),
        ("REK_LED_Interior", "#ffe8bf", 0.20),
        ("REK_Tembaga", "#cf8d50", 0.24),
        ("REK_Perunggu_Gelap", "#4e2a17", 0.36),
        ("REK_Kuning_UNAIR", "#f2be22", 0.24),
        ("REK_LED_Warm", "#ffe4b5", 0.20),
        ("REK_Lampu_Globe", "#fffdf7", 0.18),
        ("REK_Grate_Gelap", "#2a2d32", 0.55),
        ("REK_Aspal", "#3b3f45", 0.84),
        ("REK_Marka_Putih", "#f0f2f4", 0.74),
        ("REK_Curb_Hitam", "#23262b", 0.80),
        ("REK_Curb_Putih", "#eaebe8", 0.76),
        ("REK_AC_Body", "#e2e5e8", 0.42),
        ("REK_AC_Dark", "#25292f", 0.52),
        ("REK_Louver_MEP", "#5e646c", 0.46),
        ("REK_Galvanized", "#b4bbc2", 0.34),
        ("REK_Baja_Gelap", "#282c32", 0.40),
        ("REK_Daun_Semak", "#2a5d2e", 0.60),
        ("REK_Daun_Semak_2", "#3b7537", 0.58),
        ("REK_Pot_Putih", "#eae6dc", 0.66),
    ]:
        # Pass tekstur="_custom" so bangunan.objek() ALWAYS generates clean UVMap (TEXCOORD_0) on EVERY part!
        bahan(nm, hx, kasar=rgh, tekstur="_custom", ubin=1.0)

    # Architectural plaster & concrete decks
    buat_pbr_custom(
        "REK_Putih",
        TEX_DIR / "plester_halus_d.png", TEX_DIR / "plester_halus_n.png", TEX_DIR / "plester_halus_r.png",
        tint_hex="#fcfbf7", norm_strength=0.32, ubin=3.2, ao_mix=0.28, ao_dist=0.65,
    )
    buat_pbr_custom(
        "REK_Putih_Krem",
        TEX_DIR / "plester_halus_d.png", TEX_DIR / "plester_halus_n.png", TEX_DIR / "plester_halus_r.png",
        tint_hex="#ebe5da", norm_strength=0.38, ubin=3.0, ao_mix=0.32, ao_dist=0.60,
    )
    buat_pbr_custom(
        "REK_Dak_Beton",
        TEX_DIR / "dak_beton_d.png", TEX_DIR / "dak_beton_n.png", TEX_DIR / "dak_beton_r.png",
        tint_hex="#f2f3f0", norm_strength=0.45, ubin=5.0, ao_mix=0.22, ao_dist=0.70,
    )
    buat_pbr_custom(
        "REK_Apron_Beton",
        TEX_DIR / "dak_beton_d.png", TEX_DIR / "dak_beton_n.png", TEX_DIR / "dak_beton_r.png",
        tint_hex="#a6a9ab", norm_strength=0.45, ubin=6.0, ao_mix=0.20, ao_dist=0.65,
    )
    buat_pbr_custom(
        "REK_Marmer_Grigio",
        TEX_DIR / "marmer_grigio_d.png", TEX_DIR / "marmer_grigio_n.png", TEX_DIR / "marmer_grigio_r.png",
        tint_hex="#ffffff", coat=0.38, norm_strength=0.35, ubin=1.6, ao_mix=0.20,
    )
    buat_pbr_custom(
        "REK_Marmer_Border",
        TEX_DIR / "plaza_granit_krem_d.png", TEX_DIR / "plaza_granit_krem_n.png", TEX_DIR / "plaza_granit_krem_r.png",
        tint_hex="#7b7f85", norm_strength=0.42, ubin=2.4, ao_mix=0.20,
    )
    buat_pbr_custom(
        "REK_Granit_Krem",
        TEX_DIR / "plaza_granit_krem_d.png", TEX_DIR / "plaza_granit_krem_n.png", TEX_DIR / "plaza_granit_krem_r.png",
        tint_hex="#ffffff", coat=0.16, norm_strength=0.42, ubin=3.2, ao_mix=0.18,
    )
    buat_pbr_custom(
        "REK_Paving_Wajik",
        TEX_DIR / "paving_wajik_d.png", TEX_DIR / "paving_wajik_n.png", TEX_DIR / "paving_wajik_r.png",
        tint_hex="#ffffff", norm_strength=0.58, ubin=4.4, ao_mix=0.14,
    )
    buat_pbr_custom(
        "REK_Rumput_Emerald",
        TEX_DIR / "rumput_emerald_d.png", TEX_DIR / "rumput_emerald_n.png", None,
        tint_hex="#cfc79c", rough_val=0.88, norm_strength=0.50, ubin=3.5, ao_mix=0.16,
    )
    buat_pbr_custom(
        "REK_Rumput_Site",
        TEX_DIR / "rumput_emerald_d.png", TEX_DIR / "rumput_emerald_n.png", None,
        tint_hex="#a8a582", rough_val=0.92, norm_strength=0.35, ubin=10.0, ao_mix=0.16,
    )
    buat_pbr_custom(
        "REK_Air_Danau",
        tint_hex="#234842", rough_val=0.06, metallic=0.05, coat=0.85, coat_rough=0.03,
    )

    # Calibrated warm rich chestnut-terracotta brown roof tiles (#723d33 - #7d463a under AgX)
    buat_pbr_custom(
        "REK_Genteng_Maroon",
        TEX_DIR / "genteng_maroon_d.png", TEX_DIR / "genteng_maroon_n.png", TEX_DIR / "genteng_maroon_r.png",
        tint_hex="#e4d2ce", norm_strength=0.64, ubin=2.6, ao_mix=0.28, ao_dist=0.75, dua_sisi=True,
    )
    buat_pbr_custom(
        "REK_Genteng_Maroon_B",
        TEX_DIR / "genteng_maroon_d.png", TEX_DIR / "genteng_maroon_n.png", TEX_DIR / "genteng_maroon_r.png",
        tint_hex="#d2bfba", norm_strength=0.64, ubin=2.6, ao_mix=0.30, ao_dist=0.75, dua_sisi=True,
    )
    buat_pbr_custom(
        "REK_Genteng_Maroon_C",
        TEX_DIR / "genteng_maroon_d.png", TEX_DIR / "genteng_maroon_n.png", TEX_DIR / "genteng_maroon_r.png",
        tint_hex="#efe0dc", norm_strength=0.64, ubin=2.6, ao_mix=0.26, ao_dist=0.75, dua_sisi=True,
    )
    buat_pbr_custom("REK_Bubungan", tint_hex="#8a5c50", rough_val=0.62, ao_mix=0.28)
    buat_pbr_custom("REK_Kemuncak", tint_hex="#f6f5f0", rough_val=0.28, coat=0.18, ao_mix=0.20, dua_sisi=True)
    buat_pbr_custom("REK_Biru_Lis", tint_hex="#194488", rough_val=0.34, coat=0.14, ao_mix=0.18)

    # L3 checkerboard & TRANSLUCENT sky-reflective architectural glass (rich contrast + visible warm interiors!)
    buat_pbr_custom("REK_Biru_Catur", tint_hex="#1c4c96", rough_val=0.06, metallic=0.18, coat=0.72, coat_rough=0.03)
    buat_pbr_custom("REK_Kaca_Catur_Putih", tint_hex="#eef4f9", rough_val=0.08, metallic=0.10, coat=0.60, coat_rough=0.04)
    buat_pbr_custom(
        "REK_Kaca_Fasad", tint_hex="#1f2f3c", rough_val=0.06, metallic=0.10, coat=0.45, coat_rough=0.04,
        alpha_val=0.84, dua_sisi=True,
    )
    buat_pbr_custom(
        "REK_Kaca_Pintu", tint_hex="#3f5e75", rough_val=0.04, metallic=0.16, coat=0.90, coat_rough=0.03,
        alpha_val=0.38, dua_sisi=True,
    )
    buat_pbr_custom("REK_Kaca_Gelap", tint_hex="#1b252e", rough_val=0.07, metallic=0.10, coat=0.75, coat_rough=0.03)
    buat_pbr_custom("REK_Kusen_Hitam", tint_hex="#1e2228", rough_val=0.30, metallic=0.55)

    # Warm-lit visible architectural interiors (subtle warm interior bounce so rooms & lobby glow warmly through glass!)
    buat_pbr_custom(
        "REK_Interior_Dinding", tint_hex="#f3ecdc", rough_val=0.82,
        emission_hex="#ffeed2", emission_strength=0.28, dua_sisi=True,
    )
    buat_pbr_custom(
        "REK_Interior_Lantai",
        TEX_DIR / "plaza_granit_krem_d.png", TEX_DIR / "plaza_granit_krem_n.png", None,
        tint_hex="#f2ebdc", rough_val=0.22, coat=0.35, ubin=2.4,
        emission_hex="#fff0d8", emission_strength=0.16,
    )
    buat_pbr_custom(
        "REK_Interior_Kayu", tint_hex="#aa7244", rough_val=0.48, coat=0.14,
        emission_hex="#c9884e", emission_strength=0.22,
    )
    buat_pbr_custom(
        "REK_Interior_Tirai", tint_hex="#e5e0d4", rough_val=0.76,
        emission_hex="#fff2dc", emission_strength=0.20, dua_sisi=True,
    )
    buat_pbr_custom(
        "REK_Interior_Plafon", tint_hex="#f6f3eb", rough_val=0.80,
        emission_hex="#fff3df", emission_strength=0.35, dua_sisi=True,
    )
    buat_pbr_custom("REK_LED_Interior", tint_hex="#fff2d6", rough_val=0.18, emission_hex="#ffe1ad", emission_strength=4.2, dua_sisi=True)

    # Signage, lighting & metals
    buat_pbr_custom("REK_Tembaga", tint_hex="#cf8d50", rough_val=0.24, metallic=0.88, coat=0.20)
    buat_pbr_custom("REK_Perunggu_Gelap", tint_hex="#4e2a17", rough_val=0.36, metallic=0.78, ao_mix=0.30)
    buat_pbr_custom("REK_Kuning_UNAIR", tint_hex="#f2be22", rough_val=0.22, metallic=0.85)
    buat_pbr_custom("REK_LED_Warm", tint_hex="#fff0d4", rough_val=0.20, emission_hex="#ffdfaa", emission_strength=3.4)
    buat_pbr_custom("REK_Lampu_Globe", tint_hex="#fffef8", rough_val=0.18, coat=0.40, emission_hex="#fff5de", emission_strength=1.5)
    buat_pbr_custom("REK_Grate_Gelap", tint_hex="#26292e", rough_val=0.50, metallic=0.60)

    # Roads, curbs & MEP
    buat_pbr_custom(
        "REK_Aspal",
        TEX_DIR / "aspal_jalan_d.png", TEX_DIR / "aspal_jalan_n.png", TEX_DIR / "aspal_jalan_r.png",
        tint_hex="#ffffff", norm_strength=0.55, ubin=6.5, ao_mix=0.14,
    )
    buat_pbr_custom("REK_Marka_Putih", tint_hex="#f1f3f5", rough_val=0.74)
    buat_pbr_custom("REK_Curb_Hitam", tint_hex="#22252a", rough_val=0.80)
    buat_pbr_custom("REK_Curb_Putih", tint_hex="#ecece8", rough_val=0.74)
    buat_pbr_custom("REK_AC_Body", tint_hex="#e3e6e9", rough_val=0.40, metallic=0.20, ao_mix=0.22)
    buat_pbr_custom("REK_AC_Dark", tint_hex="#22262c", rough_val=0.52, metallic=0.38)
    buat_pbr_custom(
        "REK_Louver_MEP",
        TEX_DIR / "louver_mep_d.png", TEX_DIR / "louver_mep_n.png", TEX_DIR / "louver_mep_r.png",
        metallic=0.45, norm_strength=0.72, ubin=1.0, ao_mix=0.24, dua_sisi=True,
    )
    buat_pbr_custom("REK_Galvanized", tint_hex="#b6bdc4", rough_val=0.34, metallic=0.82, ao_mix=0.16, dua_sisi=True)
    buat_pbr_custom("REK_Baja_Gelap", tint_hex="#262a30", rough_val=0.38, metallic=0.65)
    buat_pbr_custom("REK_Daun_Semak", tint_hex="#275c2b", rough_val=0.58, dua_sisi=True)
    buat_pbr_custom("REK_Daun_Semak_2", tint_hex="#3a7836", rough_val=0.55, dua_sisi=True)
    buat_pbr_custom("REK_Pot_Putih", tint_hex="#eae6dc", rough_val=0.65, ao_mix=0.24)


# ------------------------------------------------------------------ COLLECTION & HIERARCHY HELPERS

def _new_coll(name: str, parent_coll):
    c = bpy.data.collections.new(name)
    parent_coll.children.link(c)
    return c


def _link_obj(ob, coll):
    for old_c in list(ob.users_collection):
        old_c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob


def _ensure_box_uv(me):
    """Guarantee every mesh object has clean world-meter box-projected UVMap (TEXCOORD_0) for PBR textures."""
    if len(me.uv_layers) > 0:
        return
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for loop in f.loops:
            co = loop.vert.co
            if nz >= nx and nz >= ny:
                loop[uv_layer].uv = (co.x, co.y)
            elif nx >= ny:
                loop[uv_layer].uv = (co.y, co.z)
            else:
                loop[uv_layer].uv = (co.x, co.z)
    bm.to_mesh(me)
    bm.free()


def _make_part(name: str, g: Geo, parent, coll, shadow=True):
    ob = objek(name, g, parent)
    if ob.type == 'MESH':
        _ensure_box_uv(ob.data)
    ob.visible_shadow = shadow
    _link_obj(ob, coll)
    return ob


def _poly_slab(g: Geo, pts_xy, z0: float, z1: float, mat: str):
    """Closed extruded prism from CW or CCW 2D polygon."""
    pts = [np.array(p, float) for p in pts_xy]
    s = sum((pts[(i + 1) % len(pts)][0] - pts[i][0]) * (pts[(i + 1) % len(pts)][1] + pts[i][1]) for i in range(len(pts)))
    if s > 0:
        pts = pts[::-1]
    n = len(pts)
    verts = np.array([(p[0], p[1], z0) for p in pts] + [(p[0], p[1], z1) for p in pts], float)
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    g.tambah(verts, faces, mat)


def _catmull_rom(pts_xy, segs: int = 6):
    pts = [np.array(p, float) for p in pts_xy]
    n = len(pts)
    if n < 3:
        return pts
    out = []
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        for k in range(segs):
            t = k / float(segs)
            t2, t3 = t * t, t * t * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(q)
    out.append(pts[-1])
    return out


def _road_ribbon(
    g: Geo,
    waypoints_xy,
    half_w: float,
    z0: float,
    z1: float,
    mat: str,
    add_dashes: bool = True,
    add_curbs: bool = True,
    segs: int = 6,
    dash_len: float = 2.6,
    gap_len: float = 3.0,
):
    """Smooth curved asphalt road ribbon with optional white center dashes, edge lines & B/W curbs."""
    pts = _catmull_rom(waypoints_xy, segs=segs)
    m = len(pts)
    left_pts, right_pts, normals = [], [], []
    for i in range(m):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == m - 1:
            d = pts[-1] - pts[-2]
        else:
            d1 = pts[i] - pts[i - 1]
            d2 = pts[i + 1] - pts[i]
            n1 = d1 / max(np.linalg.norm(d1), 1e-6)
            n2 = d2 / max(np.linalg.norm(d2), 1e-6)
            d = n1 + n2
            if np.linalg.norm(d) < 1e-4:
                d = n2
        t = d / max(np.linalg.norm(d), 1e-6)
        n = np.array([-t[1], t[0]], float)
        normals.append(n)
        left_pts.append(pts[i] + n * half_w)
        right_pts.append(pts[i] - n * half_w)

    # Asphalt deck quads
    for i in range(m - 1):
        quad = [right_pts[i], right_pts[i + 1], left_pts[i + 1], left_pts[i]]
        _poly_slab(g, quad, z0, z1, mat)

    # Edge lines & alternating B/W painted curbs
    curb_w = 0.24
    for i in range(m - 1):
        c_mat = "REK_Curb_Putih" if (i % 2 == 0) else "REK_Curb_Hitam"
        if add_curbs:
            q_l = [left_pts[i], left_pts[i + 1], left_pts[i + 1] + normals[i + 1] * curb_w, left_pts[i] + normals[i] * curb_w]
            q_r = [right_pts[i] - normals[i] * curb_w, right_pts[i + 1] - normals[i + 1] * curb_w, right_pts[i + 1], right_pts[i]]
            _poly_slab(g, q_l, z0, z1 + 0.11, c_mat)
            _poly_slab(g, q_r, z0, z1 + 0.11, c_mat)
        # Solid white edge strips
        ew = 0.12
        el = [left_pts[i] - normals[i] * (ew + 0.14), left_pts[i + 1] - normals[i + 1] * (ew + 0.14),
              left_pts[i + 1] - normals[i + 1] * 0.14, left_pts[i] - normals[i] * 0.14]
        er = [right_pts[i] + normals[i] * 0.14, right_pts[i + 1] + normals[i + 1] * 0.14,
              right_pts[i + 1] + normals[i + 1] * (ew + 0.14), right_pts[i] + normals[i] * (ew + 0.14)]
        _poly_slab(g, el, z1, z1 + 0.012, "REK_Marka_Putih")
        _poly_slab(g, er, z1, z1 + 0.012, "REK_Marka_Putih")

    # Dashed white centerline markings
    if add_dashes:
        dist_acc = 0.0
        period = dash_len + gap_len
        for i in range(m - 1):
            seg_d = float(np.linalg.norm(pts[i + 1] - pts[i]))
            if (dist_acc % period) < dash_len:
                n0, n1 = normals[i], normals[i + 1]
                q_d = [pts[i] - n0 * 0.09, pts[i + 1] - n1 * 0.09, pts[i + 1] + n1 * 0.09, pts[i] + n0 * 0.09]
                _poly_slab(g, q_d, z1, z1 + 0.012, "REK_Marka_Putih")
            dist_acc += seg_d


# ------------------------------------------------------------------ ARCHITECTURAL GEOMETRY HELPERS

def baluster_klasik(g: Geo, x0, y0, x1, y1, z0, h=0.95, jarak=0.19, pier_step=4.4, mat="REK_Putih", mat_cap="REK_Putih_Krem"):
    """Classical vase-profile concrete balustrade with plinth, profiled handrail & newel piers."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 0.2:
        return
    ang = math.degrees(math.atan2(dy, dx))
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5

    g.kotak((cx, cy, z0 + 0.06), (L, 0.22, 0.12), mat_cap, R=(0, 0, ang))
    g.kotak((cx, cy, z0 + h - 0.05), (L + 0.06, 0.26, 0.10), mat_cap, R=(0, 0, ang))
    g.kotak((cx, cy, z0 + h - 0.12), (L, 0.20, 0.04), mat, R=(0, 0, ang))

    bh = h - 0.22
    prof = [
        (0.058, 0.0), (0.058, bh * 0.10), (0.036, bh * 0.20),
        (0.062, bh * 0.42), (0.052, bh * 0.62), (0.032, bh * 0.80),
        (0.052, bh * 0.90), (0.056, bh),
    ]

    n_seg = max(1, int(round(L / pier_step)))
    pier_ts = [i / n_seg for i in range(n_seg + 1)]
    for pt in pier_ts:
        px, py = x0 + dx * pt, y0 + dy * pt
        g.kotak((px, py, z0 + h * 0.5), (0.34, 0.34, h), mat, R=(0, 0, ang))
        g.kotak((px, py, z0 + h + 0.045), (0.42, 0.42, 0.09), mat_cap, R=(0, 0, ang))

    n_bal = max(2, int(L / jarak))
    for i in range(1, n_bal):
        t_pos = i / n_bal
        if any(abs(t_pos - pt) * L < 0.24 for pt in pier_ts):
            continue
        bx, by = x0 + dx * t_pos, y0 + dy * t_pos
        g.bubut(prof, mat, 8, (bx, by, z0 + 0.12))


def kolom_klasik(g: Geo, x, y, z_bot, z_top, r_bot=0.38, r_top=0.34):
    """Classical cylindrical column with tiered plinth, torus ring, tapered shaft & Doric capital."""
    g.kotak((x, y, z_bot + 0.36), (r_bot * 2.55, r_bot * 2.55, 0.72), "REK_Putih_Krem")
    g.kotak((x, y, z_bot + 0.76), (r_bot * 2.30, r_bot * 2.30, 0.10), "REK_Putih")
    g.bubut([(r_bot * 1.24, 0.0), (r_bot * 1.28, 0.06), (r_bot * 1.12, 0.13), (r_bot, 0.18)], "REK_Putih_Krem", 20, (x, y, z_bot + 0.81))
    g.silinder((x, y, z_bot + 0.98), (x, y, z_top - 0.52), r_bot, "REK_Putih", 24, r_top)
    g.bubut([(r_top, 0.0), (r_top * 1.10, 0.06), (r_top * 1.05, 0.11), (r_top * 1.32, 0.24), (r_top * 1.36, 0.30)], "REK_Putih_Krem", 20, (x, y, z_top - 0.52))
    g.kotak((x, y, z_top - 0.11), (r_top * 2.85, r_top * 2.85, 0.22), "REK_Putih_Krem")


def lampu_victorian_4bola(g: Geo, x, y, z0):
    """Classical white Victorian 4-globe lamp with S-curve arms (placed in NoShadow micro mesh)."""
    g.bubut([(0.20, 0.0), (0.19, 0.12), (0.14, 0.22), (0.12, 0.65), (0.085, 0.80)], "REK_Putih_Krem", 12, (x, y, z0))
    g.silinder((x, y, z0 + 0.78), (x, y, z0 + 2.48), 0.068, "REK_Putih", 12, 0.045)
    g.bubut([(0.09, 0.0), (0.11, 0.05), (0.06, 0.12)], "REK_Putih_Krem", 12, (x, y, z0 + 2.46))
    g.bola((x, y, z0 + 2.74), 0.165, "REK_Lampu_Globe", 14, 10)
    for ang_deg in (30, 150, 270):
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        pts = [(0.04, 2.02), (0.20, 2.08), (0.36, 2.24), (0.46, 2.38), (0.48, 2.46)]
        for k in range(len(pts) - 1):
            r0, h0 = pts[k]
            r1, h1 = pts[k + 1]
            g.batang((x + ca * r0, y + sa * r0, z0 + h0), (x + ca * r1, y + sa * r1, z0 + h1), 0.024, 0.020, "REK_Putih")
        g.batang((x + ca * 0.05, y + sa * 0.05, z0 + 2.22), (x + ca * 0.28, y + sa * 0.28, z0 + 2.18), 0.014, 0.014, "REK_Putih")
        g.bubut([(0.065, 0.0), (0.08, 0.04), (0.045, 0.08)], "REK_Putih_Krem", 10, (x + ca * 0.48, y + sa * 0.48, z0 + 2.44))
        g.bola((x + ca * 0.48, y + sa * 0.48, z0 + 2.63), 0.145, "REK_Lampu_Globe", 14, 10)


def semak_daun_3d(g: Geo, pos, radius=0.48, tinggi=0.55, seed=1):
    """3D broadleaf ornamental shrub built from angled leaf clusters."""
    rng = np.random.default_rng(seed)
    cx, cy, cz = pos
    g.bola((cx, cy, cz + tinggi * 0.44), radius * 0.50, "REK_Daun_Semak", 8, 6)
    for i in range(30):
        th = rng.uniform(0, 2 * math.pi)
        ph = rng.uniform(0.15, 0.85) * math.pi * 0.5
        rr = rng.uniform(0.42, 1.0) * radius
        lx = cx + math.cos(th) * math.cos(ph) * rr
        ly = cy + math.sin(th) * math.cos(ph) * rr
        lz = cz + tinggi * 0.20 + math.sin(ph) * tinggi * 0.80
        w = rng.uniform(0.14, 0.24)
        mat = "REK_Daun_Semak" if i % 2 == 0 else "REK_Daun_Semak_2"
        g.kotak((lx, ly, lz), (w, w * 0.65, 0.025), mat, R=(rng.uniform(-45, 45), rng.uniform(-45, 45), math.degrees(th)))


def jendela_french(t, w, h, nx=6, ny=7, transom_row=4):
    """Translucent sky-reflective white French mullion window (NO pitch-black backing — opens to 06_Interior!)."""
    g = Geo()
    x0, x1 = -w / 2, w / 2
    d = 0.22
    g.bidang((x0 + 0.05, 0.05, -d), (x1 - 0.05, 0.05, -d), (x1 - 0.05, h - 0.05, -d), (x0 + 0.05, h - 0.05, -d), "REK_Kaca_Pintu")
    bingkai(g, x0, 0.0, x1, h, 0.085, -d + 0.05, 0.08, "REK_Putih")
    g.balok((x0 - 0.06, -0.05, -d - 0.02), (x1 + 0.06, 0.02, 0.07), "REK_Putih_Krem")
    for i in range(1, nx):
        xm = x0 + 0.08 + (w - 0.16) * i / nx
        g.balok((xm - 0.018, 0.06, -d + 0.01), (xm + 0.018, h - 0.06, -d + 0.055), "REK_Putih")
    for j in range(1, ny):
        ym = 0.08 + (h - 0.16) * j / ny
        thk = 0.048 if j == transom_row else 0.018
        g.balok((x0 + 0.06, ym - thk, -d + 0.01), (x1 - 0.06, ym + thk, -d + 0.065), "REK_Putih")
    return g


def pintu_utama_rektorat_v2(t, w=5.2, h=4.35):
    """Main French double doors with Grigio Carnico marble architrave & translucent glass opening into warm lobby."""
    g = Geo()
    x0, x1 = -w / 2, w / 2
    d = 0.24
    h_pintu = 2.95

    arch_w = 0.36
    g.balok((x0 - arch_w, 0.0, -d - 0.02), (x0 + 0.08, h + 0.26, 0.08), "REK_Marmer_Grigio")
    g.balok((x1 - 0.08, 0.0, -d - 0.02), (x1 + arch_w, h + 0.26, 0.08), "REK_Marmer_Grigio")
    g.balok((x0 - arch_w, h - 0.06, -d - 0.02), (x1 + arch_w, h + 0.26, 0.08), "REK_Marmer_Grigio")

    bingkai(g, x0 + 0.08, 0.0, x1 - 0.08, h - 0.06, 0.09, -d + 0.06, 0.08, "REK_Putih")
    g.balok((x0 + 0.08, h_pintu - 0.055, -d), (x1 - 0.08, h_pintu + 0.055, -d + 0.09), "REK_Putih")

    # Translucent sky-reflective glass (warm marble lobby shines through!)
    g.bidang((x0 + 0.10, 0.04, -d - 0.01), (x1 - 0.10, 0.04, -d - 0.01), (x1 - 0.10, h - 0.10, -d - 0.01), (x0 + 0.10, h - 0.10, -d - 0.01), "REK_Kaca_Pintu")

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
        gx = ax + 0.14 if sisi == 1 else bx - 0.14
        g.silinder((gx, 0.85, -d + 0.09), (gx, 1.55, -d + 0.09), 0.018, "BG_Logam", 10)
        g.balok((gx - 0.015, 0.90, -d + 0.03), (gx + 0.015, 0.94, -d + 0.09), "BG_Logam")
        g.balok((gx - 0.015, 1.46, -d + 0.03), (gx + 0.015, 1.50, -d + 0.09), "BG_Logam")

    y_mid_tr = (h_pintu + h - 0.10) * 0.5
    g.balok((x0 + 0.12, y_mid_tr - 0.02, -d + 0.01), (x1 - 0.12, y_mid_tr + 0.02, -d + 0.05), "REK_Putih")
    for xm in (-1.05, 1.05):
        g.balok((xm - 0.03, h_pintu + 0.05, -d + 0.01), (xm + 0.03, h - 0.12, -d + 0.06), "REK_Putih")
    return g


def jendela_bay_l2(t, w=5.4, h=2.50, nx=4):
    """Translucent reflective architectural glass window bay (NO black backing — reveals 06_Interior rooms!)."""
    g = Geo()
    x0, x1 = -w / 2, w / 2
    d = 0.24
    g.bidang((x0 + 0.04, 0.04, -d), (x1 - 0.04, 0.04, -d), (x1 - 0.04, h - 0.04, -d), (x0 + 0.04, h - 0.04, -d), "REK_Kaca_Fasad")
    bingkai(g, x0, 0.0, x1, h, 0.065, -d + 0.05, 0.07, "REK_Kusen_Hitam")
    for i in range(1, nx):
        xm = x0 + w * i / nx
        g.balok((xm - 0.025, 0.05, -d + 0.01), (xm + 0.025, h - 0.05, -d + 0.06), "REK_Kusen_Hitam")
    yt = h * 0.78
    g.balok((x0 + 0.05, yt - 0.025, -d + 0.01), (x1 - 0.05, yt + 0.025, -d + 0.06), "REK_Kusen_Hitam")
    # Crisp light architectural sill
    g.balok((x0 - 0.04, -0.05, -d - 0.02), (x1 + 0.04, 0.01, 0.05), "REK_Putih_Krem")
    return g


def atap_joglo_sudut(g: Geo, t, x0, y0, x1, y1, z_base, h_skirt=1.25, h_pyr=3.95, eave_out=0.95, benih=120):
    """True 2-tier Javanese Joglo corner pyramid roof (lower flared skirt + steep upper pointed pyramid).
    Zero ridge ears, zero floating beams, clean white soffit & thin UNAIR blue fascia!
    """
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    # Clean white soffit inset inside outer eave + thin blue vertical fascia trim
    g.lempeng(persegi(x0 - eave_out + 0.14, y0 - eave_out + 0.14, x1 + eave_out - 0.14, y1 + eave_out - 0.14),
              z_base - 0.24, z_base - 0.02, "REK_Putih", mat_sisi="REK_Putih")
    w_f = (x1 - x0) + 2.0 * eave_out
    d_f = (y1 - y0) + 2.0 * eave_out
    g.kotak((cx, y0 - eave_out + 0.06, z_base - 0.08), (w_f, 0.12, 0.20), "REK_Biru_Lis")
    g.kotak((cx, y1 + eave_out - 0.06, z_base - 0.08), (w_f, 0.12, 0.20), "REK_Biru_Lis")
    g.kotak((x0 - eave_out + 0.06, cy, z_base - 0.08), (0.12, d_f, 0.20), "REK_Biru_Lis")
    g.kotak((x1 + eave_out - 0.06, cy, z_base - 0.08), (0.12, d_f, 0.20), "REK_Biru_Lis")

    # Lower skirt outer corners & knee corners
    P_o = [
        (x0 - eave_out, y0 - eave_out, z_base),
        (x1 + eave_out, y0 - eave_out, z_base),
        (x1 + eave_out, y1 + eave_out, z_base),
        (x0 - eave_out, y1 + eave_out, z_base),
    ]
    knee_in = 1.45
    z_knee = z_base + h_skirt
    P_k = [
        (x0 + knee_in, y0 + knee_in, z_knee),
        (x1 - knee_in, y0 + knee_in, z_knee),
        (x1 - knee_in, y1 - knee_in, z_knee),
        (x0 + knee_in, y1 - knee_in, z_knee),
    ]
    apex = (cx, cy, z_knee + h_pyr)
    mats = ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C")

    for i in range(4):
        j = (i + 1) % 4
        atap_bidang(g, t, [P_o[i], P_o[j], P_k[j], P_k[i]], mats, bawah="REK_Putih", benih=benih + i)
        bubungan(g, t, P_o[i], P_k[i], 0.10, "REK_Bubungan")
        # Upper steep pyramid triangle converging to single clean point apex
        atap_bidang(g, t, [P_k[i], P_k[j], apex, apex], mats, bawah="REK_Putih", benih=benih + 10 + i)
        bubungan(g, t, P_k[i], apex, 0.11, "REK_Bubungan")

    # Compact terracotta/cream ridge crown finial at corner apex
    g.bubut([(0.24, 0.0), (0.18, 0.16), (0.10, 0.34), (0.03, 0.56), (0.0, 0.62)],
            "REK_Bubungan", 12, (cx, cy, z_knee + h_pyr - 0.14))


def jendela_gelap(t, w, h, nx=2, baris=(0.6,)):
    """Kaca gelap opak dengan kusen tipis; siang hari kaca Rektorat terbaca hampir hitam di semua foto drone."""
    g, x0, x1, d = Geo(), -w / 2, w / 2, 0.22
    g.bidang((x0, 0.0, -d), (x1, 0.0, -d), (x1, h, -d), (x0, h, -d), "REK_Kaca_Gelap")
    k = min(0.06, w * 0.09)
    bingkai(g, x0, 0.0, x1, h, k, -d, 0.08, "REK_Kusen_Hitam")
    for i in range(1, nx):
        xm = x0 + w * i / nx
        g.balok((xm - 0.025, k, -d), (xm + 0.025, h - k, -d + 0.06), "REK_Kusen_Hitam")
    for f in baris:
        g.balok((x0 + k, h * f - 0.022, -d), (x1 - k, h * f + 0.022, -d + 0.06), "REK_Kusen_Hitam")
    return g


def lis_tepi(g: Geo, titik, z, mat="REK_Biru_Lis", tinggi=0.26):
    """Lisplang tegak menerus di bawah tepi teritisan setinggi z."""
    for a, b in zip(titik[:-1], titik[1:]):
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.05:
            g.batang((a[0], a[1], z - tinggi / 2 - 0.02), (b[0], b[1], z - tinggi / 2 - 0.02), 0.12, tinggi, mat)


def rok_genteng(g: Geo, t, luar, dalam, z0, z1, mats, benih, sisi=(0, 1, 2, 3)):
    """Atap rok (tritisan keliling) dari persegi luar setinggi z0 ke persegi dalam setinggi z1."""
    P = lambda r, z: [(r[0], r[1], z), (r[2], r[1], z), (r[2], r[3], z), (r[0], r[3], z)]
    a, b = P(luar, z0), P(dalam, z1)
    for i in sisi:
        j = (i + 1) % 4
        atap_bidang(g, t, [a[i], a[j], b[j], b[i]], mats, bawah="REK_Putih", benih=benih + i)
        lis_tepi(g, [a[i][:2], a[j][:2]], z0)
    for i in range(4):
        if i in sisi and (i - 1) % 4 in sisi:
            bubungan(g, t, a[i], b[i], 0.16, "REK_Bubungan")


def soffit_miring(g: Geo, luar, dinding, z0, z1, buka=0.0):
    """Plafon miring dari teritisan turun ke dinding (terlihat putih di sudut menara). buka = setengah lebar kaca yang dilewati."""
    x0, y0, x1, y1 = luar
    a0, b0, a1, b1 = dinding
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zb = z0 - 0.02
    # (luar kiri, luar kanan, dinding kanan, dinding kiri) per sisi, muka menghadap ke bawah
    for s in (-1, 1):
        for y, b, arah in ((y0, b0, 1), (y1, b1, -1)):
            q = [(cx + s * buka, y, z0), (x1 if s > 0 else x0, y, z0), (a1 if s > 0 else a0, b, z1), (cx + s * buka, b, z1)]
            q = q if s * arah < 0 else q[::-1]
            g.bidang(*q, "REK_Putih")
            g.bidang(*q[::-1], "REK_Putih")
        for x, a in ((x0, a0), (x1, a1)):
            q = [(x, cy + s * buka, z0), (x, y1 if s > 0 else y0, z0), (a, b1 if s > 0 else b0, z1), (a, cy + s * buka, z1)]
            g.bidang(*q, "REK_Putih")
            g.bidang(*q[::-1], "REK_Putih")
    # Bagian di atas kaca: plafon datar
    for q in ((cx - buka, y0, cx + buka, b0), (x0, cy - buka, a0, cy + buka), (a1, cy - buka, x1, cy + buka), (cx - buka, b1, cx + buka, y1)):
        g.lempeng(persegi(*q), zb - 0.10, zb, "REK_Putih")
        # penutup tegak di ujung kaca
    for s in (-1, 1):
        for y, b in ((y0, b0), (y1, b1)):
            tri = [(cx + s * buka, y, z0), (cx + s * buka, b, z0), (cx + s * buka, b, z1)]
            g.tambah(tri, [(0, 1, 2)], "REK_Putih")
            g.tambah(tri, [(2, 1, 0)], "REK_Putih")
        for x, a in ((x0, a0), (x1, a1)):
            tri = [(x, cy + s * buka, z0), (a, cy + s * buka, z0), (a, cy + s * buka, z1)]
            g.tambah(tri, [(0, 1, 2)], "REK_Putih")
            g.tambah(tri, [(2, 1, 0)], "REK_Putih")


def sayap_teras(gw: Geo, gr: Geo, gn: Geo, t, jenis, mats, benih=70):
    """Sayap teras 18,64 x 5,8 m di muka menara, digambar menghadap -Y dengan dinding menara di y = 0.
    Dua baris jendela, dua tritisan genteng, dan balkon lantai 4."""
    W, P, OX, OP = 9.32, 5.80, 11.55, 7.95
    zd = 17.70
    xs = [(-8.70, -6.15), (-5.95, -3.40), (-2.65, -0.10), (0.10, 2.65), (3.40, 5.95), (6.15, 8.70)]
    m = Muka(gw, t, (-W, -P), (W, -P), 0.0)
    brs = ((13.38, 2.78), (9.74, 1.90))
    m.dinding([(a + W, b + W, z, z + h) for a, b in xs for z, h in brs], 8.6, zd, "REK_Putih", d=0.28)
    for z, h in brs:
        m.pasang(jendela_gelap(t, 2.55, h, nx=2, baris=(0.34,)), [((a + b) / 2 + W, z) for a, b in xs])
    for a, b in (((W, -P), (W, 0.0)), ((-W, 0.0), (-W, -P))):
        Muka(gw, t, a, b, 0.0).dinding([], 8.6, zd, "REK_Putih", d=0.0)
    # Balkon lantai 4
    gw.lempeng(persegi(-W, -P, W, 0.0), zd - 0.02, zd + 0.06, "REK_Dak_Beton")
    keliling = [((-W, -0.02), (-W, -P)), ((-W, -P), (W, -P)), ((W, -P), (W, -0.02))]
    if jenis == "depan":
        for a, b in keliling:
            gw.batang((*a, zd + 0.48), (*b, zd + 0.48), 0.24, 0.96, "REK_Putih")
            gw.batang((*a, zd + 1.00), (*b, zd + 1.00), 0.34, 0.09, "REK_Putih_Krem")
        gw.balok((-1.35, -P - 0.16, zd), (1.35, -P + 0.18, 20.25), "REK_Putih")
    else:
        for a, b in keliling:
            gw.batang((*a, zd + 0.20), (*b, zd + 0.20), 0.24, 0.40, "REK_Putih")
            gw.batang((*a, zd + 0.94), (*b, zd + 0.94), 0.28, 0.16, "REK_Putih")
            n = max(2, int(math.dist(a, b) / 0.62))
            for k in range(n + 1):
                px, py = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
                gn.kotak((px, py, zd + 0.62), (0.20, 0.20, 0.50), "REK_Putih")
    # Dua tritisan yang membungkus tiga sisi sayap
    for i, (ze, zt) in enumerate(((16.36, 17.62), (11.82, 13.14))):
        L = [(-OX, 0.0, ze), (-OX, -OP, ze), (OX, -OP, ze), (OX, 0.0, ze)]
        D = [(-W, 0.0, zt), (-W, -P, zt), (W, -P, zt), (W, 0.0, zt)]
        for k in range(3):
            atap_bidang(gr, t, [L[k], L[k + 1], D[k + 1], D[k]], mats, bawah="REK_Putih", benih=benih + i * 3 + k)
        for k in (1, 2):
            bubungan(gr, t, L[k], D[k], 0.13, "REK_Bubungan")
        lis_tepi(gr, [p[:2] for p in L], ze)
        for q in ((-OX + 0.08, -OP + 0.08, OX - 0.08, -P), (-OX + 0.08, -P, -W, 0.0), (W, -P, OX - 0.08, 0.0)):
            gr.lempeng(persegi(*q), ze - 0.17, ze - 0.08, "REK_Putih")


def tambah_ac_chiller(g: Geo, cx, cy, z0, sx=1.65, sy=0.92, sz=1.18, rot_deg=0.0):
    """Detailed outdoor AC chiller / VRV condenser unit on concrete equipment curb + louver face + top fan."""
    # Concrete curb
    g.kotak((cx, cy, z0 + 0.08), (sx + 0.16, sy + 0.16, 0.16), "REK_Putih_Krem", R=(0, 0, rot_deg))
    # Main cabinet body
    g.kotak((cx, cy, z0 + 0.16 + sz * 0.5), (sx, sy, sz), "REK_AC_Body", R=(0, 0, rot_deg))
    # Top galvanized cap overhang
    g.kotak((cx, cy, z0 + 0.16 + sz + 0.03), (sx + 0.06, sy + 0.06, 0.06), "REK_Galvanized", R=(0, 0, rot_deg))
    # Front/back recessed condenser louver panels
    rad = math.radians(rot_deg)
    nx, ny = -math.sin(rad), math.cos(rad)
    tx, ty = math.cos(rad), math.sin(rad)
    for side in (-1, 1):
        ox = cx + nx * side * (sy * 0.5 + 0.012)
        oy = cy + ny * side * (sy * 0.5 + 0.012)
        g.kotak((ox, oy, z0 + 0.16 + sz * 0.52), (sx * 0.84, 0.03, sz * 0.72), "REK_Louver_MEP", R=(0, 0, rot_deg))
    # Twin dark circular exhaust fan shrouds on top
    for off_t in (-sx * 0.24, sx * 0.24):
        fx = cx + tx * off_t
        fy = cy + ty * off_t
        g.silinder((fx, fy, z0 + 0.16 + sz + 0.05), (fx, fy, z0 + 0.16 + sz + 0.16), min(sx * 0.21, sy * 0.36), "REK_AC_Dark", 14)
        g.silinder((fx, fy, z0 + 0.16 + sz + 0.15), (fx, fy, z0 + 0.16 + sz + 0.18), min(sx * 0.23, sy * 0.38), "REK_Galvanized", 14)


def tambah_interior_ruang(g: Geo, x0, x1, y0, y1, z0, z1, blind_face=None, is_lobby=False):
    """Recessed warm-lit architectural room visible through translucent reflective windows."""
    # Floor & ceiling slabs
    g.lempeng(persegi(x0, y0, x1, y1), z0, z0 + 0.06, "REK_Interior_Lantai")
    g.lempeng(persegi(x0, y0, x1, y1), z1 - 0.06, z1, "REK_Interior_Plafon")
    # Warm-cream perimeter walls (inset 0.02 to avoid z-fighting)
    if blind_face != "-Y":
        g.lempeng(persegi(x0, y0, x1, y0 + 0.08), z0 + 0.06, z1 - 0.06, "REK_Interior_Dinding")
    if blind_face != "+Y":
        g.lempeng(persegi(x0, y1 - 0.08, x1, y1), z0 + 0.06, z1 - 0.06, "REK_Interior_Dinding")
    if blind_face != "-X":
        g.lempeng(persegi(x0, y0, x0 + 0.08, y1), z0 + 0.06, z1 - 0.06, "REK_Interior_Dinding")
    if blind_face != "+X":
        g.lempeng(persegi(x1 - 0.08, y0, x1, y1), z0 + 0.06, z1 - 0.06, "REK_Interior_Dinding")

    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    w, d = x1 - x0, y1 - y0
    # Warm 3000K recessed LED ceiling light strips
    if w >= d:
        n_strips = max(1, int(w / 4.2))
        for k in range(n_strips):
            lx = x0 + (k + 0.5) * w / n_strips
            g.kotak((lx, cy, z1 - 0.09), (min(2.4, w / n_strips * 0.55), min(0.55, d * 0.28), 0.04), "REK_LED_Interior")
    else:
        n_strips = max(1, int(d / 4.2))
        for k in range(n_strips):
            ly = y0 + (k + 0.5) * d / n_strips
            g.kotak((cx, ly, z1 - 0.09), (min(0.55, w * 0.28), min(2.4, d / n_strips * 0.55), 0.04), "REK_LED_Interior")

    if is_lobby:
        # Warm wood reception backdrop & counter visible straight through main French doors
        g.kotak((cx, y1 - 0.14, z0 + (z1 - z0) * 0.5), (min(9.0, w * 0.65), 0.12, (z1 - z0) * 0.78), "REK_Interior_Kayu")
        g.kotak((cx, cy + 0.3, z0 + 0.55), (min(4.8, w * 0.35), 0.78, 1.02), "REK_Interior_Kayu")
        g.kotak((cx, cy + 0.3, z0 + 1.08), (min(5.0, w * 0.37), 0.86, 0.06), "REK_Granit_Krem")
    else:
        # Vertical office blinds / slatted partitions slightly pulled back inside glass for authentic depth
        h_bl = (z1 - z0) * 0.62
        zb = z1 - 0.08 - h_bl * 0.5
        if blind_face in ("-Y", "+Y") and w > 1.2:
            yb = (y0 + 0.34) if blind_face == "-Y" else (y1 - 0.34)
            n_bl = max(3, int(w / 0.85))
            for k in range(n_bl):
                if k % 3 == 1:
                    continue  # Partial gaps showing warm-lit interior ceiling & back wall!
                bx = x0 + 0.35 + (k + 0.5) * (w - 0.70) / n_bl
                g.kotak((bx, yb, zb), (0.34, 0.03, h_bl), "REK_Interior_Tirai", R=(0, 0, 26))
        elif blind_face in ("-X", "+X") and d > 1.2:
            xb = (x0 + 0.34) if blind_face == "-X" else (x1 - 0.34)
            n_bl = max(3, int(d / 0.85))
            for k in range(n_bl):
                if k % 3 == 1:
                    continue
                by = y0 + 0.35 + (k + 0.5) * (d - 0.70) / n_bl
                g.kotak((xb, by, zb), (0.03, 0.34, h_bl), "REK_Interior_Tirai", R=(0, 0, 26))


def uv_plane_object(nama, induk, coll, p0, p1, p2, p3, img_path: Path, norm_path: Path = None, rough=0.34, metal=0.0, alpha_blend=False, shadow=True):
    """Create a clean UV-mapped quad object linked to parent & collection."""
    if not img_path.exists():
        return None
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv_layer].uv = uv
    bm.normal_update()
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
        mat.surface_render_method = "BLENDED"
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
    ob.visible_shadow = shadow
    coll.objects.link(ob)
    return ob


def buat_kain_bendera_3d(nama, induk, coll, origin, w_f, h_f, stripes_uv, phase=0.0, droop=0.72):
    """High-res animated 3D cloth flag (18x12 smooth) + canvas normal + 60-frame looping glTF Shape Keys."""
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
    coll.objects.link(ob)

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
    # Give ShapeKey animation explicit clean Action name matching Bendera_*Action convention!
    if me.shape_keys.animation_data and me.shape_keys.animation_data.action:
        me.shape_keys.animation_data.action.name = f"{nama}Action"
    return ob


def instance_glb_prop(glb_path: Path, induk, coll, placements, decimate_map=None):
    """Import high-detail GLB prop once, optionally bake DECIMATE on template meshes (e.g. Tajuk ratio=0.30),
    and instance across all (x, y, z, rot_deg, scale) placements!
    """
    if not glb_path.exists():
        print(f"[WARN] GLB prop not found: {glb_path}")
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

    templates = []
    for o in mesh_obs:
        me_use = o.data
        if decimate_map:
            for key, ratio in decimate_map.items():
                if key.lower() in o.name.lower() or key.lower() in o.data.name.lower():
                    v_before = len(o.data.vertices)
                    mod = o.modifiers.new("Decimate_V2", 'DECIMATE')
                    mod.ratio = ratio
                    bpy.context.view_layer.update()
                    deps = bpy.context.evaluated_depsgraph_get()
                    eval_obj = o.evaluated_get(deps)
                    me_use = bpy.data.meshes.new_from_object(eval_obj)
                    me_use.name = f"{o.data.name}_Dec{int(ratio * 100)}"
                    print(f"[REK] Decimated template '{o.name}': {v_before:,} -> {len(me_use.vertices):,} verts (ratio={ratio})")
                    break
        templates.append((me_use, o.matrix_world.copy()))

    kept_meshes = {me for (me, _) in templates}
    for o in imported:
        old_me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if old_me and old_me not in kept_meshes and old_me.users == 0:
            bpy.data.meshes.remove(old_me)

    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for m_i, (me, rel_m) in enumerate(templates):
            ob = bpy.data.objects.new(f"{glb_path.stem}_{idx:02d}_{m_i}", me)
            ob.matrix_world = root_m @ rel_m
            ob.parent = induk
            coll.objects.link(ob)


# ------------------------------------------------------------------ MAIN V2 MODULAR BUILDER

def buat_rektorat_unair_2026(t=DETAIL):
    """Build modular 11-part V2 Gedung Rektorat UNAIR Kampus C (muka utama = -Y)."""
    daftar_material_rektorat()

    # Clean Outliner Collection hierarchy
    root_coll = _new_coll("Rektorat_UNAIR_2026", bpy.context.scene.collection)
    c_tapak = _new_coll("REK_01_Tapak_Plaza", root_coll)
    c_struk = _new_coll("REK_02_Struktur_Atap", root_coll)
    c_fasad = _new_coll("REK_03_Fasad_Interior_MEP", root_coll)
    c_bend = _new_coll("REK_04_Bendera_Animasi", root_coll)
    c_veg = _new_coll("REK_05_Vegetasi_Perabot", root_coll)

    akar = akar_bangunan("Gedung_Rektorat_UNAIR_2026", lantai=4, tinggi_lantai=4.4)
    _link_obj(akar, root_coll)

    # Geo buckets for clean numbered modular parts
    g01 = Geo()  # 01_Tapak_Plaza_Jalan_Danau
    g02 = Geo()  # 02_Struktur_Utama_Beranda_Kolom
    g03 = Geo()  # 03_Atap_Joglo_Mustaka_4Sudut
    g04 = Geo()  # 04_Sayap_Belakang_Balairung
    g05 = Geo()  # 05_Fasad_Signage_Medali_UNAIR
    g06 = Geo()  # 06_Interior_Ruang_Lobi_Terlihat
    g07 = Geo()  # 07_MEP_Dak_AC_Ducting
    g08 = Geo()  # 08_Detail_Mikro_Balustrade_Lampu_NoShadow (visible_shadow=False)

    # Ukuran utama hasil kalibrasi (lihat docstring)
    z0 = 1.05                      # lantai serambi
    zT = 9.04                      # teras papan nama = lantai 2
    TX, TY0, TY1 = 15.5, 9.15, 40.35
    CY = 24.77                     # pusat menara
    EX, EY0, EY1 = 17.7, 6.95, 42.55
    SX, SY0, SY1 = 15.45, 9.20, 40.30
    PX, CP = 12.2, 3.76            # setengah lebar piramida dan mustaka

    # ================================================================== 01. TAPAK, PLAZA UPACARA, JALAN LENGKUNG & DANAU
    # Tapak V3: garis plaza dan jalan diukur dari satelit z=20 dan `2026_nov_plaza_high_topdown_drone.jpg`
    tapak(g01, t, persegi(-62.0, -74.0, 62.0, 92.0), 0.05, "REK_Rumput_Site", "REK_Rumput_Site", z0=0.0)

    # Danau, bibir beton, dan jalur pejalan di tepi air
    tapak(g01, t, persegi(-62.0, -74.0, 62.0, -65.9), 0.058, "REK_Air_Danau", "REK_Apron_Beton", z0=0.0)
    g01.lempeng(persegi(-62.0, -66.1, 62.0, -65.6), 0.02, 0.44, "REK_Putih_Krem")
    tapak(g01, t, persegi(-62.0, -65.7, 62.0, -63.0), 0.17, "REK_Granit_Krem", "REK_Marmer_Border", z0=0.04)
    g01.kotak((0.0, -64.3, 0.178), (6.4, 2.3, 0.012), "REK_Marmer_Border")
    g01.kotak((0.0, -64.3, 0.184), (5.4, 1.8, 0.012), "REK_Granit_Krem")

    # Jalan depan dua lajur dan zebra cross di sumbu plaza
    _road_ribbon(
        g01, [(-61.0, -59.0), (-30.0, -59.0), (0.0, -59.0), (30.0, -59.0), (61.0, -59.0)],
        half_w=3.7, z0=0.04, z1=0.09, mat="REK_Aspal", add_dashes=True, add_curbs=True, segs=8,
    )
    for zx in np.linspace(-2.4, 2.4, 6):
        g01.kotak((float(zx), -59.0, 0.098), (0.48, 5.4, 0.014), "REK_Marka_Putih")
    for sx_st in (-5.0, 5.0):
        g01.kotak((sx_st, -59.0, 0.098), (0.34, 7.0, 0.014), "REK_Marka_Putih")

    # Jalan luar barat dan timur (tidak simetris); trotoar hitam-putih dibuka di persimpangan
    barat = [(-44.2, -55.6), (-42.6, -47.0), (-42.2, -38.0), (-43.5, -29.0), (-46.5, -20.0), (-49.5, -8.0), (-51.0, 6.0),
             (-51.0, 30.0), (-50.0, 46.0), (-46.0, 60.0), (-41.0, 73.0), (-38.0, 91.0)]
    timur = [(51.5, -55.6), (51.8, -47.0), (52.6, -36.0), (51.0, -24.0), (49.0, -12.0), (48.5, 6.0),
             (48.3, 30.0), (47.5, 47.0), (44.5, 61.0), (40.0, 73.0), (36.5, 91.0)]
    for jalur, i0, i1 in ((barat, 2, 4), (timur, 2, 4)):
        _road_ribbon(g01, jalur[:i0 + 1], 3.6, 0.04, 0.09, "REK_Aspal", add_curbs=True, segs=5)
        _road_ribbon(g01, jalur[i0:i1 + 1], 3.6, 0.04, 0.09, "REK_Aspal", add_curbs=False, segs=5)
        _road_ribbon(g01, jalur[i1:], 3.6, 0.04, 0.09, "REK_Aspal", add_curbs=True, segs=5)
    # Aspal persimpangan yang menyatukan jalan luar, jalan dalam, dan jalan depan
    _poly_slab(g01, [(-28.6, -18.4), (-31.2, -21.8), (-37.6, -30.6), (-40.0, -38.0), (-46.0, -38.0), (-47.5, -27.0), (-46.0, -19.5), (-37.5, -20.0), (-35.6, -16.0)], 0.05, 0.095, "REK_Aspal")
    _poly_slab(g01, [(28.6, -18.4), (31.2, -21.8), (37.6, -30.0), (42.0, -31.0), (46.0, -34.0), (48.6, -39.0), (54.0, -36.0), (54.0, -22.0), (47.6, -19.0), (38.5, -20.0), (35.6, -16.0)], 0.05, 0.095, "REK_Aspal")
    for sx_j, xj in ((-1, 44.2), (1, 51.5)):
        g01.kotak((sx_j * xj, -55.4, 0.072), (7.9, 1.6, 0.056), "REK_Aspal")

    # Jalan dalam selebar 9 m di kiri dan kanan gedung sampai Balairung
    for sx_s in (-1, 1):
        _poly_slab(g01, [(sx_s * x, y) for x, y in ((24.0, -15.0), (28.6, -18.4), (35.6, -16.0), (35.6, 54.0), (24.0, 54.0))], 0.05, 0.095, "REK_Aspal")
        _poly_slab(g01, [(sx_s * x, y) for x, y in ((21.8, 54.0), (35.6, 54.0), (36.6, 61.0), (43.0, 63.0), (40.0, 71.0), (33.0, 73.0), (30.0, 88.0), (21.8, 88.0))], 0.05, 0.095, "REK_Aspal")
        for py_st in np.linspace(56.0, 81.0, 10):
            g01.kotak((sx_s * 25.6, float(py_st), 0.100), (4.6, 0.12, 0.012), "REK_Marka_Putih")
        # Carport putih di seberang jalan dalam
        y0c, y1c = (4.5, 28.0) if sx_s < 0 else (4.5, 34.0)
        atap = [(sx_s * 35.9, y0c, 2.55), (sx_s * 41.0, y0c, 3.05), (sx_s * 41.0, y1c, 3.05), (sx_s * 35.9, y1c, 2.55)]
        tapak(g01, t, persegi(min(sx_s * 35.6, sx_s * 41.2), y0c - 0.6, max(sx_s * 35.6, sx_s * 41.2), y1c + 0.6), 0.12, "REK_Apron_Beton", "REK_Curb_Putih", z0=0.05)
        for q in (atap, atap[::-1]):
            g01.bidang(*q, "REK_Putih")
        for py_c in np.linspace(y0c + 0.4, y1c - 0.4, 7):
            g01.silinder((sx_s * 40.4, float(py_c), 0.12), (sx_s * 40.4, float(py_c), 2.98), 0.07, "REK_Galvanized", 8)
            g01.batang((sx_s * 36.0, float(py_c), 2.50), (sx_s * 40.9, float(py_c), 2.98), 0.08, 0.10, "REK_Galvanized")

    # Alas plaza: sisi kanan lebih lebar 9 m dan bersudut bulat
    plaza_poly = [
        (-30.6, -21.6), (30.6, -21.6), (36.8, -30.3), (41.2, -31.1), (44.9, -34.0), (46.5, -39.0),
        (47.0, -49.0), (46.2, -53.2), (43.4, -55.0), (-37.8, -55.0), (-36.4, -44.0), (-36.4, -39.0), (-36.8, -30.3),
    ]
    _poly_slab(g01, plaza_poly, 0.05, 0.145, "REK_Granit_Krem")
    for i in range(len(plaza_poly)):
        p_a = np.array(plaza_poly[i], float)
        p_b = np.array(plaza_poly[(i + 1) % len(plaza_poly)], float)
        if i == 0:
            continue
        seg_l = float(np.linalg.norm(p_b - p_a))
        n_cb = max(2, int(seg_l / 1.4))
        u_vec = (p_b - p_a) / max(seg_l, 1e-5)
        n_out = np.array([-u_vec[1], u_vec[0]], float)
        for k in range(n_cb):
            q0 = p_a + u_vec * (seg_l * k / n_cb)
            q1 = p_a + u_vec * (seg_l * (k + 1) / n_cb)
            cmat = "REK_Curb_Putih" if ((i + k) % 2 == 0) else "REK_Curb_Hitam"
            _poly_slab(g01, [q0, q1, q1 + n_out * 0.24, q0 + n_out * 0.24], 0.05, 0.21, cmat)

    # Pelataran atas berpola wajik di antara dua lajur granit polos, saringan air di kedua tepi
    for sx_s in (-1, 1):
        _poly_slab(g01, [(sx_s * x, y) for x, y in ((4.6, -22.5), (26.5, -22.5), (30.5, -29.0), (4.6, -29.0))], 0.13, 0.156, "REK_Paving_Wajik")
        for gx_gr in np.linspace(8.0, 30.0, 6):
            for gy_gr in (-22.0, -29.7):
                g01.kotak((float(sx_s * gx_gr), gy_gr, 0.152), (0.65, 0.40, 0.02), "REK_Grate_Gelap")

    # Dua kolam rumput; sisi timur menyambung menjadi jalur rumput yang membungkus sudut plaza
    _poly_slab(g01, [(-36.6, -30.5), (-2.9, -30.5), (-2.9, -40.0), (-36.2, -40.0)], 0.13, 0.172, "REK_Rumput_Emerald")
    _poly_slab(g01, [(2.9, -30.5), (36.8, -30.5), (37.6, -36.0), (37.6, -40.0), (2.9, -40.0)], 0.13, 0.172, "REK_Rumput_Emerald")
    tepi_r = [(36.8, -30.5), (41.0, -31.3), (44.6, -34.2), (46.2, -39.1), (46.7, -49.0), (45.9, -53.0), (43.2, -54.7), (38.6, -54.7)]
    tepi_d = [(37.6, -36.0), (40.4, -35.6), (43.2, -36.0), (44.4, -39.4), (44.9, -48.8), (44.4, -51.8), (42.8, -53.1), (38.6, -53.1)]
    for a, b, c, d in zip(tepi_r[:-1], tepi_r[1:], tepi_d[1:], tepi_d[:-1]):
        _poly_slab(g01, [a, b, c, d], 0.13, 0.172, "REK_Rumput_Emerald")
    for sx_s in (-1, 1):
        g01.kotak((sx_s * 19.6, -35.2, 0.178), (33.0, 0.34, 0.014), "REK_Marmer_Border")
    for cx_tr in (-17.7, 17.7):
        g01.silinder((cx_tr, -37.5, 0.14), (cx_tr, -37.5, 0.42), 1.75, "REK_Putih_Krem", 28)
        g01.silinder((cx_tr, -37.5, 0.16), (cx_tr, -37.5, 0.44), 1.50, "REK_Rumput_Emerald", 28)

    # Pelataran bawah: wajik, bidang medali polos, wajik
    for x0w, x1w in ((3.4, 15.0), (25.2, 37.4), (-15.0, -3.4), (-35.8, -25.2)):
        g01.lempeng(persegi(x0w, -54.0, x1w, -41.0), 0.13, 0.156, "REK_Paving_Wajik")
    for sx_s in (-1, 1):
        g01.kotak((sx_s * 20.1, -47.4, 0.160), (4.6, 4.6, 0.016), "REK_Marmer_Border")
        g01.kotak((sx_s * 20.1, -47.4, 0.164), (4.0, 4.0, 0.018), "REK_Granit_Krem")

    # Jalur tengah 5,8 m dengan lis abu-abu
    tapak(g01, t, persegi(-2.9, -55.0, 2.9, -21.6), 0.164, "REK_Marmer_Border", "BG_Beton", z0=0.13)
    tapak(g01, t, persegi(-2.0, -54.2, 2.0, -22.4), 0.170, "REK_Granit_Krem", "BG_Beton", z0=0.14)
    for gy_bar in (-26.0, -40.2, -48.6):
        g01.kotak((0.0, gy_bar, 0.171), (5.6, 0.60, 0.014), "REK_Marmer_Border")

    # Rumput di kaki tangga dan dua bak tanaman marmer tempat tiang bendera
    tapak(g01, t, persegi(-5.4, -21.5, 5.4, -16.7), 0.172, "REK_Rumput_Emerald", "REK_Marmer_Border", z0=0.05)
    for sx_s in (-1, 1):
        a, b = sorted((sx_s * 5.5, sx_s * 27.6))
        tapak(g01, t, persegi(a, -21.5, b, -16.9), 0.56, "REK_Rumput_Emerald", "REK_Marmer_Grigio", z0=0.05)
        g01.lempeng(persegi(a - 0.06, -21.6, b + 0.06, -21.25), 0.55, 0.62, "REK_Granit_Krem")

    # Lantai serambi, tangga tujuh anak, dan lantai dasar badan gedung
    tapak(g01, t, persegi(-10.6, -14.3, 10.6, -4.0), z0, "REK_Granit_Krem", "REK_Marmer_Grigio", z0=0.14)
    for sx_s in (-1, 1):
        tapak(g01, t, persegi(min(sx_s * 10.6, sx_s * 22.2), -12.1, max(sx_s * 10.6, sx_s * 22.2), -0.8), z0, "REK_Granit_Krem", "REK_Marmer_Grigio", z0=0.14)
        # Ram landai di sisi luar serambi
        ram = [(sx_s * 22.2, -11.4, z0), (sx_s * 28.6, -11.4, 0.15), (sx_s * 28.6, -8.8, 0.15), (sx_s * 22.2, -8.8, z0)]
        for q in (ram, ram[::-1]):
            g01.bidang(*q, "REK_Granit_Krem")
        for yr in (-11.5, -8.7):
            g01.batang((sx_s * 22.2, yr, z0 + 0.20), (sx_s * 28.6, yr, 0.38), 0.22, 0.75, "REK_Putih")
    tapak(g01, t, persegi(-26.0, -0.9, 26.0, 52.9), 0.35, "REK_Apron_Beton", "REK_Curb_Putih", z0=0.12)
    tapak(g01, t, persegi(-22.6, 52.7, 22.6, 84.9), 0.35, "REK_Apron_Beton", "REK_Curb_Putih", z0=0.12)
    tangga(g01, (0.0, -16.40, 0.14), (0, 1), 20.4, 7, "REK_Granit_Krem", tanjak=0.13, injak=0.30)

    p01 = _make_part("01_Tapak_Plaza_Jalan_Danau", g01, akar, c_tapak)

    # UV Decals parented cleanly inside 01_Tapak_Plaza_Jalan_Danau:
    # 2 axial 8-pointed compass stars + 2 LARGE circular patterned stone medallions in lower forecourts!
    kompas_d, kompas_n = TEX_DIR / "kompas_inlay_d.png", TEX_DIR / "kompas_inlay_n.png"
    medali_d, medali_n = TEX_DIR / "medali_plaza_d.png", TEX_DIR / "medali_plaza_n.png"
    for kx, ky, kr in [(0.0, -37.5, 1.10), (0.0, -51.4, 1.10), (0.0, -64.3, 0.80)]:
        uv_plane_object(
            f"01b_Kompas_Inlay_{int(ky)}", p01, c_tapak,
            (kx - kr, ky - kr, 0.194 if ky < -60 else 0.180),
            (kx + kr, ky - kr, 0.194 if ky < -60 else 0.180),
            (kx + kr, ky + kr, 0.194 if ky < -60 else 0.180),
            (kx - kr, ky + kr, 0.194 if ky < -60 else 0.180),
            kompas_d, kompas_n, rough=0.36, shadow=False,
        )
    for mx, my, mr in [(-20.1, -47.4, 1.90), (20.1, -47.4, 1.90)]:
        uv_plane_object(
            f"01c_Medali_Batu_Plaza_{'Barat' if mx < 0 else 'Timur'}", p01, c_tapak,
            (mx - mr, my - mr, 0.180), (mx + mr, my - mr, 0.180),
            (mx + mr, my + mr, 0.180), (mx - mr, my + mr, 0.180),
            medali_d, medali_n, rough=0.38, shadow=False,
        )

    # ================================================================== 02-04. MASSA BANGUNAN (V3, ukuran dari kalibrasi kamera + satelit)
    mats_tile = ("REK_Genteng_Maroon", "REK_Genteng_Maroon_B", "REK_Genteng_Maroon_C")

    # ---- 02a. Serambi tengah: pintu utama, empat jendela, kanopi datar, papan nama, teras lantai 2
    ZK0, ZK1, ZF0 = 6.16, 7.15, 7.77      # soffit kanopi, atas kanopi, bawah papan nama
    m1 = Muka(g02, t, (-9.9, -10.0), (9.9, -10.0), z0)
    H1 = ZF0 - z0
    m1.dinding([(7.0, 12.8, 0.0, 4.10)] + [(9.9 + x - 0.8, 9.9 + x + 0.8, 0.30, 3.90) for x in (-7.05, -4.25, 4.25, 7.05)],
               0.0, H1, "REK_Putih", d=0.28)
    m1.pasang(pintu_utama_rektorat_v2(t, 3.1, 4.05), [(9.9, 0.0)])
    m1.balok(7.0, 7.08, 0.0, 4.10, -0.28, 0.02, "REK_Putih")
    m1.balok(12.72, 12.8, 0.0, 4.10, -0.28, 0.02, "REK_Putih")
    m1.pasang(jendela_french(t, 0.85, 4.05, nx=2, ny=6, transom_row=4), [(7.51, 0.03), (12.29, 0.03)])
    m1.pasang(jendela_french(t, 1.6, 3.60, nx=3, ny=6, transom_row=4), [(9.9 + x, 0.30) for x in (-7.05, -4.25, 4.25, 7.05)])
    for pu in (1.25, 4.25, 15.55, 18.55):
        m1.balok(pu - 0.30, pu + 0.30, 0.0, 0.70, 0.0, 0.26, "REK_Putih_Krem")
        m1.balok(pu - 0.22, pu + 0.22, 0.70, ZK0 - z0, 0.0, 0.18, "REK_Putih")
    for sx in (-1, 1):
        a, b = ((9.9, -10.0), (9.9, -8.0)) if sx == 1 else ((-9.9, -8.0), (-9.9, -10.0))
        Muka(g02, t, a, b, z0).dinding([], 0.0, H1, "REK_Putih", d=0.0)
        kolom_klasik(g02, sx * 8.9, -13.85, z0, ZK0, r_bot=0.38, r_top=0.33)
    # Kanopi beton datar di depan papan nama
    g02.lempeng(persegi(-10.2, -14.4, 10.2, -9.9), ZK0, ZK1 - 0.10, "REK_Putih")
    g02.lempeng(persegi(-10.32, -14.52, 10.32, -9.9), ZK1 - 0.14, ZK1, "REK_Dak_Beton", mat_sisi="REK_Putih_Krem")
    g02.lempeng(persegi(-9.5, -9.95, 9.5, -8.0), ZK1 - 0.05, ZF0 + 0.05, "REK_Putih_Krem")
    for hz_y in (-13.6, -10.7):
        g08.kotak((0.0, hz_y, ZK0 - 0.02), (15.0, 0.08, 0.04), "REK_LED_Warm")
    for dlx in np.linspace(-7.5, 7.5, 6):
        g08.silinder((float(dlx), -12.2, ZK0 - 0.03), (float(dlx), -12.2, ZK0), 0.12, "REK_LED_Warm", 12)
    # Teras lantai 2 + dinding papan nama
    g02.lempeng(persegi(-9.9, -10.4, 9.9, 3.6), ZF0, zT, "REK_Granit_Krem", mat_sisi="REK_Putih")
    g02.lempeng(persegi(-10.0, -10.5, 10.0, -9.9), zT - 0.02, zT + 0.10, "REK_Putih_Krem")
    for x0b, x1b in ((-9.7, -1.25), (1.25, 9.7)):
        baluster_klasik(g08, x0b, -10.2, x1b, -10.2, zT + 0.08, h=0.82, jarak=0.21, pier_step=8.5)
    g02.balok((-1.12, -10.42, zT), (1.12, -10.05, zT + 0.98), "REK_Putih")
    for sx in (-9.72, 9.72):
        baluster_klasik(g08, sx, -10.2, sx, 3.3, zT + 0.02, h=0.86, jarak=0.24, pier_step=4.5)
    for lx in (-3.0, 3.0):
        lampu_victorian_4bola(g08, lx, -5.6, zT)
    for px_pot in (-6.6, 6.6):
        g08.bubut([(0.24, 0.0), (0.34, 0.45), (0.38, 0.50), (0.32, 0.50)], "REK_Pot_Putih", 14, (px_pot, -8.6, zT))

    # ---- 02b. Serambi samping: kolom, jendela Prancis, dak datar berbaluster
    zS = 7.05
    for sx in (-1, 1):
        xa, xb = sorted((sx * 9.9, sx * 21.75))
        g02.lempeng(persegi(xa, -11.95, xb, 9.2), zS - 0.72, zS, "REK_Dak_Beton", mat_sisi="REK_Putih")
        g02.lempeng(persegi(xa - 0.12, -12.07, xb + 0.12, -11.6), zS - 0.16, zS + 0.05, "REK_Putih_Krem")
        ms = Muka(g02, t, (xa, -8.0), (xb - 0.35 if sx == 1 else xb, -8.0), z0)
        us = [2.2, 5.9, 9.4]
        ms.dinding([(u - 1.1, u + 1.1, 0.30, 4.10) for u in us], 0.0, zS - 0.7 - z0, "REK_Putih", d=0.24)
        ms.pasang(jendela_french(t, 2.2, 3.80, nx=4, ny=7, transom_row=4), [(u, 0.30) for u in us])
        xo = sx * 21.4
        a, b = ((xo, -8.0), (xo, -0.9)) if sx == 1 else ((xo, -0.9), (xo, -8.0))
        mo = Muka(g02, t, a, b, z0)
        mo.dinding([(2.4, 4.7, 0.30, 4.10)], 0.0, zS - 0.7 - z0, "REK_Putih", d=0.24)
        mo.pasang(jendela_french(t, 2.3, 3.80, nx=4, ny=7, transom_row=4), [(3.55, 0.30)])
        kx = [sx * v for v in (11.0, 14.4, 17.8, 21.2)]
        for x in kx:
            kolom_klasik(g02, x, -11.45, z0, zS - 0.72, r_bot=0.30, r_top=0.26)
        for x0b, x1b in zip(kx[:-1], kx[1:]):
            baluster_klasik(g08, x0b + sx * 0.45, -11.45, x1b - sx * 0.45, -11.45, z0, h=0.84, jarak=0.22, pier_step=6.0)
        baluster_klasik(g08, sx * 10.2, -11.75, sx * 21.5, -11.75, zS + 0.04, h=0.86, jarak=0.22, pier_step=3.8)
        baluster_klasik(g08, sx * 21.55, -11.6, sx * 21.55, -2.2, zS, h=0.86, jarak=0.24, pier_step=4.6)
        for ay in (4.6, 6.2, 7.8):
            tambah_ac_chiller(g07, sx * 12.4, ay, zS, sx=1.25, sy=0.62, sz=0.95, rot_deg=90.0)

    # ---- 02c. Badan samping lantai 1: kaca tinggi di antara pilaster putih, dak lantai 2
    zD = 9.30
    g02.lempeng(persegi(-23.4, 9.2, 23.4, 40.2), zD - 0.25, zD, "REK_Dak_Beton", mat_sisi="REK_Putih")
    for sx in (-1, 1):
        a, b = ((24.6, 10.4), (24.6, 38.2)) if sx == 1 else ((-24.6, 38.2), (-24.6, 10.4))
        ml = Muka(g02, t, a, b, 0.0)
        us = rata(6, ml.L, 0.4)
        ml.dinding([(u - 1.65, u + 1.65, 0.75, 7.20) for u in us], 0.3, 8.6, "REK_Putih", d=0.34)
        ml.pasang(jendela_gelap(t, 3.3, 6.45, nx=2, baris=(0.36, 0.72)), [(u, 0.75) for u in us])
        for u in np.linspace(0.4, ml.L - 0.4, 7):
            ml.balok(u - 0.42, u + 0.42, 0.3, 8.1, 0.0, 0.42, "REK_Putih")
        g02.lempeng(persegi(min(sx * 23.2, sx * 24.6), 9.6, max(sx * 23.2, sx * 24.6), 38.6), 8.3, 8.6, "REK_Putih")

    # ---- 02d. Menara 31 x 31 m: tiga lantai di atas teras
    d_mn = persegi(-TX, TY0, TX, TY1)
    mt = muka_semua(g02, t, d_mn, 0.0)
    zk0, zk1 = 17.75, 23.10
    kecil = [(19.60, 1.18), (14.70, 1.18), (10.30, 1.15)]
    j_kembar = Geo()
    for ox in (-0.34, 0.34):
        j_kembar.gabung(jendela_gelap(t, 0.58, 1.18, nx=1, baris=(0.5,)), geser=(ox, 0, 0))
    for i, m in enumerate(mt):
        tengah = m.L / 2
        us = [tengah - 12.2, tengah + 12.2]
        lub = [(u + o - 0.29, u + o + 0.29, zb, zb + 1.18) for u in us for o in (-0.34, 0.34) for zb, _ in kecil]
        if i == 0:
            lub.append((tengah - 8.72, tengah + 8.72, zk0, zk1))
        elif i in (1, 3):
            lub.append((tengah - 7.7, tengah + 7.7, zk0, zk1))
        m.dinding(lub, 8.6, 23.6, "REK_Putih", d=0.30)
        m.pasang(j_kembar, [(u, zb) for u in us for zb, _ in kecil])
        for zl in (13.45, 17.75):
            for u0l, u1l in ((0.0, tengah - 9.6), (tengah + 9.6, m.L)):
                m.balok(u0l, u1l, zl - 0.05, zl + 0.05, 0.0, 0.05, "REK_Putih_Krem")
        if i in (1, 3):
            # Kaca gelap tinggi menghadap balkon samping, dibagi lima oleh tiang putih
            m.pasang(jendela_gelap(t, 15.4, zk1 - zk0, nx=10, baris=(0.45,)), [(tengah, zk0)])
            for u in np.linspace(tengah - 7.7, tengah + 7.7, 6):
                m.balok(u - 0.11, u + 0.11, zk0, zk1, -0.20, 0.04, "REK_Putih")
            u_p = tengah + (8.9 if i == 1 else -8.9)
            m.balok(u_p - 0.5, u_p + 0.5, zk0, zk0 + 2.3, 0.0, 0.05, "REK_Kusen_Hitam")
    # Kaca catur depan: enam panel, 3 x 6 petak, pola wajik biru-putih seperti foto Agustus 2025
    POLA = [("---", "---", "W-W", "-W-", "---", "---"),
            ("-W-", "WBW", "BBB", "WBW", "-W-", "---"),
            ("--W", "-WB", "WBB", "-WB", "--W", "---")]
    POLA += [tuple(r[::-1] for r in p) for p in POLA[::-1]]
    m_ct = Muka(g05, t, (-8.72, TY0), (8.72, TY0), 0.0)
    lp, tb = m_ct.L / 6.0, (zk1 - zk0) / 6.0
    for ip, pola in enumerate(POLA):
        for ib, brs in enumerate(pola):
            for ik, kode in enumerate(brs):
                u0 = ip * lp + 0.12 + ik * (lp - 0.24) / 3.0
                v1 = zk1 - ib * tb
                mat = {"W": "REK_Kaca_Catur_Putih", "B": "REK_Biru_Catur"}.get(kode, "REK_Kaca_Gelap")
                m_ct.balok(u0 + 0.02, u0 + (lp - 0.24) / 3.0 - 0.02, v1 - tb + 0.02, v1 - 0.02, -0.24, -0.18, mat)
    for ip in range(7):
        m_ct.balok(ip * lp - 0.12, ip * lp + 0.12, zk0, zk1, -0.26, -0.02, "REK_Putih")
    for ib in range(7):
        m_ct.balok(0.0, m_ct.L, zk0 + ib * tb - 0.025, zk0 + ib * tb + 0.025, -0.25, -0.13, "REK_Kusen_Hitam")
    g02.lempeng(persegi(-TX + 0.4, TY0 + 1.6, TX - 0.4, TY1 - 0.4), zk0 - 0.3, zk0 - 0.1, "REK_Interior_Lantai")
    g02.lempeng(persegi(-TX + 0.1, TY0 + 0.1, TX - 0.1, TY1 - 0.1), 23.62, 25.06, "REK_Dak_Beton", mat_sisi="REK_Putih")

    # ---- 02e. Tiga sayap teras identik (depan, barat, timur) dengan dua tritisan genteng
    for sudut, geser, jenis in ((0.0, (0.0, TY0, 0.0), "depan"), (-90.0, (-TX, CY, 0.0), "samping"), (90.0, (TX, CY, 0.0), "samping")):
        gw, gr, gn = Geo(), Geo(), Geo()
        sayap_teras(gw, gr, gn, t, jenis, mats_tile, benih=70 + int(abs(sudut)) + (5 if sudut > 0 else 0))
        R = kit.putar(0, 0, sudut)
        g02.gabung(gw, R, geser)
        g03.gabung(gr, R, geser)
        g08.gabung(gn, R, geser)

    # ---- 02f. Sayap belakang menara + menara lift
    m_ek = muka_semua(g02, t, persegi(-9.6, TY1, 9.6, 47.3), 0.0)
    for m, us in ((m_ek[1], (2.2, 4.8)), (m_ek[3], (2.2, 4.8)), (m_ek[2], (1.7, 17.5))):
        lub = [(u - 0.75, u + 0.75, zb, zb + 1.9) for u in us for zb in (10.4, 14.8, 19.4)]
        m.dinding(lub, 8.9, 23.6, "REK_Putih", d=0.26)
        m.pasang(jendela_gelap(t, 1.5, 1.9, nx=2, baris=(0.6,)), [(u, zb) for u in us for zb in (10.4, 14.8, 19.4)])
    g02.lempeng(persegi(-9.5, TY1 - 0.5, 9.5, 47.2), 23.5, 25.0, "REK_Putih")
    dak(g02, persegi(-6.1, 47.2, 6.1, 50.6), 0.3, 25.6, "REK_Putih", "REK_Dak_Beton")
    parapet(g02, persegi(-6.1, 47.2, 6.1, 50.6), 25.6, 0.5, "REK_Putih", tebal=0.22, mat_topi="REK_Putih_Krem")
    g07.kotak((-1.0, 48.9, 25.78), (6.4, 2.4, 0.30), "REK_Louver_MEP")
    dak(g02, persegi(-4.0, 50.6, 4.0, 52.8), 0.3, 13.8, "REK_Putih", "REK_Dak_Beton")
    for cx in (-2.4, 0.0, 2.4):
        tambah_ac_chiller(g07, cx, 51.7, 13.8, sx=1.7, sy=1.0, sz=1.25)
    dak(g02, persegi(-13.6, 40.0, 13.6, 50.2), 0.3, 9.2, "REK_Putih", "REK_Dak_Beton")
    for cx in (-12.0, 12.0):
        for cy in (42.2, 44.4, 46.6):
            tambah_ac_chiller(g07, cx, cy, 9.2, sx=1.5, sy=0.8, sz=1.05, rot_deg=90.0)

    # ---- 02g. Badan empat paviliun sudut
    PAV = [(-19.6, 4.8, 5.7), (19.6, 4.8, 5.7), (-19.2, 43.9, 5.85), (19.2, 43.9, 5.85)]
    for ip, (cx, cy, s) in enumerate(PAV):
        mp_ = muka_semua(g02, t, persegi(cx - s, cy - s, cx + s, cy + s), 0.0)
        luar = 1 if cx > 0 else 3
        for i, m in enumerate(mp_):
            us = [m.L * f for f in (0.2, 0.5, 0.8)]
            if ip < 2 and i == luar:
                m.dinding([(u - 1.15, u + 1.15, 1.1, 5.3) for u in us], 0.3, 7.5, "REK_Putih", d=0.24)
                m.pasang(jendela_french(t, 2.3, 4.2, nx=4, ny=7, transom_row=4), [(u, 1.1) for u in us])
            elif ip >= 2 and i in (luar, 2):
                m.dinding([(u - 1.1, u + 1.1, zb, zb + 1.75) for u in us for zb in (1.3, 5.35)], 0.3, 7.5, "REK_Putih", d=0.24)
                m.pasang(jendela_gelap(t, 2.2, 1.75, nx=2, baris=(0.62,)), [(u, zb) for u in us for zb in (1.3, 5.35)])
            else:
                m.dinding([], 0.3, 7.5, "REK_Putih", d=0.0)
    _make_part("02_Struktur_Utama_Beranda_Kolom", g02, akar, c_struk)

    # ================================================================== 03. ATAP: TRITISAN UTAMA, DAK MEP, PIRAMIDA, MUSTAKA, PAVILIUN
    # (a) Tritisan utama 35,4 x 35,6 m; sisi belakang terputus oleh sayap belakang
    zE, zR = 23.60, 25.12
    Lo = (-EX, EY0, EX, EY1)
    Li = (-SX, SY0, SX, SY1)
    rok_genteng(g03, t, Lo, Li, zE, zR, mats_tile, 80, sisi=(0, 1, 3))
    for x0r, x1r, x0i, x1i, bn in ((11.6, EX, 9.3, SX, 86), (-EX, -11.6, -SX, -9.3, 87)):
        atap_bidang(g03, t, [(x1r, EY1, zE), (x0r, EY1, zE), (x0i, SY1, zR), (x1i, SY1, zR)], mats_tile, bawah="REK_Putih", benih=bn)
        lis_tepi(g03, [(x0r, EY1), (x1r, EY1)], zE)
    for sx in (-1, 1):
        bubungan(g03, t, (sx * EX, EY1, zE), (sx * SX, SY1, zR), 0.16, "REK_Bubungan")
    soffit_miring(g03, Lo, (-TX, TY0, TX, TY1), zE - 0.26, 21.35, buka=9.0)

    # (b) Dak MEP terbuka di bawah piramida + inti ruang mesin + kisi putih
    g03.lempeng(persegi(-SX + 0.05, SY0 + 0.05, SX - 0.05, SY1 - 0.05), zR - 0.12, zR - 0.02, "REK_Dak_Beton", mat_sisi="REK_Putih")
    mi = muka_semua(g03, t, persegi(-10.4, CY - 10.4, 10.4, CY + 10.4), zR - 0.05)
    for m in mi:
        us = rata(5, m.L, 0.8)
        m.dinding([(u - 1.5, u + 1.5, 0.7, 2.2) for u in us], 0.0, 2.95, "REK_Putih", d=0.18)
        m.pasang(Geo().balok((-1.5, 0.0, -0.16), (1.5, 1.5, -0.10), "REK_Louver_MEP"), [(u, 0.7) for u in us])
    for x0k, x1k in ((-10.9, -3.1), (-2.8, 2.8), (3.1, 10.9)):
        for iz in range(9):
            g08.balok((x0k, SY0 + 0.55, zR + 0.12 + iz * 0.17), (x1k, SY0 + 0.60, zR + 0.21 + iz * 0.17), "REK_Putih")
        for xp in np.linspace(x0k, x1k, 5):
            g08.balok((xp - 0.04, SY0 + 0.60, zR - 0.02), (xp + 0.04, SY0 + 0.68, zR + 1.68), "REK_Putih")
    for sx in (-1, 1):
        for iy, ay in enumerate(np.linspace(13.6, 36.2, 9)):
            tambah_ac_chiller(g07, sx * (13.7 + 0.25 * (iy % 2)), float(ay), zR - 0.02, sx=1.5, sy=0.85, sz=1.0 + 0.2 * (iy % 3 == 0), rot_deg=90.0)
        g07.kotak((sx * 11.9, CY, zR + 0.22), (0.5, 21.0, 0.40), "REK_Galvanized")

    # (c) Piramida utama 47 derajat, balok jurai menerus ke sudut tritisan, mustaka putih melengkung
    zP, zC = 27.76, 36.96
    Pb = [(-PX, CY - PX, zP), (PX, CY - PX, zP), (PX, CY + PX, zP), (-PX, CY + PX, zP)]
    Pc = [(-CP, CY - CP, zC), (CP, CY - CP, zC), (CP, CY + CP, zC), (-CP, CY + CP, zC)]
    Ps = [(-SX, SY0, zR), (SX, SY0, zR), (SX, SY1, zR), (-SX, SY1, zR)]
    for i in range(4):
        j = (i + 1) % 4
        atap_bidang(g03, t, [Pb[i], Pb[j], Pc[j], Pc[i]], mats_tile, bawah="REK_Putih", benih=88 + i)
        bubungan(g03, t, Pb[i], Pc[i], 0.24, "REK_Bubungan")
        a, b = np.array(Pb[i]), np.array(Ps[i])
        g03.batang(a + (a - b) * 0.10 - [0, 0, 0.18], b + [0, 0, 0.02], 0.62, 0.46, "REK_Bubungan")
    lis_tepi(g03, [p[:2] for p in Pb] + [Pb[0][:2]], zP)
    gel = [(CP + 0.10, zC - 0.06), (2.35, 38.15), (1.22, 39.20), (0.55, 40.10), (0.24, 41.00), (0.07, 41.90)]
    for (r0, h0), (r1, h1) in zip(gel[:-1], gel[1:]):
        q0 = [(-r0, CY - r0, h0), (r0, CY - r0, h0), (r0, CY + r0, h0), (-r0, CY + r0, h0)]
        q1 = [(-r1, CY - r1, h1), (r1, CY - r1, h1), (r1, CY + r1, h1), (-r1, CY + r1, h1)]
        for i in range(4):
            j = (i + 1) % 4
            g03.bidang(q0[i], q0[j], q1[j], q1[i], "REK_Kemuncak")
    g08.silinder((0.0, CY, 41.80), (0.0, CY, 43.10), 0.045, "REK_Kemuncak", 10, 0.012)
    for rx_p in (-15.0, 15.0):
        g08.silinder((rx_p, SY1 - 1.2, zR), (rx_p, SY1 - 1.2, zR + 6.2), 0.045, "BG_Logam", 8, 0.015)

    # (d) Atap sayap belakang: limas yang menembus muka belakang piramida
    zB, zN = 25.30, 33.60
    kx, ky = 6.47, CY + PX            # titik temu dengan teritisan piramida
    yr0, yr1 = 31.63, 36.70
    for sx in (-1, 1):
        bw = [(sx * 9.2, ky, zB), (sx * 9.2, 45.9, zB), (sx * kx, 45.9 - 9.2 + kx, zP), (sx * kx, ky, zP)]
        at = [(sx * kx, ky, zP), (sx * kx, 45.9 - 9.2 + kx, zP), (0.0, yr1, zN), (0.0, yr0, zN)]
        sk = [(sx * 11.6, EY1, zE), (sx * 11.6, 49.4, zE), (sx * 9.2, 45.9, zB), (sx * 9.2, EY1 - 2.0, zB)]
        for q, bn, rc in ((bw, 91, False), (at, 92, False), (sk, 93, True)):
            q = q if sx == 1 else [q[1], q[0], q[3], q[2]]
            atap_bidang(g03, t, q, mats_tile, bawah="REK_Putih", benih=bn, rinci=rc)
        bubungan(g03, t, (sx * 9.2, 45.9, zB), (0.0, yr1, zN), 0.18, "REK_Bubungan")
        bubungan(g03, t, (sx * 11.6, 49.4, zE), (sx * 9.2, 45.9, zB), 0.15, "REK_Bubungan")
        lis_tepi(g03, [(sx * 11.6, EY1), (sx * 11.6, 49.4), (0.0, 49.4)], zE)
        g03.lempeng(persegi(min(sx * 9.5, sx * 11.5), EY1 - 2.2, max(sx * 9.5, sx * 11.5), 49.3), zE - 0.24, zE - 0.14, "REK_Putih")
        for zt in (13.6, 18.1):
            q = [(sx * 11.3, 41.0, zt), (sx * 11.3, 47.5, zt), (sx * 9.6, 47.5, zt + 0.95), (sx * 9.6, 41.0, zt + 0.95)]
            atap_bidang(g03, t, q if sx == 1 else [q[1], q[0], q[3], q[2]], mats_tile, bawah="REK_Putih", benih=96)
            lis_tepi(g03, [(sx * 11.3, 41.0), (sx * 11.3, 47.5)], zt)
    atap_bidang(g03, t, [(9.2, 45.9, zB), (-9.2, 45.9, zB), (0.0, yr1, zN), (0.0, yr1, zN)], mats_tile, bawah="REK_Putih", benih=94, rinci=False)
    atap_bidang(g03, t, [(11.6, 49.4, zE), (-11.6, 49.4, zE), (-9.2, 45.9, zB), (9.2, 45.9, zB)], mats_tile, bawah="REK_Putih", benih=95)
    bubungan(g03, t, (0.0, yr0, zN), (0.0, yr1, zN), 0.18, "REK_Bubungan")

    # (e) Atap panjang lantai 1 di sisi barat dan timur; sisi timur punya emper tambahan sampai X = 29,1
    for sx in (-1, 1):
        q = [(sx * 26.4, 10.2, 8.0), (sx * 26.4, 38.4, 8.0), (sx * 23.3, 38.4, 9.72), (sx * 23.3, 10.2, 9.72)]
        atap_bidang(g03, t, q if sx == 1 else [q[1], q[0], q[3], q[2]], mats_tile, bawah="REK_Putih", benih=98 + sx)
        g03.lempeng(persegi(min(sx * 24.5, sx * 26.3), 10.3, max(sx * 24.5, sx * 26.3), 38.3), 7.72, 7.82, "REK_Putih")
        lis_tepi(g03, [(sx * 26.4, 10.2), (sx * 26.4, 38.4)], 8.0)
        g03.batang((sx * 23.3, 10.2, 9.66), (sx * 23.3, 38.4, 9.66), 0.22, 0.34, "REK_Putih_Krem")
    atap_bidang(g03, t, [(29.1, 8.6, 6.75), (29.1, 40.6, 6.75), (26.2, 40.6, 7.95), (26.2, 8.6, 7.95)], mats_tile, bawah="REK_Putih", benih=101)
    lis_tepi(g03, [(26.2, 8.6), (29.1, 8.6), (29.1, 40.6), (26.2, 40.6)], 6.75)
    for py in np.linspace(9.4, 39.8, 7):
        g03.balok((28.55, py - 0.16, 0.12), (28.87, py + 0.16, 6.6), "REK_Putih")

    # (f) Empat paviliun joglo dua tingkat (puncak 13,6 m)
    for ip, (cx, cy, s) in enumerate(PAV):
        atap_joglo_sudut(g03, t, cx - s, cy - s, cx + s, cy + s, z_base=7.55, h_skirt=1.85, h_pyr=4.20, eave_out=1.2, benih=120 + ip * 15)
        if ip >= 2:
            sx, o, d = (1 if cx > 0 else -1), s + 1.15, s
            q = [(cx + sx * o, cy - d, 4.05), (cx + sx * o, cy + o, 4.05), (cx + sx * d, cy + d, 4.75), (cx + sx * d, cy - d, 4.75)]
            atap_bidang(g03, t, q if sx == 1 else [q[1], q[0], q[3], q[2]], mats_tile, bawah="REK_Putih", benih=170 + ip)
            atap_bidang(g03, t, [(cx + o, cy + o, 4.05), (cx - o, cy + o, 4.05), (cx - d, cy + d, 4.75), (cx + d, cy + d, 4.75)], mats_tile, bawah="REK_Putih", benih=173 + ip)
            lis_tepi(g03, [(cx + sx * o, cy - d), (cx + sx * o, cy + o), (cx - sx * o, cy + o)], 4.05)
    _make_part("03_Atap_Joglo_Mustaka_4Sudut", g03, akar, c_struk)

    # ================================================================== 04. BALAIRUNG: AULA 19,8 x 31,8 m, NOK 27,8 m, DUA SAYAP RENDAH
    BX, B0, B1, AX, A0, A1 = 9.9, 52.8, 84.4, 21.7, 53.8, 82.1
    zA0, zA1, zW = 5.10, 12.60, 17.90
    mb = muka_semua(g04, t, persegi(-BX, B0, BX, B1), 0.0)
    for i, m in enumerate(mb):
        if i in (1, 3):      # klerestori: jendela gelap mundur di antara pilaster putih
            us = rata(5, m.L, 1.2)
            m.dinding([(u - 1.75, u + 1.75, 13.25, 16.35) for u in us], 0.3, zW, "REK_Putih", d=0.45)
            m.pasang(jendela_gelap(t, 3.5, 3.10, nx=6, baris=(0.5,)), [(u, 13.25) for u in us], -0.20)
        elif i == 2:
            us = rata(5, m.L, 1.2)
            m.dinding([(u - 1.3, u + 1.3, zb, zb + 2.3) for u in us for zb in (1.5, 5.6, 9.7, 13.6)], 0.3, zW, "REK_Putih", d=0.28)
            m.pasang(jendela_gelap(t, 2.6, 2.3, nx=3, baris=(0.62,)), [(u, zb) for u in us for zb in (1.5, 5.6, 9.7, 13.6)])
        else:
            m.dinding([], 0.3, zW, "REK_Putih", d=0.0)
    limas(g04, t, -BX, B0, BX, B1, zW, miring=45, teritis=0.9, mat=mats_tile, bub="REK_Bubungan", bawah="REK_Putih")
    lis_tepi(g04, [(-BX - 0.9, B0 - 0.9), (BX + 0.9, B0 - 0.9), (BX + 0.9, B1 + 0.9), (-BX - 0.9, B1 + 0.9), (-BX - 0.9, B0 - 0.9)], zW - 0.9, "REK_Kusen_Hitam")
    for sx in (-1, 1):
        ma = muka_semua(g04, t, persegi(min(sx * BX, sx * AX), A0, max(sx * BX, sx * AX), A1), 0.0)
        mo = ma[1] if sx == 1 else ma[3]
        us = rata(6, mo.L, 0.8)
        mo.dinding([(u - 1.85, u + 1.85, 1.7, 3.9) for u in us], 0.3, zA0 + 0.35, "REK_Putih", d=0.26)
        mo.pasang(jendela_gelap(t, 3.7, 2.2, nx=4, baris=(0.6,)), [(u, 1.7) for u in us])
        for i in (0, 2):
            ma[i].dinding([], 0.3, zA0 + 0.35, "REK_Putih", d=0.0)
        sl = (zA1 - zA0) / (AX + 1.0 - BX)
        for yy, bal in ((A0, sx == 1), (A1, sx == -1)):
            q = [(sx * BX, yy, zA0), (sx * AX, yy, zA0), (sx * AX, yy, zA0 + sl - 0.06), (sx * BX, yy, zA1 - 0.06)]
            g04.bidang(*(q if bal else q[::-1]), "REK_Putih")
        q = [(sx * (AX + 1.0), A0 - 0.6, zA0), (sx * (AX + 1.0), A1 + 0.6, zA0), (sx * BX, A1 + 0.6, zA1), (sx * BX, A0 - 0.6, zA1)]
        atap_bidang(g04, t, q if sx == 1 else [q[1], q[0], q[3], q[2]], mats_tile, bawah="REK_Putih", benih=60 + sx)
        lis_tepi(g04, [(sx * (AX + 1.0), A0 - 0.6), (sx * (AX + 1.0), A1 + 0.6)], zA0, "REK_Putih")
        for yy in (A0 - 0.6, A1 + 0.6):
            g04.batang((sx * (AX + 1.0), yy, zA0 - 0.06), (sx * BX, yy, zA1 - 0.06), 0.14, 0.26, "REK_Kusen_Hitam")
    _make_part("04_Sayap_Belakang_Balairung", g04, akar, c_struk)

    # ================================================================== 05. PAPAN NAMA, MEDALI UNAIR & KACA CATUR
    m_frieze = Muka(g05, t, (-9.9, -10.4), (9.9, -10.4), ZF0)
    m_frieze.tulis("UNIVERSITAS", 6.1, 0.32, 0.70, "REK_Tembaga", tebal=0.09, n=0.06, lebar_maks=4.4)
    m_frieze.tulis("AIRLANGGA", 13.55, 0.32, 0.70, "REK_Tembaga", tebal=0.09, n=0.06, lebar_maks=3.9)

    cz_logo = 8.78
    emb_c = m_frieze.titik(9.9, cz_logo - ZF0, 0.12)
    g05.silinder(emb_c - m_frieze.N * 0.16, emb_c + m_frieze.N * 0.08, 0.94, "REK_Perunggu_Gelap", 36)
    g05.silinder(emb_c + m_frieze.N * 0.02, emb_c + m_frieze.N * 0.12, 0.86, "REK_Tembaga", 36)
    for bi in range(28):
        ba = 2.0 * math.pi * bi / 28.0
        g08.bola((0.90 * math.cos(ba), -10.62, cz_logo + 0.90 * math.sin(ba)), 0.036, "REK_Tembaga", 8, 6)
    p05 = _make_part("05_Fasad_Signage_Medali_UNAIR", g05, akar, c_fasad)

    # Frosted/etched circular UNAIR logo on main door transom (parented to 05_Fasad_Signage_Medali_UNAIR)
    uv_plane_object(
        "05b_Transom_Logo_UNAIR_Frosted", p05, c_fasad,
        (-0.45, -10.0 + 0.20, z0 + 3.03), (0.45, -10.0 + 0.20, z0 + 3.03),
        (0.45, -10.0 + 0.20, z0 + 3.93), (-0.45, -10.0 + 0.20, z0 + 3.93),
        TEX_DIR / "emblem_transom_frosted.png", rough=0.34, alpha_blend=True, shadow=False,
    )

    # Official UNAIR Logo Disc on Bronze Medallion (parented to 05_Fasad_Signage_Medali_UNAIR)
    logo_path = UNAIR_DIR / "references" / "logo_unair.png"
    if logo_path.exists():
        me_l = bpy.data.meshes.new("05c_Emblem_Logo_UNAIR")
        bm_l = bmesh.new()
        uv_l = bm_l.loops.layers.uv.new("UVMap")
        r_logo, segs, cy_logo = 0.82, 36, -10.66
        vc = bm_l.verts.new((0.0, cy_logo, cz_logo))
        ring = [bm_l.verts.new((r_logo * math.cos(2.0 * math.pi * i / segs), cy_logo, cz_logo + r_logo * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
        for i in range(segs):
            f = bm_l.faces.new((vc, ring[(i + 1) % segs], ring[i]))
            for loop in f.loops:
                vx, _, vz = loop.vert.co
                loop[uv_l].uv = (0.5 + vx / (2.0 * r_logo), 0.5 + (vz - cz_logo) / (2.0 * r_logo))
        bm_l.normal_update()
        bm_l.to_mesh(me_l)
        bm_l.free()

        mat_logo = bpy.data.materials.new("REK_Logo_UNAIR")
        nt_l = mat_logo.node_tree
        bsdf_l = nt_l.nodes.get("Principled BSDF")
        img_l = bpy.data.images.load(str(logo_path), check_existing=True)
        img_l.pack()
        tex_l = nt_l.nodes.new("ShaderNodeTexImage")
        tex_l.image = img_l
        tex_l.extension = 'CLIP'
        nt_l.links.new(tex_l.outputs["Color"], bsdf_l.inputs["Base Color"])
        nt_l.links.new(tex_l.outputs["Alpha"], bsdf_l.inputs["Alpha"])
        mat_logo.surface_render_method = "BLENDED"
        bsdf_l.inputs["Roughness"].default_value = 0.28
        bsdf_l.inputs["Metallic"].default_value = 0.22
        me_l.materials.append(mat_logo)

        ob_logo = bpy.data.objects.new("05c_Emblem_Logo_UNAIR", me_l)
        ob_logo.parent = p05
        c_fasad.objects.link(ob_logo)

    # ================================================================== 06. RUANG YANG TERLIHAT DARI LUAR
    # Hanya di balik kaca serambi; kaca lantai atas gelap seperti di foto siang hari.
    tambah_interior_ruang(g06, -9.6, 9.6, -9.68, -4.6, z0 + 0.02, 5.9, blind_face="-Y", is_lobby=True)
    for sx in (-1, 1):
        tambah_interior_ruang(g06, min(sx * 10.1, sx * 21.1), max(sx * 10.1, sx * 21.1), -7.70, -4.2, z0 + 0.02, 5.9, blind_face="-Y")
        tambah_interior_ruang(g06, min(sx * 22.0, sx * 25.0), max(sx * 22.0, sx * 25.0), -0.5, 10.1, 0.9, 6.4, blind_face="+X" if sx == 1 else "-X")
    _make_part("06_Interior_Ruang_Lobi_Terlihat", g06, akar, c_fasad)

    # ================================================================== 07. MEP: AC, SALURAN, DAK
    for sx in (-1, 1):
        for ay in (12.2, 13.8, 35.4, 37.0):
            tambah_ac_chiller(g07, sx * 18.6, ay, zD, sx=1.4, sy=0.72, sz=1.0, rot_deg=0.0)
            tambah_ac_chiller(g07, sx * 21.4, ay, zD, sx=1.4, sy=0.72, sz=1.0, rot_deg=0.0)
    _make_part("07_MEP_Dak_AC_Ducting", g07, akar, c_fasad)

    # ================================================================== 08. DETAIL MIKRO NO-SHADOW (0 SHADOW WARNINGS!)
    _make_part("08_Detail_Mikro_Balustrade_Lampu_NoShadow", g08, akar, c_fasad, shadow=False)

    # ================================================================== 09. BENDERA 18 ANIMASI 3D (100% PRESERVED!)
    p09 = bpy.data.objects.new("09_Bendera_18_Animasi_3D", None)
    p09.parent = akar
    c_bend.objects.link(p09)

    gt = Geo()
    # Grigio Carnico Marble Flagpole Pedestal (exact match to 2026_nov_flagpole_pedestal_closeup.jpg!)
    gt.kotak((0.0, -31.2, 0.21), (1.02, 1.02, 0.10), "REK_Marmer_Border")
    gt.kotak((0.0, -31.2, 0.80), (0.72, 0.72, 1.10), "REK_Marmer_Grigio")
    gt.kotak((0.0, -31.2, 1.38), (0.82, 0.82, 0.08), "REK_Marmer_Grigio")
    gt.kotak((0.0, -31.2, 1.44), (0.76, 0.76, 0.05), "REK_Granit_Krem")
    gt.silinder((0.0, -31.2, 1.46), (0.0, -31.2, 1.54), 0.20, "BG_Logam", 16)
    gt.silinder((0.0, -31.2, 1.54), (0.0, -31.2, 10.75), 0.105, "REK_Putih", 20, 0.055)
    gt.bola((0.0, -31.2, 10.84), 0.12, "REK_Kuning_UNAIR", 14, 10)
    _make_part("Tiang_Bendera_Utama", gt, p09, c_bend)

    buat_kain_bendera_3d(
        "Bendera_MerahPutih", p09, c_bend, (0.0, -31.2, 10.60), w_f=2.70, h_f=1.80,
        stripes_uv=[(0.0, 1.0, 0.5, 1.0, "#cc1c1c"), (0.0, 1.0, 0.0, 0.5, "#f5f5f2")],
        phase=0.4, droop=0.72,
    )

    # 17 Official UNAIR Flags (16 Fakultas + 1 Sekolah Pascasarjana = 18 animated cloth flags total!)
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
    xs_f = list(np.linspace(-20.4, -6.4, 9)) + list(np.linspace(6.4, 19.8, 8))
    h_pole_fak = 5.50
    for idx, (fx, (fname, fstripes)) in enumerate(zip(xs_f, FAK_LIST)):
        gf.silinder((float(fx), -19.6, 0.56), (float(fx), -19.6, 0.56 + h_pole_fak), 0.040, "BG_Logam", 10, 0.024)
        gf.bola((float(fx), -19.6, 0.56 + h_pole_fak + 0.05), 0.058, "REK_Kuning_UNAIR", 10, 8)
        full_stripes = [(u0, u1, 0.0, 1.0, hx) for (u0, u1, hx) in HOIST] + fstripes
        buat_kain_bendera_3d(
            f"Bendera_{fname}", p09, c_bend, (float(fx), -19.6, 0.56 + h_pole_fak - 0.10),
            w_f=1.25, h_f=0.83, stripes_uv=full_stripes,
            phase=idx * 0.85, droop=0.78,
        )
    _make_part("Tiang_17_Fakultas", gf, p09, c_bend)

    # ================================================================== 10. VEGETASI POHON PENEDUH (tajuk 22%, batang 35%) & SEMAK 3D
    p10 = bpy.data.objects.new("10_Vegetasi_Pohon_Semak_GLBv2", None)
    p10.parent = akar
    c_veg.objects.link(p10)

    g10_bush = Geo()
    # Planter shrubs along Grigio Carnico flag planters, lawn planters & L2 balcony pots
    for px0, px1 in ((-27.6, -5.5), (5.5, 27.6)):
        for s_i, sx in enumerate(np.linspace(px0 + 1.8, px1 - 1.6, 6)):
            semak_daun_3d(g10_bush, (float(sx), -20.6, 0.56), 0.52, 0.48, seed=100 + s_i + int(px0 > 0) * 50)
    for cx_tr in (-17.7, 17.7):
        semak_daun_3d(g10_bush, (cx_tr + 0.62, -37.1, 0.44), 0.62, 0.52, seed=int(abs(cx_tr)) + 2)
        semak_daun_3d(g10_bush, (cx_tr - 0.55, -37.9, 0.44), 0.58, 0.48, seed=int(abs(cx_tr)) + 9)
    for px_pot in (-6.6, 6.6):
        semak_daun_3d(g10_bush, (px_pot, -8.6, zT + 0.48), 0.55, 0.75, seed=int(px_pot * 10) + 200)
    _make_part("10b_Semak_Planter_3D", g10_bush, p10, c_veg)

    # High-detail shade trees with decimated Tajuk template (ratio=0.30 -> crisp, lush, light polycount!)
    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    instance_glb_prop(
        pohon_glb, p10, c_veg,
        [
            # Letak dan lebar tajuk mengikuti satelit z=20 dan foto November 2026: bak rumput, bak marmer, dua rumpun
            # depan, jalur hijau di antara jalan dalam dan jalan luar, lalu tepi danau.
            (-17.7, -37.5, 0.40, 0.0, 0.62),
            (17.7, -37.5, 0.40, 137.5, 0.66),
            (35.0, -37.0, 0.15, 275.0, 1.00),
            (-38.6, -35.0, 0.10, 52.5, 0.95),
            (33.4, -50.4, 0.15, 190.0, 0.85),
            (-36.0, -50.0, 0.15, 327.5, 1.00),
            (-14.4, -17.9, 0.50, 105.0, 1.05),
            (-24.0, -17.6, 0.50, 242.5, 1.25),
            (14.6, -17.8, 0.50, 20.0, 1.02),
            (23.6, -17.5, 0.50, 157.5, 1.28),
            (-38.5, -13.5, 0.05, 295.0, 1.35),
            (-44.0, -9.0, 0.05, 72.5, 1.20),
            (-38.8, -3.6, 0.05, 210.0, 1.25),
            (40.0, -14.0, 0.05, 347.5, 1.32),
            (43.4, -6.0, 0.05, 125.0, 1.25),
            (38.6, -1.6, 0.05, 262.5, 1.20),
            (-44.4, 3.0, 0.05, 40.0, 1.10),
            (-44.6, 12.0, 0.05, 177.5, 1.20),
            (-44.6, 21.5, 0.05, 315.0, 1.08),
            (-42.0, 33.5, 0.05, 92.5, 1.15),
            (-41.6, 43.0, 0.05, 230.0, 1.25),
            (-40.6, 52.0, 0.05, 7.5, 1.30),
            (43.4, 8.0, 0.05, 145.0, 1.08),
            (43.6, 17.5, 0.05, 282.5, 1.20),
            (43.4, 27.0, 0.05, 60.0, 1.10),
            (41.6, 38.5, 0.05, 197.5, 1.30),
            (40.8, 48.5, 0.05, 335.0, 1.35),
            (-58.0, -22.0, 0.05, 112.5, 1.30),
            (-58.0, -8.0, 0.05, 250.0, 1.20),
            (-58.4, 8.0, 0.05, 27.5, 1.15),
            (-58.0, 40.0, 0.05, 165.0, 1.25),
            (-55.0, 58.0, 0.05, 302.5, 1.20),
            (-50.0, 72.0, 0.05, 80.0, 1.25),
            (-54.0, -46.0, 0.05, 217.5, 1.30),
            (57.6, -10.0, 0.05, 355.0, 1.35),
            (57.0, 4.0, 0.05, 132.5, 1.30),
            (56.6, 18.0, 0.05, 270.0, 1.40),
            (56.6, 33.0, 0.05, 47.5, 1.30),
            (54.8, 49.0, 0.05, 185.0, 1.30),
            (50.4, 66.0, 0.05, 322.5, 1.25),
            (58.8, -48.0, 0.05, 100.0, 1.10),
            (-46.0, -64.2, 0.16, 237.5, 0.72),
            (-28.0, -64.2, 0.16, 15.0, 0.66),
            (-12.0, -64.2, 0.16, 152.5, 0.62),
            (12.0, -64.2, 0.16, 290.0, 0.64),
            (28.0, -64.2, 0.16, 67.5, 0.68),
            (44.0, -64.2, 0.16, 205.0, 0.70),
        ],
        decimate_map={"Tajuk": 0.22, "Batang": 0.35},
    )

    # ================================================================== 11. PERABOT: LAMPU JALAN, BANGKU, TEMPAT SAMPAH & HIDRAN
    p11 = bpy.data.objects.new("11_Perabot_Lampu_Bangku_GLBv2", None)
    p11.parent = akar
    c_veg.objects.link(p11)

    g11_lamps = Geo()
    lamp_locs = [
        # Tepi danau, tepi plaza, dan jalur hijau jalan dalam
        (-34.0, -63.3, 0.17),
        (-17.0, -63.3, 0.17),
        (17.0, -63.3, 0.17),
        (34.0, -63.3, 0.17),
        (-37.3, -41.5, 0.10),
        (38.0, -41.5, 0.15),
        (-36.2, -12.0, 0.06),
        (-36.2, 1.5, 0.06),
        (-36.2, 38.0, 0.06),
        (-36.2, 52.0, 0.06),
        (36.2, -12.0, 0.06),
        (36.2, 1.5, 0.06),
        (36.2, 38.0, 0.06),
        (36.2, 52.0, 0.06),
    ]
    for lx, ly, lz in lamp_locs:
        g11_lamps.silinder((lx, ly, lz), (lx, ly, lz + 4.40), 0.072, "REK_Baja_Gelap", 10, r2=0.048)
        g11_lamps.batang((lx - 0.52, ly, lz + 4.30), (lx + 0.52, ly, lz + 4.30), 0.045, 0.045, "REK_Baja_Gelap")
        for dx_g in (-0.52, 0.52):
            g11_lamps.bola((lx + dx_g, ly, lz + 4.66), 0.19, "REK_Lampu_Globe", 12, 8)
    # Ceremonial plaza edge security bollards flanking crosswalk
    for bx in (-3.9, -3.2, 3.2, 3.9):
        g11_lamps.silinder((bx, -54.7, 0.14), (bx, -54.7, 0.94), 0.085, "REK_Baja_Gelap", 10)
        g11_lamps.silinder((bx, -54.7, 0.84), (bx, -54.7, 0.90), 0.090, "REK_Kuning_UNAIR", 10)
    _make_part("11b_Tiang_Lampu_Bollard", g11_lamps, p11, c_veg, shadow=False)

    # Ergonomically audited benches: at rot_z=0 deg, backrest is at -Y and person sits facing +Y!
    # All 4 sit cleanly on paved stone borders (NEVER grass/road/steps), backed to outer curb/wall, facing +Y into plaza/promenade!
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "bangku_detail.glb", p11, c_veg,
        [
            (-29.5, -54.35, 0.15, 0.0, 1.0),
            ( 29.5, -54.35, 0.15, 0.0, 1.0),
            (-19.5, -65.15, 0.17, 0.0, 1.0),
            ( 19.5, -65.15, 0.17, 0.0, 1.0),
        ],
    )
    # Ergonomically audited trash bins: at rot_z=180 deg, back bar is at -Y (against curb/wall) & openings face +Y toward walkways!
    # Tucked discreetly beside the outer ends of the benches — ZERO bins near formal front veranda stairs, flags, or axial crosswalk!
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "tempat_sampah_detail.glb", p11, c_veg,
        [
            (-32.2, -54.45, 0.15, 180.0, 1.0),
            ( 32.2, -54.45, 0.15, 180.0, 1.0),
            (-22.2, -65.20, 0.17, 180.0, 1.0),
            ( 22.2, -65.20, 0.17, 180.0, 1.0),
        ],
    )
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "hidran_detail.glb", p11, c_veg,
        [
            (-36.6, -9.0, 0.06,  90.0, 1.0),
            ( 36.6, -9.0, 0.06, -90.0, 1.0),
            ( 36.4,  56.5, 0.06, -90.0, 1.0),
        ],
    )

    bpy.context.view_layer.update()
    print(f"[UNAIR] Top-level named parts under Gedung_Rektorat_UNAIR_2026: {len(akar.children)}")
    for ch in sorted(akar.children, key=lambda o: o.name):
        print(f"   - {ch.name}")
    return akar


def build_sat_comparison(render_dir: Path):
    """Generate crisp side-by-side v3_sat_vs_topdown.jpg comparing sat_z20_rektorat.jpg vs 10_topdown_satellite_match.png."""
    try:
        from PIL import Image, ImageDraw
    except Exception as exc:
        print(f"[WARN] PIL unavailable for v3_sat_vs_topdown.jpg: {exc}")
        return
    sat_path = UNAIR_DIR / "references" / "rektorat_2025_2026" / "sat_z20_rektorat.jpg"
    td_path = render_dir / "10_topdown_satellite_match.png"
    if not (sat_path.exists() and td_path.exists()):
        print("[WARN] Missing satellite or topdown render for comparison image.")
        return

    sat = Image.open(sat_path).convert("RGB")
    td = Image.open(td_path).convert("RGB")

    # Crop sat tightly around Rektorat + plaza + Balairung (keeping native SW->NE orientation matching rot_z=+55 deg)
    sat_crop = sat.crop((20, 260, 940, 1180)).resize((900, 900), Image.LANCZOS)
    # Center-crop 1440x900 top-down ortho render to 900x900 square matching scale
    tw, th = td.size
    x0 = (tw - th) // 2
    td_crop = td.crop((x0, 0, x0 + th, th)).resize((900, 900), Image.LANCZOS)

    bar_h = 44
    gap = 10
    canvas = Image.new("RGB", (1800 + gap, 900 + bar_h), (24, 26, 30))
    canvas.paste(sat_crop, (0, bar_h))
    canvas.paste(td_crop, (900 + gap, bar_h))

    draw = ImageDraw.Draw(canvas)
    draw.text((16, 14), "GOOGLE SATELLITE z=20 (2026) - REKTORAT UNAIR KAMPUS C", fill=(235, 238, 242))
    draw.text((900 + gap + 16, 14), "REKTORAT V3 - ORTOGRAFIK, SKALA SAMA 0,148 m/px (rot_z=+55)", fill=(235, 238, 242))

    out_cmp = render_dir / "v3_sat_vs_topdown.jpg"
    canvas.save(out_cmp, quality=93)
    print(f"[UNAIR] Saved side-by-side comparison: {out_cmp}")


def export_and_render():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    buat_rektorat_unair_2026(DETAIL)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 60
    scene.frame_set(16)

    total_v = sum(len(o.data.vertices) for o in scene.objects if o.type == 'MESH')
    total_t = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in scene.objects if o.type == 'MESH')
    print(f"[UNAIR] Scene mesh stats: {total_v:,} verts, {total_t:,} tris")

    # Pack all images before export & save
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    # IMPORTANT: export_apply=False, export_morph=True, export_animations=True to preserve ALL 18 Shape Key flag animations!
    out_glb = Path(os.environ.get("REK_OUT", str(OUT_DIR / "rektorat_unair_detail.glb")))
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
    print(f"[UNAIR] Exported {out_glb} ({out_glb.stat().st_size / (1024 * 1024):.2f} MB)")

    out_blend = out_glb.with_suffix(".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"[UNAIR] Saved {out_blend}")
    if os.environ.get("REK_TANPA_RENDER"):
        return

    # ================================================================== RENDER-ONLY SURABAYA HORIZON PLANE (STRICTLY AFTER GLB & BLEND!)
    bm_h = bmesh.new()
    sh = 2000.0  # 4000x4000 m procedural Surabaya terrain horizon plane
    bm_h.faces.new((
        bm_h.verts.new((-sh, -sh, -0.18)), bm_h.verts.new((sh, -sh, -0.18)),
        bm_h.verts.new((sh, sh, -0.18)), bm_h.verts.new((-sh, sh, -0.18)),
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
    ns.inputs["Scale"].default_value = 0.0028
    ns.inputs["Detail"].default_value = 3.0
    rmp = nth.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.28
    rmp.color_ramp.elements[0].color = _srgb_to_lin("#556650")
    rmp.color_ramp.elements[1].position = 0.72
    rmp.color_ramp.elements[1].color = _srgb_to_lin("#6c7369")
    nth.links.new(tch.outputs["Object"], ns.inputs["Vector"])
    nth.links.new(ns.outputs["Fac"], rmp.inputs["Fac"])
    nth.links.new(rmp.outputs["Color"], bh.inputs["Base Color"])
    nth.links.new(bh.outputs["BSDF"], oh.inputs["Surface"])
    me_h.materials.append(mat_h)
    ob_h = bpy.data.objects.new("RenderOnly_HorizonPlane", me_h)
    ob_h.visible_shadow = False
    scene.collection.objects.link(ob_h)

    # ================================================================== EEVEE AgX 9-ANGLE QA RENDERING (1440x900)
    render_dir = Path(os.environ.get("REK_RENDER_DIR", str(OUT_DIR / "renders" / "rektorat_v3")))
    render_dir.mkdir(parents=True, exist_ok=True)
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
    scene.view_settings.exposure = -0.42
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass

    world = bpy.data.worlds.new("Sky_UNAIR")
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
    sky.sun_rotation = math.radians(32)
    sky.air_density = 1.35
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.4
    elif hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.4
    wnt.links.new(sky.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", type='SUN')
    sun.energy = 3.0
    sun.color = (1.0, 0.96, 0.90)
    sun.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("Sun", sun)
    sun_o.rotation_euler = (math.radians(42), math.radians(14), math.radians(-32))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam")
    cam.clip_end = 10000
    cam_o = bpy.data.objects.new("Cam", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    only_views = {v.strip() for v in os.environ.get("REK_ONLY", "").split(",") if v.strip()}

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
        print(f"[UNAIR] Rendered {name}")

    def foto(pos, yaw, pitch, f_px, name):
        """Ulangi kamera foto drone hasil kalibrasi (f_px untuk lebar 1920 px)."""
        arah = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
        shoot(pos, tuple(Vector(pos) + arah * 100.0), name, lens=f_px / 1920.0 * 36.0)

    # Tiga sudut pertama meniru kamera foto aslinya supaya bisa ditumpuk langsung
    foto((21.18, -107.19, 29.61), -0.02, -0.12, 1384.8, "01_foto_des2025_depan.png")
    foto((0.31, -51.65, 6.95), -0.02, -0.05, 1306.0, "02_foto_agt2025_fasad.png")
    foto((-88.66, -32.25, 54.33), 1.28, -0.13, 1384.8, "03_foto_des2025_barat.png")
    shoot((-62.0, -66.0, 30.0), (0.0, 12.0, 14.0), "04_three_quarter_hero.png", lens=28)
    shoot((4.0, -34.0, 11.5), (0.0, -8.0, 10.5), "05_closeup_facade_signage.png", lens=30)
    shoot((-6.2, -23.5, 3.2), (0.0, -10.4, 4.3), "06_closeup_flags_door.png", lens=30)
    shoot((-72.0, 78.0, 40.0), (0.0, 34.0, 11.0), "07_rear_side_aerial.png", lens=28)
    shoot((92.0, 24.0, 26.0), (0.0, 26.0, 15.0), "08_east_side_check.png", lens=28)
    shoot((26.0, 128.0, 24.0), (0.0, 66.0, 13.0), "09_rear_back_check.png", lens=28)
    # Ortografik tegak lurus: skala dan pusatnya sama persis dengan potongan satelit di build_sat_comparison
    shoot((-0.25, 24.9, 190.0), None, "10_topdown_satellite_match.png", ortho_scale=136.3 * 1.6, rot_z_deg=55.0)

    build_sat_comparison(render_dir)


if __name__ == "__main__":
    export_and_render()
