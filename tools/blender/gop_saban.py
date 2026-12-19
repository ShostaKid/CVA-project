"""Gộp các toà đã dựng thành MỘT tệp .glb nhẹ cho sa bàn chính.

Chạy:  python gop_saban.py <tệp .glb ra> <a.blend> <b.blend> ...
Mỗi .blend là tệp do dung_*.py lưu cạnh .glb (kèm .json cùng tên chứa tâm sa bàn).

  · đặt mỗi toà đúng vị trí: nút glTF mang toạ độ sa bàn thật (x, 0, z), web khỏi
    phải tính lại; extras "tam" = tâm toà trên sa bàn, web dùng để biết nút nào
    thay toà nào (gltfpack cần -ke để giữ extras);
  · ảnh trùng tệp nguồn (vôi trắng, ngói, cửa chớp...) chỉ giữ một bản;
  · thu nhỏ ảnh: texture lặp còn 512 px, ảnh AO + vết ố còn 1024 px (toà dựng
    bằng bộ chung: 512 px). Nhìn sa
    bàn từ xa không thấy khác, tệp nhẹ đi cỡ năm lần.
"""
import bpy, json, os, sys

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, NGUON = ARGV[0], ARGV[1:]
CO_LAP, CO_AO, CO_AO_CHUNG = 512, 1024, 512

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
        ob['tam'] = [round(tx, 2), round(tz, 2)]   # ra glTF extras: web khớp toà theo tâm
        print('nạp', ob.name, 'tại', (round(tx, 2), round(tz, 2)))

# bỏ ảnh độ nhám: sa bàn không có ảnh môi trường để phản chiếu nên độ nhám gần như
# vô hình, mà bộ xuất glTF lại GỘP ảnh nhám với ảnh AO khi hai ảnh cùng cỡ (thành
# một ảnh ORM): kênh G chứa vết ố bị ghi đè bằng độ nhám. Bỏ đi là hết gộp, tệp nhẹ hơn.
for m in bpy.data.materials:
    if not m.node_tree:
        continue
    bs = m.node_tree.nodes.get('Principled BSDF')
    if not bs:
        continue
    for lk in list(bs.inputs['Roughness'].links):
        m.node_tree.links.remove(lk)
    bs.inputs['Roughness'].default_value = 0.85
for im in list(bpy.data.images):
    if im.users == 0:
        bpy.data.images.remove(im)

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
    co = CO_LAP
    if im.name.startswith('AO'):
        # toà dựng bằng bộ chung (AO_Nha_*, AO_Phu_*): 512 px là đủ ở cỡ sa bàn, nhẹ
        # bộ nhớ đồ hoạ cho máy yếu; ba toà dựng riêng giữ 1024 px để nhìn gần
        co = CO_AO_CHUNG if im.name.startswith(('AO_Nha_', 'AO_Phu_')) else CO_AO
    if max(im.size) > co:
        w, h = im.size
        k = co / max(w, h)
        im.scale(max(1, int(w * k)), max(1, int(h * k)))
        print('thu nhỏ', im.name, (w, h), '->', tuple(im.size))

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO',
                          export_jpeg_quality=80, export_yup=True, export_apply=False,
                          export_extras=True)
print('đã xuất', OUT, os.path.getsize(OUT) // 1024, 'KB')
