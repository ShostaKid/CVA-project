"""Dựng Nhà Bát Giác (biệt thự Schneider, 1898) trong Blender rồi xuất .glb cho web.

Chạy không cần mở Blender (gói bpy của PyPI):
    python dung_bat_giac.py <thư mục texture> <tệp .glb ra> [--nhanh]

  <thư mục texture>  chứa cả texture Poly Haven (roof_tiles_14_*, white_stucco_*,
                     gravel_ground_01_*) lẫn texture do lam_texture.py sinh ra.
  --nhanh            nướng AO ít mẫu, để thử nhanh.

Toạ độ: mặt bằng lấy nguyên từ DULIEU.nhaCVA "Nhà Bát Giác" (OSM). Trong sa bàn
x hướng đông, z hướng nam; trong Blender x đông, y bắc (y = -z), z lên. Nhà được
dời về quanh gốc; tâm thật ghi vào tệp .json đi kèm để web đặt lại đúng chỗ.

Mọi chi tiết dựng theo hai ảnh trong "Ảnh CVA project/":
  · tường vàng kem kẻ dải vôi trắng, đá góc trắng ở mọi góc vát;
  · tầng 1 cửa kính ba cánh, trên có vòm cung và huy hiệu tròn;
  · tầng 2 cửa chớp xanh, đầu cửa có đá khoá;
  · cả hai tầng có ban công nhỏ lan can hoa thị;
  · trên cùng là diềm răng cưa, gờ mái đua, lan can mái có trụ và bình;
  · mái ngói dốc thấp, nằm khuất sau lan can.
"""
import bpy, bmesh, math, json, os, sys
from mathutils import Vector

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUT = ARGV[0], ARGV[1]
NHANH = '--nhanh' in ARGV

# ── 1. MẶT BẰNG ───────────────────────────────────────────────────────────
MB_SABAN = [[-32.6, -94.3], [-34.5, -92.5], [-35.2, -93.2], [-41.5, -92.9], [-42.4, -91.5],
            [-42.6, -83.4], [-45.1, -83.4], [-45.9, -82.4], [-45.8, -78.4], [-48.4, -78.4],
            [-50.1, -76.5], [-50.1, -73.5], [-48.4, -71.9], [-32.9, -71.8], [-31.0, -73.6],
            [-31.3, -84.6], [-27.2, -84.7], [-25.3, -86.3], [-24.9, -90.1], [-21.2, -86.8],
            [-17.1, -91.5], [-25.5, -98.9], [-29.7, -94.2]]
# Bỏ khấc 1 m ở đỉnh 1-2 (sai số vẽ OSM, nhà thật không có).
MB_SABAN = [p for i, p in enumerate(MB_SABAN) if i not in (1, 2)]


def sang_blender(p):
    return (p[0], -p[1])


P = [sang_blender(p) for p in MB_SABAN]
A2 = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) / 2
if A2 < 0:
    P.reverse()               # ép ngược chiều kim đồng hồ: pháp tuyến ngoài = bên phải cạnh
A2 = abs(A2)
CX = sum((P[i - 1][0] + P[i][0]) * (P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1])
         for i in range(len(P))) / (6 * A2)
CY = sum((P[i - 1][1] + P[i][1]) * (P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1])
         for i in range(len(P))) / (6 * A2)
P = [Vector((x - CX, y - CY)) for x, y in P]
N = len(P)

# ── 2. CAO ĐỘ (mét) ──────────────────────────────────────────────────────
Z_CHAN = 1.42          # đỉnh chân tường (tầng hầm nổi)
Z_T2 = 5.60            # gờ ngăn tầng
Z_DIEM = 9.35          # chân diềm mái
Z_GO = 10.22           # mặt trên gờ mái đua = sàn mái bằng
C1 = (1.78, 4.50)      # đáy / đỉnh ô cửa tầng 1
C2 = (5.92, 8.50)      # đáy / đỉnh ô cửa tầng 2
SAU = 0.30             # độ dày tường lộ ra ở má cửa

# ── 3. BỘ GOM LƯỚI ───────────────────────────────────────────────────────
# Mỗi vật liệu: kích thước ô texture (mét). UV tính sẵn theo mét nên texture
# lặp đúng tỷ lệ thật trên mọi mặt.
VL = {
    'tuong': 2.0, 'voi': 1.0, 'chan': 2.0, 'ngoi': 2.0, 'boMai': 1.0, 'kinh': 1.0,
    'chop': None, 'lancan': 0.5, 'sanMai': 3.0, 'soi': 2.0, 'ghe': 1.0, 'kimLoai': 1.0,
}
TEN_VL = list(VL)


class Gom:
    def __init__(self):
        self.v, self.f, self.uv, self.m = [], [], [], []

    def mat(self, vl, pts, uv=None):
        """Thêm một mặt (đa giác lồi hoặc lõm, đỉnh theo chiều ngược kim đồng hồ khi
        nhìn từ phía mặt hướng ra). uv=None thì chiếu hộp theo mét."""
        pts = [Vector(p) for p in pts]
        if len(pts) < 3:
            return
        if uv is None:
            uv = chieu_hop(pts, VL[vl] or 1.0)
        i0 = len(self.v)
        self.v += pts
        self.f.append(list(range(i0, i0 + len(pts))))
        self.uv.append(uv)
        self.m.append(TEN_VL.index(vl))

    def tu_giac(self, vl, a, b, c, d, uv=None):
        self.mat(vl, [a, b, c, d], uv)


def phap(pts):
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


G = Gom()


# ── 4. KHUNG CẠNH: hệ toạ độ cục bộ (u dọc cạnh, ra ngoài, z) ─────────────
class Canh:
    def __init__(self, i):
        self.a, self.b = P[i], P[(i + 1) % N]
        d = self.b - self.a
        self.L = d.length
        self.d = d / self.L
        self.n = Vector((self.d.y, -self.d.x))         # pháp tuyến ngoài
        self.i = i

    def W(self, u, ra, z):
        q = self.a + self.d * u + self.n * ra
        return Vector((q.x, q.y, z))


