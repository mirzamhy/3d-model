r"""
Gedung Kuliah Bersama (GKB) NANO — Fakultas Teknologi Maju dan Multidisiplin (FTMM)
Universitas Airlangga Kampus C (MERR-C), Surabaya
Builder 3D mandiri, V5 (26 Des 2026).
Yang berubah dari V4, diukur dari video 2024, foto drone Des 2025, dan satelit z=20: tinggi antarlantai 3,80 -> 4,05 m,
lantai mundur berkaca di atas attic (dulu hanya kotak kaca kecil), piramida bertritisan 22 m di atasnya, dak AC dan
atap surya naik ke atas lantai mundur, petak jendela utara/selatan, dan dinding kaca di tengah sisi selatan.
Taksiran: sisi barat/utara/timur lantai mundur dan bagian tengah fasad utara belum punya foto dekat.

Seluruh struktur dipecah rapi menjadi 12 bagian bernama (`01_...` s/d `12_...`) di bawah
`GKB_NANO_FTMM_UNAIR` dan 5 Outliner Collection agar siap integrasi masterplan & audit GLB:
  [NANO_01_Tapak]
    01_Tapak_Jalan_Ramp_Promenade
  [NANO_02_Struktur_Fasad]
    02_Podium_Lobi_Tangga_C60_Eksterior
    03_Menara_10L_Fasad_Jendela
  [NANO_03_Atap_Signage]
    04_Atap_Konservatori_Piramida_MERO
    05_Atap_PLTS_Panel_Surya
    06_Pylon_Signage_Emblem_UNAIR
  [NANO_04_Annex_Interior_MEP]
    07_Sayap_Annex_Selatan_Ramp_Timur
    08_Interior_Lobi_Ruang_Terlihat
    09_MEP_60AC_Tangga_Pipa
    10_Detail_Mikro_Railing_Awning_NoShadow  (visible_shadow=False)
  [NANO_05_Vegetasi_Perabot]
    11_Vegetasi_Pohon_Palem_GLBv2
    12_Perabot_Sepeda_Bangku_Hidran_GLBv2

Koordinat lokal (`muka="-Y"`, pusat `(0, 0)`, permukaan jalan `Z = 0.00 m`):
  - `-Y` (`Y = -26.422 m`) : Fasad DEPAN / BARAT (menghadap Boulevard Maliboronair)
  - `+Y` (`Y = +26.422 m`) : Fasad BELAKANG / TIMUR (menghadap jalan servis timur + blok ramp/tangga)
  - `-X` (`X = -22.482 m`) : Fasad KIRI / UTARA (menghadap GOR / ACC)
  - `+X` (`X = +22.482 m`) : Fasad KANAN / SELATAN (menghadap Gedung Annex Putih & Level 11 Conservatory)

Referensi 1:1:
  - Google Satellite Zoom 20 ©2026 (`sat_z20_nano.jpg`)
  - Google Street View (`u04`, `u05`, `sv06`) & frame video (`f_045`, `f_047`)
"""
import math
import os
import sys
from pathlib import Path
import numpy as np

THIS_FILE = Path(__file__).resolve()
OUT_DIR = THIS_FILE.parent
UNAIR_DIR = THIS_FILE.parents[2]
TEX_DIR = UNAIR_DIR / "textures" / "gkb_nano_nani"
REK_TEX_DIR = UNAIR_DIR / "textures" / "rektorat"
REPO_DIR = THIS_FILE.parents[3]
KOTA_LIB = REPO_DIR / "models" / "kota" / "lib"
GLB_V2_DIR = REPO_DIR / "models" / "kota" / "glb_v2"
sys.path.insert(0, str(KOTA_LIB))

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402
from bangunan import *  # noqa: E402,F403

# ------------------------------------------------------------------ KONSTANTA UTAMA
HX = 22.482  # Lebar total X = 44.964 m
HY = 26.422  # Kedalaman total Y = 52.844 m

Z_STREET = 0.00
Z_SIDEWALK = 0.08
Z_LOWER = 0.34
Z_PODIUM = 1.36
ZP = Z_PODIUM

