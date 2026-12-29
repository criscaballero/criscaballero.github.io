"""Texturas de suelo y pared (continuas) y paso de la luz calculada a webp.   Uso: python acabados.py <trabajo>"""
import sys, os, numpy as np
from PIL import Image
T = sys.argv[1]; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'edificio'); R = np.random.default_rng(4); N = 1024
def ruido(exp, sx=1, sy=1, n=N):  # ruido continuo con espectro 1/f; sx, sy lo estiran
    fx, fy = np.meshgrid(np.fft.fftfreq(n) * n * sx, np.fft.fftfreq(n) * n * sy); f = np.hypot(fx, fy); f[0, 0] = 1; a = np.fft.ifft2(np.fft.fft2(R.standard_normal((n, n))) / f ** exp * (f > 0)).real; return (a - a.mean()) / a.std()
def guarda(k, a, q=86): Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(D, k + '.webp'), quality=q); print(k)
if not os.path.exists(D + '/hormigon.webp') or '-t' in sys.argv:
    m = ruido(1.7) * .5 + ruido(1.1) * .35 + ruido(.3) * .15; v = .615 + m * .03; p = ruido(.6); v[p > 3.1] -= .07; guarda('hormigon', np.stack([v, v * .992, v * .972], 2))
    # hormigón visto, con las tablas del encofrado
    v = .60 + (ruido(1.5) * .5 + ruido(.7) * .35) * .04; f = 128; veta = ruido(1.2, 1, 9)
    for i in range(8): v[i * f:(i + 1) * f] += R.normal(0, .017) + veta[i * f:(i + 1) * f] * .012; v[i * f:i * f + 2] -= .09; v[i * f + 2:i * f + 4] += .03
    poro = ruido(.45); v[poro > 3.3] -= .16; guarda('cemento', np.stack([v, v * .985, v * .96], 2))
    # roble: tablas largas, veta estirada
    b = np.zeros((N, N, 3)); an = 128; g1, g2, g3 = ruido(1.3, 1, 14), ruido(.6, 1, 40), ruido(1.8, 1, 5); base = np.array([.735, .60, .445])
    for i in range(8):
        cor = sorted(R.integers(0, N, 1)); d = int(R.integers(0, N)); t = R.normal(0, .03); y = slice(i * an, (i + 1) * an); tono = np.full(N, t); tono[cor[0]:] = R.normal(0, .03); w = np.roll(g1, d, 1)[y] * .022 + np.roll(g2, d, 1)[y] * .02 + np.sin(np.roll(g3, d, 1)[y] * 7) * .012 + tono; b[y] = base * (1 + w[..., None] * np.array([1, 1.15, 1.4])); b[i * an:i * an + 2] *= .66; b[y, cor[0]:cor[0] + 2] *= .66
    guarda('roble', b)
Q = {k: np.load(f'{T}/{k}.npy').astype(np.float32) for k in ['nave', 'estudios', 'singapur', 'experiencia', 'hackatones', 'proyectos', 'fuera'] if os.path.exists(f'{T}/{k}.npy')}
for k, q in Q.items():  # exposición por sala, blanco neutro y hombro suave para no quemar
    q = q * dict(nave=.82, estudios=1.12, singapur=.84, experiencia=1.4, hackatones=.86, proyectos=.84, fuera=1.75)[k]; q = np.where(q < .55, q, .55 + .55 * (1 - np.exp(-(q - .55) / .55))); e = np.clip(q / 1.12, 0, 1); s = np.where(e < .0031308, e * 12.92, 1.055 * np.maximum(e, 1e-6) ** (1 / 2.4) - .055); s += (R.random(s.shape) - .5) / 255
    guarda('luz_' + k, np.flipud(s), 90)
