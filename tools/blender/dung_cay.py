"""Dựng cây kiểu game cho sa bàn: thân + cành là ống thon, tán là các "thẻ lá"
(tấm phẳng dán ảnh chùm lá thật, nền trong suốt). Mỗi cây vài trăm tam giác,
nên rải cả trăm cây vẫn nhẹ.

Chạy:  python dung_cay.py <thư mục texture> <tệp .glb ra>

Pháp tuyến của thẻ lá được bẻ theo hình cầu quanh tâm tán: cả tán sáng tối như
một khối tròn thay vì lấp loá từng tấm, đây là mẹo chính để cây thẻ trông "đặc".
Xuất ra 4 đối tượng đặt ở gốc toạ độ: Cay1, Cay2, Cay3 (cây lớn), Bui1 (bụi).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Quaternion

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUT = ARGV[0], ARGV[1]


def ong(v, f, uv, duong, r0, r1, canh=7):
    """Ống thon dọc theo đường gấp khúc `duong` (list Vector), bán kính r0 -> r1."""
    n = len(duong)
    dai = [0.0]
    for a, b in zip(duong, duong[1:]):
        dai.append(dai[-1] + (b - a).length)
    vong_truoc = None
    for k, p in enumerate(duong):
        d = (duong[min(k + 1, n - 1)] - duong[max(k - 1, 0)]).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        r = r0 + (r1 - r0) * dai[k] / dai[-1]
        vong = []
        for j in range(canh + 1):
            t = 2 * math.pi * j / canh
            v.append(p + (a * math.cos(t) + b * math.sin(t)) * r)
            vong.append((len(v) - 1, (j / canh * 2 * math.pi * max(r, 0.05) / 0.8, dai[k] / 0.8)))
        if vong_truoc:
            for j in range(canh):
                i0, i1 = vong_truoc[j], vong_truoc[j + 1]
                i2, i3 = vong[j + 1], vong[j]
                f.append([i0[0], i1[0], i2[0], i3[0]])
                uv.append([i0[1], i1[1], i2[1], i3[1]])
        vong_truoc = vong


def cay(ten, hat, cao, ban_kinh_than, tan, so_the, co_the, co_than=True):
    """tan = (tâm z, bán kính ngang, bán kính đứng)."""
    R = random.Random(hat)
    vt, ft, uvt = [], [], []           # thân
    vl, fl, uvl, nl = [], [], [], []   # lá + pháp tuyến bẻ cong
    tz, rx, rz = tan
    tam = Vector((0, 0, tz))
    if co_than:
        # thân hơi cong, chạy lên tới giữa tán
        duong = [Vector((0, 0, 0))]
        nghieng = Vector((R.uniform(-.15, .15), R.uniform(-.15, .15), 1)).normalized()
        for k in range(1, 6):
            q = duong[-1] + nghieng * (tz * 0.82 / 5)
            q += Vector((R.uniform(-.12, .12), R.uniform(-.12, .12), 0))
            duong.append(q)
        ong(vt, ft, uvt, duong, ban_kinh_than, ban_kinh_than * 0.45, canh=9)
        goc_canh = duong[3]
        # các cành chính toả lên tán
        so_canh = R.randint(5, 7)
        for c in range(so_canh):
            g = 2 * math.pi * (c + R.uniform(-.3, .3)) / so_canh
            dich = Vector((math.cos(g) * rx * R.uniform(.55, .85), math.sin(g) * rx * R.uniform(.55, .85),
                           tz + R.uniform(-.2, .5) * rz))
            d0 = duong[R.randint(2, 4)]
            giua = d0.lerp(dich, .5) + Vector((0, 0, R.uniform(.3, 1.0)))
            ong(vt, ft, uvt, [d0, giua, dich], ban_kinh_than * .45, .04, canh=6)
    # thẻ lá: dày ở vỏ tán, thưa ở lõi
    for k in range(so_the):
        while True:
            p = Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1)))
            if p.length <= 1:
                break
        p = p.normalized() * (p.length ** 0.45)
        p = Vector((p.x * rx, p.y * rx, p.z * rz)) + tam
        ra = (p - tam).normalized()
        # mặt thẻ hướng ra ngoài + ngẫu nhiên, cạnh trên của ảnh hướng lên trời
        nm = (ra + Vector((R.uniform(-.7, .7), R.uniform(-.7, .7), R.uniform(-.4, .4)))).normalized()
        len_ = Vector((0, 0, 1))
        a = len_.cross(nm)
        if a.length < 1e-3:
            a = Vector((1, 0, 0))
        a.normalize()
        b = nm.cross(a).normalized()
        q = Quaternion(nm, R.uniform(-.6, .6))
        a, b = q @ a, q @ b
        s = co_the * R.uniform(.75, 1.25)
        o = R.randint(0, 3)
        u0, v0 = (o % 2) * .5, (o // 2) * .5
        goc4 = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        i0 = len(vl)
        for sx, sy in goc4:
            vt_ = p + a * sx * s / 2 + b * sy * s / 2
            vl.append(vt_)
            # pháp tuyến: 70% hình cầu quanh tâm tán, 30% của chính tấm
            cau = Vector(((vt_.x) / rx, (vt_.y) / rx, (vt_.z - tz) / rz)).normalized()
            nl.append((cau * .7 + nm * .3).normalized())
        fl.append([i0, i0 + 1, i0 + 2, i0 + 3])
        # ảnh trong atlas: hàng 0 ảnh ở trên -> v đảo
        uvl.append([(u0 + (sx + 1) / 4, 1 - (v0 + (1 - (sy + 1) / 2) * .5)) for sx, sy in goc4])

    me = bpy.data.meshes.new(ten)
    nv = len(vt)
    me.from_pydata([tuple(x) for x in vt + vl], [], ft + [[i + nv for i in f] for f in fl])
    me.update()
    lu = me.uv_layers.new(name='UVMap')
    tat_ca_uv = uvt + uvl
    for poly, uvs in zip(me.polygons, tat_ca_uv):
        poly.material_index = 0 if poly.index < len(ft) else 1
        for li, u in zip(poly.loop_indices, uvs):
            lu.data[li].uv = u
    # pháp tuyến: thân mượt, lá bẻ cong
    custom = []
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            if vi >= nv:
                custom.append(tuple(nl[vi - nv]))
            else:
                p = Vector(me.vertices[vi].co)
                custom.append(tuple(poly.normal))
    for p in me.polygons:
        p.use_smooth = True
    me.normals_split_custom_set(custom)
    ob = bpy.data.objects.new(ten, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(VO)
    ob.data.materials.append(LA)
    return ob


bpy.ops.wm.read_factory_settings(use_empty=True)


def vat_lieu(ten, mau, nor=None, alpha=False, rough=0.85):
    m = bpy.data.materials.new(ten)
    nt = m.node_tree
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = rough
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(TEX, mau), check_existing=True)
    nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
    if alpha:
        r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
        nt.links.new(t.outputs['Alpha'], r.inputs[0]); nt.links.new(r.outputs[0], bs.inputs['Alpha'])
        m.use_backface_culling = False
    if nor:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = bpy.data.images.load(os.path.join(TEX, nor), check_existing=True)
        tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    return m


VO = vat_lieu('VoCay', 'vo_cay_diff.jpg', 'vo_cay_nor_gl.jpg')
LA = vat_lieu('La', 'la_chum.png', alpha=True, rough=0.7)

cay('Cay1', 11, 12, 0.32, (8.6, 5.2, 3.6), 120, 2.6)
cay('Cay2', 23, 10, 0.26, (7.2, 4.2, 3.2), 95, 2.3)
cay('Cay3', 37, 14, 0.36, (10.0, 6.0, 4.2), 150, 2.8)
cay('Bui1', 5, 1.2, 0.0, (0.75, 0.95, 0.65), 22, 0.95, co_than=False)

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO',
                          export_yup=True, export_normals=True)
print('đã xuất', OUT)
