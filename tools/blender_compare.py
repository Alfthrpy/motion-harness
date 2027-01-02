"""Renders a shot exported by export_shot.mjs directly in Blender, with the same set and characters (T-003).

  python tools/blender_compare.py <export folder> [--engine EEVEE|CYCLES] [--samples 32] [--scale 100] [--frame 0,10]
Uses bpy, or: blender -b -P tools/blender_compare.py -- <export folder> ...
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LAMPS = {"morning": 0.1, "evening": 0.3, "tense": 0.6, "night": 1.0}


def rgb(h):
    return [((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)]


def v(x, y, z):
    return (x, -z, y)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("folder"), a.add_argument("--engine", default="EEVEE", choices=["EEVEE", "CYCLES"]), a.add_argument("--samples", type=int, default=32), a.add_argument("--scale", type=int, default=100), a.add_argument("--frame", default="")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    d = Path(a.folder).resolve()
    J = json.loads((d / "shot.json").read_text())
    B0 = J["frame_style"][0]
    T = json.loads((ROOT / "set" / B0["set"] / "set.json").read_text("utf8"))
    G = json.loads((ROOT / "styles" / f"{B0['style']}.json").read_text("utf8"))["mood"][B0["mood"]]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable("io_scene_gltf2")
    addon_utils.enable("cycles")
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "set" / B0["set"] / "set.glb"))
    S = bpy.context.scene
    for o in list(S.objects):
        if o.name.startswith("depan"):
            o.hide_render = B0["camera"][2] > T["front"]
            o.visible_shadow = False
    for m in bpy.data.materials:
        m.use_nodes = True
        p = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if p:
            p.inputs["Roughness"].default_value = 0.9
            p.inputs["Metallic"].default_value = 0
    W = S.world = bpy.data.worlds.new("w")
    W.use_nodes = True
    background = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (*rgb(G["sky"]), 1)
    background.inputs["Strength"].default_value = 0.5 * G["content"]

    def light(kind, strength, pos, color, ke=(0, 0, 0), **k):
        L = bpy.data.lights.new(kind, kind)
        L.energy, L.color = strength, color
        for n, x in k.items():
            setattr(L, n, x)
        o = bpy.data.objects.new(kind, L)
        o.location = v(*pos)
        o.rotation_euler = (Vector(v(*ke)) - Vector(v(*pos))).to_track_quat("-Z", "Y").to_euler()
        S.collection.objects.link(o)
    light("SUN", 2.6 * G["strength"], T["sun"], rgb(G["sun"]), angle=math.radians(2.5))
    if T["kind"] != "outdoor":
        light("AREA", 260 * G["content"], (0.3, 2.3, T["bounds"][3] - 0.9), rgb(G["sun"]), (0, 0.9, -0.5), size=2.6)
    from stage.factory.set import assemble
    for x, y, z, k in assemble(json.loads((ROOT / "set" / B0["set"] / "layout.json").read_text("utf8")))[3]:
        light("POINT", 40 * k * LAMPS.get(B0["mood"], 0.3), (x, y, z), rgb("#ffca85"), shadow_soft_size=0.09)

    K = bpy.data.cameras.new("k")
    K.sensor_fit, kam = "VERTICAL", bpy.data.objects.new("k", K)
    S.collection.objects.link(kam)
    S.camera = kam
    K.dof.use_dof, K.dof.aperture_fstop = True, 2.8
    sheet = {}
    for q in B0["sheet"]:
        x0, y0, x1, y1 = q["kotak"]
        me = bpy.data.meshes.new(q["name"])
        me.from_pydata([v(x0, y0, 0), v(x1, y0, 0), v(x1, y1, 0), v(x0, y1, 0)], [], [(0, 1, 2, 3)])
        me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        m = bpy.data.materials.new(q["name"])
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.clear()
        g, e, t, c, o, w = (N.new(n) for n in ("ShaderNodeTexImage", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial", "ShaderNodeVectorMath"))
        w.operation = "MULTIPLY"
        L.new(g.outputs["Color"], w.inputs[0]), L.new(w.outputs[0], e.inputs["Color"]), L.new(g.outputs["Alpha"], c.inputs[0]), L.new(t.outputs[0], c.inputs[1]), L.new(e.outputs[0], c.inputs[2]), L.new(c.outputs[0], o.inputs["Surface"])
        me.materials.append(m)
        ob = bpy.data.objects.new(q["name"], me)
        ob.visible_diffuse = False
        S.collection.objects.link(ob)
        sheet[q["name"]] = (ob, g, w)
    if a.engine == "CYCLES":
        S.render.engine = "CYCLES"
        S.cycles.samples, S.cycles.use_denoising = a.samples, True
        sys.path.insert(0, str(ROOT / "stage/factory"))
        from bake import pakai_gpu
        print("alat:", pakai_gpu(S))
    else:
        S.render.engine = next(x for x in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if x in {i.identifier for i in S.render.bl_rna.properties["engine"].enum_items} | {"BLENDER_EEVEE"})
        S.eevee.taa_render_samples = a.samples
        if hasattr(S.eevee, "use_raytracing"):
            S.eevee.use_raytracing = True
    S.view_settings.view_transform = "Standard"
    S.render.resolution_x, S.render.resolution_y = J["size"]
    S.render.resolution_percentage = a.scale
    S.render.image_settings.file_format = "PNG"
    choose = [int(x) for x in a.frame.split(",")] if a.frame else range(len(J["frame_style"]))
    start = time.time()
    for i in choose:
        b = J["frame_style"][i]
        px, py, pz, tx, ty, tz, fov = b["camera"]
        kam.location = v(px, py, pz)
        kam.rotation_euler = (Vector(v(tx, ty, tz)) - Vector(v(px, py, pz))).to_track_quat("-Z", "Y").to_euler()
        K.angle = math.radians(fov)
        K.dof.focus_distance = (Vector((tx, ty, tz)) - Vector((px, py, pz))).length
        found = {q["name"]: q for q in b["sheet"]}
        for n, (ob, g, w) in sheet.items():
            ob.hide_render = n not in found
            if n in found:
                q = found[n]
                ob.location, ob.rotation_euler = v(*q["pos"]), (0, 0, q["turn"])
                duration, g.image = g.image, bpy.data.images.load(str(d / q["png"]))
                w.inputs[1].default_value = q["color"]
                if duration:
                    bpy.data.images.remove(duration)
        S.render.filepath = str(d / f"blender-{a.engine}-{i:04d}.png")
        bpy.ops.render.render(write_still=True)
    n = len(choose)
    print(json.dumps({"machine": S.render.engine, "frame": n, "seconds": round(time.time() - start, 1), "seconds_per_frame": round((time.time() - start) / n, 2), "result": str(d / f"blender-{a.engine}-%04d.png")}))


if __name__ == "__main__":
    main()
