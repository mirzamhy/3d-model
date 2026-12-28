"""Tenxi & dia — 'Makasih Tuhan' — 5-Second Opening Clay Previs: TREATMENT A ('THE DEALER'S SNAP').

Brand-new from-scratch Blender 5.2 procedural clay previs (24 fps, 134 BPM: 1 beat = 10.75f, 1 bar = 43f).
Usage:
  blender -b --factory-startup --python dealer_snap_5detik.py -- \
      --out <dir> [--res 640x360] [--spp 12] [--frames 0-119] [--step 1] \
      [--list 0,6,12,...] [--contact <sheet.png>] [--save <file.blend>] [--dry-run]
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tipografi as TG

# ---------- CLI arguments ----------
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def get_arg(flag, default=None):
    return ARGS[ARGS.index(flag) + 1] if flag in ARGS else default


OUT_DIR = get_arg('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frame', 'qc'))
RES_W, RES_H = map(int, get_arg('--res', '640x360').split('x'))
SPP = int(get_arg('--spp', '12'))
ADAPT_THRESH = float(get_arg('--thresh', '0.035'))
STEP = int(get_arg('--step', '1'))
F_START, F_END = map(int, get_arg('--frames', '0-119').split('-'))
FRAME_LIST = [int(v) for v in get_arg('--list', '').split(',') if v.strip()] if '--list' in ARGS else None
CONTACT_OUT = get_arg('--contact', None)
SAVE_BLEND = get_arg('--save', None)
FORCE_DEVICE = get_arg('--device', 'GPU').upper()
THREADS = int(get_arg('--threads', '0'))
DRY_RUN = '--dry-run' in ARGS

random.seed(134)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 24
sc.frame_start = 0
sc.frame_end = 119

# ---------- Math & Timing Helpers (134 BPM: Beat=10.75f, Bar=43f) ----------
ARC_C = (0.0, -8.5)
STAGE2 = Vector((0.0, 45.0, 0.0))
CUT_FRAME = 64  # Full-frame physical black playing card wipe at f64 -> hidden polarity flip at f64.5


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)


def ease_out_cubic(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_quint(a, b, x):
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return 16 * t**5 if t < 0.5 else 1.0 - ((-2 * t + 2) ** 5) / 2.0


def spring_pop(dt, decay=0.34, freq=0.52):
    """Crisp snap upright with subtle 110% overshoot and damped settle."""
    if dt <= 0.0:
        return 0.0
    return 1.0 - math.exp(-decay * dt) * math.cos(freq * dt)


def arc_pt(r, phi_deg, z=0.0):
    p = math.radians(phi_deg)
    return Vector((ARC_C[0] + r * math.sin(p), ARC_C[1] + r * math.cos(p), z))


def arc_rad(phi_deg):
    p = math.radians(phi_deg)
    return Vector((math.sin(p), math.cos(p), 0.0))


def arc_tan(phi_deg):
    p = math.radians(phi_deg)
    return Vector((math.cos(p), -math.sin(p), 0.0))


# ---------- Materials (Monochrome 5-Value High-Contrast Clay Palette, Blender 5.2 safe) ----------
def make_clay(name, val, rough=0.70, tint=(1.0, 0.988, 0.972), bump_str=0.09, bump_scale=5.5, coat=0.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (val * tint[0], val * tint[1], val * tint[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    if coat > 0.0 and 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.25
    if bump_str > 0.0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = bump_scale
        ns.inputs['Detail'].default_value = 4.0
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = bump_str
        bmp.inputs['Distance'].default_value = 0.04
        nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
        nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def make_emissive(name, strength=1.0, col=(1.0, 0.99, 0.97)):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Emission Color'].default_value = (*col, 1.0)
    bsdf.inputs['Emission Strength'].default_value = strength
    return m, bsdf.inputs['Emission Strength']


M_WHITE = make_clay('Clay_White', 0.86, rough=0.62, bump_str=0.08)
M_CRISP_W = make_clay('Clay_CrispWhite', 0.92, rough=0.52, bump_str=0.04)
M_LIGHT = make_clay('Clay_Light', 0.56, rough=0.68, bump_str=0.09)
M_MID = make_clay('Clay_Mid', 0.24, rough=0.66, bump_str=0.09)
M_FELT = make_clay('Clay_Felt', 0.017, rough=0.95, tint=(1.0, 1.0, 1.0), bump_str=0.14, bump_scale=28.0)
M_BLACK = make_clay('Clay_Black', 0.024, rough=0.40, tint=(1.0, 1.0, 1.0), bump_str=0.06, coat=0.18)
M_SLATE = make_clay('Clay_Slate', 0.022, rough=0.52, tint=(0.98, 0.99, 1.0), bump_str=0.07, coat=0.15)
M_SLAB = make_clay('Clay_Slab', 0.028, rough=0.44, tint=(0.98, 0.99, 1.0), bump_str=0.07, coat=0.18)
M_SLAB_TRIM = make_clay('Clay_SlabTrim', 0.052, rough=0.34, tint=(0.98, 0.99, 1.0), bump_str=0.05, coat=0.28)
M_SLIT, SOCK_SLIT_E = make_emissive('Glow_Slit', strength=0.0, col=(1.0, 0.99, 0.97))
M_SEAM, SOCK_SEAM_E = make_emissive('Glow_Seam', strength=0.0, col=(0.96, 0.98, 1.0))

# Fixed-topology shader-reveal materials for brush/inlaid script (ZERO Cycles topology warnings!)
M_AKU_REV, SOCK_AKU_REV = TG.make_reveal_material('Rev_Aku', base_val=0.92, rough=0.50, edge_soft=0.02)
M_TAPI_REV, SOCK_TAPI_REV = TG.make_reveal_material('Rev_Tapi', base_val=0.93, rough=0.48, edge_soft=0.012)
M_DULU_REV, SOCK_DULU_REV = TG.make_reveal_material('Rev_Dulu', base_val=0.92, rough=0.46, edge_soft=0.018)


# ---------- Geometry Primitives ----------
def finish_mesh(obj, mat, bev=0.0, seg=3, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if bev > 0.0:
        m = obj.modifiers.new('Bevel', 'BEVEL')
        m.width = bev
        m.segments = seg
        m.limit_method = 'ANGLE'
    if smooth and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True
        if bev > 0.0:
            obj.modifiers.new('WN', 'WEIGHTED_NORMAL')
        else:
            obj.data.set_sharp_from_angle(angle=0.68)
    return obj


def make_box(name, loc, dim, mat, bev=0.04, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish_mesh(o, mat, bev)
    o.parent = parent
    return o


def make_cyl(name, loc, r, h, mat, bev=0.025, rot=(0, 0, 0), parent=None, n=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    finish_mesh(o, mat, bev)
    o.parent = parent
    return o


def make_torus(name, loc, R, r, mat, rot=(0, 0, 0), parent=None, segs=56):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=R, minor_radius=r, major_segments=segs, minor_segments=14, location=loc, rotation=rot
    )
    o = bpy.context.object
    o.name = name
    finish_mesh(o, mat, 0.0)
    o.parent = parent
    return o


def make_arc_band(name, r0, r1, z0, z1, phi0_deg, phi1_deg, mat, segs=96, bev=0.0):
    """Build a crisp curved radial ring-sector slab centered at ARC_C."""
    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        u = i / segs
        phi = math.radians(phi0_deg + (phi1_deg - phi0_deg) * u)
        sp, cp = math.sin(phi), math.cos(phi)
        v0 = bm.verts.new((ARC_C[0] + r0 * sp, ARC_C[1] + r0 * cp, z0))
        v1 = bm.verts.new((ARC_C[0] + r1 * sp, ARC_C[1] + r1 * cp, z0))
        v2 = bm.verts.new((ARC_C[0] + r1 * sp, ARC_C[1] + r1 * cp, z1))
        v3 = bm.verts.new((ARC_C[0] + r0 * sp, ARC_C[1] + r0 * cp, z1))
        rings.append((v0, v1, v2, v3))
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((a[k], a[kn], b[kn], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    return finish_mesh(obj, mat, bev)


def make_arc_bolster(name, r_mid, r_half_w, z_bot, z_top, phi0_deg, phi1_deg, mat, segs=96, prof_n=14):
    """Rounded high-roller padded casino table bolster rail sweeping along ARC_C."""
    bm = bmesh.new()
    # Cross-section profile (rounded dome rail)
    prof = []
    z_mid = 0.5 * (z_bot + z_top)
    z_half = 0.5 * (z_top - z_bot)
    for k in range(prof_n):
        ang = 2.0 * math.pi * k / prof_n
        dr = r_half_w * math.cos(ang)
        dz = z_half * math.sin(ang)
        # Flatten bottom slightly so it seats cleanly on the table
        if dz < -0.55 * z_half:
            dz = -0.55 * z_half
        prof.append((r_mid + dr, z_mid + dz))

    rings = []
    for i in range(segs + 1):
        u = i / segs
        phi = math.radians(phi0_deg + (phi1_deg - phi0_deg) * u)
        sp, cp = math.sin(phi), math.cos(phi)
        ring = [bm.verts.new((ARC_C[0] + rr * sp, ARC_C[1] + rr * cp, zz)) for rr, zz in prof]
        rings.append(ring)
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for k in range(prof_n):
            kn = (k + 1) % prof_n
            f = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.smooth = True
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_poker_chip(name, loc, r, h, mat_body, mat_trim, parent=None, n_notches=6):
    """Precision-milled luxury clay poker chip with contrasting rim notches & recessed top ring."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.location = loc
    root.parent = parent
    make_cyl(name + '_body', (0, 0, 0), r, h, mat_body, bev=min(0.018, h * 0.22), parent=root, n=48)
    make_torus(name + '_ring', (0, 0, h * 0.49), r * 0.64, h * 0.085, mat_trim, parent=root, segs=48)
    # 6 milled rim inlay bars around circumference
    for k in range(n_notches):
        ang = 2.0 * math.pi * k / n_notches
        make_box(
            f'{name}_n{k}',
            (math.cos(ang) * r * 0.91, math.sin(ang) * r * 0.91, 0.0),
            (r * 0.20, r * 0.14, h * 0.96),
            mat_trim,
            bev=0.006,
            rot=(0.0, 0.0, ang),
            parent=root,
        )
    return root