CANH = [Canh(i) for i in range(N)]


def lui_mieng(ra):
    """Đường bao dời ra ngoài một khoảng `ra` (âm là vào trong), nối góc kiểu vát nhọn."""
    out = []
    for i in range(N):
        n1, n2 = CANH[i - 1].n, CANH[i].n
        m = (n1 + n2) / (1 + n1.dot(n2))
        out.append(P[i] + m * ra)
    return out


def hop(vl, c, ux, h, z0, rx, ry, day=False):
    """Hộp có tâm đáy c (2D), trục ux (2D, đơn vị), nửa kích thước rx dọc ux,
    ry dọc pháp tuyến, cao h từ z0."""
    ux = Vector(ux).normalized()
    uy = Vector((-ux.y, ux.x))
    g = [c + ux * sx * rx + uy * sy * ry for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    lo = [Vector((p.x, p.y, z0)) for p in g]
    hi = [Vector((p.x, p.y, z0 + h)) for p in g]
    G.mat(vl, hi)
    if day:
        G.mat(vl, lo[::-1])
    for k in range(4):
        G.tu_giac(vl, lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])


def hop_canh(vl, c, u0, u1, ra0, ra1, z0, z1, day=False):
    """Hộp trong hệ cạnh: u0..u1 dọc cạnh, ra0..ra1 ra ngoài, z0..z1."""
    m = c.a + c.d * (u0 + u1) / 2 + c.n * (ra0 + ra1) / 2
    hop(vl, m, c.d, z1 - z0, z0, (u1 - u0) / 2, (ra1 - ra0) / 2, day)


def lang_tru(vl, c, poly2, ra0, ra1):
    """Đùn đa giác 2D (u, z) trên mặt tường từ ra0 ra tới ra1."""
    tr = [c.W(u, ra1, z) for u, z in poly2]
    sa = [c.W(u, ra0, z) for u, z in poly2]
    G.mat(vl, tr[::-1] if phap(tr).dot(Vector((c.n.x, c.n.y, 0))) < 0 else tr)
    k = len(poly2)
    for i in range(k):
        q = [sa[i], sa[(i + 1) % k], tr[(i + 1) % k], tr[i]]
        mid = sum(q, Vector()) / 4
        ngoai = mid - (sum(tr, Vector()) / k)
        G.mat(vl, q if phap(q).dot(ngoai) >= 0 else q[::-1])


def tron_xoay(vl, c2, z0, hoso, doan=14):
    """Vật tròn xoay (bình, trụ): hoso = [(bán kính, z tương đối)], từ dưới lên."""
    vong = []
    for r, z in hoso:
        vong.append([Vector((c2.x + r * math.cos(2 * math.pi * k / doan),
                             c2.y + r * math.sin(2 * math.pi * k / doan), z0 + z))
                     for k in range(doan)])
    for a, b in zip(vong, vong[1:]):
        for k in range(doan):
            G.tu_giac(vl, a[k], a[(k + 1) % doan], b[(k + 1) % doan], b[k])
    G.mat(vl, vong[-1])


# ── 5. CỬA: chia vị trí ô cửa trên từng cạnh ─────────────────────────────
def cua_tren_canh(c):
    """Trả về [(tâm u, rộng)] các ô cửa trên cạnh. Cạnh vát ngắn (bát giác) có
    một cửa hẹp, cạnh dài chia đều bước ~3.1 m (DULIEU: buocCot 3.1)."""
    L = c.L
    if L < 2.1:
        return []
    if L < 3.4:
        return [(L / 2, min(0.95, L - 1.2))]
    n = max(1, int((L - 1.4) / 3.1))
    buoc = (L - 1.4) / n
    return [(0.7 + buoc * (k + 0.5), 1.40) for k in range(n)]


def bam(x):                                  # băm số nguyên -> 0..1, cố định
    x = (x * 2654435761) & 0xFFFFFFFF
    return ((x >> 7) % 1000) / 1000.0


