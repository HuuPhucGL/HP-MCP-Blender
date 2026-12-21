# -*- coding: utf-8 -*-
"""
HP MCP Blender - add-on chay ben trong Blender
Cong dung : mo cong 127.0.0.1:9877 de may chu MCP (server.py) gui lenh vao Blender.
Cach dung : Blender > Edit > Preferences > Add-ons > Install from Disk > chon file nay, tick bat.
            Hoac chay thang: blender --python hp_blender_mcp.py
Ngay viet : 21/12/2026. Tac gia: Nguyen Huu Phuc (CadHayVN.com). Giay phep MIT.
An toan   : chi nghe 127.0.0.1; lenh xoa va chay Python tuy y can co confirm=True tu phia nguoi dung.
"""
bl_info = {
    "name": "HP MCP Blender",
    "author": "Nguyen Huu Phuc - CadHayVN.com",
    "version": (1, 0, 0),
    "blender": (3, 6, 0),
    "location": "Tu bat khi nap",
    "description": "Cho phep Claude dieu khien Blender qua MCP (chi ket noi noi bo)",
    "category": "Interface",
}

import bpy, json, socket, threading, queue, os, traceback, tempfile, math

HOST, PORT = "127.0.0.1", 9877
_hang_doi = queue.Queue()
_may_chu = {"sock": None, "chay": False}


def _ten_ra_dict(o):
    return {
        "name": o.name, "type": o.type,
        "location_m": [round(v, 4) for v in o.location],
        "rotation_deg": [round(math.degrees(v), 3) for v in o.rotation_euler],
        "scale": [round(v, 4) for v in o.scale],
        "dimensions_m": [round(v, 4) for v in o.dimensions],
        "collection": [c.name for c in o.users_collection],
    }


def _lay_obj(ten):
    o = bpy.data.objects.get(ten)
    if o is None:
        raise ValueError("Khong thay doi tuong: %s" % ten)
    return o


def _vao_collection(o, ten_col):
    if not ten_col:
        return
    col = bpy.data.collections.get(ten_col)
    if col is None:
        col = bpy.data.collections.new(ten_col)
        bpy.context.scene.collection.children.link(col)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)


# ---------------- cac lenh ----------------
def l_ping(p):
    return {"blender": bpy.app.version_string, "file": bpy.data.filepath or "(chua luu)",
            "unit_system": bpy.context.scene.unit_settings.system}


def l_scene_info(p):
    sc = bpy.context.scene
    return {"scene": sc.name, "objects": len(sc.objects), "collections": [c.name for c in bpy.data.collections],
            "unit_system": sc.unit_settings.system, "unit_scale": sc.unit_settings.scale_length,
            "frame": [sc.frame_start, sc.frame_end], "render_engine": sc.render.engine,
            "file": bpy.data.filepath or "(chua luu)"}


def l_list_objects(p):
    kieu = p.get("type")
    gioi_han = int(p.get("limit", 200))
    ds = [o for o in bpy.context.scene.objects if (not kieu or o.type == kieu)]
    return {"total": len(ds), "objects": [_ten_ra_dict(o) for o in ds[:gioi_han]]}


def l_object_info(p):
    o = _lay_obj(p["name"])
    d = _ten_ra_dict(o)
    d["materials"] = [s.material.name for s in o.material_slots if s.material]
    if o.type == "MESH":
        d["vertices"], d["faces"] = len(o.data.vertices), len(o.data.polygons)
    return d


def l_create_box(p):
    """Tao hop theo kich thuoc (met). origin: 'corner' (goc duoi) hoac 'center'."""
    dx, dy, dz = float(p["size_x"]), float(p["size_y"]), float(p["size_z"])
    x, y, z = float(p.get("x", 0)), float(p.get("y", 0)), float(p.get("z", 0))
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = p.get("name") or "Box"
    o.scale = (dx, dy, dz)
    bpy.ops.object.transform_apply(scale=True)
    if p.get("origin", "corner") == "corner":
        o.location = (x + dx / 2, y + dy / 2, z + dz / 2)
    else:
        o.location = (x, y, z)
    _vao_collection(o, p.get("collection"))
    return _ten_ra_dict(o)


