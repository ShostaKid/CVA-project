"""Sinh các texture vẽ tay (không có sẵn trong kho CC0) cho Nhà Bát Giác.

Chạy:  python lam_texture.py <thư mục texture Poly Haven> <thư mục ra>
Cần numpy + Pillow. Mọi nhiễu đều sinh bằng FFT nên texture lặp liền mạch,
và có seed cố định nên chạy lại ra đúng ảnh cũ.
"""
import sys, os, math
import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1898)          # năm khởi công, cho dễ nhớ


def nhieu(n, cau_truc, mu=2.0, m=None):
    """Nhiễu tuần hoàn (lặp liền mạch) kích thước n x m, chuẩn hoá về [-1, 1].
    cau_truc: tần số cắt, càng nhỏ thì vệt càng to."""
    m = m or n
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(m)[None, :] ** 2
    f = np.sqrt(f) + 1e-6
    loc = np.exp(-(f / cau_truc) ** mu)
    pha = rng.normal(size=(n, m)) + 1j * rng.normal(size=(n, m))
    x = np.real(np.fft.ifft2(pha * loc))
    return x / (np.abs(x).max() + 1e-9)


def phap_tuyen(cao, do_sau):
    """Bản đồ pháp tuyến kiểu OpenGL (Y lên) từ bản đồ độ cao, lặp liền mạch."""
    dx = (np.roll(cao, -1, 1) - np.roll(cao, 1, 1)) * do_sau
    dy = (np.roll(cao, 1, 0) - np.roll(cao, -1, 0)) * do_sau
    n = np.dstack([-dx, -dy, np.ones_like(cao)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n


def tron_phap_tuyen(a, b):
    """Cộng chi tiết của hai bản đồ pháp tuyến (cách 'whiteout')."""
    n = np.dstack([a[..., 0] + b[..., 0], a[..., 1] + b[..., 1], a[..., 2] * b[..., 2]])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def luu_mau(arr, ten, q=88):
    Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)).save(
        os.path.join(OUT, ten), quality=q, optimize=True)


def luu_phap(n, ten):
    luu_mau(n * 0.5 + 0.5, ten, 90)


def doc(ten, xam=False):
    im = Image.open(os.path.join(SRC, ten)).convert('L' if xam else 'RGB')
    return np.asarray(im, dtype=np.float32) / 255.0


def srgb(r, g, b):
    return np.array([r, g, b], dtype=np.float32) / 255.0


N = 1024
stucco = doc('white_stucco_diff.jpg', True)
stucco = (stucco - stucco.mean()) / (stucco.std() + 1e-6)          # chi tiết vữa
stucco_n = doc('white_stucco_nor_gl.jpg') * 2 - 1
stucco_n /= np.linalg.norm(stucco_n, axis=2, keepdims=True)
stucco_r = doc('white_stucco_rough.jpg', True)
v = (np.arange(N) + 0.5) / N                                        # 0..1, hàng ảnh