# ── 6. TƯỜNG có lỗ cửa, má cửa, khung, ban công, vòm ─────────────────────
for c in CANH:
    cua = cua_tren_canh(c)
    lo = []                                   # (u0, u1, z0, z1) các lỗ cửa
    for (uc, w) in cua:
        lo.append((uc - w / 2, uc + w / 2) + C1)
        lo.append((uc - w / 2, uc + w / 2) + C2)
    # Chia mặt tường thành lưới theo mép các lỗ, bỏ ô nằm trong lỗ.
    us = sorted({0.0, c.L} | {x for l in lo for x in l[:2]})
    zs = sorted({0.0, Z_CHAN, Z_GO - 0.3} | {x for l in lo for x in l[2:]})
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            um, zm = (u0 + u1) / 2, (z0 + z1) / 2
            if any(l[0] < um < l[1] and l[2] < zm < l[3] for l in lo):
                continue
            G.tu_giac('chan' if zm < Z_CHAN else 'tuong',
                      c.W(u0, 0, z0), c.W(u1, 0, z0), c.W(u1, 0, z1), c.W(u0, 0, z1))

    for k, (uc, w) in enumerate(cua):
        u0, u1 = uc - w / 2, uc + w / 2
        for tang, (z0, z1) in enumerate((C1, C2)):
            # má cửa: 4 mặt thụt vào trong tường
            G.tu_giac('voi', c.W(u0, 0, z0), c.W(u0, -SAU, z0), c.W(u0, -SAU, z1), c.W(u0, 0, z1))
            G.tu_giac('voi', c.W(u1, -SAU, z0), c.W(u1, 0, z0), c.W(u1, 0, z1), c.W(u1, -SAU, z1))
            G.tu_giac('voi', c.W(u0, -SAU, z1), c.W(u1, -SAU, z1), c.W(u1, 0, z1), c.W(u0, 0, z1))
            G.tu_giac('voi', c.W(u0, 0, z0), c.W(u1, 0, z0), c.W(u1, -SAU, z0), c.W(u0, -SAU, z0))
            # khung bao cửa nổi 5 cm
            hop_canh('voi', c, u0 - 0.17, u0, 0, 0.05, z0, z1 + 0.17)
            hop_canh('voi', c, u1, u1 + 0.17, 0, 0.05, z0, z1 + 0.17)
            hop_canh('voi', c, u0 - 0.17, u1 + 0.17, 0, 0.05, z1, z1 + 0.17)

            mo = tang == 0 or bam(c.i * 31 + k * 7 + tang) > 0.62
            if mo:
                # cửa kính: kính tối + khung gỗ sơn trắng, ba cánh, có ô thoáng trên
                G.tu_giac('kinh', c.W(u0, -SAU + 0.06, z0), c.W(u1, -SAU + 0.06, z0),
                          c.W(u1, -SAU + 0.06, z1), c.W(u0, -SAU + 0.06, z1))
                f = -SAU + 0.06
                for uu in (u0, u0 + w / 3, u0 + 2 * w / 3, u1):
                    a = max(u0, uu - 0.035)
                    b = min(u1, uu + 0.035)
                    hop_canh('voi', c, a, b, f, f + 0.05, z0, z1)
                for zz in (z0, z0 + (z1 - z0) * 0.78, z1 - 0.04):
                    hop_canh('voi', c, u0, u1, f, f + 0.05, zz, zz + 0.05)
            else:
                # cửa chớp xanh đóng
                f = -SAU + 0.10
                G.tu_giac('chop', c.W(u0, f, z0), c.W(u1, f, z0), c.W(u1, f, z1), c.W(u0, f, z1),
                          uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

            # ban công nhỏ: bậu đua, hai con sơn, lan can hoa thị
            bw = w / 2 + 0.28
            hop_canh('voi', c, uc - bw, uc + bw, -0.02, 0.36, z0 - 0.14, z0, day=True)
            for s in (-1, 1):
                hop_canh('voi', c, uc + s * (bw - 0.12) - 0.06, uc + s * (bw - 0.12) + 0.06,
                         0, 0.30, z0 - 0.42, z0 - 0.14, day=True)
            zl = z0 + 0.08
            hop_canh('voi', c, uc - bw + 0.04, uc + bw - 0.04, 0.20, 0.32, z0, zl)
            for s in (-1, 1):
                hop_canh('voi', c, uc + s * (bw - 0.04) - (0.1 if s > 0 else 0),
                         uc + s * (bw - 0.04) + (0 if s > 0 else 0.1), 0.0, 0.34, z0, zl + 0.62)
            u_a, u_b = uc - bw + 0.14, uc + bw - 0.14
            q = [c.W(u_a, 0.26, zl), c.W(u_b, 0.26, zl), c.W(u_b, 0.26, zl + 0.5), c.W(u_a, 0.26, zl + 0.5)]
            G.mat('lancan', q, uv=[(0, 0), ((u_b - u_a) / 0.5, 0), ((u_b - u_a) / 0.5, 1), (0, 1)])
            hop_canh('voi', c, uc - bw + 0.02, uc + bw - 0.02, 0.18, 0.36, zl + 0.5, zl + 0.62)

            if tang == 0:
                # vòm cung trên cửa tầng 1 + mi cửa + huy hiệu tròn
                zm = z1 + 0.17
                hop_canh('voi', c, u0 - 0.36, u1 + 0.36, 0, 0.20, zm, zm + 0.16)
                hop_canh('voi', c, u0 - 0.40, u1 + 0.40, 0, 0.26, zm + 0.16, zm + 0.24)
                day = w + 1.0
                ten = 0.46
                R = (day / 2) ** 2 / (2 * ten) + ten / 2
                a0 = math.asin((day / 2) / R)
                tam_z = zm + 0.24 + ten - R
                ngoai, trong = [], []
                for t in range(13):
                    g = -a0 + 2 * a0 * t / 12
                    ngoai.append((uc + R * math.sin(g), tam_z + R * math.cos(g)))
                    trong.append((uc + (R - 0.17) * math.sin(g), tam_z + (R - 0.17) * math.cos(g)))
                vong = ngoai + trong[::-1]
                # tách vòm thành các đoạn tứ giác lồi để đùn cho gọn
                for t in range(12):
                    lang_tru('voi', c, [trong[t], trong[t + 1], ngoai[t + 1], ngoai[t]], 0, 0.24)
                cz = zm + 0.24 + 0.27
                hh = [(uc + 0.2 * math.cos(2 * math.pi * t / 12), cz + 0.24 * math.sin(2 * math.pi * t / 12))
                      for t in range(12)]
                lang_tru('voi', c, hh, 0, 0.12)
            else:
                # đá khoá giữa đầu cửa tầng 2
                lang_tru('voi', c, [(uc - 0.13, z1), (uc + 0.13, z1), (uc + 0.17, z1 + 0.36),
                                    (uc - 0.17, z1 + 0.36)], 0, 0.10)

    # lỗ thông hơi tầng hầm dưới mỗi cửa
    for (uc, w) in cua:
        hop_canh('voi', c, uc - 0.36, uc + 0.36, 0.08, 0.11, 0.48, 0.92)
        hop_canh('kinh', c, uc - 0.27, uc + 0.27, 0.11, 0.115, 0.56, 0.84)
        for k in range(-2, 3):                                  # song sắt
            hop_canh('kimLoai', c, uc + k * 0.1 - 0.012, uc + k * 0.1 + 0.012, 0.115, 0.13, 0.56, 0.84)


# ── 7. ĐÁ GÓC ở mọi đỉnh, so le dài / ngắn ───────────────────────────────
for c in CANH:
    cua = cua_tren_canh(c)
    tu_do = (c.L - (cua[0][1] if len(cua) == 1 and c.L < 3.4 else 0)) / 2 if c.L < 3.4 else 1.2
    if c.L < 3.4:
        tu_do = (c.L - cua[0][1]) / 2 - 0.25 if cua else c.L / 2
    z = Z_CHAN + 0.05
    k = 0
    while z + 0.32 < Z_DIEM:
        dai = min((0.62 if k % 2 == 0 else 0.38), tu_do)
        if dai > 0.12:
            hop_canh('voi', c, 0, dai, 0, 0.04, z, z + 0.32)
            hop_canh('voi', c, c.L - dai, c.L, 0, 0.04, z, z + 0.32)
        z += 0.38
        k += 1


# ── 8. PHÀO CHỈ chạy quanh nhà ───────────────────────────────────────────
def phao(hoso, vls):
    """hoso: [(ra ngoài, z)] theo thứ tự; vls: vật liệu cho từng đoạn."""
    vong = []
    for ra, z in hoso:
        vong.append([Vector((p.x, p.y, z)) for p in lui_mieng(ra)])
    for j, (a, b) in enumerate(zip(vong, vong[1:])):
        for i in range(N):
            q = [a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]]
            G.mat(vls[min(j, len(vls) - 1)], q)