def build_chip_stack(name, center_xy, count, r=0.40, h=0.095, jitter=0.025, dark_first=True):
    """Tactile stacked clay poker chips with subtle organic misalignment."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.location = (center_xy[0], center_xy[1], 0.0)
    for i in range(count):
        jx = random.uniform(-jitter, jitter)
        jy = random.uniform(-jitter, jitter)
        is_dark = (i % 2 == 0) if dark_first else (i % 2 == 1)
        body = M_BLACK if is_dark else M_WHITE
        trim = M_WHITE if is_dark else M_BLACK
        ch = build_poker_chip(f'{name}_c{i}', (jx, jy, h * 0.5 + i * (h + 0.008)), r, h, body, trim, parent=root)
        ch.rotation_euler = (0.0, 0.0, random.uniform(0.0, math.pi / 3.0))
    return root


def rounded_rect_pts(hw, hh, rad, corner_steps=6):
    pts = []
    corners = [
        (hw - rad, hh - rad, 0.0),
        (-hw + rad, hh - rad, math.pi * 0.5),
        (-hw + rad, -hh + rad, math.pi),
        (hw - rad, -hh + rad, math.pi * 1.5),
    ]
    for cx, cy, a0 in corners:
        for k in range(corner_steps + 1):
            ang = a0 + (math.pi * 0.5) * (k / corner_steps)
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def build_hero_card(name='HeroCard'):
    """Heavy sculpted matte-black clay playing card with REAL pierced center diamond & crisp white border.

    Local coordinates: width along X (0.78m), height along Z (1.12m), thickness along Y (0.048m).
    Standing upright by default (so resting flat on felt is rot_x = -90 deg).
    """
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root.rotation_mode = 'QUATERNION'

    outer = rounded_rect_pts(0.39, 0.56, 0.065)
    diamond_hole = TG.suit_contour('diamond', 0.0, 0.0, 0.145)
    body = TG.build_plaque(name + '_Body', [outer, diamond_hole], depth=0.046, mat=M_BLACK, bevel_depth=0.014, bevel_res=3)
    body.parent = root

    # Recessed/flush crisp white hairline border frame proud by 5mm on BOTH front & back faces!
    b_out = rounded_rect_pts(0.335, 0.505, 0.042)
    b_in = rounded_rect_pts(0.295, 0.465, 0.028)
    border = TG.build_plaque(name + '_Border', [b_out, b_in], depth=0.074, mat=M_CRISP_W, bevel_depth=0.005, bevel_res=2)
    border.parent = root

    # Crisp white rim collar around the pierced center diamond
    d_out = TG.suit_contour('diamond', 0.0, 0.0, 0.184)
    d_in = TG.suit_contour('diamond', 0.0, 0.0, 0.142)
    d_rim = TG.build_plaque(name + '_DiamondRim', [d_out, d_in], depth=0.076, mat=M_CRISP_W, bevel_depth=0.005, bevel_res=2)
    d_rim.parent = root

    # Two miniature crisp white corner diamond pips (top-left & bottom-right)
    for idx, (px, pz) in enumerate(((-0.230, 0.390), (0.230, -0.390))):
        pip = TG.build_plaque(f'{name}_Pip{idx}', [TG.suit_contour('diamond', px, pz, 0.048)], depth=0.076, mat=M_CRISP_W, bevel_depth=0.004)
        pip.parent = root

    return root


# ==============================================================================
# ACT I: CURVED RADIAL HIGH-ROLLER POKER TABLE (f0..f64)
# ==============================================================================
# Main curved felt deck (spans -65..+85 deg, r=0.5..11.2 so zero awkward voids)
make_arc_band('Table_Felt', 0.6, 11.1, -0.50, 0.0, -68.0, 88.0, M_FELT, segs=110, bev=0.02)
# Sculpted apron skirt beneath outer rim
make_arc_band('Table_Apron', 10.6, 11.25, -1.60, -0.30, -68.0, 88.0, M_LIGHT, segs=96, bev=0.04)
# Padded rounded charcoal bolster rail crowning the curved poker table
make_arc_bolster('Table_Bolster', 10.95, 0.44, -0.18, 0.44, -68.0, 88.0, M_MID, segs=110, prof_n=16)

# Crisp white inlaid betting arc lines defining the 2.0m curved betting lane (r=7.40..9.40)
make_arc_band('Line_Inner', 7.37, 7.43, 0.001, 0.009, -62.0, 82.0, M_CRISP_W, segs=110)
make_arc_band('Line_Outer', 9.37, 9.43, 0.001, 0.009, -62.0, 82.0, M_CRISP_W, segs=110)
make_arc_band('Line_RailTrim', 10.35, 10.39, 0.001, 0.008, -62.0, 82.0, M_LIGHT, segs=110)

# Minimal radial lane ticks
for tick_phi in (-44.0, -1.0, 42.0, 70.0):
    p0 = arc_pt(7.43, tick_phi, 0.005)
    p1 = arc_pt(9.37, tick_phi, 0.005)
    mid = 0.5 * (p0 + p1)
    make_box(f'Tick_{tick_phi:.0f}', mid, (0.045, 1.94, 0.008), M_CRISP_W, bev=0.0, rot=(0, 0, -math.radians(tick_phi)))

# Crisp white dealer betting circle right under UANG (phi=+56, r=8.40)
UANG_PHI = 56.0
UANG_POS = arc_pt(8.40, UANG_PHI, 0.0)
make_torus('Bet_Circle_UANG', (UANG_POS.x, UANG_POS.y, 0.006), 1.72, 0.032, M_CRISP_W, segs=72)
make_torus('Bet_Circle_Inner', (UANG_POS.x, UANG_POS.y, 0.005), 1.48, 0.014, M_LIGHT, segs=72)

# Foreground bokeh chip pillars at f0 (carefully positioned left/right of initial camera slot!)
# f0 cam is at arc_pt(0.75, -24.0, 0.50) looking toward arc_pt(9.3, -18.0, 1.00)
CAM_F0_P = arc_pt(0.75, -24.0, 0.50)
CAM_F0_DIR = (arc_pt(9.3, -18.0, 0.90) - CAM_F0_P)
CAM_F0_DIR.z = 0.0
CAM_F0_DIR.normalize()
CAM_F0_RIGHT = Vector((CAM_F0_DIR.y, -CAM_F0_DIR.x, 0.0)).normalized()
PILLAR_L_XY = CAM_F0_P + CAM_F0_DIR * 1.48 - CAM_F0_RIGHT * 0.78
PILLAR_R_XY = CAM_F0_P + CAM_F0_DIR * 1.52 + CAM_F0_RIGHT * 0.78
build_chip_stack('FG_Pillar_L', (PILLAR_L_XY.x, PILLAR_L_XY.y), 11, r=0.40, h=0.095, jitter=0.018, dark_first=True)
build_chip_stack('FG_Pillar_R', (PILLAR_R_XY.x, PILLAR_R_XY.y), 9, r=0.40, h=0.095, jitter=0.018, dark_first=False)

# Restrained accent chip stacks along outer table rail (zero clutter, instant MEJA JUDI cue)
build_chip_stack('Accent_Chips_R1', arc_pt(9.95, 1.8), 7, r=0.38, h=0.09, jitter=0.02, dark_first=True)
build_chip_stack('Accent_Chips_R2', arc_pt(9.85, -39.5), 6, r=0.38, h=0.09, jitter=0.02, dark_first=False)
build_chip_stack('Accent_Chips_U1', arc_pt(9.95, 45.5), 5, r=0.36, h=0.088, jitter=0.018, dark_first=True)
build_chip_stack('Accent_Chips_U2', arc_pt(9.95, 67.5), 8, r=0.38, h=0.09, jitter=0.02, dark_first=False)

# ---------- BEAT 1 TYPOGRAPHY: monumental curved matte-black clay 'TARUHAN' + crisp white 'aku' ----------
TAR_PHI0, TAR_PHI1 = -37.0, -2.0
TAR_W, TAR_H = 5.85, 1.92
tar_env = lambda u: (0.0, 1.08 - 0.26 * (math.sin(math.pi * u) ** 1.15) + 0.08 * u)
tar_layout = TG.layout_word('TARUHAN', TAR_W, TAR_H, envelope=tar_env, suits=('spade', 'heart', 'diamond'), tracking=0.03)
TAR_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(tar_layout):
    phi_i = TAR_PHI0 + (cx / TAR_W) * (TAR_PHI1 - TAR_PHI0)
    base_pos = arc_pt(9.55, phi_i, 0.02)
    # Matte-black sculpted clay face + crisp white offset halo backing plate
    fg = TG.sculpt_clay(f'TAR_{i}_{ch}', contours, 0.44, M_BLACK, bevel=0.09, puff=0.09, dent=0.012, seed=i)
    bg = TG.sculpt_clay(f'TAR_{i}_{ch}_rim', contours, 0.30, M_CRISP_W, bevel=0.075, offset=0.085, y_shift=0.17, puff=0.02, dent=0.006, seed=i + 20)
    bg.parent = fg
    # Shift pivot slightly so base rests cleanly at z=0
    TAR_OBJS.append((fg, base_pos, phi_i, i))

# Tiny crisp white calligraphic 'aku' cleanly foreground-left in front of T-A (5:1 @mt21ae scale contrast!)
AKU_OBJ = TG.build_brush_word(
    'Word_aku', 'aku', width=1.32, thickness=0.145, mat=M_AKU_REV,
    flat=False, flatten=0.38, reveal_mode='stroke', slant=0.14, wobble=0.04
)
AKU_PHI = -35.8
AKU_POS = arc_pt(7.65, AKU_PHI, 0.06)
AKU_OBJ.location = AKU_POS
AKU_OBJ.rotation_euler = (0.0, 0.0, -math.radians(AKU_PHI + 10.0))

# ---------- BEAT 2 HERO & TYPOGRAPHY: White Milled Chip + Curved Felt-Inlaid 'tapi gak pake' ----------
TAPI_PHI0, TAPI_PHI1 = 7.5, 35.5
TAPI_R = 8.40
TAPI_OBJ = TG.build_brush_word(
    'Word_tapi', 'tapi gak pake', width=4.35, thickness=0.165, mat=M_TAPI_REV,
    flat=True, flatten=0.18, reveal_mode='x',
    arc_cfg=(ARC_C, TAPI_R, math.radians(TAPI_PHI0), math.radians(TAPI_PHI1)),
    slant=0.12, wobble=0.04
)
TAPI_OBJ.location = (0.0, 0.0, 0.016)

HERO_CHIP = build_poker_chip('HeroChip_White', arc_pt(TAPI_R, 1.0, 0.08), r=0.56, h=0.14, mat_body=M_CRISP_W, mat_trim=M_BLACK, n_notches=8)
# Subtle center diamond inlay on top of the white hero chip
chip_emblem = TG.build_plaque('HeroChip_Diamond', [TG.suit_contour('diamond', 0.0, 0.0, 0.13)], depth=0.018, mat=M_BLACK, bevel_depth=0.004)
chip_emblem.parent = HERO_CHIP
chip_emblem.rotation_euler = (-math.pi * 0.5, 0.0, 0.0)
chip_emblem.location = (0.0, 0.0, 0.072)

# ---------- BEAT 3 TYPOGRAPHY: Arrogant Layered White Casino Plaque Monoliths 'UANG' ----------
UANG_CAM_REF = arc_pt(7.45, 29.0, 0.85)
UANG_FWD = (UANG_POS - Vector((UANG_CAM_REF.x, UANG_CAM_REF.y, 0.0))).normalized()
UANG_RIGHT = Vector((UANG_FWD.y, -UANG_FWD.x, 0.0)).normalized()
UANG_YAW = math.atan2(-UANG_FWD.x, UANG_FWD.y)  # local -Y faces UANG_CAM_REF!

UANG_W, UANG_H = 3.35, 1.56
uang_layout = TG.layout_word('UANG', UANG_W, UANG_H, envelope=lambda u: (0.0, 1.0 + 0.04 * math.sin(u * math.pi)), suits=('diamond',), tracking=0.045)
UANG_OBJS = []
# Cohesive cocky dealer sweep: ALL 4 plaques slide together screen-RIGHT (+UANG_RIGHT = wide-open inner felt!)
# Zero rail clipping, zero elevator-door split, zero letter-to-letter collision!
UANG_SWEEP = [
    (3.90, -0.35, 16.0, 54.0),    # U swept first, glides furthest right-front
    (3.75,  0.25, 22.0, 54.5),    # A follows cohesively behind U
    (3.60,  0.80, 26.0, 55.0),    # N skids cohesively right-back
    (3.45,  1.35, 32.0, 55.5),    # G trails cleanly right-back
]
for i, (ch, contours, cx, lw) in enumerate(uang_layout):
    lx = cx - UANG_W * 0.5
    p_base = UANG_POS + UANG_RIGHT * lx + Vector((0.0, 0.0, 0.01))
    # Heavy 3-layer luxury casino plaque: crisp white core + dark inner inlay frame + dark rear slab
    core = TG.build_plaque(f'UANG_{i}_{ch}', contours, depth=0.30, mat=M_CRISP_W, bevel_depth=0.018, bevel_res=3)
    inlay = TG.build_plaque(f'UANG_{i}_{ch}_in', contours, depth=0.025, mat=M_BLACK, offset=-0.062, y_shift=-0.165, bevel_depth=0.004)
    inlay.parent = core
    inner_w = TG.build_plaque(f'UANG_{i}_{ch}_inw', contours, depth=0.028, mat=M_CRISP_W, offset=-0.095, y_shift=-0.172, bevel_depth=0.003)
    inner_w.parent = core
    back = TG.build_plaque(f'UANG_{i}_{ch}_bk', contours, depth=0.14, mat=M_BLACK, offset=0.052, y_shift=0.145, bevel_depth=0.012)
    back.parent = core
    UANG_OBJS.append((core, p_base, UANG_SWEEP[i]))

# ---------- HERO MOVER (BOTH ACTS): SCULPTED MATTE-BLACK PLAYING CARD ----------
HERO_CARD = build_hero_card('HeroCard_Act1')


# ==============================================================================
# ACT II: PITCH-BLACK SPOTLIGHT SPLIT-SLATE VISE STAGE (f65..f119, at STAGE2)
# ==============================================================================
ACT2_START_COUNT = len(sc.collection.objects)
# Two dark split-slate poker floor halves meeting at crisp central glowing seam (x in [-0.045, +0.045])
# Front section (y < -0.05) and rear section (y > +0.75) leave a clean hidden chasm slot under SUSAH so it rises dramatically at f78-f87!
make_box('Slate_L', STAGE2 + Vector((-7.045, -5.6, -0.35)), (14.0, 11.1, 0.70), M_SLATE, bev=0.018)
make_box('Slate_R', STAGE2 + Vector((7.045, -5.6, -0.35)), (14.0, 11.1, 0.70), M_SLATE, bev=0.018)
make_box('Slate_BackL', STAGE2 + Vector((-7.045, 5.8, -0.35)), (14.0, 10.1, 0.70), M_SLATE, bev=0.018)
make_box('Slate_BackR', STAGE2 + Vector((7.045, 5.8, -0.35)), (14.0, 10.1, 0.70), M_SLATE, bev=0.018)
make_box('Slate_SlotFloor', STAGE2 + Vector((0.0, 0.35, -2.20)), (16.0, 2.0, 0.40), M_SLATE, bev=0.0)
# Glowing white central seam strip recessed cleanly inside the split
make_box('Slate_SeamGlow', STAGE2 + Vector((0.0, 0.0, -0.04)), (0.09, 20.0, 0.03), M_SEAM, bev=0.0)

# Etched crisp white 'dulu hidup' resting on the dark foreground split seam
DULU_OBJ = TG.build_brush_word(
    'Word_dulu', 'dulu hidup', width=3.55, thickness=0.155, mat=M_DULU_REV,
    flat=True, flatten=0.16, reveal_mode='stroke', slant=0.11, wobble=0.04
)
DULU_OBJ.location = STAGE2 + Vector((-1.775, -2.25, 0.014))

# Monumental plump cracked white clay 'SUSAH' (y = STAGE2.y + 0.30, z = 0)
SUSAH_W, SUSAH_H = 4.60, 1.88
SUSAH_CRACKS = {
    0: [[(-0.34, 1.62), (-0.16, 1.38), (-0.32, 1.15), (-0.12, 0.92)]],
    1: [[(-0.24, 0.14), (-0.08, 0.42), (-0.18, 0.72)]],
    2: [[(0.28, 1.68), (0.14, 1.36), (0.30, 1.06), (0.14, 0.78)]],
    3: [[(0.24, 0.12), (0.16, 0.46), (0.36, 0.78), (0.20, 1.08)]],
    4: [[(0.32, 1.78), (0.22, 1.44), (0.38, 1.16), (0.24, 0.88)]],
}
susah_layout = TG.layout_word(
    'SUSAH', SUSAH_W, SUSAH_H,
    envelope=lambda u: (0.0, 1.0 - 0.06 * math.sin(u * 8.0)),
    suits=('oval',), tracking=0.04,
    jitter=[(1.0, 1.5), (0.96, -1.2), (1.02, 1.5), (0.98, -1.2), (1.0, 1.0)]
)
SUSAH_OBJS = []
for i, (ch, contours, cx, lw) in enumerate(susah_layout):
    obj = TG.sculpt_clay(
        f'SUSAH_{i}_{ch}', contours, 0.56, M_WHITE,
        bevel=0.14, puff=0.15, dent=0.026, cracks=SUSAH_CRACKS.get(i, ()), seed=i + 31
    )
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= min_z
    obj.data.update()

    # Shape Keys: organic clay pinch-bulge & buckle-sag under hydraulic vise compression
    obj.shape_key_add(name='Basis')
    sk_bulge = obj.shape_key_add(name='PinchBulge')
    sk_buckle = obj.shape_key_add(name='BuckleSag')
    side_sign = -1.0 if i < 2 else (1.0 if i > 2 else 0.0)
    for vb, v1, v2 in zip(obj.data.vertices, sk_bulge.data, sk_buckle.data):
        x_, y_, z_ = vb.co
        hn = max(0.0, min(1.0, z_ / SUSAH_H))
        belly = math.sin(math.pi * hn)
        # Squeeze X slightly, swell belly dramatically in Y and puff top upward
        v1.co = (x_ * (0.86 + 0.06 * belly), y_ * (1.0 + 0.52 * belly), z_ * (1.0 + 0.08 * belly))
        # Subtle buckling curve under heavy lateral vise load
        v2.co = (x_ - 0.10 * side_sign * hn * hn, y_ - 0.16 * belly, z_ * (0.97 + 0.03 * hn))
    SUSAH_OBJS.append((obj, cx - SUSAH_W * 0.5, lw, sk_bulge, sk_buckle))

# Twin Massive Stepped Charcoal Tectonic Table-Rail Vise Slabs
# Lower jaw (z=0..2.02) presses snugly against compressed SUSAH (closes from x=+-3.60 to +-2.07, zero clipping!).
# Upper monolith jamb (z=2.02..8.80, stepped inward by 1.445m) closes from +-2.155 to +-0.625,
# FIRMLY CLAMPING both diagonal opposite corners of the 18-deg tilted 1.18x black playing card (half_span=0.642m)!
def build_vise_slab(name, sign):
    """sign = -1 for Left Slab (inner edge at local x=0 extending to -X), +1 for Right Slab."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    # Lower heavy matte-charcoal casino table-rail jaw (inner face at local x = 0)
    make_box(name + '_Lower', (sign * 2.40, 0.70, 1.01), (4.80, 3.10, 2.02), M_SLAB, bev=0.065, parent=root)
    # Sleek deep-charcoal chamfered inner rail bolster (high contrast against bright white SUSAH!)
    make_box(name + '_RailTrim', (sign * 0.12, 0.45, 1.01), (0.26, 2.85, 1.88), M_SLAB_TRIM, bev=0.055, parent=root)
    # Upper towering monolith jamb stepped inward toward X=0 by 1.495m (inner face at local x = -sign*1.495)
    # Closed lower_x=2.07 -> upper_x=0.575m, firmly biting both opposite corners of the 18-deg card (half_span=0.642m) at front plane y=0.68!
    make_box(name + '_Upper', (sign * (3.17 - 1.495), 1.45, 5.42), (6.34, 1.90, 6.80), M_SLAB, bev=0.045, parent=root)
    # Secondary rear baffle ensuring ZERO stray light leaks around outer edges of the glowing slit
    make_box(name + '_Baffle', (sign * (4.00 - 1.495), 2.15, 4.20), (8.00, 0.50, 9.20), M_SLAB, bev=0.02, parent=root)
    return root