# ── 1. TƯỜNG SỌC: vàng kem xen dải vôi trắng, ô 2 m x 2 m ─────────────────
# Ảnh chụp: dải vàng cao, dải trắng mảnh, ranh giới là rãnh lõm nông.
CHU_KY = 0.40                       # mét, 5 chu kỳ trong 2 m -> lặp liền mạch
z = (1.0 - v) * 2.0                 # độ cao trong ô (hàng 0 là đỉnh ô)
pha = (z % CHU_KY) / CHU_KY
trang = (pha > 0.64).astype(np.float32)                 # dải trắng chiếm 36%
ranh = np.minimum(np.abs(pha - 0.64), np.minimum(np.abs(pha - 1.0), pha)) * CHU_KY
ranh = np.clip(ranh / 0.009, 0, 1)                      # rãnh rộng ~ 9 mm
vang, voi = srgb(228, 207, 158), srgb(236, 231, 218)
mau = (vang[None, :] * (1 - trang[:, None]) + voi[None, :] * trang[:, None])
mau = np.repeat(mau[:, None, :], N, axis=1)
ban = nhieu(N, 0.012) * 0.05 + nhieu(N, 0.05) * 0.025 + stucco * 0.018
# vệt nước chảy dọc: nhiễu bị kéo dãn theo chiều đứng
vet = np.asarray(Image.fromarray(((nhieu(N, 0.08) + 1) * 127).astype(np.uint8))
                 .resize((N, N // 16)).resize((N, N), Image.BILINEAR), np.float32) / 127 - 1
ban += np.clip(vet, 0, 1) * -0.035
mau = mau * (1 + ban[..., None]) * (0.80 + 0.20 * ranh[:, None, None])
luu_mau(mau, 'tuong_mau.jpg')
cao = np.repeat((trang * 0.35 + (ranh - 1) * 1.0)[:, None], N, axis=1)
luu_phap(tron_phap_tuyen(phap_tuyen(cao, 3.0), stucco_n), 'tuong_nor.jpg')
luu_mau(np.clip(stucco_r * 0.35 + 0.6, 0, 1), 'tuong_rough.jpg')

# ── 2. VÔI TRẮNG cho phào chỉ, đá góc, khung cửa: ô 1 m ──────────────────
voi2 = srgb(224, 219, 206)
ban = stucco * 0.03 + nhieu(N, 0.02) * 0.05
luu_mau(voi2[None, None, :] * (1 + ban[..., None]), 'voi_mau.jpg')

# ── 3. CHÂN TƯỜNG giả đá: mạch ngang 0.35 m, khối 0.9 m so le, ô 2 m ───────
u = (np.arange(N) + 0.5) / N * 2.0
hang = np.floor(z / 0.35)
lech = (hang % 2) * 0.45
mach_d = np.abs(((u[None, :] + lech[:, None]) % 0.9) - 0.45) - 0.45
mach_d = np.clip(-mach_d / 0.025, 0, 1)                           # mạch đứng
mach_n = np.clip(np.minimum(z % 0.35, 0.35 - z % 0.35) / 0.025, 0, 1)[:, None]
mach = np.minimum(mach_d, np.repeat(mach_n, N, axis=1))
da = srgb(196, 186, 160)
sac_hang = (rng.random(8) - 0.5)[hang.astype(int) % 8]            # mỗi hàng đá đậm nhạt khác nhau
ban = nhieu(N, 0.015) * 0.06 + stucco * 0.03 + sac_hang[:, None] * 0.05
mau = da[None, None, :] * (1 + ban[..., None]) * (0.62 + 0.38 * mach[..., None])
luu_mau(mau, 'chan_mau.jpg')
luu_phap(tron_phap_tuyen(phap_tuyen(mach * 1.0, 4.0), stucco_n), 'chan_nor.jpg')

# ── 4. CỬA CHỚP xanh: một tấm 2 cánh, UV 0..1 phủ cả ô cửa (512 x 1024) ──
W, H = 512, 1024
x = (np.arange(W) + 0.5) / W
y = (np.arange(H) + 0.5) / H
khung = np.zeros((H, W), np.float32)
for a, b in [(0, .06), (.47, .53), (.94, 1)]:                       # đố đứng
    khung[:, (x >= a) & (x < b)] = 1
for a, b in [(0, .035), (.485, .515), (.965, 1)]:                   # đố ngang
    khung[(y >= a) & (y < b), :] = 1
nan = ((y * 2.6 / 0.06) % 1.0)[:, None] * np.ones((1, W))          # ~ 43 nan
cao = np.where(khung > 0, 1.0, nan * 0.8)
sang = np.where(khung > 0, 1.0, 0.62 + 0.45 * (1 - nan))
xanh = srgb(44, 92, 68)
ban = nhieu(H, 0.03, m=W) * 0.08
mau = xanh[None, None, :] * sang[..., None] * (1 + ban[..., None])
luu_mau(mau, 'chop_mau.jpg')
luu_phap(phap_tuyen(cao, 6.0), 'chop_nor.jpg')

# ── 5. LAN CAN hoa thị: ô vuông 0.5 m, cắt nền (PNG có alpha), 256 x 256 ──
S = 256
g = (np.arange(S) + 0.5) / S - 0.5
X, Y = np.meshgrid(g, g)
r = np.hypot(X, Y)
th = np.arctan2(Y, X)
bien = np.maximum(np.abs(X), np.abs(Y))
dac = (bien > 0.44)                                                # khung ô
vong = np.abs(r - 0.36) < 0.035                                    # vành tròn
la = r < 0.21 * (0.62 + 0.38 * np.abs(np.cos(2 * th)))             # bốn cánh hoa
la &= r > 0.0
nhuy = r < 0.055
canh = np.abs(r - 0.21 * (0.62 + 0.38 * np.abs(np.cos(2 * th)))) < 0.025
noi = (np.abs(X) < 0.022) | (np.abs(Y) < 0.022)                    # nan chữ thập
noi &= (r > 0.20) & (r < 0.36)
goc = (np.abs(np.abs(X) - np.abs(Y)) < 0.03) & (r > 0.36)          # nan chéo ra góc
anh = dac | vong | canh | nhuy | noi | goc
alpha = anh.astype(np.float32)
cao = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).resize((S, S)), np.float32)
from PIL import ImageFilter
mo = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(
    ImageFilter.GaussianBlur(2.5)), np.float32) / 255
