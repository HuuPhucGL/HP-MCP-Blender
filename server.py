# -*- coding: utf-8 -*-
"""
HP MCP Blender - may chu MCP (Claude noi chuyen voi may chu nay, may chu noi chuyen voi add-on trong Blender)
Cach dung : cau hinh trong .mcp.json (xem README.md), khong chay tay.
Ngay viet : 21/12/2026. Tac gia: Nguyen Huu Phuc (CadHayVN.com). Giay phep MIT.
"""
import json
import socket
try:  # mcp 2.x doi ten FastMCP thanh MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP

HOST, PORT = "127.0.0.1", 9877
mcp = FastMCP("hp-blender")


def goi(cmd: str, **params):
    """Gui 1 lenh sang add-on trong Blender va nhan ket qua."""
    try:
        with socket.create_connection((HOST, PORT), timeout=5) as s:
            s.settimeout(130)
            s.sendall((json.dumps({"cmd": cmd, "params": params}, ensure_ascii=False) + "\n").encode("utf-8"))
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = s.recv(65536)
                if not chunk:
                    break
                buf += chunk
    except OSError as e:
        return {"ok": False, "error": "Khong ket noi duoc Blender (%s). Hay mo Blender va bat add-on HP MCP Blender." % e}
    return json.loads(buf.decode("utf-8"))


@mcp.tool()
def blender_ping() -> dict:
    """Kiem tra ket noi, tra ve phien ban Blender va file dang mo."""
    return goi("ping")


@mcp.tool()
def blender_scene_info() -> dict:
    """Thong tin canh: so doi tuong, collection, don vi, engine render."""
    return goi("scene_info")


@mcp.tool()
def blender_list_objects(type: str = "", limit: int = 200) -> dict:
    """Liet ke doi tuong (type: MESH, CAMERA, LIGHT... de trong = tat ca). Don vi met."""
    return goi("list_objects", type=type or None, limit=limit)


@mcp.tool()
def blender_object_info(name: str) -> dict:
    """Xem chi tiet 1 doi tuong: vi tri, kich thuoc, vat lieu, so mat."""
    return goi("object_info", name=name)


@mcp.tool()
def blender_create_box(size_x: float, size_y: float, size_z: float, x: float = 0, y: float = 0, z: float = 0,
                       name: str = "Box", origin: str = "corner", collection: str = "") -> dict:
    """Tao khoi hop theo kich thuoc (met). origin='corner': (x,y,z) la goc duoi; 'center': la tam."""
    return goi("create_box", size_x=size_x, size_y=size_y, size_z=size_z, x=x, y=y, z=z,
               name=name, origin=origin, collection=collection)


@mcp.tool()
def blender_create_wall(x1: float, y1: float, x2: float, y2: float, thickness: float, height: float,
                        z: float = 0, name: str = "Wall", collection: str = "") -> dict:
    """Tao buc tuong tu 2 diem tren mat bang (met), co day va cao. Truc tuong nam o giua day."""
    return goi("create_wall", x1=x1, y1=y1, x2=x2, y2=y2, thickness=thickness, height=height, z=z,
               name=name, collection=collection)


@mcp.tool()
def blender_transform(name: str, location: list[float] | None = None, rotation_deg: list[float] | None = None,
                      scale: list[float] | None = None) -> dict:
    """Doi vi tri (met), goc xoay (do), ti le cua 1 doi tuong."""
    p = {k: v for k, v in dict(location=location, rotation_deg=rotation_deg, scale=scale).items() if v is not None}
    return goi("transform", name=name, **p)


@mcp.tool()
def blender_set_material(name: str, color: list[float] | None = None, roughness: float | None = None,
                         material: str = "") -> dict:
    """Gan vat lieu Principled cho doi tuong. color = [r,g,b] tu 0 den 1."""
    p = {k: v for k, v in dict(color=color, roughness=roughness, material=material or None).items() if v is not None}
    return goi("set_material", name=name, **p)


@mcp.tool()
def blender_delete(names: list[str], confirm: bool = False) -> dict:
    """Xoa doi tuong. Chi dat confirm=True SAU KHI nguoi dung dong y ro rang."""
    return goi("delete", names=names, confirm=confirm)


@mcp.tool()
def blender_screenshot(path: str = "", width: int = 960, height: int = 540) -> dict:
    """Render nhanh 1 anh PNG (Workbench) de kiem tra mo hinh. Khong ghi de file co san."""
    return goi("screenshot", path=path or None, width=width, height=height)


@mcp.tool()
def blender_save_copy(path: str) -> dict:
    """Luu ban sao .blend. Tu choi neu file da ton tai (dat ten moi theo YYMMDD - ten)."""
    return goi("save_copy", path=path)


@mcp.tool()
def blender_run_python(code: str, confirm: bool = False) -> dict:
    """Chay doan Python trong Blender (gan ket qua vao bien result). Can confirm=True tu nguoi dung;
    doan ma co lenh xoa file, subprocess bi chan."""
    return goi("run_python", code=code, confirm=confirm)


if __name__ == "__main__":
    mcp.run()