VISE_L = build_vise_slab('Vise_L', -1.0)
VISE_R = build_vise_slab('Vise_R', +1.0)

# Blazing vertical studio-white light panel directly behind the closing upper aperture
SLIT_PANEL = make_box('Slit_GlowPanel', STAGE2 + Vector((0.0, 3.15, 4.40)), (3.20, 0.12, 9.20), M_SLIT, bev=0.0)
SLIT_PANEL.visible_shadow = False

# Wedged upright black playing card in Act II (visually continuous from the lens-wipe card!)
WEDGED_CARD = build_hero_card('HeroCard_Wedged')

# Isolate Act I vs Act II objects cleanly so Act II NEVER leaks into Act I bright studio void!
ALL_SCENE_OBJS = list(sc.collection.objects)
HERO_CARD_SET = {HERO_CARD} | set(HERO_CARD.children_recursive)
HERO_CHIP_SET = {HERO_CHIP} | set(HERO_CHIP.children_recursive)
WEDGED_CARD_SET = {WEDGED_CARD} | set(WEDGED_CARD.children_recursive)
ACT1_OBJS = [o for o in ALL_SCENE_OBJS[:ACT2_START_COUNT] if o not in HERO_CARD_SET and o not in HERO_CHIP_SET]
ACT2_OBJS = [o for o in ALL_SCENE_OBJS[ACT2_START_COUNT:] if o not in WEDGED_CARD_SET]