# chân tường đá + gờ chân
phao([(0, 0.0), (0.08, 0.0), (0.08, Z_CHAN - 0.14), (0.13, Z_CHAN - 0.09), (0.13, Z_CHAN),
      (0, Z_CHAN)], ['chan', 'chan', 'voi', 'voi', 'voi'])
# gờ ngăn tầng
phao([(0, Z_T2 - 0.16), (0.06, Z_T2 - 0.16), (0.06, Z_T2), (0.13, Z_T2 + 0.05), (0.13, Z_T2 + 0.15),
      (0, Z_T2 + 0.15)], ['voi'])
# diềm + gờ mái đua
phao([(0, Z_DIEM), (0.04, Z_DIEM), (0.04, Z_DIEM + 0.50), (0.12, Z_DIEM + 0.54),
      (0.12, Z_DIEM + 0.60), (0.46, Z_DIEM + 0.70), (0.50, Z_DIEM + 0.72), (0.50, Z_GO),
      (0.0, Z_GO)], ['voi'])
# răng cưa dưới gờ mái
for c in CANH:
    u = 0.30
    while u < c.L - 0.30:
        hop_canh('voi', c, u - 0.045, u + 0.045, 0.04, 0.16, Z_DIEM + 0.40, Z_DIEM + 0.55, day=True)
        u += 0.21
# sàn mái bằng = sân thượng (phần không có mái ngói che)
G.mat('sanMai', [Vector((p.x, p.y, Z_GO)) for p in P])

# ── 9. LAN CAN MÁI: trụ ở mọi góc, bình ở góc lồi ─────────────────────────
RA_LC = 0.16
trong_lc = lui_mieng(RA_LC)
for i, c in enumerate(CANH):
    a, b = trong_lc[i], trong_lc[(i + 1) % N]
    d = (b - a).normalized()
    L = (b - a).length
    nn = Vector((d.y, -d.x))
    # các trụ phụ chia cạnh dài
    so = max(1, round(L / 3.6))
    moc = [L * t / so for t in range(so + 1)]
    for t in range(so):
        s0, s1 = moc[t] + 0.22, moc[t + 1] - 0.22
        if s1 - s0 < 0.15:
            continue
        def w(s, r, z):
            q = a + d * s + nn * r
            return Vector((q.x, q.y, z))
        mid = a + d * (s0 + s1) / 2
        hop('voi', mid, d, 0.12, Z_GO, (s1 - s0) / 2, 0.15)
        G.mat('lancan', [w(s0, 0, Z_GO + 0.12), w(s1, 0, Z_GO + 0.12), w(s1, 0, Z_GO + 0.62),
                         w(s0, 0, Z_GO + 0.62)], uv=[(0, 0), ((s1 - s0) / 0.5, 0), ((s1 - s0) / 0.5, 1), (0, 1)])
        hop('voi', mid, d, 0.13, Z_GO + 0.62, (s1 - s0) / 2 + 0.02, 0.17)
    for t in range(1, so):
        hop('voi', a + d * moc[t], d, 0.86, Z_GO, 0.2, 0.2)
        hop('voi', a + d * moc[t], d, 0.07, Z_GO + 0.86, 0.24, 0.24)
for i in range(N):
    c1, c2 = CANH[i - 1], CANH[i]
    ngoat = c1.d.x * c2.d.y - c1.d.y * c2.d.x       # > 0: góc lồi (đa giác ngược kim)
    hop('voi', trong_lc[i], (c1.d + c2.d).normalized() if (c1.d + c2.d).length > 1e-3 else c2.d,
        0.92, Z_GO, 0.23, 0.23)
    hop('voi', trong_lc[i], (c1.d + c2.d).normalized() if (c1.d + c2.d).length > 1e-3 else c2.d,
        0.08, Z_GO + 0.92, 0.27, 0.27)
    if ngoat > 0.2:
        tron_xoay('voi', trong_lc[i], Z_GO + 1.0,
                  [(0.12, 0), (0.16, 0.05), (0.08, 0.12), (0.10, 0.2), (0.20, 0.34), (0.21, 0.46),
                   (0.14, 0.58), (0.07, 0.62), (0.09, 0.68), (0.03, 0.80), (0.0, 0.84)])

