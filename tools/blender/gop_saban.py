"""Gộp các toà đã dựng thành MỘT tệp .glb nhẹ cho sa bàn chính.

Chạy:  python gop_saban.py <tệp .glb ra> <a.blend> <b.blend> ...
Mỗi .blend là tệp do dung_*.py lưu cạnh .glb (kèm .json cùng tên chứa tâm sa bàn).

  · đặt mỗi toà đúng vị trí: nút glTF mang toạ độ sa bàn thật (x, 0, z), web khỏi
    phải tính lại;
  · ảnh trùng tệp nguồn (vôi trắng, ngói, cửa chớp...) chỉ giữ một bản;
  · thu nhỏ ảnh: texture lặp còn 512 px, ảnh AO + vết ố còn 1024 px. Nhìn sa
    bàn từ xa không thấy khác, tệp nhẹ đi cỡ năm lần.
"""
import bpy, json, os, sys

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, NGUON = ARGV[0], ARGV[1:]
CO_LAP, CO_AO = 512, 1024

bpy.ops.wm.read_factory_settings(use_empty=True)
for f in NGUON:
    with bpy.data.libraries.load(f, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    meta = json.load(open(os.path.splitext(f)[0] + '.json', encoding='utf-8'))
    for ob in dst.objects:
        if ob is None or ob.type != 'MESH':
            continue
        bpy.context.scene.collection.objects.link(ob)
        tx, tz = meta['tam_saban']
        ob.location = (tx, -tz, 0.0)          # Blender y = -z sa bàn
        print('nạp', ob.name, 'tại', (round(tx, 2), round(tz, 2)))

# ảnh trùng tệp nguồn -> dùng chung một bản
goc = {}
for im in list(bpy.data.images):
    k = bpy.path.abspath(im.filepath) if im.filepath else None
    if not k:
        continue
    k = os.path.normpath(k)
    if k in goc:
        im.user_remap(goc[k])
        bpy.data.images.remove(im)
    else:
        goc[k] = im
# thu nhỏ
for im in bpy.data.images:
    if im.size[0] == 0:
        continue
    co = CO_AO if im.name.startswith('AO') else CO_LAP
    if max(im.size) > co:
        w, h = im.size
        k = co / max(w, h)
        im.scale(max(1, int(w * k)), max(1, int(h * k)))
        print('thu nhỏ', im.name, (w, h), '->', tuple(im.size))

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO',
                          export_jpeg_quality=80, export_yup=True, export_apply=False)
print('đã xuất', OUT, os.path.getsize(OUT) // 1024, 'KB')