# ==============================================================================
# BEAT-SNAPPED VARIABLE-BANDWIDTH CAMERA ENGINE (134 BPM)
# ==============================================================================
Z_UP = Vector((0.0, 0.0, 1.0))


def look_quat(pos, tgt, up_vec, roll_deg):
    fwd = (Vector(tgt) - Vector(pos)).normalized()
    right = fwd.cross(Vector(up_vec)).normalized()
    up = right.cross(fwd)
    q = Matrix((right, up, -fwd)).transposed().to_quaternion()
    return q @ Quaternion((0.0, 0.0, 1.0), math.radians(roll_deg))


# Act I Keyframes (f <= 64): (frame, pos, target, up, roll_deg, lens_mm, focus_override_or_None, sigma_local)
CK_ACT1 = [
    (-8,  arc_pt(0.20, -25.0, 0.46), arc_pt(9.2, -19.5, 0.92), Z_UP, -15.0, 24.0, 5.2, 1.4),
    (0,   arc_pt(0.75, -24.0, 0.50), arc_pt(9.3, -18.5, 0.96), Z_UP, -14.0, 24.0, 6.8, 1.3),
    (6,   arc_pt(2.25, -21.2, 0.86), arc_pt(9.3, -18.2, 1.00), Z_UP,  -9.5, 24.0, 6.8, 1.1),  # Bold Dutch bank through f4-f9!
    (9,   arc_pt(2.68, -20.0, 1.04), arc_pt(9.4, -18.6, 1.03), Z_UP,  -4.5, 24.0, 6.7, 1.0),
    (11.5, arc_pt(2.88, -19.4, 1.12), arc_pt(9.4, -18.8, 1.04), Z_UP,  0.0, 24.0, 6.6, 2.2),  # Beat 2: crisp snap dead-level!
    (19,  arc_pt(3.15, -16.5, 1.24), arc_pt(9.4, -17.5, 1.02), Z_UP,   0.5, 25.0, 6.4, 2.0),  # Hold drift
    (22,  arc_pt(4.60,  -4.0, 2.75), arc_pt(8.8,  +2.0, 0.55), Z_UP,  11.0, 24.0, 5.4, 1.5),  # Beat 3: 75° whip-orbit up!
    (26,  arc_pt(7.60, +16.0, 5.30), arc_pt(8.4, +19.5, 0.02), arc_rad(20.0), 4.0, 26.0, 5.3, 1.6),
    (30,  arc_pt(8.40, +21.5, 5.65), arc_pt(8.4, +21.5, 0.00), arc_rad(21.5), 0.0, 26.0, 5.6, 2.5),  # Bird's-Eye Graphic Lock!
    (42,  arc_pt(8.40, +22.2, 5.55), arc_pt(8.4, +22.2, 0.00), arc_rad(22.2), 0.0, 26.0, 5.5, 1.0),  # Razor-sharp hold on 'tapi gak pake'
    (44.5, arc_pt(7.60, +27.5, 2.05), arc_pt(8.4, +53.5, 0.80), Z_UP,  -7.0, 23.0, 4.0, 1.1),        # Bar 2 Beat 1: fast dive down!
    (48,  arc_pt(7.45, +29.0, 0.86), arc_pt(8.4, +56.0, 0.82), Z_UP,   0.0, 22.0, 3.8, 2.0),         # Low 3/4 macro facing UANG!
    (54,  arc_pt(7.55, +30.5, 0.84), arc_pt(8.4, +56.0, 0.80), Z_UP,   0.0, 22.0, 3.6, 2.2),         # Beat 2: Croupier swipe!
    (61,  arc_pt(7.70, +33.0, 0.92), arc_pt(8.5, +56.0, 0.82), Z_UP,   1.5, 22.0, 3.4, 2.4),         # Empty betting circle!
    (68,  arc_pt(7.85, +35.0, 1.00), arc_pt(8.6, +56.0, 0.84), Z_UP,   2.5, 22.0, 3.2, 2.4),
]

