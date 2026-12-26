r"""
Gedung NANI (Fakultas Farmasi) — Universitas Airlangga Kampus C (MERR-C, Surabaya)
V4 (26 Des 2026): tinggi dan mahkota diukur ulang dari foto drone `2025_dec_aerial_front_oblique.jpg` dan satelit z=20.
Yang berubah dari V3: tinggi antarlantai 3,65 -> 4,05 m, lantai mundur krem di atas attic, piramida 5,8 -> 9,3 m,
sepuluh jendela attic dan pilar putih di sisi utara/selatan, letak AC mengikuti satelit.
Taksiran (belum ada foto dekat): sisi utara dianggap sama dengan selatan; sisi timur lantai mundur dibuat polos.

Seluruh struktur dipecah rapi menjadi 12 bagian bernama (`01_...` s/d `12_...`) di bawah
`Gedung_NANI_Farmasi` (dan 5 Outliner Collection) agar masterplan-ready & mudah diverifikasi:

  [NANI_01_Tapak]
    01_Tapak_Jalan_Boulevard_PosJaga         (standalone tapak — toggleable untuk integrasi masterplan!)
  [NANI_02_Plinth_Menara]
    02_Plinth_Ramp_Monumen_NANI
    03_Menara_10L_Fasad_Jendela
  [NANI_03_Atap_Sayap_Kanopi]
    04_Atap_Louver3D_Piramida_Kaca
    05_Sayap_Podium_Timur_Skylight           (full-length East rear podium/corridor wing + 5 skylight bays)
    06_Kanopi_Signage_Emblem_UNAIR           (kanopi drop-off + 3D signage + 5 emblem/decal UNAIR)
  [NANI_04_Interior_MEP_Detail]
    07_Interior_Lobi_Lab_Terlihat
    08_MEP_70AC_Tangga_AirFeel
    09_Detail_Mikro_Railing_Awning_NoShadow  (visible_shadow=False)
  [NANI_05_Vegetasi_Perabot]
    10_Bendera_3_Animasi_3D                  (3 tiang + 3 bendera 3D animasi Shape Key utuh!)
    11_Vegetasi_Pohon_Palem_GLBv2            (planter/bougainvillea + pohon_peneduh DECIMATE 0.30 + palem)
    12_Perabot_Sepeda_Bangku_Hidran_GLBv2    (2 sepeda listrik UNAIR + bangku/sampah/hidran glb_v2)

Local Coordinate System (muka = "-Y", unrotated, centered at (0,0), Z=0 street grade):
  -Y (Y = -26.427 m) : FRONT / real-world WEST facade (facing Maliboronair Boulevard)
  +Y (Y = +26.427 m) : REAR  / real-world EAST facade (facing East Podium Wing & East Service Road)
  -X (X = -22.4825 m): LEFT  / real-world NORTH facade (viewer's left looking at Front)
  +X (X = +22.4825 m): RIGHT / real-world SOUTH facade (viewer's right looking at Front)

Outputs:
  - gedung_nani_detail.glb  (preserves 3 Shape-Key animated 3D cloth flags + 21 morph targets!)
  - gedung_nani_detail.blend
  - renders/gedung_nani/01..10_*.png (1440x900 EEVEE AgX)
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


# ------------------------------------------------------------------ Constants (1:1 Audited)
W_MAIN = 44.965
D_MAIN = 52.854
HW = W_MAIN * 0.5   # 22.4825
HD = D_MAIN * 0.5   # 26.4270

Z_STREET = 0.00
Z_DECK = 1.35
Z_L1 = 2.20
H_L1 = 5.60
Z_L2 = Z_L1 + H_L1  # 7.80
N_TYP = 8
H_TYP = 4.05        # L2..L9: diukur dari foto drone Des 2025 (dua cara: 3,93 dan 4,07-4,14 m; sebelumnya 3,65)
H_SPANDREL = 1.85   # bright silver-gray proud horizontal spandrel
H_WIN = H_TYP - H_SPANDREL  # recessed dark ribbon window strip
SPANDREL_OVERHANG = 0.70

Z_BEAM0 = Z_L2 + N_TYP * H_TYP  # 40.20
Z_BEAM1 = Z_BEAM0 + 0.90        # 41.10 balok biru
Z_L10_1 = Z_BEAM1 + 4.30        # 45.40 dak attic (teras keliling lantai mundur)
Z_PARAPET = Z_L10_1 + 0.30      # 45.70
VC10 = Z_PARAPET - 2.70         # pusat jendela kecil attic

# Lantai mundur berwarna krem di atas attic: terlihat di foto drone (sisi selatan) dan satelit z=20
SB_X, SB_Y0, SB_Y1 = 19.0, -23.6, 22.7
Z_SB = Z_PARAPET + 6.40         # 52.10 dak atap tempat AC dan penthouse
Z_L11 = Z_SB + 2.80             # 54.90 atap penthouse salib
Z_PENT_W = Z_SB + 0.45          # 52.55 kotak kaca barat
Z_CURB_TOP = Z_SB + 3.95        # 56.05 kaki piramida
Z_APEX = Z_CURB_TOP + 9.30      # 65.35 puncak piramida (kemiringan 43 derajat)

SK_CX = 0.0
SK_CY = -6.05
SK_HALF = 9.80                  # 19.6 x 19.6 m square pyramid base


# ------------------------------------------------------------------ Material Helpers
def _srgb_to_lin(hx: str):
    hx = hx.lstrip("#")
    r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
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
    coat_rough: float = 0.04,
    norm_strength: float = 0.60,
    ubin: float = 2.0,
    ao_mix: float = 0.0,
    ao_dist: float = 0.65,
    emission_hex: str = None,
    emission_strength: float = 0.0,
    dua_sisi: bool = False,
    specular_ior: float = 0.5,
    alpha_val: float = 1.0,
):
    """Build packed Blender 5.2 PBR material and register placeholder in kit.MAT."""
    # Register with tekstur="_custom", ubin=1.0 so kit.mesh() ALWAYS creates UVMap in meter units
    # without double-scaling UVs!
    bahan(nama, tint_hex, kasar=rough_val, logam=metallic, tekstur="_custom", ubin=1.0, dua_sisi=dua_sisi)

    mat = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_val
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular_ior
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = _srgb_to_lin(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha_val < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha_val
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

    if ao_mix > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.45, 0.45, 0.47, 1.0)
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


def daftar_material_nani():
    """Register all Gedung NANI high-res custom PBR materials (using kit.MAT)."""
    # ACP Cladding (bright fraternal twin palette vs NANO!)
    buat_pbr("NANI_ACP_Putih",
             TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", TEX_DIR / "acp_putih_r.png",
             tint_hex="#f3f6fa", norm_strength=0.45, ubin=3.6, ao_mix=0.22, ao_dist=0.80, coat=0.10)
    buat_pbr("NANI_ACP_Silver_Terang",
             TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", TEX_DIR / "acp_putih_r.png",
             tint_hex="#e2e6ec", norm_strength=0.48, ubin=3.65, ao_mix=0.25, ao_dist=0.85, coat=0.12)
    buat_pbr("NANI_ACP_Abu_Halus",
             TEX_DIR / "acp_abu_sedang_d.png", TEX_DIR / "acp_abu_sedang_n.png", TEX_DIR / "acp_abu_sedang_r.png",
             tint_hex="#dfe4ea", norm_strength=0.48, ubin=3.65, ao_mix=0.25, ao_dist=0.80, coat=0.10)
    buat_pbr("NANI_ACP_Abu_Sedang",
             TEX_DIR / "acp_putih_d.png", TEX_DIR / "acp_putih_n.png", TEX_DIR / "acp_putih_r.png",
             tint_hex="#cfd6e0", norm_strength=0.45, ubin=3.65, ao_mix=0.22, ao_dist=0.80, coat=0.08)
    buat_pbr("NANI_ACP_Abu_Gelap",
             TEX_DIR / "acp_abu_gelap_d.png", TEX_DIR / "acp_abu_gelap_n.png", TEX_DIR / "acp_abu_gelap_r.png",
             tint_hex="#9aa2ae", norm_strength=0.52, ubin=3.6, ao_mix=0.28, ao_dist=0.75, coat=0.10)
    buat_pbr("NANI_ACP_Biru_UNAIR",
             TEX_DIR / "acp_biru_unair_d.png", TEX_DIR / "acp_biru_unair_n.png", TEX_DIR / "acp_biru_unair_r.png",
             tint_hex="#1c56b8", norm_strength=0.45, ubin=3.6, ao_mix=0.22, ao_dist=0.70, coat=0.22)
    buat_pbr("NANI_Biru_Solid", tint_hex="#164da8", rough_val=0.30, metallic=0.12, coat=0.25)
    buat_pbr("NANI_Kuning_Kerb", tint_hex="#f2be1a", rough_val=0.68, ao_mix=0.15)
    buat_pbr("NANI_Putih_Kerb", tint_hex="#f0f0ec", rough_val=0.72, ao_mix=0.15)

    # Glazing & Interior Depth (V2 AAA tuned transparency for lit room & truss visibility!)
    buat_pbr("NANI_Kaca_Ribbon",
             TEX_DIR / "kaca_ribbon_d.png", TEX_DIR / "kaca_ribbon_n.png", None,
             tint_hex="#cfe0ee", rough_val=0.06, metallic=0.08, coat=0.72, coat_rough=0.03,
             norm_strength=0.18, ubin=3.2, specular_ior=0.72, alpha_val=0.46, dua_sisi=True)
    buat_pbr("NANI_Kaca_Spine_Hijau",
             TEX_DIR / "kaca_spine_hijau_d.png", TEX_DIR / "kaca_spine_hijau_n.png", None,
             tint_hex="#2fb0a2", rough_val=0.06, metallic=0.18, coat=0.88, coat_rough=0.03,
             norm_strength=0.20, ubin=3.65, specular_ior=0.78, alpha_val=0.62)
    buat_pbr("NANI_Kaca_Piramid",
             None, TEX_DIR / "kaca_ribbon_n.png", None,
             tint_hex="#11161e", rough_val=0.09, metallic=0.16, coat=0.50, coat_rough=0.06,
             norm_strength=0.14, ubin=3.5, dua_sisi=True, specular_ior=0.52, alpha_val=0.75)
    buat_pbr("NANI_Kaca_Penthouse",
             TEX_DIR / "kaca_ribbon_d.png", TEX_DIR / "kaca_ribbon_n.png", None,
             tint_hex="#4e6d8a", rough_val=0.05, metallic=0.26, coat=0.92, norm_strength=0.16, ubin=2.4)
    buat_pbr("NANI_Kaca_Lobby",
             TEX_DIR / "kaca_ribbon_d.png", TEX_DIR / "kaca_ribbon_n.png", None,
             tint_hex="#5b7280", rough_val=0.04, metallic=0.10, coat=0.82, norm_strength=0.12, ubin=3.0, alpha_val=0.26)
    buat_pbr("NANI_Kaca_L10",
             TEX_DIR / "kaca_ribbon_d.png", TEX_DIR / "kaca_ribbon_n.png", None,
             tint_hex="#18222e", rough_val=0.06, metallic=0.26, coat=0.82, norm_strength=0.15, ubin=1.5)
    buat_pbr("NANI_Tirai_Krem", tint_hex="#e0dacb", rough_val=0.85, ubin=2.0, dua_sisi=True)
    buat_pbr("NANI_Tirai_Krem_B", tint_hex="#cbc6b6", rough_val=0.87, ubin=2.0, dua_sisi=True)
    buat_pbr("NANI_Interior_Gelap", tint_hex="#0f1318", rough_val=0.95)
    buat_pbr("NANI_Plafon_Kantor", tint_hex="#eef0f2", rough_val=0.90, ao_mix=0.16)
    buat_pbr("NANI_Dinding_Kantor", tint_hex="#5e6670", rough_val=0.88, ao_mix=0.22)
    buat_pbr("NANI_Dinding_Lit", tint_hex="#ffe2b8", rough_val=0.84, emission_hex="#ffdca3", emission_strength=0.88, dua_sisi=True)
    buat_pbr("NANI_L11_Brace", tint_hex="#434a54", rough_val=0.42, metallic=0.72)
    buat_pbr("NANI_Marmer_Lobby",
             REK_TEX_DIR / "marmer_grigio_d.png", REK_TEX_DIR / "marmer_grigio_n.png", REK_TEX_DIR / "marmer_grigio_r.png",
             tint_hex="#9c735c", coat=0.45, norm_strength=0.32, ubin=1.8)
    buat_pbr("NANI_Marmer_Lobby_Hex",
             TEX_DIR / "marmer_lobby_hex_d.png", TEX_DIR / "marmer_lobby_hex_n.png", TEX_DIR / "marmer_lobby_hex_r.png",
             tint_hex="#ffffff", coat=0.52, coat_rough=0.06, norm_strength=0.30, ubin=1.6)
    buat_pbr("NANI_Resepsionis_Kayu", tint_hex="#6c4932", rough_val=0.42, coat=0.30)

    # Metals & Mullions
    buat_pbr("NANI_Kusen_Gelap", tint_hex="#232830", rough_val=0.34, metallic=0.65)
    buat_pbr("NANI_Kusen_Putih", tint_hex="#eaedf2", rough_val=0.38, metallic=0.18)
    buat_pbr("NANI_Logam_Silver", tint_hex="#c9d0d8", rough_val=0.22, metallic=0.88, coat=0.15)
    buat_pbr("NANI_Chrome", tint_hex="#dfe5ec", rough_val=0.14, metallic=0.92)
    buat_pbr("NANI_Sign_Silver", tint_hex="#f2f5f9", rough_val=0.22, metallic=0.35, coat=0.40)
    buat_pbr("NANI_Metal_Gelap_Teks", tint_hex="#252a32", rough_val=0.28, metallic=0.65)
    buat_pbr("NANI_Emas_Bezel", tint_hex="#d4a73a", rough_val=0.24, metallic=0.90)
    buat_pbr("NANI_Besi_Lampu", tint_hex="#1c2320", rough_val=0.40, metallic=0.72)
    buat_pbr("NANI_Kanopi_Gelap", tint_hex="#20242a", rough_val=0.38, metallic=0.55, dua_sisi=True)
    buat_pbr("NANI_Kanopi_Silver", tint_hex="#b5bcc5", rough_val=0.36, metallic=0.65, dua_sisi=True)
    buat_pbr("NANI_Corrugated_Roof",
             TEX_DIR / "atap_metal_putih_d.png", TEX_DIR / "atap_metal_putih_n.png", TEX_DIR / "atap_metal_putih_r.png",
             tint_hex="#bcc4ce", metallic=0.52, norm_strength=1.25, ubin=1.4, dua_sisi=True)
    buat_pbr("NANI_Atap_Sayap_Timur",
             TEX_DIR / "atap_metal_putih_d.png", TEX_DIR / "atap_metal_putih_n.png", TEX_DIR / "atap_metal_putih_r.png",
             tint_hex="#d8dce0", rough_val=0.44, metallic=0.28, norm_strength=1.05, ubin=1.6, ao_mix=0.24, dua_sisi=True)

    # Louver & Mechanical
    buat_pbr("NANI_Louver_Gelap",
             TEX_DIR / "louver_gelap_d.png", TEX_DIR / "louver_gelap_n.png", TEX_DIR / "louver_gelap_r.png",
             tint_hex="#d4d8de", metallic=0.52, norm_strength=0.85, ubin=2.2, ao_mix=0.25, dua_sisi=True)
    buat_pbr("NANI_AC_Body", tint_hex="#d8dce0", rough_val=0.42, metallic=0.25, ao_mix=0.22)
    buat_pbr("NANI_AC_Fan", tint_hex="#1f2328", rough_val=0.52, metallic=0.55)

    # Stone, Concrete, Paving & Ground
    buat_pbr("NANI_Andesit",
             TEX_DIR / "batu_andesit_gelap_d.png", TEX_DIR / "batu_andesit_gelap_n.png", TEX_DIR / "batu_andesit_gelap_r.png",
             tint_hex="#c6c9cf", norm_strength=0.85, ubin=2.6, ao_mix=0.30, ao_dist=0.65)
    buat_pbr("NANI_Beton_Atap",
             TEX_DIR / "beton_atap_weathered_d.png", TEX_DIR / "beton_atap_weathered_n.png", TEX_DIR / "beton_atap_weathered_r.png",
             tint_hex="#cfd4da", norm_strength=0.65, ubin=6.5, ao_mix=0.30, ao_dist=0.90)
    buat_pbr("NANI_Beton_Penthouse",
             TEX_DIR / "beton_atap_weathered_d.png", TEX_DIR / "beton_atap_weathered_n.png", TEX_DIR / "beton_atap_weathered_r.png",
             tint_hex="#7c828a", norm_strength=0.68, ubin=5.0, ao_mix=0.34, ao_dist=0.80)
    buat_pbr("NANI_Beton_Monumen",
             TEX_DIR / "beton_monumen_d.png", TEX_DIR / "beton_monumen_n.png", TEX_DIR / "beton_monumen_r.png",
             tint_hex="#e6eaef", norm_strength=0.50, ubin=2.8, ao_mix=0.20, ao_dist=0.50)
    buat_pbr("NANI_Beton_Coping",
             TEX_DIR / "beton_monumen_d.png", TEX_DIR / "beton_monumen_n.png", TEX_DIR / "beton_monumen_r.png",
             tint_hex="#eef0f2", norm_strength=0.35, ubin=2.5, ao_mix=0.22, ao_dist=0.45)
    buat_pbr("NANI_Granit_Tangga",
             REK_TEX_DIR / "plaza_granit_krem_d.png", REK_TEX_DIR / "plaza_granit_krem_n.png", REK_TEX_DIR / "plaza_granit_krem_r.png",
             tint_hex="#d8dad8", norm_strength=0.42, ubin=2.4, ao_mix=0.18)
    buat_pbr("NANI_Paving_Boulevard",
             TEX_DIR / "paving_boulevard_d.png", TEX_DIR / "paving_boulevard_n.png", TEX_DIR / "paving_boulevard_r.png",
             tint_hex="#f2f0ec", norm_strength=0.62, ubin=4.2, ao_mix=0.14)
    buat_pbr("NANI_Paving_Herringbone",
             TEX_DIR / "paving_herringbone_d.png", TEX_DIR / "paving_herringbone_n.png", TEX_DIR / "paving_herringbone_r.png",
             tint_hex="#e8e2dc", norm_strength=0.68, ubin=2.2, ao_mix=0.14)
    buat_pbr("NANI_Aspal",
             TEX_DIR / "asphalt_worn_d.png", TEX_DIR / "asphalt_worn_n.png", TEX_DIR / "asphalt_worn_r.png",
             tint_hex="#e4e6e8", norm_strength=0.72, ubin=6.5, ao_mix=0.18, ao_dist=0.55)
    buat_pbr("NANI_Garis_Aspal", tint_hex="#d8dad4", rough_val=0.82)
    buat_pbr("NANI_Besi_Cor", tint_hex="#232629", rough_val=0.58, metallic=0.76)
    buat_pbr("NANI_Galvanis", tint_hex="#aab2ba", rough_val=0.36, metallic=0.78)
    buat_pbr("NANI_Tembaga_Pipa", tint_hex="#b86b42", rough_val=0.34, metallic=0.82)
    buat_pbr("NANI_Pipa_Insulasi", tint_hex="#8d949c", rough_val=0.68, metallic=0.05)
    buat_pbr("NANI_Cat_Kuning_Safety", tint_hex="#f0b818", rough_val=0.38, metallic=0.15, coat=0.25)
    buat_pbr("NANI_Taktil_Kuning", tint_hex="#e6b622", rough_val=0.36, metallic=0.55)
    buat_pbr("NANI_UNAIR_Bike_Kuning", tint_hex="#f4c21a", rough_val=0.22, metallic=0.20, coat=0.72)
    buat_pbr("NANI_Merah_Rambu", tint_hex="#cc1e1a", rough_val=0.30, metallic=0.10, coat=0.35)
    buat_pbr("NANI_Navy_Medallion", tint_hex="#132e63", rough_val=0.28, metallic=0.35, coat=0.40)
    buat_pbr("NANI_Bollard_Hitam", tint_hex="#222528", rough_val=0.45, metallic=0.30)
    buat_pbr("NANI_Ban_Karet", tint_hex="#1e2022", rough_val=0.86)
    buat_pbr("NANI_Krem_Mundur",
             REK_TEX_DIR / "plester_halus_d.png", REK_TEX_DIR / "plester_halus_n.png", REK_TEX_DIR / "plester_halus_r.png",
             tint_hex="#e9e0cf", norm_strength=0.32, ubin=3.0, ao_mix=0.25)
    buat_pbr("NANI_Putih_Plaster",
             REK_TEX_DIR / "plester_halus_d.png", REK_TEX_DIR / "plester_halus_n.png", REK_TEX_DIR / "plester_halus_r.png",
             tint_hex="#f6f7f9", norm_strength=0.35, ubin=3.0, ao_mix=0.25)

    # Turf & Foliage (multi-tone tropical palette!)
    buat_pbr("NANI_Rumput",
             REK_TEX_DIR / "rumput_emerald_d.png", REK_TEX_DIR / "rumput_emerald_n.png", None,
             tint_hex="#d8f0c8", rough_val=0.88, norm_strength=0.58, ubin=3.2, ao_mix=0.18)
    buat_pbr("NANI_Daun_Hijau", tint_hex="#2b5f2e", rough_val=0.60, dua_sisi=True)
    buat_pbr("NANI_Daun_Hijau_2", tint_hex="#3d6e34", rough_val=0.60, dua_sisi=True)
    buat_pbr("NANI_Duranta_Emas", tint_hex="#7e9932", rough_val=0.62, dua_sisi=True)
    buat_pbr("NANI_Daun_Variegata", tint_hex="#8da375", rough_val=0.60, dua_sisi=True)
    # Realistic tropical bougainvillea / ixora crimson-coral & warm hibiscus (no neon magenta!)
    buat_pbr("NANI_Bougainvillea", tint_hex="#9e3240", rough_val=0.64, dua_sisi=True)
    buat_pbr("NANI_Bougainvillea_2", tint_hex="#b84d46", rough_val=0.66, dua_sisi=True)
    buat_pbr("NANI_Bougainvillea_3", tint_hex="#7d2638", rough_val=0.66, dua_sisi=True)
    buat_pbr("NANI_Tanah_Pot", tint_hex="#3a2c22", rough_val=0.92)

    # Emissive Lights
    buat_pbr("NANI_LED_Warm", tint_hex="#fff0d0", rough_val=0.20, emission_hex="#ffe2b0", emission_strength=4.6)
    buat_pbr("NANI_LED_Office", tint_hex="#fff5e0", rough_val=0.20, emission_hex="#ffe6b8", emission_strength=3.6)
    buat_pbr("NANI_LED_Atrium", tint_hex="#ffe4b5", rough_val=0.25, emission_hex="#ffd294", emission_strength=1.10)
    buat_pbr("NANI_Beacon_Red", tint_hex="#ff2a1f", rough_val=0.12, coat=0.85, emission_hex="#ff2214", emission_strength=8.5)
    buat_pbr("NANI_Lampu_Globe", tint_hex="#fffef8", rough_val=0.16, coat=0.45, emission_hex="#fff5dd", emission_strength=1.5)


# ------------------------------------------------------------------ Outliner & Modular Hierarchy Helpers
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


# ------------------------------------------------------------------ Reusable Geometry Helpers
def tulis_kiri(m: Muka, teks: str, u_left: float, v_center: float, tinggi: float, mat: str,
               tebal: float = 0.04, n: float = 0.0, lebar_maks: float = None, tebal_huruf: float = 0.004):
    """Add crisp left-aligned extruded 3D text onto a Muka surface (robust vs centered scaling)."""
    cu = bpy.data.curves.new("huruf_l", "FONT")
    cu.body = teks
    cu.size = 1.0
    cu.extrude = 0.0
    cu.offset = tebal_huruf
    cu.resolution_u = 4
    cu.align_x = "LEFT"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("huruf_l", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts[:], edges=bm.edges[:])
    V = np.array([v.co[:] for v in bm.verts])
    bm.verts.index_update()
    F = [[v.index for v in f.verts] for f in bm.faces]
    tepi = [[(l.vert.index, l.link_loop_next.vert.index) for l in e.link_loops][0] for e in bm.edges if len(e.link_loops) == 1]
    bm.free()
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    if not len(V):
        return
    mn, mx = V.min(0), V.max(0)
    s = tinggi / max(mx[1] - mn[1], 1e-6)
    if lebar_maks:
        s = min(s, lebar_maks / max(mx[0] - mn[0], 1e-6))
    V[:, 0] = (V[:, 0] - mn[0]) * s
    V[:, 1] = (V[:, 1] - (mn[1] + mx[1]) * 0.5) * s
    nv = len(V)
    g = Geo()
    atas_, bawah = V.copy(), V.copy()
    atas_[:, 2], bawah[:, 2] = tebal, 0.0
    g.tambah(np.vstack([atas_, bawah]), F + [(b + nv, a + nv, a, b)[::-1] for a, b in tepi], mat)
    m.g.gabung(g, m.M, m.titik(u_left, v_center, n))


def buat_emblem_lingkaran(nama: str, induk, center, radius: float, img_path: Path, normal_axis="-Y",
                          rim_mat="NANI_Emas_Bezel", rim_width=0.045, rim_depth=0.03, beveled_ring=False, coll=None):
    """Create circular RGBA UNAIR Garuda Mukti emblem mesh facing -Y with optional gold or beveled gold-navy ring."""
    if not img_path.exists():
        return None
    cx, cy, cz = center
    segs = 48
    target_coll = coll or bpy.context.scene.collection

    if rim_width > 0.0:
        gr = Geo()
        if beveled_ring and normal_axis == "-Y":
            # Stepped beveled brushed gold outer collar + deep navy recessed channel + inner gold fillet!
            r_in = radius + 0.002
            r_mid1 = radius + rim_width * 0.42
            r_mid2 = radius + rim_width * 0.85
            r_out = radius + rim_width * 1.48
            # Solid white backing disc behind emblem
            gr.silinder((cx, cy + rim_depth + 0.008, cz), (cx, cy - 0.010, cz), r_in + 0.01, "NANI_Putih_Plaster", segs)
            # Outer stepped gold ring (chamfered via bubut)
            gr.bubut([
                (r_mid2 - 0.005, 0.000), (r_out, 0.000),
                (r_out, rim_depth + 0.022), (r_out - 0.020, rim_depth + 0.044),
                (r_mid2, rim_depth + 0.044), (r_mid2 - 0.005, rim_depth + 0.028),
            ], rim_mat, segs, (cx, cy + rim_depth + 0.010, cz), sumbu=(0, -1, 0))
            # Recessed UNAIR deep navy ring
            gr.bubut([
                (r_mid1 - 0.004, 0.008), (r_mid2 + 0.004, 0.008),
                (r_mid2 + 0.004, rim_depth + 0.030), (r_mid1 - 0.004, rim_depth + 0.030),
            ], "NANI_Navy_Medallion", segs, (cx, cy + rim_depth + 0.010, cz), sumbu=(0, -1, 0))
            # Inner crisp gold fillet ring
            gr.bubut([
                (r_in, 0.006), (r_mid1 + 0.003, 0.006),
                (r_mid1 + 0.003, rim_depth + 0.038), (r_in + 0.008, rim_depth + 0.042),
                (r_in, rim_depth + 0.035),
            ], rim_mat, segs, (cx, cy + rim_depth + 0.010, cz), sumbu=(0, -1, 0))
        elif normal_axis == "-Y":
            r_out = radius + rim_width
            gr.silinder((cx, cy + rim_depth, cz), (cx, cy - 0.008, cz), r_out, rim_mat, segs)
            gr.silinder((cx, cy + rim_depth + 0.004, cz), (cx, cy - 0.012, cz), radius + 0.004, "NANI_Putih_Plaster", segs)
        ob_rim = objek(f"{nama}_Rim", gr, induk)
        _link_obj(ob_rim, target_coll)

    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    y_face = cy - 0.016
    vc = bm.verts.new((cx, y_face, cz))
    ring = [bm.verts.new((cx + radius * math.cos(2.0 * math.pi * i / segs), y_face, cz + radius * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
    for i in range(segs):
        f = bm.faces.new((vc, ring[(i + 1) % segs], ring[i]))
        for loop in f.loops:
            vx, _, vz = loop.vert.co
            loop[uv_layer].uv = (0.5 + (vx - cx) / (2.0 * radius), 0.5 + (vz - cz) / (2.0 * radius))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Metallic"].default_value = 0.16
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.30
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    me.materials.append(mat)

    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    target_coll.objects.link(ob)
    return ob


def semak_daun_3d(g: Geo, pos, rx=0.45, ry=0.45, h=0.48, mat1="NANI_Daun_Hijau", mat2="NANI_Daun_Hijau_2",
                  mat3=None, n_cards=24, seed=1):
    """Lush 3D angled-leaf cluster shrub (multi-tone, never smooth spheres!)."""
    rng = np.random.default_rng(seed)
    cx, cy, cz = pos
    g.bola((cx, cy, cz + h * 0.40), min(rx, ry) * 0.38, mat1, 7, 5)
    mats = [mat1, mat2] + ([mat3] if mat3 else [])
    for i in range(n_cards):
        th = rng.uniform(0.0, 2.0 * math.pi)
        ph = rng.uniform(0.08, 0.90) * math.pi * 0.5
        rr = rng.uniform(0.35, 1.0)
        lx = cx + math.cos(th) * math.cos(ph) * rx * rr
        ly = cy + math.sin(th) * math.cos(ph) * ry * rr
        lz = cz + h * 0.12 + math.sin(ph) * h * 0.88
        w = rng.uniform(0.14, 0.26)
        mat = mats[i % len(mats)]
        g.kotak((lx, ly, lz), (w, w * 0.66, 0.024), mat, R=(rng.uniform(-52, 52), rng.uniform(-52, 52), math.degrees(th)))


def hedge_bar(g: Geo, x0, y0, x1, y1, z0, h=0.68, w=0.92, seed=10, layered_tropical=True):
    """Lush organic multi-tone tropical hedge (boxwood + golden duranta front border + variegated accents!)."""
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    lx, ly = max(abs(x1 - x0), w), max(abs(y1 - y0), w)
    g.kotak((cx, cy, z0 + h * 0.40), (lx - 0.18, ly - 0.18, h * 0.74), "NANI_Daun_Hijau")
    rng = np.random.default_rng(seed)
    n_leaf = int(max(lx, ly) * 62)
    for i in range(n_leaf):
        px = rng.uniform(cx - lx * 0.52, cx + lx * 0.52)
        py = rng.uniform(cy - ly * 0.52, cy + ly * 0.52)
        pz = rng.uniform(z0 + 0.06, z0 + h + 0.08)
        if i % 3 == 0:
            pz = rng.uniform(z0 + h * 0.68, z0 + h + 0.10)
        elif i % 3 == 1:
            py = cy + rng.choice([-1, 1]) * rng.uniform(ly * 0.34, ly * 0.54)
        if layered_tropical and py < cy - ly * 0.14 and pz < z0 + h * 0.62:
            mat = "NANI_Duranta_Emas" if i % 4 != 0 else "NANI_Daun_Hijau_2"
        elif layered_tropical and i % 7 == 0:
            mat = "NANI_Daun_Variegata"
        else:
            mat = "NANI_Daun_Hijau" if i % 2 == 0 else "NANI_Daun_Hijau_2"
        g.kotak((px, py, pz), (rng.uniform(0.20, 0.34), rng.uniform(0.16, 0.26), 0.032), mat,
                R=(rng.uniform(-54, 54), rng.uniform(-54, 54), rng.uniform(0, 180)))


def pot_urn_bougainvillea(g: Geo, g_ns: Geo, x, y, z0, scale=1.0, seed=1):
    """Classical fluted gray stone urn pot overflowing with lush 3-tone magenta/crimson bougainvillea (foliage in g_ns)."""
    prof = [
        (0.28 * scale, 0.00),
        (0.28 * scale, 0.08 * scale),
        (0.18 * scale, 0.14 * scale),
        (0.15 * scale, 0.28 * scale),
        (0.32 * scale, 0.52 * scale),
        (0.38 * scale, 0.68 * scale),
        (0.42 * scale, 0.78 * scale),
        (0.36 * scale, 0.80 * scale),
        (0.33 * scale, 0.72 * scale),
    ]
    g.kotak((x, y, z0 + 0.05 * scale), (0.62 * scale, 0.62 * scale, 0.10 * scale), "NANI_Beton_Coping")
    g.bubut(prof, "NANI_Beton_Monumen", 16, (x, y, z0 + 0.10 * scale))
    g.silinder((x, y, z0 + 0.72 * scale), (x, y, z0 + 0.84 * scale), 0.32 * scale, "NANI_Tanah_Pot", 12)
    semak_daun_3d(g_ns, (x, y, z0 + 0.78 * scale), 0.52 * scale, 0.52 * scale, 0.42 * scale,
                  "NANI_Daun_Hijau", "NANI_Daun_Hijau_2", "NANI_Daun_Variegata", n_cards=36, seed=seed)
    semak_daun_3d(g_ns, (x, y, z0 + 0.90 * scale), 0.72 * scale, 0.72 * scale, 0.94 * scale,
                  "NANI_Bougainvillea", "NANI_Bougainvillea_2", "NANI_Bougainvillea_3", n_cards=92, seed=seed + 77)


def railing_stainless(g: Geo, x0, y0, x1, y1, z0, h=0.92, post_step=1.80):
    """Double-rail brushed stainless steel balustrade anchored solidly to concrete coping."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 0.15:
        return
    n_post = max(2, int(round(L / post_step)) + 1)
    for i in range(n_post):
        t = i / (n_post - 1)
        px, py = x0 + dx * t, y0 + dy * t
        g.silinder((px, py, z0), (px, py, z0 + 0.025), 0.055, "NANI_Chrome", 10)
        g.silinder((px, py, z0 + 0.02), (px, py, z0 + h), 0.026, "NANI_Chrome", 10)
    g.silinder((x0, y0, z0 + h), (x1, y1, z0 + h), 0.032, "NANI_Chrome", 12)
    g.silinder((x0, y0, z0 + h * 0.58), (x1, y1, z0 + h * 0.58), 0.019, "NANI_Chrome", 10)
    g.silinder((x0, y0, z0 + h * 0.28), (x1, y1, z0 + h * 0.28), 0.019, "NANI_Chrome", 10)


