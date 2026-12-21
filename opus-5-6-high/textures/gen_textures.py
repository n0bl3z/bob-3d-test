"""Процедурные текстуры и окружение для revolver.pipe (Radiance .hdr, бесшовные).
Запуск: python3 textures/gen_textures.py"""
import os
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)


def save_hdr(name, img, srgb=True):
    f = np.asarray(img, float)
    if f.ndim == 2:
        f = np.dstack([f] * 3)
    if srgb:
        f = np.clip(f, 0, 1)
        f = np.where(f <= .04045, f / 12.92, ((f + .055) / 1.055) ** 2.4)
    m = f.max(2)
    e = np.floor(np.log2(np.maximum(m, 1e-9))) + 1
    o = np.dstack([f * (256 / 2.0 ** e)[..., None], e + 128]).clip(0, 255).astype(np.uint8)
    h, w = m.shape
    with open(os.path.join(OUT, name), "wb") as fh:
        fh.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n" % (h, w))
        for y in range(h):
            fh.write(bytes([2, 2, w >> 8, w & 255]))
            for c in range(4):
                r = o[y, :, c].tobytes()
                for i in range(0, w, 128):
                    fh.write(bytes([len(r[i:i + 128])]) + r[i:i + 128])


def noise(n, fu, fv, p=1.0):
    """Бесшовный шум 0..1; fu, fv - характерные частоты (циклов на тайл)."""
    ky, kx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij")
    amp = 1 / (1 + (kx / fu) ** 2 + (ky / fv) ** 2) ** p
    amp[0, 0] = 0
    x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * amp).real
    x = (x - x.mean()) / x.std()
    return np.clip(.5 + x / 5, 0, 1)


def ramp(t, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(t, xs, [s[1][i] for s in stops]) for i in range(3)])


def scratches(n, count, lmin, lmax, depth=(.2, 1.)):
    a = np.zeros((n, n))
    for _ in range(count):
        x, y, th = *rng.uniform(0, n, 2), rng.uniform(0, np.pi)
        L, d, bend = rng.uniform(lmin, lmax), rng.uniform(*depth), rng.normal(0, .002)
        t = np.arange(0, L, .5)
        ang = th + bend * t
        xs, ys = x + np.cumsum(np.cos(ang)) * .5, y + np.cumsum(np.sin(ang)) * .5
        a[ys.astype(int) % n, xs.astype(int) % n] = d
    return a


def wood(n, rings, stops, pores=.35, con=.2):
    """Волокно вдоль u (горизонталь)."""
    v = np.arange(n)[:, None] / n
    warp = noise(n, 2, 3, 1.5)
    g = .5 + .5 * np.sin(2 * np.pi * (rings * v + 2.2 * warp))
    fine = noise(n, 4, 160, 1.0)
    pore = np.clip((noise(n, 10, 220, 1.0) - .62) * 6, 0, 1)
    t = np.clip(con * g ** 1.5 + .7 * (fine - .5) + .5 * (noise(n, 2, 6, 1.3) - .5) + .5 - con * .4, 0, 1)
    return ramp(t, stops) * (1 - pores * pore)[..., None], np.clip(.7 * fine + .3 * g - .6 * pore + .2, 0, 1)


walnut = [(0, (.16, .09, .062)), (.45, (.265, .155, .105)), (.8, (.335, .20, .135)), (1, (.38, .235, .16))]
col, h = wood(768, 5, walnut)
save_hdr("walnut_u.hdr", col)
save_hdr("walnut_v.hdr", np.transpose(col, (1, 0, 2)))
save_hdr("walnut_bump.hdr", h[::2, ::2], srgb=False)

# верстак: 4 доски на тайл, пятна, царапины
n = 1024
oak = [(0, (.28, .20, .13)), (.45, (.42, .31, .21)), (.8, (.50, .38, .265)), (1, (.57, .45, .33))]
col, h = wood(n, 9, oak, .3, .08)
k = 4
for i in range(k):
    s = slice(i * n // k, (i + 1) * n // k)
    col[s] = np.roll(col[s], rng.integers(n), 1) * rng.uniform(.84, 1.1)
    col[s.start:s.start + 3] *= .28
    h[s.start:s.start + 3] = 0
stain = np.clip((noise(n, 5, 5, 1.6) - .5) * 2.6, 0, 1)
sc = scratches(n, 260, 20, 240)
col = col * (1 - .38 * stain)[..., None]
col = col * (1 - .5 * sc)[..., None]
save_hdr("bench.hdr", col)
save_hdr("bench_bump.hdr", np.clip(h - .7 * sc, 0, 1)[::2, ::2], srgb=False)
save_hdr("bench_rough.hdr", np.clip(.68 + .3 * (noise(512, 6, 40) - .5) - .2 * stain[::2, ::2], 0, 1), srgb=False)

# металл: пятна затёртости + тонкие царапины (шероховатость) и тон патины
n = 768
blot = .35 * noise(n, 9, 9, 1.3) + .65 * noise(n, 60, 60, .9)
sc = scratches(n, 900, 10, 120)
save_hdr("metal_rough.hdr", np.clip(.36 + .40 * (blot - .5) + .14 * sc, .16, 1), srgb=False)
pat = np.clip((blot - .5) * 1.0 + .8, 0, 1)
steel = np.clip(.86 + .15 * (blot - .5) + .14 * (noise(n, 25, 25, 1.4) - .5) + .12 * sc, .3, 1)
save_hdr("steel.hdr", np.dstack([steel * c for c in (.98, .99, 1)])[::2, ::2])
save_hdr("patina.hdr", np.dstack([.66 + .34 * pat, .62 + .38 * pat, .56 + .44 * pat]))

# HDRI-мастерская: тёмное тёплое помещение, окна-софтбоксы, лампа
W, H = 1024, 512
az, el = np.meshgrid((np.arange(W) + .5) / W * 360 - 180, 90 - (np.arange(H) + .5) / H * 180)
env = np.zeros((H, W, 3)) + np.array([.16, .145, .125])
env *= (.7 + .6 * np.clip(el / 90, 0, 1))[..., None]
env[el < -2] = (.075, .045, .025)


def soft(a0, e0, wa, we, col, p, edge=3.):
    da = np.abs((az - a0 + 180) % 360 - 180)
    m = 1 / (1 + np.exp((da - wa) / edge)) / (1 + np.exp((np.abs(el - e0) - we) / edge))
    env[:] = env + m[..., None] * np.array(col) * p


for a0 in (-150, -60, 30, 120):          # четыре окна по кругу: блики есть с любого ракурса
    soft(a0, 38, 20, 17, (.90, .95, 1.0), 5.0)
    soft(a0 + 45, 20, 7, 18, (1.0, .80, .58), 2.4)
soft(0, 84, 180, 9, (1.0, .95, .88), 3.0, 4)
save_hdr("workshop_env.hdr", env, srgb=False)
print({f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in sorted(os.listdir(OUT)) if f.endswith(".hdr")}, "KiB")