# Act II Keyframes (f >= 65): quiet @iluxhaep spotlight on 'dulu hidup' -> clean push past into vise climax!
CK_ACT2 = [
    (60,  STAGE2 + Vector((0.0, -7.2, 2.55)), STAGE2 + Vector((0.0, -2.0, 0.30)), Z_UP,  0.0, 28.0, 5.5, 3.0),
    (65,  STAGE2 + Vector((0.0, -6.9, 2.42)), STAGE2 + Vector((0.0, -1.9, 0.35)), Z_UP,  0.0, 28.0, 5.2, 3.0),
    (73,  STAGE2 + Vector((0.0, -6.5, 2.24)), STAGE2 + Vector((0.0, -1.6, 0.42)), Z_UP,  0.0, 28.0, 4.9, 3.0),  # Spotlight squarely on 'dulu hidup'!
    (83,  STAGE2 + Vector((0.0, -5.9, 1.98)), STAGE2 + Vector((0.0, -0.7, 0.85)), Z_UP,  0.0, 27.0, 5.4, 2.4),  # SUSAH rising out of dark slot!
    (93,  STAGE2 + Vector((0.0, -4.95, 1.66)), STAGE2 + Vector((0.0,  0.5, 1.68)), Z_UP, 0.0, 25.0, 5.3, 2.2),  # 'dulu hidup' 100% below bottom border!
    (108, STAGE2 + Vector((0.0, -5.25, 1.64)), STAGE2 + Vector((0.0,  0.6, 1.72)), Z_UP, 0.0, 26.0, 5.8, 2.8),  # Vise clamps tight on wedged card!
    (128, STAGE2 + Vector((0.0, -5.45, 1.62)), STAGE2 + Vector((0.0,  0.6, 1.78)), Z_UP, 0.0, 26.0, 6.0, 3.2),
]


def prep_cam_keys(keys):
    quats = []
    for k in keys:
        q = look_quat(k[1], k[2], k[3], k[4])
        if quats and quats[-1].dot(q) < 0.0:
            q.negate()
        quats.append(q)
    return quats


Q_ACT1 = prep_cam_keys(CK_ACT1)
Q_ACT2 = prep_cam_keys(CK_ACT2)


def sample_raw_cam(keys, quats, f):
    f = max(keys[0][0], min(keys[-1][0] - 1e-4, f))
    i = max(idx for idx in range(len(keys) - 1) if keys[idx][0] <= f)
    a, b = keys[i], keys[i + 1]
    u = (f - a[0]) / (b[0] - a[0])
    pos = a[1].lerp(b[1], u)
    q = quats[i].slerp(quats[i + 1], u)
    lens = a[5] + (b[5] - a[5]) * u
    fa = a[6] if a[6] is not None else (Vector(a[2]) - Vector(a[1])).length
    fb = b[6] if b[6] is not None else (Vector(b[2]) - Vector(b[1])).length
    foc = fa + (fb - fa) * u
    sig = a[7] + (b[7] - a[7]) * u
    return pos, q, lens, foc, sig


def eval_cam(f):
    """Evaluate variable-bandwidth Gaussian-smoothed camera + beat-locked 2f impact shake."""
    keys, quats = (CK_ACT1, Q_ACT1) if f <= 64.5 else (CK_ACT2, Q_ACT2)
    _, _, _, _, sig_local = sample_raw_cam(keys, quats, f)
    sig = max(0.8, sig_local)

    acc_p = Vector((0.0, 0.0, 0.0))
    acc_q = [0.0, 0.0, 0.0, 0.0]
    acc_l = 0.0
    acc_f = 0.0
    wt_sum = 0.0
    q_ref = None
    half_win = int(math.ceil(sig * 3.2)) * 2
    for k in range(-half_win, half_win + 1):
        d = k * 0.5
        w = math.exp(-(d * d) / (2.0 * sig * sig))
        p, q, l, foc, _ = sample_raw_cam(keys, quats, f + d)
        if q_ref is None:
            q_ref = q
        elif q_ref.dot(q) < 0.0:
            q = -q
        acc_p += p * w
        for c_idx in range(4):
            acc_q[c_idx] += q[c_idx] * w
        acc_l += l * w
        acc_f += foc * w
        wt_sum += w

    pos = acc_p / wt_sum
    qn = Quaternion([c / wt_sum for c in acc_q]).normalized()
    lens = acc_l / wt_sum
    foc = acc_f / wt_sum

    # 2-frame damped micro-impact camera shake on Beat 2 UANG swipe (f54) & Vise lock (f108)
    for hit_f, amp_z, amp_roll in ((54.0, 0.055, 1.5), (108.0, 0.045, 0.9)):
        dt = f - hit_f
        if 0.0 <= dt < 5.0:
            env = math.exp(-0.95 * dt) * math.sin(2.4 * dt)
            pos = pos + Vector((0.0, 0.0, amp_z * env))
            qn = qn @ Quaternion((0.0, 0.0, 1.0), math.radians(amp_roll * env))

    return pos, qn, lens, foc


cam_data = bpy.data.cameras.new('MainCam')
cam_obj = bpy.data.objects.new('MainCam', cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj
cam_obj.rotation_mode = 'QUATERNION'
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 1.4
cam_data.clip_start = 0.05
cam_data.clip_end = 250.0


# ==============================================================================
# LIGHTING (Bright Daylight Studio -> Hard Polarity Flip -> Dark Spotlight Vise)
# ==============================================================================
world = bpy.data.worlds.new('World')
sc.world = world
w_nt = world.node_tree
bg_node = next(n for n in w_nt.nodes if n.type == 'BACKGROUND')
# Is Camera Ray split: bright pure studio white for camera, restrained 0.32x diffuse fill for crisp clay shadows!
lp = w_nt.nodes.new('ShaderNodeLightPath')
mr = w_nt.nodes.new('ShaderNodeMapRange')
mr.inputs['To Min'].default_value = 0.32
mr.inputs['To Max'].default_value = 1.0
w_nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs['Value'])
w_nt.links.new(mr.outputs['Result'], bg_node.inputs['Strength'])


