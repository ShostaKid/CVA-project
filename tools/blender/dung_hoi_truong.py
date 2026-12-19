"""Dựng Hội trường Thăng Long (cũ) rồi xuất .glb.

Chạy:  python dung_hoi_truong.py <thư mục texture> <tệp .glb ra> [--nhanh]

KHÔNG có ảnh mặt trước, nên đây là bản ghép từ các nguồn sau, có phần suy đoán:
  · mặt đông (quay ra tượng đài và sân trường, theo sơ đồ trường 2025): ghi chú
    trong js/app.js tả theo ảnh chụp: hàng cột tròn mảnh cao suốt hai tầng đội
    tấm mái bằng; tầng dưới lùi sau hàng cột là các bộ cửa xanh, trên mỗi bộ một
    vì kèo tam giác; tầng trên là mảng hoa gió; giữa gắn phù hiệu trường; hai đầu
    là trụ đặc bản to có ô chạm;
  · ba mặt còn lại: ảnh "Phía sau Hội trường Thăng Long" (Saostar 2021): hành lang
    hai tầng cột tròn mảnh, lan can gỗ, mảng hoa gió đóng khung, mái đua bê tông
    sâu đỡ bằng công-xon tam giác;
  · khối giữa: ảnh vệ tinh Esri thấy mái đỏ hai mái, sống chạy bắc - nam ở x ~ -80,
    trải x -90..-70, z 4..31.
Ghi chú: dự án cải tạo trường (khởi công 8/2025) phá dỡ hội trường cũ để xây mới.
"""
import math, os, sys
import bpy  # noqa: F401
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chung as C

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUT = ARGV[0], ARGV[1]
NHANH = '--nhanh' in ARGV

MB = C.MatBang([[-95.2, 0.8], [-94.8, 24.7], [-94.6, 38.2], [-65.4, 38.2], [-65.7, 0.4]])
S = MB.sang                     # (x, z) sa bàn -> 2D Blender của toà
DONG, BAC = Vector((1, 0)), Vector((0, 1))

# ── KÍCH THƯỚC (toạ độ sa bàn, mét) ──────────────────────────────────────
X_LOI0, X_LOI1, Z_LOI0, Z_LOI1 = -90.0, -70.0, 4.0, 31.0     # khối giữa mái dốc
X_HL, Z_HL0, Z_HL1 = -92.6, 1.4, 33.6                         # mép cột hành lang tây / bắc / nam
X_COT_TRUOC = -66.8                                           # hàng cột hiên trước
Z_NEN = 0.55            # cốt sàn
Z_SAN2 = 5.0            # sàn tầng 2 (mặt trên)
Z_MAI_BANG = 9.30       # đáy tấm mái bằng
Z_MAI_BANG1 = 9.75      # mặt trên tấm mái bằng
Z_LOI = 10.70           # đỉnh tường khối giữa (chân mái dốc)
DOC = math.radians(15)
DUA_HL = 1.30           # mái đua hành lang

VL = {'beTong': 2.0, 'voi': 1.0, 'hoaGio': None, 'lanCan': None, 'go': 1.0, 'cuaXanh': None, 'xanh': 1.0,
      'toi': 1.0, 'ngoi': 2.0, 'boMai': 1.0, 'sanMai': 3.0, 'nen': 3.0, 'phuHieu': 1.0}
G = C.Gom(VL)


def canh(p, q):
    return C.Canh(S(p), S(q))


def mat_tren(vl, x0, x1, z0, z1, y):
    """Mặt nằm ngang hướng lên trên vùng chữ nhật (toạ độ sa bàn)."""
    G.mat_huong(vl, [Vector((*S((x0, z0)), y)), Vector((*S((x1, z0)), y)),
                     Vector((*S((x1, z1)), y)), Vector((*S((x0, z1)), y))], Vector((0, 0, 1)))


def tam_ngang(x0, x1, z0, z1, y0, y1, vl_ben='beTong', vl_tren='sanMai', duoi=True):
    """Tấm bê tông nằm ngang (sàn, mái bằng) trên vùng chữ nhật."""
    c = (S((x0, z0)) + S((x1, z1))) / 2
    G.hop(vl_ben, c, DONG, y1 - y0, y0, abs(x1 - x0) / 2, abs(z1 - z0) / 2, day=duoi, tren=False)
    mat_tren(vl_tren, x0, x1, z0, z1, y1)