def lampu_boulevard_kembar(g: Geo, g_ns: Geo, x, y, z0):
    """Ornate classic dark cast-iron twin-globe street lamp with fluted flared base, C-scroll brackets & spire finial."""
    g.kotak((x, y, z0 + 0.18), (0.64, 0.64, 0.36), "NANI_Andesit")
    g.kotak((x, y, z0 + 0.40), (0.72, 0.72, 0.09), "NANI_Beton_Coping")
    zp = z0 + 0.44
    g.bubut([
        (0.24, 0.0), (0.24, 0.08), (0.19, 0.16), (0.17, 0.28),
        (0.18, 0.34), (0.13, 0.48), (0.115, 0.88), (0.13, 0.94),
        (0.095, 1.02), (0.075, 1.12),
    ], "NANI_Besi_Cor", 16, (x, y, zp))
    for fi in range(8):
        ang = fi * 2.0 * math.pi / 8.0
        g_ns.silinder((x + math.cos(ang) * 0.145, y + math.sin(ang) * 0.145, zp + 0.16),
                      (x + math.cos(ang) * 0.105, y + math.sin(ang) * 0.105, zp + 0.90),
                      0.014, "NANI_Besi_Lampu", 6)
    g.silinder((x, y, zp + 1.08), (x, y, zp + 4.02), 0.068, "NANI_Besi_Lampu", 14, 0.044)
    for zr_c in (1.75, 2.85, 3.45):
        g_ns.bubut([(0.055, 0.0), (0.082, 0.04), (0.055, 0.08)], "NANI_Besi_Cor", 12, (x, y, zp + zr_c))
    g_ns.bubut([
        (0.092, 0.0), (0.105, 0.06), (0.060, 0.14), (0.072, 0.19),
        (0.040, 0.28), (0.018, 0.54), (0.004, 0.62),
    ], "NANI_Besi_Cor", 12, (x, y, zp + 4.00))
    for sgn in (-1, 1):
        arm_pts = [
            (x + sgn * 0.03, y, zp + 3.55),
            (x + sgn * 0.28, y, zp + 3.60),
            (x + sgn * 0.56, y, zp + 3.76),
            (x + sgn * 0.76, y, zp + 3.92),
            (x + sgn * 0.84, y, zp + 4.04),
        ]
        g_ns.pipa(arm_pts, 0.026, "NANI_Besi_Lampu", 8, ujung=True)
        scroll_lo = [
            (x + sgn * 0.05, y, zp + 3.24),
            (x + sgn * 0.22, y, zp + 3.28),
            (x + sgn * 0.34, y, zp + 3.42),
            (x + sgn * 0.30, y, zp + 3.56),
            (x + sgn * 0.18, y, zp + 3.52),
            (x + sgn * 0.19, y, zp + 3.42),
        ]
        scroll_hi = [
            (x + sgn * 0.05, y, zp + 3.86),
            (x + sgn * 0.26, y, zp + 3.92),
            (x + sgn * 0.44, y, zp + 3.80),
            (x + sgn * 0.48, y, zp + 3.70),
        ]
        g_ns.pipa(scroll_lo, 0.014, "NANI_Besi_Cor", 6, ujung=True)
        g_ns.pipa(scroll_hi, 0.014, "NANI_Besi_Cor", 6, ujung=True)
        g_ns.bubut([(0.06, 0.0), (0.105, 0.06), (0.092, 0.11), (0.055, 0.12)], "NANI_Besi_Cor", 12, (x + sgn * 0.84, y, zp + 4.02))
        g_ns.bola((x + sgn * 0.84, y, zp + 4.26), 0.20, "NANI_Lampu_Globe", 16, 12)
        g_ns.silinder((x + sgn * 0.84, y, zp + 4.44), (x + sgn * 0.84, y, zp + 4.54), 0.11, "NANI_Besi_Cor", 12, 0.018)


def ac_unit_vrf(g: Geo, g_ns: Geo, cx, cy, z0, sx=1.05, sy=0.78, h=1.42):
    """Detailed rooftop VRF AC condenser unit: vibration rail feet, 3D side louvers, recessed circular fan shroud,
    3-blade dark fan rotor, silver hub & protective wire grille ring."""
    # Twin concrete/steel base vibration rails
    for ry in (-sy * 0.36, sy * 0.36):
        g.kotak((cx, cy + ry, z0 + 0.05), (sx + 0.08, 0.11, 0.10), "NANI_Kusen_Gelap")
    g.kotak((cx, cy, z0 + 0.10 + (h - 0.10) * 0.5), (sx, sy, h - 0.10), "NANI_AC_Body")
    # Recessed dark coil bay + real 3D horizontal louver slats on -Y and +Y faces
    for sgn in (-1, 1):
        fy = cy + sgn * (sy * 0.5 + 0.008)
        g.kotak((cx, fy, z0 + 0.72), (sx * 0.84, 0.018, h * 0.62), "NANI_Interior_Gelap")
        for si in range(6):
            sz = z0 + 0.36 + si * 0.145
            g_ns.kotak((cx, fy + sgn * 0.012, sz), (sx * 0.82, 0.036, 0.018), "NANI_Louver_Gelap",
                       R=(sgn * 26.0, 0, 0))
    # Service valve brass nipple on +X side
    g_ns.silinder((cx + sx * 0.5, cy - 0.16, z0 + 0.34), (cx + sx * 0.5 + 0.08, cy - 0.16, z0 + 0.34), 0.022, "NANI_Tembaga_Pipa", 8)
    g_ns.silinder((cx + sx * 0.5, cy - 0.06, z0 + 0.34), (cx + sx * 0.5 + 0.08, cy - 0.06, z0 + 0.34), 0.014, "NANI_Tembaga_Pipa", 8)
    # Recessed 3D circular fan shroud (hollow bubut ring over dark motor cavity!)
    r_fan = min(sx, sy) * 0.37
    g.silinder((cx, cy, z0 + h - 0.01), (cx, cy, z0 + h + 0.008), r_fan - 0.008, "NANI_Interior_Gelap", 16)
    g.bubut([
        (r_fan - 0.005, 0.00), (r_fan + 0.055, 0.00),
        (r_fan + 0.045, 0.085), (r_fan + 0.005, 0.085), (r_fan - 0.005, 0.055),
    ], "NANI_Kusen_Gelap", 18, (cx, cy, z0 + h - 0.005))
    # Central motor hub + 3 angled dark fan rotor blades!
    g_ns.silinder((cx, cy, z0 + h + 0.005), (cx, cy, z0 + h + 0.055), r_fan * 0.24, "NANI_AC_Fan", 12)
    g_ns.silinder((cx, cy, z0 + h + 0.052), (cx, cy, z0 + h + 0.068), r_fan * 0.12, "NANI_Logam_Silver", 10)
    for b_i in range(3):
        ang = b_i * 120.0 + 18.0
        rad = math.radians(ang)
        bx = cx + math.cos(rad) * r_fan * 0.52
        by = cy + math.sin(rad) * r_fan * 0.52
        g_ns.kotak((bx, by, z0 + h + 0.036), (r_fan * 0.68, r_fan * 0.26, 0.014), "NANI_AC_Fan", R=(18.0, 0.0, ang))
    # Protective concentric top wire grille rings
    for gr_f in (0.48, 0.78):
        rr = r_fan * gr_f
        pts = [(cx + rr * math.cos(2 * math.pi * k / 16), cy + rr * math.sin(2 * math.pi * k / 16), z0 + h + 0.072) for k in range(16)]
        g_ns.pipa(pts, 0.007, "NANI_Galvanis", 5, tutup=True)


def buat_sepeda_listrik_unair(g: Geo, g_ns: Geo, cx, cy, z0, rot_deg=0.0):
    """Iconic yellow UNAIR Electric Bike: step-through frame, black front basket, round headlamp,
    padded seat, chrome handlebars, twin rubber tires w/ hubs & kickstand."""
    gl = Geo()
    gl_ns = Geo()
    # Twin rubber wheels (centered along local X axis at x = ±0.50, r = 0.23 m)
    for wx in (-0.50, 0.50):
        tire_pts = [(wx + 0.205 * math.cos(2 * math.pi * k / 18), 0.0, 0.235 + 0.205 * math.sin(2 * math.pi * k / 18)) for k in range(18)]
        gl.pipa(tire_pts, 0.034, "NANI_Ban_Karet", 8, tutup=True)
        gl.silinder((wx, -0.045, 0.235), (wx, 0.045, 0.235), 0.068, "NANI_Logam_Silver", 12)
        for sp in range(5):
            sa = sp * 2.0 * math.pi / 5.0
            gl_ns.batang((wx, 0.0, 0.235), (wx + 0.18 * math.cos(sa), 0.0, 0.235 + 0.18 * math.sin(sa)), 0.016, 0.012, "NANI_Logam_Silver")
        # Curved yellow fender arc
        f_pts = [(wx + 0.255 * math.cos(math.radians(a)), 0.0, 0.235 + 0.255 * math.sin(math.radians(a))) for a in range(30, 155, 25)]
        gl.pipa(f_pts, 0.028, "NANI_UNAIR_Bike_Kuning", 6, ujung=True)
    # Yellow step-through frame + black battery deck + forks
    gl.kotak((-0.02, 0.0, 0.24), (0.48, 0.22, 0.085), "NANI_Bollard_Hitam")
    gl.pipa([(-0.50, 0.0, 0.235), (-0.28, 0.0, 0.30), (0.18, 0.0, 0.30), (0.38, 0.0, 0.72)], 0.028, "NANI_UNAIR_Bike_Kuning", 8, ujung=True)
    gl.silinder((-0.50, -0.052, 0.235), (-0.24, -0.052, 0.62), 0.018, "NANI_UNAIR_Bike_Kuning", 6)
    gl.silinder((-0.50, 0.052, 0.235), (-0.24, 0.052, 0.62), 0.018, "NANI_UNAIR_Bike_Kuning", 6)
    gl.silinder((0.50, -0.052, 0.235), (0.34, -0.052, 0.74), 0.018, "NANI_UNAIR_Bike_Kuning", 6)
    gl.silinder((0.50, 0.052, 0.235), (0.34, 0.052, 0.74), 0.018, "NANI_UNAIR_Bike_Kuning", 6)
    # Seat post, saddle & rear passenger cushion
    gl.silinder((-0.24, 0.0, 0.30), (-0.28, 0.0, 0.68), 0.020, "NANI_Chrome", 8)
    gl.kotak((-0.28, 0.0, 0.71), (0.24, 0.19, 0.07), "NANI_Bollard_Hitam", r=0.02, seg=2)
    gl.kotak((-0.54, 0.0, 0.56), (0.30, 0.18, 0.06), "NANI_Bollard_Hitam", r=0.015, seg=2)
    # Steering stem, curved chrome handlebars & grips
    gl.silinder((0.36, 0.0, 0.72), (0.30, 0.0, 1.00), 0.022, "NANI_Chrome", 8)
    gl.pipa([(0.24, -0.26, 1.01), (0.30, -0.14, 1.01), (0.30, 0.14, 1.01), (0.24, 0.26, 1.01)], 0.014, "NANI_Chrome", 6, ujung=True)
    gl.silinder((0.24, -0.26, 1.01), (0.21, -0.32, 1.01), 0.019, "NANI_Bollard_Hitam", 8)
    gl.silinder((0.24, 0.26, 1.01), (0.21, 0.32, 1.01), 0.019, "NANI_Bollard_Hitam", 8)
    # Black front wire basket & round headlamp
    gl_ns.kotak((0.50, 0.0, 0.73), (0.24, 0.28, 0.016), "NANI_Bollard_Hitam")
    for bz in (0.74, 0.84, 0.94):
        gl_ns.pipa([(0.38, -0.14, bz), (0.62, -0.14, bz), (0.62, 0.14, bz), (0.38, 0.14, bz)], 0.008, "NANI_Bollard_Hitam", 5, tutup=True)
    for bx in (0.38, 0.50, 0.62):
        for by in (-0.14, 0.14):
            gl_ns.silinder((bx, by, 0.73), (bx, by, 0.94), 0.007, "NANI_Bollard_Hitam", 5)
    gl.silinder((0.40, 0.0, 0.64), (0.48, 0.0, 0.64), 0.056, "NANI_Bollard_Hitam", 12)
    gl.silinder((0.475, 0.0, 0.64), (0.495, 0.0, 0.64), 0.048, "NANI_LED_Warm", 12)
    # Chrome kickstand resting solidly on ground
    gl_ns.silinder((-0.08, -0.10, 0.22), (-0.14, -0.22, 0.0), 0.010, "NANI_Chrome", 6)

    M = putar(0, 0, rot_deg)
    g.gabung(gl, M, (cx, cy, z0))
    g_ns.gabung(gl_ns, M, (cx, cy, z0))


def drain_grate(g: Geo, g_ns: Geo, cx, cy, z0, sx, sy, along_x=True):
    """Recessed cast-iron stormwater drainage grate with slotted bars over dark trough."""
    g.kotak((cx, cy, z0 - 0.012), (sx + 0.08, sy + 0.08, 0.026), "NANI_Besi_Cor")
    g.kotak((cx, cy, z0 - 0.002), (sx - 0.04, sy - 0.04, 0.014), "NANI_Interior_Gelap")
    if along_x:
        n_b = max(4, int(sx / 0.12))
        for bx in np.linspace(cx - sx * 0.46, cx + sx * 0.46, n_b):
            g_ns.kotak((float(bx), cy, z0 + 0.004), (0.032, sy - 0.02, 0.012), "NANI_Besi_Cor")
    else:
        n_b = max(4, int(sy / 0.12))
        for by in np.linspace(cy - sy * 0.46, cy + sy * 0.46, n_b):
            g_ns.kotak((cx, float(by), z0 + 0.004), (sx - 0.02, 0.032, 0.012), "NANI_Besi_Cor")


def buat_kain_bendera_3d(nama, induk, origin, w_f, h_f, stripes_uv, phase=0.0, droop=0.72, coll=None):
    """Animated 18x12 smooth-shaded 3D cloth flag with kanvas_n.jpg + looping 60-frame glTF Shape Keys."""
    nu, nv = 18, 12

    def cloth_pos(u, v, t_phase):
        x = 0.04 + u * w_f * (1.0 - 0.30 * droop * (1.0 - 0.35 * v))
        amp = (u ** 1.25) * 0.16
        wave1 = math.sin(u * 5.8 - t_phase + v * 2.1)
        wave2 = 0.45 * math.sin(u * 10.5 - t_phase * 2.0 - v * 3.2)
        y = amp * (wave1 + wave2)
        sag = droop * h_f * 0.50 * (u ** 1.15)
        z = -(1.0 - v) * h_f - sag + 0.04 * (u ** 1.2) * math.cos(u * 6.5 - t_phase + v * 2.5)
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
                    nm.inputs["Strength"].default_value = 0.38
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
    (coll or bpy.context.scene.collection).objects.link(ob)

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


def instance_glb_prop(glb_path: Path, induk, coll, placements):
    """Import a high-detail GLB prop once (with Tajuk DECIMATE 0.30 + loose-vert cleanup for pohon_peneduh)
    and instance at all (x, y, z, rot_deg, scale) placements cleanly inside `induk` & `coll`."""
    if not glb_path.exists():
        print(f"[WARN] Missing prop GLB: {glb_path}")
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

    target_coll = coll or bpy.context.scene.collection
    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for m_i, (me, rel_m) in enumerate(templates):
            ob = bpy.data.objects.new(f"{glb_path.stem}_{idx:02d}_{m_i}", me)
            ob.parent = induk
            ob.matrix_world = root_m @ rel_m
            target_coll.objects.link(ob)


# ------------------------------------------------------------------ Facade Module Builders
def _punched_l10_window(m: Muka, uc: float, vc: float, w=1.22, h=1.45, n_face=0.0):
    """Deep recessed dark attic window inset inside a real m.dinding() opening."""
    hw, hh = w * 0.5, h * 0.5
    m.balok(uc - hw, uc + hw, vc - hh, vc + hh, n_face - 0.44, n_face - 0.36, "NANI_Interior_Gelap")
    m.balok(uc - hw + 0.04, uc + hw - 0.04, vc - hh + 0.04, vc + hh - 0.04, n_face - 0.32, n_face - 0.27, "NANI_Kaca_L10")
    t_f = 0.065
    m.balok(uc - hw, uc - hw + t_f, vc - hh, vc + hh, n_face - 0.32, n_face + 0.015, "NANI_Kusen_Gelap")
    m.balok(uc + hw - t_f, uc + hw, vc - hh, vc + hh, n_face - 0.32, n_face + 0.015, "NANI_Kusen_Gelap")
    m.balok(uc - hw, uc + hw, vc - hh, vc - hh + t_f, n_face - 0.32, n_face + 0.015, "NANI_Kusen_Gelap")
    m.balok(uc - hw, uc + hw, vc + hh - t_f, vc + hh, n_face - 0.32, n_face + 0.015, "NANI_Kusen_Gelap")
    # Crisp inner cross muntin (matching f_011!)
    m.balok(uc - 0.030, uc + 0.030, vc - hh + t_f, vc + hh - t_f, n_face - 0.27, n_face - 0.18, "NANI_Kusen_Gelap")
    m.balok(uc - hw + t_f, uc + hw - t_f, vc + hh * 0.22 - 0.030, vc + hh * 0.22 + 0.030, n_face - 0.27, n_face - 0.18, "NANI_Kusen_Gelap")
    # Pale stone sill drip
    m.balok(uc - hw - 0.05, uc + hw + 0.05, vc - hh - 0.06, vc - hh, n_face - 0.32, n_face + 0.045, "NANI_Beton_Coping")


