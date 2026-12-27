"""Custom ADRO / Rocket Bunny Widebody Overfender & Carbon Track Aero Kit for Toyota GR86 (ZN8).

Assemblies built by semua():
  1. Front Widebody Overfenders + hollow rear air extractor vent, carbon louver vanes,
     rubber body gasket & 8x 3D socket fender rivets per side (Overfender_Depan).
  2. Rear Widebody Overfenders + inner arch return flange, rubber body gasket &
     10x 3D socket fender rivets per side (Overfender_Belakang).
  3. Sculpted Body-Colored Side Skirts + under-mounted Carbon Extension Blades +
     upturned Carbon Side Winglets / Shark Fins (Side_Skirt).
  4. Full-Width Carbon Front Splitter + Endplate Winglets + Upper Bumper Carbon Canards +
     Twin CNC Turnbuckle Support Struts (Splitter_Depan).
  5. Integrated Carbon Ducktail Trunk Lip Spoiler conforming to BAGASI_M & BELAKANG_M (Ducktail).
  6. Tall Swan-Neck Carbon GT Wing (inverted Clark-Y 3D airfoil + Gurney flap, CNC billet
     lightened swan-neck uprights & top-mount clevises, sculpted carbon endplates + Ti bolts) (GT_Wing).
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from . import common, geometri as G
from .common import (
    B,
    HALF_WB,
    S_FRONT_AXLE,
    S_REAR_AXLE,
    Z_AS,
    add_cyl,
    add_tube,
    clamp,
    ellipse_2d,
    mulus,
    new_obj,
    pchip,
    rounded_rect_2d,
)
from .geometri import (
    BAGASI_M,
    BELAKANG_M,
    DEPAN_M,
    SISI,
    WING_SPEC,
    baut,
    bulat,
    cor,
    loft,
    rangka3,
)


# ================================================================ HELPERS
def _sisi_x(s, z):
    """Scalar evaluation of master side surface SISI x(s, z)."""
    return float(SISI.f([[float(s), float(z)]])[0])


def _bagasi_z(x, s):
    """Scalar evaluation of master trunk deck surface BAGASI_M z(x, s)."""
    return float(BAGASI_M.f([[float(x), float(s)]])[0])


def _depan_s(x, z):
    """Scalar evaluation of master front fascia surface DEPAN_M s(x, z)."""
    return float(DEPAN_M.f([[float(x), float(z)]])[0])


def _loft_grid_obj(
    name,
    grid,
    mat,
    *,
    closed_j=False,
    cap_ends=(False, False),
    uv_scale=0.0,
    mirror=False,
    sharp_angle=44.0,
    expected_out_dir=None,
    box_uv_scale=0.0,
):
    """Create a smooth Class-A lofted mesh from working-space array grid[i, j] = (x, s, z).

    Handles explicit outward normal orientation checks on open shells and clean UVs on caps.
    """
    R = np.asarray(grid, float)
    m, n = R.shape[:2]
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new("UVMap") if uv_scale > 0.0 else None

    V = [[bm.verts.new(B(p[0], p[1], p[2])) for p in row] for row in R]

    if uv_scale > 0.0:
        U = np.zeros((m, n + 1))
        W = np.zeros((m, n + 1))
        ring_next = np.concatenate([R, R[:, :1]], axis=1)
        du = np.linalg.norm(np.diff(ring_next, axis=1), axis=2)
        U[:, 1:] = np.cumsum(du, axis=1)
        U -= U[:, -1:] * 0.5
        dw = np.linalg.norm(np.diff(R, axis=0), axis=2).mean(axis=1)
        W[1:] = np.cumsum(dw)[:, None]

    j_count = n if closed_j else n - 1
    for i in range(m - 1):
        for j in range(j_count):
            jn = (j + 1) % n
            verts = (V[i][j], V[i][jn], V[i + 1][jn], V[i + 1][j])
            if len({v for v in verts}) < 3:
                continue
            try:
                f = bm.faces.new(verts)
            except ValueError:
                continue
            if ul is not None:
                uv_coords = (
                    (U[i, j] * uv_scale, W[i, 0] * uv_scale),
                    (U[i, j + 1] * uv_scale, W[i, 0] * uv_scale),
                    (U[i + 1, j + 1] * uv_scale, W[i + 1, 0] * uv_scale),
                    (U[i + 1, j] * uv_scale, W[i + 1, 0] * uv_scale),
                )
                for loop, uv_c in zip(f.loops, uv_coords):
                    loop[ul].uv = uv_c

    def _cap_ring(ring, reverse=False):
        pts = list(reversed(ring)) if reverse else list(ring)
        # Deduplicate adjacent identical verts
        uniq = []
        for v in pts:
            if not uniq or (v.co - uniq[-1].co).length > 1e-6:
                uniq.append(v)
        if len(uniq) > 2 and (uniq[0].co - uniq[-1].co).length < 1e-6:
            uniq.pop()
        if len(uniq) >= 3:
            try:
                f = bm.faces.new(uniq)
                if ul is not None:
                    for loop in f.loops:
                        co = loop.vert.co
                        loop[ul].uv = (co.y * uv_scale, co.z * uv_scale)
            except ValueError:
                pass

    if cap_ends[0]:
        _cap_ring(V[0], reverse=False)
    if cap_ends[1]:
        _cap_ring(V[-1], reverse=True)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()

    if expected_out_dir is not None and len(bm.faces):
        ed = Vector(expected_out_dir).normalized()
        score = sum(f.normal.dot(ed) * f.calc_area() for f in bm.faces)
        if score < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)

    return new_obj(
        name,
        bm,
        mat,
        mirror=mirror,
        sharp_angle=sharp_angle,
        weighted=True,
        box_uv_scale=box_uv_scale if uv_scale <= 0.0 else 0.0,
    )


def _grid_normal_blender(grid, i, j):
    """Compute outward unit normal in Blender space at grid index (i, j), guaranteed +X biased."""
    R = np.asarray(grid, float)
    m, n = R.shape[:2]
    i0, i1 = max(0, i - 1), min(m - 1, i + 1)
    j0, j1 = max(0, j - 1), min(n - 1, j + 1)
    ti = B(*R[i1, j]) - B(*R[i0, j])
    tj = B(*R[i, j1]) - B(*R[i, j0])
    nrm = ti.cross(tj)
    if nrm.length < 1e-8:
        return Vector((1.0, 0.0, 0.0))
    nrm.normalize()
    if nrm.x < 0.0:
        nrm = -nrm
    return nrm


def _gasket_strip(name, pts_work, mat="Karet", radius_x=0.0038, radius_z=0.0026, mirror=True):
    """Build a crisp D-section rubber sealing trim strip following working-space points on SISI."""
    bm = bmesh.new()
    pts_b = [B(p[0], p[1], p[2]) for p in pts_work]
    # Rounded D-section profile
    prof = []
    for k in range(10):
        a = k * math.tau / 10.0
        prof.append((math.cos(a) * radius_z, math.sin(a) * radius_x))
    add_tube(bm, pts_b, prof, closed=False, cap=True, up_hint=Vector((1.0, 0.0, 0.0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, mat, mirror=mirror, sharp_angle=50.0)


def _apply_planar_uv(bm, scale=5.5, axes=(0, 1)):
    """Apply clean distortion-free planar UV coordinates in Blender space."""
    ul = bm.loops.layers.uv.verify()
    a0, a1 = axes
    for f in bm.faces:
        for loop in f.loops:
            c = loop.vert.co
            loop[ul].uv = (c[a0] * scale, c[a1] * scale)


# ================================================================ 1. FRONT WIDEBODY OVERFENDERS
def build_front_overfender():
    """ADRO / Rocket Bunny riveted front widebody overfender (x_max=0.968m) with real hollow air extractor vent."""
    s0, z0, r_in = S_FRONT_AXLE, Z_AS, 0.3420
    n_ang = 68

    # Angular sweep around front wheel arch: front bottom (216.5 deg) -> top (90 deg) -> rear bottom (-36.5 deg)
    ang_deg = np.linspace(216.5, -36.5, n_ang)

    # Outer mounting boundary / trailing vent edge (angle_deg descending -> flip for pchip)
    # Rear vertical leg stays generously wide (s_out = 0.408..0.425, ahead of DOOR_FRONT_SZ >= 0.425!)
    # so the rear fender haunch is muscular and forms a crisp deep rear-facing extractor vent with zero pinch!
    ak = np.array([-36.5, -20.0,   0.0,  18.0,  36.0,  52.0,  72.0,  90.0, 110.0, 130.0, 150.0, 172.0, 195.0, 216.5])
    sk = np.array([ 0.408, 0.412, 0.418, 0.422, 0.425, 0.372, 0.195, 0.000,-0.185,-0.320,-0.422,-0.488,-0.516,-0.520])
    zk = np.array([ 0.106, 0.205, 0.325, 0.440, 0.555, 0.665, 0.728, 0.738, 0.684, 0.562, 0.460, 0.365, 0.232, 0.106])
    # Target outer blister peak width at arch shoulder (peaks at exactly x = 0.968 m!)
    xk = np.array([ 0.942, 0.954, 0.964, 0.967, 0.968, 0.968, 0.968, 0.968, 0.966, 0.960, 0.952, 0.942, 0.928, 0.914])

    s_out_arr = pchip(ak, sk, ang_deg)
    z_out_arr = pchip(ak, zk, ang_deg)
    x_peak_arr = pchip(ak, xk, ang_deg)

    # Cross-section stations:
    #   0..2  : inner vent return cuff (active where vent_open > 0, collapses cleanly to SISI seam elsewhere)
    #   3..13 : outer sculpted Class-A widebody blister skin (u = 0.0 -> 1.0)
    #   14..16: rolled 6 mm arch lip fillet
    #   17..19: 28 mm inner wheel-arch return flange (at r = 0.342 m, clear of 0.318 m tire!)
    u_skin = np.linspace(0.0, 1.0, 11)
    n_prof = 3 + len(u_skin) + 3 + 3  # 20 profile stations
    grid = np.zeros((n_ang, n_prof, 3), float)

    gasket_pts = []

    for i, a_d in enumerate(ang_deg):
        a = math.radians(a_d)
        s_in = s0 + math.cos(a) * r_in
        z_in = max(0.106, z0 + math.sin(a) * r_in)

        s_o = float(s_out_arr[i])
        z_o = float(z_out_arr[i])
        x_pk = float(x_peak_arr[i])
        x_body_o = _sisi_x(s_o, z_o)

        # Smooth 28-degree Class-A transition into the real hollow rear-facing air extractor vent!
        vent_top = float(mulus((48.0 - a_d) / 26.0))
        vent_bot = float(mulus((a_d - (-38.0)) / 10.0))
        vent_open = vent_top * (0.68 + 0.32 * vent_bot)

        # Edge position at u = 0: flush on SISI where closed, flared out to sculpted vent trailing lip where open!
        x_edge_closed = x_body_o - 0.004
        x_edge_open = x_pk - 0.022
        x_u0 = x_edge_closed * (1.0 - vent_open) + x_edge_open * vent_open

        if a_d >= 45.0:
            gasket_pts.append((x_body_o + 0.0015, s_o, z_o))

        # Radial outward unit vector in (s, z) from wheel center
        rs = math.cos(a)
        rz = math.sin(a)

        # 0..2: Inner vent return cuff (rolls 18 mm inward & forward inside vent opening for real FRP thickness)
        cuff_d = 0.018 * vent_open
        cuff_s = 0.014 * vent_open
        grid[i, 0] = (x_u0 - cuff_d, s_o - cuff_s, z_o)
        grid[i, 1] = (x_u0 - cuff_d * 0.55, s_o - cuff_s * 0.45, z_o)
        grid[i, 2] = (x_u0 - cuff_d * 0.15, s_o - cuff_s * 0.08, z_o)

        # 3..13: Sculpted widebody blister skin
        for k, u in enumerate(u_skin):
            s_u = s_o * (1.0 - u) + s_in * u
            z_u = z_o * (1.0 - u) + z_in * u
            xb = _sisi_x(s_u, z_u)

            # Taut Class-A blister profile rising smoothly from body seam / vent edge into wide athletic shoulder
            rise = float(mulus(u * 1.10)) ** 0.74
            shoulder_crown = 0.0050 * math.sin(u * math.pi) * (1.0 - 0.45 * vent_open)
            x_base = x_u0 * (1.0 - rise) + x_pk * rise + shoulder_crown
            x_val = max(x_base, xb + 0.003 * u)
            x_val = min(x_val, x_pk)
            grid[i, 3 + k] = (x_val, s_u, z_u)

        x_arch_outer = grid[i, 13, 0]

        # 14..16: Rolled 6 mm arch lip fillet into wheel well
        r_fil = 0.0060
        for k, ang_f in enumerate((math.pi * 0.22, math.pi * 0.50, math.pi * 0.80)):
            dx_f = r_fil * (1.0 - math.cos(ang_f))
            dr_f = r_fil * math.sin(ang_f)
            grid[i, 14 + k] = (
                x_arch_outer - dx_f,
                s_in - rs * (r_fil - dr_f) * 0.25,
                max(0.106, z_in - rz * (r_fil - dr_f) * 0.25),
            )

        # 17..19: 28 mm inner arch return flange (returns inward in X at r = r_in = 0.342 m)
        for k, frac in enumerate((0.40, 0.72, 1.00)):
            x_ret = x_arch_outer - r_fil - 0.024 * frac
            grid[i, 17 + k] = (x_ret, s_in, z_in)

    _loft_grid_obj(
        "Overfender_Depan",
        grid,
        "Cat",
        closed_j=False,
        cap_ends=(True, True),
        mirror=True,
        sharp_angle=44.0,
        expected_out_dir=Vector((1.0, 0.0, 0.25)),
    )

    # Rubber body-to-overfender sealing gasket along upper perimeter
    _gasket_strip("Overfender_Depan_Gasket", gasket_pts, mat="Karet", radius_x=0.0038, radius_z=0.0026, mirror=True)

    # 8 countersunk 3D hex/socket fender rivets spaced cleanly along upper arch crest
    bm_baut = bmesh.new()
    rivet_angles = np.linspace(194.0, 48.0, 8)
    for ra in rivet_angles:
        idx = int(np.argmin(np.abs(ang_deg - ra)))
        j_riv = 5  # u ≈ 0.20, seated neatly on the upper mounting shoulder just inside the gasket
        p_w = grid[idx, j_riv]
        n_b = _grid_normal_blender(grid, idx, j_riv)
        p_b = B(*p_w) - n_b * 0.0006
        baut(bm_baut, p_b, n_b, r=0.0052, h=0.0036, jenis="L", ring=True)
    bmesh.ops.recalc_face_normals(bm_baut, faces=bm_baut.faces)
    new_obj("Overfender_Depan_Baut", bm_baut, "Baut_Hitam", mirror=True, sharp_angle=40.0)

    # ---- REAL HOLLOW REAR-FACING AIR EXTRACTOR VENT CAVITY + CARBON LOUVER VANES ----
    # Strictly tucked INSIDE the rear widebody fender leg (s = 0.348..0.415, z = 0.112..0.515)
    z_cav = np.linspace(0.112, 0.515, 22)
    cav_grid = np.zeros((len(z_cav), 5, 3), float)
    for i, zv in enumerate(z_cav):
        a_est = math.degrees(math.asin(clamp((zv - z0) / r_in, -0.95, 0.95)))
        idx_e = int(np.argmin(np.abs(ang_deg - a_est)))
        # Keep outer wall strictly inside the fender inner return cuff so it NEVER pokes through!
        x_lip = grid[idx_e, 0, 0] - 0.002
        s_lip = grid[idx_e, 0, 1] - 0.003
        # Stay safely behind the front wheel arch rim s_in(zv)
        s_arch_zv = s0 + math.sqrt(max(0.0, r_in * r_in - (zv - z0) ** 2))
        s_back = max(0.348, s_arch_zv + 0.006)
        s_rear_body = min(0.418, s_lip + 0.010)
        xb_rear = _sisi_x(s_rear_body, zv) - 0.003
        xb_front = _sisi_x(s_back, zv) - 0.003
        top_taper = float(mulus((0.520 - zv) / 0.085))
        x_outer = xb_rear + max(0.012, (x_lip - xb_rear) * max(top_taper, 0.10))
        cav_grid[i, 0] = (xb_rear, s_rear_body, zv)
        cav_grid[i, 1] = (xb_rear + 0.005, 0.5 * (s_rear_body + s_back), zv)
        cav_grid[i, 2] = (xb_front + 0.006, s_back, zv)
        cav_grid[i, 3] = (x_outer - 0.005, s_back + 0.012, zv)
        cav_grid[i, 4] = (x_outer, s_lip, zv)

    _loft_grid_obj(
        "Overfender_Depan_Vent_Cavity",
        cav_grid,
        "Gelap",
        closed_j=False,
        cap_ends=(True, True),
        mirror=True,
        sharp_angle=55.0,
        expected_out_dir=Vector((0.2, -1.0, 0.0)),
    )

    # 4 Angled Carbon Aero Louver Vanes cleanly housed inside the hollow extractor opening
    bm_louv = bmesh.new()
    vane_zs = (0.190, 0.275, 0.360, 0.445)
    for zv in vane_zs:
        a_est = math.degrees(math.asin(clamp((zv - z0) / r_in, -0.95, 0.95)))
        idx_e = int(np.argmin(np.abs(ang_deg - a_est)))
        s_arch_zv = s0 + math.sqrt(max(0.0, r_in * r_in - (zv - z0) ** 2))
        s_front_v = max(0.354, s_arch_zv + 0.012)
        s_rear_v = grid[idx_e, 1, 1] - 0.002
        if s_rear_v - s_front_v < 0.025:
            s_rear_v = s_front_v + 0.036
        xb = _sisi_x(0.5 * (s_front_v + s_rear_v), zv) - 0.002
        x_out_v = grid[idx_e, 0, 0] - 0.002
        chord = s_rear_v - s_front_v
        pitch = math.radians(-20.0)
        cp, sp = math.cos(pitch), math.sin(pitch)
        vane_prof = [
            (0.0, 0.0026),
            (chord * 0.35, 0.0032),
            (chord, 0.0014),
            (chord, -0.0014),
            (chord * 0.35, -0.0024),
            (0.0, -0.0020),
        ]
        rings = []
        for xv in (xb, 0.5 * (xb + x_out_v), x_out_v):
            ring = []
            for ds_l, dz_l in vane_prof:
                s_p = s_front_v + ds_l * cp - dz_l * sp
                z_p = zv + 0.010 + ds_l * sp + dz_l * cp
                ring.append(bm_louv.verts.new(B(xv, s_p, z_p)))
            rings.append(ring)
        nv = len(vane_prof)
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(nv):
                kn = (k + 1) % nv
                bm_louv.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
        bm_louv.faces.new(list(reversed(rings[0])))
        bm_louv.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_louv, faces=bm_louv.faces)
    new_obj("Overfender_Depan_Vent_Louvers", bm_louv, "Carbon", mirror=True, sharp_angle=42.0, box_uv_scale=11.5)


# ================================================================ 2. REAR WIDEBODY OVERFENDERS
def build_rear_overfender():
    """ADRO / Rocket Bunny riveted rear widebody overfender (x_max=0.976m), clear of door seam & taillamp."""
    s0, z0, r_in = S_REAR_AXLE, Z_AS, 0.3440
    n_ang = 76

    # Angular sweep around rear wheel arch: front bottom (217.0 deg) -> top (90 deg) -> rear bottom (-33.5 deg)
    ang_deg = np.linspace(217.0, -33.5, n_ang)

    # Outer mounting boundary on SISI (strictly s >= 1.80 behind DOOR_REAR_SZ, z <= 0.840, clearing taillamp!)
    # Lower front meets Side_Skirt_Body rear cleanly at s = 2.215 (z = 0.108..0.215), then sweeps cleanly
    # ABOVE the side skirt (z >= 0.225) in a pure monotonically convex teardrop arc — ZERO skirt clash, ZERO crease!
    ak = np.array([-33.5, -12.0,   8.0,  26.0,  44.0,  62.0,  80.0,  96.0, 114.0, 132.0, 152.0, 172.0, 190.0, 204.0, 217.0])
    sk = np.array([ 3.128, 3.140, 3.130, 3.085, 3.005, 2.865, 2.675, 2.435, 2.175, 1.965, 1.825, 1.805, 1.950, 2.165, 2.215])
    zk = np.array([ 0.122, 0.295, 0.455, 0.610, 0.720, 0.798, 0.836, 0.840, 0.802, 0.720, 0.585, 0.425, 0.285, 0.215, 0.108])
    # Smoothly graded arch rim width peaking at x = 0.974 m over the rear wheel arch crown (s=2.575)
    xk = np.array([ 0.914, 0.944, 0.966, 0.972, 0.974, 0.974, 0.974, 0.974, 0.973, 0.971, 0.967, 0.961, 0.954, 0.946, 0.942])

    s_out_arr = pchip(ak, sk, ang_deg)
    z_out_arr = pchip(ak, zk, ang_deg)
    x_peak_arr = pchip(ak, xk, ang_deg)

    u_skin = np.linspace(0.0, 1.0, 14)
    n_prof = len(u_skin) + 3 + 3  # 20 profile stations
    grid = np.zeros((n_ang, n_prof, 3), float)
    gasket_pts = []

    for i, a_d in enumerate(ang_deg):
        a = math.radians(a_d)
        s_in = s0 + math.cos(a) * r_in
        z_in = max(0.108, z0 + math.sin(a) * r_in)

        s_o = float(s_out_arr[i])
        z_o = float(z_out_arr[i])
        x_pk = float(x_peak_arr[i])
        x_body_o = _sisi_x(s_o, z_o)

        # Above the side skirt top (z >= 0.23), gasket and edge sit razor-flush on SISI;
        # at the lower front junction (a_d > 198, z < 0.23), outer edge blends flush with Side_Skirt_Body (x ≈ 0.922)!
        skirt_join = float(mulus((a_d - 196.0) / 18.0))
        x_u0 = (x_body_o - 0.002) * (1.0 - skirt_join) + 0.922 * skirt_join
        if a_d <= 198.0:
            gasket_pts.append((x_body_o + 0.0015, s_o, z_o))

        rs = math.cos(a)
        rz = math.sin(a)

        for k, u in enumerate(u_skin):
            s_u = s_o * (1.0 - u) + s_in * u
            z_u = z_o * (1.0 - u) + z_in * u
            xb = _sisi_x(s_u, z_u)

            # Single pure smooth broad convex arch (sin(u*pi/2)^1.42) — ZERO inflection kink, ZERO bulbous pinch,
            # silky taut Class-A ADRO reflection flowing continuously from the door line onto the rear haunch!
            w_flare = math.sin(u * math.pi * 0.5) ** 1.42
            x_val = x_u0 + (x_pk - x_u0) * w_flare
            x_val = max(x_val, xb + 0.003 * u)
            x_val = min(x_val, x_pk)
            grid[i, k] = (x_val, s_u, z_u)

        x_arch_outer = grid[i, len(u_skin) - 1, 0]

        # Rolled 6.5 mm arch lip radius
        r_fil = 0.0065
        base_f = len(u_skin)
        for k, ang_f in enumerate((math.pi * 0.22, math.pi * 0.50, math.pi * 0.80)):
            dx_f = r_fil * (1.0 - math.cos(ang_f))
            dr_f = r_fil * math.sin(ang_f)
            grid[i, base_f + k] = (
                x_arch_outer - dx_f,
                s_in - rs * (r_fil - dr_f) * 0.25,
                max(0.108, z_in - rz * (r_fil - dr_f) * 0.25),
            )

        # 30 mm inner rolled arch return flange along r = 0.344 m (clear of 0.318 m tire!)
        base_r = base_f + 3
        for k, frac in enumerate((0.38, 0.70, 1.00)):
            x_ret = x_arch_outer - r_fil - 0.0255 * frac
            grid[i, base_r + k] = (x_ret, s_in, z_in)

    _loft_grid_obj(
        "Overfender_Belakang",
        grid,
        "Cat",
        closed_j=False,
        cap_ends=(True, True),
        mirror=True,
        sharp_angle=44.0,
        expected_out_dir=Vector((1.0, 0.0, 0.25)),
    )

    # Rubber body-to-overfender sealing gasket along entire upper mounting perimeter
    _gasket_strip("Overfender_Belakang_Gasket", gasket_pts, mat="Karet", radius_x=0.0038, radius_z=0.0026, mirror=True)

    # 10 countersunk 3D hex/socket fender rivets spaced evenly along rear overfender crest
    bm_baut = bmesh.new()
    rivet_angles = np.linspace(185.0, -8.0, 10)
    for ra in rivet_angles:
        idx = int(np.argmin(np.abs(ang_deg - ra)))
        j_riv = 2  # u ≈ 0.15 along the sleek mounting crest
        p_w = grid[idx, j_riv]
        n_b = _grid_normal_blender(grid, idx, j_riv)
        p_b = B(*p_w) - n_b * 0.0006
        baut(bm_baut, p_b, n_b, r=0.0052, h=0.0036, jenis="L", ring=True)
    bmesh.ops.recalc_face_normals(bm_baut, faces=bm_baut.faces)
    new_obj("Overfender_Belakang_Baut", bm_baut, "Baut_Hitam", mirror=True, sharp_angle=40.0)


# ================================================================ 3. SCULPTED SIDE SKIRTS & CARBON EXTENSION BLADES
def build_side_skirts():
    """Body-colored aggressive rocker skirts + flat Carbon aero extension blades + vertical Carbon side shark fins."""
    # ---- 3A. Body-colored sculpted rocker skirt (s = 0.335 .. 2.222, z = 0.105 .. 0.225) ----
    s_sk = np.linspace(0.335, 2.222, 38)
    sk_pts = np.array([0.335, 0.65, 1.15, 1.65, 2.00, 2.222])
    x_outer_top = pchip(sk_pts, [0.892, 0.880, 0.876, 0.886, 0.904, 0.918], s_sk)
    x_outer_bot = pchip(sk_pts, [0.916, 0.898, 0.894, 0.906, 0.922, 0.934], s_sk)

    # Closed boxed rocker cross-section (10 points CCW looking from +s)
    grid_sk = np.zeros((len(s_sk), 10, 3), float)
    for i, sv in enumerate(s_sk):
        xb_top = _sisi_x(sv, 0.225) - 0.010
        xb_mid = _sisi_x(sv, 0.165) - 0.010
        x_in_bot = 0.720
        xt = float(x_outer_top[i])
        xb = float(x_outer_bot[i])
        grid_sk[i] = [
            (xb_top,         sv, 0.225),
            (xt - 0.014,     sv, 0.222),
            (xt,             sv, 0.205),
            (xt + 0.008,     sv, 0.172),  # Crisp sculpted horizontal character crease
            (xb,             sv, 0.125),
            (xb - 0.005,     sv, 0.108),
            (xb - 0.018,     sv, 0.105),
            (x_in_bot,       sv, 0.105),
            (x_in_bot,       sv, 0.145),
            (xb_mid,         sv, 0.185),
        ]

    _loft_grid_obj(
        "Side_Skirt_Body",
        grid_sk,
        "Cat",
        closed_j=True,
        cap_ends=(True, True),
        mirror=True,
        sharp_angle=42.0,
    )

    # ---- 3B. Under-mounted flat Carbon aero extension blade (z = 0.088 .. 0.106, x -> 0.962) ----
    s_bl = np.linspace(0.310, 2.240, 40)
    bl_k = np.array([0.310, 0.42, 0.85, 1.35, 1.85, 2.15, 2.240])
    x_bl_out = pchip(bl_k, [0.928, 0.940, 0.948, 0.955, 0.960, 0.962, 0.958], s_bl)

    grid_bl = np.zeros((len(s_bl), 8, 3), float)
    for i, sv in enumerate(s_bl):
        xo = float(x_bl_out[i])
        xi = 0.720
        grid_bl[i] = [
            (xi,         sv, 0.106),
            (xo - 0.008, sv, 0.106),
            (xo,         sv, 0.101),  # Chamfered aero upper outer lip
            (xo + 0.002, sv, 0.095),
            (xo - 0.003, sv, 0.089),
            (xo - 0.012, sv, 0.088),
            (xi,         sv, 0.088),
            (xi,         sv, 0.097),
        ]

    _loft_grid_obj(
        "Side_Skirt_Carbon",
        grid_bl,
        "Carbon",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=11.0,
        mirror=True,
        sharp_angle=44.0,
    )

    # ---- 3C. Upturned Vertical Carbon Side Winglet / Shark Fin (s = 2.00..2.235, z = 0.088..0.272) ----
    # Sculpted chamfered plate leaning slightly outward (~3.5 deg) right ahead of rear wheel!
    fin_2d = bulat(
        [
            (2.005, 0.089),
            (2.075, 0.112),
            (2.140, 0.165),
            (2.195, 0.258),
            (2.228, 0.272),
            (2.236, 0.248),
            (2.234, 0.092),
        ],
        [0.014, 0.028, 0.025, 0.018, 0.010, 0.008, 0.008],
        n=5,
    )
    bm_fin = bmesh.new()

    def xf_fin(s_v, z_v, n_v):
        # Lean slightly outward as z increases for razor-sharp GT aero look
        x_c = 0.958 + 0.008 * clamp((z_v - 0.090) / 0.180, 0.0, 1.0)
        return B(x_c + n_v, s_v, z_v)

    cor(bm_fin, xf_fin, fin_2d, t0=-0.0055, t1=0.0055, r0=0.0018, r1=0.0018, n=3)
    _apply_planar_uv(bm_fin, scale=11.5, axes=(1, 2))
    new_obj("Side_Skirt_Winglet", bm_fin, "Carbon", mirror=True, sharp_angle=42.0)

    # 2 Ti socket mounting bolts on outer face of the side shark fin
    bm_fb = bmesh.new()
    for sb, zb in ((2.185, 0.132), (2.212, 0.175)):
        xc = 0.958 + 0.008 * clamp((zb - 0.090) / 0.180, 0.0, 1.0) + 0.0055
        baut(bm_fb, B(xc, sb, zb), Vector((1.0, 0.0, -0.05)).normalized(), r=0.0040, h=0.0026, jenis="L", ring=False)
    bmesh.ops.recalc_face_normals(bm_fb, faces=bm_fb.faces)
    new_obj("Side_Skirt_Winglet_Baut", bm_fb, "Baut_Titanium", mirror=True, sharp_angle=40.0)


# ================================================================ 4. FRONT CARBON SPLITTER, CANARDS & STRUTS
def build_front_splitter():
    """Full-width Carbon front splitter (s=-0.908), upturned endplate winglets, bumper canards & CNC tie-rods."""
    # ---- 4A. Full-Width Sculpted Carbon Front Splitter Blade (z = 0.084 .. 0.102) ----
    # Planform right half (x >= 0) -> mirrored symmetrically into a single full-width polygon!
    xs_r = np.array([0.00, 0.18, 0.36, 0.54, 0.70, 0.82, 0.900, 0.922, 0.920])
    ss_r = np.array([-0.908, -0.904, -0.892, -0.862, -0.805, -0.735, -0.635, -0.500, -0.340])

    # Smooth dense right front edge
    t_eval = np.linspace(0.0, 1.0, 26)
    tk = np.linspace(0.0, 1.0, len(xs_r))
    xr_s = pchip(tk, xs_r, t_eval)
    sr_s = pchip(tk, ss_r, t_eval)

    front_right = [(float(x), float(s)) for x, s in zip(xr_s, sr_s)]
    # Left front edge (reverse x -> -x, exclude x=0 duplicate)
    front_left = [(-x, s) for x, s in reversed(front_right[1:])]
    # Rear flat undertray boundary at s = -0.340 (ahead of front tires)
    rear_edge = [(-0.920, -0.340), (0.920, -0.340)]
    poly_2d = front_left + front_right + [(0.860, -0.340), (0.000, -0.340), (-0.860, -0.340)]
    # Clean deduplication
    poly_clean = []
    for p in poly_2d:
        if not poly_clean or math.hypot(p[0] - poly_clean[-1][0], p[1] - poly_clean[-1][1]) > 0.004:
            poly_clean.append(p)
    if math.hypot(poly_clean[0][0] - poly_clean[-1][0], poly_clean[0][1] - poly_clean[-1][1]) < 0.004:
        poly_clean.pop()

    bm_sp = bmesh.new()
    # Map (x, s, z_h) -> Blender space; bullnose beveled aero blade z = 0.084 .. 0.102
    cor(
        bm_sp,
        lambda x_v, s_v, z_v: B(x_v, s_v, z_v),
        poly_clean,
        t0=0.084,
        t1=0.102,
        r0=0.0045,
        r1=0.0055,
        n=4,
        kisi=0.065,
    )
    _apply_planar_uv(bm_sp, scale=11.0, axes=(0, 1))
    new_obj("Splitter_Depan_Blade", bm_sp, "Carbon", mirror=False, sharp_angle=44.0)

    # Chin riser bridge connecting splitter top (z=0.101) cleanly up into DEPAN_M bumper bottom (z=0.124)
    n_br = 34
    x_br = np.linspace(-0.85, 0.85, n_br)
    grid_br = np.zeros((n_br, 6, 3), float)
    for i, xv in enumerate(x_br):
        s_front = _depan_s(abs(xv), 0.110) - 0.008
        s_rear = min(-0.345, s_front + 0.140)
        grid_br[i] = [
            (xv, s_front, 0.101),
            (xv, s_front + 0.005, 0.122),
            (xv, s_rear, 0.122),
            (xv, s_rear, 0.100),
            (xv, 0.5 * (s_front + s_rear), 0.100),
            (xv, s_front + 0.006, 0.100),
        ]
    _loft_grid_obj(
        "Splitter_Depan_Riser",
        grid_br,
        "Plastik_Halus",
        closed_j=True,
        cap_ends=(True, True),
        mirror=False,
        sharp_angle=42.0,
    )

    # ---- 4B. Sculpted Upturned Carbon Front Splitter Endplate Winglets (cermin=True) ----
    # x = 0.915..0.942, s = -0.68..-0.34, z = 0.084..0.212
    ep_2d = bulat(
        [
            (-0.680, 0.088),
            (-0.610, 0.108),
            (-0.525, 0.165),
            (-0.440, 0.212),
            (-0.342, 0.204),
            (-0.340, 0.086),
        ],
        [0.012, 0.024, 0.022, 0.016, 0.010, 0.008],
        n=5,
    )
    bm_ep = bmesh.new()

    def xf_ep(s_v, z_v, n_v):
        # Follow splitter outer contour cleanly outside the front overfender lower tip and flare gently outward
        t_s = clamp((s_v - (-0.680)) / 0.340, 0.0, 1.0)
        x_base = 0.910 + 0.020 * math.sin(t_s * math.pi * 0.65)
        x_flare = 0.020 * clamp((z_v - 0.088) / 0.124, 0.0, 1.0)
        return B(x_base + x_flare + n_v, s_v, z_v)

    cor(bm_ep, xf_ep, ep_2d, t0=-0.005, t1=0.005, r0=0.0018, r1=0.0018, n=3)
    _apply_planar_uv(bm_ep, scale=11.5, axes=(1, 2))
    new_obj("Splitter_Depan_Endplates", bm_ep, "Carbon", mirror=True, sharp_angle=42.0)

    # ---- 4C. Upper Front Bumper Carbon Dive Planes / Canards (cermin=True) ----
    # x = 0.81..0.932, s = -0.62..-0.375, z = 0.275..0.372
    n_can = 24
    t_c = np.linspace(0.0, 1.0, n_can)
    # 10-point closed airfoil-like blade cross-section + upturned outer vortex fence!
    grid_can = np.zeros((n_can, 10, 3), float)
    for i, tc in enumerate(t_c):
        # Longitudinal sweep along bumper cheek from front (-0.62) back (-0.375), pitching upward!
        s_c = -0.620 + 0.245 * tc
        z_c = 0.278 + 0.072 * (tc ** 1.15)
        # Body inner root embedded 10 mm inside SISI / bumper corner
        x_in = _sisi_x(s_c, z_c) - 0.010
        # Outer reach peaks aggressively in the rear 2/3 of the dive plane (up to x = 0.930!)
        w_prof = math.sin(clamp(tc * 1.05, 0.0, 1.0) * math.pi * 0.78)
        x_out = max(x_in + 0.028, 0.855 + 0.075 * w_prof)
        # Upturned outer winglet tip height
        tip_h = 0.024 * (0.35 + 0.65 * tc)
        th = 0.0038  # half thickness (7.6 mm thick sculpted carbon blade)
        x_m = 0.5 * (x_in + x_out)
        grid_can[i] = [
            (x_in,          s_c, z_c + th),
            (x_m,           s_c, z_c + th * 1.15),
            (x_out - 0.008, s_c, z_c + th * 0.95),
            (x_out - 0.005, s_c, z_c + tip_h),        # Inner face of upturned tip fence
            (x_out + 0.002, s_c, z_c + tip_h),        # Top crest of tip fence
            (x_out + 0.004, s_c, z_c + 0.002),        # Outer face of tip fence
            (x_out - 0.004, s_c, z_c - th),
            (x_m,           s_c, z_c - th * 1.05),
            (x_in,          s_c, z_c - th),
            (x_in,          s_c, z_c),
        ]

    _loft_grid_obj(
        "Splitter_Depan_Canards",
        grid_can,
        "Carbon",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=11.5,
        mirror=True,
        sharp_angle=44.0,
    )

    # Small CNC mounting bolts along canard inner mounting flange
    bm_cb = bmesh.new()
    for tc in (0.22, 0.52, 0.82):
        s_c = -0.620 + 0.245 * tc
        z_c = 0.278 + 0.072 * (tc ** 1.15) + 0.004
        x_b = _sisi_x(s_c, z_c) + 0.012
        baut(bm_cb, B(x_b, s_c, z_c), Vector((0.35, 0.15, 0.92)).normalized(), r=0.0036, h=0.0024, jenis="L", ring=False)
    bmesh.ops.recalc_face_normals(bm_cb, faces=bm_cb.faces)
    new_obj("Splitter_Depan_Canard_Baut", bm_cb, "Baut_Hitam", mirror=True, sharp_angle=40.0)

    # ---- 4D. Twin Angled Splitter Tie-Rods / Support Struts (x = ±0.300, cermin=True) ----
    p_bot_w = Vector((0.300, -0.885, 0.102))
    p_top_w = Vector((0.300, -0.820, 0.230))
    p_bot = B(*p_bot_w)
    p_top = B(*p_top_w)
    axis = (p_top - p_bot).normalized()
    L_rod = (p_top - p_bot).length

    # Aluminum turnbuckle barrel + jam nuts
    bm_alu = bmesh.new()
    add_cyl(bm_alu, p_bot + axis * (L_rod * 0.22), p_bot + axis * (L_rod * 0.78), 0.0062, seg=6)
    add_cyl(bm_alu, p_bot + axis * (L_rod * 0.19), p_bot + axis * (L_rod * 0.22), 0.0074, seg=6)
    add_cyl(bm_alu, p_bot + axis * (L_rod * 0.78), p_bot + axis * (L_rod * 0.81), 0.0074, seg=6)
    bmesh.ops.recalc_face_normals(bm_alu, faces=bm_alu.faces)
    new_obj("Splitter_Depan_Struts_Alu", bm_alu, "Alumunium", mirror=True, sharp_angle=35.0)

    # Threaded Titanium rod ends + cross clevis pins
    bm_ti = bmesh.new()
    add_cyl(bm_ti, p_bot + axis * 0.010, p_bot + axis * (L_rod * 0.22), 0.0038, seg=14)
    add_cyl(bm_ti, p_bot + axis * (L_rod * 0.78), p_top - axis * 0.010, 0.0038, seg=14)
    # Eyelets & cross pins at both ends
    for p_eye in (p_bot + axis * 0.011, p_top - axis * 0.011):
        add_cyl(bm_ti, p_eye - Vector((0.0095, 0, 0)), p_eye + Vector((0.0095, 0, 0)), 0.0034, seg=14)
    bmesh.ops.recalc_face_normals(bm_ti, faces=bm_ti.faces)
    new_obj("Splitter_Depan_Struts_Ti", bm_ti, "Baut_Titanium", mirror=True, sharp_angle=40.0)

    # Anodized CNC clevis brackets at bottom splitter lip and upper grille bar
    bm_clev = bmesh.new()
    # Bottom clevis base + twin ears
    common.add_box(bm_clev, p_bot + Vector((0.0, 0.0, 0.0025)), (0.022, 0.026, 0.005), bev=0.001)
    for dx in (-0.0065, 0.0065):
        common.add_box(bm_clev, p_bot + Vector((dx, -0.002, 0.011)), (0.004, 0.014, 0.015), bev=0.0008)
    # Upper clevis anchored cleanly into bumper grille bar
    common.add_box(bm_clev, p_top + Vector((0.0, -0.006, 0.002)), (0.020, 0.018, 0.020), bev=0.0012)
    bmesh.ops.recalc_face_normals(bm_clev, faces=bm_clev.faces)
    new_obj("Splitter_Depan_Struts_Clevis", bm_clev, "Alumunium_Anodized", mirror=True, sharp_angle=40.0)


# ================================================================ 5. INTEGRATED CARBON DUCKTAIL TRUNK LIP SPOILER
def _ducktail_params(x):
    """Return exact (s_le, s_te, z_le, z_te) of the integrated ducktail at lateral coordinate x (span ±0.66m)."""
    ax = abs(float(x))
    u = clamp(ax / 0.660, 0.0, 1.0)
    # Leading edge sits cleanly on BAGASI_M; trailing edge follows BELAKANG_M planform with zero overhang clip!
    s_le = 3.060 - 0.075 * (u ** 2.05)
    s_bel = float(BELAKANG_M.f([[ax, 0.920]])[0])
    # Kicks crisply +40 mm past BELAKANG_M at center (s=3.354), tapering cleanly onto trunk edge at outer tips!
    s_te = s_bel + 0.040 * (1.0 - 0.78 * (u ** 1.85))
    z_le = max(0.912, _bagasi_z(ax, s_le))
    # Sweeps gracefully upward to z = 1.022 at center, feathering cleanly above taillight top (z=0.875)
    kick = 0.083 * (1.0 - 0.72 * (u ** 2.05))
    v_dip = 0.0030 * math.exp(-((ax / 0.14) ** 2))
    z_te = max(z_le + 0.008, z_le + kick - v_dip)
    return s_le, s_te, z_le, z_te


def _ducktail_upper_z(x, s):
    """Evaluate ducktail upper aero ramp height z(x, s) for swan-neck mount clearance checks."""
    s_le, s_te, z_le, z_te = _ducktail_params(x)
    if s <= s_le:
        return _bagasi_z(abs(x), s)
    t = clamp((s - s_le) / max(s_te - s_le, 1e-4), 0.0, 1.0)
    z_ramp = z_le + (z_te - z_le) * (t ** 2.15)
    return max(z_ramp, _bagasi_z(abs(x), s) + 0.003 * math.sin(t * math.pi))


def build_ducktail():
    """Sculpted Carbon Ducktail Trunk Lip Spoiler spanning x = -0.66..+0.66, strictly z >= 0.910 above taillights."""
    n_x = 53
    xs = np.linspace(-0.660, 0.660, n_x)

    # 18-point closed aero cross-section loop along each lateral station x
    n_ring = 18
    grid = np.zeros((n_x, n_ring, 3), float)

    for i, xv in enumerate(xs):
        ax = abs(float(xv))
        u_edge = clamp(ax / 0.660, 0.0, 1.0)
        # Sleek outer wingtip feathering smoothly onto BAGASI_M well above taillight tops
        tip_fade = 1.0 - 0.68 * float(mulus((u_edge - 0.65) / 0.35))

        s_le, s_te, z_le, z_te = _ducktail_params(xv)
        z_te = z_le + (z_te - z_le) * tip_fade
        chord = max(s_te - s_le, 0.08)

        # Upper concave-upward aero sweep (9 points from leading edge to crisp Gurney crest)
        pts = []
        for k in range(9):
            t = k / 8.0
            sv = s_le + chord * t
            z_trunk = max(0.911, _bagasi_z(ax, sv))
            z_up = z_le + (z_te - z_le) * (t ** 2.15)
            z_up = max(z_up, z_trunk + 0.0028 * (0.4 + 0.6 * t))
            pts.append((xv, sv, z_up))

        # Crisp 3 mm rounded Gurney trailing edge + clean rear face terminating strictly above z >= 0.911!
        z_base_rear = max(0.911, _bagasi_z(ax, min(s_te, 3.32)))
        z_lip_bot = max(z_base_rear + 0.002, z_te - max(0.007, (z_te - z_base_rear) * 0.28))
        pts.append((xv, s_te + 0.0020, max(z_lip_bot + 0.002, z_te - 0.0025)))
        pts.append((xv, s_te + 0.0008, z_lip_bot))
        # Seal rear underside cleanly forward onto trunk decklid edge (zero cantilevered mirror shelf over taillights!)
        s_bel_rear = float(BELAKANG_M.f([[ax, max(0.912, z_base_rear)]])[0])
        s_seal = clamp(s_bel_rear - 0.006, s_le + chord * 0.55, s_te - 0.004)
        pts.append((xv, s_seal, max(0.911, z_base_rear)))

        # Underside running forward flush on BAGASI_M (clamped strictly z >= 0.910 across full span!)
        for k in range(6):
            t = 0.68 * (1.0 - k / 5.0)
            sv = s_le + chord * t
            z_bot = max(0.910, _bagasi_z(ax, sv) - 0.0015)
            pts.append((xv, sv, z_bot))

        grid[i] = pts

    _loft_grid_obj(
        "Ducktail",
        grid,
        "Carbon",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=11.0,
        mirror=False,
        sharp_angle=44.0,
    )


# ================================================================ 6. TALL SWAN-NECK CARBON GT WING
def _wing_station_params(x):
    """Return exact (s_le, chord, z_ref, aoa_rad) of the 3D swept GT wing airfoil at lateral coord x."""
    ax = abs(float(x))
    half_span = WING_SPEC["blade_span_half"]  # 0.835
    u = clamp(ax / half_span, 0.0, 1.0)
    # Subtle rearward tip sweep + slight chord taper toward endplates
    s_le = WING_SPEC["blade_s_le"] + 0.015 * (u ** 1.65)
    chord = WING_SPEC["blade_chord"] * (1.0 - 0.035 * (u ** 1.8))
    # Iconic central V-dip & upward 3D dihedral sweep (sits flush with coupe roofline z=1.21..1.255!)
    z_ref = 1.226 + 0.016 * (u ** 1.35)
    aoa = math.radians(6.4 + 0.8 * u)
    return s_le, chord, z_ref, aoa


def _inverted_clark_y(xi):
    """Normalized inverted Clark-Y downforce airfoil upper & lower ordinates (z_up, z_lo) in chord units."""
    xi = clamp(float(xi), 0.0, 1.0)
    # Thickness distribution: ~10.6% chord (~28 mm on 265 mm chord), crisp 2.6 mm trailing edge
    t_rel = 0.106
    yt = 5.0 * t_rel * (
        0.2969 * math.sqrt(xi)
        - 0.1260 * xi
        - 0.3516 * (xi ** 2)
        + 0.2843 * (xi ** 3)
        - 0.1015 * (xi ** 4)
    ) + 0.0038 * xi
    # Inverted negative camber (deep suction lower belly, nearly flat upper deck)
    yc = -0.036 * (4.0 * xi * (1.0 - xi)) * (1.0 - 0.22 * xi)
    return yc + yt, yc - yt


def _wing_surface_pt(x, xi, upper=True):
    """Evaluate exact 3D working-space point (x, s, z) on upper or lower GT wing airfoil surface."""
    s_le, chord, z_ref, aoa = _wing_station_params(x)
    z_u, z_l = _inverted_clark_y(xi)
    z_p = (z_u if upper else z_l) * chord
    # Pivot about 35% chord
    ds_local = (xi - 0.35) * chord
    ca, sa = math.cos(aoa), math.sin(aoa)
    s_w = s_le + 0.35 * chord + ds_local * ca - z_p * sa
    z_w = z_ref + ds_local * sa + z_p * ca
    return float(x), float(s_w), float(z_w)


def build_gt_wing():
    """Tall Swan-Neck Carbon Fiber GT Wing using WING_SPEC: 3D airfoil + CNC lightened pylons + carbon endplates."""
    half_span = WING_SPEC["blade_span_half"]  # 0.835
    mount_x = WING_SPEC["mount_x"]            # 0.340

    # ---- 6A. 3D Inverted Clark-Y Carbon Airfoil Blade + Integrated Gurney Flap ----
    n_span = 65
    xs = np.linspace(-half_span, half_span, n_span)

    # Cosine-clustered chord sampling for razor-smooth leading edge & trailing edge
    n_half = 18
    phi = np.linspace(0.0, math.pi, n_half)
    xi_upper = 0.5 * (1.0 - np.cos(phi))        # 0 (LE) -> 1 (TE)
    xi_lower = xi_upper[-2:0:-1]                # TE -> LE (excluding duplicate LE & TE)

    # Add 5 mm upturned carbon Gurney flap step right at upper trailing edge
    n_ring = len(xi_upper) + 2 + len(xi_lower)
    grid_wing = np.zeros((n_span, n_ring, 3), float)

    for i, xv in enumerate(xs):
        ring = []
        # Upper surface: LE -> TE
        for xi in xi_upper:
            ring.append(_wing_surface_pt(xv, xi, upper=True))
        # Subtle crisp 5.5 mm Gurney lip at trailing edge
        _, s_te_u, z_te_u = ring[-1]
        _, s_te_l, z_te_l = _wing_surface_pt(xv, 1.0, upper=False)
        ring.append((xv, s_te_u + 0.0018, z_te_u + 0.0055))
        ring.append((xv, s_te_l + 0.0018, z_te_l))
        # Lower high-suction surface: TE -> LE
        for xi in xi_lower:
            ring.append(_wing_surface_pt(xv, xi, upper=False))
        grid_wing[i] = ring

    _loft_grid_obj(
        "GT_Wing_Blade",
        grid_wing,
        "Carbon",
        closed_j=True,
        cap_ends=(True, True),
        uv_scale=10.5,
        mirror=False,
        sharp_angle=44.0,
    )

    # ---- 6B. Twin CNC Aluminum Swan-Neck Uprights, Trunk Base Plates & Top-Mount Clevises (cermin=True) ----
    # Compute exact contact height on trunk/ducktail at x = mount_x = 0.340
    s_m0 = WING_SPEC["mount_s_front"]  # 2.980
    s_m1 = WING_SPEC["mount_s_rear"]   # 3.190
    z_m0 = _bagasi_z(mount_x, s_m0)
    z_m1 = max(_bagasi_z(mount_x, s_m1), _ducktail_upper_z(mount_x, s_m1))

    # Compute exact airfoil top-surface contact points at x = mount_x (xi = 0.16 .. 0.56)
    _, s_clev_f, z_clev_f = _wing_surface_pt(mount_x, 0.16, upper=True)
    _, s_clev_m, z_clev_m = _wing_surface_pt(mount_x, 0.36, upper=True)
    _, s_clev_r, z_clev_r = _wing_surface_pt(mount_x, 0.56, upper=True)

    # 1) Sculpted Trunk Base Mounting Plates (conforms smoothly to BAGASI_M & ducktail apron)
    base_2d = bulat(
        [
            (-0.028, s_m0),
            ( 0.028, s_m0),
            ( 0.025, s_m1),
            (-0.025, s_m1),
        ],
        0.009,
        n=4,
    )
    bm_base = bmesh.new()

    def xf_base(dx, s_v, dz):
        xw = mount_x + dx
        z_surf = max(_bagasi_z(abs(xw), s_v), _ducktail_upper_z(xw, s_v))
        return B(xw, s_v, z_surf + dz)

    cor(bm_base, xf_base, base_2d, t0=-0.002, t1=0.0095, r0=0.001, r1=0.0022, n=3)
    new_obj("GT_Wing_Base_Plates", bm_base, "Alumunium_Anodized", mirror=True, sharp_angle=40.0)

    # 2) Sculpted CNC Swan-Neck Upright Arm with 3 real weight-reduction machined CNC pockets!
    # Outer silhouette in (s, z): rises from trunk base -> sweeps rearward -> arches gracefully OVER wing top -> hooks down into top-mount clevis!
    upright_outer = bulat(
        [
            (3.005, z_m0 + 0.004),     # Front root on base plate
            (3.055, 1.035),            # Swept front leading edge
            (3.115, 1.155),
            (3.160, 1.258),            # Rising cleanly ahead of wing leading edge (3.213)
            (3.195, 1.296),            # Graceful swan-neck arch peak OVER airfoil top!
            (3.265, 1.300),            # Top arch bridge
            (3.332, 1.276),            # Rear swan-neck arch curve descending onto wing top
            (s_clev_r + 0.006, z_clev_r + 0.004),  # Rear top-mount clevis engagement
            (s_clev_f + 0.004, z_clev_f + 0.004),  # Front top-mount clevis engagement
            (3.245, 1.264),            # Inner arch underside clearing airfoil top cleanly!
            (3.208, 1.258),
            (3.188, 1.195),            # Rear edge of pylon clearing ducktail crest (s=3.34, z=1.01)!
            (3.168, 1.075),
            (3.155, z_m1 + 0.003),     # Rear root on base plate
        ],
        [0.006, 0.018, 0.018, 0.022, 0.020, 0.022, 0.018, 0.005, 0.005, 0.014, 0.014, 0.018, 0.018, 0.006],
        n=6,
    )

    # 3 CNC machined weight-reduction lightening pockets cleanly punched right through the upright blade!
    pocket_1 = bulat([(3.042, 0.968), (3.126, 0.972), (3.136, 1.040), (3.068, 1.035)], 0.008, n=3)
    pocket_2 = bulat([(3.080, 1.068), (3.144, 1.072), (3.156, 1.142), (3.106, 1.138)], 0.008, n=3)
    pocket_3 = bulat([(3.122, 1.168), (3.166, 1.172), (3.182, 1.236), (3.150, 1.234)], 0.007, n=3)

    bm_pyl = bmesh.new()
    cor(
        bm_pyl,
        lambda s_v, z_v, dx: B(mount_x + dx, s_v, z_v),
        upright_outer,
        lubang=[pocket_1, pocket_2, pocket_3],
        t0=-0.0065,
        t1=0.0065,
        r0=0.0018,
        r1=0.0018,
        n=3,
    )
    new_obj("GT_Wing_Pylons", bm_pyl, "Alumunium_Anodized", mirror=True, sharp_angle=38.0)

    # 3) CNC Top-Mount Clevis Brackets straddling the swan-neck hook on top of the airfoil + Lower Base Gussets
    bm_clev = bmesh.new()
    # Twin side clevis cheek plates gripping the swan-neck hook on the airfoil upper surface
    clev_2d = bulat(
        [
            (s_clev_f - 0.004, z_clev_f - 0.002),
            (s_clev_r + 0.012, z_clev_r - 0.002),
            (s_clev_r + 0.006, z_clev_r + 0.022),
            (s_clev_f + 0.004, z_clev_f + 0.022),
        ],
        0.004,
        n=3,
    )
    for side_x in (-1.0, 1.0):
        x0_c = mount_x + side_x * 0.0065
        x1_c = mount_x + side_x * 0.0125
        cor(
            bm_clev,
            lambda s_v, z_v, dx, xlo=min(x0_c, x1_c), xhi=max(x0_c, x1_c): B(xlo + dx, s_v, z_v),
            clev_2d,
            t0=0.0,
            t1=0.0060,
            r0=0.0012,
            r1=0.0012,
            n=2,
        )
    # Airfoil top-surface bonding shoe bridging between left & right clevis cheeks
    shoe_2d = bulat([(-0.015, s_clev_f - 0.006), (0.015, s_clev_f - 0.006), (0.015, s_clev_r + 0.014), (-0.015, s_clev_r + 0.014)], 0.005, n=3)
    s_span_c = max(s_clev_r - s_clev_f, 1e-4)

    def xf_shoe(dx, s_v, dz):
        u_s = clamp((s_v - s_clev_f) / s_span_c, 0.0, 1.0)
        xi_v = 0.16 + 0.40 * u_s
        _, _, z_u = _wing_surface_pt(mount_x + dx, xi_v, upper=True)
        return B(mount_x + dx, s_v, z_u + dz)

    cor(bm_clev, xf_shoe, shoe_2d, t0=-0.0015, t1=0.0050, r0=0.001, r1=0.0012, n=2)

    # Lower upright-to-base L-gusset cheek plates
    gus_2d = bulat([(3.012, z_m0 + 0.006), (3.148, z_m1 + 0.006), (3.142, z_m1 + 0.028), (3.025, z_m0 + 0.028)], 0.004, n=3)
    for side_x in (-1.0, 1.0):
        xlo = mount_x + (0.0065 if side_x > 0 else -0.0125)
        cor(
            bm_clev,
            lambda s_v, z_v, dx, x0=xlo: B(x0 + dx, s_v, z_v),
            gus_2d,
            t0=0.0,
            t1=0.0060,
            r0=0.001,
            r1=0.001,
            n=2,
        )
    new_obj("GT_Wing_Clevises", bm_clev, "Alumunium_Anodized", mirror=True, sharp_angle=38.0)

    # ---- 6C. Aggressive Sculpted Carbon Endplates (x = ±0.838, s = 3.16..3.52, z = 1.135..1.315) ----
    ep_wing_2d = bulat(
        [
            (3.160, 1.182),   # Sharp swept nose leading point
            (3.212, 1.135),   # Lower front aero keel
            (3.410, 1.148),   # Lower edge leading to rear step cutout
            (3.440, 1.168),   # Motorsport rear diffuser notch
            (3.505, 1.174),   # Lower trailing tip
            (3.520, 1.248),   # Swept trailing tail peak
            (3.488, 1.315),   # Upper rear crown
            (3.208, 1.304),   # Upper front corner
        ],
        [0.012, 0.014, 0.012, 0.010, 0.010, 0.012, 0.012, 0.016],
        n=4,
    )
    bm_wep = bmesh.new()
    cor(
        bm_wep,
        lambda s_v, z_v, dx: B(0.838 + dx, s_v, z_v),
        ep_wing_2d,
        t0=-0.0038,
        t1=0.0038,
        r0=0.0015,
        r1=0.0015,
        n=3,
    )
    _apply_planar_uv(bm_wep, scale=11.5, axes=(1, 2))
    new_obj("GT_Wing_Endplates", bm_wep, "Carbon", mirror=True, sharp_angle=42.0)

    # ---- 6D. Exposed Titanium Motorsport Hardware (Endplate bolts + Top-mount clevis bolts + Trunk base bolts) ----
    bm_hw = bmesh.new()

    # 3 exposed Titanium socket bolts on outer face of each Carbon Endplate (aligned along airfoil chord!)
    for xi_b in (0.18, 0.48, 0.78):
        _, s_u, z_u = _wing_surface_pt(half_span, xi_b, upper=True)
        _, s_l, z_l = _wing_surface_pt(half_span, xi_b, upper=False)
        s_mid = 0.5 * (s_u + s_l)
        z_mid = 0.5 * (z_u + z_l)
        baut(bm_hw, B(0.8416, s_mid, z_mid), Vector((1.0, 0.0, 0.0)), r=0.0046, h=0.0030, jenis="L", ring=True)

    # 2 cross-mounted Titanium socket bolts on each CNC top-mount swan-neck clevis (both sides!)
    for s_b, z_b in ((s_clev_f + 0.016, z_clev_f + 0.012), (s_clev_r - 0.010, z_clev_r + 0.012)):
        baut(bm_hw, B(mount_x + 0.0125, s_b, z_b), Vector((1.0, 0.0, 0.0)), r=0.0042, h=0.0030, jenis="L", ring=True)
        baut(bm_hw, B(mount_x - 0.0125, s_b, z_b), Vector((-1.0, 0.0, 0.0)), r=0.0042, h=0.0030, jenis="L", ring=True)

    # 2 lower upright-to-base gusset cross-bolts per pylon
    for s_b, z_b in ((3.042, z_m0 + 0.017), (3.124, z_m1 + 0.017)):
        baut(bm_hw, B(mount_x + 0.0125, s_b, z_b), Vector((1.0, 0.0, 0.0)), r=0.0042, h=0.0028, jenis="L", ring=True)
        baut(bm_hw, B(mount_x - 0.0125, s_b, z_b), Vector((-1.0, 0.0, 0.0)), r=0.0042, h=0.0028, jenis="L", ring=True)

    # 4 countersunk Titanium mounting bolts securing each trunk base plate
    for dx_b in (-0.018, 0.018):
        for s_b in (s_m0 + 0.018, s_m1 - 0.018):
            xw = mount_x + dx_b
            zb = max(_bagasi_z(abs(xw), s_b), _ducktail_upper_z(xw, s_b)) + 0.0092
            baut(bm_hw, B(xw, s_b, zb), Vector((0.0, 0.0, 1.0)), r=0.0040, h=0.0024, jenis="L", ring=True)

    bmesh.ops.recalc_face_normals(bm_hw, faces=bm_hw.faces)
    new_obj("GT_Wing_Hardware", bm_hw, "Baut_Titanium", mirror=True, sharp_angle=40.0)


# ================================================================ ENTRY POINT
def semua():
    build_front_overfender()
    build_rear_overfender()
    build_side_skirts()
    build_front_splitter()
    build_ducktail()
    build_gt_wing()
