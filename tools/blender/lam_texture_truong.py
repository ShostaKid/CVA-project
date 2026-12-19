"""Sinh texture cho Nhà truyền thống và Hội trường Thăng Long.

Chạy:  python lam_texture_truong.py <thư mục texture Poly Haven> <thư mục ra>
Cần numpy + Pillow. Giống lam_texture.py: nhiễu FFT nên lặp liền mạch, seed cố định.
"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1913)          # năm xây Nhà truyền thống


def nhieu(n, cau_truc, mu=2.0, m=None):
    m = m or n
    f = np.sqrt(np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(m)[None, :] ** 2) + 1e-6
    loc = np.exp(-(f / cau_truc) ** mu)
    pha = rng.normal(size=(n, m)) + 1j * rng.normal(size=(n, m))
    x = np.real(np.fft.ifft2(pha * loc))
    return x / (np.abs(x).max() + 1e-9)


def phap_tuyen(cao, do_sau):
    dx = (np.roll(cao, -1, 1) - np.roll(cao, 1, 1)) * do_sau
    dy = (np.roll(cao, 1, 0) - np.roll(cao, -1, 0)) * do_sau
    n = np.dstack([-dx, -dy, np.ones_like(cao)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def tron_phap_tuyen(a, b):
    n = np.dstack([a[..., 0] + b[..., 0], a[..., 1] + b[..., 1], a[..., 2] * b[..., 2]])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def luu(arr, ten, q=88):
    Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)).save(
        os.path.join(OUT, ten), quality=q, optimize=True)


def luu_rgba(rgb, a, ten):
    Image.fromarray(np.clip(np.dstack([rgb, a]) * 255 + .5, 0, 255).astype(np.uint8), 'RGBA').save(
        os.path.join(OUT, ten), optimize=True)


def doc(ten, xam=False):
    return np.asarray(Image.open(os.path.join(SRC, ten)).convert('L' if xam else 'RGB'), np.float32) / 255.0


def srgb(r, g, b):
    return np.array([r, g, b], dtype=np.float32) / 255.0


def keo_doc(n):
    """Vệt dọc (nước chảy) dạng nhiễu bị kéo dãn theo chiều đứng, 0..1."""
    v = np.asarray(Image.fromarray(((nhieu(n, 0.08) + 1) * 127).astype(np.uint8))
                   .resize((n, n // 16)).resize((n, n), Image.BILINEAR), np.float32) / 127 - 1
    return np.clip(v, 0, 1)


N = 1024
stucco = doc('white_stucco_diff.jpg', True)
stucco = (stucco - stucco.mean()) / (stucco.std() + 1e-6)
stucco_n = doc('white_stucco_nor_gl.jpg') * 2 - 1
stucco_n /= np.linalg.norm(stucco_n, axis=2, keepdims=True)
v = (np.arange(N) + 0.5) / N
z = (1.0 - v) * 2.0                                   # độ cao trong ô 2 m

# ── 1. TƯỜNG VÀNG (Nhà truyền thống): vàng nghệ đậm như ảnh, ô 2 m ─────────
vang = srgb(222, 172, 58)
ban = nhieu(N, 0.012) * 0.05 + nhieu(N, 0.05) * 0.03 + stucco * 0.02 - keo_doc(N) * 0.04
luu(vang[None, None, :] * (1 + ban[..., None]), 'vang_mau.jpg')

# ── 2. CHÂN TƯỜNG VÀNG kẻ mạch ngang (tầng trệt), mạch mỗi 0.30 m, ô 2 m ────
d = np.minimum(z % 0.30, 0.30 - z % 0.30)
ranh = np.clip(d / 0.012, 0, 1)                       # rãnh ~ 2.4 cm
ban = nhieu(N, 0.012) * 0.05 + stucco * 0.02 - keo_doc(N) * 0.05
mau = vang[None, None, :] * (1 + ban[..., None]) * (0.70 + 0.30 * ranh[:, None, None])
luu(mau, 'vang_ranh_mau.jpg')
cao = np.repeat(ranh[:, None], N, axis=1)
luu(tron_phap_tuyen(phap_tuyen(cao, 3.0), stucco_n) * 0.5 + 0.5, 'vang_ranh_nor.jpg', 90)

# ── 3. ĐAI HOA VĂN: dải vôi trắng nổi hoa văn chữ triện (meander), 512 x 128 ─
# u lặp mỗi 0.5 m, v phủ hết bề cao đai.
W, H = 512, 128
x = (np.arange(W) + 0.5) / W
y = (np.arange(H) + 0.5) / H
X, Y = np.meshgrid(x, y)
gx, gy = (X * 8) % 1.0, (Y - 0.18) / 0.64             # 8 ô triện mỗi 0.5 m
trong = (gy > 0) & (gy < 1)
# chữ triện đơn: nét chữ U lồng nét móc
net = ((gx < 0.18) | (gy > 0.82) | ((gx > 0.62) & (gx < 0.80) & (gy > 0.3)) |
       ((gy < 0.18) & (gx > 0.30)) | ((gx > 0.30) & (gx < 0.48) & (gy < 0.62)))
net &= trong
vien = (Y < 0.12) | (Y > 0.88)
cao = (net | vien).astype(np.float32)
mo = np.asarray(Image.fromarray((cao * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
voi = srgb(232, 226, 210)
luu(voi[None, None, :] * (0.80 + 0.20 * mo[..., None]), 'hoa_van.jpg')
luu(phap_tuyen(mo, 2.5) * 0.5 + 0.5, 'hoa_van_nor.jpg', 90)

# ── 4. BÊ TÔNG SƠN (Hội trường): xám kem, cũ, ô 2 m ───────────────────────
xam = srgb(204, 198, 184)
ban = nhieu(N, 0.010) * 0.06 + nhieu(N, 0.04) * 0.04 + stucco * 0.025 - keo_doc(N) * 0.08
luu(xam[None, None, :] * (1 + ban[..., None]), 'be_tong_mau.jpg')

# ── 5. HOA GIÓ: ô 0.6 m = 3 x 3 viên 0.2 m, mỗi viên một lỗ vuông, có alpha ─
S = 256
g = (np.arange(S) + 0.5) / S
X, Y = np.meshgrid(g, g)
vx, vy = (X * 3) % 1.0, (Y * 3) % 1.0
lo = (np.abs(vx - 0.5) < 0.31) & (np.abs(vy - 0.5) < 0.31)
alpha = (~lo).astype(np.float32)
mo = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0)), np.float32) / 255
mach = np.minimum(np.minimum(vx, 1 - vx), np.minimum(vy, 1 - vy)) < 0.025
mau = srgb(222, 218, 206)[None, None, :] * (0.80 + 0.20 * mo[..., None]) * np.where(mach, 0.82, 1.0)[..., None]
luu_rgba(mau, alpha, 'hoa_gio.png')
luu(phap_tuyen(mo - mach * 0.3, 4.0) * 0.5 + 0.5, 'hoa_gio_nor.jpg', 90)

# ── 6. LAN CAN GỖ: tay vịn + thanh đứng, ô 0.5 m ngang x 1 m đứng, có alpha ─
W, H = 128, 256
x = (np.arange(W) + 0.5) / W
y = (np.arange(H) + 0.5) / H
X, Y = np.meshgrid(x, y)
song = (np.abs(((X * 4) % 1.0) - 0.5) < 0.14)          # 4 song mỗi 0.5 m
ray = (Y < 0.09) | ((Y > 0.86) & (Y < 0.93))           # tay vịn trên, thanh dưới
alpha = ((song & (Y > 0.05)) | ray).astype(np.float32)
go = srgb(96, 64, 38)
van = nhieu(H, 0.08, m=W) * 0.10
mau = go[None, None, :] * (1 + van[..., None]) * np.where(ray, 1.08, 0.92)[..., None]
luu_rgba(mau, alpha, 'lan_can_go.png')

# ── 7. CỬA PA-NÔ XANH (Hội trường): hai cánh, ba ô pa-nô mỗi cánh, 512 x 1024 ─
W, H = 512, 1024
x = (np.arange(W) + 0.5) / W
y = (np.arange(H) + 0.5) / H
X, Y = np.meshgrid(x, y)
cx = (X * 2) % 1.0
o = np.zeros_like(X)
for a, b in [(0.05, 0.30), (0.36, 0.64), (0.70, 0.95)]:
    o = np.maximum(o, ((Y > a) & (Y < b) & (cx > 0.14) & (cx < 0.86)).astype(np.float32))
mo = np.asarray(Image.fromarray((o * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
khe = (np.abs(X - 0.5) < 0.006).astype(np.float32)
xanh = srgb(36, 98, 84)
mau = xanh[None, None, :] * (0.9 + 0.12 * mo[..., None]) * (1 - 0.6 * khe[..., None]) * \
    (1 + nhieu(H, 0.03, m=W)[..., None] * 0.06)
luu(mau, 'cua_xanh.jpg')
luu(phap_tuyen(mo - khe, 3.0) * 0.5 + 0.5, 'cua_xanh_nor.jpg', 90)

print('xong', sorted(f for f in os.listdir(OUT) if f.split('.')[0] in
                     ('vang_mau', 'vang_ranh_mau', 'vang_ranh_nor', 'hoa_van', 'hoa_van_nor', 'be_tong_mau',
                      'hoa_gio', 'hoa_gio_nor', 'lan_can_go', 'cua_xanh', 'cua_xanh_nor')))
