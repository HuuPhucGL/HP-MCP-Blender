# HP MCP Blender

Máy chủ MCP cho phép Claude (Claude Desktop, Claude Code) điều khiển **Blender** đang mở: tạo khối, tường theo tọa độ mét, gán vật liệu, đổi vị trí, chụp ảnh kiểm tra, lưu bản sao. Viết cho việc dựng mô hình nhà ở, kiến trúc.

Tác giả: **Nguyễn Hữu Phúc** · [CadHayVN.com](https://cadhayvn.com) · Zalo 052.889.7979. Giấy phép MIT. Mã này tự viết, không sao chép từ dự án khác.

## Cách hoạt động

```
Claude  ⇄  server.py (MCP)  ⇄  cổng 127.0.0.1:9877  ⇄  add-on trong Blender
```

Add-on chỉ nghe ở `127.0.0.1` (máy của bạn), người khác trong mạng không kết nối được.

## Chốt an toàn

- Xóa đối tượng: bắt buộc `confirm=True` (chỉ đặt sau khi người dùng đồng ý).
- Chạy Python tùy ý: bắt buộc `confirm=True`; chặn đoạn có `os.remove`, `shutil.rmtree`, `subprocess`, `os.system`...
- Lưu file: không ghi đè file có sẵn; báo lỗi và gợi ý đổi tên `YYMMDD - tên`.
- Ảnh chụp: không ghi đè ảnh có sẵn.

> Chốt chặn trên chỉ ngăn nhầm lẫn, không phải môi trường cách ly. Hãy làm việc trên bản sao `.blend`.

## Công cụ (12)

| Công cụ | Việc |
|---|---|
| `blender_ping` | Kiểm tra kết nối, phiên bản Blender |
| `blender_scene_info` | Thông tin cảnh |
| `blender_list_objects` / `blender_object_info` | Liệt kê, xem chi tiết đối tượng (đơn vị mét) |
| `blender_create_box` | Khối hộp theo kích thước, gốc hoặc tâm |
| `blender_create_wall` | Tường từ 2 điểm mặt bằng, dày, cao |
| `blender_transform` | Đổi vị trí, xoay, tỷ lệ |
| `blender_set_material` | Vật liệu Principled (màu, độ nhám) |
| `blender_delete` | Xóa (cần xác nhận) |
| `blender_screenshot` | Render nhanh PNG để kiểm tra, tự căn khung camera |
| `blender_save_copy` | Lưu bản sao `.blend`, không ghi đè |
| `blender_run_python` | Python tùy ý (cần xác nhận) |

## Cài đặt

Yêu cầu: Windows 10/11, Blender 3.6 trở lên (đã chạy thử Blender 4.5.9 LTS), Python 3.10+, [uv](https://docs.astral.sh/uv/) và Git.

```powershell
git clone https://github.com/HuuPhucGL/HP-MCP-Blender.git C:\HP-MCP-Blender
cd C:\HP-MCP-Blender
uv venv
uv pip install "mcp>=1.2"
```

**1. Add-on trong Blender:** `Edit > Preferences > Add-ons > Install from Disk`, chọn `blender_addon\hp_blender_mcp.py`, tick bật. Cửa sổ lệnh (Window > Toggle System Console) báo `HP MCP Blender: da bat ket noi`.

**2. Khai báo MCP** (file `.mcp.json` của dự án, hoặc Claude Desktop):

```json
{
  "mcpServers": {
    "hp-blender": {
      "command": "C:\\HP-MCP-Blender\\.venv\\Scripts\\python.exe",
      "args": ["C:\\HP-MCP-Blender\\server.py"]
    }
  }
}
```

**3.** Mở phiên Claude mới, nhờ Claude gọi `blender_ping`.

## Ví dụ

> "Dựng phòng 6 m × 4 m, tường dày 0,2 m cao 3 m, sàn dày 0,2 m, màu be, rồi chụp ảnh kiểm tra."

Claude gọi `blender_create_wall` bốn lần, `blender_create_box`, `blender_set_material`, `blender_screenshot`.

## Kiểm thử

Đã chạy thật trên Blender 4.5.9 LTS ở chế độ nền (không giao diện): ping, tạo tường/hộp (kích thước và vị trí đo đúng), vật liệu, liệt kê, chặn xóa và chạy Python khi thiếu xác nhận, chặn lệnh nguy hiểm, chụp ảnh, lưu bản sao, từ chối ghi đè. Chưa chạy thử bản có giao diện đồ họa của Blender và chưa thử bản Blender khác.

## Lưu ý

- Đơn vị: mét (đơn vị mặc định của Blender). Nếu cảnh dùng đơn vị khác, kiểm tra trước.
- AI có thể sai. Mô hình dùng để thiết kế, trình bày; kết cấu, an toàn công trình phải do người có chứng chỉ kiểm tra.
- Blender là nhãn hiệu của Blender Foundation; dự án này không liên kết với tổ chức đó.

## English

HP MCP Blender lets Claude control Blender via MCP: create boxes and walls in metres, set materials, transform objects, render a quick check image, save copies. Local-only socket (127.0.0.1:9877); delete and arbitrary Python need explicit confirmation; no file overwrite. MIT licence. Tested on Blender 4.5.9 LTS in background mode only.
