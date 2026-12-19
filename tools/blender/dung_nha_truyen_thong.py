"""Dựng Nhà truyền thống (nhà ở Hiệu phó trường Bảo hộ, 1913) rồi xuất .glb.

Chạy:  python dung_nha_truyen_thong.py <thư mục texture> <tệp .glb ra> [--nhanh]

Theo ảnh báo Người Đô Thị (2018, mặt bắc, nhìn từ phía hồ):
  · nhà 2 tầng tường vàng nghệ; tầng trệt kẻ mạch ngang, tầng trên trát phẳng;
  · đai vôi trắng có hoa văn chữ triện chạy quanh nhà ở cao độ sàn tầng 2;
  · gian giữa lệch về phía tây nhô ra, có mái đầu hồi riêng, dưới mái là khung
    gỗ cong sơn trắng; tầng trệt gian này là cửa chính, hai bên trụ vôi trắng;
  · cửa sổ mở cánh chớp xanh; ô tường mù khung trắng ở tầng trên phía tây;
  · mái ngói chóp, diềm gỗ nâu sẫm, công-xon gỗ đỡ mái đua, ống khói phía đông,
    máng và ống thoát nước màu sáng ở các góc.
Mặt bằng: DULIEU.nhaCVA "Nhà truyền thống" (OSM), nắn về hình chữ nhật 13.4 x 8 m.
"""
import math, os, sys
import bpy  # noqa: F401  (nạp bpy trước thì mới có mathutils)
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chung as C

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, OUT = ARGV[0], ARGV[1]
NHANH = '--nhanh' in ARGV

MB = C.MatBang([[-103.3, 10.2], [-116.7, 10.4], [-116.6, 18.4], [-103.2, 18.3]])
# trục nhà: a hướng đông (theo cạnh nam OSM), b hướng bắc
a = (MB.sang((-103.2, 18.3)) - MB.sang((-116.6, 18.4))).normalized()
b = Vector((-a.y, a.x))
A, B = 6.7, 4.0                                   # nửa dài đông-tây, nửa sâu bắc-nam


def R(s, t):
    return a * s + b * t


# ── CAO ĐỘ ───────────────────────────────────────────────────────────────
Z_CHAN = 0.30          # gờ chân nhà
Z_DAI0, Z_DAI1 = 3.20, 3.60      # đai hoa văn (sàn tầng 2)
Z_TUONG = 7.20         # đỉnh tường = đáy diềm mái
Z_MAI = 7.35           # chân mái ngói ở mép mái đua
DUA = 0.75             # mái đua
DOC = math.radians(32)
SAU = 0.28             # dày tường lộ ở má cửa
NHO = 0.70             # gian giữa nhô ra
U_GIAN = (5.4, 9.0)    # gian giữa trên cạnh bắc, đo từ góc đông bắc

VL = {'vang': 2.0, 'vangRanh': 2.0, 'voi': 1.0, 'hoaVan': 0.4, 'ngoi': 2.0, 'boMai': 1.0,
      'go': 1.0, 'chop': None, 'toi': 1.0, 'cuaGo': None, 'ongNuoc': 1.0}
G = C.Gom(VL)

# Đường bao có gian nhô (ngược chiều kim đồng hồ): TN, ĐN, ĐB, gian giữa, TB
SW, SE, NE, NW = R(-A, -B), R(A, -B), R(A, B), R(-A, B)
dB = -a                                               # cạnh bắc chạy từ đông sang tây
g0 = NE + dB * U_GIAN[0]
g3 = NE + dB * U_GIAN[1]
g1, g2 = g0 + b * NHO, g3 + b * NHO
VIEN = [SW, SE, NE, g0, g1, g2, g3, NW]
CANH = [C.Canh(VIEN[i], VIEN[(i + 1) % len(VIEN)], i) for i in range(len(VIEN))]
# chỉ số cạnh: 0 nam, 1 đông, 2 bắc-đông, 3 má gian đông, 4 mặt gian, 5 má gian tây, 6 bắc-tây, 7 tây


# ── Ô CỬA theo cạnh: (tâm u, rộng, z0, z1, kiểu) ─────────────────────────
def deu(L, n):
    return [L * (k + 0.5) / n for k in range(n)]


CUA = {i: [] for i in range(8)}
for u in deu(CANH[0].L, 4):
    CUA[0] += [(u, 1.2, 1.00, 2.60, 'so'), (u, 1.15, 4.30, 6.30, 'so')]
