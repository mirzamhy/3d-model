"""Bahan PBR yang bertahan di glTF: hanya Principled, gambar, normal map, dan ORM."""
import os
import bpy

TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")


def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _img(m, nama, data=False):
    im = bpy.data.images.load(os.path.join(TEX, nama), check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = im
    return n


def baru(nama, warna=(.5, .5, .5), logam=0.0, kasar=.5, peta=None, normal=None, orm=None, kuat=1.0, alfa=False, ganda=False,
         coat=0.0, sheen=0.0, pancar=None, kilap=None):
    m = bpy.data.materials.get(nama)
    if m:
        return m
    m = bpy.data.materials.new(nama)
    if m.node_tree is None:
        m.use_nodes = True
    b, L = _bsdf(m), m.node_tree.links
    b.inputs["Base Color"].default_value = (*warna, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = logam, kasar
    if coat:
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, .15
    if kilap is not None:
        b.inputs["Specular IOR Level"].default_value = kilap
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if peta:
        t = _img(m, peta)
        L.new(t.outputs["Color"], b.inputs["Base Color"])
        if alfa:
            r = m.node_tree.nodes.new("ShaderNodeMath")
            r.operation = "ROUND"
            L.new(t.outputs["Alpha"], r.inputs[0])
            L.new(r.outputs[0], b.inputs["Alpha"])
    if orm:
        t = _img(m, orm, True)
        s = m.node_tree.nodes.new("ShaderNodeSeparateColor")
        L.new(t.outputs["Color"], s.inputs[0])
        L.new(s.outputs["Green"], b.inputs["Roughness"])
        L.new(s.outputs["Blue"], b.inputs["Metallic"])
        g = bpy.data.node_groups.get("glTF Material Output")  # nama ini dibaca pengekspor glTF untuk occlusionTexture
        if g is None:
            g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
            g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        k = m.node_tree.nodes.new("ShaderNodeGroup")
        k.node_tree = g
        L.new(s.outputs["Red"], k.inputs["Occlusion"])
    if normal:
        t, n = _img(m, normal, True), m.node_tree.nodes.new("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = kuat
        L.new(t.outputs["Color"], n.inputs["Color"])
        L.new(n.outputs["Normal"], b.inputs["Normal"])
    if pancar:
        b.inputs["Emission Color"].default_value = (*pancar, 1)
        b.inputs["Emission Strength"].default_value = 1
    m.use_backface_culling = not ganda
    return m
