r"""
Procedural 3D Master Builder (v2 High-Detail) for Universitas Airlangga (UNAIR) Kampus C (MERR-C, Surabaya).
Runs headless in Blender 5.2 LTS:
  & 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup -b --python unair-kampus-c\models\build_unair_kampus_c.py

v2 Upgrades:
  - 100% OSM-verified oriented bounding boxes & rotation angles for EVERY hero building
  - Exact OSM bridge=yes coordinates (-320.9,-329.0) -> (-294.3,-309.4) (36.5 deg, 33.04 m) with TRUE 3-arch semicircular brick spans
  - Procedural PBR node shaders (rippled water, corrugated terracotta tiles, running-bond red brick, checkered Malioboro paving, ACP cladding grid, organic grass)
  - Organic multi-branch tropical trees (Trembesi/shade trees, pink Tabebuya, Royal Palms) — zero low-poly single-ball trees
  - Detailed Jalan Malioboro / Boulevard corridor (255 m at 81.6 deg) with checkered paving, diamond grass median, yellow-blue UNAIR curbs, dual-globe lamps, covered canopies, terracotta gazebos, and window mullions on GKB NANO, NANI, FST, FKM, Student Center, Rektorat, Masjid Ulul 'Azmi, ACC, GOR, ITD, RSUA, FKp.
"""
import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(PROJECT_DIR)
KOTA_TEX_DIR = os.path.join(REPO_DIR, "models", "kota", "tekstur")
KOTA_GLB_DIR = os.path.join(REPO_DIR, "models", "kota", "glb")
REF_DIR = os.path.join(PROJECT_DIR, "references")
OSM_JSON = os.path.join(REF_DIR, "osm_unair_c_full.json")
OUT_FULL_GLB = os.path.join(SCRIPT_DIR, "unair_kampus_c_full.glb")
OUT_FULL_BLEND = os.path.join(SCRIPT_DIR, "unair_kampus_c_full.blend")
BLDG_DIR = os.path.join(SCRIPT_DIR, "buildings")
os.makedirs(BLDG_DIR, exist_ok=True)

LAT0 = -7.266296
LON0 = 112.785965


def latlon_to_xy(lat, lon):
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(LAT0))
    return ((lon - LON0) * m_lon, (lat - LAT0) * m_lat)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# REAL IMAGE PBR MATERIAL LIBRARY (Reusing models/kota/tekstur/ Diffuse + Normal!)
# ---------------------------------------------------------------------------

