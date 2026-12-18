# Dựng mô hình bằng Blender

Hướng "mô hình trông thật": dựng toà nhà trong Blender theo ảnh chụp và mặt bằng OSM, dán texture
quét thật, nướng bóng góc (AO) và vết ố, xuất `.glb` cho web.

Đã dựng ba toà, đều đã **ghép vào sa bàn chính** qua `mohinh/truong.glb`:

| Toà | Script | Nguồn tham khảo |
|---|---|---|
| Nhà Bát Giác | `dung_bat_giac.py` | mặt bằng OSM, ảnh vệ tinh Esri cho bố cục mái |
| Nhà truyền thống | `dung_nha_truyen_thong.py` | mặt bằng OSM, ảnh mặt bắc (Người Đô Thị) |
| Hội trường Thăng Long | `dung_hoi_truong.py` | mặt bằng OSM, ảnh mặt sau (Saostar), sơ đồ trường, ảnh vệ tinh cho mái |

Cây trong khuôn viên cũng thay bằng mẫu nhẹ `mohinh/cay.glb` (từ `dung_cay.py`).
Demo riêng Nhà Bát Giác vẫn ở `demo/nha-bat-giac/` (có thanh kéo độ cũ, trời HDRI).

Không cần mở Blender: mọi thứ là script Python chạy bằng gói `bpy` (Blender dạng thư viện).
Mở được kết quả trong Blender thật bằng *File → Import → glTF 2.0*.

## Chạy lại từ đầu

Cần Python 3.13 (đúng phiên bản `bpy` yêu cầu).

```bash
python3.13 -m venv .venv && .venv/bin/pip install bpy==5.3.1 numpy pillow
tools/blender/tai_texture.sh build/tex                       # texture CC0 từ Poly Haven
.venv/bin/python tools/blender/lam_texture.py        build/tex build/tex   # texture vẽ thêm
.venv/bin/python tools/blender/lam_texture_truong.py build/tex             # texture cho 2 toà mới

# từng toà: mỗi lệnh ra .glb + .blend + .json (tâm nhà trên sa bàn)
.venv/bin/python tools/blender/dung_bat_giac.py         build/tex build/nha_bat_giac.glb
.venv/bin/python tools/blender/dung_nha_truyen_thong.py build/tex build/nha_truyen_thong.glb
.venv/bin/python tools/blender/dung_hoi_truong.py       build/tex build/hoi_truong.glb
.venv/bin/python tools/blender/dung_cay.py              build/tex build/cay.glb

# gộp ba toà vào một tệp, đặt đúng vị trí sa bàn, thu ảnh lặp về 512 px, ảnh AO về 1024 px
.venv/bin/python tools/blender/gop_saban.py build/truong.glb \
    build/nha_bat_giac.blend build/nha_truyen_thong.blend build/hoi_truong.blend
.venv/bin/python tools/blender/nen_glb.py build/truong.glb build/truong_nho.glb --toi-da 1024

# lượng tử hoá + nén hình khối (gltfpack 1.3.0, npm: gltfpack); web giải nén bằng
# vendor/meshopt_decoder.js
npx gltfpack@1.3.0 -i build/truong_nho.glb -o mohinh/truong.glb -kn -km -vp 16 -vt 14 -cc
npx gltfpack@1.3.0 -i build/cay.glb        -o mohinh/cay.glb    -kn -km -vp 16 -vt 14 -cc
```

Mỗi toà mất 1,5 đến 4 phút trên CPU 4 nhân, phần lớn là nướng AO và bắn tia tính vết ố
(thêm `--nhanh` để nướng AO ít mẫu khi thử). `-kn -km` giữ tên nút và vật liệu: sa bàn tìm toà
theo tên nút (`NhaBatGiac`, `NhaTruyenThong`, `HoiTruong`), tìm vết ố theo tên vật liệu.

## Các tệp