def l_create_wall(p):
    """Tuong theo 2 diem (x1,y1)-(x2,y2) met, day, cao."""
    x1, y1, x2, y2 = (float(p[k]) for k in ("x1", "y1", "x2", "y2"))
    day, cao, z0 = float(p["thickness"]), float(p["height"]), float(p.get("z", 0))
    dai = math.hypot(x2 - x1, y2 - y1)
    if dai < 1e-6:
        raise ValueError("Hai diem trung nhau")
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = p.get("name") or "Wall"
    o.scale = (dai, day, cao)
    bpy.ops.object.transform_apply(scale=True)
    o.location = ((x1 + x2) / 2, (y1 + y2) / 2, z0 + cao / 2)
    o.rotation_euler = (0, 0, math.atan2(y2 - y1, x2 - x1))
    _vao_collection(o, p.get("collection"))
    return _ten_ra_dict(o)


def l_transform(p):
    o = _lay_obj(p["name"])
    if "location" in p:
        o.location = [float(v) for v in p["location"]]
    if "rotation_deg" in p:
        o.rotation_euler = [math.radians(float(v)) for v in p["rotation_deg"]]
    if "scale" in p:
        o.scale = [float(v) for v in p["scale"]]
    return _ten_ra_dict(o)


def l_set_material(p):
    o = _lay_obj(p["name"])
    ten = p.get("material") or ("Mat_" + o.name)
    m = bpy.data.materials.get(ten) or bpy.data.materials.new(ten)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf and "color" in p:
        r, g, b = [float(v) for v in p["color"]][:3]
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1)
    if bsdf and "roughness" in p:
        bsdf.inputs["Roughness"].default_value = float(p["roughness"])
    if o.type == "MESH":
        if o.material_slots:
            o.material_slots[0].material = m
        else:
            o.data.materials.append(m)
    return {"object": o.name, "material": m.name}


def l_delete(p):
    if not p.get("confirm"):
        raise PermissionError("Xoa doi tuong can confirm=True (nguoi dung dong y).")
    da_xoa = []
    for ten in p["names"]:
        o = bpy.data.objects.get(ten)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
            da_xoa.append(ten)
    return {"deleted": da_xoa}


