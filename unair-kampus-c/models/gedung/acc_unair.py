r"""
Gedung #4: Airlangga Convention Center (ACC) — Universitas Airlangga Kampus C (MERR-C), Surabaya
Standalone Modular Ultra-Detail 3D Builder (2024–2026 Post-Renovation State) + 12-Angle Visual QA

Seluruh struktur dipecah rapi menjadi 16 bagian bernama (`01_...` s/d `16_...`) di bawah
`ACC_UNAIR_Root` (dan 5 Outliner Collection) agar mudah diverifikasi per bagian di Blender / GLB viewer:

  [ACC_01_Tapak]
    01_Tapak_Jalan_Parkir_Apron
  [ACC_02_Utama_Atap]
    02_Struktur_Pentagon_Utama
    03_Atap_Pentagon_5Sisi
    04_Atap_Medali_UNAIR_5Sisi
    05_Finial_Puncak_5Tingkat
  [ACC_03_Sayap_Perimeter]
    06_Sayap_SE_Paviliun_Utama
    07_Sayap_SE_Lobi_Skylight_Amfiteater
    08_Sayap_Timur_Ekspansi_2024
    09_Sayap_SW_Retail_Kanopi
    10_Sayap_Barat_VIP_Fasad_Chevron
    11_Sayap_Barat_VIP_Kanopi_Signage
  [ACC_04_Interior_MEP_Detail]
    12_Interior_Auditorium_Lobi_Terlihat
    13_MEP_Louver_AC_Tangga_Monyet
    14_Detail_Mikro_Railing_Lampu_NoShadow   (visible_shadow=False)
  [ACC_05_Vegetasi_Perabot]
    15_Vegetasi_Pohon_Semak_GLBv2
    16_Perabot_Bollard_Bangku_Hidran_GLBv2

Koordinat Lokal (1:1 Google Satellite z=20 ©2026 + OSM way 119517918):
  - Origin (0,0,0) = pusat geometris pentagon (masterplan Kampus C: (-234.37, 200.52), rot_z = 0.0°)
  - +Y = Utara, +X = Timur, -Y = Selatan, -X = Barat (Jl. Dr. Ir. H. Soekarno / MERR)
  - Z = 0.00 m muka aspal/parkir; plinth bangunan Z = 0.48 m; lis atap Z = 9.20 m; puncak Z = 28.80 m;
    ujung finial Z = 34.20 m.
"""
import math
import os
import sys
from pathlib import Path
import numpy as np

THIS_FILE = Path(__file__).resolve()
OUT_DIR = THIS_FILE.parent
UNAIR_DIR = THIS_FILE.parents[2]
TEX_DIR = UNAIR_DIR / "textures" / "acc"
REK_TEX_DIR = UNAIR_DIR / "textures" / "rektorat"
REPO_DIR = THIS_FILE.parents[3]
KOTA_LIB = REPO_DIR / "models" / "kota" / "lib"
GLB_V2_DIR = REPO_DIR / "models" / "kota" / "glb_v2"
sys.path.insert(0, str(KOTA_LIB))

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import kit  # noqa: E402
from bangunan import Geo, objek, DETAIL, bahan  # noqa: E402

# ------------------------------------------------------------------ KONSTANTA GEOMETRI 1:1
# Pentagon exact corners relative to geometric center (dx=+1.678, dy=+8.226 from acc_osm_vertices_local_m.json)
PENT_CW = [
    ("NW", np.array([-25.466,  38.929], float)),
    ("NE", np.array([ 27.029,  39.323], float)),
    ("E",  np.array([ 44.810, -12.596], float)),
    ("S",  np.array([ -2.960, -47.085], float)),
    ("W",  np.array([-43.413, -18.571], float)),
]
EDGE_NAMES = ["N", "NE", "SE", "SW", "NW"]