| Tệp | Làm gì |
|---|---|
| `tai_texture.sh` | tải texture, lá cây, bầu trời HDRI từ Poly Haven (CC0) |
| `lam_texture.py` | vẽ các texture kho không có: tường sọc vàng kem, chân tường giả đá, cửa chớp, lan can hoa thị, ngói chỉnh màu, ảnh chùm lá ghép từ lá thật |
| `chung.py` | phần dùng chung cho các toà mới: bộ dựng mặt có UV theo mét (`Gom`), mặt bằng nắn từ OSM (`MatBang`), mái chóp / mái hồi (`mai_chop_hcn`), vật liệu (`VatLieu`), nướng AO + vết ố (`nuong_ao_vet_o`, có tham số độ bẩn), xuất tệp (`xuat`) |
| `lam_texture_truong.py` | texture cho Nhà truyền thống và Hội trường: tường vàng có rãnh, dải hoa văn, bê tông, gạch hoa gió (lỗ trong suốt), lan can gỗ, cửa pano xanh |
| `dung_bat_giac.py` | dựng Nhà Bát Giác từ mặt bằng OSM: tường có lỗ cửa thật, phào chỉ, đá góc, vòm cửa, ban công, lan can mái, mái ngói + sân thượng theo ảnh vệ tinh; nướng AO (kênh R) và vết ố (kênh G); xuất `.glb` + `.json` (tâm nhà trên sa bàn, mặt bằng). Viết trước `chung.py` nên tự chứa mọi hàm |
| `dung_nha_truyen_thong.py` | Nhà truyền thống: hai tầng tường vàng, dải hoa văn giữa tầng, gian giữa nhô ra có mái hồi và vòm gỗ, cửa chớp xanh mở hé, cửa chính có trụ và trán tường, mái ngói chóp, ống khói, con sơn gỗ dưới diềm |
| `dung_hoi_truong.py` | Hội trường Thăng Long: khối hội trường mái ngói hai mái, hành lang hai tầng bao ba mặt với cột tròn, lan can gỗ, tấm hoa gió; mặt tiền phía đông bảy gian có hiên cột, cửa xanh, huy hiệu ở gian giữa |
| `dung_cay.py` | dựng 3 cây + 1 bụi kiểu game (thân ống + thẻ lá), vài trăm tam giác mỗi cây |
| `gop_saban.py` | gộp nhiều `.blend` thành một `.glb`, đặt mỗi toà vào tâm sa bàn ghi trong `.json` cạnh nó, dùng chung ảnh trùng, thu nhỏ ảnh |
| `nen_glb.py` | đổi ảnh PNG không cần trong suốt sang JPEG; `--toi-da N` thu ảnh lớn hơn N px |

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
  (`themVetO` trong `js/app.js` và `demo/nha-bat-giac/index.html`). Trên sa bàn chính chỉnh độ cũ
  ở `DULIEU.moHinh3D.doCu` (cả trường) và `doCuRieng` (từng toà) trong `js/cauhinh.js`. Mở `.glb`
  bằng công cụ khác thì vết ố không hiện, nhà vẫn đúng như bản sạch.
- Toạ độ: sa bàn x đông / z nam; Blender x đông / y bắc / z lên; glTF tự đổi về y lên.

## Giới hạn hiện tại

- **Mặt tiền Hội trường (phía đông) dựng theo mô tả, chưa có ảnh chụp thẳng**: số gian, hiên cột,
  huy hiệu là ước lượng. Mặt sau và mái thì theo ảnh. Theo dự án cải tạo khởi công 8/2025, hội
  trường cũ sẽ bị phá để xây hội trường mới; Nhà truyền thống giữ nguyên.
- Ảnh vệ tinh chỉ ~0,3 m/điểm ảnh: bố cục mái đúng, nhưng độ dốc và cao độ bờ nóc là ước lượng.
- Mặt bằng OSM có một cánh xoay chéo ở đông bắc; chưa có ảnh mặt đó nên dựng cùng kiểu với phần còn lại.
- Vết ố nằm trên ảnh 2048 px phủ cả nhà (~3-4 cm/điểm ảnh): nhìn sát mặt tường thì vệt hơi mờ.
- Texture để JPEG cho gọn; bản thật nên chuyển sang KTX2 (nhẹ hơn và giải nén trên GPU).