def mat_hoa_gio(c, u0, u1, ra, z0, z1):
    """Tấm hoa gió (alpha) hai mặt; UV theo ô 0.6 m."""
    uv = [(0, 0), ((u1 - u0) / 0.6, 0), ((u1 - u0) / 0.6, (z1 - z0) / 0.6), (0, (z1 - z0) / 0.6)]
    G.tam_canh('hoaGio', c, u0, u1, ra, z0, z1, uv=uv)


def lan_can(c, u0, u1, ra, z0):
    uv = [(0, 0), ((u1 - u0) / 0.5, 0), ((u1 - u0) / 0.5, 1), (0, 1)]
    G.tam_canh('lanCan', c, u0, u1, ra, z0, z0 + 1.0, uv=uv)
    G.hop_canh('go', c, u0, u1, ra - 0.05, ra + 0.05, z0 + 1.0, z0 + 1.07, day=True)       # tay vịn


def cot_tron(p2, z0, z1, r=0.22, mu=True):
    G.tron_xoay('voi', p2, z0, [(r + 0.04, 0), (r + 0.04, 0.12), (r, 0.16), (r * 0.9, z1 - z0 - 0.3),
                                (r * 0.9, z1 - z0 - 0.3), (r + 0.10 if mu else r * 0.9, z1 - z0)], doan=12)


def con_son(c, u, z_top, dai=1.25, cao=0.95, day=0.24):
    """Công-xon tam giác đỡ mái đua: áp mặt ngoài, từ cột vươn ra `dai`."""
    tam = [(0, z_top), (dai, z_top), (0, z_top - cao)]
    m0 = [c.W(u - day / 2, r, z) for r, z in tam]
    m1 = [c.W(u + day / 2, r, z) for r, z in tam]
    G.mat_huong('beTong', m0, Vector((-c.d.x, -c.d.y, 0)))
    G.mat_huong('beTong', m1, Vector((c.d.x, c.d.y, 0)))
    for k in range(3):
        q = [m0[k], m0[(k + 1) % 3], m1[(k + 1) % 3], m1[k]]
        G.mat_huong('beTong', q, sum(q, Vector()) / 4 - c.W(u, 0.3, z_top - 0.3))


def tuong_lo(c, z0, z1, lo, vl='beTong'):
    """Mặt tường cạnh c từ z0 tới z1, chừa các lỗ (u0, u1, za, zb)."""
    us = sorted({0.0, c.L} | {x for l in lo for x in l[:2]})
    zs = sorted({z0, z1} | {x for l in lo for x in l[2:]})
    for u0, u1 in zip(us, us[1:]):
        for za, zb in zip(zs, zs[1:]):
            um, zm = (u0 + u1) / 2, (za + zb) / 2
            if any(l[0] < um < l[1] and l[2] < zm < l[3] for l in lo):
                continue
            G.tu_giac(vl, c.W(u0, 0, za), c.W(u1, 0, za), c.W(u1, 0, zb), c.W(u0, 0, zb))


def ma_lo(c, u0, u1, za, zb, sau, vl='beTong', day='toi'):
    """Má lỗ cửa thụt sâu `sau`, đáy lòng tối (day=None thì không có đáy)."""
    G.tu_giac(vl, c.W(u0, 0, za), c.W(u0, -sau, za), c.W(u0, -sau, zb), c.W(u0, 0, zb))
    G.tu_giac(vl, c.W(u1, -sau, za), c.W(u1, 0, za), c.W(u1, 0, zb), c.W(u1, -sau, zb))
    G.tu_giac(vl, c.W(u0, -sau, zb), c.W(u1, -sau, zb), c.W(u1, 0, zb), c.W(u0, 0, zb))
    G.tu_giac(vl, c.W(u0, 0, za), c.W(u1, 0, za), c.W(u1, -sau, za), c.W(u0, -sau, za))
    if day:
        G.tam_canh(day, c, u0, u1, -sau, za, zb)


# ── 1. NỀN, SÀN TẦNG 2, MÁI BẰNG ─────────────────────────────────────────
tam_ngang(-93.4, -65.6, 0.6, 34.4, 0, Z_NEN, 'nen', 'nen', duoi=False)
for k in range(3):                                            # bậc thềm hiên trước
    tam_ngang(-65.6, -65.6 + 0.45 * (3 - k), 5.0 + k * 0.4, 29.8 - k * 0.4, 0, Z_NEN * (k + 1) / 3,
              'nen', 'nen', duoi=False)