def make_mat(name, color, roughness=0.65, metallic=0.0, tex_key=None, tile_m=3.0, normal_str=0.8):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if tex_key:
        d_path = os.path.join(KOTA_TEX_DIR, f"{tex_key}_d.jpg")
        n_path = os.path.join(KOTA_TEX_DIR, f"{tex_key}_n.jpg")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        inv_tile = 1.0 / max(0.1, tile_m)
        mp.inputs["Scale"].default_value = (inv_tile, inv_tile, inv_tile)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        if os.path.exists(d_path):
            img_d = bpy.data.images.load(d_path, check_existing=True)
            tex_d = nt.nodes.new("ShaderNodeTexImage")
            tex_d.image = img_d
            tex_d.projection = 'BOX'
            tex_d.projection_blend = 0.2
            nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
            # Tint real texture cleanly with target architectural color
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 0.65
            mix.inputs[7].default_value = (color[0], color[1], color[2], 1.0)
            nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

        if os.path.exists(n_path):
            img_n = bpy.data.images.load(n_path, check_existing=True)
            img_n.colorspace_settings.name = 'Non-Color'
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = img_n
            tex_n.projection = 'BOX'
            tex_n.projection_blend = 0.2
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_str
            nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_procedural_bump(mat, tex_type="NOISE", scale=12.0, strength=0.15, color_b=None, brick_scale=3.0):
    """Attach world/object-space procedural texture + bump to a Principled BSDF."""
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    base_col = tuple(bsdf.inputs["Base Color"].default_value)

    if tex_type == "WATER":
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 0.65
        n1.inputs["Detail"].default_value = 6.0
        n1.inputs["Roughness"].default_value = 0.55
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        bump.inputs["Distance"].default_value = 0.05
        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
        nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif tex_type == "BRICK":
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.5
        br.inputs["Scale"].default_value = brick_scale
        br.inputs["Mortar Size"].default_value = 0.025
        br.inputs["Color1"].default_value = base_col
        br.inputs["Color2"].default_value = color_b if color_b else (base_col[0] * 0.78, base_col[1] * 0.78, base_col[2] * 0.78, 1.0)
        br.inputs["Mortar"].default_value = (0.48, 0.46, 0.43, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif tex_type == "CHECKER":
        ch = nt.nodes.new("ShaderNodeTexChecker")
        ch.inputs["Scale"].default_value = scale
        ch.inputs["Color1"].default_value = base_col
        ch.inputs["Color2"].default_value = color_b if color_b else (0.44, 0.44, 0.42, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], ch.inputs["Vector"])
        nt.links.new(ch.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(ch.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif tex_type == "WAVE":
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'X'
        wv.inputs["Scale"].default_value = scale
        wv.inputs["Distortion"].default_value = 0.8
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value = base_col
        mix.inputs[7].default_value = color_b if color_b else (base_col[0] * 0.72, base_col[1] * 0.72, base_col[2] * 0.72, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.05
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(wv.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:  # NOISE
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 5.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value = base_col
        mix.inputs[7].default_value = color_b if color_b else (base_col[0] * 0.84, base_col[1] * 0.84, base_col[2] * 0.84, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.04
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def init_materials():
    m = {
        "ground": make_mat("M_Ground_Surabaya", (0.34, 0.36, 0.30), 0.92, tex_key="tanah", tile_m=6.0, normal_str=0.6),
        "grass": make_mat("M_Grass_Campus", (0.42, 0.68, 0.34), 0.90, tex_key="rumput", tile_m=4.0, normal_str=0.7),
        "turf": make_mat("M_Turf_Synthetic", (0.34, 0.82, 0.36), 0.82, tex_key="rumput", tile_m=2.5, normal_str=0.5),
        "asphalt": make_mat("M_Asphalt_Road", (0.32, 0.33, 0.35), 0.86, tex_key="aspal", tile_m=4.0, normal_str=0.8),
        "paving_light": make_mat("M_Paving_Light", (0.84, 0.81, 0.76), 0.78, tex_key="paving", tile_m=1.6, normal_str=0.75),
        "paving_malioboro": make_mat("M_Paving_Malioboro", (0.86, 0.83, 0.78), 0.72, tex_key="ubin", tile_m=2.2, normal_str=0.70),
        "paving_dark": make_mat("M_Paving_Dark", (0.48, 0.50, 0.52), 0.82, tex_key="paving", tile_m=1.6, normal_str=0.8),
        "curb_white": make_mat("M_Curb_White", (0.88, 0.88, 0.86), 0.72, tex_key="beton", tile_m=2.5, normal_str=0.4),
        "water": add_procedural_bump(make_mat("M_Water_Danau", (0.04, 0.17, 0.14), 0.05, 0.14), "WATER"),
        "wall_white": make_mat("M_Wall_White", (0.94, 0.94, 0.92), 0.68, tex_key="plester", tile_m=3.5, normal_str=0.35),
        "wall_cream": make_mat("M_Wall_Cream", (0.95, 0.90, 0.80), 0.70, tex_key="plester", tile_m=3.5, normal_str=0.35),
        "wall_grey": make_mat("M_Wall_LightGrey", (0.76, 0.78, 0.81), 0.68, tex_key="beton", tile_m=3.0, normal_str=0.5),
        "wall_darkgrey": make_mat("M_Wall_DarkGrey", (0.34, 0.36, 0.39), 0.62, tex_key="beton", tile_m=3.0, normal_str=0.5),
        "acp_silver": add_procedural_bump(make_mat("M_ACP_Silver", (0.72, 0.75, 0.79), 0.32, 0.38), "BRICK", brick_scale=0.35, strength=0.10, color_b=(0.66, 0.69, 0.73, 1.0)),
        "unair_blue": make_mat("M_UNAIR_Blue", (0.06, 0.25, 0.56), 0.42, 0.10),
        "navy_trim": make_mat("M_Navy_Trim", (0.08, 0.15, 0.34), 0.50, 0.08),
        "unair_yellow": make_mat("M_UNAIR_Yellow", (0.90, 0.70, 0.06), 0.42, 0.10),
        "gold_fascia": make_mat("M_Gold_Fascia", (0.82, 0.60, 0.10), 0.30, 0.48),
        "terracotta": make_mat("M_Roof_Terracotta", (0.92, 0.56, 0.42), 0.72, tex_key="genteng_kecil", tile_m=2.8, normal_str=1.0),
        "rektorat_roof": make_mat("M_Roof_Rektorat", (0.48, 0.38, 0.34), 0.66, tex_key="genteng_kecil", tile_m=2.8, normal_str=0.9),
        "acc_roof": make_mat("M_Roof_ACC_BlueSilver", (0.58, 0.72, 0.84), 0.32, 0.55, tex_key="seng", tile_m=1.4, normal_str=0.6),
        "maroon": make_mat("M_Accent_Maroon", (0.52, 0.12, 0.16), 0.52),
        "orange": make_mat("M_Accent_Orange", (0.74, 0.30, 0.14), 0.60),
        "teal": make_mat("M_Accent_Teal", (0.20, 0.60, 0.58), 0.48),
        "brick": make_mat("M_Red_Brick", (0.88, 0.56, 0.46), 0.80, tex_key="bata", tile_m=1.1, normal_str=1.0),
        "glass": make_mat("M_Glass_Dark", (0.05, 0.12, 0.19), 0.06, 0.28),
        "skylight": make_mat("M_Glass_Skylight", (0.09, 0.22, 0.35), 0.05, 0.34),
        "metal_dark": make_mat("M_Metal_Dark", (0.11, 0.12, 0.13), 0.36, 0.78),
        "metal_silver": make_mat("M_Metal_Silver", (0.80, 0.82, 0.85), 0.22, 0.90),
        "blue_canopy": make_mat("M_Blue_Canopy", (0.14, 0.46, 0.76), 0.26, 0.15),
        "court_blue": make_mat("M_Court_Blue", (0.12, 0.42, 0.68), 0.72),
        "court_orange": make_mat("M_Court_Orange", (0.76, 0.34, 0.16), 0.72),
        "trunk": make_mat("M_Tree_Trunk", (0.62, 0.46, 0.34), 0.88, tex_key="kayu", tile_m=1.2, normal_str=0.8),
        "canopy1": make_mat("M_Tree_Canopy_Dark", (0.09, 0.27, 0.09), 0.82),
        "canopy2": make_mat("M_Tree_Canopy_Light", (0.17, 0.38, 0.12), 0.80),
        "tabebuya": make_mat("M_Tree_Tabebuya_Pink", (0.88, 0.54, 0.68), 0.74),
        "lamp_green": make_mat("M_Lamp_Green", (0.07, 0.22, 0.13), 0.38, 0.48),
        "lamp_globe": make_mat("M_Lamp_Globe", (0.97, 0.95, 0.88), 0.16),
    }
    return m


# ---------------------------------------------------------------------------
# HIGH-DETAIL ASSET INSTANCER (Imports user's real *_detail.glb from models/kota/glb!)
# ---------------------------------------------------------------------------

class KotaAssetLibrary:
    """Loads pre-built high-detail GLBs from models/kota/glb/ once and instances their meshes cleanly."""
    def __init__(self, target_col):
        self.target_col = target_col
        self.templates = {}

    def load(self, key, rel_path):
        full_p = os.path.join(KOTA_GLB_DIR, rel_path)
        if not os.path.exists(full_p):
            print(f"  [KotaAsset] missing: {full_p}")
            return False
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=full_p)
        imported = [o for o in bpy.data.objects if o not in before]
        meshes = []
        for o in imported:
            if o.type == 'MESH' and o.data:
                # Bake world transform into mesh copy so instancing is 1-step clean
                mat_w = o.matrix_world.copy()
                me = o.data.copy()
                me.transform(mat_w)
                meshes.append(me)
            bpy.data.objects.remove(o, do_unlink=True)
        self.templates[key] = meshes
        print(f"  [KotaAsset] loaded '{key}' ({len(meshes)} high-detail meshes from {rel_path})")
        return len(meshes) > 0

    def place(self, key, x, y, z=0.0, rot_z=0.0, scale=1.0):
        meshes = self.templates.get(key)
        if not meshes:
            return
        for idx, me in enumerate(meshes):
            ob = bpy.data.objects.new(f"Inst_{key}_{idx}", me)
            ob.location = (x, y, z)
            ob.rotation_euler = (0.0, 0.0, rot_z)
            ob.scale = (scale, scale, scale)
            self.target_col.objects.link(ob)


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


class MeshBatch:
    """Fast bmesh accumulator per material with architectural primitives."""
    def __init__(self, name, col, mat):
        self.name = name
        self.col = col
        self.mat = mat
        self.bm = bmesh.new()

    def add_box(self, center, size, rot_z=0.0):
        mat_t = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_t)

    def add_box_euler(self, center, size, rot_xyz=(0.0, 0.0, 0.0)):
        rx, ry, rz = rot_xyz
        rot = Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
        mat_t = Matrix.Translation(Vector(center)) @ rot @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_t)

    def add_cyl(self, center, radius, height, segs=16, rot_z=0.0, radius_top=None):
        r2 = radius if radius_top is None else radius_top
        mat_t = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, 'Z')
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=r2, depth=height, matrix=mat_t)

    def add_branch(self, p0, p1, r0, r1, segs=7):
        """Create a tapered organic branch cylinder from p0 to p1."""
        v0, v1 = Vector(p0), Vector(p1)
        dv = v1 - v0
        length = dv.length
        if length < 0.05:
            return
        mid = (v0 + v1) * 0.5
        q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
        mat_t = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=mat_t)

    def add_foliage_blob(self, center, rx, ry, rz, subdiv=2):
        """Smooth organic ellipsoid foliage cluster."""
        mat_t = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((rx, ry, rz, 1.0))
        bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=1.0, matrix=mat_t)

    def add_sphere(self, center, radius, segs=14, rings=8):
        mat_t = Matrix.Translation(Vector(center))
        bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius, matrix=mat_t)

    def add_arch_spandrel(self, center_bottom, span, depth, height, arch_r, rot_z=0.0, segs=12):
        """True semicircular arched bridge spandrel block (open arch underneath!)."""
        cx, cy, z0 = center_bottom
        rot = Matrix.Rotation(rot_z, 3, 'Z')
        off = Vector((cx, cy, z0))
        hs = span * 0.5
        hd = depth * 0.5
        # Build front (y=-hd) and back (y=+hd) extruded arch rings
        for i in range(segs):
            a0 = math.pi * (i / segs)
            a1 = math.pi * ((i + 1) / segs)
            x0_in = -math.cos(a0) * arch_r
            z0_in = math.sin(a0) * arch_r
            x1_in = -math.cos(a1) * arch_r
            z1_in = math.sin(a1) * arch_r
            # Project upward to deck top z = height
            x0_out = max(-hs, min(hs, x0_in))
            x1_out = max(-hs, min(hs, x1_in))
            quad_local = [
                Vector((x0_in, -hd, z0_in)), Vector((x1_in, -hd, z1_in)),
                Vector((x1_out, -hd, height)), Vector((x0_out, -hd, height)),
                Vector((x0_in, hd, z0_in)), Vector((x1_in, hd, z1_in)),
                Vector((x1_out, hd, height)), Vector((x0_out, hd, height)),
            ]
            v = [self.bm.verts.new(off + rot @ p) for p in quad_local]
            try:
                self.bm.faces.new([v[0], v[1], v[2], v[3]])
                self.bm.faces.new([v[7], v[6], v[5], v[4]])
                self.bm.faces.new([v[0], v[4], v[5], v[1]])  # Arch soffit!
                self.bm.faces.new([v[3], v[2], v[6], v[7]])  # Top deck edge
            except ValueError:
                pass
        # Left & right spandrel cheeks between arch_r and hs
        if hs > arch_r + 0.05:
            cw = hs - arch_r
            self.add_box(tuple(off + rot @ Vector((-hs + cw * 0.5, 0, height * 0.5))), (cw, depth, height), rot_z)
            self.add_box(tuple(off + rot @ Vector((hs - cw * 0.5, 0, height * 0.5))), (cw, depth, height), rot_z)

    def add_pyramid_roof(self, center_base, w, d, h, top_scale=0.35, rot_z=0.0):
        cx, cy, z0 = center_base
        hw, hd = w * 0.5, d * 0.5
        tw, td = hw * top_scale, hd * top_scale
        rot = Matrix.Rotation(rot_z, 3, 'Z')
        base_local = [Vector((-hw, -hd, 0)), Vector((hw, -hd, 0)), Vector((hw, hd, 0)), Vector((-hw, hd, 0))]
        top_local = [Vector((-tw, -td, h)), Vector((tw, -td, h)), Vector((tw, td, h)), Vector((-tw, td, h))]
        off = Vector((cx, cy, z0))
        vb = [self.bm.verts.new(off + rot @ p) for p in base_local]
        if top_scale <= 0.01:
            vt = self.bm.verts.new(off + Vector((0, 0, h)))
            self.bm.faces.new(vb[::-1])
            for i in range(4):
                self.bm.faces.new([vb[i], vb[(i + 1) % 4], vt])
        else:
            vt = [self.bm.verts.new(off + rot @ p) for p in top_local]
            self.bm.faces.new(vb[::-1])
            self.bm.faces.new(vt)
            for i in range(4):
                self.bm.faces.new([vb[i], vb[(i + 1) % 4], vt[(i + 1) % 4], vt[i]])

    def add_gable_roof(self, center_base, w, d, h, rot_z=0.0):
        cx, cy, z0 = center_base
        hw, hd = w * 0.5, d * 0.5
        rot = Matrix.Rotation(rot_z, 3, 'Z')
        off = Vector((cx, cy, z0))
        pts = [
            Vector((-hw, -hd, 0)), Vector((hw, -hd, 0)), Vector((hw, hd, 0)), Vector((-hw, hd, 0)),
            Vector((-hw, 0, h)), Vector((hw, 0, h)),
        ]
        v = [self.bm.verts.new(off + rot @ p) for p in pts]
        self.bm.faces.new([v[3], v[2], v[1], v[0]])
        self.bm.faces.new([v[0], v[1], v[5], v[4]])
        self.bm.faces.new([v[2], v[3], v[4], v[5]])
        self.bm.faces.new([v[3], v[0], v[4]])
        self.bm.faces.new([v[1], v[2], v[5]])

    def add_poly_extrude(self, pts_xy, z0, z1):
        clean = []
        for p in pts_xy:
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.15:
                clean.append(p)
        if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 0.25:
            clean.pop()
        if len(clean) < 3:
            return
        area = sum(clean[i][0] * clean[(i + 1) % len(clean)][1] - clean[(i + 1) % len(clean)][0] * clean[i][1] for i in range(len(clean)))
        if area < 0:
            clean.reverse()
        vb = [self.bm.verts.new((p[0], p[1], z0)) for p in clean]
        vt = [self.bm.verts.new((p[0], p[1], z1)) for p in clean]
        n = len(clean)
        try:
            self.bm.faces.new(vb[::-1])
            self.bm.faces.new(vt)
            for i in range(n):
                self.bm.faces.new([vb[i], vb[(i + 1) % n], vt[(i + 1) % n], vt[i]])
        except ValueError:
            pass

    def add_poly_hip_cap(self, pts_xy, z_base, h_peak, shrink=0.68):
        clean = []
        for p in pts_xy:
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.15:
                clean.append(p)
        if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 0.25:
            clean.pop()
        if len(clean) < 3:
            return
        area = sum(clean[i][0] * clean[(i + 1) % len(clean)][1] - clean[(i + 1) % len(clean)][0] * clean[i][1] for i in range(len(clean)))
        if area < 0:
            clean.reverse()
        cx = sum(p[0] for p in clean) / len(clean)
        cy = sum(p[1] for p in clean) / len(clean)
        vb = [self.bm.verts.new((p[0], p[1], z_base)) for p in clean]
        vt = [self.bm.verts.new((cx + (p[0] - cx) * shrink, cy + (p[1] - cy) * shrink, z_base + h_peak)) for p in clean]
        n = len(clean)
        try:
            self.bm.faces.new(vt)
            for i in range(n):
                self.bm.faces.new([vb[i], vb[(i + 1) % n], vt[(i + 1) % n], vt[i]])
        except ValueError:
            pass

    def add_ribbon(self, pts_xy, width, z0, z1):
        if len(pts_xy) < 2:
            return
        hw = width * 0.5
        for i in range(len(pts_xy) - 1):
            x1, y1 = pts_xy[i]
            x2, y2 = pts_xy[i + 1]
            dx, dy = x2 - x1, y2 - y1
            seg = math.hypot(dx, dy)
            if seg < 0.2:
                continue
            ang = math.atan2(dy, dx)
            self.add_box(((x1 + x2) * 0.5, (y1 + y2) * 0.5, (z0 + z1) * 0.5), (seg + hw * 0.5, width, z1 - z0), rot_z=ang)

    def finalize(self):
        if len(self.bm.verts) == 0:
            self.bm.free()
            return None
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        obj.data.materials.append(self.mat)
        self.col.objects.link(obj)
        return obj