Z_ROAD = 0.00
Z_CURB = 0.14
Z_PLINTH = 0.48
Z_L1_TOP = 4.88
Z_L2_TOP = 9.20
Z_EAVE = 9.20
Z_APEX = 28.80
Z_FINIAL_TOP = 34.20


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
    coat_rough: float = 0.08,
    norm_strength: float = 0.50,
    ubin: float = 1.0,
    ao_mix: float = 0.0,
    ao_dist: float = 0.70,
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

    def _load(p: Path, non_color=False):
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
        td = _load(diff_path, False)
        col_out = td.outputs["Color"]
        if alpha_from_tex:
            nt.links.new(td.outputs["Alpha"], bsdf.inputs["Alpha"])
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
        ramp.color_ramp.elements[0].position = 0.20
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
        tr = _load(rough_path, True)
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    if norm_path and norm_path.exists():
        tn = _load(norm_path, True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = norm_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def daftar_material_acc():
    names = [
        "ACC_Roof_Metal", "ACC_Roof_Diamond", "ACC_Roof_Rib_Putih", "ACC_Roof_Slate", "ACC_Finial_Putih",
        "ACC_ACP_Putih", "ACC_ACP_Abu", "ACC_ACP_Charcoal", "ACC_ACP_Silver",
        "ACC_Granit_Hitam", "ACC_Granit_Step", "ACC_Granit_Terang", "ACC_Beton_Deck", "ACC_Beton_Curb",
        "ACC_Wood_Slat", "ACC_Wood_Soffit", "ACC_Paving_Diamond", "ACC_Aspal", "ACC_Rumput", "ACC_Tanah",
        "ACC_Kaca_Fasad", "ACC_Kaca_Skylight", "ACC_Kaca_Pintu", "ACC_Kaca_Balustrade",
        "ACC_Mullion_Putih", "ACC_Baja_Gelap", "ACC_Stainless", "ACC_Louver",
        "ACC_AC_Body", "ACC_AC_Fan", "ACC_Toren_Biru", "ACC_Toren_Putih",
        "ACC_LED_Warm", "ACC_LED_Cool", "ACC_Lampu_Globe",
        "ACC_Bollard_Yellow", "ACC_Rubber_Black", "ACC_Marka_Putih",
        "ACC_Interior_Gelap", "ACC_Interior_Biru_Hall", "ACC_Interior_Kursi_Kuning", "ACC_Interior_Kursi_Biru",
        "ACC_Interior_Marmer", "ACC_Umbrella_Cream", "ACC_Daun_1", "ACC_Daun_2",
        "ACC_Huruf_Putih", "ACC_Medali_Atap", "ACC_Medali_Bronze", "ACC_Decal_Pintu",
        "ACC_Sign_Store", "ACC_Sign_BSI", "ACC_Sign_Family", "ACC_Pipe_Insul", "ACC_Galvanized",
        "ACC_Rambu_Merah", "ACC_Rambu_Biru", "ACC_Gold_Ring", "ACC_Bronze_Ring",
    ]
    for nm in names:
        bahan(nm, "#cccccc", kasar=0.5, logam=0.0, tekstur="_custom", ubin=1.0)

    # PBR textures
    buat_pbr("ACC_Roof_Metal", TEX_DIR / "acc_roof_metal_d.png", TEX_DIR / "acc_roof_metal_n.png",
             TEX_DIR / "acc_roof_metal_r.png", metallic=0.28, coat=0.22, norm_strength=0.45, ubin=1.0, ao_mix=0.14, dua_sisi=True)
    buat_pbr("ACC_Roof_Diamond", TEX_DIR / "acc_roof_diamond_band_d.png", TEX_DIR / "acc_roof_diamond_band_n.png",
             TEX_DIR / "acc_roof_diamond_band_r.png", metallic=0.18, coat=0.18, norm_strength=0.45, ubin=1.0, dua_sisi=True)
    buat_pbr("ACC_Roof_Rib_Putih", tint_hex="#e6ecf0", rough_val=0.30, metallic=0.35, coat=0.22, ao_mix=0.18)
    buat_pbr("ACC_Roof_Slate", TEX_DIR / "acc_roof_wing_slate_d.png", TEX_DIR / "acc_roof_wing_slate_n.png",
             TEX_DIR / "acc_roof_wing_slate_r.png", tint_hex="#8da2b8", metallic=0.26, coat=0.14, norm_strength=0.50, ubin=1.0, ao_mix=0.20, dua_sisi=True)
    buat_pbr("ACC_Finial_Putih", tint_hex="#edf1f4", rough_val=0.28, metallic=0.38, coat=0.28)

    buat_pbr("ACC_ACP_Putih", TEX_DIR / "acc_acp_white_d.png", TEX_DIR / "acc_acp_white_n.png",
             TEX_DIR / "acc_acp_white_r.png", tint_hex="#f7f9fa", metallic=0.08, coat=0.12, norm_strength=0.34, ubin=4.8, ao_mix=0.24, dua_sisi=True)
    buat_pbr("ACC_ACP_Silver", TEX_DIR / "acc_acp_white_d.png", TEX_DIR / "acc_acp_white_n.png",
             TEX_DIR / "acc_acp_white_r.png", tint_hex="#cfd6dc", metallic=0.28, coat=0.20, norm_strength=0.32, ubin=4.0, ao_mix=0.22, dua_sisi=True)
    buat_pbr("ACC_ACP_Abu", TEX_DIR / "acc_acp_grey_d.png", TEX_DIR / "acc_acp_grey_n.png",
             TEX_DIR / "acc_acp_grey_r.png", tint_hex="#eef1f4", metallic=0.12, norm_strength=0.38, ubin=4.4, ao_mix=0.26, dua_sisi=True)
    buat_pbr("ACC_ACP_Charcoal", TEX_DIR / "acc_acp_grey_d.png", TEX_DIR / "acc_acp_grey_n.png",
             TEX_DIR / "acc_acp_grey_r.png", tint_hex="#555b63", rough_val=0.42, metallic=0.18, norm_strength=0.30, ubin=4.0, ao_mix=0.22, dua_sisi=True)

    buat_pbr("ACC_Granit_Hitam", TEX_DIR / "acc_granite_black_d.png", TEX_DIR / "acc_granite_black_n.png",
             TEX_DIR / "acc_granite_black_r.png", coat=0.58, coat_rough=0.06, norm_strength=0.32, ubin=2.6, ao_mix=0.22)
    buat_pbr("ACC_Granit_Step", TEX_DIR / "acc_granite_step_d.png", TEX_DIR / "acc_granite_step_n.png",
             TEX_DIR / "acc_granite_step_r.png", tint_hex="#e6e8ea", norm_strength=0.46, ubin=2.8, ao_mix=0.22)
    buat_pbr("ACC_Granit_Terang", TEX_DIR / "acc_granite_step_d.png", TEX_DIR / "acc_granite_step_n.png",
             TEX_DIR / "acc_granite_step_r.png", tint_hex="#f7f5f0", rough_val=0.38, norm_strength=0.30, ubin=2.8, ao_mix=0.18)
    buat_pbr("ACC_Beton_Deck", TEX_DIR / "acc_granite_step_d.png", TEX_DIR / "acc_granite_step_n.png",
             None, tint_hex="#cfccc6", rough_val=0.78, norm_strength=0.36, ubin=5.0, ao_mix=0.24)
    buat_pbr("ACC_Beton_Curb", tint_hex="#d4d6d8", rough_val=0.74, ao_mix=0.22)

    buat_pbr("ACC_Wood_Slat", TEX_DIR / "acc_wood_slat_d.png", TEX_DIR / "acc_wood_slat_n.png",
             TEX_DIR / "acc_wood_slat_r.png", coat=0.10, norm_strength=0.68, ubin=2.2, ao_mix=0.24, dua_sisi=True)
    buat_pbr("ACC_Wood_Soffit", TEX_DIR / "acc_wood_slat_d.png", TEX_DIR / "acc_wood_slat_n.png",
             TEX_DIR / "acc_wood_slat_r.png", tint_hex="#9c6c4a", norm_strength=0.52, ubin=2.4, ao_mix=0.28, dua_sisi=True)
    buat_pbr("ACC_Paving_Diamond", TEX_DIR / "acc_paving_diamond_d.png", TEX_DIR / "acc_paving_diamond_n.png",
             TEX_DIR / "acc_paving_diamond_r.png", norm_strength=0.45, ubin=1.0, ao_mix=0.18)
    buat_pbr("ACC_Aspal", TEX_DIR / "acc_asphalt_d.png", TEX_DIR / "acc_asphalt_n.png",
             TEX_DIR / "acc_asphalt_r.png", norm_strength=0.64, ubin=7.0, ao_mix=0.18)
    buat_pbr("ACC_Rumput", REK_TEX_DIR / "rumput_emerald_d.png", REK_TEX_DIR / "rumput_emerald_n.png",
             None, tint_hex="#dcead6", rough_val=0.92, norm_strength=0.30, ubin=18.0, ao_mix=0.16)
    buat_pbr("ACC_Tanah", tint_hex="#3c2e22", rough_val=0.95)

    buat_pbr("ACC_Kaca_Fasad", tint_hex="#6e90a8", rough_val=0.06, metallic=0.16, coat=0.85, coat_rough=0.03, alpha_val=0.46, dua_sisi=True)
    buat_pbr("ACC_Kaca_Skylight", tint_hex="#a6c8dc", rough_val=0.09, metallic=0.12, coat=0.75, alpha_val=0.42, dua_sisi=True)
    buat_pbr("ACC_Kaca_Pintu", tint_hex="#98bdd0", rough_val=0.04, metallic=0.08, coat=0.90, alpha_val=0.28, dua_sisi=True)
    buat_pbr("ACC_Kaca_Balustrade", tint_hex="#c6e0ed", rough_val=0.06, metallic=0.06, coat=0.80, alpha_val=0.36, dua_sisi=True)

    buat_pbr("ACC_Mullion_Putih", tint_hex="#edf1f4", rough_val=0.30, metallic=0.32)
    buat_pbr("ACC_Baja_Gelap", tint_hex="#262b32", rough_val=0.38, metallic=0.65, dua_sisi=True)
    buat_pbr("ACC_Stainless", tint_hex="#dce1e6", rough_val=0.18, metallic=0.94)
    buat_pbr("ACC_Louver", TEX_DIR / "acc_louver_metal_d.png", TEX_DIR / "acc_louver_metal_n.png",
             TEX_DIR / "acc_louver_metal_r.png", metallic=0.48, norm_strength=0.78, ubin=1.0, ao_mix=0.26, dua_sisi=True)

    buat_pbr("ACC_AC_Body", tint_hex="#dde1e4", rough_val=0.42, metallic=0.18, ao_mix=0.22)
    buat_pbr("ACC_AC_Fan", tint_hex="#181c20", rough_val=0.58, metallic=0.32)
    buat_pbr("ACC_Toren_Biru", tint_hex="#1872ba", rough_val=0.28, coat=0.28)
    buat_pbr("ACC_Toren_Putih", tint_hex="#eff2f5", rough_val=0.32, coat=0.22)
    buat_pbr("ACC_Pipe_Insul", tint_hex="#92989e", rough_val=0.66, metallic=0.10)
    buat_pbr("ACC_Galvanized", tint_hex="#afb6bc", rough_val=0.36, metallic=0.80, dua_sisi=True)

    buat_pbr("ACC_LED_Warm", tint_hex="#fff0cf", rough_val=0.18, emission_hex="#ffe0a8", emission_strength=3.6)
    buat_pbr("ACC_LED_Cool", tint_hex="#eef6ff", rough_val=0.18, emission_hex="#dceeff", emission_strength=2.6)
    buat_pbr("ACC_Lampu_Globe", tint_hex="#fffdf5", rough_val=0.16, emission_hex="#fff1d2", emission_strength=1.5)
    buat_pbr("ACC_Bollard_Yellow", tint_hex="#f2c014", rough_val=0.36, metallic=0.08)
    buat_pbr("ACC_Rubber_Black", tint_hex="#181b1e", rough_val=0.84)
    buat_pbr("ACC_Marka_Putih", tint_hex="#eff1f3", rough_val=0.78)
    buat_pbr("ACC_Rambu_Merah", tint_hex="#c62626", rough_val=0.32, metallic=0.10)
    buat_pbr("ACC_Rambu_Biru", tint_hex="#1656b8", rough_val=0.30, metallic=0.10)

    buat_pbr("ACC_Interior_Gelap", tint_hex="#10151c", rough_val=0.92, dua_sisi=True)
    buat_pbr("ACC_Interior_Biru_Hall", tint_hex="#145a9e", rough_val=0.52, dua_sisi=True)
    buat_pbr("ACC_Interior_Kursi_Kuning", tint_hex="#d8a224", rough_val=0.62)
    buat_pbr("ACC_Interior_Kursi_Biru", tint_hex="#1a4e8c", rough_val=0.60)
    buat_pbr("ACC_Interior_Marmer", TEX_DIR / "acc_granite_step_d.png", TEX_DIR / "acc_granite_step_n.png",
             None, tint_hex="#f2eee4", rough_val=0.18, coat=0.55, ubin=2.2)
    buat_pbr("ACC_Umbrella_Cream", tint_hex="#ece6d6", rough_val=0.78, dua_sisi=True)
    buat_pbr("ACC_Daun_1", tint_hex="#26612b", rough_val=0.56, dua_sisi=True)
    buat_pbr("ACC_Daun_2", tint_hex="#3c7c36", rough_val=0.54, dua_sisi=True)
    buat_pbr("ACC_Huruf_Putih", tint_hex="#f5f7f9", rough_val=0.22, metallic=0.32, coat=0.28)
    buat_pbr("ACC_Gold_Ring", tint_hex="#c29e52", rough_val=0.26, metallic=0.82)
    buat_pbr("ACC_Bronze_Ring", tint_hex="#7c5634", rough_val=0.32, metallic=0.80)

    # UV Decals & Signboards
    buat_pbr("ACC_Medali_Atap", TEX_DIR / "acc_unair_roof_medallion_d.png", rough_val=0.58, coat=0.0,
             ubin=1.0, alpha_from_tex=True, clip_uv=True, dua_sisi=True)
    buat_pbr("ACC_Medali_Bronze", TEX_DIR / "acc_unair_bronze_emblem_d.png", rough_val=0.30, metallic=0.72, coat=0.22,
             ubin=1.0, alpha_from_tex=True, clip_uv=True, dua_sisi=True)
    buat_pbr("ACC_Decal_Pintu", TEX_DIR / "acc_unair_frosted_door_d.png", rough_val=0.28,
             ubin=1.0, alpha_from_tex=True, clip_uv=True, dua_sisi=True)
    buat_pbr("ACC_Sign_Store", TEX_DIR / "acc_sign_unair_store.png", rough_val=0.28, coat=0.18, ubin=1.0, clip_uv=True, dua_sisi=True)
    buat_pbr("ACC_Sign_BSI", TEX_DIR / "acc_sign_bsi.png", rough_val=0.28, coat=0.18, ubin=1.0, clip_uv=True, dua_sisi=True)
    buat_pbr("ACC_Sign_Family", tint_hex="#189862", rough_val=0.30, coat=0.20)


# ------------------------------------------------------------------ EDGE FRAME & GEO HELPERS
class EdgeFrame:
    """Right-handed local frame along CW pentagon edge p0 -> p1:
      t = unit tangent along edge (p0 -> p1)
      n = unit outward normal (-t.y, t.x)
      t x n = +Z
    """
    def __init__(self, name: str, p0: np.ndarray, p1: np.ndarray):
        self.name = name
        self.p0 = np.array(p0, float)
        self.p1 = np.array(p1, float)
        self.mid = 0.5 * (self.p0 + self.p1)
        d = self.p1 - self.p0
        self.length = float(np.linalg.norm(d))
        self.t = d / self.length
        self.n = np.array([-self.t[1], self.t[0]], float)
        self.rot_z = math.atan2(self.t[1], self.t[0])  # local X along t, local Y along n

    def p2(self, u: float, v: float) -> np.ndarray:
        return self.mid + self.t * u + self.n * v

    def p3(self, u: float, v: float, z: float) -> tuple:
        xy = self.p2(u, v)
        return (float(xy[0]), float(xy[1]), float(z))

    def box(self, g: Geo, u0: float, u1: float, v0: float, v1: float, z0: float, z1: float, mat: str, uv_scale: float = 1.0):
        """Add axis-aligned box in edge-local (u, v, z) coordinates with clean world-meter UVs."""
        if u0 > u1:
            u0, u1 = u1, u0
        if v0 > v1:
            v0, v1 = v1, v0
        if z0 > z1:
            z0, z1 = z1, z0
        pts = np.array([
            self.p3(u0, v0, z0), self.p3(u1, v0, z0), self.p3(u1, v1, z0), self.p3(u0, v1, z0),
            self.p3(u0, v0, z1), self.p3(u1, v0, z1), self.p3(u1, v1, z1), self.p3(u0, v1, z1),
        ], float)
        faces = np.array([
            [0, 3, 2, 1],  # bottom (-Z)
            [4, 5, 6, 7],  # top (+Z)
            [0, 1, 5, 4],  # -n side
            [2, 3, 7, 6],  # +n outward side
            [3, 0, 4, 7],  # -u side
            [1, 2, 6, 5],  # +u side
        ], int)
        # g.tambah builds box-projected UVs automatically!
        g.tambah(pts, faces, mat)

    def quad_uv(self, bm, uv_layer, mat_idx, bl, br, tr, tl, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
        vs = [bm.verts.new(p) for p in (bl, br, tr, tl)]
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
            lp[uv_layer].uv = uv
        return f

    def panel_window_band(self, g: Geo, u0: float, u1: float, v_wall: float, z0: float, z1: float,
                          n_panes: int, mullions_per_pane: int = 2, recess: float = 0.22,
                          add_backing: bool = True, backing_mat: str = "ACC_Interior_Gelap",
                          mullion_mat: str = "ACC_Mullion_Putih", glass_mat: str = "ACC_Kaca_Fasad"):
        """Framed proud-reveal multi-pane window band mounted cleanly ON outward face v_wall (+n)
        so solid backing walls can never occlude glazing or mullions."""
        span = u1 - u0
        pw = span / n_panes
        if add_backing:
            self.box(g, u0, u1, v_wall + 0.005, v_wall + 0.045, z0, z1, backing_mat)
        self.box(g, u0, u1, v_wall + 0.055, v_wall + 0.085, z0 + 0.04, z1 - 0.04, glass_mat)
        # Deep outer perimeter reveal casing + protruding drip sill
        self.box(g, u0 - 0.08, u1 + 0.08, v_wall - 0.02, v_wall + 0.22, z0 - 0.08, z0 + 0.06, mullion_mat)
        self.box(g, u0 - 0.08, u1 + 0.08, v_wall - 0.02, v_wall + 0.18, z1 - 0.06, z1 + 0.07, mullion_mat)
        self.box(g, u0 - 0.08, u0 + 0.04, v_wall - 0.02, v_wall + 0.18, z0, z1, mullion_mat)
        self.box(g, u1 - 0.04, u1 + 0.08, v_wall - 0.02, v_wall + 0.18, z0, z1, mullion_mat)
        # Vertical mullions & intermediate transoms
        for i in range(n_panes + 1):
            um = u0 + i * pw
            mw = 0.05 if i in (0, n_panes) else 0.04
            self.box(g, um - mw, um + mw, v_wall + 0.07, v_wall + 0.145, z0, z1, mullion_mat)
            if i < n_panes and mullions_per_pane > 1:
                for k in range(1, mullions_per_pane):
                    uk = um + pw * (k / mullions_per_pane)
                    self.box(g, uk - 0.025, uk + 0.025, v_wall + 0.075, v_wall + 0.125, z0, z1, mullion_mat)
        zm = z0 + (z1 - z0) * 0.42
        self.box(g, u0, u1, v_wall + 0.075, v_wall + 0.135, zm - 0.03, zm + 0.03, mullion_mat)
        if z1 - z0 > 2.0:
            zm2 = z0 + (z1 - z0) * 0.72
            self.box(g, u0, u1, v_wall + 0.075, v_wall + 0.135, zm2 - 0.028, zm2 + 0.028, mullion_mat)

    def font_3d(self, nama: str, text: str, u_c: float, v_c: float, z_c: float, target_h: float,
                mat_name: str, parent, coll, max_w: float = None, extrude: float = 0.05):
        """Create 3D raised lettering reading left-to-right when viewed from OUTSIDE facing -n."""
        cu = bpy.data.curves.new(nama, "FONT")
        cu.body = text
        cu.size = 1.0
        cu.extrude = extrude
        cu.bevel_depth = 0.008
        cu.bevel_resolution = 2
        cu.resolution_u = 8
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        ob_t = bpy.data.objects.new(nama, cu)
        coll.objects.link(ob_t)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me_t = bpy.data.meshes.new_from_object(ob_t.evaluated_get(dg))
        bpy.data.objects.remove(ob_t, do_unlink=True)
        bpy.data.curves.remove(cu)

        vs = np.array([v.co[:] for v in me_t.vertices], float)
        h_raw = max(vs[:, 1].max() - vs[:, 1].min(), 1e-5)
        w_raw = max(vs[:, 0].max() - vs[:, 0].min(), 1e-5)
        sc = target_h / h_raw
        if max_w and w_raw * sc > max_w:
            sc_x = max_w / w_raw
            M_sc = Matrix.Diagonal((sc_x, sc, sc, 1.0))
        else:
            M_sc = Matrix.Scale(sc, 4)
        me_t.transform(M_sc)
        # Local font X -> -t (viewer's right!), local font Y -> +Z, local font +Z -> +n (outward!)
        ax_x = Vector((-self.t[0], -self.t[1], 0.0))
        ax_y = Vector((0.0, 0.0, 1.0))
        ax_z = Vector((self.n[0], self.n[1], 0.0))
        rot4 = Matrix((
            (ax_x.x, ax_y.x, ax_z.x, 0.0),
            (ax_x.y, ax_y.y, ax_z.y, 0.0),
            (ax_x.z, ax_y.z, ax_z.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        me_t.materials.append(bpy.data.materials[mat_name])
        ob = bpy.data.objects.new(nama, me_t)
        ob.matrix_world = Matrix.Translation(self.p3(u_c, v_c, z_c)) @ rot4
        ob.parent = parent
        coll.objects.link(ob)
        return ob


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


def _make_uv_mesh_obj(name: str, mat_names: list, parent, coll):
    me = bpy.data.meshes.new(name)
    for mn in mat_names:
        me.materials.append(bpy.data.materials[mn])
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    ob = bpy.data.objects.new(name, me)
    ob.parent = parent
    coll.objects.link(ob)
    return ob, me, bm, uv_layer


def _finish_bm(me, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()


def uv_quad_on_frame(nama: str, ef: EdgeFrame, u0: float, u1: float, v_pos: float, z0: float, z1: float,
                     mat_name: str, parent, coll, flip_u=False):
    """Vertical UV [0..1] quad facing outward (+n), reading left-to-right from outside (+u -> -u)."""
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Outside viewer looking in: left = +u (u1), right = -u (u0)
    bl = ef.p3(u1, v_pos, z0)
    br = ef.p3(u0, v_pos, z0)
    tr = ef.p3(u0, v_pos, z1)
    tl = ef.p3(u1, v_pos, z1)
    vs = [bm.verts.new(p) for p in (bl, br, tr, tl)]
    f = bm.faces.new(vs)
    uvs = ((1, 0), (0, 0), (0, 1), (1, 1)) if flip_u else ((0, 0), (1, 0), (1, 1), (0, 1))
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mat_name])
    ob = bpy.data.objects.new(nama, me)
    ob.parent = parent
    coll.objects.link(ob)
    return ob


def semak_daun_3d(g: Geo, pos, rx=0.55, ry=0.55, tinggi=0.58, n_leaf=42, seed=1):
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
        w = rng.uniform(0.14, 0.24)
        g.kotak(
            (lx, ly, lz), (w, w * 0.58, 0.020),
            "ACC_Daun_1" if i % 2 == 0 else "ACC_Daun_2",
            R=(rng.uniform(-42, 42), rng.uniform(-42, 42), math.degrees(th)),
        )


def instance_glb_prop(glb_path: Path, parent, coll, placements):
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


def _poly_slab(g: Geo, pts_xy, z0: float, z1: float, mat: str):
    """Build closed prism from CW or CCW 2D polygon."""
    pts = [np.array(p, float) for p in pts_xy]
    s = sum((pts[(i + 1) % len(pts)][0] - pts[i][0]) * (pts[(i + 1) % len(pts)][1] + pts[i][1]) for i in range(len(pts)))
    if s > 0:
        pts = pts[::-1]  # make CCW so top face normal is +Z
    n = len(pts)
    verts = np.array([(p[0], p[1], z0) for p in pts] + [(p[0], p[1], z1) for p in pts], float)
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    g.tambah(verts, faces, mat)


# ------------------------------------------------------------------ BUILD ALL 16 PARTS
def build_acc_unair():
    scene = bpy.context.scene
    root_coll = scene.collection
    daftar_material_acc()

    akar = bpy.data.objects.new("ACC_UNAIR_Root", None)
    root_coll.objects.link(akar)

    c_tapak = _new_coll("ACC_01_Tapak", root_coll)
    c_utama = _new_coll("ACC_02_Utama_Atap", root_coll)
    c_sayap = _new_coll("ACC_03_Sayap_Perimeter", root_coll)
    c_det = _new_coll("ACC_04_Interior_MEP_Detail", root_coll)
    c_veg = _new_coll("ACC_05_Vegetasi_Perabot", root_coll)

    # 5 edge frames
    EF = {}
    for i, nm in enumerate(EDGE_NAMES):
        p0 = PENT_CW[i][1]
        p1 = PENT_CW[(i + 1) % 5][1]
        EF[nm] = EdgeFrame(nm, p0, p1)

    ef_N, ef_NE, ef_SE, ef_SW, ef_NW = EF["N"], EF["NE"], EF["SE"], EF["SW"], EF["NW"]
    g_micro = Geo()  # Collected across builders into 14_Detail_Mikro_Railing_Lampu_NoShadow (visible_shadow=False)

    # ================================================================ 01. TAPAK, JALAN, PARKIR & APRON
    g01 = Geo()
    # Continuous campus site ground pad (trimmed tightly around ACC block so masterplan stays clean!)
    g01.balok((-76.0, -68.0, -0.14), (72.0, 62.0, 0.00), "ACC_Aspal")
    # Lush lawn strips flanking MERR west edge, north edge, and east GOR green buffer (matches sat_z20_acc.jpg!)
    g01.balok((-76.0, -68.0, -0.02), (-62.5, 62.0, 0.08), "ACC_Rumput")
    g01.balok((60.0, -68.0, -0.02), (72.0, 62.0, 0.08), "ACC_Rumput")
    g01.balok((-62.5, 53.5, -0.02), (60.0, 62.0, 0.08), "ACC_Rumput")
    g01.balok((-62.5, -68.0, -0.02), (60.0, -58.0, 0.08), "ACC_Rumput")

    # Raised concrete perimeter apron slab directly under main building & walkways
    apr_pts = [ef.p2(-0.5 * ef.length - 2.0, 2.2) for ef in (ef_N, ef_NE, ef_SE, ef_SW, ef_NW)]
    _poly_slab(g01, [p[1] for p in PENT_CW], -0.02, 0.14, "ACC_Beton_Deck")
    # Clean raised sidewalk border ring surrounding the pentagon
    for nm, ef in EF.items():
        if nm == "N":
            ef.box(g01, -24.5, 24.5, 0.0, 4.2, -0.02, 0.14, "ACC_Granit_Step")
            ef.box(g01, -24.5, 24.5, 4.2, 4.55, 0.0, 0.18, "ACC_Beton_Curb")
        elif nm == "NE":
            ef.box(g01, -22.5, 22.5, 0.0, 15.0, -0.02, 0.12, "ACC_Beton_Deck")
            ef.box(g01, -22.5, 22.5, 15.0, 15.35, 0.0, 0.17, "ACC_Beton_Curb")
        elif nm == "SE":
            ef.box(g01, -26.0, 20.0, 0.0, 27.5, -0.02, 0.12, "ACC_Beton_Deck")
            ef.box(g01, -26.0, 20.0, 27.5, 27.85, 0.0, 0.17, "ACC_Beton_Curb")
        elif nm == "SW":
            ef.box(g01, -22.0, 22.0, 0.0, 9.0, -0.02, 0.12, "ACC_Beton_Deck")
            ef.box(g01, -22.0, 22.0, 9.0, 9.35, 0.0, 0.17, "ACC_Beton_Curb")
        elif nm == "NW":
            ef.box(g01, -15.0, 14.0, 0.0, 13.5, -0.02, 0.12, "ACC_Beton_Deck")

    # Cream/taupe diamond stone drop-off apron right in front of West VIP Porte-Cochère (acc03 00:25!)
    ap_ob, ap_me, ap_bm, ap_uv = _make_uv_mesh_obj("01b_Apron_Diamond_VIP", ["ACC_Paving_Diamond"], akar, c_tapak)
    ef_NW.quad_uv(
        ap_bm, ap_uv, 0,
        ef_NW.p3(-6.2, 10.6, 0.05), ef_NW.p3(4.1, 10.6, 0.05),
        ef_NW.p3(4.1, 22.6, 0.05), ef_NW.p3(-6.2, 22.6, 0.05),
        0.0, 0.0, 1.0, 1.0,
    )
    _finish_bm(ap_me, ap_bm)

    # Curb & sidewalk along curved West VIP drop-off & SW perpendicular car parking bays (12 stalls!)
    for i in range(13):
        us = -20.5 + i * 3.10
        ef_SW.box(g_micro, us - 0.06, us + 0.06, 9.5, 14.8, 0.005, 0.025, "ACC_Marka_Putih")
        if i < 12:
            ef_SW.box(g01, us + 0.55, us + 2.55, 9.85, 10.05, 0.00, 0.12, "ACC_Beton_Curb")
    # White zebra crosswalk South-West approach & stormwater grates
    for iz in range(7):
        ef_SW.box(g_micro, -24.5 + iz * 0.85, -24.10 + iz * 0.85, 15.2, 18.8, 0.005, 0.022, "ACC_Marka_Putih")
    for ug in (-11.0, 0.0, 11.0):
        ef_NW.box(g01, ug - 0.25, ug + 0.25, 22.8, 24.4, 0.005, 0.025, "ACC_Baja_Gelap")

    # Yellow-black corner safety bollards along driveways
    for ef_b, coords in [
        (ef_NW, [(-7.0, 22.9), (4.8, 22.9), (-11.2, 10.8), (10.0, 10.8)]),
        (ef_SE, [(-16.2, 24.5), (5.6, 24.5)]),
        (ef_SW, [(-19.5, 5.4), (-8.6, 5.4), (8.6, 6.0), (19.6, 6.0)]),
    ]:
        for ub, vb in coords:
            p = ef_b.p3(ub, vb, 0.02)
            p_top = ef_b.p3(ub, vb, 0.88)
            g01.silinder(p, p_top, 0.09, "ACC_Bollard_Yellow", 12)
            g01.silinder(ef_b.p3(ub, vb, 0.28), ef_b.p3(ub, vb, 0.40), 0.095, "ACC_Rubber_Black", 12)
            g01.silinder(ef_b.p3(ub, vb, 0.60), ef_b.p3(ub, vb, 0.72), 0.095, "ACC_Rubber_Black", 12)
            g01.bola(p_top, 0.09, "ACC_Bollard_Yellow", 12, 8)

    _make_part("01_Tapak_Jalan_Parkir_Apron", g01, akar, c_tapak)

    # ================================================================ 02. STRUKTUR PENTAGON UTAMA
    g02 = Geo()
    # Solid inner pentagon base core (Z = 0.0..9.20 m) inset -0.25 m for crisp window reveals
    inner_pts = []
    for i in range(5):
        p = PENT_CW[i][1]
        inner_pts.append(p * 0.992)
    _poly_slab(g02, inner_pts, 0.00, Z_L2_TOP, "ACC_ACP_Putih")
    # Dark granite base plinth all around main pentagon
    _poly_slab(g02, [p[1] * 1.003 for p in PENT_CW], 0.00, Z_PLINTH + 0.35, "ACC_Granit_Step")
    # Thick upper fascia / eave soffit ring at Z = 8.95..9.35 m overhanging +1.35 m beyond walls
    overhang_pts = [p[1] * 1.032 for p in PENT_CW]
    _poly_slab(g02, overhang_pts, Z_EAVE - 0.35, Z_EAVE + 0.02, "ACC_ACP_Charcoal")
    _poly_slab(g02, [p[1] * 1.036 for p in PENT_CW], Z_EAVE - 0.08, Z_EAVE + 0.16, "ACC_Roof_Rib_Putih")

    # Facade rhythm, horizontal ACP pilasters, coffered panels & continuous multi-pane windows on all 5 sides
    for nm, ef in EF.items():
        hw = 0.5 * ef.length - 3.6
        # Ground & upper horizontal belt band cornices
        ef.box(g02, -hw, hw, -0.05, 0.42, Z_PLINTH + 0.30, Z_PLINTH + 0.52, "ACC_ACP_Abu")
        ef.box(g02, -hw, hw, -0.05, 0.46, Z_L1_TOP - 0.25, Z_L1_TOP + 0.28, "ACC_ACP_Putih")
        ef.box(g02, -hw, hw, -0.05, 0.52, Z_L2_TOP - 0.55, Z_L2_TOP - 0.15, "ACC_ACP_Putih")

        # Continuous window bands skipping exact wing attachment zones so zero overlap!
        skip_ranges = {
            "N":  [],
            "NE": [(-18.4, 18.6)],
            "SE": [(-23.5, 15.8)],
            "SW": [(-19.4, -8.8), (8.8, 19.4)],
            "NW": [(-11.0, 9.9)],
        }[nm]

        # Build visible window bays cleanly outside attached wings
        def _is_skipped(u_mid):
            return any(a <= u_mid <= b for a, b in skip_ranges)

        n_bays = 7
        bw = (2.0 * hw) / n_bays
        for bi in range(n_bays + 1):
            up = -hw + bi * bw
            # Recessed square-coffered decorative pilaster (vid1 01:36!)
            ef.box(g02, up - 0.58, up + 0.58, -0.10, 0.46, 0.0, Z_L2_TOP - 0.15, "ACC_ACP_Putih")
            ef.box(g02, up - 0.62, up + 0.62, -0.10, 0.52, 0.0, Z_PLINTH + 0.38, "ACC_ACP_Abu")
            if bi < n_bays:
                u0, u1 = up + 0.62, up + bw - 0.62
                um = 0.5 * (u0 + u1)
                if not _is_skipped(um):
                    # L1 grey ACP wall + tall window band
                    ef.box(g02, u0, u1, -0.10, 0.12, Z_PLINTH + 0.35, Z_L1_TOP - 0.25, "ACC_ACP_Abu")
                    ef.panel_window_band(g02, u0 + 0.30, u1 - 0.30, 0.12, Z_PLINTH + 1.05, Z_L1_TOP - 0.55,
                                         n_panes=3, mullions_per_pane=2, recess=0.22)
                    # L2 white ACP wall + wide clerestory grid window
                    ef.panel_window_band(g02, u0 + 0.20, u1 - 0.20, 0.08, Z_L1_TOP + 0.72, Z_L2_TOP - 0.75,
                                         n_panes=3, mullions_per_pane=2, recess=0.24)
                elif nm == "SW" and -9.0 < um < 9.0:
                    # Above SW retail storefronts: upper L2 clerestory windows stay open & crisp!
                    ef.panel_window_band(g02, u0 + 0.20, u1 - 0.20, 0.08, Z_L1_TOP + 0.75, Z_L2_TOP - 0.75,
                                         n_panes=3, mullions_per_pane=2, recess=0.24)

        # Clean flat service rear doors on North facade (blind spot — clean architectural realism)
        if nm == "N":
            for ud in (-14.5, 0.0, 14.5):
                ef.box(g02, ud - 1.35, ud + 1.35, -0.05, 0.42, Z_PLINTH, Z_PLINTH + 2.85, "ACC_ACP_Charcoal")
                ef.box(g02, ud - 1.10, ud + 1.10, 0.32, 0.45, Z_PLINTH + 0.04, Z_PLINTH + 2.65, "ACC_Baja_Gelap")
                ef.box(g02, ud - 1.65, ud + 1.65, 0.0, 1.35, Z_PLINTH + 2.85, Z_PLINTH + 3.12, "ACC_ACP_Charcoal")
                # 3 steps to rear door
                for si in range(3):
                    ef.box(g02, ud - 1.65, ud + 1.65, 0.35, 1.45 - si * 0.34,
                           0.0, (si + 1) * (Z_PLINTH / 3.0), "ACC_Granit_Step")

    # 5 Chamfered Corner Turrets (NW, NE, E, S, W) tightened to match sat_z20_acc.jpg!
    for idx_c, (cnm, cxy) in enumerate(PENT_CW):
        p_dir = cxy / np.linalg.norm(cxy)
        p_tan = np.array([-p_dir[1], p_dir[0]], float)
        # Swap p0/p1 so outward normal ef_c.n = +p_dir (facing AWAY from pentagon center!)
        ef_c = EdgeFrame(f"C_{cnm}", cxy + p_tan * 3.4 + p_dir * 0.55, cxy - p_tan * 3.4 + p_dir * 0.55)
        ef_c.box(g02, -3.4, 3.4, -2.6, 0.55, 0.0, Z_L2_TOP - 0.10, "ACC_ACP_Putih")
        ef_c.box(g02, -3.5, 3.5, -2.6, 0.62, 0.0, Z_PLINTH + 0.42, "ACC_ACP_Abu")
        # Angled corner architectural stairwell/glass slot window (vid1 01:36!)
        ef_c.panel_window_band(g02, -2.1, 2.1, 0.55, Z_PLINTH + 1.10, Z_L1_TOP - 0.50, n_panes=2, mullions_per_pane=2)
        ef_c.panel_window_band(g02, -2.1, 2.1, 0.55, Z_L1_TOP + 0.72, Z_L2_TOP - 0.75, n_panes=2, mullions_per_pane=2)

    _make_part("02_Struktur_Pentagon_Utama", g02, akar, c_utama)

    # ================================================================ 03. ATAP PENTAGON 5 SISI (EXPLICIT UV)
    # Build main standing-seam roof + lower diamond ornament band + inner apex diamond collar
    roof_ob, roof_me, roof_bm, roof_uv = _make_uv_mesh_obj(
        "03_Atap_Pentagon_5Sisi", ["ACC_Roof_Metal", "ACC_Roof_Diamond", "ACC_Roof_Rib_Putih"], akar, c_utama
    )
    apex_pt = np.array([0.0, 0.0, Z_APEX], float)
    eave_corners = [np.array([p[1][0] * 1.034, p[1][1] * 1.034, Z_EAVE], float) for p in PENT_CW]
    g03_ribs = Geo()

    for i in range(5):
        a = eave_corners[i]
        b = eave_corners[(i + 1) % 5]
        eave_len = float(np.linalg.norm(b - a))
        mid = 0.5 * (a + b)
        slope_vec = apex_pt - mid
        slope_len = float(np.linalg.norm(slope_vec))

        # Split slope into 3 clean UV-aligned bands along slope parameter s in [0..1]:
        #   s = 0.00..0.11  -> Outer golden-cream diamond eave ornament border (~3.2 m)
        #   s = 0.11..0.90  -> Silver-sky-blue standing-seam metal field
        #   s = 0.90..1.00  -> Inner diamond collar ring hugging apex finial (~2.9 m)
        def _pt(u_frac, s_frac):
            base = a * (1.0 - u_frac) + b * u_frac
            return tuple(base * (1.0 - s_frac) + apex_pt * s_frac)

        # Band 1: Outer diamond eave border
        s0, s1 = 0.00, 0.11
        n_rep_eave = max(2.0, round(eave_len / 18.0 * 1.0, 1))
        roof_bm_face = [
            roof_bm.verts.new(_pt(0.0, s0)),
            roof_bm.verts.new(_pt(1.0, s0)),
            roof_bm.verts.new(_pt(1.0, s1)),
            roof_bm.verts.new(_pt(0.0, s1)),
        ]
        f1 = roof_bm.faces.new(roof_bm_face)
        f1.material_index = 1
        for lp, uv in zip(f1.loops, ((0.0, 0.0), (n_rep_eave, 0.0), (n_rep_eave, 1.0), (0.0, 1.0))):
            lp[roof_uv].uv = uv

        # Band 2: Silver-sky-blue standing-seam metal main field (U perpendicular to eave!)
        s2 = 0.90
        u_rep = eave_len / 8.5
        v_rep = (slope_len * (s2 - s1)) / 9.0
        f2 = roof_bm.faces.new([
            roof_bm.verts.new(_pt(0.0, s1)),
            roof_bm.verts.new(_pt(1.0, s1)),
            roof_bm.verts.new(_pt(1.0, s2)),
            roof_bm.verts.new(_pt(0.0, s2)),
        ])
        f2.material_index = 0
        # Keep straight standing-seam vertical direction aligned perpendicular to eave!
        for lp, uv in zip(f2.loops, ((0.0, 0.0), (u_rep, 0.0), (0.5 * u_rep + 0.05 * u_rep, v_rep), (0.5 * u_rep - 0.05 * u_rep, v_rep))):
            lp[roof_uv].uv = uv

        # Band 3: Inner diamond collar hugging apex
        f3 = roof_bm.faces.new([
            roof_bm.verts.new(_pt(0.0, s2)),
            roof_bm.verts.new(_pt(1.0, s2)),
            roof_bm.verts.new(tuple(apex_pt)),
        ])
        f3.material_index = 1
        for lp, uv in zip(f3.loops, ((0.0, 0.0), (0.65, 0.0), (0.325, 1.0))):
            lp[roof_uv].uv = uv

        # Raised white hip ridge beam along radial rib a -> apex (5 crisp radial ribs!)
        g03_ribs.silinder(tuple(a + np.array([0, 0, 0.08])), tuple(apex_pt + np.array([0, 0, 0.10])),
                          0.28, "ACC_Roof_Rib_Putih", 8, r2=0.22)
        # Subtle 3D standing-seam batten lines running up each slope (5 per facet)
        for sf in (0.18, 0.34, 0.50, 0.66, 0.82):
            ps = a * (1.0 - sf) + b * sf
            g03_ribs.silinder(tuple(ps + np.array([0, 0, 0.04])), tuple(apex_pt * 0.90 + ps * 0.10 + np.array([0, 0, 0.04])),
                              0.055, "ACC_Roof_Rib_Putih", 6, r2=0.04)
        # Outer drip eave trim bar
        g03_ribs.batang(tuple(a), tuple(b), 0.24, 0.26, "ACC_Roof_Rib_Putih")

    _finish_bm(roof_me, roof_bm)
    # Parent raised ribs mesh into the same object by joining so part 03 is 1 clean object!
    ob_ribs = objek("_tmp_ribs", g03_ribs, akar)
    bpy.ops.object.select_all(action='DESELECT')
    roof_ob.select_set(True)
    ob_ribs.select_set(True)
    bpy.context.view_layer.objects.active = roof_ob
    bpy.ops.object.join()
    roof_ob.name = "03_Atap_Pentagon_5Sisi"
    _link_obj(roof_ob, c_utama)

    # ================================================================ 04. MEDALI UNAIR 5 SISI ATAP
    med_ob, med_me, med_bm, med_uv = _make_uv_mesh_obj(
        "04_Atap_Medali_UNAIR_5Sisi", ["ACC_Medali_Atap", "ACC_Gold_Ring"], akar, c_utama
    )
    g04_bez = Geo()
    for i in range(5):
        a = eave_corners[i]
        b = eave_corners[(i + 1) % 5]
        eave_dir = (b - a) / np.linalg.norm(b - a)
        slope_up = apex_pt - 0.5 * (a + b)
        slope_up /= np.linalg.norm(slope_up)
        n_face = np.cross(eave_dir, slope_up)
        if n_face[2] < 0:
            n_face = -n_face
        n_face /= np.linalg.norm(n_face)

        # Center ~46% up the slope (exact match to sat_z20_acc.jpg & roof_geometry_audit.jpg!)
        ctr = (0.5 * (a + b)) * 0.54 + apex_pt * 0.46 + n_face * 0.055
        rad = 2.65
        # Viewing from outside/above facing -n_face: right = -eave_dir, up = slope_up
        u_vec = -eave_dir
        v_vec = slope_up
        bl = tuple(ctr - u_vec * rad - v_vec * rad)
        br = tuple(ctr + u_vec * rad - v_vec * rad)
        tr = tuple(ctr + u_vec * rad + v_vec * rad)
        tl = tuple(ctr - u_vec * rad + v_vec * rad)
        f = med_bm.faces.new([med_bm.verts.new(p) for p in (bl, br, tr, tl)])
        f.material_index = 0
        for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[med_uv].uv = uv

        # Thin raised metallic bezel ring hugging the medallion disc
        n_seg = 24
        for k in range(n_seg):
            t0 = 2.0 * math.pi * k / n_seg
            t1 = 2.0 * math.pi * (k + 1) / n_seg
            p0 = ctr + (u_vec * math.cos(t0) + v_vec * math.sin(t0)) * (rad * 0.96) - n_face * 0.02
            p1 = ctr + (u_vec * math.cos(t1) + v_vec * math.sin(t1)) * (rad * 0.96) - n_face * 0.02
            g04_bez.silinder(tuple(p0), tuple(p1), 0.09, "ACC_Gold_Ring", 6)

    _finish_bm(med_me, med_bm)
    ob_bez = objek("_tmp_bez", g04_bez, akar)
    bpy.ops.object.select_all(action='DESELECT')
    med_ob.select_set(True)
    ob_bez.select_set(True)
    bpy.context.view_layer.objects.active = med_ob
    bpy.ops.object.join()
    med_ob.name = "04_Atap_Medali_UNAIR_5Sisi"
    _link_obj(med_ob, c_utama)

    # ================================================================ 05. FINIAL PUNCAK 5 TINGKAT (vid3 01:46)
    g05 = Geo()
    # Base pentagonal/octagonal crown collar sitting cleanly onto the pyramid apex (Z=27.95..29.05)
    g05.bubut([(2.15, 0.0), (1.85, 0.85), (1.45, 1.15), (0.0, 1.15)], "ACC_Finial_Putih", 10, (0.0, 0.0, Z_APEX - 0.85))
    # 5 stepped tapering pagoda/stupa tiers (matches 25_vid3_2025_acc_wing_corner_pentagon_peak.jpg!)
    tier_specs = [
        (0.30, 1.32, 0.96, 0.62),
        (1.02, 1.06, 0.74, 0.56),
        (1.68, 0.82, 0.56, 0.50),
        (2.28, 0.62, 0.40, 0.45),
        (2.82, 0.44, 0.24, 0.42),
    ]
    for z_off, r_fl, r_tp, h_t in tier_specs:
        g05.bubut([(r_tp * 0.82, 0.0), (r_fl, 0.14), (r_tp * 0.76, h_t)], "ACC_Finial_Putih", 10, (0.0, 0.0, Z_APEX + z_off))
        g05.silinder((0.0, 0.0, Z_APEX + z_off + 0.08), (0.0, 0.0, Z_APEX + z_off + 0.18), r_fl * 1.04, "ACC_ACP_Charcoal", 10)
    # Central stainless lightning mast spire
    g05.silinder((0.0, 0.0, Z_APEX + 3.20), (0.0, 0.0, Z_FINIAL_TOP), 0.065, "ACC_Stainless", 10, r2=0.018)
    g05.bola((0.0, 0.0, Z_FINIAL_TOP), 0.09, "ACC_Gold_Ring", 12, 8)
    _make_part("05_Finial_Puncak_5Tingkat", g05, akar, c_utama)

    # ================================================================ 06. SAYAP SE — PAVILIUN UTAMA
    g06 = Geo()
    # Main hall block: u in [-15.67, +5.02] (20.69 m), v in [0.0, +17.75]
    ef_SE.box(g06, -15.67, 5.02, -0.4, 17.75, 0.0, 9.05, "ACC_ACP_Putih")
    ef_SE.box(g06, -15.72, 5.07, -0.4, 17.80, 0.0, 0.90, "ACC_ACP_Abu")
    # Pitched slate blue-grey standing-seam gable/hip hall roof (Z = 9.00..12.50 m)
    se_r_ob, se_r_me, se_r_bm, se_r_uv = _make_uv_mesh_obj(
        "06b_Atap_Paviliun_SE", ["ACC_Roof_Slate"], akar, c_sayap
    )
    u0_s, u1_s, v0_s, v1_s = -16.15, 5.50, -0.2, 18.25
    um_s = 0.5 * (u0_s + u1_s)
    # Ridge runs along v (outward from main pentagon toward SE!)
    z_e, z_p = 9.00, 12.45
    ef_SE.quad_uv(se_r_bm, se_r_uv, 0, ef_SE.p3(u0_s, v0_s, z_e), ef_SE.p3(u0_s, v1_s, z_e),
                  ef_SE.p3(um_s, v1_s, z_p), ef_SE.p3(um_s, v0_s, z_p), 0, 0, 2.4, 1.4)
    ef_SE.quad_uv(se_r_bm, se_r_uv, 0, ef_SE.p3(u1_s, v1_s, z_e), ef_SE.p3(u1_s, v0_s, z_e),
                  ef_SE.p3(um_s, v0_s, z_p), ef_SE.p3(um_s, v1_s, z_p), 0, 0, 2.4, 1.4)
    _finish_bm(se_r_me, se_r_bm)
    # Ridge cap, closed triangular front gable wall & gable fascias
    g06.silinder(ef_SE.p3(um_s, v0_s, z_p + 0.06), ef_SE.p3(um_s, v1_s, z_p + 0.06), 0.20, "ACC_Roof_Rib_Putih", 8)
    g06.tambah(
        np.array([ef_SE.p3(u0_s, v1_s - 0.35, z_e), ef_SE.p3(u1_s, v1_s - 0.35, z_e), ef_SE.p3(um_s, v1_s - 0.35, z_p)], float),
        [[0, 1, 2]], "ACC_ACP_Putih",
    )
    ef_SE.box(g06, u0_s - 0.1, u1_s + 0.1, v1_s - 0.3, v1_s + 0.2, z_e - 0.25, z_e + 0.18, "ACC_ACP_Putih")
    # Flanking side windows on SE Pavilion (both NE and SW flanks)
    ef_SE.panel_window_band(g06, -13.0, -7.0, 17.75, 5.2, 8.2, n_panes=3, mullions_per_pane=2, recess=0.20)
    # NE flat concrete patio wing: u in [-23.38, -15.67], v in [0.0, 17.75] (matches sat_z20_acc.jpg!)
    ef_SE.box(g06, -23.38, -15.67, -0.3, 17.75, 0.0, 0.52, "ACC_Beton_Deck")
    ef_SE.box(g06, -23.48, -15.67, 17.50, 17.85, 0.52, 1.15, "ACC_ACP_Putih")
    ef_SE.box(g06, -23.48, -23.15, 0.0, 17.85, 0.52, 1.15, "ACC_ACP_Putih")
    # SW flat terrace wing: u in [+5.02, +15.70], v in [0.0, 17.75] + 3 round outdoor patio umbrellas!
    ef_SE.box(g06, 5.02, 15.70, -0.3, 17.75, 0.0, 0.52, "ACC_Beton_Deck")
    ef_SE.box(g06, 5.02, 15.70, 0.0, 17.75, 0.52, 4.10, "ACC_ACP_Abu")
    ef_SE.box(g06, 4.95, 15.80, -0.3, 17.85, 4.10, 4.48, "ACC_Beton_Deck")
    for um_u, um_v in [(7.8, 12.2), (10.6, 13.8), (13.4, 15.2)]:
        up_b = ef_SE.p3(um_u, um_v, 4.48)
        up_t = ef_SE.p3(um_u, um_v, 6.75)
        g06.silinder(up_b, ef_SE.p3(um_u, um_v, 4.60), 0.36, "ACC_ACP_Charcoal", 10)
        g06.silinder(up_b, up_t, 0.045, "ACC_Stainless", 8)
        g06.bubut([(1.48, 0.0), (0.0, 0.55)], "ACC_Umbrella_Cream", 12, ef_SE.p3(um_u, um_v, 6.28))

    _make_part("06_Sayap_SE_Paviliun_Utama", g06, akar, c_sayap)

    # ================================================================ 07. SAYAP SE — LOBI SKYLIGHT 2x4 & TANGGA AMFITEATER
    g07 = Geo()
    ul0, ul1 = -15.67, 5.02
    vl0, vl1 = 17.75, 24.08
    # Portal frame columns & deep overhanging fascia canopy
    ef_SE.box(g07, ul0, ul0 + 1.35, vl0, vl1, 0.0, 9.55, "ACC_ACP_Putih")
    ef_SE.box(g07, ul1 - 1.35, ul1, vl0, vl1, 0.0, 9.55, "ACC_ACP_Putih")
    ef_SE.box(g07, ul0 - 0.15, ul1 + 0.15, vl1 - 1.10, vl1 + 0.35, 8.65, 9.65, "ACC_ACP_Putih")
    ef_SE.box(g07, ul0 - 0.15, ul1 + 0.15, vl0, vl1 + 0.35, 9.35, 9.68, "ACC_ACP_Putih")
    # 2x4 = 8-panel glazed skylight grid roof (matches sat_z20_acc.jpg & vid3 01:55!)
    ef_SE.box(g07, ul0 + 1.35, ul1 - 1.35, vl0 + 0.25, vl1 - 1.05, 8.95, 9.10, "ACC_Kaca_Skylight")
    for k in range(5):
        uk = ul0 + 1.35 + k * ((ul1 - ul0 - 2.70) / 4.0)
        ef_SE.box(g07, uk - 0.14, uk + 0.14, vl0, vl1 - 0.90, 8.68, 9.32, "ACC_ACP_Putih")
    vm_sky = 0.5 * (vl0 + 0.25 + vl1 - 1.05)
    ef_SE.box(g07, ul0 + 1.35, ul1 - 1.35, vm_sky - 0.14, vm_sky + 0.14, 8.68, 9.32, "ACC_ACP_Putih")
    # Grand interior-exterior stair base wall (left/right grey ACP walls + vertical wood-slat accent column!)
    ef_SE.box(g07, ul0 + 1.35, ul0 + 2.05, vl0, vl1 - 0.6, 0.0, 8.65, "ACC_ACP_Abu")
    ef_SE.box(g07, ul1 - 2.05, ul1 - 1.35, vl0, vl1 - 0.6, 0.0, 8.65, "ACC_ACP_Abu")
    # Upper black-marble landing wall & double doorway beneath warm wood-slat downlit soffit (vid3 01:55!)
    ef_SE.box(g07, ul0 + 1.8, ul1 - 1.8, vl0, vl0 + 0.55, 4.40, 8.80, "ACC_Granit_Hitam")
    ef_SE.box(g07, ul0 + 1.8, ul1 - 1.8, vl0, vl0 + 2.85, 7.65, 8.20, "ACC_Wood_Soffit")
    ef_SE.box(g07, -7.8, -2.8, vl0 + 0.45, vl0 + 0.72, 4.45, 7.25, "ACC_Kaca_Pintu")
    ef_SE.box(g07, -8.1, -2.5, vl0 + 0.42, vl0 + 0.75, 7.25, 7.55, "ACC_Stainless")

    # Tall vertical wood-slat accent wall column flanked by 2 circular UNAIR emblems (on right side wall — vid3 01:55!)
    ef_SE.box(g07, ul1 - 6.85, ul1 - 4.45, vl0 + 0.45, vl0 + 0.92, 0.5, 8.65, "ACC_Wood_Slat")
    for idx_m, um_e in enumerate((ul1 - 7.80, ul1 - 3.45)):
        ef_SE.box(g07, um_e - 0.72, um_e + 0.72, vl0 + 0.45, vl0 + 0.70, 6.20, 7.64, "ACC_ACP_Abu")
        uv_quad_on_frame(f"07b_Medali_Lobi_SE_{'L' if idx_m == 0 else 'R'}", ef_SE,
                         um_e - 0.62, um_e + 0.62, vl0 + 0.74, 6.30, 7.54, "ACC_Medali_Atap", akar, c_sayap)

    # Split 16-step grand amphitheater staircase (Left flight + Right flight) leaving center OPEN
    # for the 6 staggered white-edged warm wood-slat bench tiers (exact match to vid3 01:55!)
    n_st = 16
    z_st0, z_st1 = 0.08, 4.48
    dz_s = (z_st1 - z_st0) / n_st
    dv_s = (vl1 - 0.5 - (vl0 + 1.8)) / n_st
    for s in range(n_st):
        vs_f = vl1 - 0.5 - s * dv_s
        zt = z_st0 + (s + 1) * dz_s
        ef_SE.box(g07, ul0 + 1.9, -8.35, vl0 + 0.4, vs_f, z_st0, zt, "ACC_Granit_Terang")
        ef_SE.box(g07, -2.35, ul1 - 1.9, vl0 + 0.4, vs_f, z_st0, zt, "ACC_Granit_Terang")
        # Tiny warm recessed LED riser lights in no-shadow micro mesh
        for lu in (ul0 + 4.2, ul1 - 4.2):
            ef_SE.box(g_micro, lu - 0.06, lu + 0.06, vs_f - 0.02, vs_f + 0.03, zt - 0.14, zt - 0.05, "ACC_LED_Warm")
    # Upper landing connects across full width above step 16
    ef_SE.box(g07, -8.35, -2.35, vl0 + 0.4, vl0 + 1.8, z_st0, z_st1, "ACC_Granit_Terang")
    # 6 staggered warm wood-slat amphitheater seating benches down the open center channel!
    for bi in range(6):
        vb_f = vl1 - 0.55 - bi * 0.64
        zb = z_st0 + 0.34 + bi * 0.64
        # Crisp bright white-granite staggered tier riser block
        ef_SE.box(g07, -8.30, -2.40, vl0 + 1.75, vb_f, z_st0, zb + 0.36, "ACC_ACP_Putih")
        # Warm walnut wood-slat seat bench top + vertical front lip
        ef_SE.box(g07, -8.05, -2.65, vb_f - 0.54, vb_f + 0.04, zb + 0.36, zb + 0.50, "ACC_Wood_Slat")
        ef_SE.box(g07, -8.05, -2.65, vb_f - 0.56, vb_f - 0.44, zb + 0.10, zb + 0.36, "ACC_Wood_Slat")

    # Twin glass-and-stainless SLOPED handrails & parallelogram glass balustrades flanking center bench tiers!
    for hu in (-8.35, -2.35, ul0 + 2.25, ul1 - 2.25):
        pb = ef_SE.p3(hu, vl1 - 0.55, z_st0 + 0.95)
        pt = ef_SE.p3(hu, vl0 + 1.85, z_st1 + 0.95)
        g_micro.silinder(pb, pt, 0.032, "ACC_Stainless", 8)
        for fp in (0.0, 0.25, 0.50, 0.75, 1.0):
            vp = (vl1 - 0.55) * (1 - fp) + (vl0 + 1.85) * fp
            zp = z_st0 * (1 - fp) + z_st1 * fp
            g_micro.silinder(ef_SE.p3(hu, vp, zp), ef_SE.p3(hu, vp, zp + 0.95), 0.025, "ACC_Stainless", 8)
        # True sloped parallelogram glass panel following stairs cleanly!
        gl_pts = np.array([
            ef_SE.p3(hu, vl1 - 0.55, z_st0 + 0.12),
            ef_SE.p3(hu, vl0 + 1.85, z_st1 + 0.12),
            ef_SE.p3(hu, vl0 + 1.85, z_st1 + 0.90),
            ef_SE.p3(hu, vl1 - 0.55, z_st0 + 0.90),
        ], float)
        g_micro.tambah(gl_pts, [[0, 1, 2, 3]], "ACC_Kaca_Balustrade")

    _make_part("07_Sayap_SE_Lobi_Skylight_Amfiteater", g07, akar, c_sayap)

    # ================================================================ 08. SAYAP TIMUR — EKSPANSI 2024 (36.8 x 11.3 m)
    # Hall Bima Suci, Dewa Ruci, Bayu Tinara — 3-bay composition matching sat_z20_acc.jpg & acc03 02:23!
    g08 = Geo()
    # Ground-floor dark grey ACP + upper white ACP shell
    ef_NE.box(g08, -18.28, 18.51, -0.3, 11.34, 0.0, 4.45, "ACC_ACP_Abu")
    ef_NE.box(g08, -18.28, 18.51, -0.3, 11.34, 4.45, 8.15, "ACC_ACP_Putih")
    # North solid bay roof (-18.28..-6.20) & South solid bay roof (+6.20..+18.51)
    for ua, ub in [(-18.40, -6.10), (6.10, 18.62)]:
        ef_NE.box(g08, ua, ub, -0.2, 11.55, 8.15, 8.55, "ACC_ACP_Putih")
        # Low-slope standing-seam slate blue-grey metal roof
        sr_ob, sr_me, sr_bm, sr_uv = _make_uv_mesh_obj(
            f"08b_Atap_Timur_{'N' if ua < 0 else 'S'}", ["ACC_Roof_Slate"], akar, c_sayap
        )
        ef_NE.quad_uv(sr_bm, sr_uv, 0, ef_NE.p3(ua, 0.0, 8.88), ef_NE.p3(ub, 0.0, 8.88),
                      ef_NE.p3(ub, 11.50, 8.38), ef_NE.p3(ua, 11.50, 8.38), 0, 0, 1.6, 1.3)
        _finish_bm(sr_me, sr_bm)
    # Center glazed skylight atrium bay (-6.10..+6.10) — 3x4 grid!
    ef_NE.box(g08, -6.20, 6.20, -0.2, 11.50, 8.05, 8.20, "ACC_Kaca_Skylight")
    for k in range(5):
        uk = -6.10 + k * (12.20 / 4.0)
        ef_NE.box(g08, uk - 0.16, uk + 0.16, -0.1, 11.45, 7.92, 8.48, "ACC_ACP_Putih")
    for j in range(4):
        vj = 0.2 + j * (11.10 / 3.0)
        ef_NE.box(g08, -6.20, 6.20, vj - 0.14, vj + 0.14, 7.92, 8.48, "ACC_ACP_Putih")
    # Dark wood soffit lip & multi-pane acoustic hall windows facing East (GOR side)
    ef_NE.box(g08, -18.45, 18.65, 11.20, 11.65, 7.75, 8.20, "ACC_Wood_Soffit")
    for wu0, wu1 in [(-16.2, -8.2), (-4.4, 4.4), (8.2, 16.2)]:
        ef_NE.panel_window_band(g08, wu0, wu1, 11.34, 5.15, 7.55, n_panes=4, mullions_per_pane=2, recess=0.22)
        ef_NE.panel_window_band(g08, wu0, wu1, 11.34, 1.15, 3.85, n_panes=4, mullions_per_pane=2, recess=0.20)
    # Center East double exit door (open granite portal frame around glass doors!) & 3 granite steps
    ef_NE.box(g08, -2.15, -1.45, 11.30, 11.68, 0.48, 3.22, "ACC_Granit_Hitam")
    ef_NE.box(g08, 1.45, 2.15, 11.30, 11.68, 0.48, 3.22, "ACC_Granit_Hitam")
    ef_NE.box(g08, -2.15, 2.15, 11.30, 11.68, 2.86, 3.28, "ACC_Granit_Hitam")
    ef_NE.box(g08, -1.45, 1.45, 11.36, 11.42, 0.48, 2.86, "ACC_Interior_Marmer")
    ef_NE.box(g08, -1.45, 1.45, 11.44, 11.50, 0.50, 2.85, "ACC_Kaca_Pintu")
    ef_NE.box(g08, -0.04, 0.04, 11.48, 11.56, 0.50, 2.85, "ACC_Stainless")
    for si in range(3):
        ef_NE.box(g08, -2.4, 2.4, 11.34, 12.60 - si * 0.36, 0.0, (si + 1) * (Z_PLINTH / 3.0), "ACC_Granit_Step")
    _make_part("08_Sayap_Timur_Ekspansi_2024", g08, akar, c_sayap)

    # ================================================================ 09. SAYAP SW — RETAIL & 2 KANOPI (vid3 01:40)
    g09 = Geo()
    # Twin projecting rectangular dark-grey standing-seam canopies matching OSM & sat_z20_acc.jpg!
    canopies_sw = [(-19.24, -8.96, 5.12), (8.92, 19.32, 5.75)]
    for idx_k, (ua, ub, vp) in enumerate(canopies_sw):
        ef_SW.box(g09, ua - 0.12, ub + 0.12, -0.3, vp, 4.10, 4.78, "ACC_ACP_Charcoal")
        ef_SW.box(g09, ua + 0.25, ub - 0.25, 0.2, vp - 0.35, 4.04, 4.14, "ACC_Wood_Soffit")
        cr_ob, cr_me, cr_bm, cr_uv = _make_uv_mesh_obj(
            f"09b_Atap_Kanopi_SW_{idx_k}", ["ACC_Roof_Slate"], akar, c_sayap
        )
        ef_SW.quad_uv(cr_bm, cr_uv, 0, ef_SW.p3(ua, 0.0, 4.92), ef_SW.p3(ub, 0.0, 4.92),
                      ef_SW.p3(ub, vp, 4.72), ef_SW.p3(ua, vp, 4.72), 0, 0, 1.2, 0.9)
        _finish_bm(cr_me, cr_bm)
        # 2 square front columns per canopy
        for uc in (ua + 0.72, ub - 0.72):
            ef_SW.box(g09, uc - 0.28, uc + 0.28, vp - 0.85, vp - 0.29, 0.0, 4.15, "ACC_ACP_Putih")
            ef_SW.box(g09, uc - 0.32, uc + 0.32, vp - 0.89, vp - 0.25, 0.0, 0.48, "ACC_Granit_Step")
        # Glass entrance doors framed inside black granite jambs + lintel underneath canopy
        um = 0.5 * (ua + ub)
        ef_SW.box(g09, um - 2.65, um - 1.95, 0.0, 0.45, 0.48, 3.35, "ACC_Granit_Hitam")
        ef_SW.box(g09, um + 1.95, um + 2.65, 0.0, 0.45, 0.48, 3.35, "ACC_Granit_Hitam")
        ef_SW.box(g09, um - 2.65, um + 2.65, 0.0, 0.45, 2.95, 3.40, "ACC_Granit_Hitam")
        ef_SW.box(g09, um - 1.95, um + 1.95, 0.04, 0.12, 0.48, 2.95, "ACC_Interior_Marmer")
        ef_SW.box(g09, um - 1.95, um + 1.95, 0.14, 0.22, 0.50, 2.95, "ACC_Kaca_Pintu")
        ef_SW.box(g09, um - 0.04, um + 0.04, 0.20, 0.28, 0.50, 2.95, "ACC_Stainless")
        for si in range(3):
            ef_SW.box(g09, um - 3.0, um + 3.0, 0.0, 1.55 - si * 0.38, 0.0, (si + 1) * (Z_PLINTH / 3.0), "ACC_Granit_Step")

    # Recessed retail storefronts strip between twin canopies (u in [-8.96, +8.92])
    # Bay A: UNAIR STORE (+u left from outside), Bay B: BSI (center), Bay C: FamilyMart (-u right)
    ef_SW.box(g09, -8.96, 8.92, -0.2, 1.25, 4.45, 4.88, "ACC_ACP_Putih")
    for uc_r in (-8.4, -2.8, 2.8, 8.4):
        g09.silinder(
            ef_SW.p3(uc_r, 0.95, 0.14), ef_SW.p3(uc_r, 0.95, 4.45), 0.18, "ACC_ACP_Putih", 12
        )
    # Warm illuminated retail interiors visible behind glass display bays!
    for u_st0, u_st1 in [(3.2, 8.0), (-2.4, 2.4), (-8.0, -3.2)]:
        ef_SW.panel_window_band(g09, u_st0, u_st1, 0.12, 0.52, 3.30, n_panes=3, mullions_per_pane=1,
                                backing_mat="ACC_Interior_Marmer", glass_mat="ACC_Kaca_Pintu")
        # Subtle warm interior light band & shelf counters visible through glass
        ef_SW.box(g_micro, u_st0 + 0.35, u_st1 - 0.35, 0.16, 0.19, 3.02, 3.16, "ACC_LED_Warm")
        ef_SW.box(g09, u_st0 + 0.30, u_st1 - 0.30, 0.13, 0.17, 0.55, 1.38, "ACC_Wood_Slat")
    # Crisp fascia signboards facing outside!
    uv_quad_on_frame("09c_Sign_UNAIR_STORE", ef_SW, 2.95, 8.25, 1.28, 3.62, 4.82, "ACC_Sign_Store", akar, c_sayap)
    uv_quad_on_frame("09d_Sign_BSI", ef_SW, -2.65, 2.65, 1.28, 3.62, 4.82, "ACC_Sign_BSI", akar, c_sayap)
    # Minimal FamilyMart green/blue band on right bay
    ef_SW.box(g09, -8.25, -2.95, 1.20, 1.32, 3.65, 4.80, "ACC_ACP_Putih")
    ef_SW.box(g09, -8.25, -2.95, 1.26, 1.34, 4.50, 4.78, "ACC_Sign_Family")
    ef_SW.box(g09, -8.25, -2.95, 1.26, 1.34, 3.68, 3.92, "ACC_Rambu_Biru")

    _make_part("09_Sayap_SW_Retail_Kanopi", g09, akar, c_sayap)

    # ================================================================ 10. SAYAP BARAT VIP — FASAD 2L, GRANIT HITAM & CHEVRON 3D
    g10 = Geo()
    # Two-story flanking wing block: u in [-10.92, +9.77], v in [0.0, 10.18] (vid3 01:46 & 01:49!)
    # Lower floor: medium grey ACP; upper floor: architectural white ACP + overhanging dark wood soffit
    ef_NW.box(g10, -10.92, -3.20, -0.3, 10.18, 0.0, 4.55, "ACC_ACP_Abu")
    ef_NW.box(g10, -10.92, -3.20, -0.3, 10.18, 4.55, 8.70, "ACC_ACP_Putih")
    ef_NW.box(g10, -11.35, -3.10, -0.3, 10.85, 8.35, 8.95, "ACC_ACP_Putih")
    ef_NW.box(g10, -11.20, -3.20, 10.05, 10.70, 8.20, 8.38, "ACC_Wood_Soffit")

    # Right (South) flanking wing multi-pane grid windows (matches 25_vid3_2025_acc_wing_corner_pentagon_peak.jpg!)
    ef_NW.panel_window_band(g10, -9.8, -4.4, 10.18, 5.15, 7.80, n_panes=3, mullions_per_pane=2, recess=0.22)
    ef_NW.panel_window_band(g10, -9.6, -7.8, 10.18, 1.05, 3.85, n_panes=1, mullions_per_pane=1, recess=0.20)
    ef_NW.panel_window_band(g10, -6.4, -4.6, 10.18, 1.05, 3.85, n_panes=1, mullions_per_pane=1, recess=0.20)
    # South side (-u = -10.92) end wall windows — swap p0/p1 so outward normal points South (-t)!
    ef_sw_end = EdgeFrame("NW_end_S", ef_NW.p2(-10.92, 0.0), ef_NW.p2(-10.92, 10.18))
    ef_sw_end.panel_window_band(g10, -3.4, 3.2, 0.0, 5.15, 7.80, n_panes=3, mullions_per_pane=2, recess=0.22)
    ef_sw_end.panel_window_band(g10, -3.4, 3.2, 0.0, 1.05, 3.85, n_panes=2, mullions_per_pane=1, recess=0.20)

    # Center recessed atrium & North wing (u in [-3.20, +9.77])
    ef_NW.box(g10, -3.20, 9.77, -0.3, 10.18, 0.0, 8.95, "ACC_ACP_Putih")
    # Proud sculpted 6-column 3D white CHEVRON / ZIG-ZAG relief panel above canopy bay (vid3 01:49!)
    ef_NW.box(g10, -3.05, 4.35, 10.16, 10.28, 4.70, 8.45, "ACC_ACP_Abu")
    # Outer white framing ribs around recessed chevron niche
    ef_NW.box(g10, -3.15, 4.45, 10.16, 10.68, 8.32, 8.65, "ACC_ACP_Putih")
    ef_NW.box(g10, -3.15, 4.45, 10.16, 10.68, 4.55, 4.82, "ACC_ACP_Putih")
    ef_NW.box(g10, -3.15, -2.85, 10.16, 10.68, 4.55, 8.65, "ACC_ACP_Putih")
    ef_NW.box(g10, 4.15, 4.45, 10.16, 10.68, 4.55, 8.65, "ACC_ACP_Putih")
    n_cols_ch = 6
    col_w = 6.95 / n_cols_ch
    for ic in range(n_cols_ch):
        uc0 = -2.85 + ic * col_w
        ucm = uc0 + 0.5 * col_w
        uc1 = uc0 + col_w
        # 5 stacked 3D V-chevron protruding wedge fins per column!
        for iz in range(5):
            za = 4.86 + iz * 0.68
            zm = za + 0.34
            zb = za + 0.66
            pts_c = np.array([
                ef_NW.p3(uc0 + 0.04, 10.28, za), ef_NW.p3(ucm, 10.28, zm), ef_NW.p3(uc0 + 0.04, 10.28, zb),
                ef_NW.p3(uc0 + 0.04, 10.62, za), ef_NW.p3(ucm, 10.72, zm), ef_NW.p3(uc0 + 0.04, 10.62, zb),
            ], float)
            g10.tambah(pts_c, [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], "ACC_ACP_Putih")
            pts_c2 = np.array([
                ef_NW.p3(ucm, 10.28, zm), ef_NW.p3(uc1 - 0.04, 10.28, za), ef_NW.p3(uc1 - 0.04, 10.28, zb),
                ef_NW.p3(ucm, 10.72, zm), ef_NW.p3(uc1 - 0.04, 10.62, za), ef_NW.p3(uc1 - 0.04, 10.62, zb),
            ], float)
            g10.tambah(pts_c2, [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], "ACC_ACP_Putih")

    # Stepped POLISHED BLACK GRANITE VIP entrance portal FRAME (open doorway, vid3 01:31 & acc03 02:00!)
    # Outer jambs + header + inner stepped reveal mounted proud of wall v=10.18!
    ef_NW.box(g10, -2.95, -2.28, 10.16, 10.68, Z_PLINTH, 4.45, "ACC_Granit_Hitam")
    ef_NW.box(g10, 1.38, 2.05, 10.16, 10.68, Z_PLINTH, 4.45, "ACC_Granit_Hitam")
    ef_NW.box(g10, -2.95, 2.05, 10.16, 10.68, 3.82, 4.45, "ACC_Granit_Hitam")
    # Inner stepped dark granite bezel
    ef_NW.box(g10, -2.35, -2.02, 10.18, 10.56, Z_PLINTH, 3.86, "ACC_Granit_Hitam")
    ef_NW.box(g10, 1.12, 1.45, 10.18, 10.56, Z_PLINTH, 3.86, "ACC_Granit_Hitam")
    ef_NW.box(g10, -2.35, 1.45, 10.18, 10.56, 3.55, 3.86, "ACC_Granit_Hitam")
    # Lit marble lobby backing + sliding glass automatic doors + stainless sensor header!
    ef_NW.box(g10, -2.02, 1.12, 10.18, 10.22, Z_PLINTH + 0.02, 3.55, "ACC_Interior_Marmer")
    ef_NW.box(g_micro, -1.80, 0.90, 10.22, 10.25, 3.22, 3.38, "ACC_LED_Warm")
    ef_NW.box(g10, -2.02, 1.12, 10.26, 10.31, Z_PLINTH + 0.02, 3.55, "ACC_Kaca_Pintu")
    ef_NW.box(g10, -2.04, 1.14, 10.27, 10.45, 2.86, 3.12, "ACC_Stainless")
    for um_d in (-1.98, -0.45, 1.08):
        ef_NW.box(g10, um_d - 0.03, um_d + 0.03, 10.26, 10.36, Z_PLINTH, 3.55, "ACC_Stainless")
    # 3 translucent frosted circular UNAIR door decals (vid3 01:31!)
    for idx_f, uf in enumerate((-1.25, -0.45, 0.35)):
        uv_quad_on_frame(f"10b_Decal_Pintu_VIP_{idx_f}", ef_NW, uf - 0.32, uf + 0.32, 10.33,
                         Z_PLINTH + 1.12, Z_PLINTH + 1.76, "ACC_Decal_Pintu", akar, c_sayap)

    # Tall double-height white-mullion glass lobby side window flanking North of portal (acc03 02:00!)
    ef_NW.panel_window_band(g10, 2.55, 6.20, 10.18, Z_PLINTH, 4.10, n_panes=3, mullions_per_pane=1, recess=0.20,
                            glass_mat="ACC_Kaca_Pintu", backing_mat="ACC_Interior_Marmer")
    ef_NW.panel_window_band(g10, 6.60, 8.95, 10.18, 5.15, 7.80, n_panes=2, mullions_per_pane=1, recess=0.20)
    # 3 flamed dark granite entry steps + white-railing wheelchair ramp!
    for si in range(3):
        ef_NW.box(g10, -4.8, 5.2, 10.18, 11.75 - si * 0.42, 0.0, (si + 1) * (Z_PLINTH / 3.0), "ACC_Granit_Step")
    # Wheelchair ramp along North edge (u = 5.2..9.4)
    rp_pts = np.array([
        ef_NW.p3(5.2, 10.18, Z_PLINTH), ef_NW.p3(9.4, 10.18, 0.04),
        ef_NW.p3(9.4, 11.65, 0.04), ef_NW.p3(5.2, 11.65, Z_PLINTH),
    ], float)
    g10.tambah(rp_pts, [[0, 1, 2, 3]], "ACC_Granit_Step")
    g_micro.silinder(ef_NW.p3(5.2, 11.55, Z_PLINTH + 0.90), ef_NW.p3(9.4, 11.55, 0.94), 0.030, "ACC_Mullion_Putih", 8)
    for fp in (0.0, 0.33, 0.67, 1.0):
        up_r = 5.2 + fp * 4.2
        zp_r = Z_PLINTH * (1 - fp) + 0.04 * fp
        g_micro.silinder(ef_NW.p3(up_r, 11.55, zp_r), ef_NW.p3(up_r, 11.55, zp_r + 0.90), 0.025, "ACC_Mullion_Putih", 8)

    _make_part("10_Sayap_Barat_VIP_Fasad_Chevron", g10, akar, c_sayap)

    # ================================================================ 11. SAYAP BARAT VIP — KANOPI PORTE-COCHERE & SIGNAGE
    g11 = Geo()
    cu0, cu1 = -6.23, 4.08
    cv0, cv1 = 10.18, 22.28
    zc0, zc1 = 4.68, 5.42
    # Perimeter cantilevered silver-white ACP canopy frame with recessed 2x3 glass skylight cutout!
    ef_NW.box(g11, cu0, cu1, cv1 - 1.15, cv1, zc0, zc1, "ACC_ACP_Silver")
    ef_NW.box(g11, cu0, cu0 + 1.15, cv0, cv1 - 1.15, zc0, zc1, "ACC_ACP_Silver")
    ef_NW.box(g11, cu1 - 1.15, cu1, cv0, cv1 - 1.15, zc0, zc1, "ACC_ACP_Silver")
    ef_NW.box(g11, cu0, cu1, cv0, cv0 + 0.65, zc0, zc1, "ACC_ACP_Silver")
    # Recessed 2x3 glass skylight grid & dark steel beams (vid1 01:42 & acc03 00:25!)
    ef_NW.box(g11, cu0 + 1.15, cu1 - 1.15, cv0 + 0.65, cv1 - 1.15, zc0 + 0.42, zc0 + 0.50, "ACC_Kaca_Skylight")
    for k in range(4):
        vk = cv0 + 0.65 + k * ((cv1 - 1.15 - (cv0 + 0.65)) / 3.0)
        ef_NW.box(g11, cu0 + 1.15, cu1 - 1.15, vk - 0.12, vk + 0.12, zc0 + 0.18, zc0 + 0.56, "ACC_Baja_Gelap")
    um_c = 0.5 * (cu0 + cu1)
    ef_NW.box(g11, um_c - 0.12, um_c + 0.12, cv0 + 0.65, cv1 - 1.15, zc0 + 0.18, zc0 + 0.56, "ACC_Baja_Gelap")

    # Tall white angled corner pier on North (+u) side supporting bronze UNAIR emblem (vid1 01:42!)
    ef_NW.box(g11, cu1 - 0.20, cu1 + 2.15, cv1 - 2.35, cv1 + 0.15, 0.0, 8.95, "ACC_ACP_Silver")
    ef_NW.box(g11, cu1 - 0.24, cu1 + 2.20, cv1 - 2.40, cv1 + 0.20, 0.0, 0.72, "ACC_Granit_Step")
    # Bronze circular UNAIR emblem mounted right on outer West face of tall corner pier!
    uv_quad_on_frame("11b_Medali_Bronze_VIP", ef_NW, cu1 - 0.08, cu1 + 2.02, cv1 + 0.22,
                     6.35, 8.45, "ACC_Medali_Bronze", akar, c_sayap)

    # Secondary South steel support column + angled tubular corner strut (vid1 01:42 right edge!)
    g11.silinder(ef_NW.p3(cu0 + 0.65, cv1 - 0.65, 0.0), ef_NW.p3(cu0 + 0.65, cv1 - 0.65, zc0), 0.20, "ACC_ACP_Silver", 12)
    g11.silinder(ef_NW.p3(cu0 + 0.65, cv1 - 2.45, 0.0), ef_NW.p3(cu0 + 0.65, cv1 - 0.65, zc0), 0.10, "ACC_Stainless", 10)

    # 3 diagonal stainless tension tie-rods holding canopy back to chevron block (vid3 01:49!)
    for tr_u in (-4.8, -1.0, 2.8):
        p_can = ef_NW.p3(tr_u, cv1 - 1.25, zc1)
        p_wall = ef_NW.p3(tr_u, cv0 + 0.05, 8.30)
        g11.silinder(p_can, p_wall, 0.042, "ACC_Stainless", 10)
        pc_v, pw_v = np.array(p_can), np.array(p_wall)
        mid_t = pc_v + (pw_v - pc_v) * 0.35
        u_t = (pw_v - pc_v) / np.linalg.norm(pw_v - pc_v)
        g11.silinder(tuple(mid_t - u_t * 0.24), tuple(mid_t + u_t * 0.24), 0.072, "ACC_Stainless", 10)
        ef_NW.box(g11, tr_u - 0.14, tr_u + 0.14, cv1 - 1.40, cv1 - 1.10, zc1 - 0.02, zc1 + 0.20, "ACC_Baja_Gelap")

    # Raised 3D white channel letters "AIRLANGGA CONVENTION CENTER" atop West fascia (vid1 01:42!)
    ef_NW.font_3d("11c_Sign_AIRLANGGA_CONVENTION_CENTER", "AIRLANGGA CONVENTION CENTER",
                  um_c - 0.05, cv1 - 0.08, zc1 + 0.34, 0.56, "ACC_Huruf_Putih", akar, c_sayap,
                  max_w=9.2, extrude=0.06)
    # 2 black LED floodlight housings tucked behind/above fascia edges so ZERO letters are blocked!
    for fu in (um_c - 3.6, um_c + 3.4):
        ef_NW.box(g11, fu - 0.16, fu + 0.16, cv1 - 0.90, cv1 - 0.52, zc1, zc1 + 0.24, "ACC_Baja_Gelap")
        ef_NW.box(g_micro, fu - 0.12, fu + 0.12, cv1 - 0.53, cv1 - 0.49, zc1 + 0.04, zc1 + 0.20, "ACC_LED_Cool")

    _make_part("11_Sayap_Barat_VIP_Kanopi_Signage", g11, akar, c_sayap)

    # ================================================================ 12. INTERIOR AUDITORIUM & LOBI TERLIHAT
    g12 = Geo()
    # West VIP lobby marble interior & warm ceiling LED strips visible through glass doors/windows
    ef_NW.box(g12, -3.5, 6.4, 5.2, 9.55, Z_PLINTH - 0.02, Z_PLINTH + 0.04, "ACC_Interior_Marmer")
    ef_NW.box(g12, -3.5, 6.4, 5.2, 9.55, 4.18, 4.30, "ACC_ACP_Putih")
    for lu_i in (-1.2, 1.8, 4.5):
        ef_NW.box(g_micro, lu_i - 0.12, lu_i + 0.12, 6.0, 9.2, 4.12, 4.19, "ACC_LED_Warm")
    # East 2024 Hall Bima Suci curved blue & wood wave wall visible behind East windows (news141_04/06!)
    ef_NE.box(g12, -16.8, -7.2, 6.0, 10.6, 4.88, 5.00, "ACC_Interior_Marmer")
    for iw in range(7):
        uw = -16.0 + iw * 1.35
        ef_NE.box(g12, uw - 0.38, uw + 0.38, 7.6, 8.2, 5.00, 7.55, "ACC_Interior_Biru_Hall" if iw % 2 == 0 else "ACC_Wood_Slat")
    # Main auditorium golden-yellow & navy seating tier glimpse behind upper SE glass lobby doors (vid1 04:20!)
    ef_SE.box(g12, -13.5, 3.0, -5.0, -0.5, 4.48, 4.65, "ACC_Wood_Slat")
    for ir in range(4):
        vr = -1.6 - ir * 0.90
        zr = 4.65 + ir * 0.45
        ef_SE.box(g12, -12.8, 2.2, vr - 0.32, vr + 0.32, zr, zr + 0.65,
                  "ACC_Interior_Kursi_Kuning" if ir >= 2 else "ACC_Interior_Kursi_Biru")
    _make_part("12_Interior_Auditorium_Lobi_Terlihat", g12, akar, c_det)

    # ================================================================ 13. MEP — 4 LOUVER AC, TANGGA MONYET, TOREN
    g13 = Geo()
    # 4 large square industrial rooftop AC/exhaust louver units seated cleanly ON West wing flat roof (Z=8.95, vid3 01:46!)
    for idx_ac, u_ac in enumerate((-9.2, -7.3, -5.4, -3.5)):
        ef_NW.box(g13, u_ac - 0.78, u_ac + 0.78, 7.6, 9.2, 8.92, 10.50, "ACC_AC_Body")
        # Crisp 2D louver grille on outward West face
        uv_quad_on_frame(f"13b_Louver_AC_Barat_{idx_ac}", ef_NW, u_ac - 0.66, u_ac + 0.66, 9.22,
                         9.08, 10.36, "ACC_Louver", akar, c_det)
        ef_NW.box(g13, u_ac - 0.84, u_ac + 0.84, 7.54, 9.26, 10.50, 10.60, "ACC_Galvanized")

    # Matching rooftop AC condenser bank on North/East service ground pads
    for u_ac in (-16.0, -14.0, -12.0, 12.0, 14.0, 16.0):
        ef_N.box(g13, u_ac - 0.82, u_ac + 0.82, 0.50, 2.20, 0.14, 0.32, "ACC_Beton_Curb")
        ef_N.box(g13, u_ac - 0.72, u_ac + 0.72, 0.60, 2.10, 0.32, 1.72, "ACC_AC_Body")
        uv_quad_on_frame(f"13c_Louver_AC_Utara_{int(u_ac+20)}", ef_N, u_ac - 0.58, u_ac + 0.58, 2.12,
                         0.48, 1.56, "ACC_Louver", akar, c_det)

    # Caged vertical steel roof access ladder ("tangga monyet") bolted cleanly to West/SW wing corner wall (vid3 01:46!)
    ul_m, vl_m = -12.6, 0.42
    for ru in (ul_m - 0.24, ul_m + 0.24):
        g13.silinder(ef_NW.p3(ru, vl_m, 0.48), ef_NW.p3(ru, vl_m, 9.65), 0.032, "ACC_Stainless", 8)
    for rz in np.linspace(0.85, 9.45, 24):
        g13.silinder(ef_NW.p3(ul_m - 0.24, vl_m, float(rz)), ef_NW.p3(ul_m + 0.24, vl_m, float(rz)), 0.020, "ACC_Stainless", 6)
    # Safety cage hoops around upper portion (Z = 2.6..9.3 m)
    for cz_h in np.linspace(2.6, 9.3, 8):
        p_ctr = ef_NW.p2(ul_m, vl_m + 0.42)
        for k in range(10):
            a0 = -math.pi * 0.15 + k * (math.pi * 1.30 / 10.0)
            a1 = -math.pi * 0.15 + (k + 1) * (math.pi * 1.30 / 10.0)
            q0 = p_ctr + (-ef_NW.t * math.cos(a0) + ef_NW.n * math.sin(a0)) * 0.42
            q1 = p_ctr + (-ef_NW.t * math.cos(a1) + ef_NW.n * math.sin(a1)) * 0.42
            g13.silinder((float(q0[0]), float(q0[1]), float(cz_h)), (float(q1[0]), float(q1[1]), float(cz_h)), 0.018, "ACC_Galvanized", 6)
    for a_v in (-0.15, 0.25, 0.65, 1.05):
        ang = math.pi * a_v
        q = ef_NW.p2(ul_m, vl_m + 0.42) + (-ef_NW.t * math.cos(ang) + ef_NW.n * math.sin(ang)) * 0.42
        g13.silinder((float(q[0]), float(q[1]), 2.6), (float(q[0]), float(q[1]), 9.3), 0.016, "ACC_Galvanized", 6)

    # Rooftop blue water tank (toren) seated solidly ON West/SW wing flat roof (Z=8.95, ZERO floating!)
    ef_NW.box(g13, -10.4, -8.8, 1.4, 3.0, 8.90, 9.32, "ACC_Beton_Curb")
    g13.bubut([(0.68, 0.0), (0.68, 1.48), (0.58, 1.72), (0.20, 1.82), (0.0, 1.82)],
              "ACC_Toren_Biru", 16, ef_NW.p3(-9.6, 2.2, 9.32))
    _make_part("13_MEP_Louver_AC_Tangga_Monyet", g13, akar, c_det)

    # ================================================================ 14. DETAIL MIKRO NO-SHADOW
    # Includes warm downlights, door pull handles, LED strips, parking striping & twin-globe lamp heads
    for dx_l in np.linspace(-5.0, 3.0, 5):
        g_micro.silinder(ef_NW.p3(float(dx_l), 21.65, zc0 - 0.01), ef_NW.p3(float(dx_l), 21.65, zc0 + 0.01), 0.11, "ACC_LED_Warm", 10)
    for lx_s in np.linspace(-13.0, 3.0, 6):
        g_micro.silinder(ef_SE.p3(float(lx_s), 23.3, 8.63), ef_SE.p3(float(lx_s), 23.3, 8.66), 0.11, "ACC_LED_Warm", 10)
    # Stainless pull handles on VIP sliding door & SE upper door
    for dh_u in (-0.60, -0.30):
        g_micro.silinder(ef_NW.p3(dh_u, 10.36, Z_PLINTH + 0.85), ef_NW.p3(dh_u, 10.36, Z_PLINTH + 1.55), 0.022, "ACC_Stainless", 8)
    _make_part("14_Detail_Mikro_Railing_Lampu_NoShadow", g_micro, akar, c_det, shadow=False)

    # ================================================================ 15. VEGETASI (glb_v2 + SEMAK 3D)
    p15 = bpy.data.objects.new("15_Vegetasi_Pohon_Semak_GLBv2", None)
    p15.parent = akar
    c_veg.objects.link(p15)

    g15_bush = Geo()
    # Grounded dark-granite planter boxes + soil beds + 3D leafy tropical shrubs!
    bush_spots = [
        (ef_NW, -7.6, 12.2, 0.12), (ef_NW, -9.2, 12.8, 0.12),
        (ef_NW, 6.4, 13.0, 0.12), (ef_NW, 8.2, 13.0, 0.12),
        (ef_SE, -19.5, 20.5, 0.12), (ef_SE, 8.2, 20.5, 0.12), (ef_SE, 12.2, 20.5, 0.12),
        (ef_SW, -6.2, 3.2, 0.12), (ef_SW, 6.2, 3.2, 0.12),
    ]
    for ib, (ef_b, bu, bv, bz) in enumerate(bush_spots):
        ef_b.box(g15_bush, bu - 0.82, bu + 0.82, bv - 0.56, bv + 0.56, bz, bz + 0.34, "ACC_Granit_Step")
        ef_b.box(g15_bush, bu - 0.72, bu + 0.72, bv - 0.46, bv + 0.46, bz + 0.28, bz + 0.36, "ACC_Tanah")
        semak_daun_3d(g15_bush, ef_b.p3(bu, bv, bz + 0.34), rx=0.72, ry=0.52, tinggi=0.58, n_leaf=42, seed=500 + ib * 13)
    _make_part("15b_Semak_Planter_3D", g15_bush, p15, c_veg)

    # Shade trees faithfully placed around perimeter per sat_z20_acc.jpg (ZERO clipping into walls/roofs!)
    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    instance_glb_prop(
        pohon_glb, p15, c_veg,
        [
            # West / MERR perimeter trees (seated cleanly on lawn strip, clearing VIP & chevron views!)
            (-65.5,  32.5, 0.04,  20.0, 1.05),
            (-65.5,  -1.5, 0.04, 110.0, 0.96),
            (-54.0, -24.0, 0.04, 210.0, 1.10),
            (-36.0, -48.0, 0.04,  75.0, 1.05),
            # North alley green belt
            (-16.0,  55.5, 0.04, 140.0, 1.02),
            (  8.0,  56.0, 0.04, 240.0, 1.05),
            ( 32.0,  55.0, 0.04,  45.0, 1.10),
            # East GOR buffer trees
            ( 61.5,  32.0, 0.04,  15.0, 1.08),
            ( 62.5,  -4.0, 0.04, 185.0, 1.06),
            ( 60.5, -34.0, 0.04,  95.0, 1.02),
            # South park edge
            (  4.0, -61.5, 0.04, 300.0, 1.10),
        ],
    )
    palem_glb = GLB_V2_DIR / "alam" / "palem_raja_detail.glb"
    instance_glb_prop(
        palem_glb, p15, c_veg,
        [
            (*ef_NW.p3(-11.2, 24.0, 0.06)[:3], 30.0, 0.68),
            (*ef_NW.p3(  7.8, 19.6, 0.06)[:3], 150.0, 0.65),
            (*ef_SW.p3(-21.2, 6.2, 0.06)[:3],  70.0, 0.64),
            (*ef_SW.p3( 21.4, 6.8, 0.06)[:3], 220.0, 0.64),
            (*ef_SE.p3(-18.5, 25.5, 0.06)[:3], 100.0, 0.66),
            (*ef_SE.p3(  8.5, 25.5, 0.06)[:3], 290.0, 0.66),
        ],
    )

    # ================================================================ 16. PERABOT, LAMPU, BANGKU & HIDRAN (glb_v2)
    p16 = bpy.data.objects.new("16_Perabot_Bollard_Bangku_Hidran_GLBv2", None)
    p16.parent = akar
    c_veg.objects.link(p16)

    g16_poles = Geo()
    lamp_locs = [
        ef_NW.p3(-8.5, 25.5, 0.0), ef_NW.p3(7.2, 25.5, 0.0),
        ef_SW.p3(-15.0, 16.0, 0.0), ef_SW.p3(12.0, 16.0, 0.0),
        ef_SE.p3(-22.0, 29.0, 0.0), ef_SE.p3(12.0, 29.0, 0.0),
        ef_NE.p3(-16.0, 16.5, 0.0), ef_NE.p3(16.0, 16.5, 0.0),
    ]
    for lx, ly, lz in lamp_locs:
        g16_poles.silinder((lx, ly, lz), (lx, ly, lz + 4.45), 0.075, "ACC_Baja_Gelap", 10, r2=0.05)
        g16_poles.batang((lx - 0.56, ly, lz + 4.35), (lx + 0.56, ly, lz + 4.35), 0.048, 0.048, "ACC_Baja_Gelap")
        for dx_g in (-0.56, 0.56):
            g16_poles.bola((lx + dx_g, ly, lz + 4.72), 0.21, "ACC_Lampu_Globe", 12, 8)
    _make_part("16b_Tiang_Lampu_Jalan", g16_poles, p16, c_veg)

    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "bangku_detail.glb", p16, c_veg,
        [
            (*ef_SW.p3(-4.0, 6.2, 0.12)[:3], math.degrees(ef_SW.rot_z), 1.0),
            (*ef_SW.p3( 4.0, 6.2, 0.12)[:3], math.degrees(ef_SW.rot_z), 1.0),
            (*ef_SE.p3(-20.0, 14.0, 0.52)[:3], math.degrees(ef_SE.rot_z), 1.0),
        ],
    )
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "tempat_sampah_detail.glb", p16, c_veg,
        [
            (*ef_NW.p3(-5.8, 11.4, 0.12)[:3], 0.0, 1.0),
            (*ef_NW.p3( 5.8, 11.4, 0.12)[:3], 0.0, 1.0),
            (*ef_SW.p3(-0.2, 5.2, 0.12)[:3], 0.0, 1.0),
            (*ef_SE.p3(-16.2, 22.8, 0.12)[:3], 0.0, 1.0),
        ],
    )
    instance_glb_prop(
        GLB_V2_DIR / "perabot" / "hidran_detail.glb", p16, c_veg,
        [
            (*ef_NW.p3(9.8, 12.2, 0.12)[:3], math.degrees(ef_NW.rot_z), 1.0),
            (*ef_NE.p3(19.5, 4.5, 0.12)[:3], math.degrees(ef_NE.rot_z), 1.0),
        ],
    )
    # Clean 16-node top-level hierarchy under ACC_UNAIR_Root: nest every 0Xb/c/d sub-mesh inside its numbered parent!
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
    print(f"[ACC] Top-level named parts under ACC_UNAIR_Root: {len(akar.children)}")
    return akar, EF


def export_and_render():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    akar, EF = build_acc_unair()

    total_v = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == 'MESH')
    total_t = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    print(f"[ACC] Scene mesh stats: {total_v:,} verts, {total_t:,} tris")

    # Pack all images before saving / exporting
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass

    out_glb = OUT_DIR / "acc_unair_detail.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format='GLB',
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_apply=True,
    )
    print(f"[ACC] Exported {out_glb} ({out_glb.stat().st_size / (1024 * 1024):.2f} MB)")

    out_blend = OUT_DIR / "acc_unair_detail.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"[ACC] Saved {out_blend}")

    # Render-only 8000x8000 m procedural Surabaya horizon plane (ADDED AFTER GLB EXPORT & BLEND SAVE!)
    render_dir = OUT_DIR / "renders" / "acc_unair"
    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene

    bm_h = bmesh.new()
    sh = 4000.0
    bm_h.faces.new((
        bm_h.verts.new((-sh, -sh, -0.15)), bm_h.verts.new((sh, -sh, -0.15)),
        bm_h.verts.new((sh, sh, -0.15)), bm_h.verts.new((-sh, sh, -0.15)),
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
    ns.inputs["Scale"].default_value = 0.0025
    ns.inputs["Detail"].default_value = 3.0
    rmp = nth.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.28
    rmp.color_ramp.elements[0].color = _srgb_to_lin("#566450")
    rmp.color_ramp.elements[1].position = 0.72
    rmp.color_ramp.elements[1].color = _srgb_to_lin("#6c7268")
    nth.links.new(tch.outputs["Object"], ns.inputs["Vector"])
    nth.links.new(ns.outputs["Fac"], rmp.inputs["Fac"])
    nth.links.new(rmp.outputs["Color"], bh.inputs["Base Color"])
    nth.links.new(bh.outputs["BSDF"], oh.inputs["Surface"])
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

    world = bpy.data.worlds.new("Sky_ACC")
    scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.24
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(38)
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
    sun_o.rotation_euler = (math.radians(44), math.radians(14), math.radians(-58))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam")
    cam.clip_end = 10000
    cam_o = bpy.data.objects.new("Cam", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    only_views = {v.strip() for v in os.environ.get("ACC_ONLY", "").split(",") if v.strip()}

    def shoot(pos, tgt, name, lens=26, ortho_scale=None, rot_z_deg=None):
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
        print(f"[ACC] Rendered {name}")

    ef_NW, ef_SE, ef_SW, ef_NE, ef_N = EF["NW"], EF["SE"], EF["SW"], EF["NE"], EF["N"]

    # 12 QA Verification Views (1440x900)
    shoot((-88.0, -78.0, 26.0), (0.0, -4.0, 12.0), "01_hero_sw_merr_34.png", lens=26)
    shoot((78.0, -88.0, 24.0), (6.0, -8.0, 11.0), "02_hero_se_main_entrance_34.png", lens=26)
    shoot((-108.0, 42.0, 56.0), (-4.0, 4.0, 10.0), "03_aerial_west_plaza_angle.png", lens=28)
    shoot((-92.0, -96.0, 58.0), (0.0, 0.0, 10.0), "04_aerial_sw_merr_angle.png", lens=28)
    shoot((0.0, 102.0, 26.0), (0.0, 24.0, 12.0), "05_side_north_rear.png", lens=26)
    shoot((106.0, 28.0, 26.0), (26.0, 4.0, 10.0), "06_side_east_2024_wing.png", lens=26)
    shoot((0.0, -2.0, 180.0), (0.0, -2.0, 0.0), "07_topdown_satellite_match.png", ortho_scale=152.0, rot_z_deg=0.0)
    # 08: West VIP portal, bronze emblem pier, raised 3D lettering & chevron tie-rods (unobstructed!)
    shoot(ef_NW.p3(-2.5, 31.8, 3.9), ef_NW.p3(0.4, 13.0, 5.2), "08_closeup_west_vip_portal_sign.png", lens=23)
    # 09: SE skylight lobby & grand amphitheater staircase
    shoot(ef_SE.p3(-5.2, 32.0, 3.9), ef_SE.p3(-5.2, 17.8, 4.5), "09_closeup_se_amphitheater_lobby.png", lens=23)
    # 10: SW storefronts (UNAIR STORE / BSI) & twin canopies
    shoot(ef_SW.p3(0.0, 15.8, 2.8), ef_SW.p3(0.0, 1.0, 2.6), "10_closeup_sw_storefronts.png", lens=24)
    # 11: West/SW wing corner: 3D chevron relief, 2L ACP, 4 industrial AC louvers, caged ladder, water tank & 5-tier finial
    shoot(ef_NW.p3(-14.2, 17.2, 3.8), ef_NW.p3(-4.2, 6.0, 8.8), "11_closeup_wing_ac_ladder_finial.png", lens=21)
    # 12: Pentagon roof apex, 5-tier finial, diamond collar & UNAIR medallions
    shoot((-38.0, -42.0, 42.0), (0.0, 0.0, 23.0), "12_closeup_roof_apex_medallions.png", lens=28)


if __name__ == "__main__":
    export_and_render()
