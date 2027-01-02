"""Run by Blender's Python (bpy or `blender -b -P`). Only bakes light; knows nothing about sets.

npz input: P, N, uc, F, B, warna, lampu, matahari, isi. Output: one .npy per light source (linear, white).
"""
import json
import math
import sys
import time

import bpy
import numpy as np


def main(path, output, size, samples, gpu):
    D = np.load(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        import addon_utils
        addon_utils.enable("cycles")
    except Exception:
        pass
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    S.cycles.samples, S.cycles.device = samples, "CPU"
    S.cycles.max_bounces, S.cycles.diffuse_bounces = 5, 4
    S.cycles.use_adaptive_sampling = False
    S.cycles.seed = 7
    device = "CPU"
    if gpu:
        device = use_gpu(S)

    P, N, material = D["P"], D["N"], []
    image = bpy.data.images.new("peta", size, size, alpha=True, float_buffer=True)
    for c, passable in zip(D["color"], D["see_through"]):
        m = bpy.data.materials.new("b")
        m.use_nodes = True
        m.node_tree.nodes.clear()
        d, o, t = (m.node_tree.nodes.new(n) for n in ("ShaderNodeBsdfDiffuse", "ShaderNodeOutputMaterial", "ShaderNodeTexImage"))
        d.inputs["Color"].default_value = (*map(float, c), 1)
        if passable:  # a light bulb must not trap its own light
            path, mixer, transparent = (m.node_tree.nodes.new(n) for n in ("ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent"))
            m.node_tree.links.new(path.outputs["Is Shadow Ray"], mixer.inputs[0])
            m.node_tree.links.new(d.outputs[0], mixer.inputs[1])
            m.node_tree.links.new(transparent.outputs[0], mixer.inputs[2])
            m.node_tree.links.new(mixer.outputs[0], o.inputs["Surface"])
        else:
            m.node_tree.links.new(d.outputs[0], o.inputs["Surface"])
        t.image = image
        m.node_tree.nodes.active = t
        material.append(m)
    for is_front in (False, True):
        mask = D["front"] == is_front
        if not mask.any():
            continue
        used, F = np.unique(D["F"][mask], return_inverse=True)
        F = F.reshape(-1, 3)
        mesh = bpy.data.meshes.new("set")
        mesh.from_pydata([(float(x), float(-z), float(y)) for x, y, z in P[used]], [], F.tolist())
        mesh.polygons.foreach_set("use_smooth", [True] * len(F))
        mesh.normals_split_custom_set_from_vertices([(float(x), float(-z), float(y)) for x, y, z in N[used]])
        uv = mesh.uv_layers.new(name="light")
        u = D["uc"][used][F.reshape(-1)].copy()
        u[:, 1] = 1 - u[:, 1]
        uv.data.foreach_set("uv", u.astype(np.float32).reshape(-1))
        for m in material:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", D["B"][mask].astype(np.int32))
        mesh.update()
        ob = bpy.data.objects.new("front" if is_front else "set", mesh)
        S.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        if is_front:  # the front wall receives light but does not block light coming from the camera side
            ob.visible_shadow = ob.visible_diffuse = False

    W = bpy.data.worlds.new("sky")
    S.world = W
    W.use_nodes = True
    background = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (1, 1, 1, 1)
    background.inputs["Strength"].default_value = 0
    sources = {"sky": [], "sun": [], "content": [], "lamps": []}

    def light(kind, strength, pos, ke=None, **extra):
        L = bpy.data.lights.new(kind, kind)
        L.energy = strength
        for k, v in extra.items():
            setattr(L, k, v)
        o = bpy.data.objects.new(kind, L)
        o.location = (pos[0], -pos[2], pos[1])
        if ke is not None:
            from mathutils import Vector
            a = Vector((ke[0] - pos[0], -(ke[2] - pos[2]), ke[1] - pos[1]))
            o.rotation_euler = a.to_track_quat("-Z", "Y").to_euler()
        S.collection.objects.link(o)
        return o

    sources["sun"].append(light("SUN", 3.0, D["sun"], (0, 0, 0), angle=math.radians(2.5)))
    if len(D["content"]):
        x, y, z, w = map(float, D["content"])
        sources["content"].append(light("AREA", 300, (x, y, z), (0, 0.9, -0.5), size=w))
    for x, y, z, k in D["lamps"]:
        sources["lamps"].append(light("POINT", 60 * float(k), (float(x), float(y), float(z)), shadow_soft_size=0.09))
    timings = {}
    for name, items in sources.items():
        if name != "sky" and not items:
            continue
        started = time.time()
        background.inputs["Strength"].default_value = 1.0 if name == "sky" else 0.0
        for n, d in sources.items():
            for o in d:
                o.hide_render = n != name
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=4, use_clear=True)
        a = np.empty(size * size * 4, np.float32)
        image.pixels.foreach_get(a)
        np.save(f"{output}/{name}.npy", a.reshape(size, size, 4)[::-1, :, :3])
        timings[name] = round(time.time() - started, 1)
    print("HASIL " + json.dumps({"at_times": timings, "instrument": device, "blender": bpy.app.version_string}), flush=True)