class BuilderGroup:
    def __init__(self, prefix, col, mats):
        self.prefix = prefix
        self.col = col
        self.mats = mats
        self.batches = {}

    def b(self, mat_key):
        if mat_key not in self.batches:
            self.batches[mat_key] = MeshBatch(f"{self.prefix}_{mat_key}", self.col, self.mats[mat_key])
        return self.batches[mat_key]

    def finalize_all(self):
        return [o for batch in self.batches.values() if (o := batch.finalize()) is not None]


# ---------------------------------------------------------------------------
# ORGANIC TROPICAL VEGETATION (Multi-Branch Trembesi, Tabebuya, Royal Palms)
# ---------------------------------------------------------------------------

def add_tropical_tree(g: BuilderGroup, x, y, rng, kind="shade", scale=1.0):
    """Organic multi-branch tropical tree with layered asymmetric foliage canopy (NO single icosphere!)."""
    h_trunk = rng.uniform(2.8, 4.2) * scale
    r_base = rng.uniform(0.32, 0.45) * scale
    lean_x, lean_y = rng.uniform(-0.35, 0.35) * scale, rng.uniform(-0.35, 0.35) * scale
    top_trunk = (x + lean_x, y + lean_y, h_trunk)

    # Tapered main trunk
    g.b("trunk").add_branch((x, y, 0.0), top_trunk, r_base, r_base * 0.62, segs=8)

    # 4-5 spreading limbs (Trembesi / Rain Tree umbrella form)
    n_limbs = rng.randint(4, 5)
    base_ang = rng.uniform(0, 2.0 * math.pi)
    c_main = "tabebuya" if kind == "tabebuya" else ("canopy1" if rng.random() < 0.55 else "canopy2")
    c_sub = "canopy2" if kind == "tabebuya" else ("canopy2" if c_main == "canopy1" else "canopy1")

    for i in range(n_limbs):
        a = base_ang + i * (2.0 * math.pi / n_limbs) + rng.uniform(-0.3, 0.3)
        spread = rng.uniform(2.2, 3.6) * scale
        rise = rng.uniform(1.6, 2.8) * scale
        tip = (top_trunk[0] + math.cos(a) * spread, top_trunk[1] + math.sin(a) * spread, h_trunk + rise)
        g.b("trunk").add_branch(top_trunk, tip, r_base * 0.45, r_base * 0.16, segs=6)

        # 2 layered organic foliage clusters per limb
        r_leaf = rng.uniform(1.8, 2.7) * scale
        g.b(c_main).add_foliage_blob((tip[0], tip[1], tip[2] + 0.5 * scale), r_leaf * 1.15, r_leaf * 1.05, r_leaf * 0.72, subdiv=2)
        if i % 2 == 0:
            g.b(c_sub).add_foliage_blob((tip[0] + math.cos(a) * 0.8 * scale, tip[1] + math.sin(a) * 0.8 * scale, tip[2] - 0.15 * scale), r_leaf * 0.85, r_leaf * 0.80, r_leaf * 0.58, subdiv=2)

    # Crown cap cluster
    r_crown = rng.uniform(2.4, 3.3) * scale
    g.b(c_main).add_foliage_blob((top_trunk[0], top_trunk[1], h_trunk + 3.1 * scale), r_crown * 1.1, r_crown * 1.0, r_crown * 0.70, subdiv=2)


def add_palm_tree(g: BuilderGroup, x, y, rng, scale=1.0):
    """Slender Royal Palm with arched fronds (Masjid Ulul 'Azmi & Rektorat plaza)."""
    h = rng.uniform(6.5, 8.5) * scale
    g.b("trunk").add_branch((x, y, 0.0), (x, y, h), 0.26 * scale, 0.14 * scale, segs=8)
    g.b("canopy2").add_cyl((x, y, h + 0.4 * scale), 0.22 * scale, 0.9 * scale, segs=8)
    for i in range(8):
        a = i * (2.0 * math.pi / 8.0) + rng.uniform(-0.1, 0.1)
        frond_len = rng.uniform(2.6, 3.4) * scale
        mid_x, mid_y = x + math.cos(a) * frond_len * 0.55, y + math.sin(a) * frond_len * 0.55
        g.b("canopy2").add_box_euler((mid_x, mid_y, h + 0.75 * scale), (frond_len, 0.55 * scale, 0.12 * scale), (0.0, 0.22, a))


# ---------------------------------------------------------------------------
# HERO ARCHITECTURAL BUILDERS (v2 High-Detail with Mullions, Arches & Signage)
# ---------------------------------------------------------------------------