def add_light(name, kind, loc, tgt, energy, size, col=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SUN':
        ld.angle = size
    elif kind == 'AREA':
        ld.shape = 'RECTANGLE'
        ld.size = size[0]
        ld.size_y = size[1]
    elif kind == 'SPOT':
        ld.shadow_soft_size = size
    return ld, lo


# Act I daylight sun + gentle architectural rim
SUN_ACT1, _ = add_light('Sun_Act1', 'SUN', (-8.0, -14.0, 12.0), (2.0, 0.0, 0.0), 3.4, 0.14, (1.0, 0.99, 0.97))
RIM_ACT1, _ = add_light('Rim_Act1', 'SUN', (12.0, 8.0, 7.0), (0.0, -2.0, 0.0), 0.75, 0.35, (0.94, 0.97, 1.0))

# Act II pitch-black void lighting: ONE tight @iluxhaep spotlight pool on 'dulu hidup' (f65..f83),
# widening dramatically as SUSAH rises and blazing slit detonates on Bar 3 (f86..f114)!
SPOT_ACT2, SPOT_ACT2_OBJ = add_light(
    'Spot_Act2', 'SPOT',
    STAGE2 + Vector((0.0, -2.1, 8.6)),
    STAGE2 + Vector((0.0, -2.0, 0.0)),
    0.0, 0.35, (1.0, 0.985, 0.96)
)
SPOT_ACT2.spot_size = math.radians(36.0)
SPOT_ACT2.spot_blend = 0.45

# Razor-sharp vertical area light blasting straight forward from the closing slit!
SLIT_LIGHT, _ = add_light(
    'Area_Slit', 'AREA',
    STAGE2 + Vector((0.0, 2.55, 2.75)),
    STAGE2 + Vector((0.0, -3.5, 1.0)),
    0.0, (1.10, 6.4), (1.0, 0.99, 0.98)
)

# Subtle cool rim from front-top-left so dark charcoal vise slab bevels stay readable against pitch-black void!
SLAB_RIM, _ = add_light(
    'Area_SlabRim', 'AREA',
    STAGE2 + Vector((-3.5, -5.5, 5.2)),
    STAGE2 + Vector((0.0, 0.6, 1.4)),
    0.0, (2.2, 1.6), (0.86, 0.92, 1.0)
)


# ==============================================================================
# ANIMATION BAKING (With Sub-Frame Cut Guards at 64.35 & 64.65 for Clean Motion Blur!)
# ==============================================================================
# Keyframe evaluation points: all integer frames -3..122 PLUS 64.35 & 64.65 so Cycles
# centered motion blur ([f-0.13, f+0.13]) NEVER streaks across the 45m card-wipe cut!
EVAL_FRAMES = [float(f) for f in range(-3, 65)] + [64.35, 64.65] + [float(f) for f in range(65, 123)]


def card_act1_pose(f, cam_p, cam_q):
    """Analytic hero black playing card trajectory for Act I (1.3x scale, zero floor/letter clipping!)."""
    flat_x = Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5)
    # 1.30x bold hero scale across Beats 1-3, easing to 1.0x strictly for lens wipe
    scl = 1.30 - 0.30 * ss(60.5, 62.5, f)
    if f <= 21.5:
        # Beat 1: bold cheeky banked glide skimming above curved felt in foreground lane!
        u = ease_out_cubic(-2.0, 21.5, f)
        phi = -44.0 + 36.0 * u  # sweeps -44 -> -8 (heroic visible foreground-right at f12!)
        r = 7.70 - 0.10 * math.sin(math.pi * u)
        bank = math.radians(-14.0 * math.sin(math.pi * u) - 8.0 * (1.0 - u))
        pitch = math.radians(10.0 * math.sin(math.pi * u))
        # Exact zero-floor-clipping Z height!
        z_min_clear = 0.14 + scl * (0.56 * abs(math.sin(pitch)) + 0.39 * abs(math.sin(bank)))
        pos = arc_pt(r, phi, max(0.32, z_min_clear + 0.06 * math.sin(math.pi * u)))
        spin_z = math.radians(-phi + 190.0 * u)
        q = Quaternion((0.0, 0.0, 1.0), spin_z) @ Quaternion((0.0, 1.0, 0.0), bank) @ Quaternion((1.0, 0.0, 0.0), pitch) @ flat_x
        return pos, q, scl
    elif f <= 45.5:
        # Beat 2->3 transition: skirts cleanly OUTSIDE outer betting line (r=10.15) so 'tapi gak pake' stays 100% unobstructed!
        u = ss(21.5, 45.5, f)
        phi = -8.0 + 50.0 * u
        r = 7.70 + 2.45 * math.sin(math.pi * u)
        pos = arc_pt(r, phi, 0.10 + 0.05 * math.sin(math.pi * u))
        q = Quaternion((0.0, 0.0, 1.0), math.radians(-phi + 190.0 + 170.0 * u)) @ flat_x
        return pos, q, scl
    elif f <= 53.5:
        # Beat 3 poised: sits bold & sleek low-foreground left facing UANG (strictly above felt!)
        u = ss(45.5, 48.0, f)
        p0 = arc_pt(7.70, 42.0, 0.10)
        p1 = UANG_POS - UANG_FWD * 1.48 - UANG_RIGHT * 0.72 + Vector((0.0, 0.0, 0.22))
        pos = p0.lerp(p1, u)
        pos.z += 0.025 * math.sin((f - 46.0) * 0.7)
        q_target = Quaternion((0.0, 0.0, 1.0), UANG_YAW + math.radians(22.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-10.0)) @ flat_x
        q_start = Quaternion((0.0, 0.0, 1.0), math.radians(-42.0 + 360.0)) @ flat_x
        return pos, q_start.slerp(q_target, u), scl
    elif f <= 60.5:
        # Beat 2 (f54): COCKY CROUPIER SWIPE cleanly IN FRONT OF UANG's base, sweeping all 4 letters cohesively screen-RIGHT!
        # Stays strictly ABOVE felt & IN FRONT of the sweeping letters -> ZERO floor or mesh clipping!
        u = ease_out_cubic(53.5, 60.5, f)
        p_start = UANG_POS - UANG_FWD * 1.48 - UANG_RIGHT * 0.72 + Vector((0.0, 0.0, 0.22))
        p_mid = UANG_POS - UANG_FWD * 0.65 + UANG_RIGHT * 0.65 + Vector((0.0, 0.0, 0.18))
        p_end = UANG_POS - UANG_FWD * 0.75 + UANG_RIGHT * 1.35 + Vector((0.0, 0.0, 0.82))  # Kicks cleanly UP into air at f60!
        iu = 1.0 - u
        pos = p_start * (iu * iu) + p_mid * (2.0 * u * iu) + p_end * (u * u)
        pitch_kick = math.radians(48.0 * ss(57.2, 60.5, f))
        bank_kick = math.radians(-16.0 * ss(54.0, 59.5, f))
        # Exact zero-floor-clipping safety clamp!
        min_z = 0.10 + scl * (0.56 * abs(math.sin(pitch_kick)) + 0.39 * abs(math.sin(bank_kick)))
        pos.z = max(pos.z, min_z)
        spin = UANG_YAW + math.radians(22.0 - 350.0 * u)
        q = Quaternion((0.0, 0.0, 1.0), spin) @ Quaternion((0.0, 1.0, 0.0), bank_kick) @ Quaternion((1.0, 0.0, 0.0), pitch_kick) @ flat_x
        return pos, q, scl
    else:
        # f60.5 -> f64.35: PHYSICAL CARD SHUTTER WIPE directly across camera lens!
        p_kick = UANG_POS - UANG_FWD * 0.75 + UANG_RIGHT * 1.35 + Vector((0.0, 0.0, 0.82))
        loc_x = -0.58 + 0.48 * ss(62.0, 64.35, f)
        loc_y = 0.40
        loc_z = -0.175
        p_lens = cam_p + cam_q @ Vector((loc_x, loc_y, loc_z))
        q_lens = cam_q @ Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5) @ Quaternion((0.0, 1.0, 0.0), math.radians(16.0))
        q_kick = Quaternion((0.0, 0.0, 1.0), UANG_YAW - math.radians(328.0)) @ Quaternion((0.0, 1.0, 0.0), math.radians(-16.0)) @ Quaternion((1.0, 0.0, 0.0), math.radians(48.0)) @ flat_x
        w_blend = ss(60.5, 62.5, f)
        return p_kick.lerp(p_lens, w_blend), q_kick.slerp(q_lens, w_blend), scl


def card_act2_wipe_pose(f, cam_p, cam_q):
    """Continuation of the lens-wipe card exiting off-right on f64.65..f68.5 into Act II void."""
    u = ss(64.65, 68.0, f)
    loc_x = 0.06 + 0.85 * u
    loc_y = 0.36 - 0.12 * u
    loc_z = -0.155 - 0.12 * u
    pos = cam_p + cam_q @ Vector((loc_x, loc_y, loc_z))
    q = cam_q @ Quaternion((1.0, 0.0, 0.0), -math.pi * 0.5) @ Quaternion((0.0, 1.0, 0.0), math.radians(11.0 - 18.0 * u))
    return pos, q