def _l10_wall_with_windows(m: Muka, u0: float, u1: float, win_us, mat: str, vc=VC10, w=1.22, h=1.45, n_face=0.0):
    """Build L10 attic wall with TRUE punched openings so deep dark windows render cleanly."""
    lub = [(uw - w * 0.5, uw + w * 0.5, vc - h * 0.5, vc + h * 0.5) for uw in win_us]
    m.dinding(lub, Z_BEAM1, Z_L10_1, mat, d=0.42, u0=u0, u1=u1, n=n_face, selalu=True)
    # Also back slab behind u0..u1 to fill interior behind non-window zones
    m.balok(u0, u1, Z_BEAM1, Z_L10_1, n_face - 0.52, n_face - 0.44, "NANI_Interior_Gelap")
    for uw in win_us:
        _punched_l10_window(m, uw, vc, w=w, h=h, n_face=n_face)


def _corner_pier_strip(m: Muka, u0: float, u1: float, bright_white=False):
    """Build corner pier from Z_DECK to Z_L10_1.
    NW & SW: bright fraternal twin — lower L1 dark charcoal (2.8m) + subtle light/medium cool-gray rhythm L2-L9!
    NE & SE: wide clean bright off-white / pale silver-gray ACP (verified in u07!)."""
    if bright_white:
        m.balok(u0, u1, Z_DECK, Z_L10_1, -0.45, 0.00, "NANI_ACP_Putih")
        return

    # NW / SW fraternal twin corner pier
    # L1 lower 2.8m dark charcoal (Z = 1.35..4.15), upper L1 bright silver-gray (4.15..7.80)
    m.balok(u0, u1, Z_DECK, 4.15, -0.45, 0.00, "NANI_ACP_Abu_Gelap")
    m.balok(u0, u1, 4.15, Z_L2, -0.45, 0.00, "NANI_ACP_Silver_Terang")
    # L2-L9: 2 rows bright silver-gray spandrel + 1 row soft medium-gray at window height (NOT dark zebra!)
    for k in range(N_TYP):
        zf = Z_L2 + k * H_TYP
        m.balok(u0, u1, zf, zf + H_SPANDREL, -0.45, 0.00, "NANI_ACP_Silver_Terang")
        m.balok(u0, u1, zf + H_SPANDREL, zf + H_TYP, -0.45, -0.01, "NANI_ACP_Abu_Sedang")
    # L10: solid bright silver-gray (including beam band flush height for crisp corner)
    m.balok(u0, u1, Z_BEAM0, Z_L10_1, -0.45, 0.00, "NANI_ACP_Silver_Terang")


def _central_spine(m: Muka, m_int: Muka, g_ns: Geo, uc: float, stop_at_beam=False, z_bot=Z_L1, seed=707):
    """Central 7.0 m spine: 2 continuous dark charcoal flanking piers (1.10 m each -> top of L10)
    + EXACTLY 3 bold projecting royal-blue vertical fins + 4 narrow emerald-teal glass slots
    WITH visible interior floor-slab bridges, stainless stair/corridor handrails & warm elevator-lobby lights!"""
    rng = np.random.default_rng(seed)
    z_pier_top = Z_BEAM0 if stop_at_beam else Z_L10_1
    m.balok(uc - 3.50, uc - 2.40, Z_DECK, z_pier_top, -0.75, 0.06, "NANI_ACP_Abu_Gelap")
    m.balok(uc + 2.40, uc + 3.50, Z_DECK, z_pier_top, -0.75, 0.06, "NANI_ACP_Abu_Gelap")

    # Deep recessed core lobby shaft backing behind emerald-teal glass (leaves 1.3 m cavity depth!)
    z_glass_top = Z_BEAM0
    m_int.balok(uc - 2.42, uc + 2.42, z_bot, z_glass_top, -1.78, -1.62, "NANI_Dinding_Kantor")

    # Interior floor-slab bridges, stainless corridor/stair handrails, stair flights & warm elevator-lobby lights!
    for k in range(N_TYP + 1):
        zm = Z_L2 + k * H_TYP
        if zm < z_bot - 0.1 or zm > z_glass_top:
            continue
        # Solid interior floor-slab bridge
        m_int.balok(uc - 2.40, uc + 2.40, zm - 0.16, zm + 0.10, -1.62, -0.35, "NANI_ACP_Abu_Sedang")
        if zm < z_glass_top - 0.4:
            # Stainless double-rail corridor guardrail behind emerald-teal glass
            g_ns.silinder(m.titik(uc - 2.34, zm + 0.96, -0.62), m.titik(uc + 2.34, zm + 0.96, -0.62), 0.024, "NANI_Chrome", 8)
            g_ns.silinder(m.titik(uc - 2.34, zm + 0.56, -0.62), m.titik(uc + 2.34, zm + 0.56, -0.62), 0.015, "NANI_Chrome", 6)
            for pu in np.linspace(uc - 2.20, uc + 2.20, 5):
                g_ns.silinder(m.titik(float(pu), zm + 0.10, -0.62), m.titik(float(pu), zm + 0.96, -0.62), 0.018, "NANI_Chrome", 6)
            # Subtle angled stairwell stringer silhouette on alternating floors
            if k % 2 == 0:
                g_ns.batang(m.titik(uc - 1.90, zm + 0.10, -1.05), m.titik(uc + 0.60, zm + H_TYP * 0.50, -1.05), 0.28, 0.16, "NANI_ACP_Abu_Gelap")
            else:
                g_ns.batang(m.titik(uc + 1.90, zm + 0.10, -1.05), m.titik(uc - 0.60, zm + H_TYP * 0.50, -1.05), 0.28, 0.16, "NANI_ACP_Abu_Gelap")
            # Warm recessed elevator-lobby ceiling lights (~65% lit!)
            if rng.random() < 0.65:
                g_ns.batang(m.titik(uc - 1.75, zm + H_TYP - 0.22, -0.96), m.titik(uc + 1.75, zm + H_TYP - 0.22, -0.96), 0.16, 0.04, "NANI_LED_Office")
                g_ns.batang(m.titik(uc - 1.25, zm + H_TYP - 0.24, -1.42), m.titik(uc + 1.25, zm + H_TYP - 0.24, -1.42), 0.35, 0.08, "NANI_Dinding_Lit")

    # Emerald-teal reflective curtain wall glass plane (4 narrow slots divided by 3 royal-blue fins)
    fin_w = 0.42
    slot_w = (4.80 - 3.0 * fin_w) / 4.0  # 0.885 m each!
    for si in range(4):
        sx0 = uc - 2.40 + si * (slot_w + fin_w)
        sx1 = sx0 + slot_w
        m.balok(sx0, sx1, z_bot, z_glass_top, -0.34, -0.28, "NANI_Kaca_Spine_Hijau")
        for k in range(N_TYP + 1):
            zm = Z_L2 + k * H_TYP
            if zm <= z_glass_top:
                m.balok(sx0, sx1, zm - 0.09, zm + 0.09, -0.30, -0.21, "NANI_Kusen_Gelap")
        if z_bot <= Z_L1 + 0.1:
            m.balok(sx0, sx1, Z_L1 + 2.85, Z_L1 + 2.97, -0.30, -0.21, "NANI_Kusen_Gelap")
            m.balok(sx0, sx1, Z_L1 + 4.45, Z_L1 + 4.55, -0.30, -0.21, "NANI_Kusen_Gelap")

    # EXACTLY 3 bold projecting royal-blue vertical fins (+0.52 m proud of glass)
    for fi in range(3):
        fx0 = uc - 2.40 + slot_w + fi * (slot_w + fin_w)
        fx1 = fx0 + fin_w
        m.balok(fx0, fx1, z_bot, z_glass_top, -0.45, 0.20, "NANI_ACP_Biru_UNAIR")


def _awning_sash_outward(m: Muka, g_ns: Geo, ux0: float, ux1: float, zt: float, zw1: float, n_glass: float, deg=18.0):
    """Build a crisp upper awning window sash tilted outward by `deg` around its top horizontal hinge (zw1)."""
    h_sash = zw1 - zt
    rad = math.radians(deg)
    # Hinge line at v = zw1, n = n_glass + 0.02; bottom swings outward along +n
    n_top = n_glass + 0.025
    v_bot = zw1 - h_sash * math.cos(rad)
    n_bot = n_top + h_sash * math.sin(rad)
    p_tl = m.titik(ux0, zw1, n_top)
    p_tr = m.titik(ux1, zw1, n_top)
    p_bl = m.titik(ux0, v_bot, n_bot)
    p_br = m.titik(ux1, v_bot, n_bot)
    # Frame perimeter bars
    g_ns.batang(p_tl, p_tr, 0.045, 0.045, "NANI_Kusen_Gelap")
    g_ns.batang(p_bl, p_br, 0.045, 0.045, "NANI_Kusen_Gelap")
    g_ns.batang(p_tl, p_bl, 0.045, 0.045, "NANI_Kusen_Gelap")
    g_ns.batang(p_tr, p_br, 0.045, 0.045, "NANI_Kusen_Gelap")
    # Glass pane quad inside tilted frame
    g_ns.bidang(p_bl, p_br, p_tr, p_tl, "NANI_Kaca_Ribbon")
    # Thin chrome friction stay arms connecting top frame sides to tilted sash
    g_ns.silinder(m.titik(ux0 + 0.02, zt + 0.14, n_glass + 0.01), m.titik(ux0 + 0.02, v_bot + 0.10, n_bot - 0.01), 0.008, "NANI_Chrome", 5)
    g_ns.silinder(m.titik(ux1 - 0.02, zt + 0.14, n_glass + 0.01), m.titik(ux1 - 0.02, v_bot + 0.10, n_bot - 0.01), 0.008, "NANI_Chrome", 5)


def _wing_ribbon_bays(m: Muka, m_int: Muka, g_ns: Geo, u0: float, u1: float, n_bays: int, panes_per_bay: int,
                      seed=1, awning_targets=(), petak=None, pilar="NANI_ACP_Abu_Gelap"):
    """Symmetric wing: L1 = tall glazed curtain panels w/ off-white mullions & pleated cream curtains;
    L2-L9 = proud silver-gray horizontal spandrels (+0.70 m) + REAL 1.5m-deep recessed classroom/pharmacy-lab rooms,
    warm LED lab troffers (~45% lit), multi-height vertical blinds, extruded aluminum drip sills & 18-deg awning sashes!"""
    rng = np.random.default_rng(seed)
    pier_w = 0.96
    total_w = u1 - u0
    bay_w = (total_w - (n_bays - 1) * pier_w) / n_bays
    # petak: daftar (awal, akhir) bila lebar petak tidak sama; di antaranya selalu pilar
    petak = petak or [(u0 + i * (bay_w + pier_w), u0 + i * (bay_w + pier_w) + bay_w) for i in range(n_bays)]
    ROOM_BACK = -SPANDREL_OVERHANG - 1.54  # -2.24 m (1.5 m deep behind glass!)

    # Base dark stone/gray skirting under L1 glass (Z_DECK..Z_L1)
    m.balok(u0, u1, Z_DECK, Z_L1, -0.45, -0.02, "NANI_Andesit")
    # Dark interior backing behind L1 wings only (L2-L9 uses real 1.5m recessed room cavities!)
    m_int.balok(u0, u1, Z_L1, Z_L2, -1.08, -0.96, "NANI_Interior_Gelap")

    # L1: Tall glazed panels with off-white mullions & cream pleated curtains
    for bi in range(n_bays):
        bx0, bx1 = petak[bi]
        bay_w = bx1 - bx0
        if bi < n_bays - 1:
            m.balok(bx1, petak[bi + 1][0], Z_DECK, Z_L2, -0.78, -0.02, pilar)
            if pilar != "NANI_ACP_Abu_Gelap":
                m.balok(bx1, petak[bi + 1][0], Z_L2, Z_BEAM0, -SPANDREL_OVERHANG - 0.05, 0.03, pilar)
        m.balok(bx0, bx1, Z_L1, Z_L2, -0.72, -0.66, "NANI_Kaca_Lobby")
        m_int.balok(bx0 + 0.05, bx1 - 0.05, Z_L1 + 0.06, Z_L2 - 0.06, -0.84, -0.80, "NANI_Tirai_Krem_B")
        n_pleats = 10
        pw_c = (bx1 - bx0 - 0.14) / n_pleats
        for pl_i in range(n_pleats):
            px0 = bx0 + 0.07 + pl_i * pw_c
            if pl_i % 2 == 0:
                m_int.balok(px0, px0 + pw_c * 0.72, Z_L1 + 0.08, Z_L2 - 0.08, -0.80, -0.75, "NANI_Tirai_Krem")
        for pi in range(3):
            mx = bx0 + pi * bay_w * 0.5
            hw_m = 0.14 if pi == 1 else 0.07
            m.balok(mx - hw_m, mx + hw_m, Z_L1, Z_L2, -0.70, -0.58, "NANI_Kusen_Putih")
        m.balok(bx0, bx1, Z_L1, Z_L1 + 0.10, -0.70, -0.58, "NANI_Kusen_Putih")
        m.balok(bx0, bx1, Z_L2 - 0.16, Z_L2, -0.70, -0.58, "NANI_Kusen_Putih")
        m.balok(bx0, bx1, Z_L1 + 4.35, Z_L1 + 4.46, -0.70, -0.60, "NANI_Kusen_Putih")

    # L2-L9: Continuous bright silver-gray horizontal spandrels + real 1.5 m recessed lit lab rooms!
    awning_set = set(awning_targets)
    for k in range(N_TYP):
        zf = Z_L2 + k * H_TYP
        zw0 = zf + H_SPANDREL
        zw1 = zf + H_TYP
        # Continuous proud ACP spandrel slab with soffit depth 0.70 m!
        m.balok(u0, u1, zf, zw0, -SPANDREL_OVERHANG, 0.00, "NANI_ACP_Silver_Terang")
        m.balok(u0, u1, zf - 0.03, zf + 0.02, -0.06, -0.01, "NANI_ACP_Abu_Sedang")

        for bi in range(n_bays):
            bx0, bx1 = petak[bi]
            bay_w = bx1 - bx0
            if bi < n_bays - 1 and pilar == "NANI_ACP_Abu_Gelap":
                m.balok(bx1, petak[bi + 1][0], zw0, zw1, -SPANDREL_OVERHANG - 0.05, -0.05, "NANI_ACP_Abu_Gelap")

            is_lit = bool(rng.random() < 0.45)
            # 1.5 m-deep room cavity shell: back wall, inner partition columns, floor sill ledge, white acoustic ceiling
            m_int.balok(bx0, bx1, zw0 - 0.06, zw1 + 0.04, ROOM_BACK - 0.08, ROOM_BACK, "NANI_Dinding_Lit" if is_lit else "NANI_Dinding_Kantor")
            m_int.balok(bx0, bx0 + 0.16, zw0, zw1, ROOM_BACK, -SPANDREL_OVERHANG - 0.08, "NANI_Plafon_Kantor" if is_lit else "NANI_Dinding_Kantor")
            m_int.balok(bx1 - 0.16, bx1, zw0, zw1, ROOM_BACK, -SPANDREL_OVERHANG - 0.08, "NANI_Plafon_Kantor" if is_lit else "NANI_Dinding_Kantor")
            m_int.balok(bx0, bx1, zw0 - 0.06, zw0 + 0.02, ROOM_BACK, -SPANDREL_OVERHANG - 0.02, "NANI_Dinding_Kantor")
            m_int.balok(bx0, bx1, zw1 - 0.05, zw1 + 0.03, ROOM_BACK, -SPANDREL_OVERHANG - 0.02, "NANI_Plafon_Kantor")
            # Interior acoustic ceiling grid strip + recessed warm LED troffers (for ~45% lit rooms!)
            if is_lit:
                g_ns.batang(m.titik(bx0 + 0.30, zw1 - 0.065, -SPANDREL_OVERHANG - 0.46),
                            m.titik(bx1 - 0.30, zw1 - 0.065, -SPANDREL_OVERHANG - 0.46), 0.18, 0.03, "NANI_LED_Office")
                g_ns.batang(m.titik(bx0 + 0.30, zw1 - 0.065, -SPANDREL_OVERHANG - 1.06),
                            m.titik(bx1 - 0.30, zw1 - 0.065, -SPANDREL_OVERHANG - 1.06), 0.18, 0.03, "NANI_LED_Office")
                # Subtle bright ceiling bounce panel visible cleanly from street looking up
                g_ns.bidang(m.titik(bx0 + 0.18, zw1 - 0.055, ROOM_BACK + 0.08),
                            m.titik(bx1 - 0.18, zw1 - 0.055, ROOM_BACK + 0.08),
                            m.titik(bx1 - 0.18, zw1 - 0.055, -SPANDREL_OVERHANG - 0.10),
                            m.titik(bx0 + 0.18, zw1 - 0.055, -SPANDREL_OVERHANG - 0.10), "NANI_Dinding_Lit")

            # Multi-height cream vertical blind clusters behind glass (rich organic rhythm!)
            pw = bay_w / panes_per_bay
            for pi in range(panes_per_bay):
                if rng.random() < 0.62:
                    px0 = bx0 + pi * pw + 0.06
                    px1 = bx0 + (pi + 1) * pw - 0.06
                    drop_frac = rng.uniform(0.32, 0.96)
                    zv_bot = zw1 - H_WIN * drop_frac
                    n_slats = max(3, int((px1 - px0) / 0.18))
                    sw = (px1 - px0) / n_slats
                    bmat = "NANI_Tirai_Krem" if (k + bi + pi) % 2 == 0 else "NANI_Tirai_Krem_B"
                    for si in range(n_slats):
                        sx = px0 + (si + 0.5) * sw
                        s_drop = zv_bot + rng.uniform(-0.08, 0.12)
                        s_drop = max(zw0 + 0.06, min(zw1 - 0.25, s_drop))
                        g_ns.batang(m.titik(sx, s_drop, -SPANDREL_OVERHANG - 0.18),
                                    m.titik(sx, zw1 - 0.06, -SPANDREL_OVERHANG - 0.18),
                                    sw * 0.72, 0.025, bmat)

            # Recessed semi-transparent ribbon glass plane (alpha=0.46 BLENDED)
            m.balok(bx0, bx1, zw0, zw1, -SPANDREL_OVERHANG - 0.04, -SPANDREL_OVERHANG + 0.01, "NANI_Kaca_Ribbon")

            # Extruded brushed aluminum drip sill along window base
            m.balok(bx0 - 0.02, bx1 + 0.02, zw0 - 0.035, zw0 + 0.022, -SPANDREL_OVERHANG - 0.02, -SPANDREL_OVERHANG + 0.11, "NANI_Logam_Silver")

            # Dark aluminum vertical mullions + 75% height horizontal transom + top/bot frames
            for pi in range(panes_per_bay + 1):
                mx = bx0 + pi * pw
                m.balok(mx - 0.032, mx + 0.032, zw0, zw1,
                        -SPANDREL_OVERHANG, -SPANDREL_OVERHANG + 0.065, "NANI_Kusen_Gelap")
            zt = zw0 + H_WIN * 0.75
            m.balok(bx0, bx1, zt - 0.030, zt + 0.030, -SPANDREL_OVERHANG, -SPANDREL_OVERHANG + 0.065, "NANI_Kusen_Gelap")
            m.balok(bx0, bx1, zw0, zw0 + 0.06, -SPANDREL_OVERHANG, -SPANDREL_OVERHANG + 0.06, "NANI_Kusen_Gelap")
            m.balok(bx0, bx1, zw1 - 0.06, zw1, -SPANDREL_OVERHANG, -SPANDREL_OVERHANG + 0.06, "NANI_Kusen_Gelap")

            # Tilted-open upper awning window sashes (18° outward, zero clipping into 0.70m spandrel overhang!)
            for (fk, fbi, fpi) in awning_set:
                if fk == k and fbi == bi and 0 <= fpi < panes_per_bay:
                    ax0 = bx0 + fpi * pw + 0.04
                    ax1 = bx0 + (fpi + 1) * pw - 0.04
                    _awning_sash_outward(m, g_ns, ax0, ax1, zt + 0.03, zw1 - 0.06, -SPANDREL_OVERHANG + 0.01, deg=18.0)