# sàn tầng 2 hành lang (tây, bắc, nam)
for (x0, x1, z0, z1) in ((-92.9, X_LOI0, Z_HL0 - 0.3, Z_HL1 + 0.3), (X_LOI0, X_LOI1, Z_HL0 - 0.3, Z_LOI0),
                         (X_LOI0, X_LOI1, Z_LOI1, Z_HL1 + 0.3)):
    tam_ngang(x0, x1, z0, z1, Z_SAN2 - 0.3, Z_SAN2, 'beTong', 'nen')
# mái bằng hành lang + hiên trước, đua 1.3 m
E0, E1 = Z_HL0 - DUA_HL, Z_HL1 + DUA_HL
for (x0, x1, z0, z1) in ((X_HL - DUA_HL, X_LOI0, E0, E1), (X_LOI0, X_LOI1, E0, Z_LOI0),
                         (X_LOI0, X_LOI1, Z_LOI1, E1), (X_LOI1, X_COT_TRUOC + 1.0, E0, E1)):
    tam_ngang(x0, x1, z0, z1, Z_MAI_BANG, Z_MAI_BANG1)

# ── 2. KHỐI GIỮA: tường có cửa (hành lang che phía trước), tường diềm trên mái bằng ─
LOI = [canh((X_LOI0, Z_LOI1), (X_LOI1, Z_LOI1)), canh((X_LOI1, Z_LOI1), (X_LOI1, Z_LOI0)),
       canh((X_LOI1, Z_LOI0), (X_LOI0, Z_LOI0)), canh((X_LOI0, Z_LOI0), (X_LOI0, Z_LOI1))]