# ── 10. MÁI NGÓI + SÂN THƯỢNG (theo ảnh vệ tinh Esri World Imagery) ─────
# Nhìn từ trên: khối mái ngói lớn ở phía bắc, cánh mái thấp hơn chạy sang tây,
# dải phía nam sâu ~6 m là sân thượng mái bằng (xám trắng), cánh xoay đông bắc
# có mái riêng. Mỗi khối là một mái chóp trên một hình chữ nhật; chỗ các khối
# chồng nhau tự thành khe mái (máng xối) như mái thật. Khối phụ đặt thấp hơn vài
# cm để hai mặt mái trùng phẳng không giành nhau hiển thị (z-fighting).
DOC_MAI = math.radians(30)
Z_MAI = Z_GO + 0.50                  # mái đặt trên bậu tường thấp 0.5 m
LUI_NGOAI = 0.45                     # mép mái lùi vào sau lan can mái
DUA = 0.25                           # mái đua ra khỏi bậu tường
# (góc, đầu cạnh 1, đầu cạnh 2) theo toạ độ sa bàn; lùi theo 4 cạnh
# [cạnh t=0, cạnh s=cuối, cạnh t=cuối, cạnh s=0]; âm = đua ra sân thượng;
# None = cạnh nằm hẳn trong khối khác (không lùi, không diềm)
KHOI_MAI = [
    # khối chính, bờ nóc chạy bắc - nam
    dict(g=(-42.6, -77.8), e1=(-31.2, -77.8), e2=(-42.6, -93.0),
         lui=[-0.35, LUI_NGOAI, LUI_NGOAI, LUI_NGOAI], ha=0.0, thu_loi=True),
    # cánh tây, thấp hơn, chui vào khối chính
    dict(g=(-45.9, -77.8), e1=(-35.5, -77.8), e2=(-45.9, -83.4),
         lui=[-0.35, None, LUI_NGOAI, LUI_NGOAI], ha=-0.04),
    # khối nối sang cánh đông bắc
    dict(g=(-33.6, -84.7), e1=(-25.2, -84.7), e2=(-33.6, -94.2),
         lui=[LUI_NGOAI, LUI_NGOAI, LUI_NGOAI, None], ha=-0.04),
    # cánh đông bắc (xoay chéo)
    dict(g=(-29.7, -94.2), e1=(-25.5, -98.9), e2=(-21.2, -86.8),
         lui=[LUI_NGOAI, LUI_NGOAI, LUI_NGOAI, None], ha=-0.08),
]


def ngoi_noc(p, q, r=0.12, vl='boMai', doan=6):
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
    vong = []
    for k in range(doan + 1):
        g = math.pi * k / doan
        vong.append(w * math.cos(g) * r + len_ * (math.sin(g) * r * 0.8 + 0.03))
    for k in range(doan):
        a0, a1 = p + vong[k], p + vong[k + 1]
        b0, b1 = q + vong[k], q + vong[k + 1]
        quad = [a0, b0, b1, a1]
        G.mat(vl, quad if phap(quad).dot(vong[k] + vong[k + 1]) > 0 else quad[::-1])


def mai_chop(g, e1, e2, lui, ha=0.0, thu_loi=False):
    o = Vector(sang_blender(g)) - Vector((CX, CY))
    v1 = Vector(sang_blender(e1)) - Vector((CX, CY)) - o
    v2 = Vector(sang_blender(e2)) - Vector((CX, CY)) - o
    a, b = v1.normalized(), v2.normalized()
    L1, L2 = v1.length, v2.length
    l = [0.0 if x is None else x for x in lui]
    s0, s1 = l[3], L1 - l[1]
    t0, t1 = l[0], L2 - l[2]
    z0 = Z_MAI + ha

    def V(s, t, z):
        q = o + a * s + b * t
        return Vector((q.x, q.y, z))

    A, B = (s1 - s0) / 2, (t1 - t0) / 2
    sm, tm = (s0 + s1) / 2, (t0 + t1) / 2
    c = [V(s0, t0, z0), V(s1, t0, z0), V(s1, t1, z0), V(s0, t1, z0)]
    if A >= B:
        h = B * math.tan(DOC_MAI)
        r1, r2 = V(sm - (A - B), tm, z0 + h), V(sm + (A - B), tm, z0 + h)
        mat_mai = [[c[0], c[1], r2, r1], [c[1], c[2], r2], [c[2], c[3], r1, r2], [c[3], c[0], r1]]
        bo_chay = [(c[0], r1), (c[3], r1), (c[1], r2), (c[2], r2)]
    else:
        h = A * math.tan(DOC_MAI)
        r1, r2 = V(sm, tm - (B - A), z0 + h), V(sm, tm + (B - A), z0 + h)
        mat_mai = [[c[0], c[1], r1], [c[1], c[2], r2, r1], [c[2], c[3], r2], [c[3], c[0], r1, r2]]
        bo_chay = [(c[0], r1), (c[1], r1), (c[2], r2), (c[3], r2)]
    for m in mat_mai:
        m = [p for k, p in enumerate(m) if (p - m[k - 1]).length > 1e-4]
        if phap(m).z < 0:
            m = m[::-1]
        n = phap(m)
        t = Vector((-n.y, n.x, 0)).normalized()      # dọc mái hiên
        sd = n.cross(t)                             # lên theo sườn dốc
        G.mat('ngoi', m, uv=[(p.dot(t) / 2.0, p.dot(sd) / 2.0) for p in m])
    for p, q in [(r1, r2)] + bo_chay:
        ngoi_noc(p, q)
    # bậu tường dưới mái (lùi vào sau mép mái DUA mét), diềm mái, trần hiên
    k = [V(s0 + DUA, t0 + DUA, 0), V(s1 - DUA, t0 + DUA, 0), V(s1 - DUA, t1 - DUA, 0), V(s0 + DUA, t1 - DUA, 0)]
    canh_trong = [lui[0] is None, lui[1] is None, lui[2] is None, lui[3] is None]
    for i in range(4):
        if canh_trong[i]:
            continue
        p, q = k[i], k[(i + 1) % 4]
        wall = [Vector((p.x, p.y, Z_GO)), Vector((q.x, q.y, Z_GO)), Vector((q.x, q.y, z0 - 0.14)),
                Vector((p.x, p.y, z0 - 0.14))]
        G.mat('tuong', wall if phap(wall).dot(Vector((*(((p + q) / 2) - V(sm, tm, 0)).xy, 0))) > 0 else wall[::-1])
        e0, e1_ = c[i], c[(i + 1) % 4]
        cl = [e0 - Vector((0, 0, 0.14)), e1_ - Vector((0, 0, 0.14)), e1_, e0]
        G.mat('voi', cl if phap(cl).dot(Vector((*(((e0 + e1_) / 2) - V(sm, tm, 0)).xy, 0))) > 0 else cl[::-1])
        tr = [e0 - Vector((0, 0, 0.14)), e1_ - Vector((0, 0, 0.14)),
              Vector((q.x, q.y, z0 - 0.14)), Vector((p.x, p.y, z0 - 0.14))]
        G.mat('voi', tr if phap(tr).z < 0 else tr[::-1])
        if lui[i] is not None and lui[i] < 0:
            # máng xối tôn dọc mép mái đua ra sân thượng
            ra = (e0 + e1_) / 2 - V(sm, tm, z0)
            ra = Vector((ra.x, ra.y, 0)).normalized() * 0.08
            ngoi_noc(e0 + ra - Vector((0, 0, 0.16)), e1_ + ra - Vector((0, 0, 0.16)), r=0.08, vl='kimLoai')
    if thu_loi:
        m = (r1 + r2) / 2
        tron_xoay('kimLoai', Vector((m.x, m.y)), m.z + 0.08, [(0.03, 0), (0.02, 2.4), (0.0, 2.5)], doan=6)


