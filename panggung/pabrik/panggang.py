"""Dijalankan oleh Python milik Blender (bpy atau `blender -b -P`). Hanya memanggang cahaya; tidak tahu apa pun soal set.

Masukan npz: P, N, uc, F, B, warna, lampu, matahari, isi. Keluaran: satu .npy per sumber cahaya (linear, putih).
"""
import json
import math
import sys
import time

import bpy
import numpy as np


def utama(jalur, keluar, ukuran, sampel, gpu):
    D = np.load(jalur)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        import addon_utils
        addon_utils.enable("cycles")
    except Exception:
        pass
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    S.cycles.samples, S.cycles.device = sampel, "CPU"
    S.cycles.max_bounces, S.cycles.diffuse_bounces = 5, 4
    S.cycles.use_adaptive_sampling = False
    S.cycles.seed = 7
    alat = "CPU"
    if gpu:
        alat = pakai_gpu(S)

    P, N, bahan = D["P"], D["N"], []
    gambar = bpy.data.images.new("peta", ukuran, ukuran, alpha=True, float_buffer=True)
    for c, tembus in zip(D["warna"], D["tembus"]):
        m = bpy.data.materials.new("b")
        m.use_nodes = True
        m.node_tree.nodes.clear()
        d, o, t = (m.node_tree.nodes.new(n) for n in ("ShaderNodeBsdfDiffuse", "ShaderNodeOutputMaterial", "ShaderNodeTexImage"))
        d.inputs["Color"].default_value = (*map(float, c), 1)
        if tembus:  # bola lampu tidak boleh mengurung cahayanya sendiri
            jalur, campur, bening = (m.node_tree.nodes.new(n) for n in ("ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent"))
            m.node_tree.links.new(jalur.outputs["Is Shadow Ray"], campur.inputs[0])
            m.node_tree.links.new(d.outputs[0], campur.inputs[1])
            m.node_tree.links.new(bening.outputs[0], campur.inputs[2])
            m.node_tree.links.new(campur.outputs[0], o.inputs["Surface"])
        else:
            m.node_tree.links.new(d.outputs[0], o.inputs["Surface"])
        t.image = gambar
        m.node_tree.nodes.active = t
        bahan.append(m)
    for bagian in (False, True):
        pilih = D["depan"] == bagian
        if not pilih.any():
            continue
        pakai, F = np.unique(D["F"][pilih], return_inverse=True)
        F = F.reshape(-1, 3)
        jala = bpy.data.meshes.new("set")
        jala.from_pydata([(float(x), float(-z), float(y)) for x, y, z in P[pakai]], [], F.tolist())
        jala.polygons.foreach_set("use_smooth", [True] * len(F))
        jala.normals_split_custom_set_from_vertices([(float(x), float(-z), float(y)) for x, y, z in N[pakai]])
        uv = jala.uv_layers.new(name="cahaya")
        u = D["uc"][pakai][F.reshape(-1)].copy()
        u[:, 1] = 1 - u[:, 1]
        uv.data.foreach_set("uv", u.astype(np.float32).reshape(-1))
        for m in bahan:
            jala.materials.append(m)
        jala.polygons.foreach_set("material_index", D["B"][pilih].astype(np.int32))
        jala.update()
        ob = bpy.data.objects.new("depan" if bagian else "set", jala)
        S.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        if bagian:  # dinding depan menerima cahaya, tetapi tidak menghalangi cahaya yang masuk dari sisi kamera
            ob.visible_shadow = ob.visible_diffuse = False

    W = bpy.data.worlds.new("langit")
    S.world = W
    W.use_nodes = True
    latar = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND")
    latar.inputs["Color"].default_value = (1, 1, 1, 1)
    latar.inputs["Strength"].default_value = 0
    sumber = {"langit": [], "matahari": [], "isi": [], "lampu": []}

    def cahaya(jenis, kuat, pos, ke=None, **lain):
        L = bpy.data.lights.new(jenis, jenis)
        L.energy = kuat
        for k, v in lain.items():
            setattr(L, k, v)
        o = bpy.data.objects.new(jenis, L)
        o.location = (pos[0], -pos[2], pos[1])
        if ke is not None:
            from mathutils import Vector
            a = Vector((ke[0] - pos[0], -(ke[2] - pos[2]), ke[1] - pos[1]))
            o.rotation_euler = a.to_track_quat("-Z", "Y").to_euler()
        S.collection.objects.link(o)
        return o

    sumber["matahari"].append(cahaya("SUN", 3.0, D["matahari"], (0, 0, 0), angle=math.radians(2.5)))
    if len(D["isi"]):
        x, y, z, w = map(float, D["isi"])
        sumber["isi"].append(cahaya("AREA", 300, (x, y, z), (0, 0.9, -0.5), size=w))
    for x, y, z, k in D["lampu"]:
        sumber["lampu"].append(cahaya("POINT", 60 * float(k), (float(x), float(y), float(z)), shadow_soft_size=0.09))
    waktu = {}
    for nama, daftar in sumber.items():
        if nama != "langit" and not daftar:
            continue
        mulai = time.time()
        latar.inputs["Strength"].default_value = 1.0 if nama == "langit" else 0.0
        for n, d in sumber.items():
            for o in d:
                o.hide_render = n != nama
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=4, use_clear=True)
        a = np.empty(ukuran * ukuran * 4, np.float32)
        gambar.pixels.foreach_get(a)
        np.save(f"{keluar}/{nama}.npy", a.reshape(ukuran, ukuran, 4)[::-1, :, :3])
        waktu[nama] = round(time.time() - mulai, 1)
    print("HASIL " + json.dumps({"waktu": waktu, "alat": alat, "blender": bpy.app.version_string}), flush=True)