for i, c in enumerate(LOI):
    if i == 1:                                               # mặt đông: chỉ phần nhô trên mái hiên
        tuong_lo(c, Z_MAI_BANG1 - 0.05, Z_LOI, [])
        continue
    n = max(3, round(c.L / 4.5))
    lo = []
    for k in range(n):
        u = c.L * (k + 0.5) / n
        lo += [(u - 0.9, u + 0.9, Z_NEN, 3.3), (u - 0.8, u + 0.8, 6.0, 8.3)]
    tuong_lo(c, Z_NEN, Z_LOI, lo)
    for (u0, u1, za, zb) in lo:
        ma_lo(c, u0, u1, za, zb, 0.25, day=None)
        if za < 1:
            G.tam_canh('cuaXanh', c, u0, u1, -0.24, za, zb, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        else:
            G.tam_canh('toi', c, u0, u1, -0.24, za, zb)
            G.hop_canh('voi', c, u0 - 0.1, u1 + 0.1, -0.02, 0.08, za - 0.08, za, day=True)

# ── 3. MÁI DỐC khối giữa: hai mái, đầu hồi bắc và nam ───────────────────
DUA_M = 0.6
o = S((X_LOI0 - DUA_M, Z_LOI1 + DUA_M))
z0m = Z_LOI - DUA_M * math.tan(DOC)
r1, r2, goc, _ = C.mai_chop_hcn(G, o, DONG, BAC, 0, X_LOI1 - X_LOI0 + 2 * DUA_M, 0,
                                Z_LOI1 - Z_LOI0 + 2 * DUA_M, z0m, DOC, ho=(True, False, True, False))
xm = (X_LOI0 + X_LOI1) / 2
z_noc = Z_LOI + (xm - X_LOI0) * math.tan(DOC)
for zt, huong in ((Z_LOI0, BAC), (Z_LOI1, -BAC)):
    tri = [Vector((*S((X_LOI0, zt)), Z_LOI)), Vector((*S((X_LOI1, zt)), Z_LOI)), Vector((*S((xm, zt)), z_noc))]
    G.mat_huong('beTong', tri, Vector((*huong, 0)))
    # ô thoáng chớp ở đầu hồi
    cc = canh((X_LOI1, zt), (X_LOI0, zt)) if zt == Z_LOI0 else canh((X_LOI0, zt), (X_LOI1, zt))
    u = cc.L / 2
    G.hop_canh('toi', cc, u - 1.2, u + 1.2, 0, 0.03, Z_LOI + 0.4, Z_LOI + 1.4)
    for k in range(5):
        G.hop_canh('voi', cc, u - 1.25, u + 1.25, 0.02, 0.10, Z_LOI + 0.42 + k * 0.22, Z_LOI + 0.50 + k * 0.22)
# diềm mái hai bên
for xe in (X_LOI0 - DUA_M, X_LOI1 + DUA_M):
    c = canh((xe, Z_LOI1 + DUA_M), (xe, Z_LOI0 - DUA_M)) if xe > xm else canh((xe, Z_LOI0 - DUA_M), (xe, Z_LOI1 + DUA_M))
    G.hop_canh('beTong', c, 0, c.L, -0.05, 0.08, z0m - 0.28, z0m + 0.02, day=True)

# ── 4. HÀNH LANG TÂY / BẮC / NAM: cột tròn, lan can gỗ, hoa gió, công-xon ─
HL = [canh((X_HL, Z_HL0), (X_HL, Z_HL1)),                  # tây: bắc -> nam
      canh((X_LOI1, Z_HL0), (X_HL, Z_HL0)),                # bắc: đông -> tây
      canh((X_HL, Z_HL1), (X_LOI1, Z_HL1))]                # nam: tây -> đông
for j, c in enumerate(HL):
    n = max(2, round(c.L / 4.55))
    moc = [c.L * k / n for k in range(n + 1)]
    for k, u in enumerate(moc):
        cuoi_tuong = (j == 1 and k == 0) or (j == 2 and k == n)       # đầu giáp tường mặt trước
        if not cuoi_tuong:
            cot_tron(c.P2(u, 0), Z_NEN, Z_MAI_BANG)
            con_son(c, u, Z_MAI_BANG)
            G.hop_canh('voi', c, u - 0.16, u + 0.16, -0.25, 0.25, 6.25, Z_MAI_BANG)     # gân khung hoa gió
    for u0, u1 in zip(moc, moc[1:]):
        a, b_ = u0 + 0.2, u1 - 0.2
        lan_can(c, a, b_, 0.0, Z_SAN2)
        G.hop_canh('voi', c, a, b_, -0.25, 0.25, 6.10, 6.30, day=True)              # bậu dưới hoa gió
        mat_hoa_gio(c, a, b_, 0.0, 6.30, Z_MAI_BANG)
        G.hop_canh('beTong', c, u0, u1, -0.2, 0.2, Z_SAN2 - 0.32, Z_SAN2, day=True)  # dầm sàn

# ── 5. MẶT TRƯỚC (ĐÔNG): tường cửa xanh + hoa gió, hiên cột hai tầng ─────
FT = canh((X_LOI1, Z_HL1), (X_LOI1, Z_HL0))               # nam -> bắc, mặt hướng đông
SO_GIAN = 7
buoc = FT.L / SO_GIAN
giua = SO_GIAN // 2
lo = []
for k in range(SO_GIAN):
    u = buoc * (k + 0.5)
    lo.append((u - 1.2, u + 1.2, Z_NEN, 3.9))                # cửa xanh
    if k != giua:
        lo.append((u - buoc / 2 + 0.55, u + buoc / 2 - 0.55, 5.6, 8.6))   # hoa gió tầng trên
tuong_lo(FT, Z_NEN, Z_MAI_BANG, lo)
for (u0, u1, za, zb) in lo:
    if za < 1:
        ma_lo(FT, u0, u1, za, zb, 0.30, day=None)
        G.tam_canh('cuaXanh', FT, u0, u1, -0.28, za, zb, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        uc = (u0 + u1) / 2
        # vì kèo tam giác trên cửa
        G.lang_tru('xanh', FT, [(u0 - 0.1, zb + 0.06), (u0 + 0.12, zb + 0.06), (uc, zb + 0.62), (uc, zb + 0.82)], 0, 0.12)
        G.lang_tru('xanh', FT, [(uc, zb + 0.62), (u1 - 0.12, zb + 0.06), (u1 + 0.1, zb + 0.06), (uc, zb + 0.82)], 0, 0.12)
        G.hop_canh('xanh', FT, u0 - 0.1, u1 + 0.1, 0, 0.14, zb, zb + 0.08, day=True)
    else:
        ma_lo(FT, u0, u1, za, zb, 0.40)
        mat_hoa_gio(FT, u0, u1, -0.06, za, zb)
        G.hop_canh('voi', FT, u0 - 0.14, u1 + 0.14, 0, 0.10, za - 0.14, za, day=True)
        G.hop_canh('voi', FT, u0 - 0.14, u1 + 0.14, 0, 0.10, zb, zb + 0.14, day=True)
# đai sàn tầng 2 chạy ngang mặt trước
G.hop_canh('voi', FT, 0, FT.L, 0, 0.12, Z_SAN2 - 0.35, Z_SAN2, day=True)
# phù hiệu trường ở gian giữa
u = buoc * (giua + 0.5)
G.hop_canh('voi', FT, u - 1.35, u + 1.35, 0, 0.14, 5.5, 8.7)
dia = [(u + 0.85 * math.cos(2 * math.pi * t / 20), 7.1 + 0.85 * math.sin(2 * math.pi * t / 20)) for t in range(20)]
G.lang_tru('phuHieu', FT, dia, 0.14, 0.22)
vanh = [(u + 0.6 * math.cos(2 * math.pi * t / 20), 7.1 + 0.6 * math.sin(2 * math.pi * t / 20)) for t in range(20)]
G.lang_tru('voi', FT, vanh, 0.22, 0.24)
# hàng cột hiên: cột tròn cao suốt hai tầng, hai đầu là trụ đặc có ô chạm
HC = canh((X_COT_TRUOC, Z_HL1), (X_COT_TRUOC, Z_HL0))
for k in range(SO_GIAN + 1):
    u = min(HC.L - 0.55, max(0.55, buoc * k))
    if k in (0, SO_GIAN):
        G.hop_canh('voi', HC, u - 0.55, u + 0.55, -0.55, 0.55, Z_NEN, Z_MAI_BANG)
        for f in (0.32, 0.64):
            zc = Z_NEN + (Z_MAI_BANG - Z_NEN) * f
            G.hop_canh('beTong', HC, u - 0.34, u + 0.34, 0.55, 0.60, zc - 0.9, zc + 0.9)
            G.hop_canh('voi', HC, u - 0.22, u + 0.22, 0.60, 0.64, zc - 0.7, zc + 0.7)
    else:
        cot_tron(HC.P2(u, 0), Z_NEN, Z_MAI_BANG, r=0.32)
G.hop_canh('voi', HC, -0.2, HC.L + 0.2, -0.3, 1.05, Z_MAI_BANG - 0.25, Z_MAI_BANG, day=True)   # dầm đỡ mép mái

# ══ VẬT LIỆU + NƯỚNG + XUẤT ═════════════════════════════════════════════
ob = C.tao_doi_tuong(G, 'HoiTruong')
CO = 2048
AO = C.anh_ao('AO_HoiTruong', CO)
V = C.VatLieu(TEX, AO)
VAT = {
    'beTong': V.tao('BeTong', 'be_tong_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'voi': V.tao('VoiTrang', 'voi_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'hoaGio': V.tao('HoaGio', 'hoa_gio.png', nor='hoa_gio_nor.jpg', rough_v=0.9, alpha=True, hai_mat=True),
    'lanCan': V.tao('LanCanGo', 'lan_can_go.png', rough_v=0.7, alpha=True, hai_mat=True),
    'go': V.tao('GoNau', mau_rgb=(0.11, 0.06, 0.03), rough_v=0.7),
    'cuaXanh': V.tao('CuaXanh', 'cua_xanh.jpg', nor='cua_xanh_nor.jpg', rough_v=0.55),
    'xanh': V.tao('SonXanh', mau_rgb=(0.035, 0.16, 0.12), rough_v=0.6),
    'toi': V.tao('TrongNha', mau_rgb=(0.02, 0.02, 0.018), rough_v=0.95),
    'ngoi': V.tao('Ngoi', 'ngoi_mau.jpg', nor='roof_tiles_14_nor_gl.jpg', rough='roof_tiles_14_rough.jpg'),
    'boMai': V.tao('BoMai', mau_rgb=(0.17, 0.065, 0.04), rough_v=0.85),
    'sanMai': V.tao('SanThuong', 'dirty_concrete_diff.jpg', nor='dirty_concrete_nor_gl.jpg',
                    rough='dirty_concrete_rough.jpg'),
    'nen': V.tao('NenGach', 'dirty_concrete_diff.jpg', nor='dirty_concrete_nor_gl.jpg', rough_v=0.9,
                 nhan=(0.95, 0.82, 0.72)),
    'phuHieu': V.tao('PhuHieu', mau_rgb=(0.04, 0.20, 0.42), rough_v=0.4),
}
for k in G.TEN:
    ob.data.materials.append(VAT[k])
C.nuong_ao_vet_o(ob, AO, os.path.join(os.path.dirname(os.path.abspath(OUT)), 'ao_hoi_truong.png'),
                 mau=24 if NHANH else 128, cao_am=1.2, ban_nen=1.0, giot_dam=1.2)
C.xuat(ob, OUT, {'ten': 'Hội trường Thăng Long', 'tam_saban': [MB.CX, -MB.CY], 'cao_tuong': Z_LOI,
                 'mat_bang': [[round(p.x, 3), round(-p.y, 3)] for p in MB.P]})