for k in KHOI_MAI:
    mai_chop(**k)

# ── 11. SÂN QUANH NHÀ: viền sỏi + hai ghế đá như trong ảnh 1 ──────────────
ngoai = lui_mieng(1.8)
for i in range(N):
    a, b, c, d = P[i], P[(i + 1) % N], ngoai[(i + 1) % N], ngoai[i]
    G.mat('soi', [Vector((a.x, a.y, 0.01)), Vector((d.x, d.y, 0.01)), Vector((c.x, c.y, 0.01)),
                  Vector((b.x, b.y, 0.01))])
c = max(CANH, key=lambda c: c.L if c.n.y < -0.9 else 0)          # mặt dài nhất hướng nam
for s in (0.32, 0.62):
    g = c.a + c.d * (c.L * s) + c.n * 3.2
    for dx in (-0.7, 0.7):
        hop('ghe', g + c.d * dx, c.d, 0.40, 0, 0.07, 0.20)
    hop('ghe', g, c.d, 0.07, 0.40, 0.95, 0.22)
    hop('ghe', g + c.n * 0.20, c.d, 0.45, 0.47, 0.95, 0.04)


# ── 12. TẠO ĐỐI TƯỢNG + VẬT LIỆU ─────────────────────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new('NhaBatGiac')
me.from_pydata([tuple(v) for v in G.v], [], G.f)
me.update()
uvl = me.uv_layers.new(name='UVMap')
for poly, uv, mi in zip(me.polygons, G.uv, G.m):
    poly.material_index = mi
    for li, (u, v) in zip(poly.loop_indices, uv):
        uvl.data[li].uv = (u, v)
ob = bpy.data.objects.new('NhaBatGiac', me)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
# làm sạch: gộp đỉnh trùng, pháp tuyến phẳng (nhà xây có cạnh sắc)
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bm.to_mesh(me); bm.free()
for p in me.polygons:
    p.use_smooth = False
print('mặt:', len(me.polygons), 'đỉnh:', len(me.vertices))


def anh(ten, mau=True):
    im = bpy.data.images.load(os.path.join(TEX, ten), check_existing=True)
    if not mau:
        im.colorspace_settings.name = 'Non-Color'
    return im


def nhom_gltf():
    """Nhóm nút 'glTF Material Output' mà bộ xuất glTF đọc để lấy kênh AO."""
    g = bpy.data.node_groups.get('glTF Material Output')
    if g:
        return g
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return g


AO_IMG = bpy.data.images.new('AO', 2048, 2048, alpha=False)
AO_IMG.colorspace_settings.name = 'Non-Color'


def tao_vl(ten, mau=None, mau_rgb=(0.8, 0.8, 0.8), nor=None, rough=None, rough_v=0.8,
           kim=0.0, alpha=False, hai_mat=False, ao=True):
    m = bpy.data.materials.new(ten)
    nt = m.node_tree
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Metallic'].default_value = kim
    bs.inputs['Roughness'].default_value = rough_v
    if mau:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = anh(mau)
        nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
        if alpha:                       # Round -> bộ xuất glTF hiểu là alphaMode MASK
            r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            nt.links.new(t.outputs['Alpha'], r.inputs[0])
            nt.links.new(r.outputs[0], bs.inputs['Alpha'])
    else:
        bs.inputs['Base Color'].default_value = (*mau_rgb, 1)
    if nor:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = anh(nor, False)
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(t.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    if rough:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = anh(rough, False)
        nt.links.new(t.outputs['Color'], bs.inputs['Roughness'])
    if alpha:
        m.surface_render_method = 'DITHERED'
    m.use_backface_culling = not hai_mat
    if ao:
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'AO'
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = AO_IMG; t.name = 'AO_TEX'
        nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs['Color'], sep.inputs['Color'])
        gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = nhom_gltf()
        nt.links.new(sep.outputs['Red'], gn.inputs['Occlusion'])
    return m