for i in (1, 7):
    for u in deu(CANH[i].L, 2):
        CUA[i] += [(u, 1.2, 1.00, 2.60, 'so'), (u, 1.15, 4.30, 6.30, 'so')]
for u in (1.5, 4.0):
    CUA[2] += [(u, 1.2, 1.00, 2.60, 'so'), (u, 1.15, 4.30, 6.30, 'so')]
CUA[4] += [(1.8, 1.30, Z_CHAN, 2.80, 'chinh'), (1.8, 1.20, 4.20, 6.40, 'vom')]
CUA[6] += [(2.2, 1.2, 1.00, 2.60, 'so'), (2.2, 1.30, 4.30, 6.30, 'mu')]


def vl_tuong(z):
    return 'vangRanh' if z < Z_DAI0 else 'vang'


# ── TƯỜNG có lỗ, má cửa, khung, bậu, cánh chớp mở ───────────────────────
for c in CANH:
    lo = [(u - w / 2, u + w / 2, z0, z1) for (u, w, z0, z1, k) in CUA[c.i] if k != 'mu']
    us = sorted({0.0, c.L} | {x for l in lo for x in l[:2]})
    zs = sorted({Z_CHAN, Z_DAI0, Z_TUONG} | {x for l in lo for x in l[2:]})
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            um, zm = (u0 + u1) / 2, (z0 + z1) / 2
            if any(l[0] < um < l[1] and l[2] < zm < l[3] for l in lo):
                continue
            G.tu_giac(vl_tuong(zm), c.W(u0, 0, z0), c.W(u1, 0, z0), c.W(u1, 0, z1), c.W(u0, 0, z1))

    for (uc, w, z0, z1, kieu) in CUA[c.i]:
        u0, u1 = uc - w / 2, uc + w / 2
        if kieu == 'mu':                      # ô tường mù: chỉ khung vôi nổi
            for (a0, a1, b0, b1) in ((u0 - .12, u0, z0, z1), (u1, u1 + .12, z0, z1),
                                     (u0 - .12, u1 + .12, z0 - .12, z0), (u0 - .12, u1 + .12, z1, z1 + .12)):
                G.hop_canh('voi', c, a0, a1, 0, 0.05, b0, b1)
            continue
        mv = 'voi' if kieu == 'chinh' else vl_tuong((z0 + z1) / 2)
        sau = SAU if kieu != 'chinh' else 0.22
        # má cửa (lộ dày tường), rồi lòng nhà tối phía sau
        for (d0, d1, vl) in ((0, -sau, mv), (-sau, -0.75, 'toi')):
            G.tu_giac(vl, c.W(u0, d0, z0), c.W(u0, d1, z0), c.W(u0, d1, z1), c.W(u0, d0, z1))
            G.tu_giac(vl, c.W(u1, d1, z0), c.W(u1, d0, z0), c.W(u1, d0, z1), c.W(u1, d1, z1))
            G.tu_giac(vl, c.W(u0, d1, z1), c.W(u1, d1, z1), c.W(u1, d0, z1), c.W(u0, d0, z1))
            G.tu_giac(vl, c.W(u0, d0, z0), c.W(u1, d0, z0), c.W(u1, d1, z0), c.W(u0, d1, z0))
        if kieu == 'chinh':
            G.tam_canh('cuaGo', c, u0, u1, -sau + 0.02, z0, z1, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            # trụ vôi hai bên, đầu trụ cuộn, mái che nhỏ dạng trán tam giác sẫm
            for s in (-1, 1):
                uu = uc + s * (w / 2 + 0.22)
                G.hop_canh('voi', c, uu - 0.13, uu + 0.13, 0, 0.09, Z_CHAN, 2.86)
                G.hop_canh('voi', c, uu - 0.19, uu + 0.19, 0, 0.15, 2.86, 3.04, day=True)
                G.tron_xoay('voi', c.P2(uu, 0.16), 2.62, [(0.0, 0), (0.08, 0.02), (0.11, 0.12),
                                                         (0.08, 0.22), (0.0, 0.24)], doan=8)
            G.hop_canh('go', c, uc - 1.0, uc + 1.0, 0, 0.30, 3.04, 3.12, day=True)
            G.lang_tru('go', c, [(uc - 0.95, 3.12), (uc + 0.95, 3.12), (uc, 3.55)], 0, 0.14)
            G.hop_canh('voi', c, uc - 0.30, uc + 0.30, 0.14, 0.17, 3.18, 3.40)     # biển tên
            continue
        G.tam_canh('toi', c, u0, u1, -0.75, z0, z1)
        # khung vôi + bậu cửa
        G.hop_canh('voi', c, u0 - 0.12, u0, 0, 0.04, z0, z1 + 0.12)
        G.hop_canh('voi', c, u1, u1 + 0.12, 0, 0.04, z0, z1 + 0.12)
        G.hop_canh('voi', c, u0 - 0.12, u1 + 0.12, 0, 0.04, z1, z1 + 0.12)
        G.hop_canh('voi', c, u0 - 0.16, u1 + 0.16, -0.05, 0.09, z0 - 0.07, z0, day=True)
        # hai cánh chớp mở vào trong lòng cửa, nghiêng 62 độ
        g = math.radians(62)
        for s, uu in ((1, u0 + 0.03), (-1, u1 - 0.03)):
            p = c.P2(uu, -0.08)
            huong = (c.d * s * math.cos(g) - c.n * math.sin(g)).normalized()
            G.hop('chop', p + huong * (w / 4), huong, z1 - z0 - 0.04, z0 + 0.02, w / 4 - 0.02, 0.02)
        if kieu == 'vom':                     # cửa giữa tầng trên: mi cong + đá khoá
            ten, day_ = 0.32, w + 0.5
            Rv = (day_ / 2) ** 2 / (2 * ten) + ten / 2
            a0 = math.asin((day_ / 2) / Rv)
            tz = z1 + 0.12 + ten - Rv
            ngoai = [(uc + Rv * math.sin(-a0 + 2 * a0 * t / 10), tz + Rv * math.cos(-a0 + 2 * a0 * t / 10)) for t in range(11)]
            trong = [(uc + (Rv - 0.14) * math.sin(-a0 + 2 * a0 * t / 10), tz + (Rv - 0.14) * math.cos(-a0 + 2 * a0 * t / 10)) for t in range(11)]
            for t in range(10):
                G.lang_tru('voi', c, [trong[t], trong[t + 1], ngoai[t + 1], ngoai[t]], 0, 0.07)
            G.lang_tru('voi', c, [(uc - 0.11, z1 + 0.1), (uc + 0.11, z1 + 0.1), (uc + 0.15, z1 + 0.5),
                                  (uc - 0.15, z1 + 0.5)], 0, 0.10)

# ── GỜ CHÂN + ĐAI HOA VĂN chạy quanh nhà (cả gian nhô) ──────────────────
MB.phao(G, [(0, 0.0), (0.05, 0.0), (0.05, Z_CHAN), (0, Z_CHAN)], ['voi'], P=VIEN)
MB.phao(G, [(0, Z_DAI0 - 0.06), (0.09, Z_DAI0 - 0.06), (0.09, Z_DAI0), (0.06, Z_DAI0),
            (0.06, Z_DAI1), (0.10, Z_DAI1), (0.10, Z_DAI1 + 0.08), (0, Z_DAI1 + 0.08)],
        ['voi', 'voi', 'voi', 'hoaVan', 'voi', 'voi', 'voi'], P=VIEN)
# nẹp vôi đứng ở bốn góc gian nhô
for c in (CANH[4],):
    for u0, u1 in ((0, 0.20), (c.L - 0.20, c.L)):
        G.hop_canh('voi', c, u0, u1, 0, 0.035, Z_CHAN, Z_TUONG)

# ── MÁI CHÍNH: chóp, đua 0.75 m; trần diềm gỗ, công-xon, máng, ống ─────────
o = R(-A - DUA, -B - DUA)
r1, r2, goc, _ = C.mai_chop_hcn(G, o, a, b, 0, 2 * (A + DUA), 0, 2 * (B + DUA), Z_MAI, DOC)
NGOAI = [R(-A - DUA, -B - DUA), R(A + DUA, -B - DUA), R(A + DUA, B + DUA), R(-A - DUA, B + DUA)]
TRONG = [SW, SE, NE, NW]
for i in range(4):
    P0, Q0 = NGOAI[i], NGOAI[(i + 1) % 4]
    L_ = (Q0 - P0).length
    d_ = (Q0 - P0) / L_
    n_ = Vector((d_.y, -d_.x))                     # ra ngoài
    # cạnh bắc ngắt ở gian nhô (gian có mái hồi riêng)
    doan = [(0, L_)]
    if i == 2:
        doan = [(0, U_GIAN[0] + DUA - 0.45), (U_GIAN[1] + DUA + 0.45, L_)]
    for (s0, s1) in doan:
        p, q = P0 + d_ * s0, P0 + d_ * s1
        pi = TRONG[i] if s0 == 0 else p - n_ * DUA
        qi = TRONG[(i + 1) % 4] if s1 == L_ else q - n_ * DUA
        # trần mái đua (gỗ, nhìn từ dưới)
        G.mat_huong('go', [Vector((pi.x, pi.y, Z_TUONG)), Vector((qi.x, qi.y, Z_TUONG)),
                           Vector((q.x, q.y, Z_MAI - 0.12)), Vector((p.x, p.y, Z_MAI - 0.12))], Vector((0, 0, -1)))
        # diềm gỗ
        G.mat_huong('go', [Vector((p.x, p.y, Z_MAI - 0.12)), Vector((q.x, q.y, Z_MAI - 0.12)),
                           Vector((q.x, q.y, Z_MAI + 0.04)), Vector((p.x, p.y, Z_MAI + 0.04))],
                    Vector((n_.x, n_.y, 0)))
        # máng xối
        pp, qq = p + n_ * 0.07, q + n_ * 0.07
        G.ong('ongNuoc', Vector((pp.x, pp.y, Z_MAI - 0.06)), Vector((qq.x, qq.y, Z_MAI - 0.06)), 0.07)
# ống thoát nước ở bốn góc: từ máng xuống đất, sát tường
for i, gc in enumerate(TRONG):
    ra = gc.normalized()
    p = gc + ra * 0.12
    G.ong('ongNuoc', Vector((p.x, p.y, 0.05)), Vector((p.x, p.y, Z_MAI - 0.1)), 0.05)
    pn = NGOAI[i] + (gc - NGOAI[i]) * 0.0
    G.ong('ongNuoc', Vector((p.x, p.y, Z_MAI - 0.1)), Vector((pn.x, pn.y, Z_MAI - 0.08)), 0.05)
# công-xon gỗ đỡ mái đua: tam giác vuông áp tường


def con_son(c, u, ra1=0.62, cao=0.55, day=0.12):
    tam = [(0, Z_TUONG), (ra1, Z_TUONG), (0.04, Z_TUONG - cao), (0, Z_TUONG - cao)]
    mat0 = [c.W(u - day / 2, r, z) for r, z in tam]
    mat1 = [c.W(u + day / 2, r, z) for r, z in tam]
    G.mat_huong('go', mat0, Vector((-c.d.x, -c.d.y, 0)))
    G.mat_huong('go', mat1, Vector((c.d.x, c.d.y, 0)))
    for k in range(4):
        q = [mat0[k], mat0[(k + 1) % 4], mat1[(k + 1) % 4], mat1[k]]
        mid = sum(q, Vector()) / 4
        G.mat_huong('go', q, mid - c.W(u, 0.2, Z_TUONG - 0.2))


for i in (0, 1, 2, 6, 7):
    c = CANH[i]
    n = max(2, round(c.L / 1.7))
    for k in range(n + 1):
        u = 0.25 + (c.L - 0.5) * k / n
        con_son(c, u)

# ── GIAN GIỮA: đầu hồi riêng, mái 45 độ, khung gỗ cong trắng dưới mái ─────
cg = CANH[4]
s_mid = cg.L / 2
DOC_G = math.radians(45)
Z_DINH = Z_TUONG + s_mid * math.tan(DOC_G)          # đỉnh tường hồi
DUA_G = 0.40
# tường hồi tam giác
G.mat_huong('vang', [cg.W(0, 0, Z_TUONG), cg.W(cg.L, 0, Z_TUONG), cg.W(s_mid, 0, Z_DINH)], Vector((cg.n.x, cg.n.y, 0)))
# hai mặt mái hồi, chạy từ đầu hồi (đua 0.5) lùi vào trong mái chính
for s in (-1, 1):
    ue = s_mid + s * (s_mid + DUA_G)
    ze = Z_TUONG + 0.12 - DUA_G * math.tan(DOC_G)
    zr = Z_DINH + 0.12
    m = [cg.W(ue, 0.5, ze), cg.W(s_mid, 0.5, zr), cg.W(s_mid, -3.6, zr), cg.W(ue, -3.6, ze)]
    G.mai_ngoi(m)
    G.ngoi_noc(cg.W(ue, 0.5, ze), cg.W(s_mid, 0.5, zr))
    # ván gió (diềm hồi) sẫm
    va = [cg.W(ue, 0.5, ze - 0.2), cg.W(s_mid, 0.5, zr - 0.2), cg.W(s_mid, 0.5, zr), cg.W(ue, 0.5, ze)]
    G.mat_huong('go', va, Vector((cg.n.x, cg.n.y, 0)))
    G.mat_huong('go', [cg.W(ue, 0.5, ze - 0.2), cg.W(s_mid, 0.5, zr - 0.2), cg.W(s_mid, 0, Z_DINH - 0.05),
                       cg.W(ue, 0, Z_TUONG + 0.05 - DUA_G)], Vector((0, 0, -1)))
G.ngoi_noc(cg.W(s_mid, 0.5, Z_DINH + 0.12), cg.W(s_mid, -3.6, Z_DINH + 0.12))
# khung gỗ cong (sơn trắng) ôm dưới mái hồi
RX, RZ, ZC = s_mid - 0.22, 1.30, Z_TUONG - 0.25
for t in range(14):
    g_a, g_b = math.pi * t / 14, math.pi * (t + 1) / 14
    p = [(s_mid + RX * math.cos(g_a), ZC + RZ * math.sin(g_a)), (s_mid + RX * math.cos(g_b), ZC + RZ * math.sin(g_b)),
         (s_mid + (RX - 0.13) * math.cos(g_b), ZC + (RZ - 0.13) * math.sin(g_b)),
         (s_mid + (RX - 0.13) * math.cos(g_a), ZC + (RZ - 0.13) * math.sin(g_a))]
    G.lang_tru('voi', cg, p, 0, 0.09)

# ── ỐNG KHÓI phía đông, sau mép mái bắc 1.6 m ─────────────────────────────
ok = R(A - 2.6, B - 1.6)
z_mai_o = Z_MAI + (B + DUA - (B - 1.6)) * math.tan(DOC)
G.hop('vang', ok, a, z_mai_o + 1.25 - 7.6, 7.6, 0.32, 0.32)
G.hop('voi', ok, a, 0.10, z_mai_o + 1.25, 0.40, 0.40, day=True)
G.hop('voi', ok, a, 0.12, z_mai_o + 1.35, 0.26, 0.26)

# ── NỀN: bậc thềm trước cửa chính ────────────────────────────────────────
for k in range(2):                                  # bậc dưới rộng, bậc trên hẹp
    G.hop_canh('voi', cg, s_mid - 1.1 + k * 0.15, s_mid + 1.1 - k * 0.15, 0, 0.75 - k * 0.32,
               0, 0.15 * (k + 1))

# ══ VẬT LIỆU + NƯỚNG + XUẤT ═════════════════════════════════════════════
ob = C.tao_doi_tuong(G, 'NhaTruyenThong')
CO = 1024
AO = C.anh_ao('AO_NhaTruyenThong', CO)
V = C.VatLieu(TEX, AO)
VAT = {
    'vang': V.tao('TuongVang', 'vang_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'vangRanh': V.tao('ChanVang', 'vang_ranh_mau.jpg', nor='vang_ranh_nor.jpg', rough_v=0.9),
    'voi': V.tao('VoiTrang', 'voi_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'hoaVan': V.tao('DaiHoaVan', 'hoa_van.jpg', nor='hoa_van_nor.jpg', rough_v=0.85),
    'ngoi': V.tao('Ngoi', 'ngoi_mau.jpg', nor='roof_tiles_14_nor_gl.jpg', rough='roof_tiles_14_rough.jpg'),
    'boMai': V.tao('BoMai', mau_rgb=(0.17, 0.065, 0.04), rough_v=0.85),
    'go': V.tao('GoNau', mau_rgb=(0.085, 0.040, 0.020), rough_v=0.7),
    'chop': V.tao('CuaChop', 'chop_mau.jpg', nor='chop_nor.jpg', rough_v=0.6),
    'toi': V.tao('TrongNha', mau_rgb=(0.02, 0.02, 0.018), rough_v=0.95),
    'cuaGo': V.tao('CuaGo', mau_rgb=(0.07, 0.035, 0.018), rough_v=0.6),
    'ongNuoc': V.tao('OngNuoc', mau_rgb=(0.62, 0.62, 0.58), rough_v=0.5),
}
for k in G.TEN:
    ob.data.materials.append(VAT[k])
C.nuong_ao_vet_o(ob, AO, os.path.join(os.path.dirname(os.path.abspath(OUT)), 'ao_nha_truyen_thong.png'),
                 mau=24 if NHANH else 128, cao_am=1.0, ban_nen=0.55, giot_dam=0.6)   # trùng tu 2018: còn mới
C.xuat(ob, OUT, {'ten': 'Nhà truyền thống', 'tam_saban': [MB.CX, -MB.CY], 'cao_tuong': Z_TUONG,
                 'mat_bang': [[round(p.x, 3), round(-p.y, 3)] for p in VIEN]})
