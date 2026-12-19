"""Phần dùng chung để dựng các toà nhà trường bằng Blender (gói bpy của PyPI).

Mỗi script dựng một toà (dung_nha_truyen_thong.py, dung_hoi_truong.py) làm 4 việc:
  1. khai mặt bằng OSM  -> MatBang (dời về quanh gốc, ép ngược chiều kim đồng hồ)
  2. đắp hình khối      -> Gom (gom mọi mặt theo vật liệu, UV tính theo mét)
  3. tạo vật liệu       -> VatLieu.tao(...)
  4. nướng + xuất       -> nuong_ao_vet_o(...), xuat(...)

Toạ độ: sa bàn x đông, z nam; Blender x đông, y bắc (y = -z), z lên. glTF xuất
ra lại thành (x, cao, z) quanh gốc; tâm thật ghi vào .json để web đặt đúng chỗ.

nha_bat_giac.py viết trước khi có tệp này nên còn giữ bản riêng của các hàm.
"""
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ── HÌNH HỌC ─────────────────────────────────────────────────────────────
def phap(pts):
    """Pháp tuyến (Newell) của đa giác 3D."""
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


def chieu_hop(pts, o):
    n = phap(pts)
    if abs(n.z) > 0.7:                                 # mặt nằm: chiếu xuống
        return [(p.x / o, p.y / o) for p in pts]
    t = Vector((-n.y, n.x, 0)).normalized()            # mặt đứng: u dọc tường, v = độ cao
    return [(p.dot(t) / o, p.z / o) for p in pts]