VAT_LIEU = {
    'tuong':  tao_vl('Tuong', 'tuong_mau.jpg', nor='tuong_nor.jpg', rough='tuong_rough.jpg'),
    'voi':    tao_vl('VoiTrang', 'voi_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'chan':   tao_vl('ChanTuong', 'chan_mau.jpg', nor='chan_nor.jpg', rough_v=0.9),
    'ngoi':   tao_vl('Ngoi', 'ngoi_mau.jpg', nor='roof_tiles_14_nor_gl.jpg',
                     rough='roof_tiles_14_rough.jpg'),
    'boMai':  tao_vl('BoMai', mau_rgb=(0.17, 0.065, 0.04), rough_v=0.85),
    'kinh':   tao_vl('Kinh', mau_rgb=(0.035, 0.045, 0.05), rough_v=0.12),
    'chop':   tao_vl('CuaChop', 'chop_mau.jpg', nor='chop_nor.jpg', rough_v=0.6),
    'lancan': tao_vl('LanCan', 'lancan.png', nor='lancan_nor.jpg', rough_v=0.8, alpha=True, hai_mat=True),
    'sanMai': tao_vl('SanThuong', 'dirty_concrete_diff.jpg', nor='dirty_concrete_nor_gl.jpg',
                     rough='dirty_concrete_rough.jpg'),
    'soi':    tao_vl('Soi', 'gravel_ground_01_diff.jpg', nor='gravel_ground_01_nor_gl.jpg',
                     rough='gravel_ground_01_rough.jpg'),
    'ghe':    tao_vl('GheDa', mau_rgb=(0.36, 0.36, 0.33), rough_v=0.9),
    'kimLoai': tao_vl('KimLoai', mau_rgb=(0.15, 0.15, 0.15), rough_v=0.5, kim=1.0),
}
for k in TEN_VL:
    me.materials.append(VAT_LIEU[k])

# ── 13. NƯỚNG AO vào UV thứ hai (kênh R) ──────────────────────────────────────────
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
sc.cycles.samples = 24 if NHANH else 128
w = bpy.data.worlds.new('Troi'); sc.world = w
w.light_settings.distance = 3.0          # AO chỉ tính trong 3 m: bóng góc, không tối cả mảng
for m in me.materials:
    n = m.node_tree.nodes['AO_TEX']
    m.node_tree.nodes.active = n
bpy.ops.object.bake(type='AO', margin=6, uv_layer='AO', use_clear=True)
# nâng nền AO một chút: 1 -> 1, 0 -> 0.12 (ánh sáng thật trên web còn bù thêm)
import numpy as np
px = np.empty(2048 * 2048 * 4, np.float32)
AO_IMG.pixels.foreach_get(px)
px = px.reshape(-1, 4)
v = 0.12 + 0.88 * px[:, 0]
px[:, 0] = px[:, 1] = px[:, 2] = v
AO_IMG.pixels.foreach_set(px.ravel())

# ── 13b. NƯỚNG VẾT Ố vào kênh G của cùng ảnh ──────────────────────────────
# glTF chỉ đọc kênh R làm AO, nên kênh G để trống được: cất "độ sạch" vào đó
# (1 = sạch, 0 = bẩn nhất). Trang web nhân màu vật liệu với kênh này.
# Không vẽ tay, tất cả tính từ hình khối:
#   · vệt nước chảy: bắn tia thẳng lên từ mặt tường, gặp gờ / bậu / ban công thì
#     nước nhỏ từ mép đó chảy thành vệt dọc, nhạt dần theo khoảng cách;
#   · ẩm chân tường: dưới 1.4 m, loang theo nhiễu;
#   · mốc, rêu: từng mảng trên mặt hướng lên trời (đỉnh gờ, bậu, mái, sân thượng);
#   · loang lổ chung: vệt lớn, nhẹ, cho tường không đều màu như mới quét vôi.
VET_O = bpy.data.images.new('VetO', 2048, 2048, alpha=False)
VET_O.colorspace_settings.name = 'Non-Color'
mb = bpy.data.materials.new('NuongVetO')
nt = mb.node_tree; ND = nt.nodes; LK = nt.links
for n in list(ND):
    ND.remove(n)


def noi(x, o):
    if isinstance(x, (int, float)):
        o.default_value = x
    else:
        LK.new(x, o)


def vec(x, y, z):
    c = ND.new('ShaderNodeCombineXYZ')
    for i, v in enumerate((x, y, z)):
        c.inputs[i].default_value = v
    return c.outputs[0]


def nhan_vec(v, k):
    m = ND.new('ShaderNodeVectorMath'); m.operation = 'MULTIPLY'
    LK.new(v, m.inputs[0]); m.inputs[1].default_value = k
    return m.outputs[0]


def nhieu_n(v, co, chi_tiet=4.0, nham=0.55):
    n = ND.new('ShaderNodeTexNoise'); n.noise_dimensions = '3D'
    LK.new(v, n.inputs['Vector'])
    n.inputs['Scale'].default_value = co
    n.inputs['Detail'].default_value = chi_tiet
    n.inputs['Roughness'].default_value = nham
    return n.outputs['Fac']


def doi(x, a, b, muot=True):
    """Map Range kẹp [0,1]: a -> 0, b -> 1 (a > b thì đảo chiều)."""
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
am = pt('MULTIPLY', doi(tachP.outputs[2], 1.4, 0.0),
        pt('ADD', 0.5, pt('MULTIPLY', nhieu_n(P_, 1.4), 0.5)))
reu = pt('MULTIPLY', doi(tachN.outputs[2], 0.6, 0.95),
         doi(nhieu_n(P_, 0.7, 6.0, 0.6), 0.38, 0.68))
loang = doi(nhieu_n(P_, 0.22, 3.0), 0.45, 0.75)
nen = pt('ADD', pt('MULTIPLY', am, 0.55), pt('MULTIPLY', reu, 0.5))
nen = pt('ADD', nen, pt('MULTIPLY', loang, 0.15))
nen = pt('ADD', nen, pt('MULTIPLY', pt('MULTIPLY', vet2, mat_dung), 0.22))
# R = bẩn nền, G = hoa văn vệt dọc, B = 1 đánh dấu điểm ảnh có mặt lưới
gop = ND.new('ShaderNodeCombineColor')
noi(nen, gop.inputs[0]); noi(vet, gop.inputs[1]); gop.inputs[2].default_value = 1.0
phat = ND.new('ShaderNodeEmission')
ra = ND.new('ShaderNodeOutputMaterial'); LK.new(phat.outputs[0], ra.inputs['Surface'])
t_vo = ND.new('ShaderNodeTexImage'); ND.active = t_vo
# vị trí và pháp tuyến cũng nướng bằng EMIT, tự mã hoá về 0..1 cho chắc
# (kiểu nướng POSITION / NORMAL của Cycles không ghi giá trị thô)
m_vt = ND.new('ShaderNodeVectorMath'); m_vt.operation = 'MULTIPLY_ADD'
LK.new(P_, m_vt.inputs[0]); m_vt.inputs[1].default_value = (0.01, 0.01, 0.01)
m_vt.inputs[2].default_value = (0.5, 0.5, 0.5)
m_pt = ND.new('ShaderNodeVectorMath'); m_pt.operation = 'MULTIPLY_ADD'
LK.new(N_, m_pt.inputs[0]); m_pt.inputs[1].default_value = (0.5, 0.5, 0.5)
m_pt.inputs[2].default_value = (0.5, 0.5, 0.5)


def anh_thuc(ten):
    im = bpy.data.images.new(ten, 2048, 2048, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    return im


def doc_anh(im):
    a = np.empty(2048 * 2048 * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(-1, 4)


# nướng trên một bản sao mang đúng một vật liệu, bản gốc tạm ẩn khỏi render
ban = ob.copy(); ban.data = ob.data.copy(); bpy.context.scene.collection.objects.link(ban)
ob.hide_render = True
ban.data.materials.clear(); ban.data.materials.append(mb)
for p_ in ban.data.polygons:
    p_.material_index = 0
ban.data.uv_layers.active = ban.data.uv_layers['AO']
ob.select_set(False); ban.select_set(True); bpy.context.view_layer.objects.active = ban
sc.cycles.samples = 4                     # chỉ là hàm của vị trí, không cần nhiều mẫu
anh_E, anh_P, anh_N = anh_thuc('NuongE'), anh_thuc('NuongP'), anh_thuc('NuongN')
for nguon, im in ((gop.outputs[0], anh_E), (m_vt.outputs[0], anh_P), (m_pt.outputs[0], anh_N)):
    LK.new(nguon, phat.inputs['Color'])
    t_vo.image = im
    bpy.ops.object.bake(type='EMIT', margin=6, uv_layer='AO', use_clear=True)
bpy.data.objects.remove(ban, do_unlink=True)
ob.hide_render = False; ob.select_set(True); bpy.context.view_layer.objects.active = ob

# Vệt nước chảy: từ mỗi điểm trên mặt đứng bắn tia thẳng lên. Trúng mặt dưới
# của gờ, bậu, ban công trong vòng 4 m -> nước nhỏ từ mép đó chảy xuống, đậm
# ngay dưới gờ rồi nhạt dần theo khoảng cách.
from mathutils.bvhtree import BVHTree
cay_bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [list(p_.vertices) for p_ in me.polygons])
E, Pp, Nn = doc_anh(anh_E), doc_anh(anh_P), doc_anh(anh_N)
Pp = (Pp[:, :3] - 0.5) * 100.0
Nn = Nn[:, :3] * 2 - 1
dung = np.nonzero((E[:, 2] > 0.5) & (np.abs(Nn[:, 2]) < 0.35))[0]
len_ = Vector((0, 0, 1))
giot = np.zeros(len(E), np.float32)
for i in dung:
    q = Pp[i]; n = Nn[i]
    goc = Vector((q[0] + n[0] * 0.025, q[1] + n[1] * 0.025, q[2] + 0.01))
    trung, _, _, d = cay_bvh.ray_cast(goc, len_, 4.0)
    if trung is not None:
        giot[i] = math.exp(-d / 1.7)
print('vệt chảy: bắn', len(dung), 'tia, trúng', int((giot > 0).sum()), 'giot tb', float(giot[dung].mean()))
tong = E[:, 0] + 1.35 * giot * (0.1 + 0.9 * E[:, 1])
px[:, 1] = np.where(E[:, 2] > 0.5, 1.0 - np.minimum(tong, 1.0), 1.0)
AO_IMG.pixels.foreach_set(px.ravel())
AO_IMG.filepath_raw = os.path.join(os.path.dirname(OUT), 'ao_nha_bat_giac.png')
AO_IMG.file_format = 'PNG'
AO_IMG.save()

# ── 14. XUẤT ─────────────────────────────────────────────────────────────
me.uv_layers.active = me.uv_layers['UVMap']
me.uv_layers['UVMap'].active_render = True
blend = os.path.splitext(OUT)[0] + '.blend'
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO',
                          export_jpeg_quality=85, export_yup=True, export_apply=False)
meta = {'ten': 'Nhà Bát Giác', 'tam_saban': [CX, -CY], 'mat': len(me.polygons),
        'cao_go_mai': Z_GO,
        # mặt bằng theo toạ độ three.js của chính mô hình (x, z), ngược chiều kim đồng hồ nhìn từ trên
        'mat_bang': [[round(p.x, 3), round(-p.y, 3)] for p in P]}
with open(os.path.splitext(OUT)[0] + '.json', 'w', encoding='utf-8') as f:
    json.dump(meta, f, ensure_ascii=False, indent=1)
print('đã xuất', OUT, meta)