mau = voi2[None, None, :] * (0.78 + 0.22 * mo[..., None])
rgba = np.dstack([mau, alpha])
Image.fromarray(np.clip(rgba * 255 + .5, 0, 255).astype(np.uint8), 'RGBA').save(
    os.path.join(OUT, 'lancan.png'), optimize=True)
luu_phap(phap_tuyen(mo, 5.0), 'lancan_nor.jpg')
print('xong', sorted(os.listdir(OUT)))

# ── 6. NGÓI: kéo texture Poly Haven về màu đỏ nâu cũ như ảnh chụp 2 ─────────
ngoi = doc('roof_tiles_14_diff.jpg')
xam = ngoi.mean(axis=2, keepdims=True)
ngoi = (xam * srgb(178, 92, 66) / srgb(178, 92, 66).mean()) * 0.75 + ngoi * 0.25
ngoi = (ngoi - 0.5) * 1.12 + 0.5 + nhieu(N, 0.01)[..., None] * 0.06   # đậm nhạt từng mảng
luu_mau(np.clip(ngoi * 1.05, 0, 1), 'ngoi_mau.jpg')

# ── 7. CHÙM LÁ: ghép lá thật (Poly Haven island_tree_02) thành 4 chùm 512 px ─
# Lá gốc là ảnh quét từng chiếc. Tách từng chiếc theo vùng liền của alpha, rồi
# rải dọc các cành con: chiếc vẽ trước tối hơn để giả bóng trong tán.
if os.path.exists(os.path.join(SRC, 'la_diff.jpg')):
    from PIL import ImageDraw
    la_mau = Image.open(os.path.join(SRC, 'la_diff.jpg')).convert('RGB')
    a16 = np.asarray(Image.open(os.path.join(SRC, 'la_alpha.png')), np.float32)
    a16 = a16 / a16.max()
    nho = a16[::4, ::4] > 0.5
    nhan = np.zeros(nho.shape, int); so = 0; khung_la = []
    for (i, j) in zip(*np.nonzero(nho)):                       # tô loang tìm từng chiếc lá
        if nhan[i, j]:
            continue
        so += 1; ngan = [(i, j)]; nhan[i, j] = so; o = []
        while ngan:
            y0, x0 = ngan.pop(); o.append((y0, x0))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                y1, x1 = y0 + dy, x0 + dx
                if 0 <= y1 < nho.shape[0] and 0 <= x1 < nho.shape[1] and nho[y1, x1] and not nhan[y1, x1]:
                    nhan[y1, x1] = so; ngan.append((y1, x1))
        if len(o) > 400:                                       # bỏ vụn, giữ lá thật
            ys, xs = zip(*o)
            khung_la.append((min(xs) * 4, min(ys) * 4, max(xs) * 4 + 4, max(ys) * 4 + 4))
    anh_la = []
    a_im = Image.fromarray((a16 * 255).astype(np.uint8))
    for k in khung_la:
        rgba = la_mau.crop(k).convert('RGBA'); rgba.putalpha(a_im.crop(k)); anh_la.append(rgba)
    print('tách được', len(anh_la), 'chiếc lá')

    S2 = 512
    atlas = Image.new('RGBA', (2 * S2, 2 * S2), (0, 0, 0, 0))
    for q in range(4):
        o = Image.new('RGBA', (S2, S2), (0, 0, 0, 0))
        ve = ImageDraw.Draw(o)
        diem = []                                              # (x, y, hướng) chỗ đính lá
        goc = (S2 / 2 + rng.uniform(-20, 20), S2 - 24)
        huong = -np.pi / 2 + rng.uniform(-0.25, 0.25)
        x, y = goc
        for t in range(11):                                     # cành chính
            x2 = x + np.cos(huong) * 32; y2 = y + np.sin(huong) * 32
            ve.line([(x, y), (x2, y2)], fill=(74, 58, 40, 255), width=max(2, 7 - t // 2))
            diem.append((x2, y2, huong)); x, y = x2, y2
            huong += rng.uniform(-0.18, 0.18)
            if t % 3 == 1:                                     # cành con hai bên
                for s in (-1, 1):
                    h2 = huong + s * rng.uniform(0.6, 1.1); xx, yy = x, y
                    for u in range(3):
                        x3 = xx + np.cos(h2) * 26; y3 = yy + np.sin(h2) * 26
                        ve.line([(xx, yy), (x3, y3)], fill=(80, 64, 44, 255), width=2)
                        diem.append((x3, y3, h2)); xx, yy = x3, y3
                        h2 += rng.uniform(-0.25, 0.25)
        thu_tu = rng.permutation(len(diem) * 3)
        for n, k in enumerate(thu_tu):
            x, y, h = diem[k % len(diem)]
            la = anh_la[rng.integers(len(anh_la))]
            dai = rng.uniform(68, 106)
            la = la.resize((max(4, int(la.width * dai / la.height)), int(dai)), Image.LANCZOS)
            arr = np.asarray(la, np.float32) / 255
            toi = 0.58 + 0.42 * n / len(thu_tu)                   # lá dưới tối hơn
            sac = np.array([rng.uniform(0.78, 0.98), rng.uniform(0.95, 1.15), rng.uniform(0.70, 0.90)])
            arr[..., :3] = np.clip(arr[..., :3] * toi * sac * 1.1, 0, 1)
            la = Image.fromarray((arr * 255).astype(np.uint8), 'RGBA')
            ben = (1 if (k // len(diem)) % 2 else -1)
            g = h + ben * rng.uniform(0.35, 1.0)                  # lá chĩa ra hai bên cành
            la = la.rotate(-np.degrees(g) - 90, expand=True, resample=Image.BICUBIC)
            cx = x + np.cos(g) * dai * 0.45; cy = y + np.sin(g) * dai * 0.45
            o.alpha_composite(la, (int(cx - la.width / 2), int(cy - la.height / 2)))
        atlas.paste(o, ((q % 2) * S2, (q // 2) * S2))
    # tràn màu ra vùng trong suốt để mipmap không viền đen
    arr = np.asarray(atlas, np.float32) / 255
    from PIL import ImageFilter
    mau_mo = np.zeros_like(arr[..., :3]); tr = np.zeros_like(arr[..., :1])
    for r in (2, 6, 16):
        pm = Image.fromarray((np.dstack([arr[..., :3] * arr[..., 3:], arr[..., 3]]) * 255).astype(np.uint8), 'RGBA')
        b = np.asarray(pm.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
        moi = (tr[..., 0] < 0.02) & (b[..., 3] > 0.02)
        mau_mo[moi] = b[moi, :3] / b[moi, 3:4]; tr[moi] = 1
    rgb = np.where(arr[..., 3:] > 0.02, arr[..., :3], mau_mo)
    Image.fromarray((np.dstack([rgb, arr[..., 3]]) * 255).astype(np.uint8), 'RGBA').save(
        os.path.join(OUT, 'la_chum.png'), optimize=True)
    print('đã ghép la_chum.png')