def bersihkan(keluar, daftar, ukuran):
    """Peredam derau OpenImageDenoise lewat kompositor. Bila versi Blender ini berbeda, hasil mentah tetap dipakai."""
    S = bpy.data.scenes.new("bersih")
    S.render.engine = "CYCLES"
    S.cycles.samples, S.cycles.use_denoising = 1, False
    S.render.resolution_x = S.render.resolution_y = ukuran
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
        akhir = T.nodes.new("NodeGroupOutput")
    else:
        S.use_nodes = True
        T = S.node_tree
        T.nodes.clear()
        akhir = T.nodes.new("CompositorNodeComposite")
    masuk, redam = T.nodes.new("CompositorNodeImage"), T.nodes.new("CompositorNodeDenoise")
    T.links.new(masuk.outputs[0], redam.inputs[0])
    T.links.new(redam.outputs[0], akhir.inputs[0])
    mentah = {n: np.load(f"{keluar}/{n}.npy") for n in daftar}
    terisi = sum(a.sum(-1) for a in mentah.values()) > 1e-7  # gelap bukan berarti kosong: piksel dianggap kosong hanya bila semua cahaya nol
    for nama in daftar:
        a = np.load(f"{keluar}/{nama}.npy")
        im = bpy.data.images.new(nama, ukuran, ukuran, float_buffer=True, alpha=False)
        penuh = np.ones((ukuran, ukuran, 4), np.float32)
        isi = a.copy()  # bagian kosong diisi tetangganya supaya hitamnya tidak ikut tercampur saat diredam
        ada = terisi.copy()
        for _ in range(6):
            for g in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                q = np.roll(ada, g, (0, 1)) & ~ada
                isi = np.where(q[..., None], np.roll(isi, g, (0, 1)), isi)
                ada |= q
        penuh[..., :3] = isi[::-1]
        im.pixels.foreach_set(penuh.reshape(-1))
        im.filepath_raw, im.file_format = f"{keluar}/{nama}_m.exr", "OPEN_EXR"
        im.save()
        masuk.image = bpy.data.images.load(im.filepath_raw)
        S.render.filepath = f"{keluar}/{nama}_b.exr"
        bpy.ops.render.render(write_still=True, scene=S.name)
        h = bpy.data.images.load(S.render.filepath)
        b = np.empty(ukuran * ukuran * 4, np.float32)
        h.pixels.foreach_get(b)
        b = b.reshape(ukuran, ukuran, 4)[::-1, :, :3]
        if abs(float(b.mean()) - float(isi.mean())) > 0.3 * float(isi.mean()) + 1e-4:
            raise RuntimeError(f"hasil redam {nama} menyimpang")
        np.save(f"{keluar}/{nama}.npy", b)


def pakai_gpu(S):
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        for jenis in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                p.compute_device_type = jenis
            except TypeError:
                continue
            p.get_devices()
            ada = [d for d in p.devices if d.type == jenis]
            if ada:
                for d in p.devices:
                    d.use = d.type == jenis
                S.cycles.device = "GPU"
                return f"{jenis}: {ada[0].name}"
    except Exception as e:
        print("GPU tidak dipakai:", e)
    return "CPU"


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[0] == "redam":  # proses terpisah: bila Blender gagal di sini, hasil panggangan tetap aman
        bersihkan(a[1], a[2].split(","), int(a[3]))
        print("HASIL {}", flush=True)
    else:
        utama(a[0], a[1], int(a[2]), int(a[3]), a[4] == "1")