Z_L1 = Z_PODIUM + 5.20             # 6.56 m
Z_L2 = Z_L1                        # 6.56 m
H_TYP = 4.05                       # diukur dari foto drone Des 2025 dan video 2024 (kembar NANI; sebelumnya 3,80)
N_TYP = 8                          # L2..L9
Z_BEAM0 = Z_L2 + N_TYP * H_TYP     # 38.96 m
Z_BEAM1 = Z_BEAM0 + 1.10           # 40.06 m
Z_PARAPET = Z_BEAM1 + 4.30         # 44.36 m puncak attic
Z_TERAS = Z_PARAPET - 0.45         # teras keliling lantai mundur
VC10 = Z_BEAM1 + 2.35              # pusat jendela dan huruf attic
# Lantai mundur (dinding kaca + piramida di atasnya), denah dari satelit z=20, tinggi dari foto
SB_X, SB_Y0, SB_Y1 = 19.10, -24.10, 23.60
Z_SB = Z_PARAPET + 6.40            # 50.76 m
Z_ROOF = Z_SB                      # dak tempat AC, panel surya, dan piramida berdiri
Z_PYLON_TOP = Z_SB + 0.90          # 51.66 m
Z_TRITIS = Z_ROOF + 3.30           # sisi bawah tritisan piramida
Z_PUNCAK = Z_SB + 13.70            # 64.46 m puncak piramida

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
    rough_val: float = 0.50,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_rough: float = 0.06,
    norm_strength: float = 0.55,
    ubin: float = 1.0,
    ao_mix: float = 0.0,
    ao_dist: float = 0.65,
    alpha_val: float = 1.0,
    alpha_from_tex: bool = False,
    emission_hex: str = None,
    emission_strength: float = 0.0,
    clip_uv: bool = False,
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
    if alpha_val < 0.999 or alpha_from_tex:
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = not dua_sisi

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    sc = 1.0 / max(ubin, 1e-4)
    mp.inputs["Scale"].default_value = (sc, sc, sc)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def _load_tex(p: Path, non_color=False):
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        if clip_uv:
            tex.extension = 'CLIP'
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex

    if diff_path and diff_path.exists():
        tex_d = _load_tex(diff_path, False)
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
        cn = nt.nodes.new("ShaderNodeRGB")
        cn.outputs["Color"].default_value = _srgb_to_lin(tint_hex)
        col_out = cn.outputs["Color"]

    if ao_mix > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.50, 0.50, 0.52, 1.0)
        ramp.color_ramp.elements[1].position = 0.90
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
        tex_r = _load_tex(rough_path, True)
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if norm_path and norm_path.exists():
        tex_n = _load_tex(norm_path, True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = norm_strength
        nt.links.new(tex_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def daftar_material_nano():
    """Daftarkan semua material ke kit.MAT dengan tekstur='_custom' & ubin=1.0 lalu bangun shader PBR."""
    defs = [
        ("NANO_ACP_Putih", "#eaedf0", 0.36, 0.06),
        ("NANO_ACP_Putih_Coping", "#f3f5f7", 0.30, 0.08),
        ("NANO_ACP_Abu_Terang", "#c2c7ce", 0.40, 0.08),
        ("NANO_ACP_Abu_Sedang", "#6e7580", 0.40, 0.10),
        ("NANO_ACP_Abu_Banding", "#66707d", 0.42, 0.10),
        ("NANO_ACP_Abu_Gelap", "#3b4048", 0.42, 0.14),
        ("NANO_ACP_Charcoal", "#24282d", 0.44, 0.16),
        ("NANO_ACP_Biru", "#1b4ba0", 0.30, 0.18),
        ("NANO_Kaca_Ribbon", "#1d2c3b", 0.06, 0.08),
        ("NANO_Kaca_Spine", "#2a699e", 0.05, 0.18),
        ("NANO_Kaca_Lobby", "#b6d2e6", 0.04, 0.04),
        ("NANO_Kaca_Skylight", "#9ec0da", 0.08, 0.15),
        ("NANO_Kaca_Conservatory", "#7aa7c7", 0.05, 0.12),
        ("NANO_Kaca_Balustrade", "#c4dfef", 0.06, 0.06),
        ("NANO_Interior_Gelap", "#0d1117", 0.94, 0.0),
        ("NANO_Ceiling_Akustik", "#ecebe5", 0.86, 0.0),
        ("NANO_Dinding_Interior", "#dcd9d0", 0.84, 0.0),
        ("NANO_Blinds_Cream", "#ded7c9", 0.80, 0.0),
        ("NANO_Blinds_Gray", "#bfc4c9", 0.78, 0.0),
        ("NANO_LED_Office", "#ffe7bd", 0.22, 0.0),
        ("NANO_LED_WallGlow", "#ffebd0", 0.80, 0.0),
        ("NANO_Beacon_Red", "#ff1f1a", 0.18, 0.0),
        ("NANO_Led_Red", "#ff2618", 0.20, 0.0),
        ("NANO_Led_Amber", "#ffab24", 0.20, 0.0),
        ("NANO_Uplight_Warm", "#fff1cf", 0.18, 0.0),
        ("NANO_Wood_Slat", "#94643c", 0.50, 0.0),
        ("NANO_Wood_Dark", "#5e3d23", 0.56, 0.0),
        ("NANO_Beton_Meja", "#b9b7b1", 0.72, 0.0),
        ("NANO_Pendant_Warm", "#ffebd0", 0.20, 0.0),
        ("NANO_Safety_Yellow", "#f0be12", 0.34, 0.10),
        ("NANO_Bike_Yellow", "#f5c400", 0.22, 0.22),
        ("NANO_Rubber_Black", "#1a1c1f", 0.82, 0.0),
        ("NANO_Pipe_Copper", "#b86d42", 0.28, 0.88),
        ("NANO_Pipe_Insul", "#8e949a", 0.68, 0.08),
        ("NANO_Galvanized", "#adb3b9", 0.38, 0.78),
        ("NANO_Cabinet_Gray", "#cfd3d7", 0.36, 0.35),
        ("NANO_Drain_Iron", "#2b2f34", 0.54, 0.72),
        ("NANO_Bollard_Yellow", "#f2c216", 0.36, 0.08),
        ("NANO_Mullion", "#c8cdd4", 0.28, 0.85),
        ("NANO_Stainless", "#d2d7dc", 0.20, 0.94),
        ("NANO_Baja_Putih", "#edf0f4", 0.32, 0.42),
        ("NANO_Baja_Gelap", "#2b3036", 0.42, 0.60),
        ("NANO_PLTS", "#182c58", 0.14, 0.22),
        ("NANO_PLTS_Frame", "#cdd3d9", 0.28, 0.85),
        ("NANO_Atap_Metal", "#e6eaee", 0.34, 0.28),
        ("NANO_Beton_Atap", "#a6abb0", 0.82, 0.0),
        ("NANO_Beton_Curb", "#e3e6e9", 0.72, 0.0),
        ("NANO_Andesit", "#454a50", 0.78, 0.0),
        ("NANO_Travertine", "#d4c3aa", 0.46, 0.0),
        ("NANO_Granit_Step", "#e5e3dc", 0.42, 0.0),
        ("NANO_Marmer_Lobby", "#e6dfd1", 0.18, 0.0),
        ("NANO_Paving_Blvd", "#aba7a0", 0.74, 0.0),
        ("NANO_Paving_Herr", "#9e9c98", 0.76, 0.0),
        ("NANO_Paving_Checker", "#9a9ea4", 0.62, 0.0),
        ("NANO_Paving_Stripe", "#d4c2b0", 0.72, 0.0),
        ("NANO_Terrace_Gelap", "#4b5056", 0.56, 0.04),
        ("NANO_Granit_Tread_Terang", "#edeae2", 0.36, 0.0),
        ("NANO_C60_Text_Light", "#f4f6f8", 0.22, 0.55),
        ("NANO_Kiosk_Putih", "#f2f5f7", 0.32, 0.08),
        ("NANO_Kiosk_Biru", "#1870c8", 0.28, 0.14),
        ("NANO_Aspal", "#2f3338", 0.88, 0.0),
        ("NANO_Marka_Putih", "#ebedf0", 0.78, 0.0),
        ("NANO_Rumput", "#2b6f39", 0.88, 0.0),
        ("NANO_Louver", "#2b3036", 0.46, 0.40),
        ("NANO_AC_Body", "#e4e6e8", 0.44, 0.15),
        ("NANO_AC_Fan", "#1c2026", 0.55, 0.35),
        ("NANO_Toren_Putih", "#eff1f3", 0.34, 0.05),
        ("NANO_LED_Warm", "#fff0cf", 0.18, 0.0),
        ("NANO_Lampu_Globe", "#fffdf6", 0.18, 0.0),
        ("NANO_Pot_Gelap", "#383d44", 0.62, 0.0),
        ("NANO_Tanah", "#3a2d21", 0.94, 0.0),
        ("NANO_Daun_1", "#28612c", 0.58, 0.0),
        ("NANO_Daun_2", "#3e7d38", 0.54, 0.0),
        ("NANO_Annex_Putih", "#eceae2", 0.68, 0.0),
        ("NANO_Annex_Krem", "#d8d4c9", 0.72, 0.0),
        ("NANO_Bollard_Putih", "#eceef0", 0.42, 0.10),
        ("NANO_Sign_Biru", "#1150a8", 0.32, 0.08),
        ("NANO_Tembaga_Gold", "#e8c45e", 0.25, 0.82),
        ("NANO_C60_Silver", "#d9dee4", 0.20, 0.94),
        ("NANO_C60_Text", "#343b44", 0.30, 0.78),
        ("NANO_Putih_Huruf", "#f5f7f9", 0.24, 0.35),
        ("NANO_Biru_Huruf", "#12429c", 0.24, 0.28),
        ("NANO_Rambu_Putih", "#f0f2f4", 0.38, 0.15),
        ("NANO_Rambu_Hitam", "#171a1e", 0.42, 0.15),
        ("NANO_Atap_Service", "#d4d8dc", 0.42, 0.32),
        ("NANO_Kaca_Pergola", "#b9d4e8", 0.14, 0.12),
    ]
    for nm, hx, rgh, met in defs:
        bahan(nm, hx, kasar=rgh, logam=met, tekstur="_custom", ubin=1.0)

    # PBR Bertekstur 2048px/1024px (ubin dalam meter -> Scale = 1/ubin)
    buat_pbr("NANO_ACP_Putih", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", TEX_DIR / "acp_putih_r.png",
             tint_hex="#f7f9fb", norm_strength=0.32, ubin=4.8, ao_mix=0.24, ao_dist=0.75)
    buat_pbr("NANO_ACP_Putih_Coping", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", TEX_DIR / "acp_putih_r.png",
             tint_hex="#ffffff", rough_val=0.30, norm_strength=0.22, ubin=4.8, ao_mix=0.18)
    buat_pbr("NANO_ACP_Abu_Terang", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", TEX_DIR / "acp_putih_r.png",
             tint_hex="#d4d8de", norm_strength=0.34, ubin=4.8, ao_mix=0.26)
    buat_pbr("NANO_ACP_Abu_Sedang", TEX_DIR / "acp_abu_sedang_d.png", TEX_DIR / "acp_abu_sedang_n.png", TEX_DIR / "acp_abu_sedang_r.png",
             tint_hex="#f4f6f9", norm_strength=0.36, ubin=4.8, ao_mix=0.26)
    buat_pbr("NANO_ACP_Abu_Banding", TEX_DIR / "acp_abu_sedang_d.png", TEX_DIR / "acp_abu_sedang_n.png", TEX_DIR / "acp_abu_sedang_r.png",
             tint_hex="#dce2ea", norm_strength=0.38, ubin=4.8, ao_mix=0.28)
    buat_pbr("NANO_ACP_Abu_Gelap", TEX_DIR / "acp_abu_gelap_d.png", TEX_DIR / "acp_abu_gelap_n.png", TEX_DIR / "acp_abu_gelap_r.png",
             tint_hex="#e6eaef", norm_strength=0.38, ubin=4.8, ao_mix=0.28)
    buat_pbr("NANO_ACP_Charcoal", TEX_DIR / "acp_abu_gelap_d.png", TEX_DIR / "acp_abu_gelap_n.png", TEX_DIR / "acp_abu_gelap_r.png",
             tint_hex="#686e77", rough_val=0.45, norm_strength=0.32, ubin=4.0, ao_mix=0.24, dua_sisi=True)
    buat_pbr("NANO_ACP_Biru", TEX_DIR / "acp_biru_unair_d.png", TEX_DIR / "acp_biru_unair_n.png", TEX_DIR / "acp_biru_unair_r.png",
             tint_hex="#eef3ff", coat=0.22, norm_strength=0.30, ubin=4.8, ao_mix=0.22)

    buat_pbr("NANO_Kaca_Ribbon", TEX_DIR / "kaca_ribbon_d.png", TEX_DIR / "kaca_ribbon_n.png", TEX_DIR / "kaca_ribbon_r.png",
             tint_hex="#a6cce8", rough_val=0.06, metallic=0.08, coat=0.75, coat_rough=0.03, norm_strength=0.10, ubin=3.2, alpha_val=0.52, dua_sisi=True)
    buat_pbr("NANO_Kaca_Spine", TEX_DIR / "kaca_spine_biru_d.png", TEX_DIR / "kaca_spine_biru_n.png", TEX_DIR / "kaca_spine_biru_r.png",
             tint_hex="#c8eaff", rough_val=0.05, metallic=0.18, coat=0.85, coat_rough=0.02, norm_strength=0.10, ubin=3.8, alpha_val=0.62, dua_sisi=True)
    buat_pbr("NANO_Kaca_Lobby", tint_hex="#b8d5ea", rough_val=0.04, metallic=0.04, coat=0.85, alpha_val=0.18, dua_sisi=True)
    buat_pbr("NANO_Kaca_Skylight", tint_hex="#9bc0dc", rough_val=0.08, metallic=0.14, coat=0.80, alpha_val=0.44, dua_sisi=True)
    buat_pbr("NANO_Kaca_Conservatory", tint_hex="#7d979f", rough_val=0.05, metallic=0.10, coat=0.85, alpha_val=0.80, dua_sisi=True)
    buat_pbr("NANO_Kaca_Balustrade", tint_hex="#c4dfef", rough_val=0.06, metallic=0.06, coat=0.80, alpha_val=0.38, dua_sisi=True)
    buat_pbr("NANO_Kaca_Pergola", tint_hex="#c6ddef", rough_val=0.12, metallic=0.10, coat=0.55, alpha_val=0.54, dua_sisi=True)

    buat_pbr("NANO_PLTS", TEX_DIR / "panel_surya_plts_d.png", TEX_DIR / "panel_surya_plts_n.png", TEX_DIR / "panel_surya_plts_r.png",
             tint_hex="#ffffff", rough_val=0.14, metallic=0.18, coat=0.80, coat_rough=0.04, norm_strength=0.45, ubin=1.0, dua_sisi=True)
    buat_pbr("NANO_PLTS_Frame", tint_hex="#cfd5dc", rough_val=0.28, metallic=0.85)
    buat_pbr("NANO_Atap_Metal", TEX_DIR / "atap_metal_putih_d.png", TEX_DIR / "atap_metal_putih_n.png", TEX_DIR / "atap_metal_putih_r.png",
             tint_hex="#f6f8fa", norm_strength=0.55, ubin=2.8, ao_mix=0.20, dua_sisi=True)
    buat_pbr("NANO_Atap_Service", TEX_DIR / "atap_metal_putih_d.png", TEX_DIR / "atap_metal_putih_n.png", TEX_DIR / "atap_metal_putih_r.png",
             tint_hex="#d8dce0", norm_strength=0.58, ubin=2.4, ao_mix=0.24, dua_sisi=True)
    buat_pbr("NANO_Beton_Atap", TEX_DIR / "beton_atap_weathered_d.png", TEX_DIR / "beton_atap_weathered_n.png", TEX_DIR / "beton_atap_weathered_r.png",
             tint_hex="#dcdedf", norm_strength=0.48, ubin=8.0, ao_mix=0.28)
    buat_pbr("NANO_Beton_Curb", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", None,
             tint_hex="#eaedf0", rough_val=0.68, norm_strength=0.25, ubin=4.0, ao_mix=0.24)
    buat_pbr("NANO_Andesit", TEX_DIR / "batu_andesit_gelap_d.png", TEX_DIR / "batu_andesit_gelap_n.png", TEX_DIR / "batu_andesit_gelap_r.png",
             tint_hex="#dfe3e8", norm_strength=0.78, ubin=2.2, ao_mix=0.28)
    buat_pbr("NANO_Travertine", TEX_DIR / "travertine_pedestal_d.png", TEX_DIR / "travertine_pedestal_n.png", TEX_DIR / "travertine_pedestal_r.png",
             tint_hex="#f6eee2", coat=0.14, norm_strength=0.50, ubin=1.6, ao_mix=0.20)
    buat_pbr("NANO_Granit_Step", REK_TEX_DIR / "plaza_granit_krem_d.png", REK_TEX_DIR / "plaza_granit_krem_n.png", REK_TEX_DIR / "plaza_granit_krem_r.png",
             tint_hex="#f5f3ee", coat=0.18, norm_strength=0.35, ubin=2.8, ao_mix=0.20)
    buat_pbr("NANO_Marmer_Lobby", TEX_DIR / "marmer_lobby_hex_d.png", TEX_DIR / "marmer_lobby_hex_n.png", TEX_DIR / "marmer_lobby_hex_r.png",
             tint_hex="#ffffff", rough_val=0.16, coat=0.55, coat_rough=0.05, norm_strength=0.28, ubin=2.6)
    buat_pbr("NANO_Paving_Blvd", TEX_DIR / "paving_boulevard_d.png", TEX_DIR / "paving_boulevard_n.png", TEX_DIR / "paving_boulevard_r.png",
             tint_hex="#eceae6", norm_strength=0.55, ubin=5.6, ao_mix=0.18)
    buat_pbr("NANO_Paving_Herr", TEX_DIR / "paving_herringbone_d.png", TEX_DIR / "paving_herringbone_n.png", TEX_DIR / "paving_herringbone_r.png",
             tint_hex="#eceae4", norm_strength=0.58, ubin=3.2, ao_mix=0.20)
    buat_pbr("NANO_Paving_Checker", TEX_DIR / "paving_checker_nano_d.png", TEX_DIR / "paving_checker_nano_n.png", TEX_DIR / "paving_checker_nano_r.png",
             tint_hex="#f4f6f8", norm_strength=0.48, ubin=3.2, ao_mix=0.20)
    buat_pbr("NANO_Paving_Stripe", TEX_DIR / "paving_stripe_warm_d.png", TEX_DIR / "paving_stripe_warm_n.png", TEX_DIR / "paving_stripe_warm_r.png",
             tint_hex="#f8f2ea", norm_strength=0.50, ubin=2.6, ao_mix=0.18)
    buat_pbr("NANO_Terrace_Gelap", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", None,
             tint_hex="#4d5259", rough_val=0.58, norm_strength=0.35, ubin=2.4, ao_mix=0.24)
    buat_pbr("NANO_Granit_Tread_Terang", REK_TEX_DIR / "plaza_granit_krem_d.png", REK_TEX_DIR / "plaza_granit_krem_n.png", REK_TEX_DIR / "plaza_granit_krem_r.png",
             tint_hex="#faf8f2", rough_val=0.36, coat=0.18, norm_strength=0.28, ubin=2.4, ao_mix=0.16)
    buat_pbr("NANO_C60_Text_Light", tint_hex="#f4f6f8", rough_val=0.20, metallic=0.55, coat=0.35)
    buat_pbr("NANO_Kiosk_Putih", tint_hex="#f3f5f8", rough_val=0.32, metallic=0.08, coat=0.18)
    buat_pbr("NANO_Kiosk_Biru", tint_hex="#1870c8", rough_val=0.28, metallic=0.14, coat=0.24)
    buat_pbr("NANO_Rumput", REK_TEX_DIR / "rumput_emerald_d.png", REK_TEX_DIR / "rumput_emerald_n.png", None,
             rough_val=0.88, norm_strength=0.55, ubin=3.2, ao_mix=0.20)
    buat_pbr("NANO_Louver", TEX_DIR / "louver_gelap_d.png", TEX_DIR / "louver_gelap_n.png", TEX_DIR / "louver_gelap_r.png",
             tint_hex="#d4d8dc", rough_val=0.46, metallic=0.42, norm_strength=0.72, ubin=1.5, ao_mix=0.28, dua_sisi=True)

    buat_pbr("NANO_Interior_Gelap", tint_hex="#0c1016", rough_val=0.95)
    buat_pbr("NANO_Mullion", tint_hex="#cfd4db", rough_val=0.26, metallic=0.86)
    buat_pbr("NANO_Stainless", tint_hex="#d8dde2", rough_val=0.18, metallic=0.94)
    buat_pbr("NANO_C60_Silver", tint_hex="#e1e6ec", rough_val=0.18, metallic=0.95, coat=0.20)
    buat_pbr("NANO_C60_Text", tint_hex="#343b44", rough_val=0.28, metallic=0.78, coat=0.25)
    buat_pbr("NANO_Baja_Putih", tint_hex="#eff2f5", rough_val=0.30, metallic=0.45, dua_sisi=True)
    buat_pbr("NANO_Baja_Gelap", tint_hex="#2a2f36", rough_val=0.40, metallic=0.62, dua_sisi=True)
    buat_pbr("NANO_AC_Body", tint_hex="#e5e8eb", rough_val=0.42, metallic=0.15, ao_mix=0.24)
    buat_pbr("NANO_AC_Fan", tint_hex="#181c22", rough_val=0.55, metallic=0.35)
    buat_pbr("NANO_Toren_Putih", tint_hex="#f2f4f6", rough_val=0.30, coat=0.20)
    buat_pbr("NANO_Aspal", TEX_DIR / "asphalt_worn_d.png", TEX_DIR / "asphalt_worn_n.png", TEX_DIR / "asphalt_worn_r.png",
             tint_hex="#ffffff", rough_val=0.86, norm_strength=0.68, ubin=6.5, ao_mix=0.22)
    buat_pbr("NANO_Ceiling_Akustik", tint_hex="#ecebe5", rough_val=0.86, ao_mix=0.18, dua_sisi=True)
    buat_pbr("NANO_Dinding_Interior", tint_hex="#dcd9d0", rough_val=0.84, ao_mix=0.22, dua_sisi=True)
    buat_pbr("NANO_Blinds_Cream", tint_hex="#ded7c9", rough_val=0.80, dua_sisi=True)
    buat_pbr("NANO_Blinds_Gray", tint_hex="#bfc4c9", rough_val=0.78, dua_sisi=True)
    buat_pbr("NANO_LED_Office", tint_hex="#ffe7bd", rough_val=0.20, emission_hex="#ffe7bd", emission_strength=2.0)
    buat_pbr("NANO_LED_WallGlow", tint_hex="#ffebd0", rough_val=0.80, emission_hex="#ffdfb0", emission_strength=0.68, dua_sisi=True)
    buat_pbr("NANO_Beacon_Red", tint_hex="#ff1f1a", rough_val=0.18, emission_hex="#ff2a1a", emission_strength=8.5)
    buat_pbr("NANO_Led_Red", tint_hex="#ff2618", rough_val=0.20, emission_hex="#ff2a1a", emission_strength=3.5)
    buat_pbr("NANO_Led_Amber", tint_hex="#ffab24", rough_val=0.20, emission_hex="#ffaa22", emission_strength=3.2)
    buat_pbr("NANO_Uplight_Warm", tint_hex="#fff1cf", rough_val=0.18, emission_hex="#ffe4b0", emission_strength=4.5)
    buat_pbr("NANO_Wood_Slat", tint_hex="#94643c", rough_val=0.50, coat=0.10, ao_mix=0.20)
    buat_pbr("NANO_Wood_Dark", tint_hex="#5e3d23", rough_val=0.56, ao_mix=0.22)
    buat_pbr("NANO_Beton_Meja", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", None,
             tint_hex="#bab8b2", rough_val=0.72, norm_strength=0.22, ubin=2.4, ao_mix=0.22)
    buat_pbr("NANO_Pendant_Warm", tint_hex="#ffebd0", rough_val=0.18, emission_hex="#ffd58f", emission_strength=5.8)
    buat_pbr("NANO_Safety_Yellow", tint_hex="#f0be12", rough_val=0.34, metallic=0.10, coat=0.18)
    buat_pbr("NANO_Bike_Yellow", tint_hex="#f5c400", rough_val=0.22, metallic=0.22, coat=0.65, coat_rough=0.06)
    buat_pbr("NANO_Rubber_Black", tint_hex="#1a1c1f", rough_val=0.82)
    buat_pbr("NANO_Pipe_Copper", tint_hex="#b86d42", rough_val=0.28, metallic=0.88)
    buat_pbr("NANO_Pipe_Insul", tint_hex="#8e949a", rough_val=0.68, metallic=0.08)
    buat_pbr("NANO_Galvanized", tint_hex="#adb3b9", rough_val=0.38, metallic=0.78, ao_mix=0.20, dua_sisi=True)
    buat_pbr("NANO_Cabinet_Gray", tint_hex="#cfd3d7", rough_val=0.36, metallic=0.35, ao_mix=0.22)
    buat_pbr("NANO_Drain_Iron", tint_hex="#2b2f34", rough_val=0.54, metallic=0.72)
    buat_pbr("NANO_Bollard_Yellow", tint_hex="#f2c216", rough_val=0.36, metallic=0.08)
    buat_pbr("NANO_Marka_Putih", tint_hex="#f0f2f4", rough_val=0.78)
    buat_pbr("NANO_LED_Warm", tint_hex="#fff0cf", rough_val=0.18, emission_hex="#ffe1a8", emission_strength=4.5)
    buat_pbr("NANO_Lampu_Globe", tint_hex="#fffdf6", rough_val=0.16, emission_hex="#fff3d8", emission_strength=1.6)
    buat_pbr("NANO_Pot_Gelap", tint_hex="#383d45", rough_val=0.58, ao_mix=0.28)
    buat_pbr("NANO_Tanah", tint_hex="#3a2d20", rough_val=0.95)
    buat_pbr("NANO_Daun_1", tint_hex="#28632d", rough_val=0.56, dua_sisi=True)
    buat_pbr("NANO_Daun_2", tint_hex="#3f7f38", rough_val=0.54, dua_sisi=True)
    buat_pbr("NANO_Annex_Putih", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", None,
             tint_hex="#f5f1e6", rough_val=0.66, norm_strength=0.28, ubin=5.0, ao_mix=0.24)
    buat_pbr("NANO_Annex_Krem", TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", None,
             tint_hex="#ded8ca", rough_val=0.72, norm_strength=0.30, ubin=5.0, ao_mix=0.26)
    buat_pbr("NANO_Bollard_Putih", tint_hex="#edf0f2", rough_val=0.40, metallic=0.12)
    buat_pbr("NANO_Sign_Biru", tint_hex="#0e54b5", rough_val=0.28, coat=0.22)
    buat_pbr("NANO_Tembaga_Gold", tint_hex="#e8c35c", rough_val=0.24, metallic=0.82)
    buat_pbr("NANO_Putih_Huruf", tint_hex="#f6f8fa", rough_val=0.22, metallic=0.30, coat=0.25)
    buat_pbr("NANO_Biru_Huruf", tint_hex="#1346a4", rough_val=0.22, metallic=0.25, coat=0.30)
    buat_pbr("NANO_Rambu_Putih", tint_hex="#f2f4f6", rough_val=0.38, metallic=0.10)
    buat_pbr("NANO_Rambu_Hitam", tint_hex="#16191d", rough_val=0.42, metallic=0.12)

    # Material UV emblem & RGBA decals
    buat_pbr("NANO_Emblem_Pylon", TEX_DIR / "emblem_nano_pylon.png", rough_val=0.26, coat=0.25,
             ubin=1.0, clip_uv=True, dua_sisi=True)
    buat_pbr("NANO_Emblem_Circle", TEX_DIR / "emblem_unair_circle.png", rough_val=0.24, coat=0.20,
             ubin=1.0, alpha_from_tex=True, clip_uv=True, dua_sisi=True)


# ------------------------------------------------------------------ HELPER GEOMETRI & OUTLINER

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


def _tengah_kaca_selatan(g: Geo, g_micro: Geo, g_in: Geo, xw: float):
    """Bagian tengah sisi selatan: dinding kaca, 4 sirip biru, 1 pilar gelap (video 2024 `19_vid1_2024_acc_elevated_profile`)."""
    z0, z1, xg = ZP + 1.00, Z_BEAM0, xw - 0.30
    g_in.balok((xw - 1.90, -7.86, z0), (xw - 1.80, 7.86, z1), "NANO_Dinding_Interior")
    g.balok((xg - 0.05, -7.86, z0), (xg, 7.86, z1), "NANO_Kaca_Spine")
    for fl in range(N_TYP + 1):
        zf = Z_L2 + fl * H_TYP
        if zf < z1 - 0.1:
            g_in.balok((xw - 1.82, -7.84, zf - 0.16), (xg - 0.12, 7.84, zf + 0.08), "NANO_ACP_Abu_Terang")
        for zz in (zf, zf + 0.5 * H_TYP):
            if zz < z1 - 0.1:
                g_micro.balok((xg, -7.86, zz - 0.04), (xg + 0.07, 7.86, zz + 0.04), "NANO_Mullion")
    # Tangga di balik kaca, terlihat di kedua ujung
    for s in (-1, 1):
        for fl in range(N_TYP):
            zf, h2 = Z_L2 + fl * H_TYP, 0.5 * H_TYP
            for ya, yb, za, dx in ((5.1, 7.5, zf, 1.35), (7.5, 5.1, zf + h2, 0.75)):
                g_in.batang((xw - dx, s * ya, za), (xw - dx, s * yb, za + h2), 0.50, 0.14, "NANO_Beton_Curb")
                g_micro.batang((xw - dx + 0.24, s * ya, za + 0.95), (xw - dx + 0.24, s * yb, za + h2 + 0.95), 0.05, 0.05, "NANO_Stainless")
    for yc, hw in ((-4.23, 0.57), (-2.32, 0.52), (2.32, 0.52), (4.23, 0.57)):
        g.balok((xg - 0.02, yc - hw, 0.00), (xw + 0.45, yc + hw, z1 + 0.05), "NANO_ACP_Biru")
    g.balok((xg - 0.02, -0.87, 0.00), (xw + 0.20, 0.87, z1), "NANO_ACP_Charcoal")


def _lantai_mundur(g: Geo, g_micro: Geo):
    """Lantai mundur setinggi 6,4 m di atas attic. Selatan: 5 panel kaca + dinding polos (dari foto).
    Barat, utara, timur: belum ada foto dekat, dibuat dinding polos."""
    poly = persegi(-SB_X, SB_Y0, SB_X, SB_Y1)
    za, h = Z_TERAS, Z_SB - Z_TERAS
    for i, m in enumerate(muka_semua(g, DETAIL, poly, za)):
        lub = []
        if i == 1:
            u0 = -21.10 - SB_Y0
            lub = [(u0 + 4.20 * k, u0 + 4.20 * k + 3.75, 0.55, h - 0.95) for k in range(5)]
            lub.append((26.6, 27.3, 1.20, 1.90))
        m.dinding(lub, 0.0, h, "NANO_ACP_Putih", d=0.32)
        for ua, ub, va, vb in lub:
            m.balok(ua, ub, va, vb, -0.24, -0.18, "NANO_Kaca_Conservatory" if ub - ua > 1 else "NANO_Interior_Gelap")
            if ub - ua > 1:
                for vv in (va + 0.03, vb - 0.03):
                    m.balok(ua, ub, vv - 0.03, vv + 0.03, -0.18, -0.10, "NANO_Mullion")
        m.balok(0.0, m.L, h - 0.78, h - 0.72, 0.0, 0.03, "NANO_ACP_Abu_Sedang")
        if i == 1:
            # Selubung saluran udara di ujung timur dinding polos
            m.balok(28.7, 36.5, 1.0, 3.7, 0.0, 0.70, "NANO_ACP_Abu_Terang")
    # Sekat belakang dan lantai ruang kaca, supaya tidak tembus pandang ke rongga kosong
    g.balok((14.0, -21.6, za), (14.3, 0.0, Z_SB - 0.30), "NANO_ACP_Putih")
    for yy in (-21.6, -0.1):
        g.balok((14.0, yy, za), (SB_X - 0.30, yy + 0.1, Z_SB - 0.30), "NANO_ACP_Putih")
    g.lempeng(persegi(-SB_X + 0.05, SB_Y0 + 0.05, SB_X - 0.05, SB_Y1 - 0.05), Z_SB - 0.30, Z_SB, "NANO_Beton_Atap", mat_sisi="NANO_ACP_Putih")
    parapet(g, poly, Z_SB, 0.45, "NANO_ACP_Putih", tebal=0.40, mat_topi="NANO_ACP_Putih_Coping")
    # Dinding pemisah dak AC dan atap surya (terlihat di satelit)
    g.balok((-SB_X + 0.4, 7.05, Z_SB), (SB_X - 0.4, 7.30, Z_SB + 0.80), "NANO_ACP_Putih")


def uv_quad_object(nama: str, induk, bl, br, tr, tl, mat_name: str, coll=None,
                   uvs=((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
    """Buat quad ber-UV [0..1] eksak dari sudut bottom-left, bottom-right, top-right, top-left."""
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v = [bm.verts.new(p) for p in (bl, br, tr, tl)]
    f = bm.faces.new(v)
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mat_name])
    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    (coll if coll is not None else bpy.context.scene.collection).objects.link(ob)
    return ob


def semak_daun_3d(g: Geo, pos, rx=0.42, ry=0.42, tinggi=0.45, n_leaf=52, seed=1):
    rng = np.random.default_rng(seed)
    cx, cy, cz = pos
    for i in range(n_leaf):
        th = rng.uniform(0, 2 * math.pi)
        u = (i / max(n_leaf - 1, 1)) ** 0.72
        rr = u * rng.uniform(0.65, 1.02)
        h_env = math.sqrt(max(0.05, 1.0 - min(rr, 0.99) ** 2))
        lx = cx + math.cos(th) * rx * rr * 0.85
        ly = cy + math.sin(th) * ry * rr * 0.85
        lz = cz + (0.14 + 0.86 * h_env * rng.uniform(0.55, 1.02)) * tinggi
        w = rng.uniform(0.11, 0.19)
        g.kotak(
            (lx, ly, lz), (w, w * 0.58, 0.018),
            "NANO_Daun_1" if i % 2 == 0 else "NANO_Daun_2",
            R=(rng.uniform(-42, 42), rng.uniform(-42, 42), math.degrees(th)),
        )


def instance_glb_prop(glb_path: Path, induk, placements, coll=None):
    if not glb_path.exists():
        print(f"[WARN] Prop GLB tidak ditemukan: {glb_path}")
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
    # Optimasi polycount daun pohon_peneduh_detail.glb (DECIMATE COLLAPSE 0.30 + hapus loose verts sebelum instancing!)
    if "pohon_peneduh" in glb_path.stem.lower():
        for o in mesh_obs:
            if "tajuk" in o.name.lower() or "tajuk" in o.data.name.lower():
                mod = o.modifiers.new("OptDecimate", 'DECIMATE')
                mod.decimate_type = 'COLLAPSE'
                mod.ratio = 0.30
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                me_dec = bpy.data.meshes.new_from_object(
                    o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg
                )
                bm_c = bmesh.new()
                bm_c.from_mesh(me_dec)
                loose_v = [v for v in bm_c.verts if not v.link_faces]
                if loose_v:
                    bmesh.ops.delete(bm_c, geom=loose_v, context='VERTS')
                    bm_c.to_mesh(me_dec)
                bm_c.free()
                old_me = o.data
                me_dec.name = f"{old_me.name}_Opt"
                o.data = me_dec
                o.modifiers.remove(mod)
                if old_me.users == 0:
                    bpy.data.meshes.remove(old_me)
    templates = [(o.data, o.matrix_world.copy()) for o in mesh_obs]
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    target_coll = coll if coll is not None else bpy.context.scene.collection
    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for m_i, (me, rel_m) in enumerate(templates):
            ob = bpy.data.objects.new(f"{glb_path.stem}_{idx:02d}_{m_i}", me)
            ob.matrix_world = root_m @ rel_m
            ob.parent = induk
            target_coll.objects.link(ob)


def tambah_ribbon_window(g: Geo, face: str, wall_pos: float, u0: float, u1: float, z0: float, z1: float,
                         n_panes: int, recess: float = 0.28, is_tall_l1: bool = False,
                         g_micro: Geo = None, rng_occ=None, awning_panes=None, g_int: Geo = None):
    """
    Jendela pita recessed (-0.28 m) dengan RONGGA INTERIOR 1.50 m NYATA:
      - Plafon akustik putih matte + panel LED linear kantor hangat (~45% menyala via seeded RNG)
      - Dinding belakang & sekat pembatas vertikal antar ruang + roller blind krem/abu-abu acak
      - Kaca arsitektural transparan reflektif + drip sill aluminium anodized + mullion/transom
      - Opsional awning upper sash terbuka miring 18° ke luar tanpa clipping!
    face: '-Y' (West), '+Y' (East), '-X' (North), '+X' (South)
    """
    sign_n = -1.0 if face in ('-Y', '-X') else 1.0
    along_x = face in ('-Y', '+Y')
    span = u1 - u0
    h = z1 - z0
    uc = 0.5 * (u0 + u1)
    zc = 0.5 * (z0 + z1)
    room_depth = 1.50
    gm = g_micro if g_micro is not None else g
    gi = g_int if g_int is not None else g

    if along_x:
        n_out = np.array([0.0, sign_n, 0.0], float)
        t_u = np.array([1.0, 0.0, 0.0], float)
    else:
        n_out = np.array([sign_n, 0.0, 0.0], float)
        t_u = np.array([0.0, 1.0, 0.0], float)

    def _pt(u_c, d_out, z_c):
        pos_n = wall_pos + sign_n * d_out
        return np.array([u_c, pos_n, z_c], float) if along_x else np.array([pos_n, u_c, z_c], float)

    def _box(u_c, d_out, z_c, w_u, w_d, w_z, mat, target=g):
        pos_n = wall_pos + sign_n * d_out
        if along_x:
            target.kotak((u_c, pos_n, z_c), (w_u, w_d, w_z), mat)
        else:
            target.kotak((pos_n, u_c, z_c), (w_d, w_u, w_z), mat)

    # 1. Rongga interior 1.50 m di belakang kaca (-recess .. -recess - room_depth) -> masuk g_int (08_Interior_...)!
    d_back = -(recess + room_depth)
    d_mid = -(recess + room_depth * 0.5)
    # Lantai interior (di bawah sill) + plafon akustik matte off-white (di atas head)
    _box(uc, d_mid, z0 + 0.015, span + 0.04, room_depth + 0.08, 0.05, "NANO_Dinding_Interior", target=gi)
    _box(uc, d_mid, z1 - 0.015, span + 0.04, room_depth + 0.08, 0.05, "NANO_Ceiling_Akustik", target=gi)
    # Dinding belakang ruang + sekat samping kiri/kanan
    _box(uc, d_back - 0.03, zc, span + 0.04, 0.06, h + 0.04, "NANO_Dinding_Interior", target=gi)
    _box(u0 + 0.02, d_mid, zc, 0.06, room_depth + 0.08, h + 0.04, "NANO_Dinding_Interior", target=gi)
    _box(u1 - 0.02, d_mid, zc, 0.06, room_depth + 0.08, h + 0.04, "NANO_Dinding_Interior", target=gi)

    # Sekat vertikal internal & pencahayaan LED hangat per sub-ruang (~45% menyala!)
    n_rooms = 1 if n_panes <= 3 else 2
    for r_i in range(n_rooms):
        ru0 = u0 + span * (r_i / n_rooms)
        ru1 = u0 + span * ((r_i + 1) / n_rooms)
        ruc = 0.5 * (ru0 + ru1)
        rspan = ru1 - ru0
        if r_i > 0:
            _box(ru0, d_mid, zc, 0.08, room_depth + 0.02, h + 0.02, "NANO_Dinding_Interior", target=gi)
        is_lit = (rng_occ.random() < 0.45) if rng_occ is not None else False
        if is_lit:
            # 2 panel troffer LED linear kantor hangat lebar di plafon akustik (terbaca jelas dari sudut jalan!)
            for d_led in (-(recess + 0.36), -(recess + 0.94)):
                _box(ruc, d_led, z1 - 0.048, max(0.65, rspan - 0.42), 0.38, 0.032, "NANO_LED_Office", target=gm)
            # Dinding belakang hangat lembut (simulasi bounce cahaya lampu kantor ~45% terisi!)
            _box(ruc, d_back + 0.02, zc, max(0.45, rspan - 0.12), 0.025, h - 0.10, "NANO_LED_WallGlow", target=gm)

    # 2. Roller blinds krem/abu-abu acak + hem bar aluminium di belakang kaca (-recess - 0.11)
    awning_set = set(awning_panes or ())
    pw = span / n_panes
    for k in range(n_panes):
        if rng_occ is None:
            continue
        blind_frac = float(rng_occ.choice([0.0, 0.0, 0.22, 0.38, 0.52, 0.68]))
        if blind_frac <= 0.0 or k in awning_set:
            continue
        pk_c = u0 + (k + 0.5) * pw
        b_h = (h - 0.12) * blind_frac
        b_zc = z1 - 0.06 - b_h * 0.5
        b_mat = "NANO_Blinds_Cream" if (rng_occ.random() < 0.65) else "NANO_Blinds_Gray"
        _box(pk_c, -(recess + 0.11), b_zc, pw - 0.10, 0.018, b_h, b_mat, target=gm)
        _box(pk_c, -(recess + 0.11), z1 - 0.06 - b_h, pw - 0.09, 0.028, 0.032, "NANO_Mullion", target=gm)

    # 3. Kaca pita arsitektural (skip slot kaca atas untuk awning sash yang terbuka miring)
    zt = z0 + h * (0.72 if is_tall_l1 else 0.65)
    if awning_set and not is_tall_l1:
        # Kaca bawah penuh
        _box(uc, -recess, 0.5 * (z0 + 0.04 + zt), span - 0.04, 0.028, (zt - z0 - 0.04), "NANO_Kaca_Ribbon")
        # Kaca atas per pane (yang bukan awning tertutup normal; yang awning dimiringkan 18° ke luar!)
        for k in range(n_panes):
            pk_c = u0 + (k + 0.5) * pw
            h_up = (z1 - 0.04) - zt
            if k not in awning_set:
                _box(pk_c, -recess, 0.5 * (zt + z1 - 0.04), pw - 0.06, 0.028, h_up, "NANO_Kaca_Ribbon")
            else:
                # Awning upper sash hinged at top edge tilted 18° OUTWARD!
                w_s = pw - 0.11
                h_s = h_up - 0.06
                ang = math.radians(18.0)
                d_sash = np.array([0.0, 0.0, -math.cos(ang)]) + n_out * math.sin(ang)
                n_sash = n_out * math.cos(ang) + np.array([0.0, 0.0, math.sin(ang)])
                p_top_l = _pt(pk_c - w_s * 0.5, -recess + 0.025, z1 - 0.07)
                p_top_r = _pt(pk_c + w_s * 0.5, -recess + 0.025, z1 - 0.07)
                p_bot_l = p_top_l + d_sash * h_s
                p_bot_r = p_top_r + d_sash * h_s
                # 4-sided sash frame
                g.batang(p_top_l, p_top_r, 0.042, 0.045, "NANO_Mullion", atas=n_sash)
                g.batang(p_bot_l, p_bot_r, 0.042, 0.045, "NANO_Mullion", atas=n_sash)
                g.batang(p_top_l, p_bot_l, 0.042, 0.045, "NANO_Mullion", atas=n_sash)
                g.batang(p_top_r, p_bot_r, 0.042, 0.045, "NANO_Mullion", atas=n_sash)
                # Glass pane inside tilted sash (pastikan determinant R_sash = +1 di keempat fasad!)
                p_ctr = 0.25 * (p_top_l + p_top_r + p_bot_l + p_bot_r)
                x_ax = np.cross(n_sash, -d_sash)
                x_ax /= max(np.linalg.norm(x_ax), 1e-9)
                R_sash = np.column_stack([x_ax, n_sash, -d_sash])
                g.kotak(p_ctr, (w_s - 0.04, 0.020, h_s - 0.04), "NANO_Kaca_Ribbon", R=R_sash)
                # Dual stainless side friction-stay arms linking sash bottom side to jamb
                for s_side, pt_b in [(-1.0, p_bot_l), (1.0, p_bot_r)]:
                    j_anchor = _pt(pk_c + s_side * (w_s * 0.5 + 0.015), -recess + 0.02, zt + 0.08)
                    s_anchor = pt_b - d_sash * 0.08
                    gm.batang(j_anchor, s_anchor, 0.018, 0.018, "NANO_Stainless")
    else:
        _box(uc, -recess, zc, span - 0.04, 0.028, h - 0.04, "NANO_Kaca_Ribbon")

    # 4. Sill, head, jamb perimeter mullions + anodized aluminum protruding drip sill!
    _box(uc, -recess * 0.5, z0 + 0.04, span, recess + 0.04, 0.08, "NANO_Mullion")
    _box(uc, 0.032, z0 + 0.008, span + 0.08, 0.095, 0.028, "NANO_Stainless")  # anodized drip sill proud of wall!
    _box(uc, -recess * 0.5, z1 - 0.04, span, recess + 0.04, 0.08, "NANO_Mullion")
    _box(u0 + 0.035, -recess * 0.5, zc, 0.07, recess + 0.04, h, "NANO_Mullion")
    _box(u1 - 0.035, -recess * 0.5, zc, 0.07, recess + 0.04, h, "NANO_Mullion")

    # Mullion vertikal antar pane
    for k in range(1, n_panes):
        uk = u0 + span * (k / n_panes)
        _box(uk, -recess + 0.04, zc, 0.07, 0.11, h, "NANO_Mullion")

    # Transom horizontal
    _box(uc, -recess + 0.04, zt, span, 0.11, 0.075 if is_tall_l1 else 0.065, "NANO_Mullion")

    # Reveal spandrel samping tipis (putih ACP)
    _box(uc, -recess * 0.45, z0 + 0.005, span, recess, 0.02, "NANO_ACP_Putih")
    _box(uc, -recess * 0.45, z1 - 0.005, span, recess, 0.02, "NANO_ACP_Putih")


def tambah_buckyball_c60(g: Geo, center, R: float = 0.92, bar_w: float = 0.022, bar_d: float = 0.032,
                         inner_ratio: float = 0.84, mat: str = "NANO_C60_Silver",
                         add_hubs: bool = False, hub_r: float = 0.036, g_micro: Geo = None):
    """
    Truncated Icosahedron (Fullerene C60) analitis eksak:
      60 vertex, 90 sisi, 12 pentagon, 20 hexagon.
      Setiap wajah dibangun dengan DOUBLE CONCENTRIC 3D SQUARE-SECTION RING FRAMES + radial struts
      + opsional 60 machined stainless corner joint hubs!
    """
    cx, cy, cz = center
    phi = (1.0 + math.sqrt(5.0)) * 0.5
    raw = []

    def _add_even_perms(triple):
        a, b, c = triple
        for sa in (-1, 1) if a != 0 else (1,):
            for sb in (-1, 1) if b != 0 else (1,):
                for sc in (-1, 1) if c != 0 else (1,):
                    x, y, z = sa * a, sb * b, sc * c
                    raw.append((x, y, z))
                    raw.append((y, z, x))
                    raw.append((z, x, y))

    _add_even_perms((0.0, 1.0, 3.0 * phi))
    _add_even_perms((1.0, 2.0 + phi, 2.0 * phi))
    _add_even_perms((2.0, 1.0 + 2.0 * phi, phi))

    # Deduplicate & normalize to radius R
    uniq = []
    for p in raw:
        v = np.array(p, float)
        if not any(np.linalg.norm(v - q) < 1e-5 for q in uniq):
            uniq.append(v)
    verts = np.array(uniq, float)
    assert len(verts) == 60, f"Expected 60 C60 verts, got {len(verts)}"
    verts = verts / np.linalg.norm(verts[0]) * R

    # Build adjacency by shortest edge distance
    dmat = np.linalg.norm(verts[:, None, :] - verts[None, :, :], axis=-1)
    np.fill_diagonal(dmat, np.inf)
    d_min = dmat.min()
    adj = [list(np.where(dmat[i] < d_min * 1.08)[0]) for i in range(60)]
    assert all(len(nb) == 3 for nb in adj), "C60 vertices must all have degree 3!"

    def _next_ccw(prev_i, curr_i):
        n_out = verts[curr_i] / np.linalg.norm(verts[curr_i])
        d_in = verts[prev_i] - verts[curr_i]
        d_in = d_in - np.dot(d_in, n_out) * n_out
        e1 = d_in / np.linalg.norm(d_in)
        e2 = np.cross(n_out, e1)
        best, best_ang = None, 10.0
        for nxt in adj[curr_i]:
            if nxt == prev_i:
                continue
            d_o = verts[nxt] - verts[curr_i]
            d_o = d_o - np.dot(d_o, n_out) * n_out
            ang = math.atan2(np.dot(d_o, e2), np.dot(d_o, e1)) % math.tau
            if ang < best_ang:
                best_ang = ang
                best = nxt
        return best

    faces_seen = set()
    pentagons, hexagons = [], []
    for i in range(60):
        for j in adj[i]:
            cyc = [i, j]
            while True:
                nxt = _next_ccw(cyc[-2], cyc[-1])
                if nxt == cyc[0]:
                    break
                if nxt in cyc or len(cyc) > 7:
                    cyc = None
                    break
                cyc.append(nxt)
            if cyc and len(cyc) in (5, 6):
                key = tuple(sorted(cyc))
                if key not in faces_seen:
                    faces_seen.add(key)
                    if len(cyc) == 5:
                        pentagons.append(cyc)
                    else:
                        hexagons.append(cyc)

    assert len(pentagons) == 12 and len(hexagons) == 20, f"C60 topology mismatch: {len(pentagons)}P, {len(hexagons)}H"

    ctr = np.array([cx, cy, cz], float)
    for cyc in pentagons + hexagons:
        pts = verts[cyc]
        fc = pts.mean(axis=0)
        nrm = fc / np.linalg.norm(fc)
        outer = fc + (pts - fc) * 0.945
        inner = fc + (pts - fc) * (0.945 * inner_ratio)
        m = len(cyc)
        for k in range(m):
            a_o, b_o = outer[k] + ctr, outer[(k + 1) % m] + ctr
            a_i, b_i = inner[k] + ctr, inner[(k + 1) % m] + ctr
            g.batang(a_o, b_o, bar_w, bar_d, mat, atas=nrm)
            g.batang(a_i, b_i, bar_w * 0.85, bar_d * 0.82, mat, atas=nrm)
            g.batang(a_o, a_i, bar_w * 0.78, bar_d * 0.75, mat, atas=nrm)

    if add_hubs:
        gm = g_micro if g_micro is not None else g
        for v in verts:
            n_v = v / np.linalg.norm(v)
            p_hub = v * 0.985 + ctr
            # Machined cylindrical stainless boss + center cap linking the 3 meeting face corners!
            gm.silinder(p_hub - n_v * (hub_r * 0.78), p_hub + n_v * (hub_r * 0.62), hub_r, "NANO_Stainless", 10)
            gm.silinder(p_hub + n_v * (hub_r * 0.56), p_hub + n_v * (hub_r * 0.82), hub_r * 0.52, "NANO_C60_Text", 8)
            for nb in adj[int(np.argmin(np.linalg.norm(verts - v, axis=1)))]:
                dv = verts[nb] - v
                dv = dv / np.linalg.norm(dv)
                gm.silinder(p_hub, p_hub + dv * (hub_r * 1.15), hub_r * 0.36, "NANO_Stainless", 6)


def tambah_unit_vrv(g: Geo, cx, cy, z0, rot_deg=0.0, g_micro: Geo = None, blade_rot: float = 0.0):
    """Detail unit AC VRV outdoor (~1.25 x 0.76 x 1.38 m) + pad + side louver ribs + recessed fan shrouds & 3-blade rotors."""
    R = (0, 0, rot_deg)
    rm = kit.putar(0, 0, rot_deg)
    gm = g_micro if g_micro is not None else g
    # Pad beton + karet anti-vibrasi
    g.kotak((cx, cy, z0 + 0.05), (1.32, 0.84, 0.10), "NANO_Beton_Curb", R=R)
    # Body utama (berhenti tepat di 1.34 supaya fan shroud recessed terlihat jelas!)
    g.kotak((cx, cy, z0 + 0.72), (1.20, 0.72, 1.24), "NANO_AC_Body", R=R)
    # Panel collar atas mengelilingi fan cavity
    g.kotak((cx, cy, z0 + 1.36), (1.22, 0.74, 0.055), "NANO_AC_Body", R=R)
    # Strip louver depan & belakang
    for sgn in (-1, 1):
        off = rm @ np.array([0.0, sgn * 0.365, 0.0])
        g.kotak((cx + off[0], cy + off[1], z0 + 0.72), (1.06, 0.025, 0.96), "NANO_Louver", R=R)
    # Side horizontal louver ribs pada kedua sisi sempit
    for s_side in (-1, 1):
        off_s = rm @ np.array([s_side * 0.608, 0.0, 0.0])
        for rz in np.linspace(z0 + 0.36, z0 + 1.12, 5):
            gm.kotak((cx + off_s[0], cy + off_s[1], rz), (0.022, 0.56, 0.032), "NANO_Louver", R=R)
    # Dual recessed 3D circular fan shrouds + 3-blade dark fan rotors + cross guard!
    for f_idx, fx in enumerate((-0.30, 0.30)):
        off = rm @ np.array([fx, 0.0, 0.0])
        fcx, fcy = cx + off[0], cy + off[1]
        # Dark recessed interior cavity cylinder + raised lip ring
        g.silinder((fcx, fcy, z0 + 1.375), (fcx, fcy, z0 + 1.402), 0.255, "NANO_Interior_Gelap", 16)
        g.silinder((fcx, fcy, z0 + 1.388), (fcx, fcy, z0 + 1.452), 0.262, "NANO_AC_Body", 16, tutup=False)
        g.silinder((fcx, fcy, z0 + 1.388), (fcx, fcy, z0 + 1.450), 0.242, "NANO_AC_Fan", 16, tutup=False)
        # Central fan hub
        gm.silinder((fcx, fcy, z0 + 1.395), (fcx, fcy, z0 + 1.438), 0.056, "NANO_AC_Fan", 10)
        # 3-blade dark rotor pitched inside shroud
        base_a = blade_rot + f_idx * 55.0
        for b_i in range(3):
            ang = base_a + b_i * 120.0
            rad_a = math.radians(ang)
            b_dir = rm @ np.array([math.cos(rad_a) * 0.135, math.sin(rad_a) * 0.135, 0.0])
            gm.kotak((fcx + b_dir[0], fcy + b_dir[1], z0 + 1.416),
                     (0.185, 0.068, 0.012), "NANO_AC_Fan", R=(14.0, 0.0, rot_deg + ang))
        # Slender protective cross grille bars over shroud
        for g_ang in (0.0, 90.0):
            gm.kotak((fcx, fcy, z0 + 1.452), (0.48, 0.012, 0.012), "NANO_Baja_Gelap", R=(0.0, 0.0, rot_deg + g_ang))


def tambah_drain_grate(g: Geo, cx, cy, z_top, sx=0.95, sy=0.42, rot_deg=0.0):
    """Grate drainase air hujan besi cor di tepi kanstin jalan."""
    R = (0, 0, rot_deg)
    rm = kit.putar(0, 0, rot_deg)
    g.kotak((cx, cy, z_top + 0.006), (sx + 0.08, sy + 0.08, 0.016), "NANO_Drain_Iron", R=R)
    g.kotak((cx, cy, z_top + 0.010), (sx, sy, 0.012), "NANO_Interior_Gelap", R=R)
    n_bars = 9
    for k in range(n_bars):
        ox = -sx * 0.44 + k * (sx * 0.88 / max(n_bars - 1, 1))
        off = rm @ np.array([ox, 0.0, 0.0])
        g.kotak((cx + off[0], cy + off[1], z_top + 0.016), (0.030, sy - 0.02, 0.014), "NANO_Drain_Iron", R=R)


def tambah_jendela_framed_annex(g: Geo, face: str, wall_pos: float, u_center: float, z_center: float,
                                width: float, height: float, n_panes: int = 4):
    """Jendela gedung Annex berbingkai dalam + backing gelap + mullion/transom + drip sill (ZERO z-fighting!)."""
    sgn = -1.0 if face in ('-X', '-Y') else 1.0
    along_y = face in ('-X', '+X')
    def _bx(du, dn, dz, wu, wd, wz, mat):
        pos_n = wall_pos + sgn * dn
        if along_y:
            g.kotak((pos_n, u_center + du, z_center + dz), (wd, wu, wz), mat)
        else:
            g.kotak((u_center + du, pos_n, z_center + dz), (wu, wd, wz), mat)

    _bx(0.0, 0.015, 0.0, width - 0.04, 0.03, height - 0.04, "NANO_Interior_Gelap")
    _bx(0.0, 0.055, 0.0, width - 0.06, 0.025, height - 0.06, "NANO_Kaca_Ribbon")
    # 4-sided hollow mullion frame + drip sill
    _bx(0.0, 0.06, height * 0.5 - 0.035, width, 0.14, 0.08, "NANO_Mullion")
    _bx(0.0, 0.08, -height * 0.5 + 0.035, width + 0.08, 0.18, 0.08, "NANO_Mullion")
    _bx(-width * 0.5 + 0.04, 0.06, 0.0, 0.08, 0.14, height, "NANO_Mullion")
    _bx(width * 0.5 - 0.04, 0.06, 0.0, 0.08, 0.14, height, "NANO_Mullion")
    for k in range(1, n_panes):
        du = -width * 0.5 + width * (k / n_panes)
        _bx(du, 0.072, 0.0, 0.065, 0.10, height, "NANO_Mullion")
    _bx(0.0, 0.072, height * 0.22, width, 0.10, 0.06, "NANO_Mullion")


def tambah_combiner_cabinet(g: Geo, cx, cy, z0, rot_deg=0.0):
    """Kabinet combiner/inverter PV abu-abu di atas rangka baja Unistrut galvanis + LED status + handle DC."""
    R = (0, 0, rot_deg)
    rm = kit.putar(0, 0, rot_deg)
    # Rangka kaki Unistrut galvanis
    for lx in (-0.42, 0.42):
        off = rm @ np.array([lx, 0.0, 0.0])
        g.kotak((cx + off[0], cy + off[1], z0 + 0.22), (0.06, 0.44, 0.44), "NANO_Galvanized", R=R)
    g.kotak((cx, cy, z0 + 0.44), (1.02, 0.50, 0.06), "NANO_Galvanized", R=R)
    # Body kabinet utama + atap miring peneduh hujan
    g.kotak((cx, cy, z0 + 1.02), (0.96, 0.44, 1.12), "NANO_Cabinet_Gray", R=R)
    g.kotak((cx, cy, z0 + 1.60), (1.06, 0.54, 0.06), "NANO_Galvanized", R=R)
    # Pintu depan detail: handle, louver ventilasi, label peringatan kuning & LED indikator
    off_f = rm @ np.array([0.0, -0.228, 0.0])
    g.kotak((cx + off_f[0], cy + off_f[1], z0 + 1.02), (0.86, 0.025, 1.00), "NANO_ACP_Abu_Terang", R=R)
    g.kotak((cx + off_f[0], cy + off_f[1], z0 + 0.72), (0.62, 0.032, 0.22), "NANO_Louver", R=R)
    off_h = rm @ np.array([0.30, -0.245, 0.0])
    g.kotak((cx + off_h[0], cy + off_h[1], z0 + 1.05), (0.05, 0.04, 0.16), "NANO_Baja_Gelap", R=R)
    off_w = rm @ np.array([-0.18, -0.245, 0.0])
    g.kotak((cx + off_w[0], cy + off_w[1], z0 + 1.24), (0.18, 0.02, 0.14), "NANO_Safety_Yellow", R=R)
    off_led = rm @ np.array([0.16, -0.245, 0.0])
    g.kotak((cx + off_led[0], cy + off_led[1], z0 + 1.32), (0.045, 0.02, 0.045), "NANO_Led_Amber", R=R)


def tambah_sepeda_unair(g: Geo, g_micro: Geo, cx, cy, z0, rot_deg=0.0):
    """Sepeda listrik kuning ikonik UNAIR (frame kuning step-through, keranjang depan hitam, headlamp LED, jok gelap, 2 roda!)."""
    gb = Geo()
    r_w = 0.24
    # Front axle (-Y) & Rear axle (+Y)
    yf, yr = -0.52, +0.52
    # Twin rubber wheels + alloy rims + hubs + spokes + mudguards
    for yy in (yf, yr):
        n_seg = 16
        pts = [(0.0, yy + r_w * math.cos(t), r_w + r_w * math.sin(t)) for t in np.linspace(0, math.tau, n_seg + 1)]
        for i in range(n_seg):
            gb.silinder(pts[i], pts[i + 1], 0.036, "NANO_Rubber_Black", 8)
            p_in0 = (0.0, yy + (r_w - 0.038) * math.cos(i * math.tau / n_seg), r_w + (r_w - 0.038) * math.sin(i * math.tau / n_seg))
            p_in1 = (0.0, yy + (r_w - 0.038) * math.cos((i + 1) * math.tau / n_seg), r_w + (r_w - 0.038) * math.sin((i + 1) * math.tau / n_seg))
            gb.silinder(p_in0, p_in1, 0.016, "NANO_Stainless", 6)
        gb.silinder((-0.055, yy, r_w), (0.055, yy, r_w), 0.032, "NANO_Baja_Gelap", 10)
        for sp in range(6):
            a = sp * math.pi / 3.0
            p_rim = (0.0, yy + (r_w - 0.04) * math.cos(a), r_w + (r_w - 0.04) * math.sin(a))
            g_sp_b = (0.03 if sp % 2 == 0 else -0.03, yy, r_w)
            gb.silinder(g_sp_b, p_rim, 0.006, "NANO_Stainless", 4)
        # Yellow mudguard over upper arc
        arc = np.linspace(math.radians(35), math.radians(150), 9)
        for i in range(len(arc) - 1):
            a0, a1 = arc[i], arc[i + 1]
            gb.batang((0.0, yy + (r_w + 0.05) * math.cos(a0), r_w + (r_w + 0.05) * math.sin(a0)),
                      (0.0, yy + (r_w + 0.05) * math.cos(a1), r_w + (r_w + 0.05) * math.sin(a1)), 0.065, 0.016, "NANO_Bike_Yellow")

    # Iconic yellow step-through curved frame + fork + rear battery/stays
    for sx in (-0.048, 0.048):
        gb.silinder((sx, yf, r_w), (sx * 0.65, yf + 0.14, 0.72), 0.018, "NANO_Bike_Yellow", 8)  # front fork
        gb.silinder((sx, yr, r_w), (sx, 0.06, 0.27), 0.016, "NANO_Bike_Yellow", 8)            # chain stay
        gb.silinder((sx, yr, r_w), (sx * 0.7, 0.16, 0.72), 0.016, "NANO_Bike_Yellow", 8)      # seat stay
    gb.silinder((0.0, yf + 0.14, 0.70), (0.0, yf + 0.19, 0.94), 0.030, "NANO_Bike_Yellow", 10)  # head tube
    gb.silinder((0.0, yf + 0.16, 0.74), (0.0, -0.05, 0.36), 0.032, "NANO_Bike_Yellow", 10)      # step-through down tube
    gb.silinder((0.0, -0.05, 0.36), (0.0, 0.10, 0.28), 0.032, "NANO_Bike_Yellow", 10)           # bottom curve
    gb.silinder((0.0, 0.10, 0.28), (0.0, 0.22, 0.76), 0.028, "NANO_Bike_Yellow", 10)            # seat tube
    gb.kotak((0.0, 0.16, 0.44), (0.11, 0.16, 0.28), "NANO_Baja_Gelap")                          # battery pack
    gb.kotak((0.0, 0.10, 0.27), (0.28, 0.08, 0.03), "NANO_Rubber_Black")                        # pedals bar
    # Handlebars + stem + grips + bell/display
    gb.silinder((0.0, yf + 0.19, 0.92), (0.0, yf + 0.22, 1.07), 0.020, "NANO_Baja_Gelap", 8)
    gb.silinder((-0.26, yf + 0.26, 1.07), (0.26, yf + 0.26, 1.07), 0.016, "NANO_Baja_Gelap", 8)
    for sx in (-1.0, 1.0):
        gb.silinder((sx * 0.18, yf + 0.26, 1.07), (sx * 0.28, yf + 0.26, 1.07), 0.022, "NANO_Rubber_Black", 8)
    gb.kotak((0.0, yf + 0.23, 1.10), (0.09, 0.06, 0.035), "NANO_ACP_Charcoal")
    # Dark padded seat + rear carrier rack
    gb.silinder((0.0, 0.22, 0.75), (0.0, 0.25, 0.89), 0.018, "NANO_Stainless", 8)
    gb.kotak((0.0, 0.26, 0.92), (0.19, 0.27, 0.075), "NANO_Rubber_Black", r=0.02, seg=1)
    gb.kotak((0.0, yr + 0.02, 0.56), (0.16, 0.34, 0.025), "NANO_Baja_Gelap")
    # Black front wire basket + round LED headlamp
    by_c, bz_c = yf - 0.06, 0.84
    gb.batang((0.0, yf + 0.15, 0.80), (0.0, by_c + 0.10, bz_c - 0.06), 0.022, 0.022, "NANO_Baja_Gelap")
    # Basket open wireframe cage
    b_corners = [(-0.15, -0.11), (0.15, -0.11), (0.15, 0.11), (-0.15, 0.11)]
    for zi in (bz_c - 0.09, bz_c + 0.01, bz_c + 0.11):
        for k in range(4):
            a, b = b_corners[k], b_corners[(k + 1) % 4]
            gb.batang((a[0], by_c + a[1], zi), (b[0], by_c + b[1], zi), 0.012, 0.012, "NANO_Rubber_Black")
    for a in b_corners:
        gb.batang((a[0], by_c + a[1], bz_c - 0.09), (a[0], by_c + a[1], bz_c + 0.11), 0.012, 0.012, "NANO_Rubber_Black")
    gb.kotak((0.0, by_c, bz_c - 0.09), (0.30, 0.22, 0.015), "NANO_Baja_Gelap")
    # Headlamp housing + glowing LED lens
    gb.silinder((0.0, by_c - 0.09, bz_c - 0.16), (0.0, by_c - 0.15, bz_c - 0.16), 0.048, "NANO_Baja_Gelap", 12)
    gb.silinder((0.0, by_c - 0.145, bz_c - 0.16), (0.0, by_c - 0.162, bz_c - 0.16), 0.038, "NANO_LED_Warm", 12)
    # Kickstand resting cleanly on z=0
    gb.silinder((0.06, 0.12, 0.27), (0.16, 0.14, 0.005), 0.012, "NANO_Baja_Gelap", 6)

    g.gabung(gb, M=kit.putar(0, 0, rot_deg), geser=(cx, cy, z0))


def tambah_quad_uv(g: Geo, p0, p1, p2, p3, mat: str, uv0=(0, 0), uv1=(1, 0), uv2=(1, 1), uv3=(0, 1)):
    g.tambah(
        np.array([p0, p1, p2, p3], float),
        np.array([[0, 1, 2, 3]], int),
        mat,
        uv=np.array([uv0, uv1, uv2, uv3], float),
    )


def buat_gkb_nano(t=DETAIL):
    scene = bpy.context.scene
    root_coll = scene.collection
    daftar_material_nano()
    akar = akar_bangunan("GKB_NANO_FTMM_UNAIR", lantai=10, tinggi_lantai=3.8)

    # 5 Outliner Collections sesuai standar modular ACC V2.1
    c_tapak = _new_coll("NANO_01_Tapak", root_coll)
    c_str = _new_coll("NANO_02_Struktur_Fasad", root_coll)
    c_atap = _new_coll("NANO_03_Atap_Signage", root_coll)
    c_annex = _new_coll("NANO_04_Annex_Interior_MEP", root_coll)
    c_veg = _new_coll("NANO_05_Vegetasi_Perabot", root_coll)

    # 10 Geo accumulators + 2 sub-part Geo untuk 11 (Vegetasi) & 12 (Perabot)
    g01 = Geo()       # 01_Tapak_Jalan_Ramp_Promenade
    g02 = Geo()       # 02_Podium_Lobi_Tangga_C60_Eksterior
    g03 = Geo()       # 03_Menara_10L_Fasad_Jendela
    g04 = Geo()       # 04_Atap_Konservatori_Piramida_MERO
    g05 = Geo()       # 05_Atap_PLTS_Panel_Surya
    g06 = Geo()       # 06_Pylon_Signage_Emblem_UNAIR
    g07 = Geo()       # 07_Sayap_Annex_Selatan_Ramp_Timur
    g08 = Geo()       # 08_Interior_Lobi_Ruang_Terlihat
    g09 = Geo()       # 09_MEP_60AC_Tangga_Pipa
    g_micro = Geo()   # 10_Detail_Mikro_Railing_Awning_NoShadow (visible_shadow = False)
    g11_bush = Geo()  # 11b_Semak_Planter_3D -> di bawah 11_Vegetasi_Pohon_Palem_GLBv2
    g12_furn = Geo()  # 12b_Sepeda_Kiosk_Lampu_UNAIR -> di bawah 12_Perabot_Sepeda_Bangku_Hidran_GLBv2
    children_02 = []  # Sub-objek UV/Font di bawah 02_Podium_Lobi_Tangga_C60_Eksterior
    children_06 = []  # Sub-objek Emblem UV di bawah 06_Pylon_Signage_Emblem_UNAIR
    rng_occ = np.random.default_rng(202602)

    # Tepat 14 upper awning sashes terbuka miring 18° ke luar (4 W, 4 N, 4 S, 2 E)
    AWNING_SLOTS = {
        ('-Y', 1, 1): {2}, ('-Y', 3, 2): {1}, ('-Y', 5, 0): {1}, ('-Y', 6, 3): {1},
        ('-X', 2, 0): {2}, ('-X', 4, 1): {3}, ('-X', 6, 2): {1}, ('-X', 7, 3): {2},
        ('+X', 1, 2): {2}, ('+X', 3, 1): {4}, ('+X', 5, 3): {1}, ('+X', 7, 0): {2},
        ('+Y', 3, 1): {2}, ('+Y', 6, 2): {1},
    }

    # ================================================================== 1. TAPAK, JALAN, BOULEVARD & MARKA (-> g01)
    g = g01
    # Aspal jalan dasar (menyeluruh di bawah area kampus sekitar gedung, Z = 0.00 m)
    g.balok((-44.0, -56.0, -0.14), (48.0, 44.0, 0.00), "NANO_Aspal")
    # Apron boulevard checkerboard Maliboronair di Barat (-Y = -54.0..-43.4, Z = 0.00..0.02 m)
    g.balok((-36.0, -54.0, -0.02), (48.0, -43.4, 0.02), "NANO_Paving_Blvd")
    # Kanstin tepi jalan boulevard + Warm Striped Brick Sidewalk Apron (Y = -43.4..-41.2, Z = 0.08 m, v1_06/v1_07!)
    g.balok((-24.2, -43.42, 0.00), (48.0, -43.22, Z_SIDEWALK + 0.02), "NANO_Granit_Step")
    g.balok((-24.2, -43.22, -0.02), (48.0, -41.20, Z_SIDEWALK), "NANO_Paving_Stripe")
    # 2 Full-Width Granite Promenade Steps (Y = -41.20..-40.30, X in [-22.5, +21.8], Z = 0.08 -> 0.34 m!)
    g.balok((-22.5, -41.20, Z_SIDEWALK), (21.8, -40.75, 0.21), "NANO_Granit_Step")
    g.balok((-22.5, -40.75, 0.14), (21.8, -40.30, Z_LOWER), "NANO_Granit_Step")
    # Pipi samping tangga promenade (transisi bersih ke trotoar samping)
    for sx_c in (-22.66, 21.80):
        g.balok((sx_c, -41.22, Z_SIDEWALK), (sx_c + 0.16, -40.30, Z_LOWER + 0.02), "NANO_Andesit")
    # Lower Large Checkerboard Terrace (Y = -40.30..-35.60, X in [-22.5, +21.8], Z = 0.34 m, v1_16!)
    g.balok((-22.5, -40.30, -0.02), (21.8, -35.60, Z_LOWER), "NANO_Paving_Checker")
    # Trotoar samping/belakang herringbone (terbelah bersih di ramp Utara & ramp Selatan panjang X=22.5..42.85!)
    g.balok((-24.2, -41.20, -0.02), (-22.5, -33.10, 0.07), "NANO_Paving_Herr")
    g.balok((-24.2, -26.42, -0.02), (-22.5, 34.80, 0.07), "NANO_Paving_Herr")
    g.balok((21.8, -41.20, -0.02), (42.85, -33.10, 0.07), "NANO_Paving_Herr")
    # Sudut paving catur di barat mulut jalan keluar Selatan (sesuai satelit c5dea43d!)
    g.balok((42.85, -41.20, -0.02), (48.0, -33.60, 0.07), "NANO_Paving_Checker")
    g.balok((42.85, -33.60, 0.00), (48.0, -33.36, 0.11), "NANO_Granit_Step")
    g.balok((22.50, -26.42, -0.02), (23.55, 34.80, 0.07), "NANO_Paving_Herr")
    g.balok((23.48, -26.42, 0.00), (23.62, 34.80, 0.095), "NANO_Granit_Step")
    g.balok((-22.5, -26.42, -0.02), (22.5, 34.8, 0.07), "NANO_Paving_Herr")
    # Cut asphalt visual strip jalan masuk Utara (GOR-NANO), putaran Timur, gang servis Selatan & jalan keluar Selatan
    g.balok((-35.0, -43.4, 0.00), (-24.2, 34.8, 0.015), "NANO_Aspal")
    g.balok((-35.0, 34.8, 0.00), (48.0, 42.6, 0.015), "NANO_Aspal")
    g.balok((23.60, -26.42, 0.00), (27.20, 34.80, 0.015), "NANO_Aspal") # gang servis S nyambung langsung T-junction Y=-26.42
    g.balok((27.20, -26.42, 0.00), (42.00, -20.14, 0.015), "NANO_Aspal") # apron aspal barat serambi Annex
    g.balok((42.0, -33.60, 0.00), (48.0, 42.6, 0.015), "NANO_Aspal")   # jalan keluar S -> timur sepanjang Annex
    # Strip trotoar tepi timur jalan servis & kanstin selatan Gedung Annex
    g.balok((-35.0, 42.6, 0.00), (48.0, 44.0, 0.12), "NANO_Paving_Herr")
    g.balok((41.58, -20.14, 0.00), (42.00, 22.54, 0.10), "NANO_Granit_Step")

    # Marka garis tepi jalan aspal putih tegas + garis tengah putus-putus
    g.kotak((-34.65, -0.2, 0.022), (0.14, 68.8, 0.008), "NANO_Marka_Putih")
    # Garis tepi dalam jalan Utara terputus di mulut ramp Utara (Y = -33.00..-27.45)
    g.kotak((-24.55, -33.80, 0.022), (0.14, 1.60, 0.008), "NANO_Marka_Putih")
    g.kotak((-24.55, 3.375, 0.022), (0.14, 61.65, 0.008), "NANO_Marka_Putih")
    # Garis tepi & garis tengah putus-putus gang servis Selatan nyambung ke T-junction Y = -26.42
    for mx_e in (23.85, 26.92):
        g.kotak((mx_e, 4.15, 0.022), (0.14, 60.5, 0.008), "NANO_Marka_Putih")
    for dy_al in np.linspace(-24.5, 32.5, 13):
        g_micro.kotak((25.38, dy_al, 0.022), (0.10, 2.0, 0.008), "NANO_Marka_Putih")
    # Marka jalan keluar Selatan sepanjang selatan Annex menuju jalan Timur
    g.kotak((42.32, 6.85, 0.022), (0.14, 53.3, 0.008), "NANO_Marka_Putih")
    g.kotak((47.65, 5.75, 0.022), (0.14, 55.5, 0.008), "NANO_Marka_Putih")
    for dy_s in np.linspace(-18.0, 32.0, 10):
        g.kotak((45.0, dy_s, 0.022), (0.14, 2.2, 0.008), "NANO_Marka_Putih")
    for my_e in (35.12, 42.28):
        g.kotak((6.5, my_e, 0.022), (82.0, 0.14, 0.008), "NANO_Marka_Putih")
    for dy_m in np.linspace(-28.0, 30.0, 12):
        g.kotak((-32.2, dy_m, 0.022), (0.14, 2.2, 0.008), "NANO_Marka_Putih")
        g.kotak((-26.8, dy_m, 0.022), (0.14, 2.2, 0.008), "NANO_Marka_Putih")
    for dx_m in np.linspace(-22.0, 40.0, 12):
        # Jangan menabrak zebra crosswalk jalan timur (X=10..17)
        if 8.2 <= dx_m <= 18.8:
            continue
        g.kotak((dx_m, 38.7, 0.022), (2.4, 0.14, 0.008), "NANO_Marka_Putih")

    # Grate drainase air hujan besi cor di sepanjang tepi kanstin jalan Utara, Timur & gutter boulevard depan
    for gy_d in (-22.0, -8.0, 6.0, 20.0):
        tambah_drain_grate(g, -24.65, gy_d, 0.015, sx=0.95, sy=0.40, rot_deg=90.0)
        tambah_drain_grate(g, -34.55, gy_d, 0.015, sx=0.95, sy=0.40, rot_deg=90.0)
    for gx_d in (-18.0, -2.0, 14.0, 30.0):
        tambah_drain_grate(g, gx_d, 35.22, 0.015, sx=0.95, sy=0.42, rot_deg=0.0)
    for gx_a in (-19.5, -10.5, 10.5, 19.5):
        tambah_drain_grate(g, gx_a, -43.55, 0.018, sx=0.90, sy=0.34, rot_deg=0.0)

    # Jalur ubin pemandu kuning (tactile paving strip) sepanjang tepi warm sidewalk boulevard
    for tx_p in np.linspace(-22.5, 21.5, 45):
        g.kotak((tx_p, -42.85, Z_SIDEWALK + 0.008), (0.86, 0.34, 0.016), "NANO_Safety_Yellow")
        g_micro.kotak((tx_p, -42.78, Z_SIDEWALK + 0.018), (0.78, 0.052, 0.008), "NANO_Bollard_Yellow")
        g_micro.kotak((tx_p, -42.92, Z_SIDEWALK + 0.018), (0.78, 0.052, 0.008), "NANO_Bollard_Yellow")

    # Median hijau sempit jalan Utara + zebra crosswalks
    g.balok((-30.0, -28.0, 0.01), (-28.8, 30.0, 0.16), "NANO_Granit_Step")
    g.balok((-29.85, -27.7, 0.14), (-28.95, 29.7, 0.20), "NANO_Rumput")
    for s_i, ry in enumerate(np.linspace(-25.0, 27.0, 12)):
        semak_daun_3d(g11_bush, (-29.4, ry, 0.18), 0.34, 0.55, 0.36, n_leaf=22, seed=900 + s_i)
    # Zebra crosswalk NW junction (Y = -33..-30, across North road)
    for k in range(7):
        xc = -34.0 + k * 1.4
        g.kotak((xc, -31.5, 0.025), (0.68, 3.0, 0.015), "NANO_Marka_Putih")
    # Zebra crosswalk East road
    for k in range(6):
        xc = 10.0 + k * 1.35
        g.kotak((xc, 38.6, 0.025), (0.62, 3.4, 0.015), "NANO_Marka_Putih")
    # Zebra crosswalk boulevard selatan (bersih di atas Maliboronair road!)
    for k in range(6):
        yc = -49.5 + k * 1.05
        g.kotak((16.5, yc, 0.025), (2.4, 0.52, 0.012), "NANO_Marka_Putih")

    # Median rumput berbentuk diamond (ketupat) di boulevard West-North + rambu KELUAR (u05, bebas dari apron -43.4!)
    g.balok((-20.8, -50.8, 0.02), (-14.2, -45.4, 0.20), "NANO_Granit_Step")
    g.balok((-20.5, -50.5, 0.18), (-14.5, -45.7, 0.24), "NANO_Rumput")
    for dx_w in (-19.2, -17.5, -15.8):
        g.kotak((dx_w, -48.1, 0.25), (1.05, 1.05, 0.02), "NANO_Granit_Step", R=(0, 0, 45))
        g.kotak((dx_w, -48.1, 0.26), (0.72, 0.72, 0.02), "NANO_Rumput", R=(0, 0, 45))
    # Rambu biru panah + KELUAR
    g.silinder((-17.5, -46.1, 0.20), (-17.5, -46.1, 2.50), 0.045, "NANO_Stainless", 10)
    g.silinder((-17.5, -46.12, 2.38), (-17.5, -46.06, 2.38), 0.36, "NANO_Sign_Biru", 20)
    g.kotak((-17.5, -46.15, 2.38), (0.40, 0.02, 0.09), "NANO_Rambu_Putih")
    g.kotak((-17.28, -46.15, 2.38), (0.16, 0.02, 0.16), "NANO_Rambu_Putih", R=(0, 45, 0))
    g.kotak((-17.5, -46.12, 1.88), (0.74, 0.04, 0.24), "NANO_Rambu_Putih")
    g.tulisan("KELUAR", (-17.5, -46.16, 1.88), 0.13, "NANO_Rambu_Hitam", tebal=0.015, arah="xz")

    # Bollards putih di tepi warm sidewalk boulevard dengan strip reflektif BIRU + KUNING
    for bx in list(np.linspace(-22.5, -9.5, 6)) + list(np.linspace(9.5, 21.5, 6)):
        g.silinder((bx, -43.10, Z_SIDEWALK), (bx, -43.10, Z_SIDEWALK + 0.84), 0.09, "NANO_Bollard_Putih", 12)
        g.silinder((bx, -43.10, Z_SIDEWALK + 0.66), (bx, -43.10, Z_SIDEWALK + 0.73), 0.095, "NANO_ACP_Biru", 12)
        g.silinder((bx, -43.10, Z_SIDEWALK + 0.56), (bx, -43.10, Z_SIDEWALK + 0.61), 0.095, "NANO_Safety_Yellow", 12)

    # ================================================================== 2. CORE STRUKTUR UTAMA & PLINTH ANDESIT (NAIK +1.36 m!)
    # Pondasi podium solid batu andesit/granit di bawah seluruh menara utama (Z = 0.00 -> Z_PODIUM = 1.36 m -> g02)
    g = g02
    g.balok((-HX - 0.18, -HY - 0.18, 0.00), (HX + 0.18, HY + 0.18, Z_PODIUM), "NANO_Andesit")
    # Core atas (L2..L9, Z=Z_PODIUM+5.05..Z_TERAS -> g03) di-inset 1.95 m agar rongga kamar 1.50 m (+0.28 m recess) di SEMUA 4 sisi
    # DAN galeri lift spine barat (2.25 m dalam di belakang kaca biru) 100% BEBAS tidak tertelan!
    g = g03
    g.balok((-HX + 1.95, -HY + 1.95, ZP + 5.05), (-4.20, HY - 1.95, Z_TERAS), "NANO_ACP_Putih")
    g.balok((4.20, -HY + 1.95, ZP + 5.05), (HX - 1.95, HY - 1.95, Z_TERAS), "NANO_ACP_Putih")
    g.balok((-4.20, -HY + 2.95, ZP + 5.05), (4.20, HY - 1.95, Z_TERAS), "NANO_ACP_Putih")
    # L1 core dipisah kiri/kanan/belakang (inset 1.85 m supaya jendela tinggi L1 punya ruang 1.5 m & lobby terbuka!)
    g.balok((-HX + 1.85, -HY + 1.85, ZP), (-4.40, HY - 1.85, ZP + 5.05), "NANO_ACP_Putih")
    g.balok((4.40, -HY + 1.85, ZP), (HX - 1.85, HY - 1.85, ZP + 5.05), "NANO_ACP_Putih")
    g.balok((-4.40, -19.80, ZP), (4.40, HY - 1.85, ZP + 5.05), "NANO_ACP_Putih")
    # Slab atap datar utama (Z = Z_TERAS) + parapet lantai 10
    g.balok((-HX + 0.65, -HY + 0.65, Z_TERAS - 0.30), (HX - 0.65, HY - 0.65, Z_TERAS), "NANO_Beton_Atap")
    # Perimeter L10 white parapet (thickness 0.65 m, height Z=Z_BEAM1..Z_PARAPET)
    g.balok((-HX, -HY, Z_BEAM1), (HX, -HY + 0.65, Z_PARAPET - 0.28), "NANO_ACP_Putih")
    g.balok((-HX, HY - 0.65, Z_BEAM1), (HX, HY, Z_PARAPET - 0.28), "NANO_ACP_Putih")
    g.balok((-HX, -HY + 0.65, Z_BEAM1), (-HX + 0.65, HY - 0.65, Z_PARAPET - 0.28), "NANO_ACP_Putih")
    g.balok((HX - 0.65, -HY + 0.65, Z_BEAM1), (HX, HY - 0.65, Z_PARAPET - 0.28), "NANO_ACP_Putih")
    # White coping top
    for (ax, ay, bx, by) in [
        (-HX - 0.12, -HY - 0.12, HX + 0.12, -HY + 0.72),
        (-HX - 0.12, HY - 0.72, HX + 0.12, HY + 0.12),
        (-HX - 0.12, -HY + 0.72, -HX + 0.72, HY - 0.72),
        (HX - 0.72, -HY + 0.72, HX + 0.12, HY - 0.72),
    ]:
        g.balok((ax, ay, Z_PARAPET - 0.28), (bx, by, Z_PARAPET), "NANO_ACP_Putih_Coping")

    # Plinth batu andesit gelap split-face (Z = 0.00..Z_PODIUM+1.00 m) keliling dasar dinding (-> g02)
    g = g02
    for sx in (-1, 1):
        g.balok((sx * HX - (0.0 if sx < 0 else 0.30), -HY - 0.12, 0.0), (sx * HX + (0.30 if sx < 0 else 0.0), HY + 0.12, ZP + 1.00), "NANO_Andesit")
    g.balok((-HX - 0.12, HY - 0.20, 0.0), (HX + 0.12, HY + 0.20, ZP + 1.00), "NANO_Andesit")
    g.balok((-HX - 0.12, -HY - 0.20, 0.0), (-5.53, -HY + 0.20, ZP + 1.00), "NANO_Andesit")
    g.balok((5.53, -HY - 0.20, 0.0), (HX + 0.12, -HY + 0.20, ZP + 1.00), "NANO_Andesit")
    # Coping batu pucat tipis di puncak skirting plinth samping (Utara/Selatan/Timur)
    g.balok((-HX - 0.22, -HY + 0.20, ZP - 0.04), (-HX + 0.04, HY + 0.20, ZP + 0.06), "NANO_Beton_Curb")
    g.balok((HX - 0.04, -HY + 0.20, ZP - 0.04), (HX + 0.22, HY + 0.20, ZP + 0.06), "NANO_Beton_Curb")

    # ================================================================== 3. 4 CORNER PIERS (ZEBRA ASIMETRIS 72%/28% -> g03)
    g = g03
    for sx in (-1, 1):
        for sy in (-1, 1):
            px0 = -HX - 0.20 if sx < 0 else HX - 2.80
            px1 = -HX + 2.80 if sx < 0 else HX + 0.20
            py0 = -HY - 0.20 if sy < 0 else HY - 3.00
            py1 = -HY + 3.00 if sy < 0 else HY + 0.20
            # L1: andesit 0..Z_PODIUM+1.0 + solid medium-gray ACP Z_PODIUM+1.0..Z_L1
            g.balok((px0 - 0.04, py0 - 0.04, 0.00), (px1 + 0.04, py1 + 0.04, ZP + 1.00), "NANO_Andesit")
            g.balok((px0, py0, ZP + 1.00), (px1, py1, Z_L1), "NANO_ACP_Abu_Sedang")
            # L2..L9: 2.75 m light-gray/off-white (72%) + 1.05 m recessed medium-dark gray accent band (28%)
            for fl in range(N_TYP):
                zf = Z_L2 + fl * H_TYP
                g.balok((px0, py0, zf), (px1, py1, zf + 1.90), "NANO_ACP_Abu_Terang")
                g.balok((px0 + 0.05, py0 + 0.05, zf + 1.90), (px1 - 0.05, py1 - 0.05, zf + 2.95), "NANO_ACP_Abu_Banding")
                g.balok((px0, py0, zf + 2.95), (px1, py1, zf + H_TYP), "NANO_ACP_Abu_Terang")
            # Zone beam L9-L10 & L10 parapet medium-gray + crisp white coping
            g.balok((px0, py0, Z_BEAM0), (px1, py1, Z_BEAM1), "NANO_ACP_Abu_Banding")
            g.balok((px0, py0, Z_BEAM1), (px1, py1, Z_PARAPET - 0.28), "NANO_ACP_Putih")
            g.balok((px0 - 0.06, py0 - 0.06, Z_PARAPET - 0.28), (px1 + 0.06, py1 + 0.06, Z_PARAPET), "NANO_ACP_Putih_Coping")

    # ================================================================== 4. FASAD DEPAN / BARAT (-Y = -26.422 m)
    # Wing kiri (North, -X) dan kanan (South, +X) identik simetris
    for sgn in (-1, 1):
        # Blue Portal Column (1.55 m, +0.55 m proud)
        bx0, bx1 = sorted((sgn * 19.682, sgn * 18.132))
        g.balok((bx0, -HY - 0.55, 0.00), (bx1, -HY + 0.35, Z_BEAM1), "NANO_ACP_Biru")
        # Medium-Gray Intermediate Pier (1.35 m, +0.18 m proud)
        gx0, gx1 = sorted((sgn * 13.932, sgn * 12.582))
        g.balok((gx0, -HY - 0.18, ZP + 1.00), (gx1, -HY + 0.35, Z_BEAM0), "NANO_ACP_Abu_Sedang")
        # Dark-Charcoal Flanking Pier (1.35 m, +0.60 m proud; bagian atas Z_PARAPET..Z_PYLON_TOP ada di g06 Pylon!)
        cx0, cx1 = sorted((sgn * 5.532, sgn * 4.182))
        g.balok((cx0, -HY - 0.60, 0.00), (cx1, -HY + 0.45, Z_PARAPET), "NANO_ACP_Charcoal")

        # Outer Bay (4.20 m: 3 panes L2-L9, 2 tall panes L1) & Inner Bay (7.05 m: 5 panes L2-L9, 3 tall panes L1)
        for loc_b, (u_a, u_b, np_typ, np_l1) in enumerate([
            (sgn * 18.132, sgn * 13.932, 3, 2),
            (sgn * 12.582, sgn * 5.532, 5, 3),
        ]):
            bay_idx = loc_b if sgn < 0 else (3 - loc_b)
            ua, ub = sorted((u_a, u_b))
            tambah_ribbon_window(g, '-Y', -HY, ua, ub, ZP + 1.05, ZP + 4.75, np_l1, recess=0.28, is_tall_l1=True,
                                 g_micro=g_micro, rng_occ=rng_occ, g_int=g08)
            g.balok((ua, -HY - 0.02, ZP + 4.75), (ub, -HY + 0.35, Z_L2), "NANO_ACP_Putih")
            for fl in range(N_TYP):
                zf = Z_L2 + fl * H_TYP
                g.balok((ua, -HY - 0.04, zf), (ub, -HY + 0.35, zf + 1.90), "NANO_ACP_Putih")
                tambah_ribbon_window(g, '-Y', -HY, ua, ub, zf + 1.90, zf + H_TYP, np_typ, recess=0.28,
                                     g_micro=g_micro, rng_occ=rng_occ,
                                     awning_panes=AWNING_SLOTS.get(('-Y', fl, bay_idx)), g_int=g08)

        # Horizontal Royal-Blue Portal Beam (breaks at central spine! covers [4.18..19.68])
        px_a, px_b = sorted((sgn * 19.682, sgn * 5.532))
        g.balok((px_a, -HY - 0.55, Z_BEAM0), (px_b, -HY + 0.35, Z_BEAM1), "NANO_ACP_Biru")

    # Central West Sky-Blue Glass Curtain Wall Spine (8.364 m, X in [-4.182, +4.182], recessed -0.55 m)
    # Interior galeri lift spine masuk g08 (08_Interior_Lobi_Ruang_Terlihat)!
    y_spine_glass = -HY + 0.55
    g = g08
    g.balok((-4.182, -HY + 2.80, ZP + 4.95), (4.182, -HY + 2.94, Z_BEAM0), "NANO_Dinding_Interior")
    g.balok((-4.182, y_spine_glass + 0.06, ZP + 4.95), (-4.06, -HY + 2.85, Z_BEAM0), "NANO_Dinding_Interior")
    g.balok((4.06, y_spine_glass + 0.06, ZP + 4.95), (4.182, -HY + 2.85, Z_BEAM0), "NANO_Dinding_Interior")
    for fl in range(N_TYP):
        zf = Z_L2 + fl * H_TYP
        g.balok((-4.16, y_spine_glass + 0.24, zf - 0.14), (4.16, -HY + 2.82, zf + 0.08), "NANO_ACP_Abu_Terang")
        g.balok((-4.16, y_spine_glass + 0.22, zf - 0.16), (4.16, y_spine_glass + 0.34, zf + 0.10), "NANO_ACP_Putih")
        g.balok((-4.12, y_spine_glass + 0.24, zf + H_TYP - 0.24), (4.12, -HY + 2.80, zf + H_TYP - 0.14), "NANO_Ceiling_Akustik")
        g_micro.balok((-4.00, y_spine_glass + 0.38, zf + 0.08), (4.00, y_spine_glass + 0.41, zf + 1.06), "NANO_Kaca_Balustrade")
        g_micro.kotak((0.0, y_spine_glass + 0.395, zf + 1.08), (8.02, 0.055, 0.045), "NANO_Stainless")
        for st_x in (-3.6, -1.8, 0.0, 1.8, 3.6):
            g_micro.silinder((st_x, y_spine_glass + 0.395, zf + 0.08), (st_x, y_spine_glass + 0.395, zf + 1.08), 0.022, "NANO_Stainless", 8)
        for ex in (-1.65, 1.65):
            g.kotak((ex, -HY + 2.77, zf + 1.24), (1.28, 0.06, 2.30), "NANO_Interior_Gelap")
            g.kotak((ex, -HY + 2.75, zf + 1.24), (1.42, 0.04, 2.42), "NANO_Stainless")
            g_micro.kotak((ex, -HY + 2.72, zf + 2.58), (0.14, 0.03, 0.10), "NANO_Led_Amber" if (fl + int(ex > 0)) % 2 == 0 else "NANO_Led_Red")
        if rng_occ.random() < 0.82:
            for lx_sp in (-2.7, -0.9, 0.9, 2.7):
                g_micro.silinder((lx_sp, y_spine_glass + 1.15, zf + H_TYP - 0.255),
                                 (lx_sp, y_spine_glass + 1.15, zf + H_TYP - 0.235), 0.14, "NANO_LED_Office", 10)
    # Curtain wall panel L2..L9 + transom lines per floor (-> g03)
    g = g03
    g.balok((-4.182, y_spine_glass - 0.02, ZP + 4.95), (4.182, y_spine_glass + 0.04, Z_BEAM1), "NANO_Kaca_Spine")
    for fl in range(N_TYP + 1):
        zf = Z_L2 + fl * H_TYP
        if zf <= Z_BEAM1:
            g.kotak((0.0, y_spine_glass - 0.04, zf), (8.364, 0.12, 0.09), "NANO_Mullion")
        if zf + 1.90 < Z_BEAM1:
            g.kotak((0.0, y_spine_glass - 0.03, zf + 1.90), (8.364, 0.09, 0.06), "NANO_Mullion")
    for mx in (-4.14, 0.0, 4.14):
        g.kotak((mx, y_spine_glass - 0.04, 0.5 * (ZP + 4.95 + Z_BEAM1)), (0.08, 0.12, Z_BEAM1 - (ZP + 4.95)), "NANO_Mullion")
    # Header dark charcoal band right at top of glass spine under L10 white parapet (sesuai f_047.jpg)
    g.balok((-4.182, -HY - 0.45, Z_BEAM0), (4.182, y_spine_glass + 0.35, Z_BEAM1), "NANO_ACP_Charcoal")
    # L10 white bridge band across center
    g.balok((-4.182, -HY - 0.16, Z_BEAM1), (4.182, -HY + 0.65, Z_PARAPET - 0.28), "NANO_ACP_Putih")
    g.balok((-4.182, -HY - 0.22, Z_PARAPET - 0.28), (4.182, -HY + 0.72, Z_PARAPET), "NANO_ACP_Putih_Coping")
    # EXACTLY 2 Projecting Royal-Blue Vertical Fins (0.80 m wide, +0.50 m proud from main wall!)
    for fx_c in (-2.082, +2.082):
        g.balok((fx_c - 0.40, -HY - 0.50, ZP + 4.95), (fx_c + 0.40, y_spine_glass + 0.08, Z_BEAM0 + 0.05), "NANO_ACP_Biru")

    # West Central Crown Pylon (Z_PARAPET..Z_PYLON_TOP, W = 11.064 m -> g06 Signage/Pylon!)
    g = g06
    g.balok((-5.532, -HY - 0.60, Z_PYLON_TOP - 0.75), (5.532, -HY + 2.40, Z_PYLON_TOP), "NANO_ACP_Charcoal")
    g.balok((-4.182, -HY - 0.46, Z_PARAPET), (4.182, -HY + 2.40, Z_PARAPET + 0.22), "NANO_ACP_Charcoal")
    g.balok((-5.532, -HY + 0.05, Z_PARAPET), (5.532, -HY + 2.40, Z_PYLON_TOP - 0.75), "NANO_ACP_Charcoal")
    for sgn in (-1, 1):
        cx0, cx1 = sorted((sgn * 5.532, sgn * 4.182))
        g.balok((cx0, -HY - 0.60, Z_PARAPET), (cx1, -HY + 2.40, Z_PYLON_TOP), "NANO_ACP_Charcoal")
    children_06.append(uv_quad_object(
        "Emblem_NANO_Pylon", akar,
        (-4.182, -HY - 0.28, Z_PARAPET + 0.22),
        (+4.182, -HY - 0.28, Z_PARAPET + 0.22),
        (+4.182, -HY - 0.28, Z_PYLON_TOP - 0.75),
        (-4.182, -HY - 0.28, Z_PYLON_TOP - 0.75),
        "NANO_Emblem_Pylon",
        uvs=[(0.21, 0.06), (0.79, 0.06), (0.79, 0.94), (0.21, 0.94)], coll=c_atap,
    ))

    # Signage Barat (-Y): 3D royal-blue "NANO" + 2 vertical dark vents + FTMM/UPKK L2 signage (V4 FIX: 100% bebas clipping kanopi & tie-rod di 01 & 08!)
    g.tulisan("NANO", (-13.35, -HY - 0.04, VC10), 1.85, "NANO_Biru_Huruf", tebal=0.16, arah="xz", lebar_maks=9.4)
    for vx in (8.5, 11.0):
        g.kotak((vx, -HY - 0.03, VC10), (0.68, 0.14, 1.90), "NANO_Louver")
        g.kotak((vx, -HY - 0.08, VC10), (0.76, 0.06, 1.98), "NANO_ACP_Charcoal")
    # V4 FIX: Papan nama dark-grey + 2 baris huruf 3D putih digeser ke kiri (-X) & dinaikkan rapi ke atas spandrel L2
    # sehingga 100% baris (FTMM) & KARAKTER (UPKK) terbaca bebas dari tepi kanopi & tie-rod di 01 & 08!
    g.balok((-17.65, -HY - 0.22, ZP + 6.32), (-7.30, -HY - 0.18, ZP + 7.05), "NANO_ACP_Abu_Gelap")
    g.balok((-17.72, -HY - 0.20, ZP + 6.27), (-7.23, -HY - 0.17, ZP + 7.09), "NANO_ACP_Charcoal")
    g.tulisan("FAKULTAS TEKNOLOGI MAJU DAN MULTIDISIPLIN (FTMM)", (-12.48, -HY - 0.23, ZP + 6.86),
              0.27, "NANO_Putih_Huruf", tebal=0.055, arah="xz", lebar_maks=9.20)
    g.tulisan("UNIT PENDIDIKAN KEBANGSAAN DAN KARAKTER (UPKK)", (-12.48, -HY - 0.23, ZP + 6.53),
              0.25, "NANO_Putih_Huruf", tebal=0.055, arah="xz", lebar_maks=8.80)

    # ================================================================== 5. FASAD UTARA (-X) & SELATAN (+X) (52.844 m -> g03)
    g = g03
    for face, sgn in [('-X', -1), ('+X', 1)]:
        xw = sgn * HX
        g.balok((xw - 0.35 if sgn > 0 else xw - 0.55, -23.422, Z_BEAM0),
                (xw + 0.55 if sgn > 0 else xw + 0.35, +23.422, Z_BEAM1), "NANO_ACP_Biru")
        for sy in (-1, 1):
            py0, py1 = sorted((sy * 23.422, sy * 21.872))
            g.balok((xw - 0.35 if sgn > 0 else xw - 0.55, py0, 0.00),
                    (xw + 0.55 if sgn > 0 else xw + 0.35, py1, Z_BEAM1), "NANO_ACP_Biru")
            # Dua pilar per sayap, menerus dari plinth sampai balok (video 2024, foto drone Des 2025)
            for g_a, g_b in ((17.07, 15.86), (9.06, 7.86)):
                gy0, gy1 = sorted((sy * g_a, sy * g_b))
                g.balok((xw - 0.35 if sgn > 0 else xw - 0.16, gy0, ZP + 1.00),
                        (xw + 0.16 if sgn > 0 else xw + 0.35, gy1, Z_BEAM0), "NANO_ACP_Abu_Terang")
            for loc_b, (va, vb, np_typ, np_l1) in enumerate([
                (sy * 21.872, sy * 17.07, 4, 3),
                (sy * 15.86, sy * 9.06, 6, 4),
            ]):
                bay_idx = loc_b if sy < 0 else (3 - loc_b)
                y0, y1 = sorted((va, vb))
                tambah_ribbon_window(g, face, xw, y0, y1, ZP + 1.05, ZP + 4.75, np_l1, recess=0.28, is_tall_l1=True,
                                     g_micro=g_micro, rng_occ=rng_occ, g_int=g08)
                g.balok((xw - 0.35 if sgn > 0 else xw - 0.02, y0, ZP + 4.75),
                        (xw + 0.02 if sgn > 0 else xw + 0.35, y1, Z_L2), "NANO_ACP_Putih")
                for fl in range(N_TYP):
                    zf = Z_L2 + fl * H_TYP
                    g.balok((xw - 0.35 if sgn > 0 else xw - 0.04, y0, zf),
                            (xw + 0.04 if sgn > 0 else xw + 0.35, y1, zf + 1.90), "NANO_ACP_Putih")
                    tambah_ribbon_window(g, face, xw, y0, y1, zf + 1.90, zf + H_TYP, np_typ, recess=0.28,
                                         g_micro=g_micro, rng_occ=rng_occ,
                                         awning_panes=AWNING_SLOTS.get((face, fl, bay_idx)), g_int=g08)

        if sgn > 0:
            _tengah_kaca_selatan(g, g_micro, g08, xw)
            continue
        # Sisi utara: bagian tengah tertutup pohon di semua foto, jadi masih dinding polos + 4 sirip biru
        g.balok((xw - 0.08, -7.86, ZP + 1.00), (xw + 0.35, +7.86, Z_BEAM0), "NANO_ACP_Putih")
        for ch_c in (-3.28, 0.0, +3.28):
            g.balok((xw + 0.01, ch_c - 0.865, ZP + 1.00), (xw + 0.14, ch_c + 0.865, Z_BEAM0), "NANO_ACP_Abu_Terang")
            for fl in range(N_TYP + 1):
                g.kotak((xw - 0.02, ch_c, Z_L2 + fl * H_TYP), (0.06, 1.73, 0.05), "NANO_ACP_Abu_Sedang")
        for fy_c, fw in ((-4.23, 0.57), (-2.32, 0.52), (2.32, 0.52), (4.23, 0.57)):
            g.balok((xw - 0.45, fy_c - fw, 0.00), (xw + 0.35, fy_c + fw, Z_BEAM0 + 0.05), "NANO_ACP_Biru")

    # North (-X) parapet signage: royal-blue 3D "UNAIR" centered at Y=0 + circular UNAIR logo near NE corner (-> g06!)
    g = g06
    g.tulisan("UNAIR", (-HX - 0.04, 0.0, VC10), 1.70, "NANO_Biru_Huruf", tebal=0.16, arah="-yz", lebar_maks=9.0)
    children_06.append(uv_quad_object(
        "Emblem_UNAIR_North_NE", akar,
        (-HX - 0.05, 20.42, VC10 - 0.92),
        (-HX - 0.05, 18.58, VC10 - 0.92),
        (-HX - 0.05, 18.58, VC10 + 0.92),
        (-HX - 0.05, 20.42, VC10 + 0.92),
        "NANO_Emblem_Circle",
        coll=c_atap,
    ))

    # Selatan (+X): sepuluh jendela kecil attic (posisi dari foto drone; sisi utara tertutup huruf UNAIR)
    g = g03
    for wy in (-20.1, -15.4, -10.6, -5.7, -2.2, 2.2, 5.7, 10.6, 15.4, 20.1):
        z0, z1, w = VC10 - 0.98, VC10 + 0.98, 0.58
        g.balok((HX + 0.005, wy - w, z0), (HX + 0.035, wy + w, z1), "NANO_Interior_Gelap")
        g.balok((HX + 0.040, wy - w, z0), (HX + 0.055, wy + w, z1), "NANO_Kaca_Ribbon")
        for ya, yb, za, zb in ((-w - 0.08, w + 0.08, z1, z1 + 0.08), (-w - 0.08, w + 0.08, z0 - 0.08, z0),
                               (-w - 0.08, -w, z0, z1), (w, w + 0.08, z0, z1), (-0.03, 0.03, z0, z1), (-w, w, VC10 - 0.03, VC10 + 0.03)):
            g.balok((HX, wy + ya, za), (HX + 0.10, wy + yb, zb), "NANO_Mullion")

    # Lantai mundur di atas attic
    _lantai_mundur(g04, g_micro)

    # ================================================================== 6. FASAD BELAKANG / TIMUR (+Y = +26.422 m -> g03) + BLOK SERVIS/RAMP (-> g07)
    for sgn in (-1, 1):
        bx0, bx1 = sorted((sgn * 19.682, sgn * 18.132))
        g.balok((bx0, HY - 0.35, 0.00), (bx1, HY + 0.55, Z_BEAM1), "NANO_ACP_Biru")
        gx0, gx1 = sorted((sgn * 13.932, sgn * 12.582))
        g.balok((gx0, HY - 0.35, ZP + 1.00), (gx1, HY + 0.18, Z_BEAM0), "NANO_ACP_Abu_Sedang")
        cx0, cx1 = sorted((sgn * 5.532, sgn * 4.182))
        g.balok((cx0, HY - 0.35, ZP + 1.00), (cx1, HY + 0.42, Z_BEAM0), "NANO_ACP_Abu_Gelap")
        for loc_b, (u_a, u_b, np_typ) in enumerate([(sgn * 18.132, sgn * 13.932, 3), (sgn * 12.582, sgn * 5.532, 5)]):
            bay_idx = loc_b if sgn < 0 else (3 - loc_b)
            ua, ub = sorted((u_a, u_b))
            for fl in range(N_TYP):
                zf = Z_L2 + fl * H_TYP
                g.balok((ua, HY - 0.35, zf), (ub, HY + 0.04, zf + 1.90), "NANO_ACP_Putih")
                if fl >= 1:
                    tambah_ribbon_window(g, '+Y', HY, ua, ub, zf + 1.90, zf + H_TYP, np_typ, recess=0.28,
                                         g_micro=g_micro, rng_occ=rng_occ,
                                         awning_panes=AWNING_SLOTS.get(('+Y', fl, bay_idx)), g_int=g08)
                else:
                    g.balok((ua, HY - 0.35, zf + 1.90), (ub, HY + 0.02, zf + H_TYP), "NANO_ACP_Abu_Terang")
    g.balok((-19.682, HY - 0.35, Z_BEAM0), (19.682, HY + 0.55, Z_BEAM1), "NANO_ACP_Biru")
    g.balok((-4.182, HY - 0.35, ZP + 7.60), (4.182, HY + 0.06, Z_BEAM0), "NANO_ACP_Putih")
    for fx_c in (-2.082, +2.082):
        g.balok((fx_c - 0.40, HY - 0.20, ZP + 7.60), (fx_c + 0.40, HY + 0.45, Z_BEAM0 + 0.05), "NANO_ACP_Biru")

    # Attached East Service / Stair / Ramp Block (Y in [+26.422, +34.40], X in [-19.5, +22.482], Z = 0..8.0 m -> g07!)
    g = g07
    g.balok((-19.5, HY, 0.00), (22.482, 30.50, 7.60), "NANO_ACP_Putih")
    g.balok((-19.5, HY, 0.00), (22.482, 30.50, 1.00), "NANO_Andesit")
    # Stepped metal roof above inner service bay (Y = 26.422..30.55)
    for step_i, (sy0, sy1, sz) in enumerate([(HY, 28.45, 7.95), (28.45, 30.65, 7.45)]):
        g.balok((-19.65, sy0, sz - 0.25), (22.62, sy1, sz), "NANO_Atap_Service")
        g.balok((-19.72, sy0, sz - 0.12), (22.68, sy1, sz + 0.08), "NANO_ACP_Putih_Coping")
    # 3 dark rooftop louver hatches centered at X in [-4, +4]
    for hx in (-3.2, 0.0, +3.2):
        g.balok((hx - 1.15, 27.05, 7.92), (hx + 1.15, 29.75, 8.48), "NANO_ACP_Charcoal")
        g.balok((hx - 1.02, 27.18, 8.45), (hx + 1.02, 29.62, 8.56), "NANO_Louver")
    # Outer sloped service ramp / loading corridor (Y = 30.50..34.40) + concrete parapet wall + service doors
    g.balok((-19.5, 30.50, 0.00), (22.482, 34.40, 3.60), "NANO_ACP_Abu_Terang")
    g.balok((-19.5, 30.50, 0.00), (22.482, 34.40, 0.85), "NANO_Andesit")
    g.balok((-19.5, 33.90, 3.60), (22.482, 34.40, 4.95), "NANO_ACP_Putih")
    g.balok((-19.58, 33.86, 4.95), (22.54, 34.46, 5.15), "NANO_ACP_Putih_Coping")
    # Sloped ramp slab inside corridor
    ramp_pts_l = [(-17.5, 30.7, 0.10), (14.5, 30.7, 3.55), (14.5, 33.85, 3.55), (-17.5, 33.85, 0.10)]
    g.tambah(np.array(ramp_pts_l, float), np.array([[0, 1, 2, 3]], int), "NANO_Beton_Atap")
    # Service roller/metal doors along East face of outer corridor + corner bumper bollards + exterior concrete stair!
    for dx in (-15.0, -5.0, 5.0, 15.0):
        g.kotak((dx, 34.43, 1.45), (2.20, 0.10, 2.75), "NANO_Louver")
        g.kotak((dx, 34.46, 1.45), (2.34, 0.06, 2.86), "NANO_ACP_Charcoal")
        for s_b in (-1.38, 1.38):
            g.silinder((dx + s_b, 34.72, 0.02), (dx + s_b, 34.72, 0.92), 0.085, "NANO_Bollard_Yellow", 10)
            for bz in (0.28, 0.56, 0.80):
                g.silinder((dx + s_b, 34.72, bz), (dx + s_b, 34.72, bz + 0.10), 0.090, "NANO_Rubber_Black", 10)
    # Tangga beton eksterior + handrail stainless di ujung Tenggara blok servis (X=17.4..21.8, Y=34.4..35.7)
    n_st = 12
    for i_s in range(n_st):
        xs0 = 17.5 + i_s * 0.34
        z_t = 0.28 * (i_s + 1)
        g.balok((xs0, 34.40, 0.02), (xs0 + 0.35, 35.65, z_t), "NANO_Beton_Curb")
    g.balok((21.58, 34.40, 0.02), (22.50, 35.65, 3.60), "NANO_Beton_Curb")
    # Handrail luar tangga beton
    p_hr_b = (17.55, 35.56, 1.24)
    p_hr_t = (21.65, 35.56, 4.56)
    g.batang(p_hr_b, p_hr_t, 0.045, 0.045, "NANO_Stainless")
    g.batang((17.55, 35.56, 0.78), (21.65, 35.56, 4.10), 0.032, 0.032, "NANO_Stainless")
    for k_p in range(5):
        ft = k_p / 4.0
        px_p = 17.55 + ft * (21.65 - 17.55)
        pz_p = 0.28 + ft * (3.60 - 0.28)
        g.silinder((px_p, 35.56, pz_p), (px_p, 35.56, pz_p + 0.96), 0.025, "NANO_Stainless", 8)
    g.batang((21.65, 35.56, 4.56), (22.48, 35.56, 4.56), 0.045, 0.045, "NANO_Stainless")
    g.silinder((22.44, 35.56, 3.60), (22.44, 35.56, 4.56), 0.025, "NANO_Stainless", 8)
    # Pintu akses servis di puncak tangga beton pada parapet timur
    g.kotak((22.02, 34.43, 4.26), (0.86, 0.08, 1.28), "NANO_Louver")
    g.kotak((22.02, 34.46, 4.26), (0.96, 0.05, 1.36), "NANO_ACP_Charcoal")

    # ================================================================== 7. ATAP 1:1 DENGAN sat_z20_nano.jpg
    # 7A. Central-West Open Wireframe Pyramidal Space-Frame Skylight Truss (-> g04)
    g = g04
    px_c, py_c = 0.0, -6.0
    curb_hw = 9.4
    z_curb0, z_curb1 = Z_ROOF, Z_ROOF + 2.50
    g.balok((px_c - curb_hw, py_c - curb_hw, z_curb0), (px_c + curb_hw, py_c - 8.5, z_curb1), "NANO_Beton_Curb")
    g.balok((px_c - curb_hw, py_c + 8.5, z_curb0), (px_c + curb_hw, py_c + curb_hw, z_curb1), "NANO_Beton_Curb")
    g.balok((px_c - curb_hw, py_c - 8.5, z_curb0), (px_c - 8.5, py_c + 8.5, z_curb1), "NANO_Beton_Curb")
    g.balok((px_c + 8.5, py_c - 8.5, z_curb0), (px_c + curb_hw, py_c + 8.5, z_curb1), "NANO_Beton_Curb")
    g.balok((px_c - 8.5, py_c - 8.5, z_curb0 - 0.05), (px_c + 8.5, py_c + 8.5, z_curb0 + 0.12), "NANO_Interior_Gelap")
    g.balok((px_c - 8.5, py_c - 8.5, Z_ROOF + 0.95), (px_c + 8.5, py_c + 8.5, Z_ROOF + 1.05), "NANO_Kaca_Skylight")
    for k in range(6):
        off = -8.5 + k * (17.0 / 5.0)
        g.batang((px_c + off, py_c - 8.5, Z_ROOF + 1.15), (px_c + off, py_c + 8.5, Z_ROOF + 1.15), 0.16, 0.22, "NANO_Baja_Putih")
        g.batang((px_c - 8.5, py_c + off, Z_ROOF + 1.15), (px_c + 8.5, py_c + off, Z_ROOF + 1.15), 0.16, 0.22, "NANO_Baja_Putih")
    for ix in range(5):
        for iy in range(5):
            xa, xb = px_c - 8.5 + ix * 3.4, px_c - 8.5 + (ix + 1) * 3.4
            ya, yb = py_c - 8.5 + iy * 3.4, py_c - 8.5 + (iy + 1) * 3.4
            g.batang((xa, ya, Z_ROOF + 1.10), (xb, yb, Z_ROOF + 1.10), 0.07, 0.07, "NANO_Baja_Putih")
            g.batang((xb, ya, Z_ROOF + 1.10), (xa, yb, Z_ROOF + 1.10), 0.07, 0.07, "NANO_Baja_Putih")

    apex = np.array([px_c, py_c, Z_PUNCAK], float)
    # Tritisan putih lebar 22 m: pelat terang di atas, sisi bawah gelap, bertumpu pada kolom pendek
    hw_e, hw_i, z_e1 = 11.0, 8.7, Z_TRITIS + 0.42
    for x0, y0, x1, y1 in ((-hw_e, -hw_e, hw_e, -hw_i), (-hw_e, hw_i, hw_e, hw_e), (-hw_e, -hw_i, -hw_i, hw_i), (hw_i, -hw_i, hw_e, hw_i)):
        g.balok((px_c + x0, py_c + y0, Z_TRITIS + 0.06), (px_c + x1, py_c + y1, z_e1), "NANO_ACP_Putih_Coping")
        g.balok((px_c + x0 + 0.12 * (x0 == -hw_e), py_c + y0 + 0.12 * (y0 == -hw_e), Z_TRITIS),
                (px_c + x1 - 0.12 * (x1 == hw_e), py_c + y1 - 0.12 * (y1 == hw_e), Z_TRITIS + 0.06), "NANO_Baja_Gelap")
    for k in range(5):
        s_k = -9.0 + k * 4.5
        for cx_k, cy_k in ((s_k, -9.0), (s_k, 9.0), (-9.0, s_k), (9.0, s_k)):
            g.kotak((px_c + cx_k, py_c + cy_k, 0.5 * (z_curb1 + Z_TRITIS)), (0.32, 0.32, Z_TRITIS - z_curb1), "NANO_ACP_Putih")
    c_b = 9.75
    corners_base = [np.array([px_c + sx * c_b, py_c + sy * c_b, z_e1 + 0.12]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    mero_nodes = {}
    def _reg_node(pt, rad):
        key = (round(float(pt[0]), 2), round(float(pt[1]), 2), round(float(pt[2]), 2))
        if key not in mero_nodes or rad > mero_nodes[key][1]:
            mero_nodes[key] = (np.array(pt, float), rad)

    # Base ring beam + 4 primary hip beams
    for k in range(4):
        c0, c1 = corners_base[k], corners_base[(k + 1) % 4]
        g.batang(c0, c1, 0.28, 0.28, "NANO_Baja_Putih")
        g.batang(c0, apex, 0.28, 0.28, "NANO_Baja_Putih")
        _reg_node(c0, 0.25)
        mid_b = 0.5 * (c0 + c1)
        g.batang(mid_b, apex, 0.20, 0.20, "NANO_Baja_Putih")
        _reg_node(mid_b, 0.22)

    # 3 stepped horizontal lattice rings + diagonal truss chords on EVERY slope
    fracs = [0.0, 0.25, 0.50, 0.75, 1.0]
    for r_idx in range(len(fracs) - 1):
        t0, t1 = fracs[r_idx], fracs[r_idx + 1]
        if r_idx > 0:
            ring0 = [cb + (apex - cb) * t0 for cb in corners_base]
            for k in range(4):
                g.batang(ring0[k], ring0[(k + 1) % 4], 0.20, 0.20, "NANO_Baja_Putih")
                _reg_node(ring0[k], 0.22)
        n_div = max(1, 4 - r_idx)
        for k in range(4):
            a0 = corners_base[k] + (apex - corners_base[k]) * t0
            b0 = corners_base[(k + 1) % 4] + (apex - corners_base[(k + 1) % 4]) * t0
            a1 = corners_base[k] + (apex - corners_base[k]) * t1
            b1 = corners_base[(k + 1) % 4] + (apex - corners_base[(k + 1) % 4]) * t1
            for j in range(n_div):
                u0, u1 = j / n_div, (j + 1) / n_div
                p00 = a0 + (b0 - a0) * u0
                p10 = a0 + (b0 - a0) * u1
                p01 = a1 + (b1 - a1) * u0
                p11 = a1 + (b1 - a1) * u1
                _reg_node(p00, 0.16)
                _reg_node(p10, 0.16)
                _reg_node(p01, 0.16)
                _reg_node(p11, 0.16)
                if j > 0:
                    g.batang(p00, p01, 0.12, 0.12, "NANO_Baja_Putih")
                g.batang(p00, p11, 0.095, 0.095, "NANO_Baja_Putih")
                g.batang(p10, p01, 0.095, 0.095, "NANO_Baja_Putih")

    # Place MERO spherical hubs at EVERY registered vertex intersection
    for pt_n, rad_n in mero_nodes.values():
        g_micro.bola(pt_n, rad_n, "NANO_Stainless", n=10, m=6)
        g_micro.silinder(pt_n + np.array([0, 0, -rad_n * 0.8]), pt_n + np.array([0, 0, rad_n * 0.8]), rad_n * 0.65, "NANO_C60_Text", 8)

    # Sculpted apex hub + lightning rod finial + GLOWING RED aviation warning beacon!
    g.bola(apex, 0.36, "NANO_Stainless", n=14, m=8)
    g.kotak(apex + np.array([0, 0, -0.05]), (0.56, 0.56, 0.24), "NANO_Baja_Gelap")
    g.silinder(apex + np.array([0, 0, 0.15]), apex + np.array([0, 0, 2.58]), 0.036, "NANO_Stainless", 10)
    # Aviation obstruction beacon
    b_top = apex + np.array([0, 0, 2.60])
    g.silinder(b_top - np.array([0, 0, 0.06]), b_top + np.array([0, 0, 0.04]), 0.115, "NANO_Baja_Gelap", 12)
    g_micro.bola(b_top + np.array([0, 0, 0.12]), 0.105, "NANO_Beacon_Red", n=12, m=8)
    g_micro.silinder(b_top + np.array([0, 0, 0.22]), b_top + np.array([0, 0, 0.42]), 0.015, "NANO_Stainless", 6, r2=0.002)

    # 7B. East-Half Hipped White Metal Roof + 8 Solar PV (PLTS) Banks (-> g05)
    g = g05
    hx0, hx1 = -17.5, 17.5
    hy0, hy1 = 8.0, 23.0
    rx0, rx1 = -10.5, 10.5
    ry_mid = 15.5
    ze, zr = Z_ROOF + 1.10, Z_ROOF + 4.80
    # Supporting white perimeter attic wall beneath eave
    g.balok((hx0 + 0.2, hy0 + 0.2, Z_ROOF), (hx1 - 0.2, hy1 - 0.2, ze), "NANO_ACP_Putih")
    # 4 explicit hipped roof planes with crisp standing-seam UV alignment running down slope!
    e_nw = (hx0, hy0, ze)
    e_ne = (hx0, hy1, ze)
    e_se = (hx1, hy1, ze)
    e_sw = (hx1, hy0, ze)
    r_n = (rx0, ry_mid, zr)
    r_s = (rx1, ry_mid, zr)
    # West (-Y) trapezoid slope
    tambah_quad_uv(g, e_nw, e_sw, r_s, r_n, "NANO_Atap_Metal", (0, 0), (35.0, 0), (28.0, 8.36), (7.0, 8.36))
    # East (+Y) trapezoid slope
    tambah_quad_uv(g, e_se, e_ne, r_n, r_s, "NANO_Atap_Metal", (0, 0), (35.0, 0), (28.0, 8.36), (7.0, 8.36))
    # North (-X) hip triangle (degenerate quad ok? No, use triangle!)
    g.tambah(np.array([e_ne, e_nw, r_n], float), np.array([[0, 1, 2]], int), "NANO_Atap_Metal",
             uv=np.array([[0, 0], [15.0, 0], [7.5, 7.9]], float))
    # South (+X) hip triangle
    g.tambah(np.array([e_sw, e_se, r_s], float), np.array([[0, 1, 2]], int), "NANO_Atap_Metal",
             uv=np.array([[0, 0], [15.0, 0], [7.5, 7.9]], float))
    # Multi-layered 3D standing-seam ridge & hip flashing caps + physical standing-seam ribs + box gutters!
    g.batang(r_n, r_s, 0.42, 0.16, "NANO_ACP_Putih_Coping")
    g.batang((r_n[0], r_n[1], r_n[2] + 0.09), (r_s[0], r_s[1], r_s[2] + 0.09), 0.14, 0.12, "NANO_Stainless")
    for ea, ra in [(e_nw, r_n), (e_ne, r_n), (e_sw, r_s), (e_se, r_s)]:
        g.batang(ea, ra, 0.32, 0.14, "NANO_ACP_Putih_Coping")
        g.batang((ea[0], ea[1], ea[2] + 0.08), (ra[0], ra[1], ra[2] + 0.08), 0.09, 0.09, "NANO_Stainless")
    # Physical 3D standing-seam ribs running down both East/West trapezoidal slopes
    for rib_x in np.linspace(rx0 + 0.6, rx1 - 0.6, 17):
        g_micro.batang((rib_x, hy0 + 0.05, ze + 0.03), (rib_x, ry_mid - 0.10, zr + 0.03), 0.042, 0.048, "NANO_Atap_Metal")
        g_micro.batang((rib_x, hy1 - 0.05, ze + 0.03), (rib_x, ry_mid + 0.10, zr + 0.03), 0.042, 0.048, "NANO_Atap_Metal")
    # Perimeter metal box gutters + corner rainwater downspouts
    for ea, eb, ox, oy in [
        (e_nw, e_sw, 0.0, -0.22), (e_sw, e_se, 0.22, 0.0),
        (e_se, e_ne, 0.0, 0.22), (e_ne, e_nw, -0.22, 0.0),
    ]:
        g.batang(ea, eb, 0.26, 0.22, "NANO_ACP_Putih_Coping")
        g.batang((ea[0] + ox, ea[1] + oy, ze - 0.12), (eb[0] + ox, eb[1] + oy, ze - 0.12), 0.22, 0.20, "NANO_Galvanized")
        g.batang((ea[0] + ox, ea[1] + oy, ze - 0.02), (eb[0] + ox, eb[1] + oy, ze - 0.02), 0.14, 0.05, "NANO_Interior_Gelap")
    for dx_ds, dy_ds in [(hx0 - 0.18, hy0 - 0.18), (hx1 + 0.18, hy0 - 0.18), (hx0 - 0.18, hy1 + 0.18), (hx1 + 0.18, hy1 + 0.18)]:
        g.silinder((dx_ds, dy_ds, Z_ROOF), (dx_ds, dy_ds, ze - 0.12), 0.058, "NANO_Galvanized", 8)

    # 8 Solar PV Banks (4 West slope + 4 East slope), mathematically flush +0.14 m above sloped planes!
    slope_dy = ry_mid - hy0  # 7.5 m
    slope_dz = zr - ze       # 3.7 m
    slope_len_ratio = math.hypot(slope_dy, slope_dz) / slope_dy
    pv_banks_x = [(-9.5, -7.5, 2), (-6.0, -2.0, 4), (-0.5, 3.2, 3), (4.8, 8.5, 3)]
    for side in (-1, 1):
        # side = -1 -> West (-Y) slope (Y in [11.0, 16.2]); side = +1 -> East (+Y) slope (Y in [17.8, 23.0])
        y_low = 9.5 if side < 0 else 21.5
        y_hi = 14.7 if side < 0 else 16.3
        # Outward unit normal of slope
        if side < 0:
            nrm_s = np.array([0.0, -slope_dz, slope_dy], float)
            t_up = np.array([0.0, slope_dy, slope_dz], float)
        else:
            nrm_s = np.array([0.0, slope_dz, slope_dy], float)
            t_up = np.array([0.0, -slope_dy, slope_dz], float)
        nrm_s /= np.linalg.norm(nrm_s)
        t_up /= np.linalg.norm(t_up)

        def _roof_pt(x, y):
            dist_from_eave = (y - hy0) if side < 0 else (hy1 - y)
            return np.array([x, y, ze + (dist_from_eave / slope_dy) * slope_dz], float)

        for (bx0, bx1, n_cols) in pv_banks_x:
            n_rows = 3
            # Aluminum mounting rails running along X (2 rails per row) with stand-off feet touching roof
            for r_i in range(n_rows):
                f_a = (r_i + 0.25) / n_rows
                f_b = (r_i + 0.75) / n_rows
                for f_r in (f_a, f_b):
                    yr = y_low + (y_hi - y_low) * f_r
                    pa = _roof_pt(bx0, yr) + nrm_s * 0.08
                    pb = _roof_pt(bx1, yr) + nrm_s * 0.08
                    g.batang(pa, pb, 0.055, 0.055, "NANO_PLTS_Frame", atas=nrm_s)
                    for fx_r in np.linspace(bx0 + 0.15, bx1 - 0.15, max(2, n_cols)):
                        pf = _roof_pt(fx_r, yr)
                        g.batang(pf, pf + nrm_s * 0.08, 0.05, 0.05, "NANO_PLTS_Frame")
            # Individual PV modules with exact [0..1] UV per module
            dx = (bx1 - bx0) / n_cols
            dy_step = (y_hi - y_low) / n_rows
            for c_i in range(n_cols):
                for r_i in range(n_rows):
                    mx0 = bx0 + c_i * dx + 0.03
                    mx1 = bx0 + (c_i + 1) * dx - 0.03
                    my0 = y_low + r_i * dy_step + (0.035 if side < 0 else -0.035)
                    my1 = y_low + (r_i + 1) * dy_step + (-0.035 if side < 0 else 0.035)
                    p00 = _roof_pt(mx0, my0) + nrm_s * 0.14
                    p10 = _roof_pt(mx1, my0) + nrm_s * 0.14
                    p11 = _roof_pt(mx1, my1) + nrm_s * 0.14
                    p01 = _roof_pt(mx0, my1) + nrm_s * 0.14
                    # Frame backing slab slightly beneath panel top
                    g.batang(0.5 * (p00 + p01) - nrm_s * 0.022, 0.5 * (p10 + p11) - nrm_s * 0.022,
                             abs(my1 - my0) * slope_len_ratio, 0.038, "NANO_PLTS_Frame", atas=nrm_s)
                    # Top textured PV cell face (correct outward winding!)
                    if side < 0:
                        tambah_quad_uv(g, p00 + nrm_s * 0.002, p10 + nrm_s * 0.002, p11 + nrm_s * 0.002, p01 + nrm_s * 0.002, "NANO_PLTS")
                    else:
                        tambah_quad_uv(g, p10 + nrm_s * 0.002, p00 + nrm_s * 0.002, p01 + nrm_s * 0.002, p11 + nrm_s * 0.002, "NANO_PLTS")

    # 7C. North Flat-Deck 2-Row Solar PV Array (X in [-17.2, -12.5], Y in [-3.5, +8.0], ~20 panels!)
    tilt = math.radians(16.0)
    n_fl = np.array([math.sin(tilt), 0.0, math.cos(tilt)], float)
    for row_x in (-16.2, -13.6):
        n_mod = 10
        y_vals = np.linspace(-6.7, 4.8, n_mod + 1)
        # Longitudinal A-frame rails + legs
        for side_h, dx_r, dz_r in [(-0.78, -0.78, 0.38), (0.78, 0.78, 0.84)]:
            g.batang((row_x + dx_r, -6.6, Z_ROOF + dz_r), (row_x + dx_r, 4.7, Z_ROOF + dz_r), 0.055, 0.055, "NANO_PLTS_Frame")
            for ly_r in (-6.4, -3.6, -0.8, 2.0, 4.5):
                g.batang((row_x + dx_r, ly_r, Z_ROOF), (row_x + dx_r, ly_r, Z_ROOF + dz_r), 0.055, 0.055, "NANO_PLTS_Frame")
        for i in range(n_mod):
            ya, yb = y_vals[i] + 0.03, y_vals[i + 1] - 0.03
            p00 = np.array([row_x - 0.88, ya, Z_ROOF + 0.36])
            p01 = np.array([row_x + 0.88, ya, Z_ROOF + 0.86])
            p11 = np.array([row_x + 0.88, yb, Z_ROOF + 0.86])
            p10 = np.array([row_x - 0.88, yb, Z_ROOF + 0.36])
            g.batang(0.5 * (p00 + p01) - n_fl * 0.022, 0.5 * (p10 + p11) - n_fl * 0.022,
                     1.82, 0.04, "NANO_PLTS_Frame", atas=n_fl)
            tambah_quad_uv(g, p00 + n_fl * 0.002, p10 + n_fl * 0.002, p11 + n_fl * 0.002, p01 + n_fl * 0.002, "NANO_PLTS")

    # Galvanized DC solar cable conduit trays + 2 gray PV combiner/inverter cabinets!
    # Tray along West eave wall of hipped roof connecting all 4 West PV banks -> East inverter cabinet
    g.batang((-10.0, 7.75, Z_ROOF + 0.30), (9.0, 7.75, Z_ROOF + 0.30), 0.22, 0.07, "NANO_Galvanized")
    g.batang((-10.0, 7.75, Z_ROOF + 0.35), (9.0, 7.75, Z_ROOF + 0.35), 0.08, 0.04, "NANO_Rubber_Black")
    for x_drop in (-8.5, -4.0, 1.3, 6.6):
        g.batang((x_drop, 7.75, Z_ROOF + 0.32), (x_drop, 8.02, ze + 0.05), 0.08, 0.08, "NANO_Galvanized")
    # Tray along North flat-deck PV array -> North inverter cabinet
    g.batang((-16.2, 6.70, Z_ROOF + 0.22), (-11.2, 6.70, Z_ROOF + 0.22), 0.20, 0.06, "NANO_Galvanized")
    for tx_n in (-16.2, -13.6):
        g.batang((tx_n, -6.6, Z_ROOF + 0.16), (tx_n, 6.70, Z_ROOF + 0.16), 0.14, 0.05, "NANO_Galvanized")
        g.batang((tx_n, -6.6, Z_ROOF + 0.20), (tx_n, 6.70, Z_ROOF + 0.20), 0.06, 0.03, "NANO_Rubber_Black")
    # 2 Gray PV Combiner/Inverter Cabinets (facing -Y catwalk!) — digeser ke X=7.6 agar bersih terpisah dari tangga!
    tambah_combiner_cabinet(g, 7.6, 7.58, Z_ROOF, rot_deg=0.0)
    tambah_combiner_cabinet(g, -11.4, 7.45, Z_ROOF, rot_deg=0.0)
    # Panel detail belakang kabinet agar tetap rapi dari sisi atap pelana timur
    g.kotak((7.6, 7.81, Z_ROOF + 1.02), (0.64, 0.025, 0.36), "NANO_Louver")
    g.kotak((-11.4, 7.68, Z_ROOF + 1.02), (0.64, 0.025, 0.36), "NANO_Louver")
    # Conduit riser tying East cabinet cleanly to rooftop cable tray & North cabinet to tray
    g.silinder((7.35, 7.75, Z_ROOF + 0.30), (7.35, 7.60, Z_ROOF + 0.56), 0.032, "NANO_Galvanized", 8)
    g.silinder((-11.4, 6.70, Z_ROOF + 0.22), (-11.4, 7.25, Z_ROOF + 0.55), 0.032, "NANO_Galvanized", 8)

    # Galvanized steel rooftop maintenance catwalk + bright YELLOW safety handrail along Y=8.05 service aisle! (-> g09 MEP!)
    # Berakhir tepat di X=12.55 dan menyambung mulus ke tangga baja naik ke landing pintu kaca Taman Diskusi L11!
    g = g09
    cw_x0, cw_x1, cw_yc = -11.8, 12.55, 6.55
    g.balok((cw_x0, cw_yc - 0.48, Z_ROOF + 0.16), (cw_x1, cw_yc + 0.48, Z_ROOF + 0.21), "NANO_Galvanized")
    # Grating cross-ribs & support feet
    for cx_r in np.linspace(cw_x0 + 0.2, cw_x1 - 0.2, 48):
        g_micro.kotak((cx_r, cw_yc, Z_ROOF + 0.215), (0.04, 0.92, 0.016), "NANO_Baja_Gelap")
    for cx_f in np.linspace(cw_x0 + 0.3, cw_x1 - 0.3, 13):
        for sy_f in (-0.42, 0.42):
            g.kotak((cx_f, cw_yc + sy_f, Z_ROOF + 0.08), (0.08, 0.08, 0.16), "NANO_Galvanized")
    # Toe-boards & yellow double tubular safety handrail along BOTH sides of catwalk
    for sy_h in (-0.46, 0.46):
        g.kotak((0.5 * (cw_x0 + cw_x1), cw_yc + sy_h, Z_ROOF + 0.28), (cw_x1 - cw_x0, 0.028, 0.12), "NANO_Safety_Yellow")
        g.silinder((cw_x0, cw_yc + sy_h, Z_ROOF + 0.72), (cw_x1, cw_yc + sy_h, Z_ROOF + 0.72), 0.022, "NANO_Safety_Yellow", 8)
        g.silinder((cw_x0, cw_yc + sy_h, Z_ROOF + 1.24), (cw_x1, cw_yc + sy_h, Z_ROOF + 1.24), 0.028, "NANO_Safety_Yellow", 8)
        for px_h in np.linspace(cw_x0, cw_x1, 14):
            g.silinder((px_h, cw_yc + sy_h, Z_ROOF + 0.21), (px_h, cw_yc + sy_h, Z_ROOF + 1.24), 0.024, "NANO_Safety_Yellow", 8)

    # 7D. 3 VRV AC Condenser Banks (60 unit!) + Tangki Air Putih + Unistrut Refrigerant Pipe Headers!
    # NW Bank: 2 rows x 10 units + water tank at (-11.5, -19.5)
    for rx in (-16.6, -14.1):
        for idx_y, ry in enumerate(np.linspace(-20.0, -9.2, 8)):
            tambah_unit_vrv(g, rx, ry, Z_ROOF, rot_deg=90.0, g_micro=g_micro, blade_rot=(idx_y * 37.0 + rx * 11.0) % 360.0)
    # NW Bank Unistrut rack + bundled insulated copper/gray refrigerant pipes -> pyramid curb wall hood
    for ry_u in np.linspace(-19.5, -9.4, 5):
        g.kotak((-15.35, ry_u, Z_ROOF + 0.42), (0.95, 0.07, 0.07), "NANO_Galvanized")
        for sx_u in (-0.42, 0.42):
            g.kotak((-15.35 + sx_u, ry_u, Z_ROOF + 0.21), (0.06, 0.06, 0.42), "NANO_Galvanized")
    for ox_p, zp_p, rp_p, mat_p in [(-0.22, 0.51, 0.055, "NANO_Pipe_Insul"), (-0.06, 0.50, 0.036, "NANO_Pipe_Copper"),
                                     (0.10, 0.50, 0.036, "NANO_Pipe_Copper"), (0.26, 0.51, 0.052, "NANO_Pipe_Insul")]:
        g.silinder((-15.35 + ox_p, -20.2, Z_ROOF + zp_p), (-15.35 + ox_p, -8.4, Z_ROOF + zp_p), rp_p, mat_p, 8)
    # Branch header into NW pyramid curb penetration hood
    g.balok((-15.65, -8.6, Z_ROOF + 0.35), (-15.05, -7.8, Z_ROOF + 0.90), "NANO_Galvanized")
    g.silinder((-15.35, -8.0, Z_ROOF + 0.52), (-9.40, -8.0, Z_ROOF + 0.52), 0.058, "NANO_Pipe_Insul", 8)
    g.silinder((-15.35, -8.16, Z_ROOF + 0.52), (-9.40, -8.16, Z_ROOF + 0.52), 0.036, "NANO_Pipe_Copper", 8)

    g.silinder((-11.5, -19.5, Z_ROOF), (-11.5, -19.5, Z_ROOF + 0.25), 0.82, "NANO_Beton_Curb", 16)
    g.silinder((-11.5, -19.5, Z_ROOF + 0.25), (-11.5, -19.5, Z_ROOF + 1.85), 0.75, "NANO_Toren_Putih", 24)
    g.silinder((-11.5, -19.5, Z_ROOF + 1.85), (-11.5, -19.5, Z_ROOF + 2.02), 0.28, "NANO_Toren_Putih", 16)

    # West Bank: 2 columns x 11 units + Unistrut rack + headers
    for ry in (-20.4, -17.8):
        for idx_x, rx in enumerate(np.linspace(-8.4, 8.0, 11)):
            tambah_unit_vrv(g, rx, ry, Z_ROOF, rot_deg=0.0, g_micro=g_micro, blade_rot=(idx_x * 43.0 + ry * 9.0) % 360.0)
    for rx_u in np.linspace(-8.0, 7.6, 7):
        g.kotak((rx_u, -19.1, Z_ROOF + 0.42), (0.07, 0.95, 0.07), "NANO_Galvanized")
        for sy_u in (-0.42, 0.42):
            g.kotak((rx_u, -19.1 + sy_u, Z_ROOF + 0.21), (0.06, 0.06, 0.42), "NANO_Galvanized")
    for oy_p, zp_p, rp_p, mat_p in [(-0.22, 0.51, 0.055, "NANO_Pipe_Insul"), (-0.06, 0.50, 0.036, "NANO_Pipe_Copper"),
                                     (0.10, 0.50, 0.036, "NANO_Pipe_Copper"), (0.26, 0.51, 0.052, "NANO_Pipe_Insul")]:
        g.silinder((-8.6, -19.1 + oy_p, Z_ROOF + zp_p), (8.4, -19.1 + oy_p, Z_ROOF + zp_p), rp_p, mat_p, 8)
    g.silinder((0.0, -18.9, Z_ROOF + 0.52), (0.0, -15.4, Z_ROOF + 0.52), 0.058, "NANO_Pipe_Insul", 8)
    g.silinder((0.18, -18.9, Z_ROOF + 0.52), (0.18, -15.4, Z_ROOF + 0.52), 0.036, "NANO_Pipe_Copper", 8)

    # SW Bank: 2 rows x 9 units + Unistrut rack + headers routing into mechanical bulkhead!
    for rx in (13.3, 15.6):
        for idx_y, ry in enumerate(np.linspace(-20.4, -10.0, 9)):
            tambah_unit_vrv(g, rx, ry, Z_ROOF, rot_deg=90.0, g_micro=g_micro, blade_rot=(idx_y * 29.0 + rx * 17.0) % 360.0)
    for ry_u in np.linspace(-19.8, -10.2, 5):
        g.kotak((14.45, ry_u, Z_ROOF + 0.42), (0.95, 0.07, 0.07), "NANO_Galvanized")
        for sx_u in (-0.42, 0.42):
            g.kotak((14.45 + sx_u, ry_u, Z_ROOF + 0.21), (0.06, 0.06, 0.42), "NANO_Galvanized")
    for ox_p, zp_p, rp_p, mat_p in [(-0.22, 0.51, 0.055, "NANO_Pipe_Insul"), (-0.06, 0.50, 0.036, "NANO_Pipe_Copper"),
                                     (0.10, 0.50, 0.036, "NANO_Pipe_Copper"), (0.26, 0.51, 0.052, "NANO_Pipe_Insul")]:
        g.silinder((14.45 + ox_p, -20.5, Z_ROOF + zp_p), (14.45 + ox_p, -6.0, Z_ROOF + zp_p), rp_p, mat_p, 8)
    g.balok((14.08, -6.4, Z_ROOF + 0.30), (14.82, -5.98, Z_ROOF + 0.88), "NANO_Galvanized")

    # 7E. South-Center Mechanical Penthouse / Stair Bulkhead (-> g04)
    g = g04
    g.balok((12.0, -6.0, Z_ROOF), (16.6, 3.0, Z_ROOF + 1.10), "NANO_ACP_Putih")
    g.balok((11.88, -6.12, Z_ROOF + 1.10), (16.72, 3.12, Z_ROOF + 1.24), "NANO_ACP_Putih_Coping")
    g.kotak((14.3, -6.04, Z_ROOF + 0.60), (1.10, 0.08, 0.80), "NANO_Louver")

    # 7F. Isi ruang di balik lima panel kaca lantai mundur (dulu salah dibaca sebagai kotak kaca kecil di tepi attic)
    cx_a, cx_b, cy_a, cy_b = 14.40, 18.90, -21.2, -0.4
    z_cf, z_cr0 = Z_TERAS + 0.14, Z_SB - 1.10
    for sx_w in np.linspace(cx_a + 0.42, cx_b - 0.42, 16):
        g_micro.balok((sx_w - 0.055, cy_a + 0.32, z_cr0 - 0.14), (sx_w + 0.055, cy_b - 0.32, z_cr0 - 0.05), "NANO_Wood_Slat")
    # Interior lantai, planter indoor & meja diskusi konservatori -> g08!
    g = g08
    g.balok((cx_a + 0.25, cy_a + 0.25, Z_TERAS), (cx_b - 0.25, cy_b - 0.25, z_cf), "NANO_Granit_Step")
    for p_i, p_y in enumerate((-18.8, -14.0, -9.2, -4.4)):
        g.balok((cx_a + 0.55, p_y - 0.92, z_cf), (cx_a + 1.42, p_y + 0.92, z_cf + 0.56), "NANO_Pot_Gelap")
        g.balok((cx_a + 0.62, p_y - 0.85, z_cf + 0.52), (cx_a + 1.35, p_y + 0.85, z_cf + 0.58), "NANO_Tanah")
        semak_daun_3d(g, (cx_a + 0.98, p_y, z_cf + 0.58), 0.38, 0.72, 0.68, n_leaf=40, seed=700 + p_i)
    for t_y in (-18.6, -14.4, -10.2, -6.0, -2.2):
        tx_c = 17.20
        g.balok((tx_c - 0.55, t_y - 0.78, z_cf), (tx_c + 0.55, t_y - 0.62, z_cf + 0.72), "NANO_Beton_Meja")
        g.balok((tx_c - 0.55, t_y + 0.62, z_cf), (tx_c + 0.55, t_y + 0.78, z_cf + 0.72), "NANO_Beton_Meja")
        g.balok((tx_c - 0.68, t_y - 1.12, z_cf + 0.72), (tx_c + 0.68, t_y + 1.12, z_cf + 0.80), "NANO_Wood_Slat")
        for sb_x in (-1.02, 1.02):
            g.balok((tx_c + sb_x - 0.16, t_y - 0.92, z_cf), (tx_c + sb_x + 0.16, t_y - 0.78, z_cf + 0.42), "NANO_Beton_Meja")
            g.balok((tx_c + sb_x - 0.16, t_y + 0.78, z_cf), (tx_c + sb_x + 0.16, t_y + 0.92, z_cf + 0.42), "NANO_Beton_Meja")
            g.balok((tx_c + sb_x - 0.21, t_y - 1.00, z_cf + 0.42), (tx_c + sb_x + 0.21, t_y + 1.00, z_cf + 0.48), "NANO_Wood_Slat")
    for p_y in (-19.0, -14.9, -10.8, -6.7, -2.6):
        for px_pd in (16.3, 17.8):
            g_micro.silinder((px_pd, p_y, Z_TERAS + 2.28), (px_pd, p_y, z_cr0 - 0.12), 0.014, "NANO_Baja_Gelap", 6)
            g_micro.silinder((px_pd, p_y, Z_TERAS + 2.12), (px_pd, p_y, Z_TERAS + 2.32), 0.24, "NANO_Baja_Gelap", 12, r2=0.07)
            g_micro.silinder((px_pd, p_y, Z_TERAS + 2.10), (px_pd, p_y, Z_TERAS + 2.15), 0.19, "NANO_Pendant_Warm", 12)

    # 7G. 4 Corner Franklin Lightning Rod Masts (-> g04) + East Ridge Arresters (-> g05)
    for lx in (-HX + 0.45, HX - 0.45):
        for ly in (-HY + 0.45, HY - 0.45):
            g.silinder((lx, ly, Z_PARAPET), (lx, ly, Z_PARAPET + 0.18), 0.12, "NANO_Baja_Gelap", 10)
            g.silinder((lx, ly, Z_PARAPET + 0.18), (lx, ly, Z_PARAPET + 3.05), 0.028, "NANO_Stainless", 8)
            g.silinder((lx, ly, Z_PARAPET + 2.95), (lx, ly, Z_PARAPET + 3.25), 0.015, "NANO_Stainless", 6, r2=0.002)
    for ax in (-8.5, 8.5):
        g05.silinder((ax, ry_mid, zr), (ax, ry_mid, zr + 2.10), 0.024, "NANO_Stainless", 8)

    # ================================================================== 8. ELEVATED ASPAL DROP-OFF DRIVEWAY + RAMP UTARA + RAMP SELATAN + OPEN T-JUNCTION KE GANG SERVIS ANNEX, TANGGA AGUNG, MONUMEN C60, KANOPI & LOBBY!
    # --- 8A. Elevated Asphalt Drop-Off Deck (X in [-14.00, +12.30], Y = -32.72..-27.72, Z = Z_PODIUM = 1.36 m -> g02!)
    g = g02
    g.balok((-14.00, -32.85, 0.00), (12.30, -26.42, Z_PODIUM - 0.04), "NANO_Andesit")
    g.balok((-14.00, -32.72, Z_PODIUM - 0.04), (12.30, -27.72, Z_PODIUM), "NANO_Aspal")
    # Pale granite front curb along drop-off West edge (Y = -32.86..-32.72)
    g.balok((-14.00, -32.86, Z_PODIUM - 0.04), (12.30, -32.72, Z_PODIUM + 0.01), "NANO_Granit_Step")

    # North & South Sloped Asphalt Entry/Exit Ramps + Flat South Exit Driveway (-> g01 Tapak!)
    g = g01

    # North Sloped Asphalt Entry Ramp (X = -24.40 -> -14.00, length 10.40 m, slope 12.9%, Y = -32.72..-27.72)
    ramp_len_n = math.hypot(10.40, Z_PODIUM - 0.018)
    tambah_quad_uv(
        g,
        (-24.40, -32.72, 0.018), (-14.00, -32.72, Z_PODIUM),
        (-14.00, -27.72, Z_PODIUM), (-24.40, -27.72, 0.018),
        "NANO_Aspal",
        (0.0, 0.0), (ramp_len_n, 0.0), (ramp_len_n, 5.0), (0.0, 5.0),
    )
    # Closed solid andesite triangular side wedges under North ramp
    g.tambah(np.array([
        (-24.40, -32.72, 0.00), (-14.00, -32.72, 0.00), (-14.00, -32.72, Z_PODIUM),
    ], float), np.array([[0, 1, 2]], int), "NANO_Andesit")
    g.tambah(np.array([
        (-24.40, -27.72, 0.00), (-14.00, -27.72, 0.00), (-14.00, -27.72, Z_PODIUM),
    ], float), np.array([[0, 2, 1]], int), "NANO_Andesit")
    # Outer tapered wing wall (Y = -33.10..-32.72, X = -24.40..-21.50) meeting North planter corner at X=-21.50
    g.tambah(np.array([
        (-24.40, -33.10, 0.00), (-21.50, -33.10, 0.00), (-21.50, -33.10, Z_PODIUM + 0.16), (-24.40, -33.10, 0.25),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    g.tambah(np.array([
        (-24.40, -32.72, 0.00), (-21.50, -32.72, 0.00), (-21.50, -32.72, Z_PODIUM + 0.16), (-24.40, -32.72, 0.25),
    ], float), np.array([[0, 3, 2, 1]], int), "NANO_Andesit")
    g.tambah(np.array([
        (-24.40, -33.10, 0.25), (-21.50, -33.10, Z_PODIUM + 0.16), (-21.50, -32.72, Z_PODIUM + 0.16), (-24.40, -32.72, 0.25),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    g.tambah(np.array([
        (-24.40, -33.10, 0.00), (-24.40, -32.72, 0.00), (-24.40, -32.72, 0.25), (-24.40, -33.10, 0.25),
    ], float), np.array([[0, 3, 2, 1]], int), "NANO_Andesit")
    g.batang((-24.42, -32.91, 0.28), (-21.48, -32.91, Z_PODIUM + 0.19), 0.44, 0.08, "NANO_Beton_Curb")

    # SHORTENED SOUTH SLOPED ASPHALT EXIT RAMP (X = +12.30 -> +22.50, 10.20 m, 13.2% slope -> Z=0.015 right at Tower SW corner!)
    def _z_sr(x):
        return Z_PODIUM - (Z_PODIUM - 0.015) * ((x - 12.30) / 10.20)

    ramp_len_s = math.hypot(10.20, Z_PODIUM - 0.015)
    tambah_quad_uv(
        g,
        (12.30, -32.72, Z_PODIUM), (22.50, -32.72, 0.015),
        (22.50, -27.72, 0.015), (12.30, -27.72, Z_PODIUM),
        "NANO_Aspal",
        (0.0, 0.0), (ramp_len_s, 0.0), (ramp_len_s, 5.0), (0.0, 5.0),
    )
    # Closed solid andesite triangular side wedges under South ramp
    g.tambah(np.array([
        (12.30, -32.72, 0.00), (22.50, -32.72, 0.00), (12.30, -32.72, Z_PODIUM),
    ], float), np.array([[0, 1, 2]], int), "NANO_Andesit")
    g.tambah(np.array([
        (12.30, -27.72, 0.00), (22.50, -27.72, 0.00), (12.30, -27.72, Z_PODIUM),
    ], float), np.array([[0, 2, 1]], int), "NANO_Andesit")
    # Short tapered outer (West) wing wall (X = +21.50 -> +23.40, Y = -33.10..-32.72, Z = Z_PODIUM+0.16 -> 0.12 m)
    g.tambah(np.array([
        (21.50, -33.10, 0.00), (23.40, -33.10, 0.00), (23.40, -33.10, 0.12), (21.50, -33.10, Z_PODIUM + 0.16),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    g.tambah(np.array([
        (21.50, -32.72, 0.00), (23.40, -32.72, 0.00), (23.40, -32.72, 0.12), (21.50, -32.72, Z_PODIUM + 0.16),
    ], float), np.array([[0, 3, 2, 1]], int), "NANO_Andesit")
    g.tambah(np.array([
        (21.50, -33.10, Z_PODIUM + 0.16), (23.40, -33.10, 0.12), (23.40, -32.72, 0.12), (21.50, -32.72, Z_PODIUM + 0.16),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    g.tambah(np.array([
        (23.40, -33.10, 0.00), (23.40, -32.72, 0.00), (23.40, -32.72, 0.12), (23.40, -33.10, 0.12),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    g.batang((21.48, -32.91, Z_PODIUM + 0.19), (23.42, -32.91, 0.14), 0.44, 0.08, "NANO_Beton_Curb")
    # Compact stormwater drain grate right at South ramp foot
    tambah_drain_grate(g, 22.72, -30.22, 0.015, sx=4.60, sy=0.38, rot_deg=90.0)

    # FLAT GROUND-LEVEL SOUTH EXIT DRIVEWAY + OPEN T-JUNCTION TO SERVICE ALLEY (X = +22.50..+40.95, Z = 0.015 m)
    g.balok((22.50, -32.72, 0.00), (40.95, -26.08, 0.015), "NANO_Aspal")
    # Low ground-level West road curb beside SW Bike Pergola
    g.balok((23.40, -33.10, 0.00), (40.50, -32.72, 0.12), "NANO_Granit_Step")
    # Low ground-level East road curb ONLY SOUTH OF SERVICE ALLEY (X = 22.50..27.35 stays 100% WIDE OPEN & FLUSH!)
    g.balok((27.35, -26.42, 0.00), (40.50, -26.10, 0.09), "NANO_Granit_Step")

    # Light-grey concrete transition apron, drain grate & bollards at South driveway mouth (X = 40.50..42.85)
    tambah_drain_grate(g, 40.72, -29.57, 0.015, sx=6.00, sy=0.42, rot_deg=90.0)
    g.balok((40.95, -33.12, 0.00), (42.85, -26.02, 0.022), "NANO_Granit_Step")
    g_micro.kotak((41.90, -29.57, 0.025), (0.035, 7.04, 0.006), "NANO_ACP_Charcoal")
    g_micro.kotak((41.90, -29.57, 0.025), (1.88, 0.035, 0.006), "NANO_ACP_Charcoal")

    # Painted white drop-off lane & ramp markings (in g_micro)
    # West edge line (Y = -32.42): North ramp + flat deck + South ramp + flat South exit driveway
    g_micro.batang((-24.10, -32.42, 0.072), (-14.00, -32.42, Z_PODIUM + 0.012), 0.11, 0.012, "NANO_Marka_Putih")
    g_micro.batang((-14.00, -32.42, Z_PODIUM + 0.012), (12.30, -32.42, Z_PODIUM + 0.012), 0.11, 0.012, "NANO_Marka_Putih")
    g_micro.batang((12.30, -32.42, Z_PODIUM + 0.012), (22.50, -32.42, 0.027), 0.11, 0.012, "NANO_Marka_Putih")
    g_micro.batang((22.50, -32.42, 0.022), (40.30, -32.42, 0.022), 0.11, 0.012, "NANO_Marka_Putih")
    # East edge line: STOPS at X=+22.40 so open alley mouth (22.40..27.35) is completely unobstructed!
    g_micro.batang((-24.10, -28.02, 0.072), (-14.00, -28.02, Z_PODIUM + 0.012), 0.11, 0.012, "NANO_Marka_Putih")
    g_micro.batang((-14.00, -28.02, Z_PODIUM + 0.012), (12.30, -28.02, Z_PODIUM + 0.012), 0.11, 0.012, "NANO_Marka_Putih")
    g_micro.batang((12.30, -28.02, Z_PODIUM + 0.012), (22.40, -28.02, _z_sr(22.40) + 0.012), 0.11, 0.012, "NANO_Marka_Putih")
    g_micro.batang((27.35, -26.72, 0.022), (40.30, -26.72, 0.022), 0.11, 0.012, "NANO_Marka_Putih")
    # Center lane dashes: elevated deck + sloped South ramp + flat exit driveway (clear T-junction 22.5..27.3!)
    for dx_l in (-12.0, -8.8, 8.8):
        g_micro.kotak((dx_l, -30.22, Z_PODIUM + 0.010), (1.90, 0.10, 0.012), "NANO_Marka_Putih")
    for sx_d in (14.6, 17.8, 20.8):
        g_micro.batang((sx_d - 0.95, -30.22, _z_sr(sx_d - 0.95) + 0.012),
                       (sx_d + 0.95, -30.22, _z_sr(sx_d + 0.95) + 0.012), 0.10, 0.012, "NANO_Marka_Putih")
    for sx_f in (28.8, 32.8, 36.8):
        g_micro.kotak((sx_f, -29.60, 0.022), (1.90, 0.10, 0.012), "NANO_Marka_Putih")

    # Stormwater drainage grate + yellow-black safety bollards at North ramp mouth + blue campus sign (u04/u05) + bollards at South mouth
    tambah_drain_grate(g, -24.62, -30.22, 0.015, sx=4.60, sy=0.42, rot_deg=90.0)
    for bx_r, by_r in [(-24.45, -33.15), (-24.45, -27.32), (40.60, -33.24), (40.60, -25.90)]:
        g.silinder((bx_r, by_r, 0.02), (bx_r, by_r, 0.88), 0.082, "NANO_Bollard_Yellow", 12)
        for zb_r in (0.28, 0.58):
            g.silinder((bx_r, by_r, zb_r), (bx_r, by_r, zb_r + 0.12), 0.086, "NANO_Rubber_Black", 12)
        g.bola((bx_r, by_r, 0.88), 0.082, "NANO_Bollard_Yellow", 12, 8)
    # Circular blue/white campus sign post flanking North ramp mouth (matches u04/u05)
    g.silinder((-24.55, -33.65, 0.02), (-24.55, -33.65, 2.38), 0.036, "NANO_Stainless", 10)
    g.silinder((-24.55, -33.69, 2.28), (-24.55, -33.61, 2.28), 0.30, "NANO_Sign_Biru", 20)
    g.silinder((-24.55, -33.70, 2.28), (-24.55, -33.68, 2.28), 0.25, "NANO_Rambu_Putih", 20)
    g.silinder((-24.55, -33.71, 2.28), (-24.55, -33.69, 2.28), 0.21, "NANO_Sign_Biru", 20)
    g.kotak((-24.55, -33.715, 2.28), (0.28, 0.015, 0.06), "NANO_Rambu_Putih")

    # Flat Center Facade Sidewalk + Sloped Sidewalks + Stairs + Wheelchair Ramp + C60 Monument (-> g02 Podium!)
    g = g02
    g.balok((-14.00, -27.72, 0.00), (12.30, -26.42, Z_PODIUM), "NANO_Andesit")
    g.balok((-14.00, -27.72, Z_PODIUM), (12.30, -26.42, Z_PODIUM + 0.14), "NANO_Granit_Step")

    # NORTH Sloped Facade Sidewalk (X = -24.20 -> -14.00, descending smoothly alongside North asphalt ramp!)
    z_n0, z_n1 = 0.12, Z_PODIUM + 0.14
    z_na0, z_na1 = 0.044, Z_PODIUM
    def _z_sw_n(x):
        return z_n0 + (z_n1 - z_n0) * ((x - (-24.20)) / 10.20)
    sw_len_n = math.hypot(10.20, z_n1 - z_n0)
    tambah_quad_uv(
        g,
        (-24.20, -27.72, z_n0), (-14.00, -27.72, z_n1),
        (-14.00, -26.42, z_n1), (-24.20, -26.42, z_n0),
        "NANO_Granit_Step",
        (0.0, 0.0), (sw_len_n, 0.0), (sw_len_n, 1.30), (0.0, 1.30),
    )
    g.tambah(np.array([
        (-24.20, -27.72, z_na0), (-14.00, -27.72, z_na1), (-14.00, -27.72, z_n1), (-24.20, -27.72, z_n0),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Granit_Step")
    g.tambah(np.array([
        (-24.20, -27.72, 0.00), (-14.00, -27.72, 0.00), (-14.00, -27.72, z_na1), (-24.20, -27.72, z_na0),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    z_n_nw = _z_sw_n(-22.50)
    g.tambah(np.array([
        (-24.20, -26.42, 0.00), (-22.50, -26.42, 0.00), (-22.50, -26.42, z_n_nw), (-24.20, -26.42, z_n0),
    ], float), np.array([[0, 3, 2, 1]], int), "NANO_Andesit")
    g.tambah(np.array([
        (-24.20, -27.72, 0.00), (-24.20, -26.42, 0.00), (-24.20, -26.42, z_n0), (-24.20, -27.72, z_n0),
    ], float), np.array([[0, 3, 2, 1]], int), "NANO_Granit_Step")

    # SOUTH Sloped Facade Sidewalk (X = +12.30 -> +22.50, descending smoothly alongside South asphalt ramp -> ground sidewalk!)
    z_s0, z_s1 = Z_PODIUM + 0.14, 0.095
    z_sa0, z_sa1 = Z_PODIUM, 0.015
    def _z_sw_s(x):
        return z_s0 + (z_s1 - z_s0) * ((x - 12.30) / 10.20)
    sw_len_s = math.hypot(10.20, z_s0 - z_s1)
    tambah_quad_uv(
        g,
        (12.30, -27.72, z_s0), (22.50, -27.72, z_s1),
        (22.50, -26.42, z_s1), (12.30, -26.42, z_s0),
        "NANO_Granit_Step",
        (0.0, 0.0), (sw_len_s, 0.0), (sw_len_s, 1.30), (0.0, 1.30),
    )
    g.tambah(np.array([
        (12.30, -27.72, z_sa0), (22.50, -27.72, z_sa1), (22.50, -27.72, z_s1), (12.30, -27.72, z_s0),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Granit_Step")
    g.tambah(np.array([
        (12.30, -27.72, 0.00), (22.50, -27.72, 0.00), (22.50, -27.72, z_sa1), (12.30, -27.72, z_sa0),
    ], float), np.array([[0, 1, 2, 3]], int), "NANO_Andesit")
    # Ground-level L-corner landing turning cleanly onto the 1.05 m South tower sidewalk (X=22.50..23.55, Y=-27.72..-26.42)
    g.balok((22.50, -27.72, -0.02), (23.55, -26.42, 0.07), "NANO_Paving_Herr")
    g.balok((22.50, -27.72, 0.00), (23.62, -27.58, 0.095), "NANO_Granit_Step")
    g.balok((23.48, -27.72, 0.00), (23.62, -26.42, 0.095), "NANO_Granit_Step")

    # Sloped Stainless Safety Railings parallel to BOTH sloped facade sidewalks (no end-cliff rail!)
    g_micro.silinder((-24.05, -27.64, _z_sw_n(-24.05) + 0.95), (-14.00, -27.64, _z_sw_n(-14.00) + 0.95), 0.024, "NANO_Stainless", 8)
    g_micro.silinder((-24.05, -27.64, _z_sw_n(-24.05) + 0.52), (-14.00, -27.64, _z_sw_n(-14.00) + 0.52), 0.018, "NANO_Stainless", 8)
    for px_sr in np.linspace(-24.05, -14.00, 6):
        z_ps = _z_sw_n(float(px_sr))
        g_micro.silinder((float(px_sr), -27.64, z_ps), (float(px_sr), -27.64, z_ps + 0.95), 0.022, "NANO_Stainless", 8)
    g_micro.silinder((12.30, -27.64, _z_sw_s(12.30) + 0.95), (22.40, -27.64, _z_sw_s(22.40) + 0.95), 0.024, "NANO_Stainless", 8)
    g_micro.silinder((12.30, -27.64, _z_sw_s(12.30) + 0.52), (22.40, -27.64, _z_sw_s(22.40) + 0.52), 0.018, "NANO_Stainless", 8)
    for px_sr in np.linspace(12.30, 22.40, 6):
        z_ps = _z_sw_s(float(px_sr))
        g_micro.silinder((float(px_sr), -27.64, z_ps), (float(px_sr), -27.64, z_ps + 0.95), 0.022, "NANO_Stainless", 8)

    # 2-Step Pale Cream-White Lobby Landing (X in [-4.05, +4.05], clean reveal beside ±4.50 columns!)
    g.balok((-4.05, -27.72, Z_PODIUM), (4.05, -27.28, Z_PODIUM + 0.15), "NANO_Granit_Tread_Terang")
    g.balok((-4.05, -27.28, Z_PODIUM + 0.15), (4.05, -26.20, Z_PODIUM + 0.30), "NANO_Granit_Tread_Terang")
    # Short stainless handrail on right lobby step edge (visible in v3_04/v3_08!)
    g_micro.silinder((3.96, -27.68, Z_PODIUM + 0.15), (3.96, -27.68, Z_PODIUM + 0.90), 0.022, "NANO_Stainless", 8)
    g_micro.silinder((3.96, -26.80, Z_PODIUM + 0.30), (3.96, -26.80, Z_PODIUM + 1.20), 0.022, "NANO_Stainless", 8)
    g_micro.batang((3.96, -27.68, Z_PODIUM + 0.90), (3.96, -26.80, Z_PODIUM + 1.20), 0.030, 0.030, "NANO_Stainless")

    # 2 short crisp white illuminated square pillar posts at front stair landing curb (safe clear of asphalt -32.72!)
    for px_w in (-6.85, 5.25):
        g.balok((px_w - 0.19, -33.18, Z_PODIUM), (px_w + 0.19, -32.82, Z_PODIUM + 0.88), "NANO_ACP_Putih")
        g.balok((px_w - 0.21, -33.20, Z_PODIUM + 0.72), (px_w + 0.21, -32.80, Z_PODIUM + 0.82), "NANO_LED_Warm")
        g.balok((px_w - 0.22, -33.21, Z_PODIUM + 0.88), (px_w + 0.22, -32.79, Z_PODIUM + 0.94), "NANO_ACP_Abu_Gelap")

    # --- 8B. Left Stair Flight (X in [-7.40, -2.05], 6 wide dark-granite steps, Z = 0.34 -> 1.36 m, flush to Y=-32.72)
    n_gr = 6
    dz_gr = (Z_PODIUM - Z_LOWER) / n_gr
    dy_gr = 2.52 / n_gr  # Y = -35.60 -> -33.08, top landing extends cleanly to Y = -32.72!
    for i in range(n_gr):
        y0_s = -35.60 + i * dy_gr
        z_t = Z_LOWER + (i + 1) * dz_gr
        g.balok((-7.40, y0_s, Z_LOWER), (-2.05, -32.72, z_t), "NANO_Terrace_Gelap")
        g.balok((-7.40, y0_s - 0.025, z_t - 0.032), (-2.05, y0_s + 0.04, z_t + 0.004), "NANO_Granit_Step")
    # Dark charcoal outer cheek wall flanking left stairs
    g.balok((-7.85, -35.68, Z_LOWER), (-7.40, -32.72, Z_PODIUM + 0.16), "NANO_Andesit")
    g.balok((-7.90, -35.72, Z_PODIUM + 0.16), (-7.36, -32.72, Z_PODIUM + 0.24), "NANO_Granit_Step")

    # --- 8C. Right Stair Flight (X in [+2.05, +5.40], 6 wide dark-granite steps, Z = 0.34 -> 1.36 m, flush to Y=-32.72)
    for i in range(n_gr):
        y0_s = -35.60 + i * dy_gr
        z_t = Z_LOWER + (i + 1) * dz_gr
        g.balok((2.05, y0_s, Z_LOWER), (5.40, -32.72, z_t), "NANO_Terrace_Gelap")
        g.balok((2.05, y0_s - 0.025, z_t - 0.032), (5.40, y0_s + 0.04, z_t + 0.004), "NANO_Granit_Step")

    # --- 8D. Right Accessibility Wheelchair Ramp (X in [+5.40, +7.25], Y = -36.00..-32.72, Z = 0.34 -> 1.36 m, v1_06!)
    ramp_pts = np.array([
        (5.40, -36.00, Z_LOWER + 0.01),
        (7.25, -36.00, Z_LOWER + 0.01),
        (7.25, -32.72, Z_PODIUM + 0.005),
        (5.40, -32.72, Z_PODIUM + 0.005),
    ], float)
    g.tambah(ramp_pts, np.array([[0, 1, 2, 3]], int), "NANO_Granit_Step")
    # Solid dark retaining wedge beneath ramp
    g.tambah(np.array([
        (5.40, -36.00, Z_LOWER), (5.40, -32.72, Z_LOWER), (5.40, -32.72, Z_PODIUM),
    ], float), np.array([[0, 2, 1]], int), "NANO_Andesit")
    g.tambah(np.array([
        (7.25, -36.00, Z_LOWER), (7.25, -32.72, Z_LOWER), (7.25, -32.72, Z_PODIUM),
    ], float), np.array([[0, 1, 2]], int), "NANO_Andesit")
    # Outer dark charcoal cheek wall flanking wheelchair ramp (X = +7.25..+7.70)
    g.balok((7.25, -36.05, Z_LOWER), (7.70, -32.72, Z_PODIUM + 0.16), "NANO_Andesit")
    g.balok((7.21, -36.09, Z_PODIUM + 0.16), (7.75, -32.72, Z_PODIUM + 0.24), "NANO_Granit_Step")
    # Sleek stainless steel tubular handrails along both sides of wheelchair ramp!
    for rx_r in (5.48, 7.16):
        g.batang((rx_r, -35.95, Z_LOWER + 0.92), (rx_r, -32.78, Z_PODIUM + 0.92), 0.036, 0.036, "NANO_Stainless")
        g.batang((rx_r, -35.95, Z_LOWER + 0.56), (rx_r, -32.78, Z_PODIUM + 0.56), 0.024, 0.024, "NANO_Stainless")
        for f_p in (0.0, 0.33, 0.67, 1.0):
            py_p = -35.95 + f_p * (-32.78 - (-35.95))
            pz_p = Z_LOWER + f_p * (Z_PODIUM - Z_LOWER)
            g.silinder((rx_r, py_p, pz_p), (rx_r, py_p, pz_p + 0.92), 0.024, "NANO_Stainless", 8)

    # --- 8E. CENTER CEREMONIAL C60 MONUMENT WITH 4 CANTILEVERED WHITE-EDGED STEPS (1:1 v1_06.jpg & v1_07.jpg!)
    # Core dark podium block supporting the 4 stepped tiers (X in [-2.05, +2.05], Y = -36.55..-32.72)
    n_ms = 4
    dz_ms = (Z_PODIUM - Z_LOWER) / n_ms  # 0.255 m per tier
    # 4 steps projecting forward cleanly from Y=-36.55 up to monument deck Y=-35.02
    for i in range(n_ms):
        y_front = -36.55 + i * 0.44
        z_bot = Z_LOWER + i * dz_ms
        z_top = Z_LOWER + (i + 1) * dz_ms
        # Recessed dark charcoal shadow riser (creates dramatic dark bands between white floating treads!)
        g.balok((-1.98, y_front + 0.06, z_bot), (1.98, -32.72, z_top - 0.08), "NANO_ACP_Charcoal")
        # Bright pale off-white/cream granite overhanging tread (0.08 m thick, overhanging 0.06 m!)
        g.balok((-2.06, y_front, z_top - 0.08), (2.06, -32.72, z_top), "NANO_Granit_Tread_Terang")
    # Smooth pale granite top monument platform deck (Y in [-35.23, -32.72], Z = Z_PODIUM = 1.36 m) + curb lip before asphalt
    g.balok((-2.05, -35.23, Z_PODIUM - 0.04), (2.05, -32.72, Z_PODIUM + 0.005), "NANO_Granit_Tread_Terang")
    g.balok((-2.05, -32.92, Z_PODIUM), (2.05, -32.76, Z_PODIUM + 0.05), "NANO_Granit_Step")

    # --- 8F. Slimmed Front Dark Charcoal Granite Raised Planter Retaining Walls (Y=-35.60..-32.72, flush to asphalt West edge!)
    for px0_w, px1_w, bx_corn, sd_p in [
        (-21.50, -7.85, -7.95, 301),
        (7.70, 21.50, 7.85, 302),
    ]:
        g.balok((px0_w, -35.60, 0.00), (px1_w, -32.72, Z_PODIUM + 0.16), "NANO_Andesit")
        # Crisp overhanging pale-gray concrete coping cap on all 4 rims (~0.08 m overhang!)
        g.balok((px0_w - 0.08, -35.70, Z_PODIUM + 0.16), (px1_w + 0.08, -35.26, Z_PODIUM + 0.25), "NANO_Beton_Curb")
        g.balok((px0_w - 0.08, -33.10, Z_PODIUM + 0.16), (px1_w + 0.08, -32.70, Z_PODIUM + 0.25), "NANO_Beton_Curb")
        g.balok((px0_w - 0.08, -35.26, Z_PODIUM + 0.16), (px0_w + 0.34, -33.10, Z_PODIUM + 0.25), "NANO_Beton_Curb")
        g.balok((px1_w - 0.34, -35.26, Z_PODIUM + 0.16), (px1_w + 0.08, -33.10, Z_PODIUM + 0.25), "NANO_Beton_Curb")
        # Soil bed inside slim front planter retaining wall
        g.balok((px0_w + 0.28, -35.26, Z_PODIUM + 0.04), (px1_w - 0.28, -33.10, Z_PODIUM + 0.14), "NANO_Tanah")
        # Lush clipped green tropical shrubs staggered neatly inside Y=-34.65..-33.75 (0 shrubs in asphalt! -> g11_bush)
        for idx_sh, sx_sh in enumerate(np.linspace(px0_w + 1.2, px1_w - 1.2, 6)):
            sy_sh = -34.65 if idx_sh % 2 == 0 else -33.75
            semak_daun_3d(g11_bush, (sx_sh, sy_sh, Z_PODIUM + 0.14), 0.70, 0.56, 0.72, n_leaf=44, seed=int(sd_p + abs(sx_sh) * 7))
        # Crisp white square concrete bollard/pillar at lower corner of each retaining wall (v1_06!)
        g.balok((bx_corn - 0.17, -35.98, Z_LOWER), (bx_corn + 0.17, -35.64, Z_PODIUM + 0.09), "NANO_ACP_Putih")
        g.balok((bx_corn - 0.19, -36.00, Z_PODIUM + 0.09), (bx_corn + 0.19, -35.62, Z_PODIUM + 0.15), "NANO_Granit_Step")
    # Manicured ornamental bonsai/topiary shrubs right beside left & right stairs (v1_06! -> g11_bush)
    for tx_b, sd_b in [(-8.65, 411), (8.65, 412)]:
        g11_bush.silinder((tx_b, -34.25, Z_PODIUM + 0.14), (tx_b, -34.25, Z_PODIUM + 1.35), 0.075, "NANO_Wood_Dark", 8)
        g11_bush.silinder((tx_b, -34.25, Z_PODIUM + 0.85), (tx_b + 0.35, -34.10, Z_PODIUM + 1.55), 0.048, "NANO_Wood_Dark", 8)
        semak_daun_3d(g11_bush, (tx_b, -34.25, Z_PODIUM + 1.25), 0.68, 0.58, 0.42, n_leaf=46, seed=sd_b)
        semak_daun_3d(g11_bush, (tx_b + 0.35, -34.10, Z_PODIUM + 1.52), 0.48, 0.44, 0.32, n_leaf=34, seed=sd_b + 10)

    # --- 8G. NW Lower Checkerboard Terrace — 5 UNAIR Electric Bikes, Charging Pedestal & Drinking Water Kiosk (-> g12_furn!)
    g = g12_furn
    for bi_k, bx_k in enumerate(np.linspace(-17.4, -10.8, 5)):
        # 5 yellow UNAIR Electric Bikes parked perpendicular to dark granite retaining wall on Z_LOWER=0.34!
        tambah_sepeda_unair(g, g_micro, bx_k, -37.05, Z_LOWER, rot_deg=0.0)
    # Charging cable dock rail & gray electrical charging control box on royal-blue steel pedestal stand
    g.balok((-17.9, -36.05, Z_LOWER), (-10.3, -35.85, Z_LOWER + 0.07), "NANO_Baja_Gelap")
    g.balok((-13.38, -36.05, Z_LOWER), (-13.02, -35.82, Z_LOWER + 0.96), "NANO_ACP_Biru")
    g.balok((-13.52, -36.12, Z_LOWER + 0.96), (-12.88, -35.74, Z_LOWER + 1.52), "NANO_Cabinet_Gray")
    g.kotak((-13.20, -36.135, Z_LOWER + 1.28), (0.48, 0.025, 0.36), "NANO_ACP_Putih")
    g_micro.kotak((-13.30, -36.15, Z_LOWER + 1.36), (0.04, 0.02, 0.04), "NANO_Led_Amber")
    g_micro.kotak((-13.20, -36.15, Z_LOWER + 1.36), (0.04, 0.02, 0.04), "NANO_Led_Red")
    g_micro.kotak((-13.10, -36.15, Z_LOWER + 1.36), (0.04, 0.02, 0.04), "NANO_Safety_Yellow")
    # White-and-blue UNAIR Drinking Water Refill Kiosk ("Air Minum", X=-19.2, Y=-36.5, Z=0.34, v1_14!)
    kx_w, ky_w = -19.2, -36.65
    g.balok((kx_w - 0.56, ky_w - 0.44, Z_LOWER), (kx_w + 0.56, ky_w + 0.44, Z_LOWER + 0.14), "NANO_Andesit")
    g.balok((kx_w - 0.48, ky_w - 0.36, Z_LOWER + 0.14), (kx_w + 0.48, ky_w + 0.36, Z_LOWER + 1.98), "NANO_Kiosk_Putih")
    g.balok((kx_w - 0.52, ky_w - 0.40, Z_LOWER + 1.98), (kx_w + 0.52, ky_w + 0.40, Z_LOWER + 2.22), "NANO_Kiosk_Biru")
    g.balok((kx_w - 0.36, ky_w - 0.38, Z_LOWER + 0.88), (kx_w + 0.36, ky_w - 0.24, Z_LOWER + 1.44), "NANO_ACP_Charcoal")
    g.balok((kx_w - 0.32, ky_w - 0.37, Z_LOWER + 0.92), (kx_w + 0.32, ky_w - 0.34, Z_LOWER + 0.97), "NANO_Stainless")
    g.silinder((kx_w - 0.10, ky_w - 0.35, Z_LOWER + 1.30), (kx_w - 0.10, ky_w - 0.35, Z_LOWER + 1.40), 0.022, "NANO_Stainless", 8)
    g.silinder((kx_w + 0.10, ky_w - 0.35, Z_LOWER + 1.30), (kx_w + 0.10, ky_w - 0.35, Z_LOWER + 1.40), 0.022, "NANO_Stainless", 8)
    g.tulisan("AIR MINUM", (kx_w, ky_w - 0.42, Z_LOWER + 2.10), 0.125, "NANO_Putih_Huruf", tebal=0.015, arah="xz")

    # --- 8H. Double-height Lobby Interior (-> g08) & Exterior Curtain Wall / Doorway (-> g02)
    z_lob = Z_PODIUM + 0.30
    g = g08
    g.balok((-4.4, -26.5, z_lob - 0.08), (4.4, -19.8, z_lob), "NANO_Marmer_Lobby")
    g.balok((-4.4, -26.5, ZP + 4.92), (4.4, -19.8, ZP + 5.05), "NANO_ACP_Putih")
    for lx_in in (-2.4, 0.0, 2.4):
        g_micro.balok((lx_in - 0.14, -25.4, ZP + 4.89), (lx_in + 0.14, -21.0, ZP + 4.93), "NANO_LED_Warm")
    for lx_s in (-3.2, -1.2, 1.2, 3.2):
        for ly_s in (-25.2, -23.4, -21.4):
            g_micro.silinder((lx_s, ly_s, ZP + 4.89), (lx_s, ly_s, ZP + 4.93), 0.11, "NANO_LED_Warm", 12)
    g.balok((-4.4, -20.2, z_lob), (4.4, -19.8, ZP + 4.95), "NANO_ACP_Abu_Sedang")
    g.balok((-4.4, -26.2, z_lob), (-4.20, -19.8, ZP + 4.95), "NANO_ACP_Abu_Terang")
    g.balok((4.20, -26.2, z_lob), (4.4, -19.8, ZP + 4.95), "NANO_ACP_Abu_Terang")
    for idx_e, ex in enumerate((-3.15, -1.05, 1.05, 3.15)):
        g.kotak((ex, -20.23, z_lob + 1.17), (1.16, 0.07, 2.34), "NANO_Interior_Gelap")
        g.kotak((ex, -20.27, z_lob + 1.17), (0.025, 0.02, 2.34), "NANO_Stainless")
        g.kotak((ex, -20.26, z_lob + 1.17), (1.30, 0.04, 2.46), "NANO_Stainless")
        g_micro.kotak((ex, -20.29, z_lob + 2.52), (0.18, 0.03, 0.11), "NANO_ACP_Charcoal")
        g_micro.kotak((ex - 0.035, -20.31, z_lob + 2.52), (0.055, 0.02, 0.055),
                      "NANO_Led_Amber" if idx_e % 2 == 0 else "NANO_Led_Red")
        g_micro.kotak((ex + 0.035, -20.31, z_lob + 2.52), (0.055, 0.02, 0.055), "NANO_Led_Red")
    # V4 FIX: Papan resepsionis "FTMM UNAIR" ditempatkan rapi di ZP+3.72..ZP+4.28 (Z=5.08..5.64 m)
    # sementara molekul gantung C60 dinaikkan & dimajukan ke (0.0, -24.85, ZP+4.04=5.40 m, R=0.46)
    # sehingga KEDUANYA terbaca 100% terpisah jelas tanpa saling menutupi di 11_closeup_dropoff_asphalt.png!
    g.balok((-2.35, -20.28, ZP + 3.72), (2.35, -20.20, ZP + 4.28), "NANO_ACP_Biru")
    g.balok((-2.40, -20.26, ZP + 3.68), (2.40, -20.20, ZP + 4.32), "NANO_Stainless")
    g.tulisan("FTMM UNAIR", (0.0, -20.31, ZP + 4.00), 0.36, "NANO_LED_Warm", tebal=0.04, arah="xz", lebar_maks=4.2)

    g.balok((-1.75, -22.25, z_lob), (1.75, -21.45, z_lob + 0.10), "NANO_Andesit")
    g_micro.balok((-1.72, -22.28, z_lob + 0.05), (1.72, -22.22, z_lob + 0.10), "NANO_LED_Warm")
    g.balok((-1.80, -22.25, z_lob + 0.10), (1.80, -21.45, z_lob + 1.04), "NANO_ACP_Biru")
    g.balok((-1.88, -22.34, z_lob + 1.04), (1.88, -21.38, z_lob + 1.12), "NANO_Granit_Step")
    g.balok((-1.30, -22.28, z_lob + 0.58), (1.30, -22.24, z_lob + 0.96), "NANO_ACP_Putih")
    g.tulisan("FTMM", (0.0, -22.30, z_lob + 0.77), 0.22, "NANO_Biru_Huruf", tebal=0.02, arah="xz", lebar_maks=2.2)

    # Hanging interior C60 chandelier + machined ceiling canopy rosette (cleanly above FTMM UNAIR in view 11!)
    g.silinder((0.0, -24.85, ZP + 4.48), (0.0, -24.85, ZP + 4.95), 0.015, "NANO_Stainless", 8)
    g.silinder((0.0, -24.85, ZP + 4.89), (0.0, -24.85, ZP + 4.95), 0.10, "NANO_Stainless", 12)
    tambah_buckyball_c60(g, (0.0, -24.85, ZP + 4.04), R=0.46, bar_w=0.015, bar_d=0.022, inner_ratio=0.84,
                         mat="NANO_C60_Silver", add_hubs=True, hub_r=0.019, g_micro=g_micro)

    # Exterior lobby glass curtain wall + UPGRADED sliding glass doors (bottom kickplate rails + crisp stainless pull handles -> g02!)
    g = g02
    g.balok((-4.18, -26.22, z_lob), (4.18, -26.16, ZP + 4.95), "NANO_Kaca_Lobby")
    for mx in (-4.14, -2.08, -0.96, 0.96, 2.08, 4.14):
        g.kotak((mx, -26.20, 0.5 * (z_lob + ZP + 4.95)), (0.06, 0.12, ZP + 4.95 - z_lob), "NANO_Stainless")
    # Center mullion only ABOVE sliding doorway header; crisp slim meeting-stile gasket between sliding glass leaves!
    g.kotak((0.0, -26.20, 0.5 * (z_lob + 2.36 + ZP + 4.95)), (0.06, 0.12, ZP + 4.95 - (z_lob + 2.36)), "NANO_Stainless")
    g.kotak((0.0, -26.20, z_lob + 1.125), (0.024, 0.075, 2.25), "NANO_ACP_Charcoal")
    # Slim vertical stainless edge stiles framing both sliding glass leaves
    for st_x in (-0.935, -0.028, 0.028, 0.935):
        g.kotak((st_x, -26.20, z_lob + 1.125), (0.032, 0.080, 2.25), "NANO_Stainless")
    # Transom bar + sleek automatic sliding-door overhead track & dark infrared motion sensor bar
    g.kotak((0.0, -26.20, z_lob + 2.25), (8.36, 0.12, 0.07), "NANO_Stainless")
    g.balok((-2.08, -26.27, z_lob + 2.25), (2.08, -26.13, z_lob + 2.36), "NANO_Stainless")
    g.balok((-0.24, -26.30, z_lob + 2.27), (0.24, -26.26, z_lob + 2.35), "NANO_ACP_Charcoal")
    # Full-width brushed stainless bottom kickplate trim across sliding doors + slim base channel on sidelights!
    g.balok((-0.94, -26.245, z_lob), (-0.018, -26.155, z_lob + 0.16), "NANO_Stainless")
    g.balok(( 0.018, -26.245, z_lob), ( 0.94, -26.155, z_lob + 0.16), "NANO_Stainless")
    g.balok((-4.14, -26.240, z_lob), (-0.96, -26.160, z_lob + 0.08), "NANO_Stainless")
    g.balok(( 0.96, -26.240, z_lob), ( 4.14, -26.160, z_lob + 0.08), "NANO_Stainless")
    # Crisp architectural back-to-back vertical stainless pull handles + machined rosettes & grip collars!
    for hx in (-0.15, 0.15):
        for hy_bar, hy_stem in [(-26.34, -26.22), (-26.06, -26.18)]:
            g.silinder((hx, hy_bar, z_lob + 0.62), (hx, hy_bar, z_lob + 1.72), 0.025, "NANO_Stainless", 12)
            for hz in (z_lob + 0.74, z_lob + 1.60):
                g.silinder((hx, hy_bar, hz), (hx, hy_stem, hz), 0.017, "NANO_Stainless", 8)
                g.silinder((hx, hy_bar, hz - 0.025), (hx, hy_bar, hz + 0.025), 0.030, "NANO_ACP_Charcoal", 10)
                g.silinder((hx, -26.23, hz), (hx, -26.17, hz), 0.032, "NANO_Stainless", 10)
    for dx_d in (-0.48, +0.48):
        children_02.append(uv_quad_object(
            f"Decal_Lobby_UNAIR_{'L' if dx_d < 0 else 'R'}", akar,
            (dx_d - 0.32, -26.25, z_lob + 1.12),
            (dx_d + 0.32, -26.25, z_lob + 1.12),
            (dx_d + 0.32, -26.25, z_lob + 1.76),
            (dx_d - 0.32, -26.25, z_lob + 1.76),
            "NANO_Emblem_Circle",
            coll=c_str,
        ))

    # 2 dark fluted urn pots perched cleanly on raised facade sidewalk outside canopy columns (pot -> g02, foliage -> g11_bush!)
    for px_u, sd in [(-5.55, 101), (+5.55, 102)]:
        g.bubut([(0.24, 0.0), (0.38, 0.45), (0.42, 0.88), (0.36, 0.96), (0.30, 0.94), (0.28, 0.82)],
                "NANO_Pot_Gelap", 20, (px_u, -27.25, Z_PODIUM + 0.14))
        semak_daun_3d(g11_bush, (px_u, -27.25, Z_PODIUM + 1.04), 0.46, 0.46, 0.56, n_leaf=56, seed=sd)

    # Charcoal-Black Coffered Drop-Off Canopy (shifted cleanly +Z_PODIUM -> Z = 5.46..6.11 m!)
    zc0, zc1 = ZP + 4.10, ZP + 4.75
    g.balok((-7.5, -33.90, zc0), (7.5, -33.32, zc1), "NANO_ACP_Charcoal")
    g.balok((-7.5, -27.00, zc0), (7.5, -26.42, zc1), "NANO_ACP_Charcoal")
    g.balok((-7.5, -33.32, zc0), (-6.92, -27.00, zc1), "NANO_ACP_Charcoal")
    g.balok((6.92, -33.32, zc0), (7.5, -27.00, zc1), "NANO_ACP_Charcoal")
    for rx_rib in (-4.15, -1.38, 1.38, 4.15):
        g.balok((rx_rib - 0.16, -33.32, zc0), (rx_rib + 0.16, -27.00, zc1), "NANO_ACP_Charcoal")
    bays_x = [(-6.92, -4.31), (-3.99, -1.54), (-1.22, 1.22), (1.54, 3.99), (4.31, 6.92)]
    for ba, bb in bays_x:
        g.balok((ba, -33.32, zc0 + 0.32), (bb, -27.00, zc0 + 0.37), "NANO_Kaca_Skylight")
        xc_bay = 0.5 * (ba + bb)
        g.kotak((xc_bay, -30.16, zc0 + 0.33), (0.05, 6.32, 0.08), "NANO_Baja_Gelap")
        g.kotak((xc_bay, -30.16, zc0 + 0.33), (bb - ba, 0.05, 0.08), "NANO_Baja_Gelap")
        for sy_sp in (-31.74, -28.58):
            p_sp = np.array([xc_bay, sy_sp, zc0 + 0.26], float)
            g_micro.silinder((xc_bay, sy_sp, zc0 + 0.23), (xc_bay, sy_sp, zc0 + 0.33), 0.048, "NANO_Stainless", 10)
            for dx_s, dy_s in [(-0.26, -0.26), (0.26, -0.26), (0.26, 0.26), (-0.26, 0.26)]:
                p_tip = np.array([xc_bay + dx_s, sy_sp + dy_s, zc0 + 0.31], float)
                g_micro.batang(p_sp, p_tip, 0.022, 0.018, "NANO_Stainless")
                g_micro.silinder((p_tip[0], p_tip[1], zc0 + 0.29), (p_tip[0], p_tip[1], zc0 + 0.34), 0.032, "NANO_Stainless", 8)
    for lx_d in np.linspace(-6.0, 6.0, 6):
        g.silinder((lx_d, -33.61, zc0 - 0.01), (lx_d, -33.61, zc0 + 0.01), 0.10, "NANO_LED_Warm", 12)
    g.silinder((6.95, -33.74, zc0 - 0.08), (6.95, -33.74, zc0 + 0.02), 0.085, "NANO_Bollard_Putih", 12)
    g.bola((6.95, -33.74, zc0 - 0.09), 0.07, "NANO_ACP_Charcoal", 10, 6, -90, 0)

    # 2 Heavy Charcoal Square Entrance Columns sitting entirely ON raised facade sidewalk behind curb (v3_05/v3_08!)
    for col_x in (-4.5, +4.5):
        g.balok((col_x - 0.375, -27.68, Z_PODIUM + 0.14), (col_x + 0.375, -26.93, zc0 + 0.05), "NANO_ACP_Charcoal")
        g.balok((col_x - 0.42, -27.71, Z_PODIUM + 0.14), (col_x + 0.42, -26.90, Z_PODIUM + 0.34), "NANO_Andesit")

    # 4 Angled Silver Steel Diagonal Tension Tie-Rods + Turnbuckles (shifted cleanly +Z_PODIUM -> anchored into solid piers/fins!)
    tie_pairs = [
        ((-6.20, -32.60, zc1), (-4.85, -27.02, ZP + 7.35)),
        ((-2.08, -32.60, zc1), (-2.08, -26.92, ZP + 7.35)),
        ((+2.08, -32.60, zc1), (+2.08, -26.92, ZP + 7.35)),
        ((+6.20, -32.60, zc1), (+4.85, -27.02, ZP + 7.35)),
    ]
    for p_bot, p_top in tie_pairs:
        pb_v, pt_v = np.array(p_bot, float), np.array(p_top, float)
        g.silinder(pb_v, pt_v, 0.036, "NANO_Stainless", 10)
        d_rod = pt_v - pb_v
        u_rod = d_rod / np.linalg.norm(d_rod)
        tb_c = pb_v + d_rod * 0.36
        g.silinder(tb_c - u_rod * 0.24, tb_c + u_rod * 0.24, 0.064, "NANO_Stainless", 12)
        g.silinder(tb_c - u_rod * 0.28, tb_c - u_rod * 0.23, 0.052, "NANO_Baja_Gelap", 6)
        g.silinder(tb_c + u_rod * 0.23, tb_c + u_rod * 0.28, 0.052, "NANO_Baja_Gelap", 6)
        g.kotak((p_bot[0], p_bot[1], p_bot[2] + 0.08), (0.20, 0.24, 0.18), "NANO_Baja_Gelap")
        g.silinder((p_bot[0] - 0.12, p_bot[1], p_bot[2] + 0.10), (p_bot[0] + 0.12, p_bot[1], p_bot[2] + 0.10), 0.038, "NANO_Stainless", 8)
        g.kotak((p_top[0], p_top[1] - 0.04, p_top[2]), (0.28, 0.08, 0.28), "NANO_Baja_Gelap")
        g.silinder((p_top[0] - 0.12, p_top[1] - 0.10, p_top[2]), (p_top[0] + 0.12, p_top[1] - 0.10, p_top[2]), 0.038, "NANO_Stainless", 8)

    # Iconic Exterior Fullerene Buckyball C60 Monument on Ceremonial Stepped Platform (0.0, -34.25, Z_PODIUM=1.36 m, 1:1 v1_06!)
    mx_c, my_c = 0.0, -34.25
    ped_h = 2.24
    g_ped = Geo()
    g_ped.bubut([(0.95, 0.0), (0.95, 0.12), (0.0, 0.12)], "NANO_Andesit", 6, (0.0, 0.0, Z_PODIUM))
    g_ped.bubut([(0.88, 0.0), (0.48, ped_h - 0.12), (0.0, ped_h - 0.12)], "NANO_Travertine", 6, (0.0, 0.0, Z_PODIUM + 0.12))
    g.gabung(g_ped, M=kit.putar(0, 0, 30), geser=(mx_c, my_c, 0.0))

    def _ped_apothem(z):
        tt = (z - (Z_PODIUM + 0.12)) / (ped_h - 0.12)
        return (0.88 + (0.48 - 0.88) * tt) * math.cos(math.radians(30.0))

    tilt_deg = math.degrees(math.atan2((0.88 - 0.48) * math.cos(math.radians(30.0)), ped_h - 0.12))

    def _add_font_3d(txt, cx_f, cz_f, target_h, mat_name="NANO_C60_Text_Light", dy_off=0.022):
        cu = bpy.data.curves.new(f"C60_{txt}", "FONT")
        cu.body = txt
        cu.size = 1.0
        cu.extrude = 0.060
        cu.bevel_depth = 0.009
        cu.bevel_resolution = 2
        cu.resolution_u = 10
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        ob_t = bpy.data.objects.new(f"C60_{txt}", cu)
        bpy.context.scene.collection.objects.link(ob_t)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me_t = bpy.data.meshes.new_from_object(ob_t.evaluated_get(dg))
        bpy.data.objects.remove(ob_t, do_unlink=True)
        bpy.data.curves.remove(cu)
        vs = np.array([v.co[:] for v in me_t.vertices], float)
        h_raw = max(vs[:, 1].max() - vs[:, 1].min(), 1e-5)
        sc = target_h / h_raw
        me_t.transform(Matrix.Scale(sc, 4))
        rot_m = Matrix.Rotation(math.radians(-tilt_deg), 4, 'X') @ Matrix.Rotation(math.radians(90.0), 4, 'X')
        me_t.materials.append(bpy.data.materials[mat_name])
        ob_m = bpy.data.objects.new(f"Monument_Text_{txt}", me_t)
        ob_m.location = (cx_f, my_c - _ped_apothem(cz_f) - dy_off, cz_f)
        ob_m.rotation_euler = rot_m.to_euler()
        ob_m.parent = akar
        c_str.objects.link(ob_m)
        children_02.append(ob_m)

    # Crisp bright white-silver "C60" matching v1_06 & v3_10 with subtle dark drop-shadow behind!
    _add_font_3d("C", mx_c - 0.14, Z_PODIUM + 1.32, 0.42, "NANO_C60_Text_Light", 0.032)
    _add_font_3d("60", mx_c + 0.16, Z_PODIUM + 1.12, 0.23, "NANO_C60_Text_Light", 0.032)
    _add_font_3d("C", mx_c - 0.125, Z_PODIUM + 1.305, 0.42, "NANO_C60_Text", 0.012)
    _add_font_3d("60", mx_c + 0.175, Z_PODIUM + 1.105, 0.23, "NANO_C60_Text", 0.012)

    # 4 recessed ground uplight fixtures ringing pedestal on ceremonial platform Z_PODIUM
    for u_ang in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(u_ang)
        ux, uy = mx_c + math.cos(ar) * 1.24, my_c + math.sin(ar) * 1.24
        g.silinder((ux, uy, Z_PODIUM - 0.005), (ux, uy, Z_PODIUM + 0.018), 0.145, "NANO_Stainless", 16)
        g_micro.silinder((ux, uy, Z_PODIUM + 0.008), (ux, uy, Z_PODIUM + 0.021), 0.102, "NANO_Uplight_Warm", 14)

    # Brushed steel collar cradling the sphere on pedestal top (Z = 3.58..3.72 m)
    g.silinder((mx_c, my_c, Z_PODIUM + ped_h - 0.02), (mx_c, my_c, Z_PODIUM + ped_h + 0.12), 0.34, "NANO_Baja_Gelap", 12, r2=0.26)
    g.silinder((mx_c, my_c, Z_PODIUM + ped_h + 0.06), (mx_c, my_c, Z_PODIUM + ped_h + 0.16), 0.22, "NANO_C60_Silver", 16)
    # Analytical C60 Buckyball overlapping lower edge of charcoal canopy (center Z = 4.62, R = 0.98 m!)
    tambah_buckyball_c60(g, (mx_c, my_c, Z_PODIUM + ped_h + 1.02), R=0.98, bar_w=0.024, bar_d=0.036, inner_ratio=0.84,
                         mat="NANO_C60_Silver", add_hubs=True, hub_r=0.040, g_micro=g_micro)

    # ================================================================== 9. GEDUNG ANNEX PUTIH SELATAN (-> g07) & PERGOLA SEPEDA & NORTH SHED (-> g01) & LAMPU (-> g12_furn)
    # South White Annex Building (X in [+27.19, +41.57], Y in [-20.14, +22.54], service alley 4.71 m! -> g07)
    g = g07
    g.balok((27.19, -20.14, 0.00), (41.57, 15.0, 6.50), "NANO_Annex_Putih")
    g.balok((27.19, -20.14, 0.00), (41.57, 15.0, 0.85), "NANO_Andesit")
    g.balok((27.05, -20.30, 6.45), (41.72, 15.15, 6.80), "NANO_ACP_Putih_Coping")
    # Small rooftop details on Annex (2 compact HVAC units + skylight hatch + V4 3 dark mechanical vents/skylights & crisp roof panel joints per sat_z20_nano.jpg!)
    tambah_unit_vrv(g, 31.5, 4.0, 6.80, rot_deg=0.0, g_micro=g_micro, blade_rot=15.0)
    tambah_unit_vrv(g, 33.4, 4.0, 6.80, rot_deg=0.0, g_micro=g_micro, blade_rot=72.0)
    # Insulated refrigerant/condensate conduit linking the 2 compact VRV units toward East mechanical vent curb
    g.silinder((31.5, 4.45, 7.05), (33.4, 4.45, 7.05), 0.036, "NANO_Pipe_Insul", 8)
    g.silinder((32.45, 4.45, 7.05), (32.45, 11.0, 7.05), 0.038, "NANO_Pipe_Insul", 8)
    # Existing primary dark skylight/vent hatch (SW roof)
    g.balok((35.5, -10.0, 6.80), (39.5, -5.0, 7.25), "NANO_ACP_Charcoal")
    g.balok((35.7, -9.8, 7.24), (39.3, -5.2, 7.30), "NANO_Louver")
    # V4 ADDITION: 3 crisp dark mechanical vents / skylight curbs along southern/eastern half of South Annex roof (sat_z20_nano.jpg!)
    for (vx_a, vy_a, sx_a, sy_a, h_a, has_glass) in [
        (38.2,  4.8, 1.55, 1.15, 0.42, True),   # Southern-mid skylight / exhaust vent curb
        (38.2, 10.6, 1.45, 1.10, 0.40, False),  # Southeastern dark mechanical exhaust louver curb
        (32.4, 11.5, 1.20, 1.05, 0.38, False),  # Northeastern Annex roof access/exhaust vent curb
    ]:
        g.balok((vx_a - sx_a * 0.5, vy_a - sy_a * 0.5, 6.80), (vx_a + sx_a * 0.5, vy_a + sy_a * 0.5, 6.80 + h_a), "NANO_ACP_Charcoal")
        g.balok((vx_a - sx_a * 0.54, vy_a - sy_a * 0.54, 6.80 + h_a - 0.05), (vx_a + sx_a * 0.54, vy_a + sy_a * 0.54, 6.80 + h_a + 0.02), "NANO_Galvanized")
        g.balok((vx_a - sx_a * 0.44, vy_a - sy_a * 0.44, 6.80 + h_a), (vx_a + sx_a * 0.44, vy_a + sy_a * 0.44, 6.80 + h_a + 0.055),
                "NANO_Kaca_Skylight" if has_glass else "NANO_Louver")
    # V4 ADDITION: Crisp standing-seam / roof panel joint lines across South Annex main white roof & East cream roof (in g_micro!)
    for jx_a in np.linspace(28.2, 40.6, 6):
        g_micro.balok((jx_a - 0.028, -19.95, 6.802), (jx_a + 0.028, 14.85, 6.820), "NANO_ACP_Abu_Terang")
    for jy_a in (-13.0, -3.5, 6.0):
        g_micro.balok((27.35, jy_a - 0.032, 6.802), (41.40, jy_a + 0.032, 6.822), "NANO_ACP_Abu_Sedang")
    for jx_e in np.linspace(28.2, 40.6, 6):
        g_micro.balok((jx_e - 0.025, 15.15, 4.682), (jx_e + 0.025, 22.38, 4.698), "NANO_ACP_Abu_Terang")
    # Lower East flat loading bay + steel roll-up loading shutter + yellow/black bumper bollards!
    g.balok((27.19, 15.0, 0.00), (41.57, 22.54, 4.45), "NANO_Annex_Krem")
    g.balok((27.05, 14.9, 4.42), (41.72, 22.68, 4.68), "NANO_ACP_Putih_Coping")
    # Steel roll-up loading shutter facing East (+Y = 22.54)
    g.balok((32.15, 22.50, 0.04), (36.61, 22.62, 3.32), "NANO_ACP_Charcoal")
    g.balok((32.28, 22.54, 0.06), (36.48, 22.60, 3.16), "NANO_Louver")
    g.balok((32.10, 22.52, 3.18), (36.66, 22.84, 3.60), "NANO_Galvanized")  # overhead shutter drum hood
    for sh_z in np.linspace(0.28, 3.00, 11):
        g_micro.kotak((34.38, 22.615, sh_z), (4.16, 0.025, 0.045), "NANO_Galvanized")
    # Yellow-and-black corner bumper bollards at loading bay & Annex NW/SW corners
    for bx_a, by_a in [(31.82, 22.92), (36.94, 22.92), (26.95, 22.78), (41.82, 22.78), (26.95, -20.38), (41.82, -20.38)]:
        g.silinder((bx_a, by_a, 0.02), (bx_a, by_a, 0.96), 0.088, "NANO_Bollard_Yellow", 10)
        for bz in (0.28, 0.56, 0.80):
            g.silinder((bx_a, by_a, bz), (bx_a, by_a, bz + 0.10), 0.094, "NANO_Rubber_Black", 10)
    # Split-AC outdoor units w/ brackets & copper piping on Annex North/West alley wall!
    for ay_ac in (-8.2, 1.5, 10.6):
        g.kotak((26.92, ay_ac, 2.55), (0.38, 0.86, 0.62), "NANO_AC_Body")
        g.kotak((26.72, ay_ac - 0.12, 2.55), (0.04, 0.44, 0.44), "NANO_AC_Fan")
        g.batang((27.19, ay_ac - 0.30, 2.20), (26.78, ay_ac - 0.30, 2.24), 0.04, 0.04, "NANO_Galvanized")
        g.batang((27.19, ay_ac + 0.30, 2.20), (26.78, ay_ac + 0.30, 2.24), 0.04, 0.04, "NANO_Galvanized")
        g.silinder((27.14, ay_ac + 0.48, 2.40), (27.14, ay_ac + 0.48, 5.20), 0.030, "NANO_Pipe_Insul", 8)
    # Annex West entrance canopy porch + DEEP FRAMED DARK-BACKED WINDOWS!
    g.balok((29.2, -23.0, 3.10), (38.8, -20.14, 3.45), "NANO_ACP_Charcoal")
    for px_a in (29.8, 38.2):
        g.silinder((px_a, -22.6, 0.0), (px_a, -22.6, 3.12), 0.14, "NANO_Baja_Gelap", 10)
    for wy_a in (-13.0, -3.5, 6.0):
        tambah_jendela_framed_annex(g, '-X', 27.19, wy_a, 4.45, 6.8, 1.70, n_panes=4)
        tambah_jendela_framed_annex(g, '+X', 41.57, wy_a, 4.45, 6.8, 1.70, n_panes=4)
    tambah_jendela_framed_annex(g, '-Y', -20.14, 34.38, 4.45, 9.8, 1.70, n_panes=6)

    # Small raised granite corner planter bed near SW corner of South White Annex (matches c5dea43d!)
    g.balok((41.60, -22.10, 0.00), (43.20, -20.30, 0.34), "NANO_Granit_Step")
    g.balok((41.72, -21.98, 0.28), (43.08, -20.42, 0.32), "NANO_Tanah")

    # SW Covered Bike/Walkway Pergola (X in [+22.80, +29.00], Y in [-38.80, -33.60], 1:1 sat_z20_nano.jpg! -> g01 Tapak)
    g = g01
    g.balok((22.80, -38.80, 0.06), (29.00, -33.60, 0.16), "NANO_Paving_Herr")
    for px_p in (23.05, 25.90, 28.75):
        for py_p in (-38.55, -33.85):
            g.silinder((px_p, py_p, 0.16), (px_p, py_p, 2.75), 0.065, "NANO_Baja_Gelap", 10)
    for py_p in np.linspace(-38.55, -33.85, 5):
        g.batang((22.80, py_p, 2.75), (29.00, py_p, 2.95), 0.07, 0.10, "NANO_Baja_Gelap")
    g.tambah(
        np.array([(22.80, -38.80, 2.82), (29.00, -38.80, 3.02), (29.00, -33.60, 3.02), (22.80, -33.60, 2.82)], float),
        np.array([[0, 1, 2, 3]], int), "NANO_Kaca_Pergola",
    )
    # Steel EV bike charging dock rail + 2 charger posts + 2 yellow UNAIR Electric Bikes! (-> g12_furn Perabot!)
    g = g12_furn
    g.balok((23.45, -35.05, 0.16), (28.35, -34.85, 0.24), "NANO_Baja_Gelap")
    for rx_b in (24.3, 25.9):
        g.kotak((rx_b, -34.95, 0.68), (0.18, 0.16, 0.90), "NANO_ACP_Putih")
        g.kotak((rx_b, -35.035, 0.96), (0.14, 0.02, 0.22), "NANO_ACP_Biru")
        g_micro.kotak((rx_b, -35.045, 1.02), (0.045, 0.02, 0.045), "NANO_Led_Amber")
        tambah_sepeda_unair(g, g_micro, rx_b, -36.45, 0.16, rot_deg=0.0)
    # Remaining minimalist steel bike rack loops on East side (-> g12_furn)
    for rx_r in (27.4, 28.0):
        g.batang((rx_r, -37.0, 0.16), (rx_r, -37.0, 0.85), 0.032, 0.032, "NANO_Stainless")
        g.batang((rx_r, -35.8, 0.16), (rx_r, -35.8, 0.85), 0.032, 0.032, "NANO_Stainless")
        g.batang((rx_r, -37.0, 0.85), (rx_r, -35.8, 0.85), 0.032, 0.032, "NANO_Stainless")

    # North Walkway Shed Canopy with Royal-Blue Planter Curbs (sesuai sv06! -> g01 Tapak, semak -> g11_bush)
    g = g01
    g.balok((-25.5, -18.5, 0.06), (-23.2, 16.5, 0.34), "NANO_ACP_Biru")
    g.balok((-25.2, -18.2, 0.28), (-23.5, 16.2, 0.38), "NANO_Rumput")
    for sy_n in np.linspace(-16.5, 14.5, 7):
        g.kotak((-24.35, sy_n, 1.55), (0.28, 0.28, 2.48), "NANO_ACP_Abu_Sedang")
        g.kotak((-24.35, sy_n, 0.55), (0.38, 0.38, 0.42), "NANO_Andesit")
        semak_daun_3d(g11_bush, (-24.35, sy_n + 2.2, 0.38), 0.52, 0.90, 0.44, n_leaf=24, seed=int(1200 + sy_n))
    g.tambah(
        np.array([(-25.8, -18.8, 2.86), (-23.0, -18.8, 2.72), (-23.0, 16.8, 2.72), (-25.8, 16.8, 2.86)], float),
        np.array([[0, 1, 2, 3]], int), "NANO_Atap_Service",
    )

    # Twin-Globe Classic Boulevard Street Lamps (sesuai u05, digeser bersih dari warm sidewalk -43.4! -> g12_furn Perabot!)
    g = g12_furn
    lamp_spots = [(-17.5, -45.2), (-17.5, -51.8), (14.5, -45.2), (14.5, -51.8), (-29.4, -12.0), (-29.4, 14.0)]
    for lx_s, ly_s in lamp_spots:
        g.silinder((lx_s, ly_s, 0.02), (lx_s, ly_s, 4.35), 0.075, "NANO_Baja_Gelap", 10, r2=0.05)
        g.batang((lx_s, ly_s - 0.58, 4.25), (lx_s, ly_s + 0.58, 4.25), 0.05, 0.05, "NANO_Baja_Gelap")
        for gy_l in (ly_s - 0.58, ly_s + 0.58):
            g.silinder((lx_s, gy_l, 4.25), (lx_s, gy_l, 4.48), 0.04, "NANO_Baja_Gelap", 8)
            g.bola((lx_s, gy_l, 4.65), 0.22, "NANO_Lampu_Globe", 14, 10)

    # ================================================================== RAKIT 10 PART MESH BERNOMOR + NESTING SUB-OBJEK
    ob01 = _make_part("01_Tapak_Jalan_Ramp_Promenade", g01, akar, c_tapak)
    ob02 = _make_part("02_Podium_Lobi_Tangga_C60_Eksterior", g02, akar, c_str)
    ob03 = _make_part("03_Menara_10L_Fasad_Jendela", g03, akar, c_str)
    ob04 = _make_part("04_Atap_Konservatori_Piramida_MERO", g04, akar, c_atap)
    ob05 = _make_part("05_Atap_PLTS_Panel_Surya", g05, akar, c_atap)
    ob06 = _make_part("06_Pylon_Signage_Emblem_UNAIR", g06, akar, c_atap)
    ob07 = _make_part("07_Sayap_Annex_Selatan_Ramp_Timur", g07, akar, c_annex)
    ob08 = _make_part("08_Interior_Lobi_Ruang_Terlihat", g08, akar, c_annex)
    ob09 = _make_part("09_MEP_60AC_Tangga_Pipa", g09, akar, c_annex)
    ob10 = _make_part("10_Detail_Mikro_Railing_Awning_NoShadow", g_micro, akar, c_annex, shadow=False)

    # Nesting semua emblem, decal, dan teks C60 ke parent bernomor masing-masing sambil menjaga matrix_world eksak!
    bpy.context.view_layer.update()
    for ch in children_02:
        mw = ch.matrix_world.copy()
        ch.parent = ob02
        ch.matrix_world = mw
        _link_obj(ch, c_str)
    for ch in children_06:
        mw = ch.matrix_world.copy()
        ch.parent = ob06
        ch.matrix_world = mw
        _link_obj(ch, c_atap)

    # ================================================================== 11. VEGETASI (POHON PENEDUH TEROPTIMASI, PALEM RAJA, SEMAK 3D)
    p11 = bpy.data.objects.new("11_Vegetasi_Pohon_Palem_GLBv2", None)
    p11.parent = akar
    c_veg.objects.link(p11)
    _make_part("11b_Semak_Planter_3D", g11_bush, p11, c_veg)

    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    instance_glb_prop(
        pohon_glb, p11,
        [
            (-26.2, -37.0, 0.04, 25.0, 0.96),
            (-26.5, -49.5, 0.04, 145.0, 1.04),
            ( 34.5, -38.4, 0.04, 210.0, 1.05),
            ( 35.5, -49.5, 0.04, 80.0, 1.06),
            ( 42.4, -21.2, 0.30, 15.0, 0.56),
            (-24.8,  26.0, 0.04, 305.0, 0.92),
            ( 32.0,  31.0, 0.04, 55.0, 1.02),
            (-12.0,  43.2, 0.08, 175.0, 0.88),
            ( 18.0,  43.2, 0.08, 40.0, 0.94),
        ],
        coll=c_veg,
    )
    palem_glb = GLB_V2_DIR / "alam" / "palem_raja_detail.glb"
    instance_glb_prop(
        palem_glb, p11,
        [
            (-19.8, -34.20, Z_PODIUM + 0.14, 15.0, 0.62),
            ( 14.4, -34.20, Z_PODIUM + 0.14, 130.0, 0.62),
            (-22.8,  -8.0, 0.06, 240.0, 0.60),
            (-22.8,   9.5, 0.06, 65.0, 0.60),
        ],
        coll=c_veg,
    )

    # ================================================================== 12. PERABOT (SEPEDA UNAIR, KIOSK, LAMPU, BANGKU, SAMPAH, HIDRAN glb_v2)
    p12 = bpy.data.objects.new("12_Perabot_Sepeda_Bangku_Hidran_GLBv2", None)
    p12.parent = akar
    c_veg.objects.link(p12)
    _make_part("12b_Sepeda_Kiosk_Lampu_UNAIR", g12_furn, p12, c_veg)

    # 3-bin sorting stations (local +Y = back, -Y = openings at rot=0°):
    # Removed from formal VIP glass canopy entrance; tucked flush against dark granite retaining wall on Z_LOWER!
    sampah_glb = GLB_V2_DIR / "perabot" / "tempat_sampah_detail.glb"
    instance_glb_prop(
        sampah_glb, p12,
        [
            (-9.15, -35.98, Z_LOWER, 0.0, 1.0),    # North lower terrace between bike dock (-10.3) & corner bollard (-8.1)
            (19.80, -35.98, Z_LOWER, 0.0, 1.0),    # South lower terrace outer end beside walkway to SW pergola
        ],
        coll=c_veg,
    )
    # Campus benches (local -Y = backrest, +Y = seat at rot=0°; rot=180° backs against +Y wall facing -Y promenade!):
    bangku_glb = GLB_V2_DIR / "perabot" / "bangku_detail.glb"
    instance_glb_prop(
        bangku_glb, p12,
        [
            ( 11.80, -36.18, Z_LOWER, 180.0, 1.0),  # Backed against South granite retaining wall, facing -Y promenade
            ( 16.20, -36.18, Z_LOWER, 180.0, 1.0),  # Backed against South granite retaining wall, facing -Y promenade
            (-11.50, -51.60, 0.02,      0.0, 1.0),  # Outer West boulevard edge, facing +Y toward walk & GKB NANO
            (  8.50, -51.60, 0.02,      0.0, 1.0),  # Outer West boulevard edge, facing +Y toward walk & GKB NANO
        ],
        coll=c_veg,
    )
    hidran_glb = GLB_V2_DIR / "perabot" / "hidran_detail.glb"
    instance_glb_prop(
        hidran_glb, p12,
        [
            (-20.9, -36.5, Z_LOWER, -90.0, 1.0),   # persis di samping Air Minum kiosk (v1_14!)
            (-23.6, -21.2, 0.07, -90.0, 1.0),
        ],
        coll=c_veg,
    )

    bpy.context.view_layer.update()
    top_names = sorted(c.name for c in akar.children)
    assert len(top_names) == 12, f"Expected 12 top-level parts under GKB_NANO_FTMM_UNAIR, got {len(top_names)}: {top_names}"
    print(f"[NANO] Top-level named parts under GKB_NANO_FTMM_UNAIR ({len(top_names)}): {top_names}")
    return akar


def export_and_render():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    buat_gkb_nano(DETAIL)

    # Statistik cepat geometri
    total_v = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == 'MESH')
    total_t = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    print(f"[NANO] Scene mesh stats: {total_v:,} verts, {total_t:,} tris")

    # Pack semua tekstur sebelum simpan/export
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    out_glb = Path(os.environ.get("NANO_OUT", str(OUT_DIR / "gkb_nano_detail.glb")))
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format='GLB',
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_apply=True,
    )
    print(f"[NANO] Exported {out_glb} ({out_glb.stat().st_size / (1024 * 1024):.2f} MB)")

    out_blend = out_glb.with_suffix(".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"[NANO] Saved {out_blend}")

    # Render 10 angles 1440x900 EEVEE AgX
    # PENTING: Bidang horizon 2000x2000 m ditambahkan SETELAH export GLB & save .blend!
    render_dir = Path(os.environ.get("NANO_RENDER_DIR", str(OUT_DIR / "renders" / "gkb_nano_v5")))
    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene

    # Render-only 8000x8000 m procedural Surabaya urban-green/gray horizon ground plane (Z=-0.10, no shadow)
    # Diperluas & diberi variasi noise prosedural lembut agar TIDAK ada sudut persegi atau warna datar!
    bm_h = bmesh.new()
    s_h = 4000.0
    v0 = bm_h.verts.new((-s_h, -s_h, -0.10))
    v1 = bm_h.verts.new(( s_h, -s_h, -0.10))
    v2 = bm_h.verts.new(( s_h,  s_h, -0.10))
    v3 = bm_h.verts.new((-s_h,  s_h, -0.10))
    bm_h.faces.new((v0, v1, v2, v3))
    me_h = bpy.data.meshes.new("RenderOnly_HorizonPlane")
    bm_h.to_mesh(me_h)
    bm_h.free()
    mat_h = bpy.data.materials.new("RenderOnly_HorizonMat")
    nt_h = mat_h.node_tree
    nt_h.nodes.clear()
    out_h = nt_h.nodes.new("ShaderNodeOutputMaterial")
    bsdf_h = nt_h.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_h.inputs["Roughness"].default_value = 0.94
    bsdf_h.inputs["Metallic"].default_value = 0.0
    tc_h = nt_h.nodes.new("ShaderNodeTexCoord")
    ns1 = nt_h.nodes.new("ShaderNodeTexNoise")
    ns1.inputs["Scale"].default_value = 0.0025
    ns1.inputs["Detail"].default_value = 3.0
    ns1.inputs["Roughness"].default_value = 0.48
    rmp_h = nt_h.nodes.new("ShaderNodeValToRGB")
    rmp_h.color_ramp.elements[0].position = 0.28
    rmp_h.color_ramp.elements[0].color = _srgb_to_lin("#586552")  # calm distant urban canopy green
    rmp_h.color_ramp.elements[1].position = 0.72
    rmp_h.color_ramp.elements[1].color = _srgb_to_lin("#6c7268")  # subtle warm concrete-gray horizon
    nt_h.links.new(tc_h.outputs["Object"], ns1.inputs["Vector"])
    nt_h.links.new(ns1.outputs["Fac"], rmp_h.inputs["Fac"])
    nt_h.links.new(rmp_h.outputs["Color"], bsdf_h.inputs["Base Color"])
    nt_h.links.new(bsdf_h.outputs["BSDF"], out_h.inputs["Surface"])
    me_h.materials.append(mat_h)
    ob_h = bpy.data.objects.new("RenderOnly_HorizonPlane", me_h)
    ob_h.visible_shadow = False
    scene.collection.objects.link(ob_h)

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

    world = bpy.data.worlds.new("Sky_NANO")
    scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.24
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(36)
    sky.sun_rotation = math.radians(42)
    sky.air_density = 1.4
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.6
    elif hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.6
    wnt.links.new(sky.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", type='SUN')
    sun.energy = 3.2
    sun.color = (1.0, 0.94, 0.85)
    sun.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("Sun", sun)
    sun_o.rotation_euler = (math.radians(52), math.radians(8), math.radians(-42))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam")
    cam.clip_end = 10000
    cam_o = bpy.data.objects.new("Cam", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    # Optional render filter env var for fast targeted micro-re-renders while still rebuilding .glb/.blend
    only_views = {v.strip() for v in os.environ.get("NANO_ONLY", "").split(",") if v.strip()}

    def shoot(pos, tgt, name, lens=28, ortho_scale=None):
        if only_views and name not in only_views:
            return
        if ortho_scale is not None:
            cam.type = 'ORTHO'
            cam.ortho_scale = ortho_scale
        else:
            cam.type = 'PERSP'
            cam.lens = lens
        cam_o.location = Vector(pos)
        cam_o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / name)
        bpy.ops.render.render(write_still=True)
        print(f"[NANO] Rendered {name}")

    # 10 sudut wajib audit QA V3 (Elevated Plinth + Stepped C60 Monument 1:1 v1_06.jpg!)
    shoot((0.0, -86.0, 14.0), (0.0, -24.0, 28.5), "01_front_west_hero.png", lens=22)
    shoot((-70.0, -78.0, 62.0), (0.0, -2.0, 28.0), "02_aerial_nw_34.png", lens=27)
    shoot((78.0, -80.0, 62.0), (6.0, -6.0, 27.0), "03_aerial_sw_34.png", lens=27)
    shoot((-58.0, 84.0, 52.0), (2.0, 8.0, 27.0), "04_east_rear_34.png", lens=25)
    shoot((-88.0, 0.0, 26.0), (0.0, 0.0, 29.0), "05_north_side.png", lens=22)
    shoot((90.0, -2.0, 30.0), (4.0, 0.0, 29.0), "06_south_side.png", lens=22)
    if not only_views or "07_topdown_satellite_match.png" in only_views:
        cam.type = 'ORTHO'
        cam.ortho_scale = 118.0
        cam_o.location = Vector((7.0, -3.0, 145.0))
        cam_o.rotation_euler = (0.0, 0.0, math.radians(90.0))
        scene.render.filepath = str(render_dir / "07_topdown_satellite_match.png")
        bpy.ops.render.render(write_still=True)
        print("[NANO] Rendered 07_topdown_satellite_match.png")

    # 08: Straight-on hero match of v1_06.jpg (warm striped apron, 2 promenade steps, checker terrace,
    # 6 L/R dark stairs, 4 white-edged ceremonial C60 steps, ramp w/ rail, dark planters, NW bikes & canopy!)
    shoot((-0.8, -50.2, 2.55), (-0.2, -33.2, 3.55), "08_closeup_canopy_buckyball.png", lens=24)
    shoot((-34.0, -46.0, 72.0), (2.0, 4.0, 52.0), "09_closeup_crown_rooftop_plts.png", lens=26)
    shoot((44.0, -34.0, 49.5), (16.0, -8.0, 49.0), "10_closeup_arch_detail.png", lens=28)
    # Sudut yang sama dengan video 2024 (`19_vid1_2024_acc_elevated_profile.jpg`)
    shoot((112.0, -44.0, 25.0), (22.5, -9.0, 44.0), "13_foto_2024_selatan.png", lens=52)
    # 11: Elevated asphalt drop-off driveway close-up matching v3_04.jpg!
    shoot((-2.4, -33.4, 2.75), (2.4, -26.8, 3.05), "11_closeup_dropoff_asphalt.png", lens=24)
    # 12: Long flared South exit ramp + concrete apron + SW bike pergola + South Annex!
    shoot((47.5, -31.2, 4.4), (18.0, -29.5, 2.2), "12_closeup_south_ramp.png", lens=24)


if __name__ == "__main__":
    export_and_render()
