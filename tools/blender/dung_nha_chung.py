"""Bộ dựng CHUNG cho các dãy nhà kiểu Pháp trong trường (A, B, C, D, E, H, K, S, T,
Nhà thể chất và các khối phụ), đọc thông số từ DULIEU.nhaCVA rồi xuất .glb.

Chạy:  python dung_nha_chung.py <thư mục texture> <nha.json> <mã toà> <tệp .glb ra> [--nhanh]
       (nha.json do `node tools/blender/xuat_nha.js` sinh; mã toà là "ma" như Nha_A,
        hoặc số thứ tự trong DULIEU.nhaCVA)

Cùng một bộ quy tắc cho mọi toà, theo lối các dãy nhà Trường Bưởi trong ảnh:
  · chân nhà giả đá, tường vôi vàng (tầng trệt kẻ mạch ngang), đai vôi trắng ở mỗi
    cao độ sàn, phào lớn dưới chân mái;
  · mỗi cạnh tường chia ô cửa theo matTien.buocCot; cửa có má tường dày, khung và bậu
    vôi trắng, cánh chớp xanh: đóng thì áp sát ô cửa, mở thì gập ra ốp hai bên tường;
    matTien.vom thì trên cửa có mi cong và đá khoá;
  · cửa chính ở gian giữa cạnh dài nhất, có bậc thềm;
  · chiTiet "hien-vom" (E, A, B, S): hành lang vòm cuốn tầng trệt chạy suốt cạnh dài
    nhất, trên là sân tầng hai có lan can hoa thị;
    chiTiet "hien-cot" (C, T): hiên cột gỗ xanh có thanh chống, mái hiên ngói một mái;
  · mái ngói chóp: mặt bằng chia thành các thanh chữ nhật theo trục nhà, mỗi thanh một
    mái chóp; thanh hẹp kéo dài cắm vào thanh rộng nên hai mái giao nhau thành khe mái
    như mái thật; trần diềm gỗ, bờ nóc bờ chảy ngói bò, ống thoát nước ở góc nhà.
Nướng AO + vết ố như các toà khác (chung.nuong_ao_vet_o).
"""
import math, os, sys, json
import bpy  # noqa: F401
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chung as C

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
TEX, SPEC, MA, OUT = ARGV[0], ARGV[1], ARGV[2], ARGV[3]
NHANH = '--nhanh' in ARGV
DS = json.load(open(SPEC, encoding='utf-8'))
S = next(b for b in DS if b['ma'] == MA or str(b['i']) == MA)
print('dựng', S['ma'], S['ten'] or '(khối phụ)', S['tang'], 'tầng', S['chiTiet'])


# ── MẶT BẰNG: bỏ điểm thừa của OSM (cạnh vụn, điểm thẳng hàng) ──────────
def don(mb):
    P = [tuple(p) for p in mb]
    doi = True
    while doi and len(P) > 3:
        doi = False
        for i in range(len(P)):
            a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
            ab = (b[0] - a[0], b[1] - a[1]); bc = (c[0] - b[0], c[1] - b[1])
            la, lb = math.hypot(*ab), math.hypot(*bc)
            if la < 0.6:
                del P[i]; doi = True; break
            sin_ = (ab[0] * bc[1] - ab[1] * bc[0]) / (la * lb + 1e-9)
            if abs(sin_) < math.sin(math.radians(9)):
                del P[i]; doi = True; break
    return P


MB = C.MatBang(don(S['matBang']), tam=S['tam'])
VIEN = MB.P
CANH = MB.canh
TANG, H = S['tang'], S['caoTang']
MT = S['matTien']
BUOC = MT.get('buocCot', 3.4)
RW, RH = MT.get('rongCua', 1.4), MT.get('caoCua', 2.2)
VOM, HIEN_LANG = bool(MT.get('vom')), bool(MT.get('hienLang'))
CHI_TIET = S['chiTiet']
CU = S.get('tuGD', 5) <= 1                      # dãy nhà thời Pháp: cũ, bẩn hơn