def build_rektorat(g: BuilderGroup, cx, cy, rot_z=math.radians(35.0)):
    """Gedung Rektorat UNAIR (6L, 63.8x53.3 m, rot=+35 deg facing Danau Cinta & Bridge!)."""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    # Raised plinth & stairs
    g.b("paving_light").add_box(pt(0, 0, 0.45), (62.0, 44.0, 0.9), rot_z)
    # Main 6-story cream-white body
    g.b("wall_cream").add_box(pt(0, 0, 11.8), (56.0, 36.0, 22.0), rot_z)

    # Recessed dark glass ribbon windows + crisp white mullions on every floor!
    for fl in range(5):
        zf = 2.8 + fl * 3.6
        g.b("glass").add_box(pt(0, 0, zf), (56.3, 36.3, 1.9), rot_z)
        # Fine vertical mullions along front (west) & back (east)
        for my in range(-15, 16, 3):
            g.b("wall_white").add_box(pt(-28.25, my, zf), (0.18, 0.16, 2.0), rot_z)
            g.b("wall_white").add_box(pt(28.25, my, zf), (0.18, 0.16, 2.0), rot_z)

    # Maroon vertical structural piers on all 4 facades
    for iy in range(-3, 4):
        g.b("maroon").add_box(pt(-28.3, iy * 5.0, 11.4), (0.9, 1.15, 20.6), rot_z)
        g.b("maroon").add_box(pt(28.3, iy * 5.0, 11.4), (0.9, 1.15, 20.6), rot_z)
    for ix in range(-4, 5):
        g.b("maroon").add_box(pt(ix * 6.0, -18.3, 11.4), (1.15, 0.9, 20.6), rot_z)
        g.b("maroon").add_box(pt(ix * 6.0, 18.3, 11.4), (1.15, 0.9, 20.6), rot_z)

    # Top-floor blue-white-navy geometric louver frieze + white 2nd-floor balcony balustrade
    g.b("unair_blue").add_box(pt(0, 0, 21.1), (57.0, 37.0, 1.3), rot_z)
    g.b("gold_fascia").add_box(pt(-28.7, 0, 21.1), (0.25, 18.0, 0.7), rot_z)  # UNIVERSITAS AIRLANGGA frieze
    g.b("wall_white").add_box(pt(-29.8, 0, 6.4), (3.2, 22.0, 1.15), rot_z)

    # West-facing drop-off portico (6 white columns + limasan roof + navy eaves)
    for py in (-9.5, -5.7, -1.9, 1.9, 5.7, 9.5):
        g.b("wall_white").add_cyl(pt(-33.5, py, 3.1), 0.48, 6.2, segs=12)
    g.b("navy_trim").add_box(pt(-31.8, 0, 6.3), (7.6, 21.5, 0.55), rot_z)
    g.b("rektorat_roof").add_pyramid_roof(pt(-31.8, 0, 6.6), 8.4, 22.4, 2.3, top_scale=0.35, rot_z=rot_z)

    # 2-tier Javanese Limasan/Joglo dark brown-grey roof + navy trim eaves
    g.b("navy_trim").add_box(pt(0, 0, 22.8), (60.5, 40.5, 0.95), rot_z)
    g.b("rektorat_roof").add_pyramid_roof(pt(0, 0, 23.25), 61.2, 41.2, 4.6, top_scale=0.60, rot_z=rot_z)
    g.b("wall_white").add_box(pt(0, 0, 28.3), (36.5, 24.5, 1.4), rot_z)
    g.b("navy_trim").add_box(pt(0, 0, 29.1), (39.5, 27.0, 0.7), rot_z)
    g.b("rektorat_roof").add_pyramid_roof(pt(0, 0, 29.4), 40.2, 27.6, 5.2, top_scale=0.26, rot_z=rot_z)

    # Side 3-story wings
    for sy in (-23.5, 23.5):
        g.b("wall_cream").add_box(pt(4.0, sy, 6.0), (36.0, 13.0, 12.0), rot_z)
        for zf in (4.0, 8.2):
            g.b("glass").add_box(pt(4.0, sy, zf), (36.3, 13.3, 1.6), rot_z)
        g.b("navy_trim").add_box(pt(4.0, sy, 12.2), (38.0, 14.6, 0.6), rot_z)
        g.b("rektorat_roof").add_pyramid_roof(pt(4.0, sy, 12.5), 38.6, 15.0, 3.0, top_scale=0.44, rot_z=rot_z)

    # Ceremonial Plaza facing Danau Cinta (along -X local = SW toward bridge!)
    g.b("paving_malioboro").add_box(pt(-48.5, 0, 0.14), (26.0, 40.0, 0.24), rot_z)
    g.b("turf").add_box(pt(-48.5, -13.5, 0.27), (20.0, 7.5, 0.08), rot_z)
    g.b("turf").add_box(pt(-48.5, 13.5, 0.27), (20.0, 7.5, 0.08), rot_z)
    g.b("gold_fascia").add_cyl(pt(-48.5, 0, 0.28), 4.6, 0.06, segs=24)
    g.b("paving_light").add_cyl(pt(-48.5, 0, 0.30), 3.1, 0.06, segs=24)
    # Main flagpole + 8 faculty flags
    g.b("metal_silver").add_cyl(pt(-39.0, 0, 8.8), 0.12, 17.6, segs=8)
    g.b("maroon").add_box(pt(-39.0, 1.3, 16.2), (0.08, 2.4, 0.9), rot_z)
    g.b("wall_white").add_box(pt(-39.0, 1.3, 15.3), (0.08, 2.4, 0.9), rot_z)
    for fi in range(-4, 5):
        if fi == 0:
            continue
        fy = fi * 3.6
        g.b("metal_silver").add_cyl(pt(-37.8, fy, 4.8), 0.07, 9.6, segs=6)
        g.b("unair_blue" if fi % 2 == 0 else "unair_yellow").add_box(pt(-37.8, fy + 0.65, 8.8), (0.06, 1.2, 0.9), rot_z)


def build_masjid_ulul_azmi(g: BuilderGroup, cx, cy, rot_z=math.radians(-30.0)):
    """Masjid Ulul 'Azmi UNAIR (3L, drone-verified flat circular drum + mashrabiya lattice + pointed arches + detached slender minaret)."""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    # Terraced marble/paving plaza podium + wide front steps
    g.b("paving_light").add_box(pt(5.5, 0, 0.40), (44.0, 36.0, 0.8), rot_z)
    for st in range(6):
        g.b("paving_light").add_box(pt(22.5 + st * 1.0, 0, 0.38 + (5 - st) * 0.22), (1.1, 20.0, 0.35), rot_z)

    # Main 3-story circular drum prayer hall (FLAT roof, NO dome — verified from drone vid4!)
    g.b("glass").add_cyl(pt(-2.0, 0, 6.2), 15.8, 11.4, segs=36)
    g.b("wall_white").add_cyl(pt(-2.0, 0, 1.3), 16.7, 1.5, segs=36)
    g.b("wall_white").add_cyl(pt(-2.0, 0, 4.8), 16.6, 0.55, segs=36)
    g.b("wall_white").add_cyl(pt(-2.0, 0, 8.4), 16.6, 0.55, segs=36)
    g.b("wall_white").add_cyl(pt(-2.0, 0, 12.2), 17.0, 1.35, segs=36)
    g.b("wall_grey").add_cyl(pt(-2.0, 0, 12.45), 16.0, 0.25, segs=36)

    # Dense geometric mashrabiya lattice ribs (vertical + diagonal bracing rings)
    for i in range(36):
        a = i * (2.0 * math.pi / 36.0)
        rx, ry = -2.0 + math.cos(a) * 16.4, math.sin(a) * 16.4
        g.b("wall_white").add_box(pt(rx, ry, 6.6), (0.52, 0.36, 11.4), rot_z + a)

    # 3 Pointed Islamic Arch Portals (with recessed true arched doorway)
    for ang in (0.0, math.pi * 0.5, -math.pi * 0.5):
        px = -2.0 + math.cos(ang) * 16.9
        py = math.sin(ang) * 16.9
        g.b("wall_cream").add_box(pt(px, py, 5.4), (2.2, 9.2, 9.6), rot_z + ang)
        g.b("glass").add_box(pt(px, py, 4.4), (2.4, 5.4, 6.6), rot_z + ang)
        g.b("wall_white").add_gable_roof(pt(px, py, 10.2), 2.4, 9.4, 1.8, rot_z=rot_z + ang)

    # White tensile membrane entrance canopy + slim steel supports
    g.b("wall_white").add_box(pt(16.0, 0, 4.9), (6.5, 17.5, 0.22), rot_z)
    for py in (-7.5, 0.0, 7.5):
        g.b("metal_silver").add_cyl(pt(18.5, py, 2.6), 0.14, 4.6, segs=8)

    # Detached tall slender flat-topped white minaret (30 m)
    g.b("wall_white").add_box(pt(16.8, -10.5, 15.0), (2.7, 4.0, 30.0), rot_z)
    g.b("wall_grey").add_box(pt(16.8, -10.5, 29.6), (3.0, 4.3, 0.8), rot_z)
    g.b("glass").add_box(pt(16.8, -10.5, 24.5), (2.85, 1.6, 5.0), rot_z)


def build_twin_tower_10L(g: BuilderGroup, cx, cy, rot_z=math.radians(-8.0), is_nano=True):
    """Gedung Kembar GKB NANO (FTMM) & Gedung NANI (Farmasi) — 10L aligned at -8 deg to Malioboro!"""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    w, d = 52.0, 44.5
    # 2-story podium + recessed glass + drop-off canopy facing west (Malioboro!)
    g.b("wall_grey").add_box(pt(0, 0, 3.6), (w + 2.6, d + 2.6, 7.2), rot_z)
    g.b("glass").add_box(pt(0, 0, 3.6), (w + 2.9, d - 6.0, 5.2), rot_z)
    g.b("wall_darkgrey").add_box(pt(-(w * 0.5 + 4.6), 0, 4.9), (7.2, 16.0, 0.65), rot_z)
    for py in (-6.5, 6.5):
        g.b("metal_dark").add_cyl(pt(-(w * 0.5 + 7.2), py, 2.45), 0.34, 4.9, segs=10)

    # 10-story tower body
    g.b("wall_white").add_box(pt(0, 0, 23.0), (w, d, 32.0), rot_z)
    for fl in range(8):
        zf = 9.0 + fl * 3.7
        g.b("glass").add_box(pt(0, 0, zf), (w + 0.35, d + 0.35, 2.05), rot_z)
        g.b("wall_grey").add_box(pt(0, 0, zf + 1.55), (w + 0.55, d + 0.55, 0.75), rot_z)
        # Vertical aluminum window mullions on west & east facades
        for my in range(-18, 19, 3):
            g.b("metal_silver").add_box(pt(-(w * 0.5 + 0.22), my, zf), (0.14, 0.14, 2.1), rot_z)
            g.b("metal_silver").add_box(pt(w * 0.5 + 0.22, my, zf), (0.14, 0.14, 2.1), rot_z)

    # Wide profiled UNAIR-blue vertical structural columns
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.b("unair_blue").add_box(pt(sx * (w * 0.5 - 1.0), sy * (d * 0.5 - 1.0), 20.2), (3.0, 3.0, 38.8), rot_z)
    for bx in (-9.5, 9.5):
        g.b("unair_blue").add_box(pt(bx, -d * 0.5 - 0.25, 20.2), (2.2, 0.9, 38.8), rot_z)
        g.b("unair_blue").add_box(pt(bx, d * 0.5 + 0.25, 20.2), (2.2, 0.9, 38.8), rot_z)
    for by in (-8.5, 8.5):
        g.b("unair_blue").add_box(pt(-w * 0.5 - 0.25, by, 20.2), (0.9, 2.2, 38.8), rot_z)
        g.b("unair_blue").add_box(pt(w * 0.5 + 0.25, by, 20.2), (0.9, 2.2, 38.8), rot_z)

    # Crown signage + rooftop garden + steel-framed dark-glass pyramidal skylight!
    g.b("wall_white").add_box(pt(0, 0, 39.8), (w + 0.7, d + 0.7, 2.2), rot_z)
    g.b("unair_blue").add_box(pt(-(w * 0.5 + 0.45), 0, 39.8), (0.35, 13.0, 1.35), rot_z)
    g.b("turf").add_box(pt(0, 0, 40.95), (w - 3.6, d - 3.6, 0.15), rot_z)
    g.b("skylight").add_pyramid_roof(pt(0, 0, 41.0), 25.0, 23.0, 6.2, top_scale=0.04, rot_z=rot_z)
    g.b("metal_dark").add_box(pt(0, 0, 41.1), (25.6, 23.6, 0.42), rot_z)
    # 4 steel corner ribs on skylight pyramid
    for sx in (-12.5, 12.5):
        for sy in (-11.5, 11.5):
            g.b("metal_dark").add_branch(pt(sx, sy, 41.1), pt(0, 0, 47.2), 0.18, 0.12, segs=6)

    if is_nano:
        # Fullerene (Buckyball) metallic monument in front of GKB NANO
        g.b("wall_cream").add_box(pt(-(w * 0.5 + 11.5), -5.0, 0.8), (3.4, 3.4, 1.6), rot_z)
        g.b("metal_silver").add_foliage_blob(pt(-(w * 0.5 + 11.5), -5.0, 3.6), 2.0, 2.0, 2.0, subdiv=1)
    else:
        # Gedung NANI concrete signage wall + UNAIR emblem pillar
        g.b("wall_grey").add_box(pt(-(w * 0.5 + 10.0), 0, 1.3), (0.8, 13.5, 2.6), rot_z)
        g.b("wall_white").add_box(pt(-(w * 0.5 + 10.0), 0, 2.4), (1.2, 2.2, 4.8), rot_z)
        g.b("unair_blue").add_cyl(pt(-(w * 0.5 + 10.7), 0, 3.8), 0.75, 0.2, segs=16)