class Gom:
    """Gom mặt theo vật liệu. vl: {tên vật liệu: cỡ ô texture (mét) hoặc None}."""

    def __init__(self, vl):
        self.VL = vl
        self.TEN = list(vl)
        self.v, self.f, self.uv, self.m = [], [], [], []

    def mat(self, vl, pts, uv=None):
        pts = [Vector(p) for p in pts]
        if len(pts) < 3:
            return
        if uv is None:
            uv = chieu_hop(pts, self.VL[vl] or 1.0)
        i0 = len(self.v)
        self.v += pts
        self.f.append(list(range(i0, i0 + len(pts))))
        self.uv.append(uv)
        self.m.append(self.TEN.index(vl))

    def mat_huong(self, vl, pts, huong, uv=None):
        """Như mat() nhưng tự đảo thứ tự đỉnh cho pháp tuyến cùng phía `huong`."""
        pts = [Vector(p) for p in pts]
        if phap(pts).dot(huong) < 0:
            pts = pts[::-1]
            if uv is not None:
                uv = uv[::-1]
        self.mat(vl, pts, uv)

    def tu_giac(self, vl, a, b, c, d, uv=None):
        self.mat(vl, [a, b, c, d], uv)

    # ── khối cơ bản ──
    def hop(self, vl, c, ux, h, z0, rx, ry, day=False, tren=True):
        """Hộp tâm đáy c (2D), trục ux, nửa cạnh rx dọc ux, ry vuông góc, cao h từ z0."""
        ux = Vector(ux).normalized()
        uy = Vector((-ux.y, ux.x))
        c = Vector((c[0], c[1]))
        g = [c + ux * sx * rx + uy * sy * ry for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        lo = [Vector((p.x, p.y, z0)) for p in g]
        hi = [Vector((p.x, p.y, z0 + h)) for p in g]
        if tren:
            self.mat(vl, hi)
        if day:
            self.mat(vl, lo[::-1])
        for k in range(4):
            self.tu_giac(vl, lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])

    def hop_canh(self, vl, c, u0, u1, ra0, ra1, z0, z1, day=False, tren=True):
        """Hộp trong hệ cạnh c: u0..u1 dọc cạnh, ra0..ra1 ra ngoài, z0..z1."""
        m = c.a + c.d * (u0 + u1) / 2 + c.n * (ra0 + ra1) / 2
        self.hop(vl, m, c.d, z1 - z0, z0, abs(u1 - u0) / 2, abs(ra1 - ra0) / 2, day, tren)

    def tam_canh(self, vl, c, u0, u1, ra, z0, z1, uv=None):
        """Tấm phẳng mặt hướng ra ngoài cạnh c, đặt ở khoảng cách ra."""
        self.mat(vl, [c.W(u0, ra, z0), c.W(u1, ra, z0), c.W(u1, ra, z1), c.W(u0, ra, z1)], uv)

    def lang_tru(self, vl, c, poly2, ra0, ra1):
        """Đùn đa giác 2D (u, z) trên mặt tường cạnh c, từ ra0 ra tới ra1."""
        tr = [c.W(u, ra1, z) for u, z in poly2]
        sa = [c.W(u, ra0, z) for u, z in poly2]
        self.mat_huong(vl, tr, Vector((c.n.x, c.n.y, 0)))
        k = len(poly2)
        tam = sum(tr, Vector()) / k
        for i in range(k):
            q = [sa[i], sa[(i + 1) % k], tr[(i + 1) % k], tr[i]]
            mid = sum(q, Vector()) / 4
            self.mat_huong(vl, q, mid - tam)

    def tron_xoay(self, vl, c2, z0, hoso, doan=14, nap=True):
        """Vật tròn xoay quanh trục đứng: hoso = [(bán kính, z tương đối)] từ dưới lên."""
        vong = []
        for r, z in hoso:
            vong.append([Vector((c2[0] + r * math.cos(2 * math.pi * k / doan),
                                 c2[1] + r * math.sin(2 * math.pi * k / doan), z0 + z))
                         for k in range(doan)])
        for a, b in zip(vong, vong[1:]):
            for k in range(doan):
                self.tu_giac(vl, a[k], a[(k + 1) % doan], b[(k + 1) % doan], b[k])
        if nap and hoso[-1][0] > 1e-4:
            self.mat(vl, vong[-1])

    def ong(self, vl, p, q, r, doan=8):
        """Ống tròn thẳng từ p tới q (3D), bán kính r, không nắp."""
        d = (q - p)
        if d.length < 1e-4:
            return
        d.normalize()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        b = d.cross(a)
        for k in range(doan):
            g0, g1 = 2 * math.pi * k / doan, 2 * math.pi * (k + 1) / doan
            o0 = (a * math.cos(g0) + b * math.sin(g0)) * r
            o1 = (a * math.cos(g1) + b * math.sin(g1)) * r
            self.mat_huong(vl, [p + o0, p + o1, q + o1, q + o0], o0 + o1)

    def ngoi_noc(self, p, q, r=0.12, vl='boMai', doan=6):
        """Ngói bò (nửa ống) phủ dọc bờ nóc / bờ chảy từ p tới q."""
        d = (q - p)
        if d.length < 0.05:
            return
        d.normalize()
        w = d.cross(Vector((0, 0, 1)))
        w = w.normalized() if w.length > 1e-4 else Vector((1, 0, 0))
        len_ = w.cross(d).normalized()
        if len_.z < 0:
            len_ = -len_
        vong = [w * math.cos(math.pi * k / doan) * r + len_ * (math.sin(math.pi * k / doan) * r * 0.8 + 0.03)
                for k in range(doan + 1)]
        for k in range(doan):
            quad = [p + vong[k], q + vong[k], q + vong[k + 1], p + vong[k + 1]]
            self.mat_huong(vl, quad, vong[k] + vong[k + 1])

    def mai_ngoi(self, m, vl='ngoi', o=2.0):
        """Một mặt mái phẳng; UV chạy dọc mái hiên và lên theo sườn dốc (ngói thẳng hàng)."""
        m = [p for k, p in enumerate(m) if (p - m[k - 1]).length > 1e-4]
        if len(m) < 3:
            return
        if phap(m).z < 0:
            m = m[::-1]
        n = phap(m)
        t = Vector((-n.y, n.x, 0)).normalized()
        sd = n.cross(t)
        self.mat(vl, m, uv=[(p.dot(t) / o, p.dot(sd) / o) for p in m])


class Canh:
    """Hệ toạ độ cục bộ của một cạnh tường: u dọc cạnh, ra = ra ngoài, z lên."""

    def __init__(self, a, b, i=0):
        self.a, self.b = Vector(a), Vector(b)
        d = self.b - self.a
        self.L = d.length
        self.d = d / self.L
        self.n = Vector((self.d.y, -self.d.x))         # pháp tuyến ngoài (đa giác ngược kim)
        self.i = i

    def W(self, u, ra, z):
        q = self.a + self.d * u + self.n * ra
        return Vector((q.x, q.y, z))

    def P2(self, u, ra):
        return self.a + self.d * u + self.n * ra