def l_screenshot(p):
    """Render nhanh 1 anh PNG qua camera dang dung (EEVEE/Workbench). Tra duong dan file."""
    sc = bpy.context.scene
    out = os.path.abspath(p.get("path") or os.path.join(tempfile.gettempdir(), "hp_blender_shot.png"))
    if os.path.exists(out):
        base, ext = os.path.splitext(out)
        i = 1
        while os.path.exists("%s_%d%s" % (base, i, ext)):
            i += 1
        out = "%s_%d%s" % (base, i, ext)
    cu = (sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.engine)
    sc.render.resolution_x = int(p.get("width", 960))
    sc.render.resolution_y = int(p.get("height", 540))
    sc.render.resolution_percentage = 100
    sc.render.engine = "BLENDER_WORKBENCH"
    if sc.camera is None:
        cam = bpy.data.objects.new("HP_Cam", bpy.data.cameras.new("HP_Cam"))
        sc.collection.objects.link(cam)
        cam.location, cam.rotation_euler = (12, -12, 9), (math.radians(60), 0, math.radians(45))
        sc.camera = cam
    if p.get("auto_frame", True):  # dat camera nhin vua tat ca doi tuong (tru camera, den)
        from mathutils import Vector
        pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type in ("MESH", "CURVE") for c in o.bound_box]
        if pts:
            lo = Vector((min(v.x for v in pts), min(v.y for v in pts), min(v.z for v in pts)))
            hi = Vector((max(v.x for v in pts), max(v.y for v in pts), max(v.z for v in pts)))
            tam, r = (lo + hi) / 2, max((hi - lo).length / 2, 1.0)
            sc.camera.data.lens = 35
            sc.camera.location = tam + Vector((1.0, -1.2, 0.8)).normalized() * r * 3.0
            sc.camera.rotation_euler = (tam - sc.camera.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.engine = cu
    return {"path": out}


def l_save_copy(p):
    """Luu ban sao .blend, khong ghi de file co san."""
    path = os.path.abspath(p["path"])
    if os.path.exists(path):
        raise FileExistsError("File da co, doi ten (vd YYMMDD - ten): %s" % path)
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    return {"saved": path}


def l_run_python(p):
    if not p.get("confirm"):
        raise PermissionError("Chay Python tuy y can confirm=True (nguoi dung dong y).")
    cam = ("os.remove", "shutil.rmtree", "os.rmdir", "subprocess", "os.system", "bpy.ops.wm.read_homefile")
    ma = p["code"]
    for t in cam:
        if t in ma:
            raise PermissionError("Doan ma chua lenh bi chan: " + t)
    toan_cuc = {"bpy": bpy, "math": math, "os": os, "result": None}
    exec(ma, toan_cuc)
    return {"result": toan_cuc.get("result")}


LENH = {
    "ping": l_ping, "scene_info": l_scene_info, "list_objects": l_list_objects,
    "object_info": l_object_info, "create_box": l_create_box, "create_wall": l_create_wall,
    "transform": l_transform, "set_material": l_set_material, "delete": l_delete,
    "screenshot": l_screenshot, "save_copy": l_save_copy, "run_python": l_run_python,
}


# ---------------- may chu socket ----------------
def _phuc_vu(conn):
    try:
        f = conn.makefile("rwb")
        dong = f.readline()
        if not dong:
            return
        yc = json.loads(dong.decode("utf-8"))
        hop = {"y": yc, "kq": None, "ev": threading.Event()}
        _hang_doi.put(hop)
        if not hop["ev"].wait(120):
            hop["kq"] = {"ok": False, "error": "Het thoi gian cho Blender xu ly (120 giay)"}
        f.write((json.dumps(hop["kq"], ensure_ascii=False) + "\n").encode("utf-8"))
        f.flush()
    except Exception as e:
        try:
            conn.sendall((json.dumps({"ok": False, "error": str(e)}) + "\n").encode("utf-8"))
        except Exception:
            pass
    finally:
        conn.close()


def _vong_nghe():
    s = _may_chu["sock"]
    while _may_chu["chay"]:
        try:
            conn, _ = s.accept()
        except OSError:
            break
        threading.Thread(target=_phuc_vu, args=(conn,), daemon=True).start()


def _xu_ly_hang_doi():
    """Chay tren luong chinh cua Blender (bat buoc voi bpy)."""
    try:
        while True:
            hop = _hang_doi.get_nowait()
            yc = hop["y"]
            try:
                ham = LENH.get(yc.get("cmd"))
                if ham is None:
                    raise ValueError("Lenh khong ton tai: %s" % yc.get("cmd"))
                hop["kq"] = {"ok": True, "data": ham(yc.get("params") or {})}
            except Exception as e:
                hop["kq"] = {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}
                traceback.print_exc()
            hop["ev"].set()
    except queue.Empty:
        pass
    return 0.05


def bat():
    if _may_chu["chay"]:
        return
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(4)
    _may_chu["sock"], _may_chu["chay"] = s, True
    threading.Thread(target=_vong_nghe, daemon=True).start()
    bpy.app.timers.register(_xu_ly_hang_doi, persistent=True)
    print("HP MCP Blender: da bat ket noi %s:%d" % (HOST, PORT))


def tat():
    _may_chu["chay"] = False
    try:
        _may_chu["sock"].close()
    except Exception:
        pass
    if bpy.app.timers.is_registered(_xu_ly_hang_doi):
        bpy.app.timers.unregister(_xu_ly_hang_doi)


def register():
    bat()


def unregister():
    tat()


if __name__ == "__main__":
    register()
