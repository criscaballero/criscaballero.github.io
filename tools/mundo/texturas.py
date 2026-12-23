"""Genera las texturas repetibles de la ciudad (albedo + normal) solo con ruido y geometría.
Uso: python texturas.py <carpeta de trabajo>. Todo es propio: no usa imágenes de terceros."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

OUT = os.path.join(sys.argv[1], 'tex'); os.makedirs(OUT, exist_ok=True)
N = 512
rng = np.random.default_rng(11)

def noise(beta=1.6, lo=1, hi=None, seed=0, n=N, aniso=(1, 1)):
    """Ruido periódico con espectro 1/f^beta, normalizado a 0..1."""
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(n)[:, None] * n * aniso[1], np.fft.fftfreq(n)[None, :] * n * aniso[0]
    f = np.hypot(fx, fy); f[0, 0] = 1
    a = f ** -beta; a[f < lo] = 0
    if hi: a[f > hi] = 0
    z = np.fft.ifft2(a * np.exp(2j * np.pi * r.random((n, n)))).real
    lo_, hi_ = np.percentile(z, [1, 99])
    return np.clip((z - lo_) / (hi_ - lo_), 0, 1)

def cells(k, seed=0, n=N, metric=2):
    """Voronoi periódico: devuelve distancia al centro, a la segunda celda, e id."""
    r = np.random.default_rng(seed); p = r.random((k, 2)) * n
    q = np.concatenate([p + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    ids = np.tile(np.arange(k), 9)
    from scipy.spatial import cKDTree
    yy, xx = np.mgrid[0:n, 0:n]; d, i = cKDTree(q).query(np.stack([yy.ravel(), xx.ravel()], 1), k=2)
    return d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), ids[i[:, 0]].reshape(n, n)

def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
def ramp(t, *cols):
    c = np.array([hexc(x) for x in cols]); t = np.clip(t, 0, 1) * (len(cols) - 1)
    i = np.minimum(t.astype(int), len(cols) - 2); f = (t - i)[..., None]
    return c[i] * (1 - f) + c[i + 1] * f
def normal(h, s):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    n = np.stack([-dx, dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5
def save(name, rgb, h=None, s=6):
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/{name}.png')
    if h is not None: Image.fromarray((normal(h, s) * 255).astype(np.uint8)).save(f'{OUT}/{name}_n.png')
def mul(rgb, m): return rgb * m[..., None]

yy, xx = np.mgrid[0:N, 0:N] / N

def bricks(cols, rows, mortar, seed, bond=.5):
    """id aleatorio por ladrillo, máscara de junta y altura con canto redondeado."""
    r = np.random.default_rng(seed)
    row = np.floor(yy * rows).astype(int); off = (row % 2) * bond
    u = (xx * cols + off) % cols; col = np.floor(u).astype(int)
    fu, fv = u - col, yy * rows - row
    du = np.minimum(fu, 1 - fu) / cols; dv = np.minimum(fv, 1 - fv) / rows
    d = np.minimum(du, dv) + (noise(1.2, 8, seed=seed + 5) - .5) * mortar * .5
    m = np.clip((d - mortar) / (mortar * .7), 0, 1)
    return r.random((rows, cols))[row % rows, col % cols], m, r.random((rows, cols))[row % rows, col % cols]

fine = noise(.7, 20, seed=1); mid = noise(1.4, 4, seed=2); big = noise(2, 1, seed=3)

# ladrillo rojo (2 m) y ladrillo claro
for name, pal, mort, sd in [('ladrillo', ('#8a4632', '#a3553d', '#b26247', '#96503c', '#7c3f30'), '#b8aa99', 5), ('ladrillo_claro', ('#b99f7f', '#c9b191', '#d3bd9f', '#bfa686', '#ae9474'), '#cfc6b6', 9)]:
    i, m, j = bricks(8, 26, .0016, sd)
    c = ramp(i, *pal) * (.86 + .28 * fine[..., None]) * (.93 + .14 * big[..., None])
    c = c * m[..., None] + hexc(mort) * (.85 + .25 * mid[..., None]) * (1 - m[..., None])
    save(name, c, m * .8 + fine * .16 + j * .08, 5)

# hormigón (4 m)
c = ramp(mid * .55 + big * .45, '#9b978f', '#aeaaa2', '#bcb8b0') * (.94 + .12 * fine[..., None])
d1, d2, _ = cells(260, 3); pores = np.clip((2.2 - d1) / 2, 0, 1)
save('hormigon', mul(c, 1 - .35 * pores), fine * .25 + mid * .2 - pores * .5, 3)

# estuco (4 m), neutro: se tiñe por edificio
c = ramp(mid * .5 + big * .5, '#dcd8d0', '#ebe8e2', '#f3f0ea') * (.96 + .08 * fine[..., None])
save('estuco', c, noise(.9, 24, seed=8) * .5 + mid * .15, 2.2)

# asfalto (6 m)
g = noise(.35, 40, seed=12)
crack = np.clip(1 - np.abs(noise(1.7, 2, seed=14) - .5) * 60, 0, 1) * (noise(2, 1, seed=15) > .72)
c = ramp(big * .5 + mid * .5, '#3e4043', '#494b4e', '#525457') * (.72 + .56 * g[..., None])
save('asfalto', mul(c, 1 - .5 * crack), g * .6 - crack * .5, 3)

# acera de losas (3 m)
i, m, j = bricks(6, 6, .0022, 21, 0)
c = ramp(i * .8 + .1, '#a7a39b', '#b4b0a8', '#c1bdb4') * (.9 + .2 * fine[..., None]) * (.94 + .12 * big[..., None])
save('acera', c * (.55 + .45 * m[..., None]), m + fine * .12 + j * .05, 3.5)

# plaza de granito, piezas más grandes a rompejuntas (4 m)
i, m, j = bricks(5, 8, .0015, 33)
c = ramp(i, '#b9afa0', '#c6bdae', '#d2cabd', '#ada293') * (.88 + .24 * noise(.5, 30, seed=35)[..., None])
save('plaza', c * (.6 + .4 * m[..., None]), m + fine * .1, 3)

# césped (6 m)
b = noise(.55, 24, seed=41, aniso=(1.6, .7)); b2 = noise(.5, 30, seed=42, aniso=(.7, 1.6))
c = ramp(mid * .45 + big * .2 + b * .35, '#3f5a26', '#55732f', '#6a8839', '#7f9848') * (.62 + .76 * np.maximum(b, b2)[..., None] ** 1.3)
save('cesped', c, np.maximum(b, b2) * .8 + mid * .3, 4)

# tierra y arena
c = ramp(mid * .6 + big * .4, '#8f7350', '#a58a63', '#b89c74') * (.8 + .4 * g[..., None])
save('tierra', c, g * .4 + mid * .6, 4)
rip = .5 + .5 * np.sin((yy * 14 + noise(2, 1, seed=52) * 2.4) * 2 * np.pi)
c = ramp(big * .5 + mid * .3 + rip * .2, '#cdb68c', '#dcc79f', '#e8d6b3') * (.93 + .14 * g[..., None])
save('arena', c, rip * .25 + g * .15, 3)

# grava de cubierta (3 m)
d1, d2, k = cells(2600, 61); r = np.random.default_rng(62).random(2600)[k]
c = ramp(r, '#85827b', '#9c988f', '#b0aca3', '#77746e') * (.55 + .45 * np.clip((d2 - d1) / 3, 0, 1)[..., None])
save('grava', c, np.clip((d2 - d1) / 5, 0, 1), 3)

# teja curva (2 m)
rows, cols = 7, 10
v = yy * rows; fr = v - np.floor(v); u = xx * cols; fu = u - np.floor(u)
arc = np.sqrt(np.clip(1 - (2 * fu - 1) ** 2, 0, 1))
idt = np.random.default_rng(71).random((rows, cols))[np.floor(v).astype(int) % rows, np.floor(u).astype(int) % cols]
c = ramp(idt, '#9c5535', '#b3663f', '#c27a50', '#8b4a30', '#a86a4c') * (.8 + .3 * mid[..., None])
c *= (.45 + .55 * arc[..., None]) * (.6 + .4 * np.clip(fr * 5, 0, 1)[..., None])
save('teja', c, arc * .9 + fr * .5, 5)

# tablones de madera (2 m)
rows = 10; v = yy * rows; fr = v - np.floor(v); rid = np.floor(v).astype(int)
grain = noise(1.1, 3, seed=81, aniso=(.12, 2.2)); jr = np.random.default_rng(82).random(rows)[rid % rows]
gap = np.clip(np.minimum(fr, 1 - fr) * 18, 0, 1)
c = ramp(jr * .5 + grain * .5, '#6f4d31', '#8c6644', '#a47c56', '#7d5a3b') * (.8 + .3 * fine[..., None])
save('madera', c * (.3 + .7 * gap[..., None]), gap * .8 + grain * .3, 4)

# chapa grecada (2 m): se tiñe
u = xx * 12; f = u - np.floor(u); prof = np.clip(np.minimum(f, 1 - f) * 7 - .7, 0, 1)
c = ramp(mid * .4 + big * .6, '#cfd2d4', '#dcdfe0', '#e8eaeb') * (.94 + .1 * fine[..., None]) * (.86 + .14 * prof[..., None])
save('chapa', c, prof, 3)

# piedra de escollera / muro de puerto (3 m)
i, m, j = bricks(5, 9, .0034, 91, .5)
c = ramp(i, '#7f7a70', '#948e83', '#a7a195', '#716c63') * (.72 + .5 * mid[..., None])
save('piedra', c * (.4 + .6 * m[..., None]), m + mid * .5, 5)

# ruido general para variar superficies grandes, y normales del agua
save('macro', np.repeat((noise(2.1, 1, seed=101) * .6 + noise(1.6, 5, seed=102) * .4)[..., None], 3, -1))
w = noise(1.55, 3, 90, seed=111, aniso=(1, 1.5)) + .5 * noise(1.2, 9, 120, seed=112, aniso=(1.3, 1))
Image.fromarray((normal(w, 7) * 255).astype(np.uint8)).save(f'{OUT}/agua_n.png')
print('texturas listas', len(os.listdir(OUT)))