Z_CHAN = 0.45                                    # mặt chân nhà
Z_T = TANG * H                                   # đỉnh tường
DUA = 0.85 if TANG > 1 else 0.75                 # mái đua
Z_E = Z_T + 0.12                                 # chân mái ở mép đua
SAU = 0.28                                       # dày tường lộ ra ở má cửa

i_truoc = max(range(len(CANH)), key=lambda k: CANH[k].L)     # mặt tiền = cạnh dài nhất

VL = {'vang': 2.0, 'vangRanh': 2.0, 'voi': 1.0, 'chan': 1.2, 'ngoi': 2.0, 'boMai': 1.0,
      'go': 1.0, 'goXanh': 1.0, 'chop': 1.0, 'cua': None, 'toi': 1.0, 'lanCan': 0.9,
      'ongNuoc': 1.0}
G = C.Gom(VL)
UV1 = [(0, 0), (1, 0), (1, 1), (0, 1)]


def vl_tuong(z):
    return 'vangRanh' if (TANG > 1 and z < H) else 'vang'


# ── Ô CỬA: (tâm u, rộng, z0, z1, kiểu) cho từng cạnh ────────────────────
def cua_canh(c):
    ra = []
    if c.L < RW + 1.0:
        return ra
    so = int((c.L - 1.2) // BUOC)
    if so < 1:
        so = 1
    us = [c.L * (k + 0.5) / so for k in range(so)]
    le = max(0.6, min(2.6, (H - RH) * 0.42))       # khoảng từ sàn tới bậu cửa
    hien = CHI_TIET in ('hien-vom', 'hien-cot') and c.i == i_truoc
    for f in range(TANG):
        for k, u in enumerate(us):
            if f == 0 and HIEN_LANG and hien:          # cửa đi ra hành lang
                ra.append((u, RW, Z_CHAN, min(Z_CHAN + RH + 1.1, H - 0.9), 'di'))
                continue
            z0 = f * H + le + (Z_CHAN if f == 0 else 0.0)
            z1 = min(z0 + RH, (f + 1) * H - (0.75 if VOM else 0.45))
            if z1 - z0 < 0.8:
                continue
            ra.append((u, RW, z0, z1, 'so'))
    # cửa chính: gian giữa mặt tiền, tầng trệt
    if c.i == i_truoc and c.L >= 8 and us:
        k = min(range(len(us)), key=lambda j: abs(us[j] - c.L / 2))
        w = max(RW, 1.7)
        ra = [x for x in ra if not (abs(x[0] - us[k]) < 0.01 and x[2] < H)]
        ra.append((us[k], w, Z_CHAN, min(Z_CHAN + max(RH + 0.6, 2.6), H - 0.7), 'chinh'))
    return ra


CUA = {c.i: cua_canh(c) for c in CANH}


def ma_cua(c, u0, u1, z0, z1, sau, vl):
    """Má cửa: bốn mặt lộ dày tường từ mặt tường vào sâu `sau`."""
    G.tu_giac(vl, c.W(u0, 0, z0), c.W(u0, -sau, z0), c.W(u0, -sau, z1), c.W(u0, 0, z1))
    G.tu_giac(vl, c.W(u1, -sau, z0), c.W(u1, 0, z0), c.W(u1, 0, z1), c.W(u1, -sau, z1))
    G.tu_giac(vl, c.W(u0, -sau, z1), c.W(u1, -sau, z1), c.W(u1, 0, z1), c.W(u0, 0, z1))
    G.tu_giac(vl, c.W(u0, 0, z0), c.W(u1, 0, z0), c.W(u1, -sau, z0), c.W(u0, -sau, z0))


def mi_cong(c, uc, w, z1):
    """Mi cửa cong (cuốn thấp) + đá khoá, đắp nổi trên tường."""
    ten, day_ = 0.30, w + 0.44
    Rv = (day_ / 2) ** 2 / (2 * ten) + ten / 2
    a0 = math.asin((day_ / 2) / Rv)
    tz = z1 + 0.12 + ten - Rv
    n = 6
    ngoai = [(uc + Rv * math.sin(-a0 + 2 * a0 * t / n), tz + Rv * math.cos(-a0 + 2 * a0 * t / n)) for t in range(n + 1)]
    trong = [(uc + (Rv - 0.13) * math.sin(-a0 + 2 * a0 * t / n), tz + (Rv - 0.13) * math.cos(-a0 + 2 * a0 * t / n)) for t in range(n + 1)]
    for t in range(n):
        G.lang_tru('voi', c, [trong[t], trong[t + 1], ngoai[t + 1], ngoai[t]], 0, 0.06)
    G.lang_tru('voi', c, [(uc - 0.10, z1 + 0.10), (uc + 0.10, z1 + 0.10), (uc + 0.14, z1 + 0.46),
                          (uc - 0.14, z1 + 0.46)], 0, 0.09)


# ── TƯỜNG có lỗ cửa thật ─────────────────────────────────────────────────
DAI = [f * H for f in range(1, TANG)]
for c in CANH:
    lo = [(u - w / 2, u + w / 2, z0, z1) for (u, w, z0, z1, k) in CUA[c.i]]
    us = sorted({0.0, c.L} | {x for l in lo for x in l[:2]})
    zs = sorted({Z_CHAN, Z_T} | set(DAI) | {x for l in lo for x in l[2:]})
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            um, zm = (u0 + u1) / 2, (z0 + z1) / 2
            if any(l[0] < um < l[1] and l[2] < zm < l[3] for l in lo):
                continue
            G.tu_giac(vl_tuong(zm), c.W(u0, 0, z0), c.W(u1, 0, z0), c.W(u1, 0, z1), c.W(u0, 0, z1))

    for n_, (uc, w, z0, z1, kieu) in enumerate(CUA[c.i]):
        u0, u1 = uc - w / 2, uc + w / 2
        mv = vl_tuong((z0 + z1) / 2)
        if kieu in ('chinh', 'di'):                      # cửa đi: cánh pano xanh lùi sâu
            ma_cua(c, u0, u1, z0, z1, 0.24, 'voi' if kieu == 'chinh' else mv)
            G.tam_canh('cua', c, u0, u1, -0.24, z0, z1, uv=UV1)
            if kieu == 'chinh' and CHI_TIET not in ('hien-vom', 'hien-cot'):
                for s in (-1, 1):                        # trụ vôi hai bên + mũ cửa
                    uu = uc + s * (w / 2 + 0.2)
                    G.hop_canh('voi', c, uu - 0.14, uu + 0.14, 0, 0.10, Z_CHAN, z1 + 0.25)
                G.hop_canh('voi', c, u0 - 0.5, u1 + 0.5, 0, 0.30, z1 + 0.25, z1 + 0.42, day=True)
                G.lang_tru('voi', c, [(u0 - 0.4, z1 + 0.42), (u1 + 0.4, z1 + 0.42), (uc, z1 + 0.95)], 0, 0.14)
            else:
                G.hop_canh('voi', c, u0 - 0.10, u1 + 0.10, 0, 0.04, z1, z1 + 0.12)
            continue
        mo = C.bam(c.i * 131 + n_ * 7 + S['i'] * 1009) < 0.42
        if mo:                                           # mở: lòng nhà tối, cánh gập ra tường
            ma_cua(c, u0, u1, z0, z1, SAU, mv)
            G.tam_canh('toi', c, u0, u1, -SAU, z0, z1)
            G.hop_canh('voi', c, u0, u1, -SAU + 0.02, -SAU + 0.08, (z0 + z1) / 2 + 0.25, (z0 + z1) / 2 + 0.31)
            for (a0, a1, uv) in ((u0 - w / 2 - 0.13, u0 - 0.13, [(0, 0), (.5, 0), (.5, 1), (0, 1)]),
                                 (u1 + 0.13, u1 + w / 2 + 0.13, [(.5, 0), (1, 0), (1, 1), (.5, 1)])):
                G.tam_canh('chop', c, a0, a1, 0.07, z0 + 0.02, z1 - 0.02, uv=uv)
                G.tu_giac('chop', c.W(a0, 0.02, z0 + .02), c.W(a0, 0.07, z0 + .02), c.W(a0, 0.07, z1 - .02), c.W(a0, 0.02, z1 - .02))
                G.tu_giac('chop', c.W(a1, 0.07, z0 + .02), c.W(a1, 0.02, z0 + .02), c.W(a1, 0.02, z1 - .02), c.W(a1, 0.07, z1 - .02))
        else:                                            # đóng: chớp áp sát ô cửa
            ma_cua(c, u0, u1, z0, z1, 0.12, mv)
            G.tam_canh('chop', c, u0, u1, -0.12, z0, z1, uv=UV1)
        # khung + bậu vôi trắng
        G.hop_canh('voi', c, u0 - 0.12, u0, 0, 0.04, z0, z1 + 0.12)
        G.hop_canh('voi', c, u1, u1 + 0.12, 0, 0.04, z0, z1 + 0.12)
        G.hop_canh('voi', c, u0 - 0.12, u1 + 0.12, 0, 0.04, z1, z1 + 0.12)
        G.hop_canh('voi', c, u0 - 0.17, u1 + 0.17, -0.05, 0.09, z0 - 0.07, z0, day=True)
        if VOM:
            mi_cong(c, uc, w, z1)

    # bậc thềm trước cửa chính (khi không có hiên che)
    for (uc, w, z0, z1, kieu) in CUA[c.i]:
        if kieu == 'chinh' and CHI_TIET not in ('hien-vom', 'hien-cot'):
            for k in range(3):
                G.hop_canh('chan', c, uc - 1.1 + k * 0.18, uc + 1.1 - k * 0.18, 0, 1.05 - k * 0.32,
                           0, Z_CHAN * (k + 1) / 3)

# ── CHÂN NHÀ, ĐAI SÀN, PHÀO CHÂN MÁI, TRỤ GÓC, ỐNG NƯỚC ──────────────────
MB.phao(G, [(0, 0.0), (0.07, 0.0), (0.07, Z_CHAN), (0, Z_CHAN)], ['chan'])
for z in DAI:
    MB.phao(G, [(0, z - 0.12), (0.09, z - 0.12), (0.09, z + 0.16), (0, z + 0.16)], ['voi'])
MB.phao(G, [(0, Z_T - 0.55), (0.06, Z_T - 0.55), (0.06, Z_T - 0.36), (0.14, Z_T - 0.28),
            (0.14, Z_T), (0, Z_T)], ['voi'])
n_v = len(VIEN)
for i in range(n_v):
    a0, a1, a2 = VIEN[i - 1], VIEN[i], VIEN[(i + 1) % n_v]
    loi = (a1 - a0).x * (a2 - a1).y - (a1 - a0).y * (a2 - a1).x > 0     # góc lồi
    if not loi:
        continue
    ca, cb = CANH[i - 1], CANH[i]
    G.hop_canh('voi', ca, ca.L - 0.42, ca.L, 0, 0.035, Z_CHAN, Z_T - 0.55)
    G.hop_canh('voi', cb, 0, 0.42, 0, 0.035, Z_CHAN, Z_T - 0.55)
    ph = ((a1 - a0).normalized() - (a2 - a1).normalized()).normalized()
    p = a1 + ph * 0.16
    G.ong('ongNuoc', Vector((p.x, p.y, 0.08)), Vector((p.x, p.y, Z_E - 0.05)), 0.05, doan=6)


# ── HIÊN VÒM CUỐN (hien-vom) ─────────────────────────────────────────────
def vom_tam(vl, O, d, n, w, z_chan, z_dinh, day, doan=8):
    """Tấm tường có lỗ vòm bán nguyệt: lỗ rộng w từ O dọc d, chân vòm z_chan,
    tấm cao tới z_dinh, dày `day` lùi theo -n. Mặt trước, mặt sau, lòng vòm."""
    r = w / 2
    def P(t, z, sau):
        q = O + d * t - n * sau
        return Vector((q.x, q.y, z))
    cung = [(r - r * math.cos(math.pi * k / doan), z_chan + r * math.sin(math.pi * k / doan)) for k in range(doan + 1)]
    for k in range(doan):
        (t0, z0), (t1, z1) = cung[k], cung[k + 1]
        G.mat_huong(vl, [P(t0, z0, 0), P(t1, z1, 0), P(t1, z_dinh, 0), P(t0, z_dinh, 0)], Vector((n.x, n.y, 0)))
        G.mat_huong(vl, [P(t0, z0, day), P(t1, z1, day), P(t1, z_dinh, day), P(t0, z_dinh, day)], Vector((-n.x, -n.y, 0)))
        tam = O + d * r
        giua = Vector(((P(t0, z0, 0) + P(t1, z1, 0)) / 2 - Vector((tam.x, tam.y, z_chan))))
        G.mat_huong(vl, [P(t0, z0, 0), P(t1, z1, 0), P(t1, z1, day), P(t0, z0, day)], -giua)


def hien_vom(c):
    VUON, TC = 2.4, 0.55
    cot = H - 0.45                                       # đỉnh cột = đáy sàn tầng 2
    so = max(3, round(c.L / BUOC)); st = c.L / so
    nx = Vector((c.n.x, c.n.y))
    G.hop_canh('chan', c, -0.1, c.L + 0.1, 0, VUON + 0.12, 0, Z_CHAN - 0.06)          # sàn hành lang
    ts = [min(c.L - TC / 2, max(TC / 2, st * k)) for k in range(so + 1)]
    for t in ts:                                         # trụ vuông, chân + đầu trụ vôi
        G.hop_canh('vang', c, t - TC / 2, t + TC / 2, VUON - TC, VUON, Z_CHAN - 0.06, cot - 0.3, tren=False)
        G.hop_canh('voi', c, t - TC / 2 - 0.05, t + TC / 2 + 0.05, VUON - TC - 0.05, VUON + 0.05, Z_CHAN - 0.06, Z_CHAN + 0.30)
        G.hop_canh('voi', c, t - TC / 2 - 0.06, t + TC / 2 + 0.06, VUON - TC - 0.06, VUON + 0.06, cot - 0.42, cot - 0.30, day=True)
    z_tren = cot + 0.0
    for k in range(so):                                  # vòm giữa hai trụ
        t0, t1 = ts[k] + TC / 2, ts[k + 1] - TC / 2
        w = t1 - t0
        z_c = cot - 0.30                                 # đỉnh vòm sát dưới dầm
        vom_tam('vang', c.P2(t0, VUON), c.d, nx, w, max(1.6, z_c - w / 2), z_tren, TC)
    # hai vòm đầu hồi, từ tường ra hàng trụ
    for t, huong in ((0.0, -1), (c.L, 1)):
        d2 = nx if huong < 0 else -nx
        O = c.P2(t, 0.0) if huong < 0 else c.P2(t, VUON - TC)
        n2 = Vector((-c.d.x, -c.d.y)) * 1.0 if huong < 0 else Vector((c.d.x, c.d.y))
        w = VUON - TC
        vom_tam('vang', O, d2, n2, w, cot - 0.30 - w / 2, z_tren, 0.4 if huong < 0 else 0.4)
    # sàn tầng hai đua ra: dầm vôi + mặt sàn
    G.hop_canh('voi', c, -0.15, c.L + 0.15, 0, VUON + 0.10, cot, H + 0.05, day=True)
    G.hop_canh('voi', c, -0.25, c.L + 0.25, VUON - 0.02, VUON + 0.18, cot + 0.05, cot + 0.30, day=True)
    # lan can hoa thị trên sân tầng hai
    zl0, zl1 = H + 0.05, H + 0.95
    for (u0, u1, r0, r1) in ((-0.1, c.L + 0.1, VUON - 0.02, VUON - 0.02),):
        G.mat('lanCan', [c.W(u0, r0, zl0), c.W(u1, r0, zl0), c.W(u1, r0, zl1), c.W(u0, r0, zl1)])
    for t in (-0.1, c.L + 0.1):
        G.mat('lanCan', [c.W(t, 0, zl0), c.W(t, VUON - 0.02, zl0), c.W(t, VUON - 0.02, zl1), c.W(t, 0, zl1)])
    G.hop_canh('voi', c, -0.18, c.L + 0.18, VUON - 0.1, VUON + 0.06, zl1, zl1 + 0.10, day=True)
    for t in ts:
        G.hop_canh('voi', c, t - 0.14, t + 0.14, VUON - 0.16, VUON + 0.12, zl0, zl1)


# ── HIÊN CỘT GỖ (hien-cot) ───────────────────────────────────────────────
def hien_cot(c):
    VUON = 2.1
    cot = min(H - 0.35, 3.6)
    so = max(2, int((c.L - 1.2) // BUOC)); st = c.L / so
    G.hop_canh('chan', c, -0.1, c.L + 0.1, 0, VUON + 0.1, 0, Z_CHAN - 0.06)
    za = min(cot + 0.95, Z_T - 0.05) if TANG == 1 else min(cot + 0.95, H + 0.6)
    zb = cot + 0.22
    r_cot = VUON - 0.25
    for k in range(so + 1):
        t = min(c.L - 0.35, max(0.35, st * k))
        G.hop_canh('goXanh', c, t - 0.13, t + 0.13, r_cot - 0.13, r_cot + 0.13, Z_CHAN - 0.06, cot, tren=False)
        G.hop_canh('chan', c, t - 0.2, t + 0.2, r_cot - 0.2, r_cot + 0.2, Z_CHAN - 0.06, Z_CHAN + 0.18)
        for s in (-1, 1):                                # thanh chống chéo đỡ dầm
            if (s < 0 and k == 0) or (s > 0 and k == so):
                continue
            p, q = c.W(t, r_cot, cot - 0.62), c.W(t + s * 0.6, r_cot, cot - 0.02)
            G.ong('goXanh', p, q, 0.055, doan=4)
        p, q = c.W(t, r_cot, cot - 0.55), c.W(t, 0.05, cot + (za - zb) * 0.0 + 0.05)
        G.ong('goXanh', p, q, 0.05, doan=4)
    G.hop_canh('goXanh', c, -0.2, c.L + 0.2, r_cot - 0.14, r_cot + 0.14, cot, cot + 0.24, day=True)
    # mái hiên một mái: từ tường xuống tới ngoài hàng cột
    ra1 = VUON + 0.45
    zb2 = za - (za - zb) * ra1 / r_cot
    G.mai_ngoi([c.W(-0.35, ra1, zb2), c.W(c.L + 0.35, ra1, zb2), c.W(c.L + 0.35, 0, za), c.W(-0.35, 0, za)])
    G.mat_huong('go', [c.W(-0.35, ra1, zb2 - 0.08), c.W(c.L + 0.35, ra1, zb2 - 0.08),
                       c.W(c.L + 0.35, 0, za - 0.08), c.W(-0.35, 0, za - 0.08)], Vector((0, 0, -1)))
    G.mat_huong('go', [c.W(-0.35, ra1, zb2 - 0.08), c.W(c.L + 0.35, ra1, zb2 - 0.08),
                       c.W(c.L + 0.35, ra1, zb2 + 0.04), c.W(-0.35, ra1, zb2 + 0.04)], Vector((c.n.x, c.n.y, 0)))
    for t, s in ((-0.35, -1), (c.L + 0.35, 1)):          # hai đầu hồi mái hiên
        G.mat_huong('go', [c.W(t, 0, za - 0.08), c.W(t, ra1, zb2 - 0.08), c.W(t, ra1, zb2 + 0.04), c.W(t, 0, za)],
                    Vector((c.d.x * s, c.d.y * s, 0)))
    G.ngoi_noc(c.W(-0.35, 0.05, za + 0.02), c.W(c.L + 0.35, 0.05, za + 0.02))


if CHI_TIET == 'hien-vom':
    hien_vom(CANH[i_truoc])
elif CHI_TIET == 'hien-cot':
    hien_cot(CANH[i_truoc])


# ── MÁI: chia mặt bằng thành các thanh chữ nhật theo trục nhà ─────────────
g = math.atan2(CANH[i_truoc].d.y, CANH[i_truoc].d.x)
A_ = Vector((math.cos(g), math.sin(g)))
B_ = Vector((-math.sin(g), math.cos(g)))
SP = [(p.dot(A_), p.dot(B_)) for p in VIEN]


def khoang_t(s):
    """Các đoạn t mà đường thẳng s = const nằm trong mặt bằng."""
    cat = []
    for i in range(len(SP)):
        (s0, t0), (s1, t1) = SP[i], SP[(i + 1) % len(SP)]
        if (s0 <= s < s1) or (s1 <= s < s0):
            cat.append(t0 + (s - s0) / (s1 - s0) * (t1 - t0))
    cat.sort()
    return [(cat[k], cat[k + 1]) for k in range(0, len(cat) - 1, 2)]


xs = sorted({round(s, 2) for s, _ in SP})
THANH = []                                               # [s0, s1, t0, t1]
mo_ = []                                                 # thanh đang kéo dài theo s
for i in range(len(xs) - 1):
    a_, b_ = xs[i], xs[i + 1]
    if b_ - a_ < 0.05:
        continue
    moi = []
    for (t0, t1) in khoang_t((a_ + b_) / 2):
        if t1 - t0 < 1.5:
            continue
        noi = None
        for th in mo_:
            if abs(th[2] - t0) < 1.6 and abs(th[3] - t1) < 1.6:
                noi = th; break
        if noi is None and (b_ - a_) < 2.5:              # dải mỏng: nhập vào thanh kề chồng t
            for th in mo_:
                if min(th[3], t1) - max(th[2], t0) > 0.5 * (t1 - t0):
                    noi = th; break
        if noi is not None:
            noi[1] = b_; noi[2] = min(noi[2], t0); noi[3] = max(noi[3], t1)
            moi.append(noi)
        else:
            th = [a_, b_, t0, t1]
            THANH.append(th); moi.append(th)
    mo_ = moi
# bỏ thanh vụn còn sót (hẹp dưới 1.5 m theo s)
THANH = [th for th in THANH if th[1] - th[0] >= 1.5] or [[min(s for s, _ in SP), max(s for s, _ in SP),
                                                           min(t for _, t in SP), max(t for _, t in SP)]]
nua_max = max(min(th[1] - th[0], th[3] - th[2]) / 2 for th in THANH)
DOC = max(math.radians(24), min(math.radians(36), math.atan2(S['caoMai'], max(3.0, nua_max))))
print('mái:', len(THANH), 'thanh, dốc', round(math.degrees(DOC), 1), 'độ')

for th in THANH:
    s0, s1, t0, t1 = th
    ke0 = ke1 = None                                     # thanh kề rộng hơn ở hai đầu s
    for o in THANH:
        if o is th:
            continue
        phu = min(o[3], t1) - max(o[2], t0)
        if phu < 0.5:
            continue
        rong_hon = (o[3] - o[2]) > (t1 - t0) + 0.3
        if abs(o[1] - s0) < 0.1 and rong_hon:
            ke0 = o
        if abs(o[0] - s1) < 0.1 and rong_hon:
            ke1 = o
    e0 = s0 - ((ke0[1] - ke0[0]) / 2 if ke0 else DUA)
    e1 = s1 + ((ke1[1] - ke1[0]) / 2 if ke1 else DUA)
    ho = (False, ke1 is not None, False, ke0 is not None)
    C.mai_chop_hcn(G, Vector((0, 0)), A_, B_, e0, e1, t0 - DUA, t1 + DUA, Z_E, DOC, ho=ho)

    # trần diềm + diềm gỗ ở các cạnh ngoài thật
    def V3(s, t, z):
        q = A_ * s + B_ * t
        return Vector((q.x, q.y, z))
    canh_ngoai = [((s0, t0), (s1, t0), (e0, t0 - DUA), (e1, t0 - DUA), Vector((0, 0, 0)) - Vector((B_.x, B_.y, 0))),
                  ((s1, t1), (s0, t1), (e1, t1 + DUA), (e0, t1 + DUA), Vector((B_.x, B_.y, 0)))]
    if not ke1:
        canh_ngoai.append(((s1, t0), (s1, t1), (e1, t0 - DUA), (e1, t1 + DUA), Vector((A_.x, A_.y, 0))))
    if not ke0:
        canh_ngoai.append(((s0, t1), (s0, t0), (e0, t1 + DUA), (e0, t0 - DUA), -Vector((A_.x, A_.y, 0))))
    for (p_in, q_in, p_out, q_out, huong) in canh_ngoai:
        a1, b1 = V3(*p_in, Z_T - 0.02), V3(*q_in, Z_T - 0.02)
        a2, b2 = V3(*p_out, Z_E - 0.10), V3(*q_out, Z_E - 0.10)
        G.mat_huong('go', [a1, b1, b2, a2], Vector((0, 0, -1)))
        G.mat_huong('go', [a2, b2, b2 + Vector((0, 0, 0.17)), a2 + Vector((0, 0, 0.17))], huong)

# ══ VẬT LIỆU + NƯỚNG + XUẤT ═════════════════════════════════════════════
ob = C.tao_doi_tuong(G, S['ma'])
dien_tich = sum(p.area for p in ob.data.polygons)
CO = 1024 if dien_tich > 4200 else (512 if dien_tich > 700 else 256)
print('diện tích bề mặt', round(dien_tich), 'm², ảnh AO', CO)
AO = C.anh_ao('AO_' + S['ma'], CO)
V = C.VatLieu(TEX, AO)
VAT = {
    'vang': V.tao('TuongVang', 'vang_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'vangRanh': V.tao('ChanVang', 'vang_ranh_mau.jpg', nor='vang_ranh_nor.jpg', rough_v=0.9),
    'voi': V.tao('VoiTrang', 'voi_mau.jpg', nor='white_stucco_nor_gl.jpg', rough='white_stucco_rough.jpg'),
    'chan': V.tao('ChanDa', 'chan_mau.jpg', nor='chan_nor.jpg', rough_v=0.9),
    'ngoi': V.tao('Ngoi', 'ngoi_mau.jpg', nor='roof_tiles_14_nor_gl.jpg', rough='roof_tiles_14_rough.jpg'),
    'boMai': V.tao('BoMai', mau_rgb=(0.17, 0.065, 0.04), rough_v=0.85),
    'go': V.tao('GoNau', mau_rgb=(0.085, 0.040, 0.020), rough_v=0.7),
    'goXanh': V.tao('GoXanh', mau_rgb=(0.035, 0.13, 0.075), rough_v=0.6),
    'chop': V.tao('CuaChop', 'chop_mau.jpg', nor='chop_nor.jpg', rough_v=0.6),
    'cua': V.tao('CuaXanh', 'cua_xanh.jpg', nor='cua_xanh_nor.jpg', rough_v=0.6),
    'toi': V.tao('TrongNha', mau_rgb=(0.02, 0.02, 0.018), rough_v=0.95),
    'lanCan': V.tao('LanCan', 'lancan.png', nor='lancan_nor.jpg', alpha=True, hai_mat=True, rough_v=0.8),
    'ongNuoc': V.tao('OngNuoc', mau_rgb=(0.62, 0.62, 0.58), rough_v=0.5),
}
dung = [k for k in G.TEN]
for k in dung:
    ob.data.materials.append(VAT[k])
C.nuong_ao_vet_o(ob, AO, os.path.join(os.path.dirname(os.path.abspath(OUT)), 'ao_' + S['ma'].lower() + '.png'),
                 mau=16 if NHANH else 96,
                 ban_nen=0.85 if CU else 0.55, giot_dam=1.1 if CU else 0.6)
C.xuat(ob, OUT, {'ten': S['ten'], 'ma': S['ma'], 'tam_saban': [MB.CX, -MB.CY], 'cao_tuong': Z_T,
                 'mat_bang': [[round(p.x, 3), round(-p.y, 3)] for p in VIEN]})