def build_west_front(g03: Geo, g06: Geo, g07: Geo, g09: Geo, emblem_specs: list):
    """Build West Front Facade (Y = -26.427, facing -Y Maliboronair Boulevard)."""
    m = Muka(g03, DETAIL, (-HW, -HD), (HW, -HD), 0.0)
    m_int = Muka(g07, DETAIL, (-HW, -HD), (HW, -HD), 0.0)
    m_sign = Muka(g06, DETAIL, (-HW, -HD), (HW, -HD), 0.0)
    uc = HW  # 22.4825

    _corner_pier_strip(m, 0.0, 3.80, bright_white=False)
    _corner_pier_strip(m, W_MAIN - 3.80, W_MAIN, bright_white=False)

    # Outer royal-blue portal frame columns & interrupted horizontal beam
    m.balok(3.80, 5.00, Z_DECK, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
    m.balok(W_MAIN - 5.00, W_MAIN - 3.80, Z_DECK, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
    m.balok(3.80, uc - 3.50, Z_BEAM0, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
    m.balok(uc + 3.50, W_MAIN - 3.80, Z_BEAM0, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")

    # Wings with 4 awning sashes total on West facade (L3, L5, L6, L8)
    _wing_ribbon_bays(m, m_int, g09, 5.00, uc - 3.50, n_bays=2, panes_per_bay=4, seed=101,
                      awning_targets=((1, 0, 1), (4, 1, 2)))
    _wing_ribbon_bays(m, m_int, g09, uc + 3.50, W_MAIN - 5.00, n_bays=2, panes_per_bay=4, seed=202,
                      awning_targets=((3, 0, 2), (6, 1, 1)))

    # Central spine (L2..L9 emerald-teal glass + 3 royal-blue vertical fins + interior depth!)
    _central_spine(m, m_int, g09, uc, stop_at_beam=False, z_bot=Z_L2, seed=707)

    # L1 Lobby Entrance Vestibule with hex marble floor, chrome H-handles, twin UNAIR decals & backlit reception!
    m_int.balok(uc - 2.45, uc - 1.35, Z_L1, Z_L2, -2.55, -2.25, "NANI_Marmer_Lobby")
    m_int.balok(uc + 1.35, uc + 2.45, Z_L1, Z_L2, -2.55, -2.25, "NANI_Marmer_Lobby")
    m_int.balok(uc - 1.35, uc + 1.35, Z_L1 + 2.65, Z_L2, -2.55, -2.25, "NANI_Marmer_Lobby")
    # Lobby side return walls & ceiling + warm recessed downlights
    m_int.balok(uc - 2.50, uc - 2.35, Z_L1, Z_L2, -5.35, -0.35, "NANI_Marmer_Lobby")
    m_int.balok(uc + 2.35, uc + 2.50, Z_L1, Z_L2, -5.35, -0.35, "NANI_Marmer_Lobby")
    m_int.balok(uc - 2.50, uc + 2.50, Z_L2 - 0.18, Z_L2, -5.35, -0.30, "NANI_Putih_Plaster")
    m_int.balok(uc - 1.80, uc + 1.80, Z_L2 - 0.22, Z_L2 - 0.18, -1.60, -1.35, "NANI_LED_Warm")
    # Deep matte white interior lobby back wall + subtle warm cove strip (Y = -HD + 5.25)
    m_int.balok(uc - 2.48, uc + 2.48, Z_L1, Z_L2, -5.40, -5.22, "NANI_Plafon_Kantor")
    g09.batang(m.titik(uc - 1.95, Z_L1 + 2.40, -5.18), m.titik(uc + 1.95, Z_L1 + 2.40, -5.18), 0.16, 0.04, "NANI_LED_Warm")
    # Patterned hex marble lobby floor extending from vestibule mouth through reception room!
    g07.lempeng(persegi(-2.45, -HD + 0.02, 2.45, -HD + 5.30), Z_L1 - 0.08, Z_L1 + 0.008, "NANI_Marmer_Lobby_Hex")
    # 4 recessed warm vestibule ceiling downlights inside doors
    for dlx in (-1.15, 1.15):
        for dly in (-HD + 3.20, -HD + 4.40):
            g09.silinder((dlx, dly, Z_L2 - 0.20), (dlx, dly, Z_L2 - 0.17), 0.14, "NANI_LED_Warm", 12)
    # Backlit walnut & white marble reception counter visible clearly through double glass doors!
    g07.balok((-1.45, -HD + 4.10, Z_L1), (1.45, -HD + 4.72, Z_L1 + 1.04), "NANI_Resepsionis_Kayu")
    g07.balok((-1.52, -HD + 4.02, Z_L1 + 1.04), (1.52, -HD + 4.76, Z_L1 + 1.12), "NANI_ACP_Putih")
    g09.balok((-1.40, -HD + 4.06, Z_L1 + 0.02), (1.40, -HD + 4.11, Z_L1 + 0.10), "NANI_LED_Warm")
    g09.balok((-1.40, -HD + 4.04, Z_L1 + 0.96), (1.40, -HD + 4.10, Z_L1 + 1.02), "NANI_LED_Warm")
    g09.kotak((0.0, -HD + 4.38, Z_L1 + 1.32), (0.54, 0.04, 0.32), "NANI_Bollard_Hitam")
    # Automatic glass double doors (ultra-clear alpha=0.26!) + brushed chrome tubular H-handles!
    m_int.balok(uc - 1.30, uc + 1.30, Z_L1, Z_L1 + 2.62, -2.50, -2.46, "NANI_Kaca_Lobby")
    m_int.balok(uc - 1.35, uc + 1.35, Z_L1 + 2.58, Z_L1 + 2.68, -2.48, -2.36, "NANI_Chrome")
    m_int.balok(uc - 0.04, uc + 0.04, Z_L1, Z_L1 + 2.62, -2.48, -2.36, "NANI_Chrome")
    m_int.balok(uc - 1.35, uc - 1.25, Z_L1, Z_L1 + 2.65, -2.48, -2.36, "NANI_Chrome")
    m_int.balok(uc + 1.25, uc + 1.35, Z_L1, Z_L1 + 2.65, -2.48, -2.36, "NANI_Chrome")
    for hx in (-0.16, 0.16):
        g09.silinder((hx, -HD + 2.38, Z_L1 + 0.78), (hx, -HD + 2.38, Z_L1 + 1.56), 0.022, "NANI_Chrome", 10)
        for hz in (Z_L1 + 0.90, Z_L1 + 1.44):
            g09.silinder((hx, -HD + 2.38, hz), (hx, -HD + 2.47, hz), 0.015, "NANI_Chrome", 8)
    # Twin circular UNAIR decals on glass double lobby doors (nested under 06_Kanopi_Signage_Emblem_UNAIR!)
    emblem_specs.append(("Emblem_Door_L", (-0.64, -HD + 2.45, Z_L1 + 1.48), 0.16, TEX_DIR / "emblem_unair_circle.png", dict(rim_width=0.0)))
    emblem_specs.append(("Emblem_Door_R", (0.64, -HD + 2.45, Z_L1 + 1.48), 0.16, TEX_DIR / "emblem_unair_circle.png", dict(rim_width=0.0)))

    # Silver "FAKULTAS FARMASI" text inside lobby above door (crisp & unclipped!)
    m_sign.tulis("FAKULTAS FARMASI", uc, Z_L1 + 3.02, 0.36, "NANI_Sign_Silver", tebal=0.055, n=-2.24, lebar_maks=3.50, tebal_huruf=0.008)
    for sx in (-1.20, 0.0, 1.20):
        m.balok(uc + sx - 0.05, uc + sx + 0.05, Z_L1 + 3.80, Z_L2, -0.45, -0.35, "NANI_Kusen_Gelap")
    m.balok(uc - 2.40, uc + 2.40, Z_L1 + 3.78, Z_L1 + 3.90, -0.45, -0.32, "NANI_Kusen_Gelap")
    m.balok(uc - 2.40, uc + 2.40, Z_L1 + 3.90, Z_L2, -0.42, -0.37, "NANI_Kaca_Spine_Hijau")

    # Circular UNAIR logo inside lobby portal above "FAKULTAS FARMASI"
    emblem_specs.append(("Emblem_Lobby_UNAIR", (0.0, -HD + 2.22, Z_L1 + 3.62), 0.36, TEX_DIR / "emblem_unair_circle.png", dict(rim_width=0.025, rim_depth=0.02)))

    # L10 Attic Band (Z = 37.90..41.80) with TRUE recessed punched square windows!
    _l10_wall_with_windows(m, 3.80, uc - 3.50, [uc - 6.20], "NANI_ACP_Silver_Terang", vc=VC10, w=1.22, h=1.45, n_face=0.00)
    _l10_wall_with_windows(m, uc + 3.50, W_MAIN - 3.80, [uc + 6.20, uc + 10.65, uc + 15.10], "NANI_ACP_Silver_Terang", vc=VC10, w=1.22, h=1.45, n_face=0.00)
    m.balok(uc - 3.50, uc + 3.50, Z_BEAM1, Z_L10_1, -0.55, 0.06, "NANI_ACP_Abu_Gelap")
    m_sign.tulis("NANI", uc - 13.0, VC10, 2.02, "NANI_Biru_Solid", tebal=0.28, n=0.01, lebar_maks=7.80, tebal_huruf=0.016)
    emblem_specs.append(("Emblem_L10_UNAIR", (0.0, -HD - 0.065, VC10), 1.08, TEX_DIR / "emblem_unair_circle.png", dict(rim_width=0.04, rim_depth=0.025)))


def build_north_south_sides(g03: Geo, g07: Geo, g09: Geo):
    """Build North (X = -22.4825) & South (X = +22.4825) facades (52.854 m long)."""
    sides = [
        ("North", (-HW, HD), (-HW, -HD), False, 303, ((1, 0, 1), (4, 2, 0)), ((2, 1, 2), (6, 2, 1))),
        ("South", (HW, -HD), (HW, HD), True, 404, ((2, 1, 1), (5, 0, 2)), ((1, 2, 0), (4, 1, 1))),
    ]
    for label, p0, p1, west_at_zero, seed, awn_a, awn_b in sides:
        m = Muka(g03, DETAIL, p0, p1, 0.0)
        m_int = Muka(g07, DETAIL, p0, p1, 0.0)
        uc = HD  # 26.427

        _corner_pier_strip(m, 0.0, 3.80, bright_white=not west_at_zero)
        _corner_pier_strip(m, D_MAIN - 3.80, D_MAIN, bright_white=west_at_zero)

        m.balok(3.80, 5.00, Z_DECK, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
        m.balok(D_MAIN - 5.00, D_MAIN - 3.80, Z_DECK, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
        m.balok(3.80, D_MAIN - 3.80, Z_BEAM0, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")

        # Petak sempit-lebar-sempit dan pilar putih menerus, diukur dari foto drone sisi selatan
        ptk = [(5.00, uc - 17.10), (uc - 15.85, uc - 9.10), (uc - 7.85, uc - 3.50)]
        _wing_ribbon_bays(m, m_int, g09, 5.00, uc - 3.50, n_bays=3, panes_per_bay=3, seed=seed, awning_targets=awn_a,
                          petak=ptk, pilar="NANI_ACP_Putih")
        _wing_ribbon_bays(m, m_int, g09, uc + 3.50, D_MAIN - 5.00, n_bays=3, panes_per_bay=3, seed=seed + 50, awning_targets=awn_b,
                          petak=[(2 * uc - b, 2 * uc - a) for a, b in ptk[::-1]], pilar="NANI_ACP_Putih")

        _central_spine(m, m_int, g09, uc, stop_at_beam=True, z_bot=Z_L1, seed=seed + 111)

        win_ns = [uc + s * v for s, vs in ((-1, (20.3, 15.6, 10.8, 5.9, 2.2)), (1, (2.2, 5.7, 10.4, 15.2, 20.0))) for v in vs]  # sepuluh jendela
        _l10_wall_with_windows(m, 3.80, D_MAIN - 3.80, win_ns, "NANI_ACP_Silver_Terang", vc=VC10, w=1.10, h=1.80, n_face=0.00)


def build_east_rear(g03: Geo, g07: Geo, g09: Geo):
    """Build East Rear Facade (Y = +26.427, 44.965 m wide; ground-floor wing built separately in 05_Sayap_Podium_Timur_Skylight)."""
    m = Muka(g03, DETAIL, (HW, HD), (-HW, HD), 0.0)
    m_int = Muka(g07, DETAIL, (HW, HD), (-HW, HD), 0.0)
    uc = HW  # 22.4825

    _corner_pier_strip(m, 0.0, 5.20, bright_white=True)
    _corner_pier_strip(m, W_MAIN - 5.20, W_MAIN, bright_white=True)

    m.balok(5.20, 6.45, Z_DECK, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
    m.balok(W_MAIN - 6.45, W_MAIN - 5.20, Z_DECK, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
    m.balok(5.20, uc - 5.25, Z_BEAM0, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")
    m.balok(uc + 5.25, W_MAIN - 5.20, Z_BEAM0, Z_BEAM1, -0.70, 0.16, "NANI_ACP_Biru_UNAIR")

    # 2 awning sashes on East rear facade (4 W + 4 N + 4 S + 2 E = 14 awning sashes total!)
    _wing_ribbon_bays(m, m_int, g09, 6.45, uc - 5.25, n_bays=2, panes_per_bay=3, seed=505, awning_targets=((2, 1, 1),))
    _wing_ribbon_bays(m, m_int, g09, uc + 5.25, W_MAIN - 6.45, n_bays=2, panes_per_bay=3, seed=606, awning_targets=((5, 0, 1),))

    # Central recessed vertical service/stairwell shaft (10.50 m wide) w/ 5 prominent dark charcoal fins!
    shaft_u0, shaft_u1 = uc - 5.25, uc + 5.25
    m.balok(shaft_u0, shaft_u1, Z_DECK, Z_L10_1, -1.25, -0.95, "NANI_Interior_Gelap")
    m.balok(shaft_u0, shaft_u1, Z_DECK, Z_L10_1, -0.95, -0.82, "NANI_Louver_Gelap")
    # Dark outer cheek walls flanking shaft up to top of L10
    m.balok(shaft_u0, shaft_u0 + 0.55, Z_DECK, Z_L10_1, -1.00, 0.08, "NANI_ACP_Abu_Gelap")
    m.balok(shaft_u1 - 0.55, shaft_u1, Z_DECK, Z_L10_1, -1.00, 0.08, "NANI_ACP_Abu_Gelap")
    # 5 prominent dark charcoal vertical sun-breaker fins/louver piers (~2.10 m spacing)
    for fi in range(5):
        fu = shaft_u0 + 1.05 + fi * 2.10
        m.balok(fu - 0.24, fu + 0.24, Z_DECK, Z_L10_1, -0.90, 0.14, "NANI_ACP_Abu_Gelap")
    # Horizontal floor slab tie bars across recessed shaft
    for k in range(N_TYP + 2):
        zf = Z_L2 + k * H_TYP
        if zf < Z_L10_1:
            m.balok(shaft_u0 + 0.45, shaft_u1 - 0.45, zf - 0.14, zf + 0.14, -0.85, -0.58, "NANI_Kusen_Gelap")

    # L10 East attic wings (bright pale off-white!) with TRUE punched square windows
    _l10_wall_with_windows(m, 5.20, shaft_u0, [9.0, 13.5], "NANI_ACP_Putih", vc=VC10, w=1.15, h=1.35, n_face=0.00)
    _l10_wall_with_windows(m, shaft_u1, W_MAIN - 5.20, [W_MAIN - 13.5, W_MAIN - 9.0], "NANI_ACP_Putih", vc=VC10, w=1.15, h=1.35, n_face=0.00)


def build_east_podium_wing(g05: Geo, g05_ns: Geo, g09: Geo):
    """Build Full-Length East Rear Podium / Corridor / Skylight Wing (1:1 per sat_z20_nani.jpg!).
    Spans X = -22.20..+22.20 m (~full East facade length), projects +5.75 m East (Y = 26.427..32.177),
    height Z = 0.00..7.12 m (sits cleanly beneath L2 spandrel Z_L2 = 7.80 m):
      - Zone A (North cap, -22.20..-18.10): weathered dark-grey concrete roof deck + North service steps
      - Zone B (North wing, -17.85..-3.80): pale off-white ribbed metal roof + recessed corridor glazing
      - Zone C (Center-South, -3.80..+5.70): 5 bold dark rectangular skylight/ventilation bays + East loading entry
      - Zone D (South wing, +5.70..+17.70): pale off-white ribbed metal roof + recessed corridor glazing
      - Zone E (South cap, +17.95..+22.20): weathered dark-grey concrete roof deck + South sloped ramp & stairs!"""
    Y0 = HD + 0.04       # 26.467 (clean join against tower East wall without Z-fighting)
    Y1 = HD + 5.75       # 32.177 (+5.75 m East projection matching sat_z20_nani.jpg!)
    X_N, X_S = -22.20, 22.20
    X_A1, X_B0 = -18.10, -17.85
    X_C0, X_C1 = -3.80, 5.70
    X_D1, X_E0 = 17.70, 17.95
    Z_ROOF_LO = 6.58
    Z_ROOF_HI = 6.90
    Z_PAR_TOP = 7.14

    # Continuous East concrete service sidewalk apron along wing base (meets East service road curb at Y=33.80)
    g05.lempeng(persegi(X_N - 0.30, Y1 - 0.10, X_S + 2.30, 33.80), -0.04, 0.06, "NANI_Beton_Coping")
    for gx_e in (-11.0, 11.5):
        drain_grate(g05, g05_ns, gx_e, 33.42, 0.064, 1.10, 0.34, along_x=True)

    # Full-length dark andesite plinth base + pale coping sill wrapping East, North & South faces
    g05.balok((X_N, Y0, 0.00), (X_S, Y1, Z_DECK), "NANI_Andesit")
    g05.balok((X_N - 0.04, Y0, Z_DECK), (X_S + 0.04, Y1 + 0.04, Z_DECK + 0.10), "NANI_Beton_Coping")

    # Structural off-white ACP lower wall band (1.45..2.75) & upper fascia parapet band (5.30..7.14)
    # (Skip central East service doorway zone X in [-2.60, +4.40] for lower wall so doorway opens to Z_DECK!)
    g05.balok((X_N, Y0, Z_DECK + 0.10), (X_C0 + 1.20, Y1, 2.75), "NANI_ACP_Putih")
    g05.balok((X_C1 - 1.30, Y0, Z_DECK + 0.10), (X_S, Y1, 2.75), "NANI_ACP_Putih")
    # Solid North & South end enclosure blocks (Zone A & Zone E)
    g05.balok((X_N, Y0, 2.75), (X_A1, Y1, Z_ROOF_LO), "NANI_ACP_Putih")
    g05.balok((X_E0, Y0, 2.75), (X_S, Y1, Z_ROOF_LO), "NANI_ACP_Putih")
    # Upper continuous East fascia & North/South return fascia bands (5.30..7.14)
    g05.balok((X_N, Y1 - 0.42, 5.25), (X_S, Y1, Z_PAR_TOP), "NANI_ACP_Silver_Terang")
    g05.balok((X_N, Y0, 5.25), (X_N + 0.42, Y1, Z_PAR_TOP), "NANI_ACP_Silver_Terang")
    g05.balok((X_S - 0.42, Y0, 5.25), (X_S, Y1, Z_PAR_TOP), "NANI_ACP_Silver_Terang")
    # Crisp pale concrete coping cap wrapping the East wing parapet perimeter
    g05.balok((X_N - 0.04, Y1 - 0.46, Z_PAR_TOP), (X_S + 0.04, Y1 + 0.05, Z_PAR_TOP + 0.08), "NANI_Beton_Coping")
    g05.balok((X_N - 0.04, Y0, Z_PAR_TOP), (X_N + 0.46, Y1 + 0.05, Z_PAR_TOP + 0.08), "NANI_Beton_Coping")
    g05.balok((X_S - 0.46, Y0, Z_PAR_TOP), (X_S + 0.04, Y1 + 0.05, Z_PAR_TOP + 0.08), "NANI_Beton_Coping")
    # Subtle dark drip trim stripe along fascia mid-height
    g05.balok((X_N - 0.02, Y1 - 0.02, 5.22), (X_S + 0.02, Y1 + 0.04, 5.32), "NANI_Kusen_Gelap")

    # ---- Zone A & Zone E: Weathered Dark-Grey Concrete End Roof Decks (matches sat_z20_nani.jpg!)
    for zx0, zx1 in ((X_N + 0.38, X_A1), (X_E0, X_S - 0.38)):
        g05.balok((zx0, Y0, Z_ROOF_LO), (zx1, Y1 - 0.40, Z_ROOF_HI), "NANI_Beton_Penthouse")
        # Concrete transverse dividing curb at inner edge
        edge_x = zx1 if zx0 < 0 else zx0
        g05.balok((edge_x - 0.16, Y0, Z_ROOF_LO), (edge_x + 0.16, Y1 - 0.36, Z_PAR_TOP), "NANI_Beton_Coping")
    # Crisp dark expansion reveal slots separating end caps from ribbed bays (visible on satellite!)
    for rx0, rx1 in ((X_A1, X_B0), (X_D1, X_E0)):
        g05.balok((rx0, Y0, Z_ROOF_LO - 0.08), (rx1, Y1 - 0.38, Z_ROOF_HI - 0.06), "NANI_Interior_Gelap")

    # ---- Zone B & Zone D: Pale Off-White Ribbed/Corrugated Podium Roofs + Corridor Ribbon Windows!
    for seg_x0, seg_x1, n_ribs, n_win_bays in (
        (X_B0, X_C0, 7, 4),
        (X_C1, X_D1, 6, 3),
    ):
        # Sloped pale off-white standing-seam/ribbed metal roof deck (gentle drainage fall from tower -> East!)
        p_t = [
            (seg_x0, Y0, Z_ROOF_HI + 0.04),
            (seg_x1, Y0, Z_ROOF_HI + 0.04),
            (seg_x1, Y1 - 0.40, Z_ROOF_LO + 0.10),
            (seg_x0, Y1 - 0.40, Z_ROOF_LO + 0.10),
        ]
        g05.bidang(p_t[0], p_t[1], p_t[2], p_t[3], "NANI_Atap_Sayap_Timur")
        # Solid structural roof soffit beneath
        g05.balok((seg_x0, Y0, 5.25), (seg_x1, Y1 - 0.42, Z_ROOF_LO + 0.06), "NANI_ACP_Putih")
        # Crisp transverse standing-seam structural roof ribs (giving authentic ribbed rhythm in sat_z20_nani.jpg!)
        for rx in np.linspace(seg_x0 + 0.14, seg_x1 - 0.14, n_ribs + 1):
            g05.batang((float(rx), Y0 + 0.08, Z_ROOF_HI + 0.09), (float(rx), Y1 - 0.44, Z_ROOF_LO + 0.16),
                       0.16, 0.12, "NANI_ACP_Putih")
        # Longitudinal central purlin trim
        g05_ns.batang((seg_x0, (Y0 + Y1) * 0.5, (Z_ROOF_LO + Z_ROOF_HI) * 0.5 + 0.10),
                      (seg_x1, (Y0 + Y1) * 0.5, (Z_ROOF_LO + Z_ROOF_HI) * 0.5 + 0.10), 0.10, 0.06, "NANI_ACP_Silver_Terang")

        # East Facade recessed ribbon corridor/lab windows + structural dark pilasters + visible corridor interior!
        bay_span = (seg_x1 - seg_x0) / n_win_bays
        g05.balok((seg_x0, Y1 - 1.50, 2.75), (seg_x1, Y1 - 1.38, 5.25), "NANI_Dinding_Kantor")
        g05.balok((seg_x0, Y1 - 1.40, 5.14), (seg_x1, Y1 - 0.18, 5.26), "NANI_Plafon_Kantor")
        for bi in range(n_win_bays + 1):
            px = seg_x0 + bi * bay_span
            # Bold dark-charcoal structural pilaster piers between ribbon bays
            g05.balok((px - 0.26, Y1 - 0.45, Z_DECK + 0.10), (px + 0.26, Y1 + 0.05, 5.25), "NANI_ACP_Abu_Gelap")
            if bi < n_win_bays:
                wx0, wx1 = px + 0.26, px + bay_span - 0.26
                # Recessed ribbon glass pane + extruded aluminum drip sill + dark mullions
                g05.balok((wx0, Y1 - 0.28, 2.75), (wx1, Y1 - 0.23, 5.25), "NANI_Kaca_Ribbon")
                g05.balok((wx0 - 0.02, Y1 - 0.26, 2.72), (wx1 + 0.02, Y1 + 0.06, 2.80), "NANI_Logam_Silver")
                for mi in range(1, 3):
                    mx = wx0 + (wx1 - wx0) * mi / 3.0
                    g05.balok((mx - 0.035, Y1 - 0.26, 2.75), (mx + 0.035, Y1 - 0.17, 5.25), "NANI_Kusen_Gelap")
                g05.balok((wx0, Y1 - 0.26, 4.55), (wx1, Y1 - 0.17, 4.63), "NANI_Kusen_Gelap")
                # Subtle warm corridor ceiling light bar visible behind tinted glass
                if bi % 2 == 0:
                    g05_ns.batang((wx0 + 0.35, Y1 - 0.78, 5.12), (wx1 - 0.35, Y1 - 0.78, 5.12), 0.14, 0.03, "NANI_LED_Office")

    # ---- Zone C (X = -3.80..+5.70): 5 BOLD DARK RECTANGULAR ROOF SKYLIGHT / VENTILATION BAYS + EAST LOADING ENTRY!
    # Perimeter roof frame & 6 transverse pale off-white concrete beams forming 5 clear dark bays (1.90 m c/c)
    g05.balok((X_C0 - 0.18, Y0, 5.25), (X_C1 + 0.18, Y0 + 0.52, Z_PAR_TOP), "NANI_ACP_Putih")
    g05.balok((X_C0 - 0.18, Y0, Z_PAR_TOP), (X_C1 + 0.18, Y0 + 0.54, Z_PAR_TOP + 0.06), "NANI_Beton_Coping")
    n_sky = 5
    sky_pitch = (X_C1 - X_C0) / n_sky  # 1.90 m each!
    for ki in range(n_sky + 1):
        bx_c = X_C0 + ki * sky_pitch
        g05.balok((bx_c - 0.22, Y0 + 0.04, 5.60), (bx_c + 0.22, Y1 - 0.04, Z_PAR_TOP), "NANI_ACP_Putih")
        g05.balok((bx_c - 0.24, Y0 + 0.04, Z_PAR_TOP), (bx_c + 0.24, Y1 - 0.02, Z_PAR_TOP + 0.07), "NANI_Beton_Coping")
    for si in range(n_sky):
        sx0 = X_C0 + si * sky_pitch + 0.22
        sx1 = X_C0 + (si + 1) * sky_pitch - 0.22   # 1.46 m wide dark skylight/vent well
        sy0, sy1 = Y0 + 0.52, Y1 - 0.44            # 4.75 m long dark skylight bay!
        # Deep dark recessed lightwell plenum + dark aluminum perimeter skylight curb
        g05.balok((sx0, sy0, 5.65), (sx1, sy1, 5.95), "NANI_Interior_Gelap")
        g05.balok((sx0, sy0, 5.95), (sx0 + 0.10, sy1, 6.86), "NANI_Kusen_Gelap")
        g05.balok((sx1 - 0.10, sy0, 5.95), (sx1, sy1, 6.86), "NANI_Kusen_Gelap")
        g05.balok((sx0, sy0, 5.95), (sx1, sy0 + 0.10, 6.86), "NANI_Kusen_Gelap")
        g05.balok((sx0, sy1 - 0.10, 5.95), (sx1, sy1, 6.86), "NANI_Kusen_Gelap")
        # Deep dark graphite-slate glazed skylight pane + longitudinal/transverse dark mullions
        g05.balok((sx0 + 0.08, sy0 + 0.08, 6.66), (sx1 - 0.08, sy1 - 0.08, 6.72), "NANI_Kaca_Piramid")
        for mx_f in (0.33, 0.67):
            mx_s = sx0 + (sx1 - sx0) * mx_f
            g05.balok((mx_s - 0.032, sy0 + 0.08, 6.64), (mx_s + 0.032, sy1 - 0.08, 6.80), "NANI_Kusen_Gelap")
        for my_f in (0.25, 0.50, 0.75):
            my_s = sy0 + (sy1 - sy0) * my_f
            g05.balok((sx0 + 0.08, my_s - 0.036, 6.64), (sx1 - 0.08, my_s + 0.036, 6.82), "NANI_Kusen_Gelap")
        # 3D ventilation louver blades tucked at East vent rim of each skylight bay
        for lv_i in range(4):
            ly_v = sy1 - 0.55 + lv_i * 0.12
            g05_ns.kotak(((sx0 + sx1) * 0.5, ly_v, 6.86), (sx1 - sx0 - 0.18, 0.075, 0.022), "NANI_Kusen_Gelap", R=(32.0, 0.0, 0.0))

    # Central East Service / Loading Entrance Vestibule beneath the 5 skylight bays (X in [-3.80, +5.70])
    # Dark recessed vestibule enclosure + wide glazed/aluminum double service doors + side panels
    g05.balok((X_C0, Y1 - 0.45, Z_DECK + 0.10), (X_C0 + 1.20, Y1 + 0.04, 5.25), "NANI_ACP_Abu_Gelap")
    g05.balok((X_C1 - 1.30, Y1 - 0.45, Z_DECK + 0.10), (X_C1, Y1 + 0.04, 5.25), "NANI_ACP_Abu_Gelap")
    g05.balok((X_C0 + 1.20, Y1 - 1.65, Z_DECK), (X_C1 - 1.30, Y1 - 1.48, 5.25), "NANI_Dinding_Kantor")
    g05.balok((X_C0 + 1.20, Y1 - 1.50, 5.05), (X_C1 - 1.30, Y1 - 0.12, 5.25), "NANI_Putih_Plaster")
    g05.lempeng(persegi(X_C0 + 1.20, Y1 - 1.55, X_C1 - 1.30, Y1 + 0.04), Z_DECK - 0.04, Z_DECK + 0.02, "NANI_Granit_Tangga")
    # Clear glazed entrance doors & transom + chrome frame + tubular H-handles
    cx_e = 0.5 * ((X_C0 + 1.20) + (X_C1 - 1.30))  # +0.90
    g05.balok((X_C0 + 1.24, Y1 - 0.85, Z_DECK + 0.02), (X_C1 - 1.34, Y1 - 0.80, 4.98), "NANI_Kaca_Lobby")
    for dx_m in (X_C0 + 1.24, cx_e - 1.25, cx_e, cx_e + 1.25, X_C1 - 1.34):
        g05.balok((dx_m - 0.05, Y1 - 0.88, Z_DECK + 0.02), (dx_m + 0.05, Y1 - 0.76, 5.02), "NANI_Kusen_Gelap")
    g05.balok((X_C0 + 1.24, Y1 - 0.88, Z_DECK + 2.68), (X_C1 - 1.34, Y1 - 0.76, Z_DECK + 2.80), "NANI_Kusen_Gelap")
    for hx_e in (cx_e - 0.18, cx_e + 0.18):
        g05_ns.silinder((hx_e, Y1 - 0.72, Z_DECK + 0.82), (hx_e, Y1 - 0.72, Z_DECK + 1.58), 0.020, "NANI_Chrome", 8)
    # Sleek overhanging dark charcoal East loading canopy + silver edge cap + 4 warm recessed downlights
    g05.balok((X_C0 + 0.25, Y1 - 0.10, 4.62), (X_C1 - 0.25, Y1 + 1.25, 4.94), "NANI_Kanopi_Gelap")
    g05.balok((X_C0 + 0.22, Y1 - 0.10, 4.94), (X_C1 - 0.22, Y1 + 1.28, 5.00), "NANI_Kanopi_Silver")
    for lx_c in np.linspace(X_C0 + 1.20, X_C1 - 1.20, 4):
        g05_ns.silinder((float(lx_c), Y1 + 0.60, 4.59), (float(lx_c), Y1 + 0.60, 4.63), 0.11, "NANI_LED_Warm", 10)
    # Wide granite steps descending from East service vestibule (Z_DECK=1.35) to concrete apron (Z=0.06)
    n_st_e = 7
    h_st_e = (Z_DECK - 0.06) / n_st_e
    for si in range(n_st_e):
        sy_st = Y1 + si * 0.22
        sz_st = Z_DECK - si * h_st_e
        g05.balok((cx_e - 2.40, Y1, 0.06), (cx_e + 2.40, sy_st + 0.22, sz_st), "NANI_Granit_Tangga")
        g05_ns.kotak((cx_e, sy_st + 0.18, sz_st + 0.005), (4.76, 0.05, 0.008), "NANI_Taktil_Kuning")
    # Dark flanking step cheek walls + stainless step railings
    for sx_c in (cx_e - 2.55, cx_e + 2.55):
        g05.balok((sx_c - 0.16, Y1, 0.06), (sx_c + 0.16, Y1 + n_st_e * 0.22 + 0.10, Z_DECK + 0.08), "NANI_Andesit")
        g09.silinder((sx_c, Y1 + 0.08, Z_DECK + 0.92), (sx_c, Y1 + n_st_e * 0.22, 0.98), 0.026, "NANI_Chrome", 8)
        g09.silinder((sx_c, Y1 + 0.08, Z_DECK + 0.08), (sx_c, Y1 + 0.08, Z_DECK + 0.92), 0.022, "NANI_Chrome", 8)
        g09.silinder((sx_c, Y1 + n_st_e * 0.22, 0.06), (sx_c, Y1 + n_st_e * 0.22, 0.98), 0.022, "NANI_Chrome", 8)

    # ---- Zone A (North End): Louvered MEP utility door + compact service stairs on North flank
    g05.balok((X_N + 0.90, Y1 - 0.12, Z_DECK + 0.08), (X_A1 - 0.90, Y1 + 0.02, Z_DECK + 2.35), "NANI_Louver_Gelap")
    g05.balok((X_N + 0.82, Y1 - 0.06, Z_DECK + 0.08), (X_N + 0.90, Y1 + 0.04, Z_DECK + 2.42), "NANI_Kusen_Gelap")
    g05.balok((X_A1 - 0.90, Y1 - 0.06, Z_DECK + 0.08), (X_A1 - 0.82, Y1 + 0.04, Z_DECK + 2.42), "NANI_Kusen_Gelap")
    g05.balok((X_N + 0.82, Y1 - 0.06, Z_DECK + 2.34), (X_A1 - 0.82, Y1 + 0.04, Z_DECK + 2.42), "NANI_Kusen_Gelap")

    # ---- Zone E (South End): Sloped Loading / Accessibility Ramp & Parallel Concrete Steps (matches sat_z20_nani.jpg!)
    # Upper South landing deck at Z = Z_DECK (1.35 m) on +X side (X = X_S..X_S+2.05, Y = Y1-1.35..Y1)
    g05.balok((X_S, Y1 - 1.45, 0.04), (X_S + 2.05, Y1, Z_DECK), "NANI_Andesit")
    g05.lempeng(persegi(X_S, Y1 - 1.45, X_S + 2.05, Y1), Z_DECK - 0.04, Z_DECK + 0.02, "NANI_Granit_Tangga")
    # Sloped concrete ramp descending from (Y = Y1-1.45, Z = Z_DECK) -> (Y = Y0+0.25, Z = 0.06) along South edge!
    ry_hi, ry_lo = Y1 - 1.45, Y0 + 0.25
    rx_in, rx_out = X_S + 0.02, X_S + 1.98
    r_b = [(rx_in, ry_lo, 0.04), (rx_out, ry_lo, 0.04), (rx_out, ry_hi, 0.04), (rx_in, ry_hi, 0.04)]
    r_t = [(rx_in, ry_lo, 0.08), (rx_out, ry_lo, 0.08), (rx_out, ry_hi, Z_DECK + 0.02), (rx_in, ry_hi, Z_DECK + 0.02)]
    g05.bidang(r_t[0], r_t[1], r_t[2], r_t[3], "NANI_Granit_Tangga")
    g05.bidang(r_b[1], r_b[2], r_t[2], r_t[1], "NANI_Andesit")
    g05.bidang(r_b[0], r_b[1], r_t[1], r_t[0], "NANI_Andesit")
    # Outer andesite ramp curb + yellow safety strip + brushed stainless double-rail balustrade!
    g05.batang((rx_out + 0.10, ry_lo, 0.26), (rx_out + 0.10, ry_hi, Z_DECK + 0.22), 0.22, 0.36, "NANI_Andesit")
    g05.batang((rx_out + 0.10, ry_lo, 0.44), (rx_out + 0.10, ry_hi, Z_DECK + 0.42), 0.26, 0.06, "NANI_Beton_Coping")
    g05_ns.batang((rx_out - 0.12, ry_lo, 0.095), (rx_out - 0.12, ry_hi, Z_DECK + 0.035), 0.09, 0.012, "NANI_Taktil_Kuning")
    # Sloped stainless balustrade climbing alongside South ramp
    g09.silinder((rx_out + 0.10, ry_lo, 1.00), (rx_out + 0.10, ry_hi, Z_DECK + 1.02), 0.028, "NANI_Chrome", 10)
    g09.silinder((rx_out + 0.10, ry_lo, 0.62), (rx_out + 0.10, ry_hi, Z_DECK + 0.64), 0.018, "NANI_Chrome", 8)
    for ft_r in (0.0, 0.33, 0.67, 1.0):
        yr = ry_lo + (ry_hi - ry_lo) * ft_r
        zr = 0.44 + (Z_DECK + 0.42 - 0.44) * ft_r
        g09.silinder((rx_out + 0.10, yr, zr), (rx_out + 0.10, yr, zr + 0.60), 0.022, "NANI_Chrome", 8)
    railing_stainless(g09, rx_in, Y1 - 0.08, rx_out + 0.10, Y1 - 0.08, Z_DECK + 0.02, h=0.92, post_step=1.10)
    # Recessed double utility/loading door on South end wall leading out to ramp landing
    g05.balok((X_S - 0.06, Y1 - 1.32, Z_DECK + 0.02), (X_S + 0.06, Y1 - 0.18, Z_DECK + 2.38), "NANI_Kusen_Gelap")
    g05.balok((X_S + 0.02, Y1 - 0.78, Z_DECK + 0.02), (X_S + 0.08, Y1 - 0.72, Z_DECK + 2.38), "NANI_Chrome")
    # Protective yellow-black bollards flanking East service apron entry
    for bx_ep in (cx_e - 3.30, cx_e + 3.30):
        _bollard_kuning_hitam(g05, bx_ep, Y1 + 1.35, 0.06)


def _louver_bay_3d(g_ns: Geo, p0, p1, z0, z1, along_x=True, pitch=0.19, depth=0.14, thick=0.024, tilt_deg=32.0):
    """Build real 3D angled dark-charcoal aluminum louver blades across one horizontal span."""
    cx, cy = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
    span = abs(p1[0] - p0[0]) if along_x else abs(p1[1] - p0[1])
    z = z0 + pitch * 0.5
    while z < z1 - 0.04:
        if along_x:
            g_ns.kotak((cx, cy, z), (span, depth, thick), "NANI_Kusen_Gelap", R=(tilt_deg, 0.0, 0.0))
        else:
            g_ns.kotak((cx, cy, z), (depth, span, thick), "NANI_Kusen_Gelap", R=(0.0, tilt_deg, 0.0))
        z += pitch


def _pipe_rack_segment(g: Geo, g_ns: Geo, pts, z_pipe: float, z_deck: float, post_step=2.6):
    """Bundled insulated gray suction pipe + copper liquid line + dark conduit on galvanized Unistrut H-frames."""
    # Offsets perpendicular to segment direction (approximate for orthogonal runs!)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if L < 0.05:
            continue
        nx, ny = -dy / L, dx / L
        # Galvanized cable tray plate
        g.batang((ax, ay, z_pipe - 0.05), (bx, by, z_pipe - 0.05), 0.34, 0.026, "NANI_Galvanis")
        # Insulated gray suction pipe, copper liquid line, dark control conduit
        for off, rr, mat_p in ((-0.10, 0.052, "NANI_Pipa_Insulasi"), (0.04, 0.028, "NANI_Tembaga_Pipa"), (0.12, 0.022, "NANI_Kusen_Gelap")):
            g.silinder((ax + nx * off, ay + ny * off, z_pipe + rr), (bx + nx * off, by + ny * off, z_pipe + rr), rr, mat_p, 8)
            # Small elbow cap joints at corners
            g_ns.bola((ax + nx * off, ay + ny * off, z_pipe + rr), rr * 1.12, mat_p, 8, 6)
        # Galvanized Unistrut H-frames anchored solidly to roof deck
        n_post = max(2, int(round(L / post_step)) + 1)
        for pi in range(n_post):
            t = pi / (n_post - 1)
            px, py = ax + dx * t, ay + dy * t
            g_ns.batang((px - nx * 0.20, py - ny * 0.20, z_pipe - 0.07), (px + nx * 0.20, py + ny * 0.20, z_pipe - 0.07), 0.045, 0.045, "NANI_Galvanis")
            for sgn in (-0.18, 0.18):
                lx, ly = px + nx * sgn, py + ny * sgn
                g_ns.kotak((lx, ly, z_deck + 0.02), (0.12, 0.12, 0.04), "NANI_Beton_Coping")
                g_ns.silinder((lx, ly, z_deck + 0.04), (lx, ly, z_pipe - 0.06), 0.020, "NANI_Galvanis", 6)


def _railing_kuning_atap(g: Geo, g_ns: Geo, x0, y0, x1, y1, z0, h=1.05, post_step=2.0):
    """Industrial safety-yellow roof-edge maintenance railing w/ kick plate."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 0.2:
        return
    n_p = max(2, int(round(L / post_step)) + 1)
    for i in range(n_p):
        t = i / (n_p - 1)
        px, py = x0 + dx * t, y0 + dy * t
        g.kotak((px, py, z0 + 0.02), (0.14, 0.14, 0.04), "NANI_Galvanis")
        g.silinder((px, py, z0 + 0.02), (px, py, z0 + h), 0.026, "NANI_Cat_Kuning_Safety", 8)
    g.silinder((x0, y0, z0 + h), (x1, y1, z0 + h), 0.036, "NANI_Cat_Kuning_Safety", 8)
    g.silinder((x0, y0, z0 + h * 0.56), (x1, y1, z0 + h * 0.56), 0.024, "NANI_Cat_Kuning_Safety", 8)
    g_ns.batang((x0, y0, z0 + 0.09), (x1, y1, z0 + 0.09), 0.020, 0.12, "NANI_Cat_Kuning_Safety")


def _rooftop_ladder_cage(g: Geo, g_ns: Geo, wall_x: float, cy: float, z0: float, z_top: float, outward_sgn: int = 1):
    """Galvanized steel vertical rooftop access ladder with cylindrical safety cage climbing onto penthouse roof."""
    lx = wall_x + outward_sgn * 0.26
    w_lad = 0.50
    y0, y1 = cy - w_lad * 0.5, cy + w_lad * 0.5
    # Twin side stringer rails rising above parapet + curved gooseneck onto roof deck
    for ry in (y0, y1):
        g.silinder((lx, ry, z0), (lx, ry, z_top + 1.15), 0.024, "NANI_Galvanis", 8)
        g.pipa([(lx, ry, z_top + 1.15), (wall_x + outward_sgn * 0.12, ry, z_top + 1.32), (wall_x - outward_sgn * 0.28, ry, z_top + 1.25), (wall_x - outward_sgn * 0.32, ry, z_top + 0.02)], 0.022, "NANI_Galvanis", 6, ujung=True)
        # Wall standoff brackets
        for zb in (z0 + 0.70, z0 + 2.10, z0 + 3.50):
            g_ns.batang((wall_x, ry, zb), (lx, ry, zb), 0.04, 0.04, "NANI_Galvanis")
    # Horizontal rungs
    zr = z0 + 0.28
    while zr <= z_top + 0.12:
        g_ns.silinder((lx, y0, zr), (lx, y1, zr), 0.015, "NANI_Chrome", 6)
        zr += 0.30
    # Cylindrical galvanized safety cage (hoops + vertical flat straps!)
    r_cage = 0.40
    ccx = lx + outward_sgn * 0.34
    z_hoops = np.linspace(z0 + 2.00, z_top + 1.08, 6)
    ang_base = 0.0 if outward_sgn > 0 else math.pi
    for zh in z_hoops:
        pts_h = [(ccx + r_cage * math.cos(ang_base + a), cy + r_cage * math.sin(ang_base + a), float(zh))
                 for a in np.linspace(-math.pi * 0.62, math.pi * 0.62, 13)]
        g_ns.pipa(pts_h, 0.016, "NANI_Galvanis", 5, ujung=True)
    for sa_deg in (-95, -50, 0, 50, 95):
        a = ang_base + math.radians(sa_deg)
        sx, sy = ccx + r_cage * math.cos(a), cy + r_cage * math.sin(a)
        g_ns.silinder((sx, sy, float(z_hoops[0])), (sx, sy, float(z_hoops[-1])), 0.013, "NANI_Galvanis", 5)


def _airfeel_weather_station(g: Geo, g_ns: Geo, cx: float, cy: float, z0: float):
    """UNAIR's iconic AirFeel weather & air-quality monitoring sensor mast on galvanized tripod."""
    # Ballast concrete pad + 3 galvanized tripod legs
    g.kotak((cx, cy, z0 + 0.07), (1.18, 1.18, 0.14), "NANI_Beton_Coping")
    z_top = z0 + 3.55
    g.silinder((cx, cy, z0 + 0.14), (cx, cy, z_top), 0.042, "NANI_Galvanis", 10, 0.026)
    for ti in range(3):
        a = math.radians(ti * 120.0 + 30.0)
        bx, by = cx + math.cos(a) * 0.46, cy + math.sin(a) * 0.46
        g.kotak((bx, by, z0 + 0.16), (0.12, 0.12, 0.04), "NANI_Metal_Gelap_Teks")
        g.silinder((bx, by, z0 + 0.18), (cx, cy, z0 + 1.48), 0.022, "NANI_Galvanis", 6)
    # White NEMA telemetry enclosure box w/ blue AirFeel accent band + whip antenna
    g.kotak((cx - 0.16, cy, z0 + 1.45), (0.24, 0.36, 0.44), "NANI_ACP_Putih")
    g_ns.kotak((cx - 0.285, cy, z0 + 1.54), (0.014, 0.30, 0.08), "NANI_Biru_Solid")
    g_ns.silinder((cx - 0.20, cy + 0.12, z0 + 1.67), (cx - 0.20, cy + 0.12, z0 + 2.28), 0.008, "NANI_Kusen_Gelap", 5)
    # Tiny tilted solar sensor chip (~0.42 x 0.30 m, weather telemetry power ONLY!)
    g_ns.batang((cx, cy, z0 + 2.02), (cx + 0.34, cy - 0.10, z0 + 2.02), 0.032, 0.032, "NANI_Galvanis")
    g_ns.kotak((cx + 0.38, cy - 0.12, z0 + 2.06), (0.42, 0.30, 0.032), "NANI_Kusen_Gelap", R=(28.0, -10.0, 15.0))
    g_ns.kotak((cx + 0.38, cy - 0.12, z0 + 2.078), (0.38, 0.26, 0.012), "NANI_Navy_Medallion", R=(28.0, -10.0, 15.0))
    # Compact white louvered Stevenson radiation shield (7 stacked flared discs on cross-arm!)
    g_ns.batang((cx - 0.34, cy, z0 + 2.72), (cx + 0.40, cy, z0 + 2.72), 0.028, 0.028, "NANI_Galvanis")
    g_ns.silinder((cx - 0.34, cy, z0 + 2.52), (cx - 0.34, cy, z0 + 2.86), 0.072, "NANI_Interior_Gelap", 10)
    for di in range(7):
        dz = z0 + 2.50 + di * 0.056
        g_ns.bubut([(0.068, 0.0), (0.132, 0.0), (0.115, 0.026), (0.068, 0.030)], "NANI_ACP_Putih", 14, (cx - 0.34, cy, dz))
    # 3-cup anemometer + wind vane arrow at mast top!
    g_ns.silinder((cx, cy, z_top - 0.02), (cx, cy, z_top + 0.22), 0.022, "NANI_Chrome", 8)
    for ci in range(3):
        ca = math.radians(ci * 120.0 + 20.0)
        ex, ey = cx + math.cos(ca) * 0.22, cy + math.sin(ca) * 0.22
        g_ns.silinder((cx, cy, z_top + 0.18), (ex, ey, z_top + 0.18), 0.008, "NANI_Chrome", 5)
        g_ns.bola((ex, ey, z_top + 0.18), 0.044, "NANI_Kusen_Gelap", 8, 6)
    g_ns.silinder((cx + 0.38, cy - 0.18, z0 + 2.72), (cx + 0.38, cy + 0.18, z0 + 2.72), 0.009, "NANI_Chrome", 5)
    g_ns.kotak((cx + 0.38, cy + 0.20, z0 + 2.72), (0.012, 0.14, 0.11), "NANI_Merah_Rambu")


def _lantai_mundur(g: Geo, g_ns: Geo):
    """Lantai mundur krem setinggi 6,4 m di atas parapet attic: 14 jendela per sisi utara/selatan (3+4 dan 4+3).
    Sisi utara dianggap sama dengan selatan; sisi timur belum punya foto, jadi dibiarkan polos dengan satu pintu."""
    poly = persegi(-SB_X, SB_Y0, SB_X, SB_Y1)
    za, zb = Z_L10_1, Z_SB
    v0, v1 = Z_PARAPET - za + 0.40, Z_PARAPET - za + 1.95
    y_jdl = [-21.7, -19.8, -17.9, -15.5, -13.6, -11.7, -9.8]
    y_jdl += [9.5, 11.4, 13.3, 15.2, 17.6, 19.5, 21.4]
    for i, m in enumerate(muka_semua(g, DETAIL, poly, za)):
        if i in (1, 3):
            us = [(y - SB_Y0) if i == 1 else (SB_Y1 - y) for y in y_jdl]
            m.dinding([(u - 0.66, u + 0.66, v0, v1) for u in us], 0.0, zb - za, "NANI_Krem_Mundur", d=0.26)
            for u in us:
                m.balok(u - 0.66, u + 0.66, v0, v1, -0.30, -0.24, "NANI_Interior_Gelap")
                for du in (-0.63, 0.0, 0.63):
                    m.balok(u + du - 0.035, u + du + 0.035, v0, v1, -0.24, -0.17, "NANI_Kusen_Putih")
                for vv in (v0 + 0.035, v0 + 0.95, v1 - 0.035):
                    m.balok(u - 0.66, u + 0.66, vv - 0.035, vv + 0.035, -0.24, -0.17, "NANI_Kusen_Putih")
        else:
            lub = [(m.L * 0.5 - 0.6, m.L * 0.5 + 0.6, 0.12, 2.35)] if i == 2 else []
            m.dinding(lub, 0.0, zb - za, "NANI_Krem_Mundur", d=0.20)
            if lub:
                m.balok(m.L * 0.5 - 0.6, m.L * 0.5 + 0.6, 0.12, 2.35, -0.20, -0.14, "NANI_Louver_Gelap")
        # Alur bayangan 1,3 m di bawah bibir atap
        m.balok(0.0, m.L, zb - za - 1.34, zb - za - 1.28, 0.0, 0.03, "NANI_ACP_Abu_Sedang")
    g.lempeng(persegi(-SB_X + 0.05, SB_Y0 + 0.05, SB_X - 0.05, SB_Y1 - 0.05), zb - 0.30, zb, "NANI_Beton_Atap", mat_sisi="NANI_Krem_Mundur")
    parapet(g, poly, zb, 0.32, "NANI_Krem_Mundur", tebal=0.30, mat_topi="NANI_Beton_Coping")


def build_rooftop(g03: Geo, g04: Geo, g04_ns: Geo, g08: Geo, g08_ns: Geo):
    """Build V3 Rooftop (ZERO solar panels! NE deck 100% EMPTY!):
    real 3D L11 louvers + steel X-bracing, dark graphite-slate pyramid glass + internal white space-truss
    + 3D curb louvers + red beacon, darkened weathered concrete penthouse roofs, 70 detailed VRF AC units
    + pipe manifolds on Unistrut racks, safety ladder cage, yellow edge rails, scuppers & AirFeel mast!"""
    # CRITICAL: Inset core box 2.45 m from ALL 4 walls so 1.5 m recessed interior rooms stay 100% OPEN!
    # And inset West L1 to -HD + 5.40 so deep marble lobby + backlit reception counter stay 100% OPEN!
    g03.lempeng(persegi(-HW + 2.45, -HD + 5.40, HW - 2.45, HD - 2.45), Z_DECK, Z_L2, "NANI_Interior_Gelap")
    g03.lempeng(persegi(-HW + 2.45, -HD + 2.45, HW - 2.45, HD - 2.45), Z_L2, Z_L10_1 - 0.45, "NANI_Interior_Gelap")
    # Flat weathered waterproof concrete roof deck at Z = 41.80
    g04.lempeng(persegi(-HW + 0.45, -HD + 0.45, HW - 0.45, HD - 0.45), Z_L10_1 - 0.40, Z_L10_1, "NANI_Beton_Atap")

    # Perimeter parapet wall (Z = 41.80..42.10) + crisp pale coping cap (42.10..42.18)
    pw = 0.52
    for box_min, box_max in [
        ((-HW, -HD, Z_L10_1), (HW, -HD + pw, Z_PARAPET)),
        ((-HW, HD - pw, Z_L10_1), (HW, HD, Z_PARAPET)),
        ((-HW, -HD + pw, Z_L10_1), (-HW + pw, HD - pw, Z_PARAPET)),
        ((HW - pw, -HD + pw, Z_L10_1), (HW, HD - pw, Z_PARAPET)),
    ]:
        g03.balok(box_min, box_max, "NANI_ACP_Silver_Terang")
        c_min = (box_min[0] - 0.04, box_min[1] - 0.04, Z_PARAPET)
        c_max = (box_max[0] + 0.04, box_max[1] + 0.04, Z_PARAPET + 0.08)
        g03.balok(c_min, c_max, "NANI_Beton_Coping")

    # Roof stormwater scuppers along North, South & East parapets
    for sy_sc in (-16.0, -4.0, 8.0, 20.0):
        for sx_sc, sgn_sc in ((-HW + pw, 1), (HW - pw, -1)):
            g08_ns.kotak((sx_sc + sgn_sc * 0.04, sy_sc, Z_L10_1 + 0.14), (0.08, 0.42, 0.24), "NANI_Interior_Gelap")
            g08_ns.kotak((sx_sc + sgn_sc * 0.09, sy_sc, Z_L10_1 + 0.14), (0.03, 0.46, 0.26), "NANI_Galvanis")
    for sx_sc in (-15.0, -5.0, 5.0, 15.0):
        g08_ns.kotak((sx_sc, HD - pw - 0.04, Z_L10_1 + 0.14), (0.42, 0.08, 0.24), "NANI_Interior_Gelap")
        g08_ns.kotak((sx_sc, HD - pw - 0.09, Z_L10_1 + 0.14), (0.46, 0.03, 0.26), "NANI_Galvanis")

    _lantai_mundur(g03, g04_ns)

    # ---- 1. West Set-back Mechanical Screen with REAL 3D Angled Louver Blades & Dark Structural X-Bracing!
    for sx0, sx1 in ((-21.0, -6.0), (6.0, 21.0)):
        bay_xs = np.linspace(sx0, sx1, 6)
        for bi in range(5):
            bx0, bx1 = float(bay_xs[bi]) + 0.10, float(bay_xs[bi + 1]) - 0.10
            # Tight architectural rain-shedding louvers tilted downward outward (-36° front, +36° back)
            _louver_bay_3d(g04_ns, (bx0, -26.13), (bx1, -26.13), Z_L10_1 + 0.38, Z_L10_1 + 2.30, along_x=True,
                           pitch=0.145, depth=0.16, thick=0.028, tilt_deg=-36.0)
            _louver_bay_3d(g04_ns, (bx0, -26.13), (bx1, -26.13), Z_L10_1 + 2.41, Z_SB - 0.12, along_x=True,
                           pitch=0.145, depth=0.16, thick=0.028, tilt_deg=-36.0)
            _louver_bay_3d(g04_ns, (bx0, -23.87), (bx1, -23.87), Z_L10_1 + 0.38, Z_L10_1 + 2.30, along_x=True,
                           pitch=0.145, depth=0.16, thick=0.028, tilt_deg=36.0)
            _louver_bay_3d(g04_ns, (bx0, -23.87), (bx1, -23.87), Z_L10_1 + 2.41, Z_SB - 0.12, along_x=True,
                           pitch=0.145, depth=0.16, thick=0.028, tilt_deg=36.0)
            # Rear gunmetal steel cross-bracing (subtle X-braces inside cavity — architectural, zero harsh glare!)
            g04_ns.silinder((bx0, -25.15, Z_L10_1 + 0.38), (bx1, -25.15, Z_SB - 0.14), 0.036, "NANI_L11_Brace", 6)
            g04_ns.silinder((bx1, -25.15, Z_L10_1 + 0.38), (bx0, -25.15, Z_SB - 0.14), 0.036, "NANI_L11_Brace", 6)
            g04.balok((bx0, -24.85, Z_L10_1 + 0.25), (bx1, -24.65, Z_SB - 0.18), "NANI_Interior_Gelap")

        ox = sx0 + 0.08 if sx0 < 0 else sx1 - 0.08
        _louver_bay_3d(g04_ns, (ox, -26.08), (ox, -23.92), Z_L10_1 + 0.38, Z_SB - 0.12, along_x=False,
                       pitch=0.145, depth=0.16, thick=0.028, tilt_deg=(36.0 if sx0 < 0 else -36.0))
        # Structural vertical steel framing posts (5 bays per flank)
        for px in bay_xs:
            g04.balok((float(px) - 0.10, -26.26, Z_L10_1), (float(px) + 0.10, -26.04, Z_SB + 0.05), "NANI_ACP_Silver_Terang")
            g04.balok((float(px) - 0.08, -23.98, Z_L10_1), (float(px) + 0.08, -23.76, Z_SB + 0.05), "NANI_ACP_Abu_Sedang")
        for zr in (Z_L10_1 + 0.35, Z_L10_1 + 2.35, Z_SB - 0.08):
            g04.balok((sx0 - 0.04, -26.28, zr - 0.06), (sx1 + 0.04, -26.06, zr + 0.06), "NANI_ACP_Silver_Terang")
            g04.balok((sx0 - 0.04, -23.98, zr - 0.06), (sx1 + 0.04, -23.76, zr + 0.06), "NANI_ACP_Abu_Sedang")
        g04.balok((sx0, -26.22, Z_SB), (sx1, -23.80, Z_SB + 0.06), "NANI_Beton_Penthouse")

    # ---- 2. West Central Glazed Penthouse Box (X in [-6.0, +6.0], Y in [-26.6, -15.85], Z = 41.80..46.80)
    g04.balok((-6.00, -26.40, Z_L10_1), (6.00, -15.85, Z_PENT_W - 0.25), "NANI_ACP_Abu_Gelap")
    g04.balok((-6.00, -26.60, Z_L10_1), (-4.60, -15.85, Z_PENT_W), "NANI_ACP_Abu_Gelap")
    g04.balok((4.60, -26.60, Z_L10_1), (6.00, -15.85, Z_PENT_W), "NANI_ACP_Abu_Gelap")
    g04.balok((-6.00, -26.60, Z_PENT_W - 0.25), (6.00, -15.85, Z_PENT_W), "NANI_Beton_Penthouse")
    g04.balok((-1.20, -22.20, Z_L11), (0.80, -20.20, Z_L11 + 0.48), "NANI_ACP_Abu_Sedang")
    g04.balok((-1.26, -22.26, Z_L11 + 0.48), (0.86, -20.14, Z_L11 + 0.56), "NANI_Kusen_Gelap")
    gx0, gx1 = -4.60, 4.60
    gz0, gz1 = Z_L10_1 + 0.30, Z_PENT_W - 0.40
    g04.balok((gx0, -26.52, gz0), (gx1, -26.40, gz1), "NANI_Interior_Gelap")
    g04.balok((gx0, -26.58, gz0), (gx1, -26.52, gz1), "NANI_Kaca_Penthouse")
    nx_p, ny_p = 3, 6
    for ix in range(nx_p + 1):
        px = gx0 + (gx1 - gx0) * ix / nx_p
        g04.balok((px - 0.14, -26.68, gz0 - 0.10), (px + 0.14, -26.50, gz1 + 0.10), "NANI_Kusen_Putih")
    for iy in range(ny_p + 1):
        pz = gz0 + (gz1 - gz0) * iy / ny_p
        g04.balok((gx0 - 0.12, -26.68, pz - 0.08), (gx1 + 0.12, -26.50, pz + 0.08), "NANI_Kusen_Putih")
    for ix in range(nx_p):
        px = gx0 + (gx1 - gx0) * (ix + 0.5) / nx_p
        g04.balok((px - 0.04, -26.63, gz0), (px + 0.04, -26.52, gz1), "NANI_Kusen_Putih")
    g04.balok((-6.15, -27.15, Z_PENT_W - 0.14), (6.15, -26.00, Z_PENT_W + 0.16), "NANI_ACP_Putih")

    # ---- 3. Cruciform Flanking Penthouses (ALL darkened weathered concrete roofs matching sat_z20_nani.jpg! NE deck 100% EMPTY!)
    penthouses = [
        (-5.8, -25.6, 5.8, -15.9, "NANI_Beton_Penthouse"),     # West penthouse
        (-16.6, -11.1, -9.8, -1.6, "NANI_Beton_Penthouse"),    # North penthouse
        (9.8, -9.9, 16.3, -0.2, "NANI_Beton_Penthouse"),       # South penthouse
        (-6.2, 3.75, 6.2, 22.4, "NANI_Beton_Penthouse"),       # East central penthouse extension (weathered dark concrete!)
    ]
    for x0, y0, x1, y1, rmat in penthouses:
        g04.balok((x0, y0, Z_SB), (x1, y1, Z_L11 - 0.18), "NANI_ACP_Putih")
        # Pelat atap tipis yang menjorok 0,9 m (terlihat jelas di foto drone)
        g04.balok((x0 - 0.90, y0 - 0.90, Z_L11 - 0.30), (x1 + 0.90, y1 + 0.90, Z_L11 - 0.04), "NANI_ACP_Putih")
        g04.balok((x0 - 0.80, y0 - 0.80, Z_L11 - 0.04), (x1 + 0.80, y1 + 0.80, Z_L11), rmat)
        g04.balok((x0 - 0.08, y0 - 0.08, Z_L11), (x1 + 0.08, y0 + 0.14, Z_L11 + 0.18), "NANI_ACP_Abu_Gelap")
        g04.balok((x0 - 0.08, y1 - 0.14, Z_L11), (x1 + 0.08, y1 + 0.08, Z_L11 + 0.18), "NANI_ACP_Abu_Gelap")
        g04.balok((x0 - 0.08, y0 + 0.14, Z_L11), (x0 + 0.14, y1 - 0.14, Z_L11 + 0.18), "NANI_ACP_Abu_Gelap")
        g04.balok((x1 - 0.14, y0 + 0.14, Z_L11), (x1 + 0.08, y1 - 0.14, Z_L11 + 0.18), "NANI_ACP_Abu_Gelap")
    g04.balok((-1.4, 15.0, Z_L11), (0.6, 17.0, Z_L11 + 0.42), "NANI_ACP_Abu_Sedang")
    g04.balok((-1.45, 14.95, Z_L11 + 0.42), (0.65, 17.05, Z_L11 + 0.48), "NANI_Kusen_Gelap")

    # Galvanized rooftop access ladder with cylindrical safety cage climbing East penthouse (+X wall at Y = 7.20)!
    _rooftop_ladder_cage(g08, g08_ns, 6.20, 7.20, Z_SB, Z_L11, outward_sgn=1)
    # Yellow roof-edge maintenance railings near AC service paths & penthouse ladder landing
    _railing_kuning_atap(g08, g08_ns, 18.5, 1.0, 18.5, 21.8, Z_SB, h=1.05, post_step=2.2)
    _railing_kuning_atap(g08, g08_ns, 18.5, -22.8, 18.5, -13.0, Z_SB, h=1.05, post_step=2.2)
    _railing_kuning_atap(g08, g08_ns, -18.5, -22.8, -18.5, -13.0, Z_SB, h=1.05, post_step=2.2)
    _railing_kuning_atap(g08, g08_ns, 5.85, 5.2, 5.85, 9.2, Z_L11, h=1.02, post_step=2.0)

    # UNAIR iconic AirFeel weather & air-quality monitoring sensor mast on South penthouse roof!
    _airfeel_weather_station(g08, g08_ns, 13.2, -5.2, Z_L11)

    # ---- 4. Central Stepped Dark-Glass Pyramidal Skylight (19.6 x 19.6 m centered at (0.0, -6.05))
    g04.balok((SK_CX - SK_HALF, SK_CY - SK_HALF, Z_SB), (SK_CX + SK_HALF, SK_CY + SK_HALF, Z_L11), "NANI_ACP_Putih")
    g04.balok((SK_CX - SK_HALF, SK_CY - SK_HALF, Z_L11), (SK_CX + SK_HALF, SK_CY + SK_HALF, Z_L11 + 0.40), "NANI_ACP_Putih")
    g04.balok((SK_CX - SK_HALF + 0.55, SK_CY - SK_HALF + 0.55, Z_L11 + 0.40),
              (SK_CX + SK_HALF - 0.55, SK_CY + SK_HALF - 0.55, Z_L11 + 0.80), "NANI_Interior_Gelap")
    # Real 3D recessed horizontal louver blades inside continuous base curb vent slot (all 4 sides!)
    for sy_l, tilt_s in ((SK_CY - SK_HALF + 0.24, 28.0), (SK_CY + SK_HALF - 0.24, -28.0)):
        _louver_bay_3d(g04_ns, (SK_CX - SK_HALF + 0.30, sy_l), (SK_CX + SK_HALF - 0.30, sy_l),
                       Z_L11 + 0.42, Z_L11 + 0.78, along_x=True, pitch=0.115, depth=0.12, thick=0.022, tilt_deg=tilt_s)
    for sx_l, tilt_s in ((SK_CX - SK_HALF + 0.24, -28.0), (SK_CX + SK_HALF - 0.24, 28.0)):
        _louver_bay_3d(g04_ns, (sx_l, SK_CY - SK_HALF + 0.30), (sx_l, SK_CY + SK_HALF - 0.30),
                       Z_L11 + 0.42, Z_L11 + 0.78, along_x=False, pitch=0.115, depth=0.12, thick=0.022, tilt_deg=tilt_s)
    for i in range(5):
        off = -SK_HALF + 0.18 + i * (2.0 * SK_HALF - 0.36) / 4.0
        for sy in (SK_CY - SK_HALF + 0.18, SK_CY + SK_HALF - 0.18):
            g04.kotak((SK_CX + off, sy, Z_L11 + 0.60), (0.34, 0.34, 0.42), "NANI_ACP_Putih")
        for sx in (SK_CX - SK_HALF + 0.18, SK_CX + SK_HALF - 0.18):
            g04.kotak((sx, SK_CY + off, Z_L11 + 0.60), (0.34, 0.34, 0.42), "NANI_ACP_Putih")
    g04.balok((SK_CX - SK_HALF, SK_CY - SK_HALF, Z_L11 + 0.80), (SK_CX + SK_HALF, SK_CY + SK_HALF, Z_CURB_TOP - 0.06), "NANI_ACP_Putih")
    # Dark anodized pyramid base curb coping rim (matches crisp dark outer border in sat_z20_nani.jpg!)
    g04.balok((SK_CX - SK_HALF - 0.04, SK_CY - SK_HALF - 0.04, Z_CURB_TOP - 0.06),
              (SK_CX + SK_HALF + 0.04, SK_CY + SK_HALF + 0.04, Z_CURB_TOP), "NANI_Kusen_Gelap")

    # Dark-lit interior atrium ceiling floor beneath semi-reflective glass (NO opaque inner pyramid!)
    g04.balok((SK_CX - SK_HALF + 0.45, SK_CY - SK_HALF + 0.45, Z_CURB_TOP - 0.25),
              (SK_CX + SK_HALF - 0.45, SK_CY + SK_HALF - 0.45, Z_CURB_TOP - 0.02), "NANI_Interior_Gelap")
    # Warm subtle atrium perimeter LED cove wash & central ring glow visible through tinted glass!
    for hw_l in (7.4, 4.2):
        pts_l = [(SK_CX - hw_l, SK_CY - hw_l, Z_CURB_TOP + 0.05), (SK_CX + hw_l, SK_CY - hw_l, Z_CURB_TOP + 0.05),
                 (SK_CX + hw_l, SK_CY + hw_l, Z_CURB_TOP + 0.05), (SK_CX - hw_l, SK_CY + hw_l, Z_CURB_TOP + 0.05)]
        g04_ns.pipa(pts_l, 0.16, "NANI_LED_Atrium", 6, tutup=True)

    # Visible WHITE internal tubular steel pyramid space-truss (inset 0.50 m beneath dark graphite-slate glass!)
    apex = np.array([SK_CX, SK_CY, Z_APEX])
    corners = [
        np.array([SK_CX - SK_HALF, SK_CY - SK_HALF, Z_CURB_TOP]),
        np.array([SK_CX + SK_HALF, SK_CY - SK_HALF, Z_CURB_TOP]),
        np.array([SK_CX + SK_HALF, SK_CY + SK_HALF, Z_CURB_TOP]),
        np.array([SK_CX - SK_HALF, SK_CY + SK_HALF, Z_CURB_TOP]),
    ]
    z_truss_base = Z_CURB_TOP + 0.04
    apex_truss = np.array([SK_CX, SK_CY, Z_APEX - 0.72])
    c_truss = [np.array([SK_CX + (c[0] - SK_CX) * 0.90, SK_CY + (c[1] - SK_CY) * 0.90, z_truss_base]) for c in corners]
    for i in range(4):
        j = (i + 1) % 4
        # Primary white tubular corner hip chords
        g04_ns.silinder(c_truss[i], apex_truss, 0.105, "NANI_ACP_Putih", 10)
        # 3 radial white interior rafters per triangular face
        for ft in (0.25, 0.50, 0.75):
            pb = c_truss[i] * (1.0 - ft) + c_truss[j] * ft
            pt = pb * 0.10 + apex_truss * 0.90
            g04_ns.silinder(pb, pt, 0.068, "NANI_ACP_Putih", 8)
    # 3 concentric horizontal white tubular steel ring purlins + diagonal space-frame web struts!
    truss_rings = []
    for frac in (0.24, 0.50, 0.76):
        ring_pts = [c_truss[i] * (1.0 - frac) + apex_truss * frac for i in range(4)]
        truss_rings.append(ring_pts)
        for i in range(4):
            j = (i + 1) % 4
            g04_ns.silinder(ring_pts[i], ring_pts[j], 0.072, "NANI_ACP_Putih", 8)
    # Diagonal inner lower-chord web truss struts linking tiers cleanly
    for ri in range(len(truss_rings) - 1):
        r_lo, r_hi = truss_rings[ri], truss_rings[ri + 1]
        for i in range(4):
            j = (i + 1) % 4
            mid_lo = (r_lo[i] + r_lo[j]) * 0.5
            g04_ns.silinder(mid_lo, r_hi[i], 0.046, "NANI_Putih_Plaster", 6)
            g04_ns.silinder(mid_lo, r_hi[j], 0.046, "NANI_Putih_Plaster", 6)
    # Inner white central apex tension collar hub
    g04_ns.pipa([(SK_CX + 0.65 * math.cos(2 * math.pi * k / 12), SK_CY + 0.65 * math.sin(2 * math.pi * k / 12), Z_APEX - 0.88) for k in range(12)],
                0.065, "NANI_ACP_Putih", 6, tutup=True)

    # Outer deep dark graphite-slate tinted glass pyramid facets (alpha=0.75 BLENDED!)
    for i in range(4):
        j = (i + 1) % 4
        g04.bidang(corners[i], corners[j], apex, apex, "NANI_Kaca_Piramid")

    # 3 prominent concentric stepped horizontal dark aluminum rib tiers + dark anodized drip flashing!
    for half_w, thick_z, out_w in [
        (9.80, 0.28, 0.36),
        (6.80, 0.28, 0.40),
        (3.55, 0.26, 0.38),
        (0.70, 0.20, 0.24),
    ]:
        frac = 1.0 - (half_w / SK_HALF)
        z_t = Z_CURB_TOP + (Z_APEX - Z_CURB_TOP) * frac
        pts_t = [
            (SK_CX - half_w, SK_CY - half_w, z_t),
            (SK_CX + half_w, SK_CY - half_w, z_t),
            (SK_CX + half_w, SK_CY + half_w, z_t),
            (SK_CX - half_w, SK_CY + half_w, z_t),
        ]
        for i in range(4):
            j = (i + 1) % 4
            g04.batang(pts_t[i], pts_t[j], out_w, thick_z, "NANI_Kusen_Gelap")
            # Subtle dark anodized gunmetal drip flashing lip (matches dark graphite pyramid from top-down!)
            p_a = (pts_t[i][0], pts_t[i][1], z_t + thick_z * 0.54)
            p_b = (pts_t[j][0], pts_t[j][1], z_t + thick_z * 0.54)
            g04.batang(p_a, p_b, out_w * 1.18, 0.055, "NANI_L11_Brace")

    # 4 bold dark-metal hip ridge caps + radial mullion rafters on all 4 triangular faces!
    for i in range(4):
        j = (i + 1) % 4
        g04.batang(corners[i], apex, 0.26, 0.22, "NANI_Kusen_Gelap")
        for r_k in range(1, 10):
            ft = r_k / 10.0
            pb = corners[i] * (1.0 - ft) + corners[j] * ft
            pt = pb * 0.07 + apex * 0.93
            g04.batang(pb, pt, 0.085, 0.11, "NANI_Kusen_Gelap")

    # Apex cap finial + stainless lightning arrester rod + glowing red aviation obstacle warning beacon!
    g04.silinder((SK_CX, SK_CY, Z_APEX - 0.16), (SK_CX, SK_CY, Z_APEX + 0.18), 0.14, "NANI_Kusen_Gelap", 4, 0.015)
    g04.silinder((SK_CX, SK_CY, Z_APEX + 0.14), (SK_CX, SK_CY, Z_APEX + 0.24), 0.08, "NANI_Chrome", 10)
    g04.silinder((SK_CX, SK_CY, Z_APEX + 0.22), (SK_CX, SK_CY, Z_APEX + 2.26), 0.032, "NANI_Chrome", 8, 0.014)
    for pi in range(3):
        pa = math.radians(pi * 120.0)
        g04_ns.silinder((SK_CX, SK_CY, Z_APEX + 2.12), (SK_CX + math.cos(pa) * 0.09, SK_CY + math.sin(pa) * 0.09, Z_APEX + 2.34), 0.006, "NANI_Chrome", 5)
    # Red aviation warning beacon mounted cleanly on side collar arm
    g04_ns.batang((SK_CX, SK_CY, Z_APEX + 0.44), (SK_CX + 0.24, SK_CY, Z_APEX + 0.44), 0.032, 0.032, "NANI_Galvanis")
    g04.silinder((SK_CX + 0.24, SK_CY, Z_APEX + 0.39), (SK_CX + 0.24, SK_CY, Z_APEX + 0.49), 0.088, "NANI_Kusen_Gelap", 12)
    g04.bola((SK_CX + 0.24, SK_CY, Z_APEX + 0.56), 0.105, "NANI_Beacon_Red", 14, 10)
    g04_ns.pipa([(SK_CX + 0.24 + 0.13 * math.cos(2 * math.pi * k / 12), SK_CY + 0.13 * math.sin(2 * math.pi * k / 12), Z_APEX + 0.55) for k in range(12)],
                0.008, "NANI_Galvanis", 5, tutup=True)

    # ---- 5. 4 Rooftop VRF AC Condenser Banks (70 units total; NE deck stays 100% CLEAR & EMPTY!)
    ac_banks = [
        (np.linspace(-15.4, -11.6, 2), np.linspace(-22.4, -13.8, 8)),  # Bank 1 (NW): 16
        (np.linspace(11.5, 16.8, 3), np.linspace(-22.4, -13.8, 7)),    # Bank 2 (SW): 21
        (np.linspace(11.3, 17.3, 4), np.linspace(1.6, 7.6, 5)),        # Bank 3 (selatan tengah, satelit): 20
        (np.linspace(13.3, 17.3, 3), np.linspace(10.0, 16.2, 5)),      # Bank 4 (selatan timur, satelit): 15
    ]
    for xs, ys in ac_banks:
        g08.balok((float(xs[0]) - 0.85, float(ys[0]) - 0.65, Z_SB),
                  (float(xs[-1]) + 0.85, float(ys[-1]) + 0.65, Z_SB + 0.10), "NANI_Beton_Coping")
        for ux in xs:
            for uy in ys:
                ac_unit_vrf(g08, g08_ns, float(ux), float(uy), Z_SB + 0.10, sx=0.98, sy=0.72, h=1.35)

    # Bundled insulated copper/gray refrigerant pipe manifolds on galvanized Unistrut racks into penthouse walls!
    _pipe_rack_segment(g08, g08_ns, [(-13.5, -22.2), (-13.5, -11.05)], Z_SB + 0.42, Z_SB)
    _pipe_rack_segment(g08, g08_ns, [(14.1, -22.2), (14.1, -9.85)], Z_SB + 0.42, Z_SB)
    _pipe_rack_segment(g08, g08_ns, [(17.0, 8.8), (6.15, 8.8)], Z_SB + 0.42, Z_SB)
    _pipe_rack_segment(g08, g08_ns, [(12.0, 16.6), (12.0, 12.4), (6.15, 12.4)], Z_SB + 0.42, Z_SB)


def _boom_barrier_ramp(g: Geo, g_ns: Geo, px: float, py: float, z0: float, dir_x: float = -1.0, raise_deg: float = 32.0):
    """Red-and-white striped parking boom barrier (palang parkir) raised at angle over ramp entry."""
    g.kotak((px, py, z0 + 0.04), (0.44, 0.44, 0.08), "NANI_Bollard_Hitam")
    g.kotak((px, py, z0 + 0.56), (0.34, 0.30, 0.98), "NANI_Cat_Kuning_Safety")
    g.kotak((px, py, z0 + 1.07), (0.38, 0.34, 0.08), "NANI_Merah_Rambu")
    # Boom pivot arm & alternating red/white stripes
    rad = math.radians(raise_deg)
    arm_len = 4.20
    n_seg = 10
    for si in range(n_seg):
        t0 = si / n_seg
        t1 = (si + 1) / n_seg
        l0, l1 = t0 * arm_len, t1 * arm_len
        p0 = (px + dir_x * l0 * math.cos(rad), py, z0 + 0.94 + l0 * math.sin(rad))
        p1 = (px + dir_x * l1 * math.cos(rad), py, z0 + 0.94 + l1 * math.sin(rad))
        mat = "NANI_Merah_Rambu" if si % 2 == 0 else "NANI_ACP_Putih"
        g_ns.batang(p0, p1, 0.048, 0.092, mat)


def _bollard_kuning_hitam(g: Geo, x: float, y: float, z0: float):
    """Yellow & black striped safety bollard post."""
    g.silinder((x, y, z0), (x, y, z0 + 0.86), 0.082, "NANI_Cat_Kuning_Safety", 12)
    for zb in (0.28, 0.58):
        g.silinder((x, y, z0 + zb), (x, y, z0 + zb + 0.12), 0.086, "NANI_Bollard_Hitam", 12)
    g.bola((x, y, z0 + 0.86), 0.082, "NANI_Cat_Kuning_Safety", 12, 8)


def _rambu_no_entry(g: Geo, g_ns: Geo, x: float, y: float, z0: float):
    """Red circular NO ENTRY traffic sign facing -Y boulevard."""
    g.silinder((x, y, z0), (x, y, z0 + 2.25), 0.032, "NANI_Galvanis", 10)
    g_ns.silinder((x, y - 0.025, z0 + 2.15), (x, y + 0.015, z0 + 2.15), 0.305, "NANI_ACP_Putih", 24)
    g_ns.silinder((x, y - 0.032, z0 + 2.15), (x, y - 0.018, z0 + 2.15), 0.275, "NANI_Merah_Rambu", 24)
    g_ns.kotak((x, y - 0.040, z0 + 2.15), (0.38, 0.018, 0.095), "NANI_ACP_Putih")


def build_forecourt_boulevard_walkway(
    g01: Geo, g01_ns: Geo, g02: Geo, g06: Geo, g09: Geo,
    g10_poles: Geo, g11_semak: Geo, g12_bikes: Geo, g12_bikes_ns: Geo,
    emblem_specs: list, flag_specs_out: list,
):
    """Build V3 Modularized Tapak (01), Plinth/Ramp/Monument (02), Drop-off Canopy & Signage (06),
    Micro Railings/Nosing/Uplights (09), Flagpoles (10), Tropical Hedges/Bougainvillea (11) & 2 UNAIR E-Bikes (12)."""

    # ================================================================== 0. TIDY PARCEL BASE & EAST SERVICE ROAD (01_Tapak)
    g01.lempeng(persegi(-42.0, -68.0, 42.0, 48.0), -0.18, -0.04, "NANI_Aspal")
    # East service road shifted cleanly past the new 5.75 m East rear podium wing (matching sat_z20_nani.jpg!)
    g01.lempeng(persegi(-42.0, 34.2, 42.0, 41.6), -0.04, -0.01, "NANI_Aspal")
    g01.lempeng(persegi(-42.0, 33.8, 42.0, 34.2), -0.04, 0.08, "NANI_Beton_Coping")
    g01.lempeng(persegi(-42.0, 41.6, 42.0, 42.0), -0.04, 0.08, "NANI_Beton_Coping")
    for dx_l in np.arange(-38.0, 39.0, 5.2):
        g01.kotak((dx_l, 37.9, 0.005), (2.4, 0.14, 0.015), "NANI_Garis_Aspal")
    g01.kotak((0.0, 34.55, 0.005), (82.0, 0.12, 0.015), "NANI_Garis_Aspal")
    g01.kotak((0.0, 41.25, 0.005), (82.0, 0.12, 0.015), "NANI_Garis_Aspal")
    # Side concrete curb sidewalks flanking tower (joining cleanly with East service road curb!)
    g01.lempeng(persegi(-27.0, -35.8, -22.5, 33.8), -0.04, 0.04, "NANI_Beton_Coping")
    g01.lempeng(persegi(22.5, -35.8, 27.0, 33.8), -0.04, 0.04, "NANI_Beton_Coping")

    # ================================================================== 1. ANDESITE PLINTH, DRIVEWAY DECK & RAMPS (02_Plinth)
    g02.balok((-HW - 0.25, -HD, 0.0), (HW + 0.25, HD + 0.10, Z_DECK), "NANI_Andesit")
    g02.balok((-22.8, -31.8, 0.0), (22.8, -HD, Z_DECK - 0.04), "NANI_Andesit")
    g02.lempeng(persegi(-22.5, -31.55, 22.5, -HD), Z_DECK - 0.04, Z_DECK, "NANI_Aspal")
    # Subtle worn lane guide lines on drop-off driveway deck
    g09.kotak((0.0, -31.18, Z_DECK + 0.006), (31.0, 0.12, 0.012), "NANI_Garis_Aspal")
    for dx_d in np.arange(-14.0, 15.0, 3.6):
        g09.kotak((dx_d, -29.80, Z_DECK + 0.006), (1.8, 0.10, 0.012), "NANI_Garis_Aspal")
    g02.balok((-22.9, -31.92, Z_DECK - 0.06), (22.9, -31.48, Z_DECK + 0.08), "NANI_Beton_Coping")

    # North & South sloped asphalt vehicle ramps (Y=-36.4, Z=0.0 -> Y=-31.5, Z=1.35) + edge lines + drainage grates!
    for rx0, rx1 in ((-22.5, -16.0), (16.0, 22.5)):
        bm_pts_b = [(rx0, -36.4, 0.0), (rx1, -36.4, 0.0), (rx1, -31.5, 0.0), (rx0, -31.5, 0.0)]
        bm_pts_t = [(rx0, -36.4, 0.03), (rx1, -36.4, 0.03), (rx1, -31.5, Z_DECK), (rx0, -31.5, Z_DECK)]
        g02.bidang(bm_pts_t[0], bm_pts_t[1], bm_pts_t[2], bm_pts_t[3], "NANI_Aspal")
        g02.bidang(bm_pts_b[0], bm_pts_b[3], bm_pts_t[3], bm_pts_t[0], "NANI_Andesit")
        g02.bidang(bm_pts_b[1], bm_pts_t[1], bm_pts_t[2], bm_pts_b[2], "NANI_Andesit")
        # Ramp white edge guide stripes climbing cleanly along slope
        for ex in (rx0 + 0.28, rx1 - 0.28):
            g09.batang((ex, -36.4, 0.042), (ex, -31.5, Z_DECK + 0.012), 0.11, 0.012, "NANI_Garis_Aspal")
        # Recessed cast-iron stormwater drainage grate at bottom of ramp!
        drain_grate(g02, g09, (rx0 + rx1) * 0.5, -36.58, 0.028, 5.60, 0.42, along_x=True)
        for wx in (rx0 - 0.18, rx1 + 0.18):
            p_a = (wx, -36.4, 0.28)
            p_b = (wx, -31.5, Z_DECK + 0.34)
            g02.batang(p_a, p_b, 0.36, 0.42, "NANI_Andesit")
            g02.batang((wx, -36.4, 0.49), (wx, -31.5, Z_DECK + 0.56), 0.42, 0.08, "NANI_Beton_Coping")

    railing_stainless(g09, -15.8, -31.70, -4.6, -31.70, Z_DECK + 0.08, h=0.92, post_step=1.85)
    railing_stainless(g09, 4.6, -31.70, 15.8, -31.70, Z_DECK + 0.08, h=0.92, post_step=1.85)

    # ================================================================== 2. CENTRAL GRAND GRANITE STEPS, TACTILE NOSING & URNS
    g02.lempeng(persegi(-5.4, -27.20, 5.4, -HD), Z_DECK, Z_L1, "NANI_Granit_Tangga")
    # Hex marble apron transition flush inside upper grand landing right before lobby doors
    g02.lempeng(persegi(-2.50, -27.18, 2.50, -HD), Z_L1 - 0.02, Z_L1 + 0.006, "NANI_Marmer_Lobby_Hex")
    h_step = (Z_L1 - Z_DECK) / 6.0
    tangga(g02, (0.0, -29.24, Z_DECK), (0, 1), 10.6, 6, "NANI_Granit_Tangga", tanjak=h_step, injak=0.34)
    # Yellow stainless tactile stair nosing strips along all 6 steps + top/bottom warning bars!
    for si in range(6):
        sy_n = -29.24 + si * 0.34 + 0.04
        sz_n = Z_DECK + (si + 1) * h_step + 0.004
        g09.kotak((0.0, sy_n, sz_n), (10.50, 0.065, 0.010), "NANI_Taktil_Kuning")
    g09.kotak((0.0, -29.42, Z_DECK + 0.008), (10.50, 0.24, 0.010), "NANI_Taktil_Kuning")
    g09.kotak((0.0, -27.08, Z_L1 + 0.008), (10.50, 0.24, 0.010), "NANI_Taktil_Kuning")

    for sx in (-5.58, 5.58):
        g02.balok((sx - 0.28, -29.55, Z_DECK), (sx + 0.28, -HD, Z_L1 + 0.14), "NANI_Andesit")
        g02.balok((sx - 0.32, -29.60, Z_L1 + 0.14), (sx + 0.32, -HD, Z_L1 + 0.22), "NANI_Beton_Coping")
    for ux, uy, uz, usc, sd in [
        (-5.58, -29.35, Z_L1 + 0.22, 0.85, 11),
        (5.58, -29.35, Z_L1 + 0.22, 0.85, 22),
        (-22.2, -31.55, Z_DECK + 0.08, 1.15, 33),
        (22.2, -31.55, Z_DECK + 0.08, 1.15, 44),
        (-16.1, -31.55, Z_DECK + 0.08, 0.92, 55),
        (16.1, -31.55, Z_DECK + 0.08, 0.92, 66),
    ]:
        pot_urn_bougainvillea(g02, g11_semak, ux, uy, uz, scale=usc, seed=sd)

    # ================================================================== 3. CANTILEVERED DROP-OFF CANOPY + 4 TURNBUCKLE TIE-RODS (06)
    cy0, cy1 = -31.30, -HD
    cz0, cz1 = 6.20, 6.62
    g06.balok((-5.60, cy0, cz0), (5.60, cy1, cz1 - 0.06), "NANI_Kanopi_Gelap")
    g06.balok((-5.64, cy0 - 0.03, cz0 + 0.21), (5.64, cy1, cz0 + 0.26), "NANI_Kusen_Gelap")
    g06.balok((-5.62, cy0 - 0.01, cz1 - 0.06), (5.62, cy1, cz1), "NANI_Kanopi_Silver")
    for lx in (-4.1, -1.4, 1.4, 4.1):
        for ly in (-29.8, -27.9):
            g06.silinder((lx, ly, cz0 - 0.025), (lx, ly, cz0 + 0.01), 0.14, "NANI_LED_Warm", 14)

    # EXACT preserved 4 diagonal tie-rod anchors + machined central turnbuckle sleeves + stainless clevis pins!
    tie_pairs = [
        ((-3.30, -30.50, cz1), (-2.95, -HD - 0.06, 9.10)),
        ((-1.60, -30.50, cz1), (-1.305, -HD - 0.20, 9.10)),
        ((1.60, -30.50, cz1), (1.305, -HD - 0.20, 9.10)),
        ((3.30, -30.50, cz1), (2.95, -HD - 0.06, 9.10)),
    ]
    for p_bot, p_top in tie_pairs:
        pb_v, pt_v = Vector(p_bot), Vector(p_top)
        g06.silinder(p_bot, p_top, 0.044, "NANI_Chrome", 12)
        # Machined central turnbuckle sleeve + twin locking jam-nuts at t = 0.36 along rod
        t_tb0, t_tb1 = pb_v.lerp(pt_v, 0.30), pb_v.lerp(pt_v, 0.42)
        g06.silinder(tuple(t_tb0), tuple(t_tb1), 0.066, "NANI_Logam_Silver", 6)
        g09.silinder(tuple(pb_v.lerp(pt_v, 0.285)), tuple(t_tb0), 0.056, "NANI_Chrome", 6)
        g09.silinder(tuple(t_tb1), tuple(pb_v.lerp(pt_v, 0.435)), 0.056, "NANI_Chrome", 6)
        # Lower bolted steel clevis gusset bracket + protruding stainless clevis pin
        g06.kotak((p_bot[0], p_bot[1], p_bot[2] + 0.04), (0.28, 0.34, 0.08), "NANI_Metal_Gelap_Teks")
        g06.kotak((p_bot[0], p_bot[1] + 0.02, p_bot[2] + 0.16), (0.06, 0.24, 0.22), "NANI_Logam_Silver")
        g09.silinder((p_bot[0] - 0.08, p_bot[1] + 0.02, p_bot[2] + 0.18), (p_bot[0] + 0.08, p_bot[1] + 0.02, p_bot[2] + 0.18), 0.028, "NANI_Chrome", 10)
        # Upper bolted gusset plate + protruding stainless clevis pin embedded solidly into pier / blue fin face
        g06.kotak((p_top[0], p_top[1] + 0.01, p_top[2]), (0.28, 0.14, 0.34), "NANI_Metal_Gelap_Teks")
        g06.kotak((p_top[0], p_top[1] - 0.09, p_top[2]), (0.06, 0.22, 0.22), "NANI_Logam_Silver")
        g09.silinder((p_top[0] - 0.08, p_top[1] - 0.10, p_top[2]), (p_top[0] + 0.08, p_top[1] - 0.10, p_top[2]), 0.028, "NANI_Chrome", 10)

    # ================================================================== 4. TWO-TIER LAYERED TROPICAL HEDGE PLANTERS (02 masonry + 11 foliage)
    for px0, px1, sd in ((-15.9, -4.6, 210), (4.6, 15.9, 220)):
        g02.balok((px0, -33.8, 0.0), (px1, -31.8, Z_DECK), "NANI_Andesit")
        g02.balok((px0 - 0.05, -33.86, Z_DECK - 0.04), (px1 + 0.05, -33.66, Z_DECK + 0.06), "NANI_Beton_Coping")
        hedge_bar(g11_semak, px0 + 0.45, -33.30, px1 - 0.45, -32.25, Z_DECK, h=0.66, w=0.88, seed=sd, layered_tropical=True)
    g02.balok((-4.6, -33.8, 0.0), (4.6, -31.8, Z_DECK), "NANI_Andesit")
    g02.balok((-4.65, -33.86, Z_DECK - 0.04), (4.65, -31.76, Z_DECK + 0.06), "NANI_Beton_Coping")
    g02.lempeng(persegi(-4.5, -33.7, 4.5, -31.85), Z_DECK, Z_DECK + 0.07, "NANI_Granit_Tangga")

    for px0, px1, sd in ((-15.9, -7.85, 230), (7.85, 15.9, 240)):
        g02.balok((px0, -35.8, 0.0), (px1, -33.8, 0.72), "NANI_Andesit")
        g02.balok((px0 - 0.05, -35.86, 0.68), (px1 + 0.05, -35.66, 0.78), "NANI_Beton_Coping")
        hedge_bar(g11_semak, px0 + 0.40, -35.30, px1 - 0.40, -34.25, 0.72, h=0.60, w=0.86, seed=sd, layered_tropical=True)
    # Dense realistic crimson-coral bougainvillea & ixora accents flanking monument wall!
    for sx, sd_f in ((-13.8, 101), (-11.2, 102), (-9.0, 103), (9.0, 104), (11.2, 105), (13.8, 106)):
        semak_daun_3d(g11_semak, (sx, -34.85, 1.24), 0.76, 0.56, 0.52,
                      "NANI_Bougainvillea", "NANI_Bougainvillea_2", "NANI_Bougainvillea_3", n_cards=28, seed=sd_f)

    # ================================================================== 5. 3 SILVER FLAGPOLES + ANIMATED 3D FLAGS (10_Bendera_3_Animasi_3D)
    flag_specs = [
        (-2.80, 11.40, 1.85, 1.22,
         [(0.0, 0.34, 0.0, 1.0, "#184285"), (0.34, 0.67, 0.0, 1.0, "#f2be1a"), (0.67, 1.0, 0.0, 1.0, "#184285")],
         "Bendera_UNAIR", 0.3),
        (0.00, 12.20, 2.15, 1.42,
         [(0.0, 1.0, 0.5, 1.0, "#cc1c1c"), (0.0, 1.0, 0.0, 0.5, "#f5f5f2")],
         "Bendera_MerahPutih", 2.0),
        (2.80, 11.40, 1.85, 1.22,
         [(0.0, 1.0, 0.66, 1.0, "#6f2da8"), (0.0, 1.0, 0.33, 0.66, "#1e4d98"), (0.0, 1.0, 0.0, 0.33, "#f2be1a")],
         "Bendera_Farmasi", 3.8),
    ]
    for fx, z_top, fw, fh, stripes, fname, ph in flag_specs:
        fy = -32.65
        g10_poles.kotak((fx, fy, Z_DECK + 0.11), (0.42, 0.42, 0.08), "NANI_Metal_Gelap_Teks")
        g10_poles.silinder((fx, fy, Z_DECK + 0.14), (fx, fy, Z_DECK + 0.32), 0.14, "NANI_Chrome", 14)
        g10_poles.silinder((fx, fy, Z_DECK + 0.30), (fx, fy, z_top), 0.085, "NANI_Chrome", 16, 0.036)
        g10_poles.bola((fx, fy, z_top + 0.08), 0.085, "NANI_Emas_Bezel", 12, 10)
        flag_specs_out.append((fname, (fx, fy, z_top - 0.10), fw, fh, stripes, ph))

    # ================================================================== 6. CONCRETE MONUMENT SIGNAGE WALL (02 masonry + 06 signage/emblem + 09 micro)
    g02.balok((-7.85, -34.96, 0.00), (7.85, -34.24, 0.72), "NANI_Andesit")
    g02.balok((-7.90, -35.02, 0.68), (7.90, -34.18, 0.76), "NANI_Beton_Coping")
    # Hidden warm linear LED wall-washer uplights tucked along stone coping shelf!
    for ux0, ux1 in ((-7.45, -1.15), (-0.85, 0.85), (1.15, 7.45)):
        g09.balok((ux0, -34.98, 0.76), (ux1, -34.90, 0.805), "NANI_Kusen_Gelap")
        g09.balok((ux0 + 0.08, -34.965, 0.80), (ux1 - 0.08, -34.915, 0.818), "NANI_LED_Warm")

    # Left Panel: concrete frame + horizontal cast-concrete reveal grooves + Royal Blue plate + standoff 3D text!
    g02.balok((-7.60, -34.82, 0.72), (-1.00, -34.38, 2.55), "NANI_Beton_Monumen")
    for z_grv in (0.94, 1.24, 2.45):
        g09.balok((-7.59, -34.835, z_grv - 0.012), (-1.01, -34.812, z_grv + 0.012), "NANI_Kusen_Gelap")
    g02.balok((-7.38, -34.835, 1.38), (-1.22, -34.76, 2.38), "NANI_Biru_Solid")
    m_sign_l = Muka(g06, DETAIL, (-7.60, -34.82), (-1.00, -34.82), 0.0)
    m_sign_l.tulis("GEDUNG NANI", 3.30, 1.88, 0.58, "NANI_Sign_Silver", tebal=0.065, n=0.042, lebar_maks=5.55, tebal_huruf=0.010)
    m_sign_l.tulis("FAKULTAS FARMASI", 3.30, 1.06, 0.30, "NANI_Metal_Gelap_Teks", tebal=0.048, n=0.036, lebar_maks=5.35, tebal_huruf=0.007)
    # Stainless standoff pins behind lettering
    for px_s in np.linspace(-6.60, -1.95, 11):
        g09.silinder((float(px_s), -34.88, 1.88), (float(px_s), -34.82, 1.88), 0.012, "NANI_Chrome", 6)
    for px_s in np.linspace(-6.45, -2.10, 10):
        g09.silinder((float(px_s), -34.86, 1.06), (float(px_s), -34.81, 1.06), 0.009, "NANI_Chrome", 6)

    # Center Vertical Bi-Color Emblem Pillar w/ BEVELED stepped gold-and-navy medallion ring!
    g02.balok((-1.00, -34.90, 0.72), (-0.60, -34.30, 3.25), "NANI_Biru_Solid")
    g02.balok((-0.60, -34.90, 0.72), (1.00, -34.30, 3.25), "NANI_ACP_Putih")
    g02.balok((-1.04, -34.94, 3.23), (1.04, -34.26, 3.30), "NANI_Beton_Coping")
    emblem_specs.append(("Emblem_Monumen_UNAIR", (0.20, -34.91, 2.12), 0.62, TEX_DIR / "emblem_unair_circle.png",
                         dict(rim_width=0.060, rim_depth=0.030, beveled_ring=True)))

    # Right Panel: cast concrete reveal grooves neatly between text lines + standoff bulleted lab lines!
    g02.balok((1.00, -34.82, 0.72), (7.60, -34.38, 2.55), "NANI_Beton_Monumen")
    g02.balok((1.00, -34.84, 0.72), (7.60, -34.80, 0.84), "NANI_Biru_Solid")
    for z_grv in (0.94, 1.375, 1.845, 2.34):
        g09.balok((1.01, -34.835, z_grv - 0.012), (7.59, -34.812, z_grv + 0.012), "NANI_Kusen_Gelap")
    m_sign_r = Muka(g06, DETAIL, (1.00, -34.82), (7.60, -34.82), 0.0)
    lab_lines = [
        (2.08, "LABORATORIUM MULTI-PURPOSE", 0.185),
        (1.61, "PUI-PT SKIN AND COSMETIC TECHNOLOGY (SCT)", 0.148),
        (1.14, "AIRLANGGA HEALTH PROMOTION CENTER (AHPC)", 0.148),
    ]
    for z_ln, txt, h_ln in lab_lines:
        g06.silinder((1.28, -34.888, z_ln), (1.28, -34.835, z_ln), 0.052, "NANI_Sign_Silver", 12)
        g09.silinder((1.28, -34.84, z_ln), (1.28, -34.81, z_ln), 0.010, "NANI_Chrome", 6)
        tulis_kiri(m_sign_r, txt, 0.44, z_ln, h_ln, "NANI_Sign_Silver", tebal=0.048, n=0.032, lebar_maks=6.00, tebal_huruf=0.011)
        for px_s in np.linspace(1.65, 6.85, 8):
            g09.silinder((float(px_s), -34.86, z_ln), (float(px_s), -34.815, z_ln), 0.008, "NANI_Chrome", 6)

    g02.balok((-7.64, -34.86, 2.55), (-1.00, -34.34, 2.61), "NANI_Beton_Coping")
    g02.balok((1.00, -34.86, 2.55), (7.64, -34.34, 2.61), "NANI_Beton_Coping")

    # ================================================================== 7. HOLLOW GUARDHOUSES W/ INTERIORS, SPLIT-AC, BOOM BARRIERS, NO ENTRY (01_Tapak) & 2 UNAIR E-BIKES (12)
    for gx, gy, is_south in ((-20.9, -38.4, False), (20.9, -38.4, True)):
        # Andesite skirt base & flat overhanging white concrete roof slab
        g01.balok((gx - 1.70, gy - 1.70, 0.0), (gx + 1.70, gy + 1.70, 0.80), "NANI_Andesit")
        g01.balok((gx - 2.10, gy - 2.10, 2.92), (gx + 2.10, gy + 2.10, 3.16), "NANI_ACP_Putih")
        g01.balok((gx - 2.12, gy - 2.12, 2.86), (gx + 2.12, gy + 2.12, 2.92), "NANI_Beton_Coping")
        # Floor inside guardhouse + warm ceiling downlight
        g01.balok((gx - 1.54, gy - 1.54, 0.10), (gx + 1.54, gy + 1.54, 0.82), "NANI_Granit_Tangga")
        g01_ns.silinder((gx, gy, 2.82), (gx, gy, 2.86), 0.18, "NANI_LED_Warm", 12)
        # Interior security desk, monitor & chair visible clearly through window!
        g01_ns.balok((gx - 0.90, gy - 1.45, 0.82), (gx + 0.90, gy - 0.88, 1.52), "NANI_Resepsionis_Kayu")
        g01_ns.kotak((gx - 0.25, gy - 1.15, 1.72), (0.48, 0.04, 0.30), "NANI_Bollard_Hitam")
        g01_ns.silinder((gx + 0.32, gy - 0.55, 0.82), (gx + 0.32, gy - 0.55, 1.24), 0.045, "NANI_Kusen_Gelap", 8)
        g01_ns.kotak((gx + 0.32, gy - 0.55, 1.26), (0.46, 0.44, 0.06), "NANI_Bollard_Hitam")
        g01_ns.kotak((gx + 0.32, gy - 0.35, 1.58), (0.42, 0.06, 0.48), "NANI_Bollard_Hitam")

        t_w = 0.16
        # Hollow plaster walls with TRUE open window cutout so interior reads vividly!
        if is_south:
            # Back (+Y), Right (+X), Front (-Y) solid walls
            g01.balok((gx - 1.66, gy + 1.66 - t_w, 0.80), (gx + 1.66, gy + 1.66, 2.92), "NANI_Putih_Plaster")
            g01.balok((gx + 1.66 - t_w, gy - 1.66, 0.80), (gx + 1.66, gy + 1.66, 2.92), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy - 1.66, 0.80), (gx + 1.66, gy - 1.66 + t_w, 2.92), "NANI_Putih_Plaster")
            # Left (-X) wall split around sliding window opening (Y in [gy-0.78, gy+0.78], Z in [1.05, 2.22])
            g01.balok((gx - 1.66, gy - 1.66, 0.80), (gx - 1.66 + t_w, gy + 1.66, 1.05), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy - 1.66, 2.22), (gx - 1.66 + t_w, gy + 1.66, 2.92), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy - 1.66, 1.05), (gx - 1.66 + t_w, gy - 0.78, 2.22), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy + 0.78, 1.05), (gx - 1.66 + t_w, gy + 1.66, 2.22), "NANI_Putih_Plaster")
            # Clear sliding aluminum window on -X side
            g01.balok((gx - 1.62, gy - 0.78, 1.05), (gx - 1.59, gy + 0.78, 2.22), "NANI_Kaca_Lobby")
            g01.balok((gx - 1.66, gy - 0.03, 1.05), (gx - 1.57, gy + 0.03, 2.22), "NANI_Kusen_Gelap")
            # UNAIR Royal Blue front door on -Y face
            g01.balok((gx - 0.50, gy - 1.742, 0.14), (gx + 0.50, gy - 1.66, 2.28), "NANI_Biru_Solid")
            g01.balok((gx - 0.57, gy - 1.755, 0.12), (gx - 0.48, gy - 1.65, 2.34), "NANI_Kusen_Putih")
            g01.balok((gx + 0.48, gy - 1.755, 0.12), (gx + 0.57, gy - 1.65, 2.34), "NANI_Kusen_Putih")
            g01.balok((gx - 0.57, gy - 1.755, 2.26), (gx + 0.57, gy - 1.65, 2.34), "NANI_Kusen_Putih")
            g01.balok((gx - 0.30, gy - 1.754, 1.40), (gx + 0.30, gy - 1.735, 2.02), "NANI_Kaca_Ribbon")
            g01.silinder((gx + 0.36, gy - 1.795, 1.05), (gx + 0.36, gy - 1.740, 1.05), 0.032, "NANI_Sign_Silver", 10)
            # Side-mounted split-AC outdoor condenser unit on outer +X wall w/ conduit!
            ac_x, ac_sgn = gx + 1.88, 1
        else:
            # Back (+Y), Left (-X), Right (+X) solid walls
            g01.balok((gx - 1.66, gy + 1.66 - t_w, 0.80), (gx + 1.66, gy + 1.66, 2.92), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy - 1.66, 0.80), (gx - 1.66 + t_w, gy + 1.66, 2.92), "NANI_Putih_Plaster")
            g01.balok((gx + 1.66 - t_w, gy - 1.66, 0.80), (gx + 1.66, gy + 1.66, 2.92), "NANI_Putih_Plaster")
            # Front (-Y) wall split around sliding window opening (X in [gx-0.90, gx+0.90], Z in [1.05, 2.22])
            g01.balok((gx - 1.66, gy - 1.66, 0.80), (gx + 1.66, gy - 1.66 + t_w, 1.05), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy - 1.66, 2.22), (gx + 1.66, gy - 1.66 + t_w, 2.92), "NANI_Putih_Plaster")
            g01.balok((gx - 1.66, gy - 1.66, 1.05), (gx - 0.90, gy - 1.66 + t_w, 2.22), "NANI_Putih_Plaster")
            g01.balok((gx + 0.90, gy - 1.66, 1.05), (gx + 1.66, gy - 1.66 + t_w, 2.22), "NANI_Putih_Plaster")
            g01.balok((gx - 0.90, gy - 1.62, 1.05), (gx + 0.90, gy - 1.59, 2.22), "NANI_Kaca_Lobby")
            g01.balok((gx - 0.03, gy - 1.66, 1.05), (gx + 0.03, gy - 1.57, 2.22), "NANI_Kusen_Gelap")
            g01.balok((gx + 1.66, gy - 0.45, 0.14), (gx + 1.745, gy + 0.45, 2.22), "NANI_ACP_Abu_Gelap")
            ac_x, ac_sgn = gx - 1.88, -1

        # Split-AC outdoor unit w/ wall brackets, circular fan shroud & PVC conduit piping!
        g01.kotak((ac_x, gy + 0.25, 1.85), (0.32, 0.78, 0.56), "NANI_AC_Body")
        g01_ns.silinder((ac_x + ac_sgn * 0.16, gy + 0.15, 1.85), (ac_x + ac_sgn * 0.185, gy + 0.15, 1.85), 0.21, "NANI_AC_Fan", 14)
        g01_ns.batang((gx + ac_sgn * 1.66, gy - 0.05, 1.56), (ac_x, gy - 0.05, 1.56), 0.04, 0.04, "NANI_Galvanis")
        g01_ns.batang((gx + ac_sgn * 1.66, gy + 0.55, 1.56), (ac_x, gy + 0.55, 1.56), 0.04, 0.04, "NANI_Galvanis")
        g01_ns.pipa([(ac_x - ac_sgn * 0.08, gy + 0.65, 1.72), (ac_x - ac_sgn * 0.08, gy + 0.78, 1.72),
                     (gx + ac_sgn * 1.70, gy + 0.78, 0.85)], 0.025, "NANI_ACP_Putih", 6, ujung=True)

    # Boom barriers (palang parkir), yellow/black safety bollards & red circular NO ENTRY traffic signs!
    _boom_barrier_ramp(g01, g01_ns, -15.65, -36.65, 0.02, dir_x=-1.0, raise_deg=32.0)
    _boom_barrier_ramp(g01, g01_ns, 15.65, -36.65, 0.02, dir_x=1.0, raise_deg=32.0)
    for bx_b in (-22.75, -15.65, 15.65, 22.75):
        _bollard_kuning_hitam(g01, bx_b, -37.25, 0.02)
    _rambu_no_entry(g01, g01_ns, -22.85, -35.85, 0.02)
    _rambu_no_entry(g01, g01_ns, 22.85, -35.85, 0.02)

    # 2 Iconic Yellow UNAIR Electric Bikes parked neatly near NANI's North ramp / forecourt side (12_Perabot!)
    buat_sepeda_listrik_unair(g12_bikes, g12_bikes_ns, -12.5, -37.25, 0.02, rot_deg=-22.0)
    buat_sepeda_listrik_unair(g12_bikes, g12_bikes_ns, -13.85, -37.35, 0.02, rot_deg=-16.0)

    # ================================================================== 8. FORECOURT APRON, CURBS, GRATES & BOULEVARD (01_Tapak)
    g01.lempeng(persegi(-28.0, -42.0, 28.0, -35.8), -0.04, 0.02, "NANI_Paving_Herringbone")
    for ax0, ax1 in ((-22.5, -16.0), (16.0, 22.5)):
        g01.lempeng(persegi(ax0, -41.6, ax1, -36.3), 0.00, 0.028, "NANI_Aspal")
    g01.lempeng(persegi(-27.5, -41.45, 27.5, -41.10), 0.015, 0.032, "NANI_Kuning_Kerb")

    curb_mats = ("NANI_Biru_Solid", "NANI_Kuning_Kerb", "NANI_Putih_Kerb")
    blk_w = 0.65
    n_blk = int(60.0 / blk_w)
    for bi in range(n_blk):
        bx0 = -30.0 + bi * blk_w
        cm = curb_mats[bi % 3]
        g01.balok((bx0, -42.18, -0.04), (bx0 + blk_w - 0.01, -41.88, 0.16), cm)
        g01.balok((bx0, -56.62, -0.04), (bx0 + blk_w - 0.01, -56.32, 0.16), cm)

    g01.lempeng(persegi(-32.0, -56.4, 32.0, -42.1), -0.05, 0.00, "NANI_Paving_Boulevard")
    # Recessed cast-iron stormwater grates along boulevard curbs
    for gx_d in (-15.0, -5.0, 5.0, 15.0):
        drain_grate(g01, g01_ns, gx_d, -42.34, 0.006, 0.90, 0.34, along_x=True)
    for gx_d in (-12.0, 0.0, 12.0):
        drain_grate(g01, g01_ns, gx_d, -56.16, 0.006, 0.90, 0.34, along_x=True)

    g01.balok((-30.0, -50.35, -0.02), (30.0, -48.15, 0.14), "NANI_Beton_Coping")
    g01.lempeng(persegi(-29.7, -50.10, 29.7, -48.40), 0.02, 0.16, "NANI_Rumput")
    for dx_tile in np.arange(-28.5, 29.0, 1.55):
        g01.kotak((dx_tile, -49.25, 0.175), (0.86, 0.86, 0.03), "NANI_Putih_Kerb", R=(0, 0, 45))
        g01.kotak((dx_tile, -49.25, 0.184), (0.48, 0.48, 0.025), "NANI_Paving_Boulevard", R=(0, 0, 45))

    for lx in (-22.0, -11.0, 0.0, 11.0, 22.0):
        lampu_boulevard_kembar(g01, g01_ns, lx, -49.25, 0.16)

    # ================================================================== 9. BOULEVARD COVERED PEDESTRIAN WALKWAY (01_Tapak)
    g01.lempeng(persegi(-26.0, -61.5, 26.0, -56.5), -0.04, 0.12, "NANI_Granit_Tangga")
    pier_xs = np.linspace(-22.0, 22.0, 9)
    for px in pier_xs:
        for py in (-57.15, -59.85):
            g01.balok((px - 0.30, py - 0.30, 0.12), (px + 0.30, py + 0.30, 2.75), "NANI_Andesit")
            for bz in (2.12, 2.44):
                g01.balok((px - 0.315, py - 0.315, bz), (px + 0.315, py + 0.315, bz + 0.12), "NANI_Beton_Coping")
            g01.balok((px - 0.34, py - 0.34, 2.75), (px + 0.34, py + 0.34, 2.95), "NANI_Beton_Coping")
            # Visible bolted steel gusset plates + hex bolt heads!
            g01.kotak((px, py, 3.20), (0.14, 0.28, 0.52), "NANI_Metal_Gelap_Teks")
            g01.kotak((px, py, 2.97), (0.34, 0.34, 0.04), "NANI_Metal_Gelap_Teks")
            for sgn_b in (-0.085, 0.085):
                for bz_b in (3.08, 3.30):
                    for by_b in (-0.08, 0.08):
                        g01_ns.silinder((px + sgn_b, py + by_b, bz_b), (px + sgn_b * 1.18, py + by_b, bz_b), 0.016, "NANI_Chrome", 6)
        g01.balok((px - 0.09, -59.95, 3.18), (px + 0.09, -57.05, 3.46), "NANI_ACP_Putih")
        g01.batang((px, -59.75, 2.92), (px, -58.50, 3.30), 0.06, 0.06, "NANI_Metal_Gelap_Teks")
        g01.batang((px, -57.25, 2.92), (px, -58.50, 3.30), 0.06, 0.06, "NANI_Metal_Gelap_Teks")

    g01.balok((-24.0, -60.20, 3.16), (24.0, -59.55, 3.36), "NANI_ACP_Putih")
    g01.balok((-24.0, -57.45, 3.34), (24.0, -56.80, 3.54), "NANI_ACP_Putih")
    p_rw = [(-24.3, -60.6, 3.22), (24.3, -60.6, 3.22), (24.3, -56.3, 3.74), (-24.3, -56.3, 3.74)]
    p_rb = [(-24.3, -60.6, 3.12), (24.3, -60.6, 3.12), (24.3, -56.3, 3.64), (-24.3, -56.3, 3.64)]
    g01.bidang(p_rw[0], p_rw[1], p_rw[2], p_rw[3], "NANI_Corrugated_Roof")
    g01.bidang(p_rb[0], p_rb[3], p_rb[2], p_rb[1], "NANI_Putih_Plaster")
    for rx_s in pier_xs:
        g01.batang((rx_s, -60.55, 3.25), (rx_s, -56.35, 3.77), 0.10, 0.06, "NANI_Kusen_Gelap")
    g01.batang((-24.3, -60.6, 3.18), (24.3, -60.6, 3.18), 0.14, 0.18, "NANI_Kusen_Gelap")
    g01.batang((-24.3, -56.3, 3.70), (24.3, -56.3, 3.70), 0.14, 0.18, "NANI_Kusen_Gelap")
    # Recessed coffered white ceiling bays with warm glowing circular downlights + dark trim rings!
    for bi in range(len(pier_xs) - 1):
        cx_bay = float((pier_xs[bi] + pier_xs[bi + 1]) * 0.5)
        bw_c = float(pier_xs[bi + 1] - pier_xs[bi]) - 0.55
        g01_ns.balok((cx_bay - bw_c * 0.5, -59.52, 3.24), (cx_bay + bw_c * 0.5, -59.40, 3.31), "NANI_ACP_Putih")
        g01_ns.balok((cx_bay - bw_c * 0.5, -57.60, 3.44), (cx_bay + bw_c * 0.5, -57.48, 3.51), "NANI_ACP_Putih")
        g01_ns.silinder((cx_bay, -58.50, 3.34), (cx_bay, -58.50, 3.40), 0.19, "NANI_Kusen_Gelap", 14)
        g01_ns.silinder((cx_bay, -58.50, 3.33), (cx_bay, -58.50, 3.38), 0.14, "NANI_LED_Warm", 14)


# ------------------------------------------------------------------ Master Assembly (12 Numbered Modular Parts + 5 Outliner Collections)
def build_gedung_nani():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    daftar_material_nani()

    root_coll = bpy.context.scene.collection
    akar = akar_bangunan("Gedung_NANI_Farmasi", lantai=10, tinggi_lantai=H_TYP)

    c_tapak = _new_coll("NANI_01_Tapak", root_coll)
    c_plinth = _new_coll("NANI_02_Plinth_Menara", root_coll)
    c_atap = _new_coll("NANI_03_Atap_Sayap_Kanopi", root_coll)
    c_det = _new_coll("NANI_04_Interior_MEP_Detail", root_coll)
    c_veg = _new_coll("NANI_05_Vegetasi_Perabot", root_coll)

    # Dedicated Geo accumulators for clean 12-part masterplan-ready modularization
    g01, g01_ns = Geo(), Geo()
    g02 = Geo()
    g03 = Geo()
    g04, g04_ns = Geo(), Geo()
    g05, g05_ns = Geo(), Geo()
    g06 = Geo()
    g07 = Geo()
    g08, g08_ns = Geo(), Geo()
    g09 = Geo()
    g10_poles = Geo()
    g11_semak = Geo()
    g12_bikes, g12_bikes_ns = Geo(), Geo()
    emblem_specs = []
    flag_specs_out = []

    build_west_front(g03, g06, g07, g09, emblem_specs)
    build_north_south_sides(g03, g07, g09)
    build_east_rear(g03, g07, g09)
    build_east_podium_wing(g05, g05_ns, g09)
    build_rooftop(g03, g04, g04_ns, g08, g08_ns)
    build_forecourt_boulevard_walkway(
        g01, g01_ns, g02, g06, g09,
        g10_poles, g11_semak, g12_bikes, g12_bikes_ns,
        emblem_specs, flag_specs_out,
    )

    # ---- 01..09 Architectural Mesh Parts
    p01 = _make_part("01_Tapak_Jalan_Boulevard_PosJaga", g01, akar, c_tapak, shadow=True)
    _make_part("01b_Tapak_Mikro_NoShadow", g01_ns, p01, c_tapak, shadow=False)

    _make_part("02_Plinth_Ramp_Monumen_NANI", g02, akar, c_plinth, shadow=True)
    _make_part("03_Menara_10L_Fasad_Jendela", g03, akar, c_plinth, shadow=True)

    p04 = _make_part("04_Atap_Louver3D_Piramida_Kaca", g04, akar, c_atap, shadow=True)
    _make_part("04b_Louver3D_SpaceTruss_NoShadow", g04_ns, p04, c_atap, shadow=False)

    p05 = _make_part("05_Sayap_Podium_Timur_Skylight", g05, akar, c_atap, shadow=True)
    _make_part("05b_Sayap_Timur_Mikro_NoShadow", g05_ns, p05, c_atap, shadow=False)

    p06 = _make_part("06_Kanopi_Signage_Emblem_UNAIR", g06, akar, c_atap, shadow=True)
    for ename, ecenter, erad, epath, ekw in emblem_specs:
        buat_emblem_lingkaran(ename, p06, ecenter, erad, epath, coll=c_atap, **ekw)

    _make_part("07_Interior_Lobi_Lab_Terlihat", g07, akar, c_det, shadow=True)

    p08 = _make_part("08_MEP_70AC_Tangga_AirFeel", g08, akar, c_det, shadow=True)
    _make_part("08b_MEP_Mikro_NoShadow", g08_ns, p08, c_det, shadow=False)

    _make_part("09_Detail_Mikro_Railing_Awning_NoShadow", g09, akar, c_det, shadow=False)

    # ---- 10. 3 Animated Waving 3D Flags + Tapered Poles (100% preserving all 3 Shape Key Actions!)
    p10 = bpy.data.objects.new("10_Bendera_3_Animasi_3D", None)
    p10.parent = akar
    c_veg.objects.link(p10)
    _make_part("10a_Tiang_Bendera_3", g10_poles, p10, c_veg, shadow=True)
    for fname, forigin, fw, fh, fstripes, fph in flag_specs_out:
        buat_kain_bendera_3d(fname, p10, forigin, fw, fh, fstripes, phase=fph, droop=0.62, coll=c_veg)

    # ---- 11. Vegetation (Planter Hedges/Bougainvillea + Optimized pohon_peneduh DECIMATE 0.30 + Royal Palms)
    p11 = bpy.data.objects.new("11_Vegetasi_Pohon_Palem_GLBv2", None)
    p11.parent = akar
    c_veg.objects.link(p11)
    _make_part("11a_Semak_Planter_Bougainvillea", g11_semak, p11, c_veg, shadow=False)

    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    palem_glb = GLB_V2_DIR / "alam" / "palem_raja_detail.glb"
    sampah_glb = GLB_V2_DIR / "perabot" / "tempat_sampah_detail.glb"
    bangku_glb = GLB_V2_DIR / "perabot" / "bangku_detail.glb"
    hidran_glb = GLB_V2_DIR / "perabot" / "hidran_detail.glb"

    instance_glb_prop(pohon_glb, p11, c_veg, [
        (-26.8, -36.0, 0.04, 20.0, 0.96),
        (26.8, -36.0, 0.04, 155.0, 0.98),
        (-27.2, -16.0, 0.04, 75.0, 1.05),
        (27.2, -18.0, 0.04, 240.0, 1.02),
        (-27.2, 10.0, 0.04, 130.0, 0.95),
        (27.2, 14.0, 0.04, 300.0, 0.92),
        (-28.5, -55.0, 0.02, 50.0, 0.88),
        (28.5, -55.0, 0.02, 210.0, 0.90),
    ])
    instance_glb_prop(palem_glb, p11, c_veg, [
        (-24.6, -40.8, 0.02, 15.0, 0.92),
        (24.6, -40.8, 0.02, 190.0, 0.94),
        (-25.6, -54.8, 0.02, 85.0, 0.86),
        (25.6, -54.8, 0.02, 260.0, 0.86),
    ])

    # ---- 12. Street Furniture (2 Yellow UNAIR E-Bikes + Benches + Bins + Fire Hydrant)
    p12 = bpy.data.objects.new("12_Perabot_Sepeda_Bangku_Hidran_GLBv2", None)
    p12.parent = akar
    c_veg.objects.link(p12)
    _make_part("12a_Sepeda_Listrik_UNAIR", g12_bikes, p12, c_veg, shadow=True)
    _make_part("12b_Sepeda_Mikro_NoShadow", g12_bikes_ns, p12, c_veg, shadow=False)

    # Logical real-world pedestrian placements along the shaded West covered boulevard walkway
    # (piers at X = -22, -16.5, -11, -5.5, 0, +5.5, +11, +16.5, +22; outer pier line Y = -59.85,
    #  inner pier line Y = -57.15; clear walking corridor Y in [-59.35, -57.45] = 1.90 m wide!):
    # - 2 three-bin sorting sets tucked discreetly along outer walkway edge beside North & South bays,
    #   rot_z=180° so back sits flush against outer curb (Y=-60.0) & openings/labels face INWARD (+Y)!
    #   (ZERO trash bins in vehicle ramp driveways, boom gates, or middle of boulevard!)
    instance_glb_prop(sampah_glb, p12, c_veg, [
        (-18.20, -59.80, 0.12, 180.0, 1.0),
        (18.20, -59.80, 0.12, 180.0, 1.0),
    ])
    # - 4 shaded benches dead-center inside structural bays (Bays 2, 3, 6, 7 — NEVER overlapping piers!),
    #   backrests flush along outer pier line (Y=-59.70), rot_z=0° so seats face +Y toward boulevard & NANI!
    instance_glb_prop(bangku_glb, p12, c_veg, [
        (-13.75, -59.70, 0.12, 0.0, 1.0),
        (-8.25, -59.70, 0.12, 0.0, 1.0),
        (8.25, -59.70, 0.12, 0.0, 1.0),
        (13.75, -59.70, 0.12, 0.0, 1.0),
    ])
    instance_glb_prop(hidran_glb, p12, c_veg, [
        (-15.2, -39.6, 0.02, 0.0, 1.0),
    ])

    bpy.context.view_layer.update()
    top_names = sorted(ch.name for ch in akar.children)
    print(f"[NANI] Top-level named parts under Gedung_NANI_Farmasi ({len(top_names)}): {top_names}")
    assert len(akar.children) == 12, f"Expected 12 top-level parts, got {len(akar.children)}: {top_names}"
    return akar


# ------------------------------------------------------------------ Export & 10-Angle QA Render
def _tambah_horizon_render_only(scene):
    """Add render-only 2000x2000 m muted urban-green/gray horizon ground plane (NEVER exported to GLB/.blend!)."""
    me = bpy.data.meshes.new("Horizon_RenderOnly")
    bm = bmesh.new()
    h = 1000.0
    v0 = bm.verts.new((-h, -h, -0.10))
    v1 = bm.verts.new((h, -h, -0.10))
    v2 = bm.verts.new((h, h, -0.10))
    v3 = bm.verts.new((-h, h, -0.10))
    bm.faces.new((v0, v1, v2, v3))
    bm.to_mesh(me)
    bm.free()

    mat = bpy.data.materials.new("MAT_Horizon_RenderOnly")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 0.035
    ns.inputs["Detail"].default_value = 4.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = _srgb_to_lin("#626d5a")  # muted warm Surabaya urban foliage-green
    mix.inputs["B"].default_value = _srgb_to_lin("#7d7f76")  # muted warm concrete-gray
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    me.materials.append(mat)

    ob = bpy.data.objects.new("Horizon_RenderOnly", me)
    ob.visible_shadow = False
    scene.collection.objects.link(ob)
    return ob


def export_and_render():
    build_gedung_nani()

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 60
    scene.frame_set(16)

    # Stats
    total_v = total_t = total_m = 0
    for ob in scene.objects:
        if ob.type == 'MESH':
            total_m += 1
            total_v += len(ob.data.vertices)
            total_t += sum(max(0, len(p.vertices) - 2) for p in ob.data.polygons)
    print(f"[NANI] Scene stats (export): {total_m} mesh objects, {total_v:,} verts, {total_t:,} tris")

    # Pack all images safety sweep
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    # Save blend & export GLB FIRST (CRITICAL: export_apply=False to preserve 3 waving flag Shape Keys, NO 2000m plane!)
    out_glb = Path(os.environ.get("NANI_OUT", str(OUT_DIR / "gedung_nani_detail.glb")))
    out_blend = out_glb.with_suffix(".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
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
    print(f"[NANI] Exported {out_glb} ({out_glb.stat().st_size / (1024*1024):.2f} MB)")

    # THEN add render-only 2000x2000 m horizon plane & golden-afternoon Surabaya atmosphere!
    _tambah_horizon_render_only(scene)

    render_dir = Path(os.environ.get("NANI_RENDER_DIR", str(OUT_DIR / "renders" / "gedung_nani_v4")))
    render_dir.mkdir(parents=True, exist_ok=True)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -0.38
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    if hasattr(scene.eevee, "shadow_pool_size"):
        try:
            scene.eevee.shadow_pool_size = '1024'
        except Exception:
            pass

    world = bpy.data.worlds.new("Sky_NANI")
    scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.26
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(36)
    sky.sun_rotation = math.radians(132)
    sky.air_density = 1.4
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.6
    elif hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.6
    wnt.links.new(sky.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    # Warm golden-afternoon West-SW sun aligned to ~36 deg elevation illuminating front facade, signage & roof pyramid!
    sun = bpy.data.lights.new("Sun_NANI", type='SUN')
    sun.energy = 3.2
    sun.color = (1.0, 0.90, 0.76)
    sun.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("Sun_NANI", sun)
    sun_o.rotation_euler = (math.radians(54), math.radians(-16), math.radians(34))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam_NANI")
    cam.clip_start = 0.2
    cam.clip_end = 2500.0
    cam_o = bpy.data.objects.new("Cam_NANI", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    pilih = [n for n in os.environ.get("NANI_ONLY", "").split(",") if n]

    def shoot(pos, tgt, name, lens=26.0, ortho_scale=None, roll_rot=None):
        if pilih and name not in pilih:
            return
        if ortho_scale is not None:
            cam.type = 'ORTHO'
            cam.ortho_scale = ortho_scale
        else:
            cam.type = 'PERSP'
            cam.lens = lens
        cam_o.location = Vector(pos)
        if roll_rot is not None:
            cam_o.rotation_euler = roll_rot
        else:
            cam_o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / name)
        bpy.ops.render.render(write_still=True)
        print(f"[NANI] Rendered {name}")

    # 10 Mandatory V3 Arch-Viz QA Views
    shoot((0.0, -90.0, 15.0), (0.0, -14.0, 29.0), "01_front_west_hero.png", lens=18.5)
    shoot((-72.0, -78.0, 58.0), (0.0, -4.0, 29.0), "02_aerial_nw_34.png", lens=26.0)
    shoot((72.0, -80.0, 60.0), (0.0, -6.0, 29.0), "03_aerial_sw_34.png", lens=26.0)
    shoot((60.0, 88.0, 44.0), (2.0, 10.0, 27.0), "04_east_rear_34.png", lens=24.0)
    shoot((-88.0, -2.0, 24.0), (0.0, -2.0, 30.0), "05_north_side.png", lens=22.0)
    shoot((88.0, -4.0, 24.0), (0.0, -2.0, 30.0), "06_south_side.png", lens=22.0)
    # Top-down matching sat_z20_nani.jpg (North UP = -X, East RIGHT = +Y, West LEFT = -Y!)
    shoot((0.0, -9.5, 130.0), (0.0, -9.5, 0.0), "07_topdown_satellite_match.png",
          ortho_scale=108.0, roll_rot=(0.0, 0.0, math.pi * 0.5))
    # Unobstructed closeup framing monument wall, 3 flags, canopy, e-bikes & clear "FAKULTAS FARMASI" lobby sign!
    shoot((4.4, -51.0, 3.90), (-0.2, -33.2, 3.85), "08_closeup_signage_plinth_canopy.png", lens=17.5)
    shoot((-10.0, -74.0, 56.0), (0.0, -16.0, 52.0), "09_closeup_crown_pyramid.png", lens=36.0)
    # 10th view: Pyramid white space-truss + AirFeel mast + AC pipe manifolds + East penthouse safety ladder cage + L11 louver screen!
    shoot((38.0, 14.0, 68.0), (2.5, -5.5, 54.0), "10_closeup_arch_detail.png", lens=24.0)
    # Sudut yang sama dengan foto drone Desember 2025, untuk dibandingkan langsung
    shoot((267.3, -132.4, 27.0), (22.4, -0.5, 43.0), "11_foto_des2025_selatan.png", lens=142.0)


if __name__ == "__main__":
    export_and_render()