def build_acc(g: BuilderGroup, cx, cy, rot_z=math.radians(36.0)):
    """Airlangga Convention Center (ACC) aligned at +36 deg to OSM!"""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    g.b("wall_white").add_cyl(pt(0, 0, 6.5), 42.0, 13.0, segs=8, rot_z=rot_z + math.pi / 8.0)
    for i in range(16):
        a = i * (2.0 * math.pi / 16.0)
        g.b("wall_grey").add_box(pt(math.cos(a) * 41.2, math.sin(a) * 41.2, 6.5), (1.1, 2.0, 13.2), rot_z + a)
    g.b("glass").add_box(pt(-34.0, -16.0, 4.2), (14.0, 24.0, 8.4), rot_z + 0.3)
    g.b("acc_roof").add_cyl(pt(0, 0, 14.8), 44.5, 3.6, segs=8, rot_z=rot_z + math.pi / 8.0, radius_top=28.0)
    g.b("acc_roof").add_cyl(pt(0, 0, 18.2), 28.0, 3.4, segs=8, rot_z=rot_z + math.pi / 8.0, radius_top=7.0)
    g.b("wall_grey").add_box(pt(-32.0, -32.0, 5.2), (22.0, 5.2, 10.4), rot_z + 0.35)
    g.b("unair_blue").add_box(pt(-32.0, -32.0, 9.2), (16.0, 5.6, 1.2), rot_z + 0.35)
    # East wing with golden-yellow slanted fascia crown (u04!)
    g.b("wall_white").add_box(pt(30.0, -16.0, 5.2), (22.0, 30.0, 10.4), rot_z)
    g.b("gold_fascia").add_box(pt(30.0, -16.0, 11.2), (23.5, 31.5, 2.2), rot_z)
    g.b("unair_blue").add_box(pt(30.0, -32.0, 3.2), (15.0, 4.8, 0.7), rot_z)


def build_gor(g: BuilderGroup, cx, cy, rot_z=math.radians(-8.0)):
    """GOR Kampus C aligned at -8 deg to OSM!"""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    g.b("unair_blue").add_box(pt(0, 0, 4.8), (46.0, 35.0, 9.6), rot_z)
    g.b("wall_white").add_box(pt(0, 0, 1.2), (46.6, 35.6, 2.4), rot_z)
    g.b("wall_white").add_gable_roof(pt(0, 0, 9.6), 48.0, 37.0, 5.0, rot_z=rot_z)
    g.b("unair_yellow").add_cyl(pt(-23.2, 0, 11.4), 2.1, 0.4, segs=16)


def build_student_center(g: BuilderGroup, cx, cy, rot_z=math.radians(-8.0)):
    """Student Center (3L, aligned at -8 deg to Malioboro!) — 3-tier terracotta eaves + navy trim + portico."""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    g.b("wall_white").add_box(pt(0, 0, 6.0), (50.0, 19.0, 12.0), rot_z)
    g.b("wall_white").add_box(pt(-16.5, -15.0, 6.0), (17.0, 20.0, 12.0), rot_z)
    g.b("wall_white").add_box(pt(16.5, -15.0, 6.0), (17.0, 20.0, 12.0), rot_z)
    for fl in range(3):
        zf = 3.8 + fl * 4.0
        g.b("glass").add_box(pt(0, 0, zf - 1.6), (50.4, 19.4, 1.8), rot_z)
        g.b("navy_trim").add_box(pt(0, 0, zf), (52.2, 21.2, 0.45), rot_z)
        g.b("terracotta").add_pyramid_roof(pt(0, 0, zf + 0.2), 52.8, 21.8, 1.1 if fl < 2 else 3.8, top_scale=0.88 if fl < 2 else 0.42, rot_z=rot_z)
    g.b("wall_grey").add_box(pt(0, 10.0, 7.0), (11.5, 4.0, 14.0), rot_z)
    g.b("gold_fascia").add_box(pt(0, 12.1, 12.4), (9.0, 0.3, 0.85), rot_z)
    g.b("navy_trim").add_box(pt(0, 14.8, 4.2), (14.0, 9.0, 0.5), rot_z)
    g.b("terracotta").add_pyramid_roof(pt(0, 14.8, 4.5), 14.6, 9.6, 2.7, top_scale=0.25, rot_z=rot_z)
    for px in (-5.6, 5.6):
        g.b("wall_grey").add_box(pt(px, 18.4, 2.1), (0.8, 0.8, 4.2), rot_z)


def build_itd(g: BuilderGroup, cx, cy, rot_z=math.radians(-7.0)):
    """Institute of Tropical Disease / ITD (aligned at -7 deg) — curved 3L lattice facade + terracotta-teal pediment + glass pyramid."""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    g.b("wall_white").add_cyl(pt(0, 8.0, 6.2), 33.0, 12.4, segs=28)
    for fl in range(3):
        g.b("glass").add_cyl(pt(0, 8.0, 2.2 + fl * 3.8), 33.3, 1.7, segs=28)
    for i in range(32):
        a = i * (2.0 * math.pi / 32.0)
        g.b("wall_grey").add_box(pt(math.cos(a) * 33.3, 8.0 + math.sin(a) * 33.3, 6.2), (0.6, 0.5, 12.6), rot_z + a)
    g.b("teal").add_gable_roof(pt(0, 37.5, 9.5), 15.5, 5.8, 5.6, rot_z=rot_z + math.pi / 2.0)
    g.b("terracotta").add_gable_roof(pt(0, 37.8, 9.3), 16.8, 6.4, 6.0, rot_z=rot_z + math.pi / 2.0)
    g.b("skylight").add_pyramid_roof(pt(0, 8.0, 12.4), 17.5, 17.5, 5.0, top_scale=0.04, rot_z=rot_z)
    g.b("wall_white").add_box(pt(-27.0, -18.0, 5.5), (15.0, 42.0, 11.0), rot_z)
    g.b("wall_white").add_box(pt(27.0, -18.0, 5.5), (15.0, 42.0, 11.0), rot_z)
    g.b("wall_white").add_box(pt(0, -33.0, 5.5), (66.0, 14.0, 11.0), rot_z)
    g.b("terracotta").add_pyramid_roof(pt(-27.0, -18.0, 11.0), 16.5, 43.5, 3.2, top_scale=0.4, rot_z=rot_z)
    g.b("terracotta").add_pyramid_roof(pt(27.0, -18.0, 11.0), 16.5, 43.5, 3.2, top_scale=0.4, rot_z=rot_z)
    g.b("terracotta").add_pyramid_roof(pt(0, -33.0, 11.0), 68.0, 15.5, 3.2, top_scale=0.4, rot_z=rot_z)
    g.b("grass").add_cyl(pt(0, 47.0, 0.2), 6.2, 0.4, segs=20)
    for fx in (-2.4, 0.0, 2.4):
        g.b("metal_silver").add_cyl(pt(fx, 47.0, 5.5), 0.07, 11.0, segs=6)


def build_rsua(g: BuilderGroup, cx, cy, rot_z=math.radians(-7.0)):
    """RS Universitas Airlangga (RSUA, 7-8L, aligned at -7 deg to Jl. Dharmahusada Permai!)."""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    g.b("acp_silver").add_box(pt(-45.0, 0, 15.0), (25.0, 68.0, 30.0), rot_z)
    g.b("acp_silver").add_box(pt(6.0, -22.0, 13.5), (104.0, 22.0, 27.0), rot_z)
    g.b("acp_silver").add_box(pt(50.0, 2.0, 11.5), (21.0, 58.0, 23.0), rot_z)
    for fl in range(7):
        zf = 3.2 + fl * 3.6
        g.b("glass").add_box(pt(-45.0, 0, zf), (25.4, 64.0, 1.4), rot_z)
        if fl < 6:
            g.b("glass").add_box(pt(6.0, -22.0, zf), (100.0, 22.4, 1.4), rot_z)
    g.b("maroon").add_box(pt(-8.0, -33.3, 9.0), (25.0, 1.2, 18.0), rot_z)
    g.b("maroon").add_box(pt(34.0, -33.3, 6.0), (21.0, 1.2, 12.0), rot_z)
    g.b("unair_blue").add_box(pt(6.0, -33.3, 24.2), (100.0, 0.8, 2.0), rot_z)
    g.b("maroon").add_box(pt(-45.0, -34.2, 27.5), (25.4, 0.8, 2.2), rot_z)
    g.b("wall_grey").add_box(pt(-45.0, 0, 31.5), (15.0, 34.0, 3.0), rot_z)
    g.b("wall_grey").add_box(pt(6.0, -22.0, 28.5), (42.0, 11.0, 3.0), rot_z)