class MatBang:
    """Mặt bằng OSM (toạ độ sa bàn) -> đa giác Blender quanh gốc, ngược chiều kim đồng hồ."""

    def __init__(self, mb_saban, tam=None):
        P = [(p[0], -p[1]) for p in mb_saban]
        A2 = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) / 2
        if A2 < 0:
            P.reverse()
        A2 = abs(A2)
        if tam is None:
            cx = sum((P[i - 1][0] + P[i][0]) * (P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1])
                     for i in range(len(P))) / (6 * A2)
            cy = sum((P[i - 1][1] + P[i][1]) * (P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1])
                     for i in range(len(P))) / (6 * A2)
        else:
            cx, cy = tam[0], -tam[1]
        self.CX, self.CY = cx, cy
        self.P = [Vector((x - cx, y - cy)) for x, y in P]
        self.N = len(self.P)
        self.canh = [Canh(self.P[i], self.P[(i + 1) % self.N], i) for i in range(self.N)]

    def sang(self, p_saban):
        """Điểm sa bàn (x, z) -> điểm 2D trong hệ Blender của toà."""
        return Vector((p_saban[0] - self.CX, -p_saban[1] - self.CY))

    def lui(self, ra, P=None):
        """Đường bao dời ra ngoài `ra` (âm là vào trong), góc nối vát nhọn."""
        P = P or self.P
        n_ = len(P)
        out = []
        for i in range(n_):
            a0, a1, a2 = P[i - 1], P[i], P[(i + 1) % n_]
            d1 = (a1 - a0).normalized(); d2 = (a2 - a1).normalized()
            n1, n2 = Vector((d1.y, -d1.x)), Vector((d2.y, -d2.x))
            m = (n1 + n2) / (1 + n1.dot(n2))
            out.append(a1 + m * ra)
        return out

    def phao(self, G, hoso, vls, P=None):
        """Phào chạy vòng quanh đa giác: hoso [(ra ngoài, z)], vls vật liệu từng đoạn."""
        P = P or self.P
        vong = [[Vector((p.x, p.y, z)) for p in self.lui(ra, P)] for ra, z in hoso]
        n_ = len(P)
        for j, (a, b) in enumerate(zip(vong, vong[1:])):
            for i in range(n_):
                G.mat(vls[min(j, len(vls) - 1)], [a[i], a[(i + 1) % n_], b[(i + 1) % n_], b[i]])


def mai_chop_hcn(G, o, a, b, s0, s1, t0, t1, z0, doc, vl='ngoi', vl_bo='boMai', ho=(False,) * 4):
    """Mái trên hình chữ nhật o + a*s + b*t (a, b đơn vị, a x b > 0 hướng lên).
    ho[i] = True: cạnh i làm đầu hồi (mái đứng) thay vì mái chóp.
    Cạnh theo thứ tự: 0 (t=t0), 1 (s=s1), 2 (t=t1), 3 (s=s0).
    Trả về (đỉnh nóc 1, đỉnh nóc 2, 4 góc chân mái)."""
    def V(s, t, z):
        q = o + a * s + b * t
        return Vector((q.x, q.y, z))
    A, B = (s1 - s0) / 2, (t1 - t0) / 2
    sm, tm = (s0 + s1) / 2, (t0 + t1) / 2
    c = [V(s0, t0, z0), V(s1, t0, z0), V(s1, t1, z0), V(s0, t1, z0)]
    if A >= B:                                  # nóc chạy dọc s
        h = B * math.tan(doc)
        e1 = s0 if ho[3] else sm - (A - B)
        e2 = s1 if ho[1] else sm + (A - B)
        r1, r2 = V(e1, tm, z0 + h), V(e2, tm, z0 + h)
        mat = [[c[0], c[1], r2, r1], [c[1], c[2], r2], [c[2], c[3], r1, r2], [c[3], c[0], r1]]
        bo = [(c[0], r1), (c[3], r1), (c[1], r2), (c[2], r2)]
        hoi = {1: [c[1], c[2], r2], 3: [c[3], c[0], r1]}
    else:
        h = A * math.tan(doc)
        e1 = t0 if ho[0] else tm - (B - A)
        e2 = t1 if ho[2] else tm + (B - A)
        r1, r2 = V(sm, e1, z0 + h), V(sm, e2, z0 + h)
        mat = [[c[0], c[1], r1], [c[1], c[2], r2, r1], [c[2], c[3], r2], [c[3], c[0], r1, r2]]
        bo = [(c[0], r1), (c[1], r1), (c[2], r2), (c[3], r2)]
        hoi = {0: [c[0], c[1], r1], 2: [c[2], c[3], r2]}
    for i, m in enumerate(mat):
        if i in hoi and ho[i]:
            continue
        G.mai_ngoi(m, vl)
    G.ngoi_noc(r1, r2, vl=vl_bo)
    for p, q in bo:                             # bờ chảy (mái chóp) hoặc bờ đầu hồi
        G.ngoi_noc(p, q, vl=vl_bo)
    return r1, r2, c, {i: hoi[i] for i in hoi if ho[i]}


