"""Kolong mobil, pelindung lumpur dalam lengkung roda (wheel well liners), & pipa knalpot bawah."""
import math
import bmesh, numpy as np
from .common import B, WB
from .dasar import jadi
from .muka_buntut import _box_work

def bangun():
    # 1. Pelat lantai kolong gelap penuh (z=0.148..0.175, menyegel seluruh celah bawah bodi!)
    bm_fl = bmesh.new()
    _box_work(bm_fl, -0.76, 0.76, -0.78, 3.42, 0.148, 0.180)
    # Penutup ruang mesin & bagasi gelap supaya tidak ada cahaya tembus dari sela kap/grille/bumper
    _box_work(bm_fl, -0.68, 0.68, -0.72, 0.56, 0.18, 0.60)
    _box_work(bm_fl, -0.68, 0.68, 2.95, 3.42, 0.22, 0.86)
    jadi('Lantai_Kolong', bm_fl, 'Hitam', cermin=False, sudut=30.0)

    # 2. Liner lengkung roda depan & belakang (mangkuk silinder gelap anti-tembus di belakang roda!)
    bm_ln = bmesh.new()
    for s_ax, r_ln in ((0.0, 0.362), (WB, 0.366)):
        n_seg = 24
        angs = np.linspace(math.radians(-18), math.radians(198), n_seg)
        r_out = [bm_ln.verts.new(B(0.858, s_ax + math.cos(a)*r_ln, 0.320 + math.sin(a)*r_ln)) for a in angs]
        r_in  = [bm_ln.verts.new(B(0.555, s_ax + math.cos(a)*r_ln, 0.320 + math.sin(a)*r_ln)) for a in angs]
        for k in range(n_seg - 1):
            bm_ln.faces.new((r_out[k], r_out[k+1], r_in[k+1], r_in[k]))
        # Dinding belakang liner (tutup bagian dalam x=0.555)
        vc = bm_ln.verts.new(B(0.555, s_ax, 0.320))
        for k in range(n_seg - 1):
            bm_ln.faces.new((r_in[k], r_in[k+1], vc))
    bmesh.ops.recalc_face_normals(bm_ln, faces=bm_ln.faces)
    jadi('Liner_Roda', bm_ln, 'Hitam', cermin=True, sudut=45.0)

    # 3. Tabung muffler & pipa knalpot bawah sisi kiri menyambung rapi di atas diffuser
    bm_ex = bmesh.new()
    _box_work(bm_ex, -0.50, -0.37, 3.05, 3.38, 0.215, 0.295, bevel=0.025)
    _box_work(bm_ex, -0.16, -0.10, 0.65, 3.05, 0.165, 0.210, bevel=0.012)
    jadi('Pipa_Knalpot_Kolong', bm_ex, 'Alu_Radiator', cermin=False, sudut=40.0)