def bake_kf(obj, f, loc=None, rot_e=None, rot_q=None, scl=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert('location', frame=f)
    if rot_e is not None:
        obj.rotation_euler = rot_e
        obj.keyframe_insert('rotation_euler', frame=f)
    if rot_q is not None:
        obj.rotation_quaternion = rot_q
        obj.keyframe_insert('rotation_quaternion', frame=f)
    if scl is not None:
        obj.scale = scl
        obj.keyframe_insert('scale', frame=f)


# Pre-bake all frame states cleanly
for f in EVAL_FRAMES:
    # 1. Camera
    cp, cq, clens, cfoc = eval_cam(f)
    bake_kf(cam_obj, f, loc=cp, rot_q=cq)
    cam_data.lens = clens
    cam_data.keyframe_insert('lens', frame=f)
    cam_data.dof.focus_distance = cfoc
    cam_data.dof.keyframe_insert('focus_distance', frame=f)

    # 2. World & Lighting (Hard Polarity Flip strictly between f64.35 and f64.65!)
    is_act2 = f > 64.5
    if not is_act2:
        bg_node.inputs[0].default_value = (1.72, 1.74, 1.77, 1.0)
        SUN_ACT1.energy = 3.5
        RIM_ACT1.energy = 0.75
        SPOT_ACT2.energy = 0.0
        SLIT_LIGHT.energy = 0.0
        SLAB_RIM.energy = 0.0
        SOCK_SLIT_E.default_value = 0.0
        SOCK_SEAM_E.default_value = 0.0
    else:
        bg_node.inputs[0].default_value = (0.0010, 0.0010, 0.0015, 1.0)
        SUN_ACT1.energy = 0.0
        RIM_ACT1.energy = 0.0
        spot_on = ss(64.8, 69.0, f)
        # Tight quiet @iluxhaep spotlight on 'dulu hidup' (f65..f78), widening dramatically onto SUSAH (f78..f92)!
        spot_open = ss(78.0, 92.0, f)
        slit_ramp = ss(85.0, 104.0, f)
        SPOT_ACT2.energy = (1800.0 + 1100.0 * spot_open) * spot_on
        SPOT_ACT2.spot_size = math.radians(34.0 + 30.0 * spot_open)
        SPOT_ACT2.keyframe_insert('spot_size', frame=f)
        spot_tgt = STAGE2 + Vector((0.0, -2.1 + 2.3 * spot_open, 0.15 + 0.65 * spot_open))
        SPOT_ACT2_OBJ.rotation_euler = (spot_tgt - SPOT_ACT2_OBJ.location).to_track_quat('-Z', 'Y').to_euler()
        SPOT_ACT2_OBJ.keyframe_insert('rotation_euler', frame=f)

        SLIT_LIGHT.energy = 4000.0 * slit_ramp
        SLAB_RIM.energy = (70.0 + 220.0 * spot_open) * spot_on
        SOCK_SLIT_E.default_value = 20.0 * slit_ramp
        SOCK_SEAM_E.default_value = 0.30 * spot_on + 5.2 * slit_ramp

    # Strict act visibility isolation ONLY at cut transition keyframes (keeps Cycles GPU persistent_data fast!)
    if f in (-3.0, 64.35, 64.65, 122.0):
        for o1 in ACT1_OBJS:
            o1.hide_render = is_act2
            o1.keyframe_insert('hide_render', frame=f)
        for o2 in ACT2_OBJS:
            o2.hide_render = (not is_act2)
            o2.keyframe_insert('hide_render', frame=f)

    bg_node.inputs[0].keyframe_insert('default_value', frame=f)
    for l_obj in (SUN_ACT1, RIM_ACT1, SPOT_ACT2, SLIT_LIGHT, SLAB_RIM):
        l_obj.keyframe_insert('energy', frame=f)
    SOCK_SLIT_E.keyframe_insert('default_value', frame=f)
    SOCK_SEAM_E.keyframe_insert('default_value', frame=f)

    # 3. Beat 1: TARUHAN spring-pop wave synced to Hero Card slice + aku shader reveal
    for fg, base_pos, phi_i, idx in TAR_OBJS:
        t0 = 1.5 + idx * 1.15  # All 7 letters upright & settled by f12!
        dt = f - t0
        a = spring_pop(dt, decay=0.36, freq=0.55)
        sz = 1.0 + (0.18 * math.exp(-0.28 * dt) * math.sin(0.65 * dt) if dt > 0.0 else 0.0)
        # Rotate cleanly upright around local X axis (pitch -90 -> 0) in local arc orientation
        q_arc = Quaternion((0.0, 0.0, 1.0), -math.radians(phi_i))
        q_pop = Quaternion((1.0, 0.0, 0.0), math.radians(-90.0 * (1.0 - a)))
        fg.rotation_mode = 'QUATERNION'
        bake_kf(fg, f, loc=base_pos, rot_q=q_arc @ q_pop, scl=(1.0 / math.sqrt(sz), 1.0 / math.sqrt(sz), sz))

    SOCK_AKU_REV.default_value = -0.02 + 1.07 * ss(1.5, 9.5, f)
    SOCK_AKU_REV.keyframe_insert('default_value', frame=f)

    # 4. Beat 2: White Milled Hero Chip glides smoothly along curved lane -> unveils 'tapi gak pake' cleanly with rim clearance!
    chip_u = ss(23.0, 36.2, f)
    chip_phi = 5.0 + 37.5 * chip_u  # Ends at 42.5 deg (0.35m clean felt gap past 'pake' at 35.5 deg!)
    bake_kf(
        HERO_CHIP, f,
        loc=arc_pt(TAPI_R, chip_phi, 0.078),
        rot_e=(0.0, 0.0, math.radians(-chip_phi + 235.0 * chip_u))
    )
    # Hide white chip during Beat 1 (f < 21) using sparse keyframes for fast persistent_data!
    if f in (-3.0, 20.0, 21.0, 64.35, 64.65):
        hide_chip = is_act2 or (f < 21.0)
        HERO_CHIP.hide_render = hide_chip
        HERO_CHIP.keyframe_insert('hide_render', frame=f)
        for ch_child in HERO_CHIP.children_recursive:
            ch_child.hide_render = hide_chip
            ch_child.keyframe_insert('hide_render', frame=f)
    # Exact millimeter match: reveal right behind chip's trailing edge
    trail_phi = chip_phi - 2.4
    tapi_u = max(-0.02, min(1.05, (trail_phi - TAPI_PHI0) / (TAPI_PHI1 - TAPI_PHI0)))
    SOCK_TAPI_REV.default_value = tapi_u
    SOCK_TAPI_REV.keyframe_insert('default_value', frame=f)

    # 5. Beat 3: UANG arrogant layered monoliths casually swept sideways out of betting circle on f54
    for core, p_base, (dx, dfwd, spin_deg, t_hit) in UANG_OBJS:
        u_sw = ease_out_cubic(t_hit, t_hit + 7.5, f)
        p_cur = p_base + UANG_RIGHT * (dx * u_sw) + UANG_FWD * (dfwd * u_sw)
        # Subtle weighted lean during slide that settles cleanly back onto base
        tilt = math.radians(11.0 * math.sin(math.pi * u_sw) * (1.0 if dx > 0 else -1.0))
        bake_kf(core, f, loc=p_cur, rot_e=(0.0, tilt, UANG_YAW + math.radians(spin_deg * u_sw)))

    # 6. Hero Black Playing Card (Act I mover + f64-67 lens wipe!)
    if not is_act2:
        card_p, card_q, card_s = card_act1_pose(f, cp, cq)
        hide_hcard = False
    else:
        card_p, card_q = card_act2_wipe_pose(f, cp, cq)
        card_s = 1.0
        hide_hcard = f > 69.0
    bake_kf(HERO_CARD, f, loc=card_p, rot_q=card_q, scl=(card_s, card_s, card_s))
    if f in (-3.0, 64.35, 64.65, 69.0, 70.0):
        for hc_o in HERO_CARD_SET:
            hc_o.hide_render = hide_hcard
            hc_o.keyframe_insert('hide_render', frame=f)

    # 7. Act II: Etched 'dulu hidup' -> Monolithic rising 'SUSAH' -> Stepped Tectonic Vise Clamping Wedged Card!
    SOCK_DULU_REV.default_value = -0.02 + 1.07 * ss(67.0, 78.5, f)
    SOCK_DULU_REV.keyframe_insert('default_value', frame=f)

    # Vise closure curve (Bar 3 Beat 1 = f86 -> locks DEAD-TIGHT onto 18-deg wedged card corners at f106!)
    vise_u = ease_in_out_quint(85.5, 106.0, f)
    clamp_dt = f - 106.0
    clamp_vib = 0.026 * math.exp(-0.85 * clamp_dt) * math.sin(2.5 * clamp_dt) if 0.0 <= clamp_dt < 6.0 else 0.0
    # Lower jaw closes 3.60 -> 2.07 (exact snug kiss on S & H, ZERO clipping!);
    # Upper monolith jamb (stepped inward 1.445m) closes 2.155 -> 0.625 (pinches card half_span=0.642m firmly!)
    lower_x = 3.60 - (3.60 - 2.07) * vise_u + clamp_vib
    bake_kf(VISE_L, f, loc=STAGE2 + Vector((-lower_x, 0.0, 0.0)))
    bake_kf(VISE_R, f, loc=STAGE2 + Vector((+lower_x, 0.0, 0.0)))

    # SUSAH stays hidden beneath dark chasm during 'dulu hidup' (f65..f77), then rises heavily at f78..f87!
    susah_rise = ease_out_cubic(77.5, 87.0, f)
    susah_z = -2.02 + 2.025 * susah_rise
    comp_x = 1.0 - 0.14 * vise_u
    for idx, (obj, lx0, lw, sk_bulge, sk_buckle) in enumerate(SUSAH_OBJS):
        shud = 0.9 * math.sin(f * 2.7 + idx * 1.7) * ss(87.0, 92.0, f) * (1.0 - ss(104.0, 109.0, f))
        buck_yaw = (4.5, -3.5, 2.5, -4.5, 3.5)[idx] * vise_u
        buck_roll = (-2.0, 1.4, -1.6, 1.3, -2.0)[idx] * vise_u + shud
        bake_kf(
            obj, f,
            loc=STAGE2 + Vector((lx0 * comp_x, 0.30, susah_z)),
            rot_e=(0.0, math.radians(buck_roll), math.radians(buck_yaw)),
            scl=(1.0 - 0.10 * vise_u, 1.0, 1.0 + 0.04 * vise_u)
        )
        sk_bulge.value = 0.90 * vise_u
        sk_bulge.keyframe_insert('value', frame=f)
        sk_buckle.value = 0.72 * vise_u
        sk_buckle.keyframe_insert('value', frame=f)

    # Wedged black playing card (1.18x, bold 18-deg diagonal brace!) at FRONT plane (y=0.68) of upper monolith walls!
    # Zero perspective air gap: both diagonal corners ((-0.64, 2.25) & (+0.64, 3.47)) clamp directly into the x=+-0.575 walls!
    w_in = ease_out_cubic(84.0, 90.5, f)
    w_z = 5.80 - (5.80 - 2.86) * w_in
    w_roll = math.radians(28.0 - 10.0 * w_in + (1.0 * clamp_vib * 24.0))  # settles squarely at 18.0 deg brace!
    if f in (-3.0, 64.35, 64.65, 83.0, 84.0):
        hide_wedged = (not is_act2) or (f < 84.0)
        WEDGED_CARD.hide_render = hide_wedged
        WEDGED_CARD.keyframe_insert('hide_render', frame=f)
        for wc_child in WEDGED_CARD.children_recursive:
            wc_child.hide_render = hide_wedged
            wc_child.keyframe_insert('hide_render', frame=f)
    bake_kf(
        WEDGED_CARD, f,
        loc=STAGE2 + Vector((0.0, 0.68, w_z)),
        rot_q=Quaternion((0.0, 1.0, 0.0), w_roll),
        scl=(1.18, 1.18, 1.18)
    )

# Enforce LINEAR interpolation strictly on the sub-frame cut bridge (64.35 -> 64.65) so zero spline overshoot!
for obj_check in (cam_obj, HERO_CARD):
    if obj_check.animation_data and obj_check.animation_data.action:
        act = obj_check.animation_data.action
        # Handle Blender 5.x layered actions or legacy fcurves safely
        fcurves = []
        if hasattr(act, 'fcurves'):
            fcurves = list(act.fcurves)
        elif hasattr(act, 'layers'):
            for lay in act.layers:
                for strip in lay.strips:
                    for bag in strip.channelbags:
                        fcurves.extend(bag.fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if 63.5 <= kp.co.x <= 65.5:
                    kp.interpolation = 'LINEAR'

# ==============================================================================
# AUTOMATED FRAMING & CAMERA TELEMETRY QA (world_to_camera_view)
# ==============================================================================
sc.render.resolution_x, sc.render.resolution_y = RES_W, RES_H


def check_bounds(f, label, world_pts, margin=0.04):
    sc.frame_set(f)
    xs, ys, zs = [], [], []
    for pt in world_pts:
        co = world_to_camera_view(sc, cam_obj, pt)
        xs.append(co.x)
        ys.append(co.y)
        zs.append(co.z)
    ok = all(z > 0.05 for z in zs) and min(xs) >= margin and max(xs) <= (1.0 - margin) and min(ys) >= margin and max(ys) <= (1.0 - margin)
    status = 'OK' if ok else 'CLIP!'
    print(f'[QA f={f:03d}] {label:<16} {status}  x=[{min(xs):.2f}, {max(xs):.2f}]  y=[{min(ys):.2f}, {max(ys):.2f}]  z_min={min(zs):.2f}')
    return ok


print('=== CAMERA & FRAMING QA ===')
check_bounds(12, 'TARUHAN', [arc_pt(9.55, TAR_PHI0, 0.1), arc_pt(9.55, TAR_PHI1, 0.1), arc_pt(9.55, -19.5, TAR_H)])
check_bounds(12, 'aku', [AKU_POS, AKU_POS + Vector((1.2, 0.0, 0.45))])
check_bounds(36, 'tapi gak pake', [arc_pt(TAPI_R, TAPI_PHI0, 0.02), arc_pt(TAPI_R, TAPI_PHI1, 0.02), arc_pt(TAPI_R, 21.5, 0.02)])
check_bounds(48, 'UANG', [UANG_POS - UANG_RIGHT * (UANG_W * 0.5), UANG_POS + UANG_RIGHT * (UANG_W * 0.5), UANG_POS + Vector((0, 0, UANG_H))])
check_bounds(78, 'dulu hidup', [STAGE2 + Vector((-1.77, -2.25, 0.02)), STAGE2 + Vector((1.77, -2.25, 0.02))])
sc.frame_set(98)
dulu_top_y = world_to_camera_view(sc, cam_obj, STAGE2 + Vector((0.0, -1.75, 0.03))).y
print(f'[QA f=098] dulu_exited      {"OK" if dulu_top_y < -0.02 else "PEEK!"}  top_y={dulu_top_y:.2f}')
check_bounds(114, 'SUSAH', [STAGE2 + Vector((-2.02, 0.30, 0.05)), STAGE2 + Vector((2.02, 0.30, 0.05)), STAGE2 + Vector((0.0, 0.30, SUSAH_H))])
check_bounds(114, 'WedgedCard', [STAGE2 + Vector((-0.64, 1.45, 2.09)), STAGE2 + Vector((0.64, 1.45, 3.63))])

# ==============================================================================
# RENDER SETUP (Cycles HIP GPU + Adaptive Sampling + OIDN + AgX High Contrast)
# ==============================================================================
r = sc.render
r.engine = 'CYCLES'
cy = sc.cycles
cy.samples = SPP
cy.use_adaptive_sampling = True
cy.adaptive_threshold = ADAPT_THRESH
cy.use_denoising = True
cy.max_bounces = 4
cy.diffuse_bounces = 3
cy.glossy_bounces = 2
cy.transmission_bounces = 0
cy.transparent_max_bounces = 48  # Eliminates 100% of overlapping hidden tube dots on fixed-topology shader reveal!

if THREADS > 0:
    r.threads_mode = 'FIXED'
    r.threads = THREADS

if FORCE_DEVICE == 'CPU':
    cy.device = 'CPU'
else:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'HIP'
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == 'HIP')
        if any(dev.type == 'HIP' for dev in prefs.devices):
            cy.device = 'GPU'
    except Exception as exc:
        print('HIP setup note:', exc)
print(f'RENDER DEVICE: {cy.device}  RES: {RES_W}x{RES_H}  SPP: {SPP}')

r.use_motion_blur = True
r.motion_blur_shutter = 0.26
r.motion_blur_position = 'CENTER'
r.use_persistent_data = True
r.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - High Contrast'

if SAVE_BLEND:
    os.makedirs(os.path.dirname(os.path.abspath(SAVE_BLEND)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE_BLEND))

if DRY_RUN:
    print('DRY RUN COMPLETE — exiting before render.')
    sys.exit(0)

os.makedirs(OUT_DIR, exist_ok=True)
frames_to_render = FRAME_LIST if FRAME_LIST is not None else list(range(F_START, F_END + 1, STEP))
rendered_paths = []
for f in frames_to_render:
    sc.frame_set(f)
    fp = os.path.join(OUT_DIR, f'f_{f:04d}.png')
    r.filepath = fp
    bpy.ops.render.render(write_still=True)
    rendered_paths.append((f, fp))

# Optional 4x4 contact sheet assembly (pure Blender numpy/image, zero extra packages!)
if CONTACT_OUT and len(rendered_paths) > 0:
    import numpy as np
    cols = 4
    rows = math.ceil(len(rendered_paths) / cols)
    sheet = np.zeros((rows * RES_H, cols * RES_W, 4), dtype=np.float32)
    sheet[:, :, 3] = 1.0
    for idx, (fnum, fp) in enumerate(rendered_paths):
        img = bpy.data.images.load(fp)
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((RES_H, RES_W, 4))
        bpy.data.images.remove(img)
        # Blender image pixels are bottom-to-top; place row 0 at top of contact sheet!
        r_idx = idx // cols
        c_idx = idx % cols
        y_top = (rows - 1 - r_idx) * RES_H
        sheet[y_top:y_top + RES_H, c_idx * RES_W:(c_idx + 1) * RES_W, :] = arr
        # 2px white divider border
        sheet[y_top:y_top + 2, c_idx * RES_W:(c_idx + 1) * RES_W, :3] = 0.85
        sheet[y_top:y_top + RES_H, c_idx * RES_W:c_idx * RES_W + 2, :3] = 0.85
    os.makedirs(os.path.dirname(os.path.abspath(CONTACT_OUT)), exist_ok=True)
    out_img = bpy.data.images.new('ContactSheet', width=cols * RES_W, height=rows * RES_H, alpha=False)
    out_img.pixels.foreach_set(sheet.ravel())
    out_img.filepath_raw = os.path.abspath(CONTACT_OUT)
    out_img.file_format = 'PNG'
    out_img.save()
    print('SAVED CONTACT SHEET:', os.path.abspath(CONTACT_OUT))
