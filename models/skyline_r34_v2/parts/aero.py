"""Sayap belakang OEM 2-tingkat Nissan Skyline GT-R (BNR34 V-Spec):
- Tiang penyangga terpahat sewarna bodi tepat di `wgB` (x=±0.462, s=3.351, z=0.956)
- Bilah utama bawah sewarna bodi + bilah atas hitam/karbon adjustable
- Endplate tetes-air ikonik BNR34 tepat mencapai `wgT` (x=±0.687, s=3.354, z=1.133)."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, HALF_WB
from .dasar import jadi

def _airfoil(chord, thick, n=22):
    """Profil airfoil terbalik (downforce) 2D [(ds, dz)] dari trailing edge keliling."""
    pts = []
    for k in range(n):
        ang = k * math.tau / n
        u = 0.5 * (1.0 + math.cos(ang))  # 0 di depan, 1 di belakang
        yt = 5.0 * thick * (0.2969*math.sqrt(max(u, 0.0)) - 0.126*u - 0.3516*u**2 + 0.2843*u**3 - 0.1015*u**4)
        camber = -0.045 * chord * math.sin(math.pi * u)
        dz = camber + (yt if math.sin(ang) >= 0 else -yt)
        ds = (u - 0.5) * chord
        pts.append((ds, dz))
    return pts

def _sayap_oem():
    # 1. Bilah bawah utama sewarna bodi (x=-0.68..0.68, z=1.095, s=3.355)
    prof_lo = _airfoil(chord=0.145, thick=0.022, n=22)
    bm_lo = bmesh.new()
    xs = np.linspace(0.0, 0.682, 18)
    rings = []
    for xv in xs:
        t = xv / 0.682
        zc = 1.094 + 0.005 * (1.0 - t*t)
        sc = 3.350 + 0.015 * (t*t)
        rings.append([bm_lo.verts.new(B(xv, sc + ds, zc + dz)) for ds, dz in prof_lo])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(len(prof_lo)):
            jn = (j + 1) % len(prof_lo)
            bm_lo.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_lo.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_lo, faces=bm_lo.faces)
    jadi('Sayap_Bilah_Bawah', bm_lo, 'Cat', cermin=True, sudut=45.0)

    # 2. Bilah atas adjustable warna karbon/hitam satin khas V-Spec (x=-0.675..0.675, z=1.124)
    prof_hi = _airfoil(chord=0.135, thick=0.018, n=22)
    bm_hi = bmesh.new()
    rings = []
    for xv in np.linspace(0.0, 0.675, 18):
        t = xv / 0.675
        zc = 1.125 + 0.004 * (1.0 - t*t)
        sc = 3.375 + 0.012 * (t*t)
        # Sudut serang sedikit menengadah di belakang (+7 derajat)
        ang = math.radians(7.0)
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm_hi.verts.new(B(xv, sc + ds*ca - dz*sa, zc + ds*sa + dz*ca)) for ds, dz in prof_hi])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(len(prof_hi)):
            jn = (j + 1) % len(prof_hi)
            bm_hi.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_hi.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_hi, faces=bm_hi.faces)
    jadi('Sayap_Bilah_Atas', bm_hi, 'Karbon', cermin=True, sudut=45.0)

    # 3. Tiang penyangga terpahat (upright pedestals) tepat di BA wgB = (0.462, 3.351, 0.956)
    bm_st = bmesh.new()
    zs = [0.940, 0.955, 0.980, 1.025, 1.070, 1.102]
    wx = [0.064, 0.056, 0.030, 0.022, 0.020, 0.022]   # melebar jadi tapak kaki di dasar bagasi!
    cs = [0.220, 0.205, 0.175, 0.155, 0.148, 0.142]
    sc_off = [3.335, 3.338, 3.345, 3.352, 3.358, 3.362]
    n_p = 16
    rings = []
    for k in range(len(zs)):
        ring = []
        for j in range(n_p):
            a = j * math.tau / n_p
            dx = math.cos(a) * wx[k] * (0.7 + 0.3*math.sin(a))
            ds = math.sin(a) * cs[k] * 0.5
            ring.append(bm_st.verts.new(B(0.448 + dx, sc_off[k] + ds, zs[k])))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            bm_st.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_st.faces.new(rings[0][::-1]); bm_st.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    jadi('Sayap_Tiang', bm_st, 'Cat', cermin=True, sudut=48.0)

    # 4. Endplate tetes-air ikonik BNR34 (x=0.672..0.704, puncak tepat di wgT z=1.138!)
    bm_ep = bmesh.new()
    # Profil 2D (s, z) menyapu rapi dari depan bawah naik ke belakang atas
    ep_sz = [
        (3.235, 1.095), (3.265, 1.125), (3.345, 1.142), (3.445, 1.140),
        (3.478, 1.120), (3.468, 1.088), (3.410, 1.066), (3.320, 1.062),
        (3.250, 1.072),
    ]
    xs_ep = [0.672, 0.680, 0.696, 0.706]
    sc_ep = [0.96,  1.00,  0.96,  0.76]
    c_s = sum(p[0] for p in ep_sz)/len(ep_sz)
    c_z = sum(p[1] for p in ep_sz)/len(ep_sz)
    rings = []
    for xv, sc in zip(xs_ep, sc_ep):
        rings.append([bm_ep.verts.new(B(xv, c_s + (ps - c_s)*sc, c_z + (pz - c_z)*sc)) for ps, pz in ep_sz])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(len(ep_sz)):
            jn = (j + 1) % len(ep_sz)
            bm_ep.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_ep.faces.new(rings[0][::-1]); bm_ep.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_ep, faces=bm_ep.faces)
    jadi('Sayap_Endplate', bm_ep, 'Cat', cermin=True, sudut=45.0)

def bangun():
    _sayap_oem()
