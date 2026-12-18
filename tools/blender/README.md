# Dựng mô hình bằng Blender

Thử nghiệm hướng "mô hình trông thật": dựng toà nhà trong Blender theo ảnh chụp và mặt bằng OSM,
dán texture quét thật, nướng bóng góc (AO) và vết ố, xuất `.glb` cho web. Toà làm thử là **Nhà Bát Giác**,
xem tại `demo/nha-bat-giac/` (ảnh so sánh: `so-sanh.jpg`, `mai-va-vet-o.jpg` trong thư mục đó).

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

Dựng nhà mất khoảng 1,5 phút trên CPU 4 nhân, phần lớn là nướng AO và bắn tia tính vết ố
(thêm `--nhanh` để nướng AO ít mẫu khi thử).

## Các tệp

| Tệp | Làm gì |
|---|---|
| `tai_texture.sh` | tải texture, lá cây, bầu trời HDRI từ Poly Haven (CC0) |
| `lam_texture.py` | vẽ các texture kho không có: tường sọc vàng kem, chân tường giả đá, cửa chớp, lan can hoa thị, ngói chỉnh màu, ảnh chùm lá ghép từ lá thật |
| `dung_bat_giac.py` | dựng Nhà Bát Giác từ mặt bằng OSM: tường có lỗ cửa thật, phào chỉ, đá góc, vòm cửa, ban công, lan can mái, mái ngói + sân thượng theo ảnh vệ tinh; nướng AO (kênh R) và vết ố (kênh G); xuất `.glb` + `.json` (tâm nhà trên sa bàn, mặt bằng) |
| `dung_cay.py` | dựng 3 cây + 1 bụi kiểu game (thân ống + thẻ lá), vài trăm tam giác mỗi cây |
| `nen_glb.py` | đổi ảnh PNG trong `.glb` sang JPEG (15 MB → 10 MB) |

## Cách dựng, để làm tiếp các toà khác

- **Mặt bằng** lấy nguyên từ `DULIEU.nhaCVA` (OSM). Mỗi cạnh tường tự chia ô cửa theo chiều dài
  (bước ~3.1 m, cạnh vát ngắn một cửa hẹp), nên đổi mặt bằng là ra nhà mới cùng phong cách.
- **Chi tiết** (cao độ tầng, kiểu cửa, phào) là hằng số đầu tệp, chỉnh theo ảnh từng toà.
- **UV tính theo mét**, nên texture lặp đúng tỷ lệ thật trên mọi mặt.
- **AO nướng vào UV thứ hai** và xuất theo chuẩn glTF (`occlusionTexture`, `texCoord: 1`):
  three.js tự đọc, không cần code riêng.
- **Mái** lấy bố cục từ ảnh vệ tinh (Esri World Imagery, chỉ để tham khảo, không lưu vào repo):
  khối mái chính bắc - nam, cánh mái tây thấp hơn, dải phía nam là sân thượng mái bằng, cánh đông
  bắc có mái riêng. Mỗi khối là một mái chóp trên hình chữ nhật, có độ lùi riêng từng cạnh; chỗ
  các khối chồng nhau tự thành khe mái. Khối phụ đặt thấp hơn vài cm để không z-fighting.
- **Vết ố** nướng vào **kênh G của cùng ảnh AO** (glTF chỉ đọc kênh R, nên không tốn thêm tệp):
  1 = sạch, 0 = bẩn nhất. Gồm vệt nước chảy (bắn tia thẳng lên từ từng điểm trên mặt tường đứng,
  gặp gờ / bậu / ban công thì đậm ngay dưới mép rồi nhạt dần), ẩm chân tường, rêu trên mặt hướng
  lên trời, loang lổ chung. Trang web nhân màu vật liệu với kênh này trong shader
  (`themVetO` trong `demo/nha-bat-giac/index.html`), có thanh kéo "Độ cũ". Mở `.glb` bằng
  công cụ khác thì vết ố không hiện, nhà vẫn đúng như bản sạch.
- Toạ độ: sa bàn x đông / z nam; Blender x đông / y bắc / z lên; glTF tự đổi về y lên.

## Giới hạn hiện tại

- Ảnh vệ tinh chỉ ~0,3 m/điểm ảnh: bố cục mái đúng, nhưng độ dốc và cao độ bờ nóc là ước lượng.
- Mặt bằng OSM có một cánh xoay chéo ở đông bắc; chưa có ảnh mặt đó nên dựng cùng kiểu với phần còn lại.
- Vết ố nằm trên ảnh 2048 px phủ cả nhà (~3-4 cm/điểm ảnh): nhìn sát mặt tường thì vệt hơi mờ.
- Texture để JPEG cho gọn; bản thật nên chuyển sang KTX2 (nhẹ hơn và giải nén trên GPU).
