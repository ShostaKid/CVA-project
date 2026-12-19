"""Nén ảnh bên trong một tệp .glb: ảnh PNG không cần trong suốt đổi sang JPEG.

Bộ xuất glTF của Blender gói kênh nhám và AO thành PNG (nặng gấp 3-4 lần JPEG).
Chạy:  python nen_glb.py vao.glb ra.glb [chất lượng=85] [--toi-da 512]
  --toi-da N   thu mọi ảnh lớn hơn N px về N px (cạnh dài), cả ảnh trong suốt.
"""
import sys, json, struct, io
from PIL import Image

ts = sys.argv[1:]
toi_da = None
if '--toi-da' in ts:
    k = ts.index('--toi-da'); toi_da = int(ts[k + 1]); del ts[k:k + 2]
vao, ra = ts[0], ts[1]
q = int(ts[2]) if len(ts) > 2 else 85
b = open(vao, 'rb').read()
jl = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + jl])
bin_ = b[20 + jl + 8:]
bv = j['bufferViews']
anh_bv = {im['bufferView']: im for im in j.get('images', []) if 'bufferView' in im}
moi, lech = bytearray(), {}
for i, v in enumerate(bv):
    du = bin_[v.get('byteOffset', 0): v.get('byteOffset', 0) + v['byteLength']]
    im = anh_bv.get(i)
    if im is not None and toi_da:
        anh = Image.open(io.BytesIO(du))
        if max(anh.size) > toi_da:
            k = toi_da / max(anh.size)
            co = (max(1, round(anh.size[0] * k)), max(1, round(anh.size[1] * k)))
            if anh.mode in ('RGBA', 'LA'):
                # thu TỪNG KÊNH riêng: resize RGBA của PIL nhân trước độ trong, nên
                # điểm trong suốt hẳn bị đặt về màu đen, xoá mất phần màu đã loang
                # ra (lam_texture.py) và mipmap trên web lại có viền đen quanh lá
                anh = Image.merge(anh.mode, [c.resize(co, Image.LANCZOS) for c in anh.split()])
            else:
                anh = anh.resize(co, Image.LANCZOS)
            o = io.BytesIO()
            if im.get('mimeType') == 'image/png':
                anh.save(o, 'PNG', optimize=True)
            else:
                anh.convert('RGB').save(o, 'JPEG', quality=q, optimize=True)
            print(f"  {im.get('name')}: thu về {anh.size}, {len(du) // 1024} -> {o.tell() // 1024} KB")
            du = o.getvalue()
    if im is not None and im.get('mimeType') == 'image/png':
        anh = Image.open(io.BytesIO(du))
        trong_suot = anh.mode in ('RGBA', 'LA') and anh.getchannel('A').getextrema()[0] < 250
        if not trong_suot:
            o = io.BytesIO()
            anh.convert('L' if anh.mode in ('L', 'I', 'I;16', 'LA') else 'RGB').save(o, 'JPEG', quality=q, optimize=True)
            print(f"  {im.get('name')}: {len(du) // 1024} KB PNG -> {o.tell() // 1024} KB JPEG")
            du = o.getvalue(); im['mimeType'] = 'image/jpeg'
    while len(moi) % 4:
        moi.append(0)
    v['byteOffset'] = len(moi); v['byteLength'] = len(du)
    moi += du
while len(moi) % 4:
    moi.append(0)
j['buffers'][0]['byteLength'] = len(moi)
js = json.dumps(j, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(moi))
out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(moi), 0x004E4942) + bytes(moi)
open(ra, 'wb').write(out)
print(f'{vao}: {len(b) // 1024} KB -> {ra}: {len(out) // 1024} KB')