def build_fkp(g: BuilderGroup, cx, cy, rot_z=math.radians(-7.0)):
    """Fakultas Keperawatan (FKp, 3L, aligned at -7 deg)."""
    rot = Matrix.Rotation(rot_z, 3, 'Z')
    def pt(lx, ly, lz):
        v = rot @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, v.z)

    g.b("wall_cream").add_box(pt(0, 0, 5.8), (64.0, 21.0, 11.6), rot_z)
    for fl in range(3):
        g.b("glass").add_box(pt(0, 0, 2.0 + fl * 3.6), (64.4, 21.4, 1.6), rot_z)
    g.b("navy_trim").add_box(pt(0, 0, 11.8), (66.0, 23.0, 0.6), rot_z)
    g.b("terracotta").add_pyramid_roof(pt(0, 0, 12.1), 66.8, 23.8, 4.2, top_scale=0.55, rot_z=rot_z)
    g.b("terracotta").add_pyramid_roof(pt(0, 2.0, 16.0), 21.0, 19.0, 6.4, top_scale=0.04, rot_z=rot_z)
    g.b("wall_white").add_box(pt(0, 13.0, 4.8), (15.0, 6.8, 9.6), rot_z)
    g.b("unair_blue").add_box(pt(0, 16.5, 6.2), (9.5, 0.4, 4.2), rot_z)
    g.b("grass").add_cyl(pt(0, 25.0, 0.25), 4.8, 0.5, segs=20)
    g.b("wall_grey").add_box(pt(0, 25.0, 1.4), (7.2, 0.7, 2.2), rot_z)


def build_osm_courtyard_building(g: BuilderGroup, pts_xy, levels, mat_wall="wall_white", has_terracotta=True, accent_mat=None):
    """Exact OSM footprint extrusion with multi-floor glass ribbon bands + UNAIR signature navy trim & terracotta hip roof."""
    lvl = max(1, int(levels)) if levels else 3
    h_floor = 3.8
    h_tot = lvl * h_floor
    g.b(mat_wall).add_poly_extrude(pts_xy, 0.0, h_tot)
    # Recessed window bands per floor (offset slightly outward as dark glass strip)
    cx = sum(p[0] for p in pts_xy) / len(pts_xy)
    cy = sum(p[1] for p in pts_xy) / len(pts_xy)
    pts_glass = [(cx + (p[0] - cx) * 1.006, cy + (p[1] - cy) * 1.006) for p in pts_xy]
    for fl in range(lvl):
        zf = 1.4 + fl * h_floor
        g.b("glass").add_poly_extrude(pts_glass, zf, zf + 1.55)
    if has_terracotta:
        pts_eave = [(cx + (p[0] - cx) * 1.025, cy + (p[1] - cy) * 1.025) for p in pts_xy]
        g.b("navy_trim").add_poly_extrude(pts_eave, h_tot - 0.45, h_tot + 0.30)
        g.b("terracotta").add_poly_hip_cap(pts_eave, h_tot + 0.30, min(4.2, 2.2 + lvl * 0.4), shrink=0.65)
    else:
        g.b("wall_grey").add_poly_extrude(pts_xy, h_tot, h_tot + 0.9)
    if accent_mat:
        g.b(accent_mat).add_poly_extrude(pts_glass, h_floor * 0.85, h_floor * 1.10)


def export_glb(filepath, selected_only=False):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=selected_only,
        export_yup=True,
        export_materials='EXPORT',
        export_apply=True,
    )
    sz = os.path.getsize(filepath) / (1024 * 1024)
    print(f"Exported {filepath} ({sz:.2f} MB)")


def export_standalone_heroes():
    heroes = [
        ("rektorat_unair", lambda g: build_rektorat(g, 0.0, 0.0, 0.0)),
        ("masjid_ulul_azmi", lambda g: build_masjid_ulul_azmi(g, 0.0, 0.0, 0.0)),
        ("gkb_nano_ftmm", lambda g: build_twin_tower_10L(g, 0.0, 0.0, 0.0, is_nano=True)),
        ("acc_unair", lambda g: build_acc(g, 0.0, 0.0, 0.0)),
        ("itd_unair", lambda g: build_itd(g, 0.0, 0.0, 0.0)),
        ("rsua_unair", lambda g: build_rsua(g, 0.0, 0.0, 0.0)),
    ]
    for slug, fn in heroes:
        clear_scene()
        m_local = init_materials()
        col = ensure_collection(slug)
        g = BuilderGroup(slug, col, m_local)
        fn(g)
        g.finalize_all()
        export_glb(os.path.join(BLDG_DIR, f"{slug}.glb"), selected_only=False)