def denoise(output, items, size):
    """OpenImageDenoise through the compositor. If this Blender version differs, the raw result is still used."""
    S = bpy.data.scenes.new("bersih")
    S.render.engine = "CYCLES"
    S.cycles.samples, S.cycles.use_denoising = 1, False
    S.render.resolution_x = S.render.resolution_y = size
    S.render.resolution_percentage = 100
    S.view_settings.view_transform = "Raw"
    S.camera = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
    S.collection.objects.link(S.camera)
    S.render.image_settings.file_format = "OPEN_EXR"
    S.render.image_settings.color_depth = "32"
    S.render.use_compositing = True
    S.render.compositor_device = "CPU"
    if hasattr(S, "compositing_node_group"):
        T = bpy.data.node_groups.new("bersih", "CompositorNodeTree")
        S.compositing_node_group = T
        T.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        last = T.nodes.new("NodeGroupOutput")
    else:
        S.use_nodes = True
        T = S.node_tree
        T.nodes.clear()
        last = T.nodes.new("CompositorNodeComposite")
    source, denoise = T.nodes.new("CompositorNodeImage"), T.nodes.new("CompositorNodeDenoise")
    T.links.new(source.outputs[0], denoise.inputs[0])
    T.links.new(denoise.outputs[0], last.inputs[0])
    raw = {n: np.load(f"{output}/{n}.npy") for n in items}
    filled = sum(a.sum(-1) for a in raw.values()) > 1e-7  # dark does not mean empty: a pixel counts as empty only when every light is zero
    for name in items:
        a = np.load(f"{output}/{name}.npy")
        im = bpy.data.images.new(name, size, size, float_buffer=True, alpha=False)
        full = np.ones((size, size, 4), np.float32)
        filled_image = a.copy()  # empty parts are filled from their neighbours so their black does not bleed in while denoising
        known = filled.copy()
        for _ in range(6):
            for g in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                q = np.roll(known, g, (0, 1)) & ~known
                filled_image = np.where(q[..., None], np.roll(filled_image, g, (0, 1)), filled_image)
                known |= q
        full[..., :3] = filled_image[::-1]
        im.pixels.foreach_set(full.reshape(-1))
        im.filepath_raw, im.file_format = f"{output}/{name}_m.exr", "OPEN_EXR"
        im.save()
        source.image = bpy.data.images.load(im.filepath_raw)
        S.render.filepath = f"{output}/{name}_b.exr"
        bpy.ops.render.render(write_still=True, scene=S.name)
        h = bpy.data.images.load(S.render.filepath)
        b = np.empty(size * size * 4, np.float32)
        h.pixels.foreach_get(b)
        b = b.reshape(size, size, 4)[::-1, :, :3]
        if abs(float(b.mean()) - float(filled_image.mean())) > 0.3 * float(filled_image.mean()) + 1e-4:
            raise RuntimeError(f"hasil redam {name} menyimpang")
        np.save(f"{output}/{name}.npy", b)


def use_gpu(S):
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                p.compute_device_type = kind
            except TypeError:
                continue
            p.get_devices()
            known = [d for d in p.devices if d.type == kind]
            if known:
                for d in p.devices:
                    d.use = d.type == kind
                S.cycles.device = "GPU"
                return f"{kind}: {known[0].name}"
    except Exception as e:
        print("GPU tidak dipakai:", e)
    return "CPU"


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[0] == "denoise":  # separate process: if Blender fails here, the baked result is still safe
        denoise(a[1], a[2].split(","), int(a[3]))
        print("HASIL {}", flush=True)
    else:
        main(a[0], a[1], int(a[2]), int(a[3]), a[4] == "1")
