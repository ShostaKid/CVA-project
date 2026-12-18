# Dựng mô hình bằng Blender

Thử nghiệm hướng "mô hình trông thật": dựng toà nhà trong Blender theo ảnh chụp và mặt bằng OSM,
dán texture quét thật, nướng bóng góc (AO), xuất `.glb` cho web. Toà làm thử là **Nhà Bát Giác**,
xem tại `demo/nha-bat-giac/` (ảnh so sánh: `demo/nha-bat-giac/so-sanh.jpg`).

Không cần mở Blender: mọi thứ là script Python chạy bằng gói `bpy` (Blender dạng thư viện).
Mở được kết quả trong Blender thật bằng *File → Import → glTF 2.0*.

## Chạy lại từ đầu

Cần Python 3.13 (đúng phiên bản `bpy` yêu cầu).

```bash
python3.13 -m venv .venv && .venv/bin/pip install bpy==5.3.1 numpy pillow
tools/blender/tai_texture.sh build/tex                       # texture CC0 từ Poly Haven
.venv/bin/python tools/blender/lam_texture.py build/tex build/tex   # texture vẽ thêm
.venv/bin/python tools/blender/dung_bat_giac.py build/tex build/nha_bat_giac.glb
.venv/bin/python tools/blender/dung_cay.py      build/tex build/cay.glb
.venv/bin/python tools/blender/nen_glb.py build/nha_bat_giac.glb demo/nha-bat-giac/nha_bat_giac.glb
cp build/cay.glb build/nha_bat_giac.json demo/nha-bat-giac/
```

Dựng nhà mất khoảng 1 phút trên CPU 4 nhân, phần lớn là nướng AO (thêm `--nhanh` để thử nhanh).

## Các tệp

| Tệp | Làm gì |
|---|---|
| `tai_texture.sh` | tải texture, lá cây, bầu trời HDRI từ Poly Haven (CC0) |
| `lam_texture.py` | vẽ các texture kho không có: tường sọc vàng kem, chân tường giả đá, cửa chớp, lan can hoa thị, ngói chỉnh màu, ảnh chùm lá ghép từ lá thật |
| `dung_bat_giac.py` | dựng Nhà Bát Giác từ mặt bằng OSM: tường có lỗ cửa thật, phào chỉ, đá góc, vòm cửa, ban công, lan can mái, mái ngói; nướng AO; xuất `.glb` + `.json` (tâm nhà trên sa bàn, mặt bằng) |
| `dung_cay.py` | dựng 3 cây + 1 bụi kiểu game (thân ống + thẻ lá), vài trăm tam giác mỗi cây |
| `nen_glb.py` | đổi ảnh PNG trong `.glb` sang JPEG (15 MB → 10 MB) |

## Cách dựng, để làm tiếp các toà khác

- **Mặt bằng** lấy nguyên từ `DULIEU.nhaCVA` (OSM). Mỗi cạnh tường tự chia ô cửa theo chiều dài
  (bước ~3.1 m, cạnh vát ngắn một cửa hẹp), nên đổi mặt bằng là ra nhà mới cùng phong cách.
- **Chi tiết** (cao độ tầng, kiểu cửa, phào) là hằng số đầu tệp, chỉnh theo ảnh từng toà.
- **UV tính theo mét**, nên texture lặp đúng tỷ lệ thật trên mọi mặt.
- **AO nướng vào UV thứ hai** và xuất theo chuẩn glTF (`occlusionTexture`, `texCoord: 1`):
  three.js tự đọc, không cần code riêng.
- Toạ độ: sa bàn x đông / z nam; Blender x đông / y bắc / z lên; glTF tự đổi về y lên.

## Giới hạn hiện tại

- Mái là các khối mái chóp đặt chồng lên nhau theo mặt bằng, chưa phải hình mái thật của nhà.
- Mặt bằng OSM có một cánh xoay chéo ở đông bắc; chưa có ảnh mặt đó nên dựng cùng kiểu với phần còn lại.
- Chưa có vết ố, rêu, vệt nước chảy dưới bậu cửa: thêm được bằng một lớp texture "bẩn" nướng riêng.
- Texture để JPEG cho gọn; bản thật nên chuyển sang KTX2 (nhẹ hơn và giải nén trên GPU).