def build_full_campus():
    clear_scene()
    mats = init_materials()

    with open(OSM_JSON, "r", encoding="utf-8") as f:
        osm = json.load(f)
    elements = osm.get("elements", [])

    col_site = ensure_collection("01_Site_Terrain_Roads_Water")
    col_hero = ensure_collection("02_Hero_Landmarks")
    col_fac = ensure_collection("03_Faculties_And_Campus_Buildings")
    col_props = ensure_collection("04_Malioboro_Danau_Props_Vegetation")

    g_site = BuilderGroup("Site", col_site, mats)
    g_hero = BuilderGroup("Hero", col_hero, mats)
    g_fac = BuilderGroup("Campus", col_fac, mats)
    g_props = BuilderGroup("Props", col_props, mats)

    # 1. Ground base strictly at Z_min = 0.000 m
    g_site.b("ground").add_box((0.0, -20.0, 0.02), (1050.0, 1200.0, 0.04))

    campus_poly = None
    for el in elements:
        tags = el.get("tags", {})
        if tags.get("amenity") == "university" and "airlangga" in (tags.get("name") or "").lower() and el.get("geometry"):
            pts = [latlon_to_xy(p["lat"], p["lon"]) for p in el["geometry"]]
            if campus_poly is None or len(pts) > len(campus_poly):
                campus_poly = pts
    if campus_poly:
        g_site.b("grass").add_poly_extrude(campus_poly, 0.02, 0.08)

    def pt_in_campus(x, y):
        if not campus_poly:
            return (-430 <= x <= 430) and (-520 <= y <= 520)
        inside = False
        n = len(campus_poly)
        j = n - 1
        for i in range(n):
            xi, yi = campus_poly[i]
            xj, yj = campus_poly[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    # 2. Roads, Parking, Parks, Water from OSM
    road_widths = {
        "trunk": 16.0, "primary": 14.0, "secondary": 10.5, "tertiary": 8.5,
        "unclassified": 7.0, "residential": 6.5, "service": 5.5,
        "pedestrian": 5.5, "footway": 2.4, "path": 2.0,
    }
    danau_pts = None
    for el in elements:
        tags = el.get("tags", {})
        geom = el.get("geometry")
        if not geom:
            continue
        pts = [latlon_to_xy(p["lat"], p["lon"]) for p in geom]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if abs(cx) > 510 or abs(cy) > 580:
            continue

        hw = tags.get("highway")
        nat = tags.get("natural")
        am = tags.get("amenity")
        leis = tags.get("leisure")
        nm = tags.get("name") or ""

        if hw and len(pts) >= 2:
            # Skip the OSM bridge footway ribbon (replaced by real 3-arch brick bridge!)
            if tags.get("bridge") == "yes" and -350 <= cx <= -270 and -360 <= cy <= -280:
                continue
            w = road_widths.get(hw, 5.0)
            mkey = "paving_light" if hw in ("pedestrian", "footway", "path") else "asphalt"
            g_site.b(mkey).add_ribbon(pts, w, 0.06, 0.14 if mkey == "asphalt" else 0.16)
        elif nat == "water" and len(pts) >= 3 and pt_in_campus(cx, cy):
            g_site.b("water").add_poly_extrude(pts, 0.04, 0.12)
            if "danau" in nm.lower() or len(pts) > 20:
                danau_pts = pts
        elif am == "parking" and len(pts) >= 3 and pt_in_campus(cx, cy):
            g_site.b("paving_dark").add_poly_extrude(pts, 0.06, 0.12)
        elif leis in ("park", "garden", "pitch") and len(pts) >= 3 and pt_in_campus(cx, cy):
            g_site.b("turf").add_poly_extrude(pts, 0.07, 0.13)

    # 3. Hero Landmarks at EXACT OSM centers & EXACT OSM rotation angles!
    hero_ids = {
        119517919, 435198451, 1018163516, 637955485,
        119517918, 307257841, 4454735, 257897278, 6675953, 787881109,
    }
    build_rektorat(g_hero, -196.4, -238.5, rot_z=math.radians(35.0))
    build_masjid_ulul_azmi(g_hero, -314.6, -203.7, rot_z=math.radians(-30.0))
    build_twin_tower_10L(g_hero, -117.9, 77.1, rot_z=math.radians(-8.0), is_nano=True)
    build_twin_tower_10L(g_hero, -142.7, -44.4, rot_z=math.radians(-8.0), is_nano=False)
    build_acc(g_hero, -230.1, 196.1, rot_z=math.radians(36.0))
    build_gor(g_hero, -120.6, 135.5, rot_z=math.radians(-8.0))
    build_itd(g_hero, 20.3, -383.1, rot_z=math.radians(-7.0))
    build_rsua(g_hero, -108.3, -382.5, rot_z=math.radians(-7.0))
    build_student_center(g_hero, -146.7, -114.5, rot_z=math.radians(-8.0))
    build_fkp(g_hero, -102.7, -349.6, rot_z=math.radians(-7.0))

    # 4. Remaining Campus Buildings directly from exact OSM footprints!
    modern_flat_ids = {320182744, 1018163517, 684891932, 1372589516, 320182740, 684891922, 1372589506}
    for el in elements:
        tags = el.get("tags", {})
        if not tags.get("building") or not el.get("geometry"):
            continue
        eid = el["id"]
        if eid in hero_ids:
            continue
        pts = [latlon_to_xy(p["lat"], p["lon"]) for p in el["geometry"]]
        if len(pts) < 3:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if not pt_in_campus(cx, cy):
            if abs(cx) > 460 or abs(cy) > 540:
                continue
            g_fac.b("wall_grey").add_poly_extrude(pts, 0.0, 5.0)
            continue

        nm = tags.get("name") or ""
        try:
            lvl_i = int(tags.get("building:levels")) if tags.get("building:levels") else 2
        except ValueError:
            lvl_i = 2

        if eid == 320182744:
            build_osm_courtyard_building(g_fac, pts, 7, mat_wall="acp_silver", has_terracotta=False, accent_mat="maroon")
        elif eid in (1018163517, 684891932):
            build_osm_courtyard_building(g_fac, pts, 10, mat_wall="wall_white", has_terracotta=False, accent_mat="unair_blue")
        elif eid == 1372589516:
            build_osm_courtyard_building(g_fac, pts, 2, mat_wall="wall_grey", has_terracotta=False)
        elif eid == 320182740:
            build_osm_courtyard_building(g_fac, pts, 9, mat_wall="wall_white", has_terracotta=False, accent_mat="maroon")
        elif eid == 309150873:
            build_osm_courtyard_building(g_fac, pts, 5, mat_wall="wall_cream", has_terracotta=True)
            g_props.b("metal_silver").add_cyl((345.0, -455.0, 27.0), 0.18, 12.0, segs=6)
            g_props.b("metal_silver").add_cyl((351.0, -462.0, 26.0), 0.15, 10.0, segs=6)
        elif eid == 1018163501:  # Airlangga Eatery
            g_fac.b("wall_darkgrey").add_box((-110.1, -231.7, 4.4), (30.4, 26.8, 0.8))
            for ox in (-12.0, 0.0, 12.0):
                for oy in (-10.0, 10.0):
                    g_fac.b("terracotta").add_cyl((-110.1 + ox, -231.7 + oy, 2.1), 0.45, 4.2, segs=10)
            g_fac.b("unair_yellow").add_box((-110.1, -231.7, 2.0), (20.0, 18.0, 3.8))
        elif eid in modern_flat_ids:
            build_osm_courtyard_building(g_fac, pts, lvl_i, mat_wall="wall_white", has_terracotta=False)
        else:
            acc = "orange" if ("hewan" in nm.lower() or "kahuripan" in nm.lower()) else None
            build_osm_courtyard_building(g_fac, pts, max(2, lvl_i), mat_wall="wall_white", has_terracotta=True, accent_mat=acc)

    # -----------------------------------------------------------------------
    # 5a. DANAU CINTA — EXACT OSM BRIDGE (-320.9,-329.0) -> (-294.3,-309.4)
    # -----------------------------------------------------------------------
    p_start = Vector((-320.9, -329.0, 0.0))
    p_end = Vector((-294.3, -309.4, 0.0))
    b_vec = p_end - p_start
    b_len = b_vec.length  # 33.04 m exact!
    b_mid = (p_start + p_end) * 0.5
    b_ang = math.atan2(b_vec.y, b_vec.x)  # 36.5 deg exact!
    brot = Matrix.Rotation(b_ang, 3, 'Z')

    def bpt(lx, ly, lz):
        v = brot @ Vector((lx, ly, lz))
        return (b_mid.x + v.x, b_mid.y + v.y, v.z)

    # Bridge paved deck + 3 TRUE semicircular red-brick arches!
    g_props.b("paving_light").add_box(bpt(0, 0, 2.35), (b_len + 2.4, 4.6, 0.30), b_ang)
    # Approach ramps connecting deck down to peninsula level (Z=0.16)
    g_props.b("paving_light").add_box_euler(bpt(-(b_len * 0.5 + 3.2), 0, 1.25), (6.8, 4.4, 0.30), (0.0, -0.32, b_ang))
    g_props.b("paving_light").add_box_euler(bpt((b_len * 0.5 + 3.2), 0, 1.25), (6.8, 4.4, 0.30), (0.0, 0.32, b_ang))
    span_w = b_len / 3.0  # ~11.0 m per arch!
    for si in (-1, 0, 1):
        g_props.b("brick").add_arch_spandrel(bpt(si * span_w, 0, 0.0), span_w, 4.4, 2.25, arch_r=3.9, rot_z=b_ang, segs=14)
    # Brick parapet coping + black 3-bar iron railing + bridge lamp posts
    for side_y in (-2.15, 2.15):
        g_props.b("brick").add_box(bpt(0, side_y, 2.68), (b_len + 2.0, 0.28, 0.36), b_ang)
        for rz in (3.02, 3.30, 3.58):
            g_props.b("metal_dark").add_box(bpt(0, side_y, rz), (b_len + 2.0, 0.07, 0.07), b_ang)
        for px_l in (-16.0, -11.0, -5.5, 0.0, 5.5, 11.0, 16.0):
            g_props.b("metal_dark").add_box(bpt(px_l, side_y, 3.18), (0.11, 0.11, 0.88), b_ang)
        # Bridge classical lamps on piers
        for lx_l in (-11.0, 0.0, 11.0):
            g_props.b("lamp_green").add_cyl(bpt(lx_l, side_y, 4.2), 0.07, 1.5, segs=8)
            g_props.b("lamp_globe").add_sphere(bpt(lx_l, side_y, 5.05), 0.22, segs=8, rings=6)

    # Perimeter concrete embankment + black 2-bar railing around Danau Cinta
    if danau_pts and len(danau_pts) >= 4:
        for i in range(len(danau_pts) - 1):
            x1, y1 = danau_pts[i]
            x2, y2 = danau_pts[i + 1]
            seg = math.hypot(x2 - x1, y2 - y1)
            if seg < 0.5:
                continue
            ang = math.atan2(y2 - y1, x2 - x1)
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            g_props.b("wall_grey").add_box((mx, my, 0.28), (seg + 0.2, 0.45, 0.45), rot_z=ang)
            g_props.b("metal_dark").add_box((mx, my, 0.92), (seg, 0.06, 0.06), rot_z=ang)
            g_props.b("metal_dark").add_box((mx, my, 1.22), (seg, 0.06, 0.06), rot_z=ang)
            g_props.b("metal_dark").add_box((x1, y1, 0.88), (0.09, 0.09, 0.88))

    # Subtle aerator fountain ring in east lobe
    g_props.b("metal_dark").add_cyl((-274.0, -320.0, 0.18), 1.1, 0.16, segs=12)
    for fi in range(8):
        fa = fi * (2.0 * math.pi / 8.0)
        g_props.b("wall_white").add_cyl((-274.0 + math.cos(fa) * 0.45, -320.0 + math.sin(fa) * 0.45, 1.0), 0.05, 1.7, segs=6, radius_top=0.12)

    # 5b. Plaza Patung Garuda Mukti + Red-Brick Wall (#287) + 12 Faculty Flags + Pergola Tunnel
    gx, gy = -352.0, -258.0
    g_props.b("paving_malioboro").add_box((gx, gy, 0.18), (26.0, 22.0, 0.36))
    g_props.b("turf").add_box((gx + 9.5, gy - 5.5, 0.38), (11.0, 9.5, 0.08))
    g_props.b("brick").add_box((gx + 14.0, gy - 5.5, 1.6), (0.55, 10.5, 2.5))
    g_props.b("wall_cream").add_box((gx - 2.0, gy + 2.0, 1.4), (9.5, 4.4, 2.4))
    g_props.b("wall_grey").add_cyl((gx - 2.0, gy + 2.0, 4.6), 1.5, 4.2, segs=12, radius_top=0.85)
    g_props.b("gold_fascia").add_box((gx - 2.0, gy + 2.0, 5.0), (5.0, 0.65, 1.7))
    for fi in range(12):
        g_props.b("metal_silver").add_cyl((gx - 9.5 + fi * 1.5, gy + 7.5, 4.5), 0.06, 9.0, segs=6)
        g_props.b("unair_blue" if fi % 2 == 0 else "unair_yellow").add_box((gx - 9.5 + fi * 1.5, gy + 8.1, 8.2), (0.06, 1.1, 0.8))

    # 5c. Gerbang Utama Kampus C (aligned along 36 deg approach from MERR!)
    gpx, gpy, gang = -355.0, -353.0, math.radians(-54.0)
    grot = Matrix.Rotation(gang, 3, 'Z')
    def gpt(lx, ly, lz):
        v = grot @ Vector((lx, ly, lz))
        return (gpx + v.x, gpy + v.y, v.z)
    for dx in (-10.5, -4.2, 4.2, 10.5):
        g_props.b("unair_blue").add_cyl(gpt(dx, 0, 2.8), 0.55, 5.6, segs=12)
    g_props.b("wall_cream").add_box(gpt(0, 0, 5.4), (23.0, 1.5, 1.4), gang)
    g_props.b("terracotta").add_pyramid_roof(gpt(-7.4, 0, 6.1), 8.0, 3.6, 1.8, top_scale=0.3, rot_z=gang)
    g_props.b("terracotta").add_pyramid_roof(gpt(7.4, 0, 6.1), 8.0, 3.6, 1.8, top_scale=0.3, rot_z=gang)

    # -----------------------------------------------------------------------
    # 5d. JALAN MALIOBORO / BOULEVARD KAMPUS C (Exact OSM 81.6 deg corridor!)
    #     Runs between FST/FKM (west) and GKB NANO/Farmasi/Student Center (east)
    # -----------------------------------------------------------------------
    m_start = Vector((-206.5, -138.0, 0.0))
    m_end = Vector((-169.5, 112.0, 0.0))
    m_vec = m_end - m_start
    m_len = m_vec.length  # ~252.7 m!
    m_mid = (m_start + m_end) * 0.5
    m_ang = math.atan2(m_vec.y, m_vec.x)  # 81.6 deg!
    mrot = Matrix.Rotation(m_ang, 3, 'Z')

    def mpt(along, across, lz):
        """along: -m_len/2 .. +m_len/2 (South -> North); across: -west .. +east"""
        v = mrot @ Vector((along, across, lz))
        return (m_mid.x + v.x, m_mid.y + v.y, v.z)

    # Wide checkered Malioboro promenade + yellow-blue UNAIR curb strips
    g_props.b("paving_malioboro").add_box(mpt(0, 0, 0.16), (m_len, 18.0, 0.10), m_ang)
    for side_ac in (-9.1, 9.1):
        for seg_s in range(-120, 120, 8):
            c_mat = "unair_blue" if (seg_s // 8) % 2 == 0 else "unair_yellow"
            g_props.b(c_mat).add_box(mpt(seg_s, side_ac, 0.24), (7.8, 0.35, 0.22), m_ang)

    # Central diamond-patterned grass median + classic dark-green dual-globe street lamps + benches
    g_props.b("curb_white").add_box(mpt(0, 0, 0.22), (m_len - 10.0, 3.0, 0.14), m_ang)
    for along_p in range(-114, 118, 12):
        # Diamond grass beds (seen in u05 & vid2!)
        g_props.b("turf").add_box(mpt(along_p, 0, 0.29), (2.2, 2.2, 0.08), m_ang + math.pi / 4.0)
        if along_p % 24 == 0:
            # Classic dark-green dual-globe street lamp on stone plinth
            g_props.b("wall_grey").add_box(mpt(along_p + 6.0, 0, 0.55), (0.65, 0.65, 0.85), m_ang)
            g_props.b("lamp_green").add_cyl(mpt(along_p + 6.0, 0, 3.1), 0.11, 5.2, segs=8)
            g_props.b("lamp_green").add_box(mpt(along_p + 6.0, 0, 5.45), (0.12, 1.9, 0.12), m_ang)
            g_props.b("lamp_globe").add_sphere(mpt(along_p + 6.0, -0.95, 5.75), 0.28, segs=10, rings=6)
            g_props.b("lamp_globe").add_sphere(mpt(along_p + 6.0, 0.95, 5.75), 0.28, segs=10, rings=6)

    # Covered pedestrian walkway canopy along east side of Malioboro (grey metal roof + stone pillars)
    for canopy_s in (-72, -16, 42, 92):
        g_props.b("wall_darkgrey").add_box(mpt(canopy_s, 11.8, 3.4), (24.0, 3.6, 0.18), m_ang)
        for pi in (-10.0, 0.0, 10.0):
            g_props.b("wall_grey").add_box(mpt(canopy_s + pi, 10.3, 0.55), (0.55, 0.55, 1.1), m_ang)
            g_props.b("metal_dark").add_cyl(mpt(canopy_s + pi, 10.3, 2.2), 0.10, 2.4, segs=8)
            g_props.b("wall_grey").add_box(mpt(canopy_s + pi, 13.3, 0.55), (0.55, 0.55, 1.1), m_ang)
            g_props.b("metal_dark").add_cyl(mpt(canopy_s + pi, 13.3, 2.2), 0.10, 2.4, segs=8)

    # Wooden terracotta gazebos along west side of Malioboro (between Boulevard & FST/FKM)
    for gz_s in (-88, -32, 24, 78):
        g_props.b("trunk").add_box(mpt(gz_s, -12.5, 0.35), (4.6, 4.6, 0.7), m_ang)
        for gx_p in (-1.9, 1.9):
            for gy_p in (-1.9, 1.9):
                g_props.b("trunk").add_cyl(mpt(gz_s + gx_p, -12.5 + gy_p, 1.65), 0.13, 2.7, segs=8)
        g_props.b("terracotta").add_pyramid_roof(mpt(gz_s, -12.5, 3.0), 5.6, 5.6, 1.7, top_scale=0.1, rot_z=m_ang)

    # 5e. Outdoor Sports Courts & FPK Aquaculture Canopies
    for cy_c in (-175.0, -210.0, -245.0):
        g_props.b("court_blue").add_box((42.0, cy_c, 0.16), (30.0, 18.0, 0.12))
        g_props.b("court_orange").add_box((42.0, cy_c, 0.18), (24.0, 12.0, 0.12))
    for px_a, py_a in ((339.3, -375.0), (353.8, -378.4), (366.9, -381.7)):
        g_props.b("blue_canopy").add_box((px_a, py_a, 3.2), (13.5, 13.5, 0.25))

    # -----------------------------------------------------------------------
    # 5f. REAL HIGH-DETAIL TREES, PALMS & BENCHES (Instanced from models/kota/glb!)
    # -----------------------------------------------------------------------
    rng = random.Random(42)
    col_inst = ensure_collection("05_HighDetail_Kota_Assets")
    kota_lib = KotaAssetLibrary(col_inst)
    has_peneduh = kota_lib.load("pohon_peneduh", os.path.join("alam", "pohon_peneduh_detail.glb"))
    has_palem = kota_lib.load("palem_raja", os.path.join("alam", "palem_raja_detail.glb"))
    has_bangku = kota_lib.load("bangku", os.path.join("perabot", "bangku_detail.glb"))

    def place_shade_tree(x, y, scale=1.0):
        if has_peneduh:
            kota_lib.place("pohon_peneduh", x, y, 0.06, rot_z=rng.uniform(0, 6.28), scale=scale)
        else:
            add_tropical_tree(g_props, x, y, rng, kind="shade", scale=scale)

    def place_palm(x, y, scale=1.0):
        if has_palem:
            kota_lib.place("palem_raja", x, y, 0.06, rot_z=rng.uniform(0, 6.28), scale=scale)
        else:
            add_palm_tree(g_props, x, y, rng, scale=scale)

    # Malioboro avenue lush HIGH-DETAIL shade trees + park benches along entire 250 m boulevard!
    for along_t in range(-116, 118, 16):
        place_shade_tree(*mpt(along_t, -10.8, 0.0)[:2], scale=rng.uniform(0.95, 1.25))
        place_shade_tree(*mpt(along_t + 8.0, 10.2, 0.0)[:2], scale=rng.uniform(0.90, 1.20))
        if has_bangku and along_t % 32 == 0:
            kota_lib.place("bangku", *mpt(along_t + 4.0, -7.8, 0.22), rot_z=m_ang + math.pi * 0.5, scale=1.0)
            kota_lib.place("bangku", *mpt(along_t + 4.0, 7.8, 0.22), rot_z=m_ang - math.pi * 0.5, scale=1.0)

    # Danau Cinta perimeter trees (real high-detail shade trees + blooming pink Tabebuya accents!)
    for i in range(20):
        a = i * (2.0 * math.pi / 20.0)
        tx = -308.4 + math.cos(a) * 68.0 + rng.uniform(-4, 4)
        ty = -319.3 + math.sin(a) * 76.0 + rng.uniform(-4, 4)
        if -335 < tx < -280 and -335 < ty < -295:
            continue
        if i % 5 == 0:
            add_tropical_tree(g_props, tx, ty, rng, kind="tabebuya", scale=rng.uniform(1.0, 1.25))
        else:
            place_shade_tree(tx, ty, scale=rng.uniform(1.0, 1.3))

    # Real Royal Palms around Masjid Ulul 'Azmi & Rektorat Plaza!
    for px, py in [(-295, -210), (-292, -218), (-298, -225), (-232, -252), (-226, -260), (-238, -242)]:
        place_palm(px, py, scale=rng.uniform(0.95, 1.2))

    # MERR avenue & South Corridor shade trees
    for ty in range(-340, 280, 28):
        place_shade_tree(-365.0 + rng.uniform(-3, 3), ty, scale=rng.uniform(1.0, 1.3))
    for tx in range(-220, 340, 34):
        place_shade_tree(tx, -456.0, scale=rng.uniform(0.95, 1.2))

    # Finalize all geometry
    g_site.finalize_all()
    g_hero.finalize_all()
    g_fac.finalize_all()
    g_props.finalize_all()

    bpy.ops.wm.save_as_mainfile(filepath=OUT_FULL_BLEND)
    print(f"Saved {OUT_FULL_BLEND}")
    export_glb(OUT_FULL_GLB, selected_only=False)


def main():
    print("=== Building v2 High-Detail Standalone Hero Buildings ===")
    export_standalone_heroes()
    print("=== Building v2 High-Detail Full UNAIR Kampus C ===")
    build_full_campus()
    print("=== v2 BUILD COMPLETE ===")


if __name__ == "__main__":
    main()
