"""Periksa klip dari GLB: telapak yang menapak harus di Z = 0 dan mundur dengan kecepatan tetap. blender -b --python cek_jalan.py -- beruang.glb"""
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
for nama in ("Diam", "Jalan"):
    a = next(x for x in bpy.data.actions if x.name.startswith(nama))
    R.animation_data.action = a
    if hasattr(R.animation_data, "action_slot") and a.slots:
        R.animation_data.action_slot = a.slots[0]
    f0, f1 = map(int, a.frame_range)
    Z, G = [], []
    langkah = max(1, (f1 - f0) // 36)
    for f in range(f0, f1 + 1, langkah):
        sc.frame_set(f)
        e = K.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        V = V @ np.array(K.matrix_world.to_3x3()).T
        kaki = [(V0[:, 2] < .035) & (np.sign(V0[:, 0]) == s) & ((V0[:, 1] < 0) == d) & ((np.abs(V0[:, 1]) > .385) if d else (V0[:, 1] < .385)) for d in (True, False) for s in (1, -1)]
        Z.append([V[k, 2].min() for k in kaki]); G.append([V[k, 1].mean() for k in kaki])
    Z, G = np.array(Z) * 1000, np.array(G)
    diam = (Z[1:] < 2) & (Z[:-1] < 2)
    v = np.diff(G, axis=0) * 30 / langkah
    print(f"{nama}: bingkai {f0}-{f1}, titik terendah {Z.min():.1f} mm, kaki menapak per bingkai {(Z < 8).sum(1).min()}-{(Z < 8).sum(1).max()}, "
          f"laju telapak saat menapak {v[diam].mean():.3f} m/d (simpangan {v[diam].std():.3f}), ujung=awal {np.abs(G[0]-G[-1]).max()*1000:.2f} mm")
