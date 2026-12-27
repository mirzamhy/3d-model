"""Periksa klip dari GLB: telapak yang menapak harus di Z = 0 dan mundur dengan kecepatan tetap. blender -b --python cek_jalan.py -- beruang_v2.glb"""
import bpy, sys, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index("--") + 1])
sc = bpy.context.scene
R = next(o for o in bpy.data.objects if o.type == "ARMATURE")
K = next(o for o in bpy.data.objects if o.type == "MESH" and "Kulit" in o.name)
V0 = np.empty(len(K.data.vertices) * 3); K.data.vertices.foreach_get("co", V0); V0 = V0.reshape(-1, 3)
for tr in R.animation_data.nla_tracks:
    tr.mute = True
for nama in ("Diam", "Jalan", "Mengaum", "Berdiri"):
    a = next(x for x in bpy.data.actions if x.name.startswith(nama))
    R.animation_data.action = a
    if hasattr(R.animation_data, "action_slot") and a.slots:
        R.animation_data.action_slot = a.slots[0]
    f0, f1 = map(int, a.frame_range)
    Z, G, B, tinggi = [], [], [], 0
    langkah = max(1, (f1 - f0) // 36)
    for f in range(f0, f1 + 1, langkah):
        sc.frame_set(f)
        e = K.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        V = V @ np.array(K.matrix_world.to_3x3()).T
        e.calc_loop_triangles()
        T = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get("vertices", T); T = V[T.reshape(-1, 3)]
        isi = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2]))
        tb = (T.sum(1) * isi[:, None]).sum(0) / isi.sum() / 4                    # titik berat isi badan
        tinggi = max(tinggi, V[:, 2].max())
        kaki = [(V0[:, 2] < .04) & (np.sign(V0[:, 0]) == s) & ((V0[:, 1] < 0) == d) & ((V0[:, 1] < -.50) if d else (V0[:, 1] < .60)) for d in (True, False) for s in (1, -1)]
        Z.append([V[k, 2].min() for k in kaki]); G.append([V[k, 1].mean() for k in kaki])
        if min(Z[-1][:2]) > .008:                                                # kedua kaki depan terangkat
            t = V[(kaki[2] | kaki[3]) & (V[:, 2] < .03)]
            B.append((f, tb[1] - t[:, 1].min(), t[:, 1].max() - tb[1]))
    Z, G = np.array(Z) * 1000, np.array(G)
    diam = (Z[1:] < 2) & (Z[:-1] < 2)
    v = np.diff(G, axis=0) * 30 / langkah
    print(f"{nama}: bingkai {f0}-{f1}, titik terendah {Z.min():.1f} mm, kaki menapak per bingkai {(Z < 8).sum(1).min()}-{(Z < 8).sum(1).max()}, "
          f"laju telapak saat menapak {v[diam].mean():.3f} m/d (simpangan {v[diam].std():.3f}), ujung=awal {np.abs(G[0]-G[-1]).max()*1000:.2f} mm")
    if B:
        B = np.array(B)
        print(f"  dua kaki pada bingkai {B[0, 0]:.0f}-{B[-1, 0]:.0f}, puncak {tinggi:.2f} m; titik berat dari ujung jari (positif = di atas telapak) "
              + " ".join(f"{int(f)}:{a * 100:.0f}" for f, a, _ in B) + f" cm; dari tumit paling dekat {B[:, 2].min() * 100:.0f} cm")