# ── ĐỐI TƯỢNG + VẬT LIỆU ─────────────────────────────────────────────────
def tao_doi_tuong(G, ten):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(ten)
    me.from_pydata([tuple(v) for v in G.v], [], G.f)
    me.update()
    uvl = me.uv_layers.new(name='UVMap')
    for poly, uv, mi in zip(me.polygons, G.uv, G.m):
        poly.material_index = mi
        for li, (u, v) in zip(poly.loop_indices, uv):
            uvl.data[li].uv = (u, v)
    ob = bpy.data.objects.new(ten, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = False
    print(ten, '- mặt:', len(me.polygons), 'đỉnh:', len(me.vertices))
    return ob


def nhom_gltf():
    """Nhóm nút 'glTF Material Output' mà bộ xuất glTF đọc để lấy kênh AO."""
    g = bpy.data.node_groups.get('glTF Material Output')
    if g:
        return g
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return g


class VatLieu:
    def __init__(self, texdir, ao_img):
        self.TEX, self.AO = texdir, ao_img

    def anh(self, ten, mau=True):
        im = bpy.data.images.load(os.path.join(self.TEX, ten), check_existing=True)
        if not mau:
            im.colorspace_settings.name = 'Non-Color'
        return im

    def tao(self, ten, mau=None, mau_rgb=(0.8, 0.8, 0.8), nor=None, rough=None, rough_v=0.8,
            kim=0.0, alpha=False, hai_mat=False, nhan=None):
        """nhan: (r,g,b) nhân thêm vào ảnh màu (nhuộm texture có sẵn)."""
        m = bpy.data.materials.new(ten)
        nt = m.node_tree
        bs = nt.nodes['Principled BSDF']
        bs.inputs['Metallic'].default_value = kim
        bs.inputs['Roughness'].default_value = rough_v
        if mau:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = self.anh(mau)
            ra = t.outputs['Color']
            if nhan:
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
                mx.inputs['Factor'].default_value = 1.0
                nt.links.new(ra, mx.inputs['A']); mx.inputs['B'].default_value = (*nhan, 1)
                ra = mx.outputs['Result']
            nt.links.new(ra, bs.inputs['Base Color'])
            if alpha:                       # Round -> bộ xuất glTF hiểu là alphaMode MASK
                r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
                nt.links.new(t.outputs['Alpha'], r.inputs[0])
                nt.links.new(r.outputs[0], bs.inputs['Alpha'])
        else:
            bs.inputs['Base Color'].default_value = (*mau_rgb, 1)
        if nor:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = self.anh(nor, False)
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(t.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
        if rough:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = self.anh(rough, False)
            nt.links.new(t.outputs['Color'], bs.inputs['Roughness'])
        if alpha:
            m.surface_render_method = 'DITHERED'
        m.use_backface_culling = not hai_mat
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'AO'
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = self.AO; t.name = 'AO_TEX'
        nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs['Color'], sep.inputs['Color'])
        gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = nhom_gltf()
        nt.links.new(sep.outputs['Red'], gn.inputs['Occlusion'])
        return m


def anh_ao(ten, co):
    im = bpy.data.images.new(ten, co, co, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    return im


# ── NƯỚNG AO (kênh R) + VẾT Ố (kênh G) ─────────────────────────────────────
def nuong_ao_vet_o(ob, ao_img, png_ra, mau=128, cao_am=1.4, giot_xa=1.7, giot_dam=1.35, ban_nen=1.0):
    """Như Nhà Bát Giác: AO 3 m vào kênh R; kênh G = độ sạch (1 sạch, 0 bẩn) gồm
    ẩm chân tường, rêu mặt ngửa, loang lổ, và vệt nước chảy dưới mọi gờ (bắn tia lên).
    ban_nen nhân vào phần bẩn nền, giot_dam là độ đậm vệt chảy: nhà mới sơn thì để thấp."""
    me = ob.data
    co = ao_img.size[0]
    uv_ao = me.uv_layers.new(name='AO')
    me.uv_layers.active = uv_ao
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003, area_weight=0.0,
                             scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')

    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = mau
    w = bpy.data.worlds.new('Troi'); sc.world = w
    w.light_settings.distance = 3.0
    for m in me.materials:
        m.node_tree.nodes.active = m.node_tree.nodes['AO_TEX']
    bpy.ops.object.bake(type='AO', margin=6, uv_layer='AO', use_clear=True)
    px = np.empty(co * co * 4, np.float32)
    ao_img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    v = 0.12 + 0.88 * px[:, 0]
    px[:, 0] = px[:, 1] = px[:, 2] = v

    mb = bpy.data.materials.new('NuongVetO')
    nt = mb.node_tree; ND = nt.nodes; LK = nt.links
    for n in list(ND):
        ND.remove(n)

    def noi(x, o):
        if isinstance(x, (int, float)):
            o.default_value = x
        else:
            LK.new(x, o)

    def nhan_vec(v_, k):
        m = ND.new('ShaderNodeVectorMath'); m.operation = 'MULTIPLY'
        LK.new(v_, m.inputs[0]); m.inputs[1].default_value = k
        return m.outputs[0]

    def nhieu_n(v_, co_, chi_tiet=4.0, nham=0.55):
        n = ND.new('ShaderNodeTexNoise'); n.noise_dimensions = '3D'
        LK.new(v_, n.inputs['Vector'])
        n.inputs['Scale'].default_value = co_
        n.inputs['Detail'].default_value = chi_tiet
        n.inputs['Roughness'].default_value = nham
        return n.outputs['Fac']

    def doi(x, a, b, muot=True):
        m = ND.new('ShaderNodeMapRange'); m.clamp = True
        m.interpolation_type = 'SMOOTHSTEP' if muot else 'LINEAR'
        noi(x, m.inputs['Value'])
        m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
        m.inputs['To Min'].default_value = 0.0; m.inputs['To Max'].default_value = 1.0
        return m.outputs['Result']

    def pt(op, a, b=0.0):
        m = ND.new('ShaderNodeMath'); m.operation = op
        noi(a, m.inputs[0]); noi(b, m.inputs[1])
        return m.outputs[0]

    hinh = ND.new('ShaderNodeNewGeometry')
    P_, N_ = hinh.outputs['Position'], hinh.outputs['Normal']
    tachP = ND.new('ShaderNodeSeparateXYZ'); LK.new(P_, tachP.inputs[0])
    tachN = ND.new('ShaderNodeSeparateXYZ'); LK.new(N_, tachN.inputs[0])
    mat_dung = pt('SUBTRACT', 1.0, doi(pt('ABSOLUTE', tachN.outputs[2]), 0.3, 0.6))
    vet = doi(nhieu_n(nhan_vec(P_, (9.0, 9.0, 0.15)), 1.0, 3.0), 0.44, 0.62)
    vet2 = doi(nhieu_n(nhan_vec(P_, (2.3, 2.3, 0.12)), 1.0, 2.0), 0.48, 0.72)
    am = pt('MULTIPLY', doi(tachP.outputs[2], cao_am, 0.0),
            pt('ADD', 0.5, pt('MULTIPLY', nhieu_n(P_, 1.4), 0.5)))
    reu = pt('MULTIPLY', doi(tachN.outputs[2], 0.6, 0.95), doi(nhieu_n(P_, 0.7, 6.0, 0.6), 0.38, 0.68))
    loang = doi(nhieu_n(P_, 0.22, 3.0), 0.45, 0.75)
    nen = pt('ADD', pt('MULTIPLY', am, 0.55), pt('MULTIPLY', reu, 0.5))
    nen = pt('ADD', nen, pt('MULTIPLY', loang, 0.15))
    nen = pt('ADD', nen, pt('MULTIPLY', pt('MULTIPLY', vet2, mat_dung), 0.22))
    gop = ND.new('ShaderNodeCombineColor')
    noi(nen, gop.inputs[0]); noi(vet, gop.inputs[1]); gop.inputs[2].default_value = 1.0
    phat = ND.new('ShaderNodeEmission')
    ra = ND.new('ShaderNodeOutputMaterial'); LK.new(phat.outputs[0], ra.inputs['Surface'])
    t_vo = ND.new('ShaderNodeTexImage'); ND.active = t_vo
    m_vt = ND.new('ShaderNodeVectorMath'); m_vt.operation = 'MULTIPLY_ADD'
    LK.new(P_, m_vt.inputs[0]); m_vt.inputs[1].default_value = (0.01, 0.01, 0.01)
    m_vt.inputs[2].default_value = (0.5, 0.5, 0.5)
    m_pt = ND.new('ShaderNodeVectorMath'); m_pt.operation = 'MULTIPLY_ADD'
    LK.new(N_, m_pt.inputs[0]); m_pt.inputs[1].default_value = (0.5, 0.5, 0.5)
    m_pt.inputs[2].default_value = (0.5, 0.5, 0.5)

    def anh_thuc(ten):
        im = bpy.data.images.new(ten, co, co, alpha=False, float_buffer=True)
        im.colorspace_settings.name = 'Non-Color'
        return im

    def doc_anh(im):
        a = np.empty(co * co * 4, np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(-1, 4)

    ban = ob.copy(); ban.data = ob.data.copy(); sc.collection.objects.link(ban)
    ob.hide_render = True
    ban.data.materials.clear(); ban.data.materials.append(mb)
    for p_ in ban.data.polygons:
        p_.material_index = 0
    ban.data.uv_layers.active = ban.data.uv_layers['AO']
    ob.select_set(False); ban.select_set(True); bpy.context.view_layer.objects.active = ban
    sc.cycles.samples = 4
    anh_E, anh_P, anh_N = anh_thuc('NuongE'), anh_thuc('NuongP'), anh_thuc('NuongN')
    for nguon, im in ((gop.outputs[0], anh_E), (m_vt.outputs[0], anh_P), (m_pt.outputs[0], anh_N)):
        LK.new(nguon, phat.inputs['Color'])
        t_vo.image = im
        bpy.ops.object.bake(type='EMIT', margin=6, uv_layer='AO', use_clear=True)
    bpy.data.objects.remove(ban, do_unlink=True)
    ob.hide_render = False; ob.select_set(True); bpy.context.view_layer.objects.active = ob

    cay = BVHTree.FromPolygons([v_.co.copy() for v_ in me.vertices], [list(p_.vertices) for p_ in me.polygons])
    E, Pp, Nn = doc_anh(anh_E), doc_anh(anh_P), doc_anh(anh_N)
    Pp = (Pp[:, :3] - 0.5) * 100.0
    Nn = Nn[:, :3] * 2 - 1
    dung = np.nonzero((E[:, 2] > 0.5) & (np.abs(Nn[:, 2]) < 0.35))[0]
    len_ = Vector((0, 0, 1))
    giot = np.zeros(len(E), np.float32)
    for i in dung:
        q = Pp[i]; n = Nn[i]
        goc = Vector((q[0] + n[0] * 0.025, q[1] + n[1] * 0.025, q[2] + 0.01))
        trung, _, _, d = cay.ray_cast(goc, len_, 4.0)
        if trung is not None:
            giot[i] = math.exp(-d / giot_xa)
    print('vệt chảy: bắn', len(dung), 'tia, trúng', int((giot > 0).sum()))
    tong = ban_nen * E[:, 0] + giot_dam * giot * (0.1 + 0.9 * E[:, 1])
    px[:, 1] = np.where(E[:, 2] > 0.5, 1.0 - np.minimum(tong, 1.0), 1.0)
    ao_img.pixels.foreach_set(px.ravel())
    ao_img.filepath_raw = png_ra
    ao_img.file_format = 'PNG'
    ao_img.save()


def xuat(ob, out, meta):
    me = ob.data
    me.uv_layers.active = me.uv_layers['UVMap']
    me.uv_layers['UVMap'].active_render = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(out)[0] + '.blend', compress=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO',
                              export_jpeg_quality=85, export_yup=True, export_apply=False)
    meta = dict(meta, mat=len(me.polygons))
    with open(os.path.splitext(out)[0] + '.json', 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('đã xuất', out, meta)


def bam(x):
    """Băm số nguyên -> 0..1, cố định (để chọn cửa mở/đóng, không dùng random)."""
    x = (x * 2654435761) & 0xFFFFFFFF
    return ((x >> 7) % 1000) / 1000.0
