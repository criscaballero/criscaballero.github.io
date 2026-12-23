"""Piezas que se repiten (árboles, coches, gente, farolas, barcos) y las que se mueven (dron, globo, grúa, noria)."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from mathutils import Vector, Matrix
from kit import Kit, Plane, lin

def hojas(path):
    """Atlas 2x2 de follaje con transparencia: frondosa, pino, ciprés, palma."""
    S = 1024; im = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0)); rnd = random.Random(4)
    def leaf(d, x, y, L, W, a, col):
        ca, sa = math.cos(a), math.sin(a); pts = []
        for t in range(0, 21):
            u = t / 20; w = W * math.sin(math.pi * min(1, u ** .8)) ; pts.append((u * L, w))
        pts = pts + [(p[0], -p[1]) for p in reversed(pts)]
        f = lambda p: (x + p[0] * ca - p[1] * sa, y + p[0] * sa + p[1] * ca)
        d.polygon([f(p) for p in pts], fill=col); hi = tuple(min(255, int(c * 1.22)) for c in col[:3]) + (255,)
        d.polygon([f(p) for p in pts[:21]], fill=hi); d.line([f((0, 0)), f((L * .95, 0))], fill=tuple(int(c * .8) for c in col[:3]) + (255,), width=3)
    def tile(ix, iy, fn):
        t = Image.new('RGBA', (S, S), (0, 0, 0, 0)); fn(ImageDraw.Draw(t)); im.paste(t, (ix * S, iy * S), t)
    def broad(d):  # ramillas sueltas con hojas pequeñas; el contorno irregular evita que la copa parezca hecha de rosetas
        ph = [rnd.random() * math.tau for _ in range(4)]; borde = lambda a: .33 + .055 * math.sin(3 * a + ph[0]) + .04 * math.sin(5 * a + ph[1]) + .025 * math.sin(9 * a + ph[2])
        for k in range(640):
            a = rnd.random() * math.tau; r = rnd.random() ** .5 * borde(a) * S; x, y = S / 2 + math.cos(a) * r, S / 2 + math.sin(a) * r; g = rnd.random(); s = .42 + .58 * (k / 640) ** .8
            leaf(d, x, y, S * rnd.uniform(.05, .078), S * .0145, rnd.random() * math.tau, (int((104 + 50 * g) * s), int((136 + 40 * g) * s), int((52 + 26 * g) * s), 255))
    def pine(d):
        for k in range(120):
            r = (1 - k / 120) ** .6 * S * .33; a = rnd.random() * math.tau; x, y = S / 2 + math.cos(a) * r, S / 2 + math.sin(a) * r; s = .55 + .45 * k / 120
            for j in range(26):
                b = rnd.random() * math.tau; L = S * rnd.uniform(.06, .13); g = rnd.random()
                d.line([(x, y), (x + math.cos(b) * L, y + math.sin(b) * L)], fill=(int((88 + 40 * g) * s), int((118 + 34 * g) * s), int((62 + 20 * g) * s), 255), width=5)
    def cyp(d):
        for k in range(620):
            r = rnd.random() ** .5 * S * (.36 + .05 * math.sin(k)); k *= 240 / 620; a = rnd.random() * math.tau; x, y = S / 2 + math.cos(a) * r, S / 2 + math.sin(a) * r; s = .55 + .45 * k / 240; g = rnd.random()
            leaf(d, x, y, S * .06, S * .0115, -math.pi / 2 + rnd.uniform(-.5, .5), (int((72 + 30 * g) * s), int((104 + 30 * g) * s), int((58 + 16 * g) * s), 255))
    def palm(d):
        d.line([(S * .5, S * .02), (S * .5, S * .98)], fill=(120, 116, 62, 255), width=14)
        for k in range(46):
            y = S * (.03 + .94 * k / 46); L = S * .46 * math.sin(math.pi * (.12 + .8 * k / 46)) ** .8
            for sd in (-1, 1):
                g = rnd.random(); a = math.pi / 2 - sd * (math.pi / 2 - .62); leaf(d, S / 2, y, L, S * .011, a, (int(112 + 46 * g), int(146 + 34 * g), int(70 + 22 * g), 255))
    tile(0, 0, broad); tile(1, 0, pine); tile(0, 1, cyp); tile(1, 1, palm)
    # sangra el color bajo la transparencia para que no aparezcan halos
    a = np.array(im.resize((S, S), Image.LANCZOS)).astype(float); al = a[..., 3:] / 255
    bl = np.array(Image.fromarray((np.concatenate([a[..., :3] * al, a[..., 3:]], -1)).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(9))).astype(float)
    fill = bl[..., :3] / np.maximum(bl[..., 3:] / 255, .02); mean = np.array([118, 146, 70.]); fill = np.where(bl[..., 3:] < 6, mean, np.clip(fill, 0, 255))
    a[..., :3] = a[..., :3] * al + fill * (1 - al); Image.fromarray(a.astype(np.uint8), 'RGBA').save(path)

UVQ = dict(hoja=(0, .5), pino=(.5, .5), cipres=(0, 0), palma=(.5, 0))
def card(k, c, r, cen, q, rnd, flat=.5, tint=None):
    """Tarjeta de hojas orientada al azar, con normales que salen del centro de la copa."""
    n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) * flat)).normalized(); u = n.orthogonal().normalized(); v = n.cross(u); a = rnd.random() * math.tau
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a); c = Vector(c); o = Vector(cen)
    p = [c + (u * i + v * j) * r for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; uv0 = UVQ[q]; m = .004
    uv = [(uv0[0] + m + (.5 - 2 * m) * i, uv0[1] + m + (.5 - 2 * m) * j) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
    nn = [((x - o).normalized() * .8 + Vector((0, 0, .35))).normalized() for x in p]
    if n.dot(nn[0] + nn[2]) < 0: p, uv, nn = p[::-1], uv[::-1], nn[::-1]
    k.face('hoja', p, uv, None, nn, tint or (1, 1, 1))

def ao(p, c, R, lo=.5):
    d = min(1, (Vector(p) - Vector(c)).length / R); return lo + (1 - lo) * d ** 1.6

def frondoso(seed, h=9, R=3.1, n=230, q='hoja', bark='#6b5844', col=(1, 1, 1)):
    k = Kit(False); r = random.Random(seed); th = h * .36
    k.tube('pintura', [(0, 0, -.2), (.06, .03, th * .5), (.02, -.05, th), (.05, .04, h * .62)], .26, 6, lin(bark), .1)
    cs = []
    for i in range(6):
        a = math.tau * i / 6 + r.random(); e = Vector((math.cos(a) * R * .52, math.sin(a) * R * .52, h * (.52 + .2 * r.random()))); cs.append((e, R * .62)); k.tube('pintura', [(0, 0, th * .8), tuple(e * .55 + Vector((0, 0, th * .45))), tuple(e)], .1, 4, lin(bark), .03)
    cs += [(Vector((0, 0, h * .78)), R * .7), (Vector((0, 0, h * .6)), R * .8)]; cen = Vector((0, 0, h * .6))
    for i in range(n):
        c, rr = cs[i % len(cs)]; d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * rr * r.random() ** .4; p = c + d; g = ao(p, cen, R * 1.25) * r.uniform(.86, 1.12)
        card(k, p, R * r.uniform(.17, .27), cen, q, r, tint=tuple(x * g for x in col))
    return k
def pino(seed):
    k = Kit(False); r = random.Random(seed); h = 11
    k.tube('pintura', [(0, 0, -.2), (.25, .1, 3), (.1, .2, 6.2), (.2, .1, 8.4)], .3, 6, lin('#7a5a45'), .14); cen = Vector((.2, .1, 8.2))
    for i in range(5):
        a = math.tau * i / 5 + .3; k.tube('pintura', [(.1, .2, 6.2), (.2 + math.cos(a) * 1.6, math.sin(a) * 1.6, 8), (.2 + math.cos(a) * 3, math.sin(a) * 3, 9)], .13, 4, lin('#7a5a45'), .04)
    for i in range(150):
        a = r.random() * math.tau; rr = r.random() ** .5 * 4; p = Vector((.2 + math.cos(a) * rr, math.sin(a) * rr, 9.1 + 1.1 * (1 - (rr / 4) ** 2) * r.random() + r.uniform(-.4, .5))); g = ao(p, cen, 3.4) * r.uniform(.85, 1.1); card(k, p, r.uniform(.6, .95), cen, 'pino', r, 1.4, (g * .72, g * .78, g * .74))
    return k
def cipres(seed):
    k = Kit(False); r = random.Random(seed); k.tube('pintura', [(0, 0, -.2), (0, 0, 1.2)], .16, 5, lin('#6b5844'))
    for i in range(110):
        t = r.random() ** 1.15; z = .7 + 8.3 * t; R = .95 * math.sin(math.pi * min(1, .16 + .84 * (1 - t) ** .75)) ** .7 * (1 - t * .55); a = r.random() * math.tau; p = Vector((math.cos(a) * R * .75, math.sin(a) * R * .75, z)); g = r.uniform(.72, 1.05); card(k, p, .62 * (1 - .45 * t), (0, 0, z - .5), 'cipres', r, .3, (g, g, g))
    return k
def palmera(seed):
    k = Kit(False); r = random.Random(seed); h = 8.6; top = Vector((.5, .1, h)); k.tube('pintura', [(0, 0, -.2), (.05, 0, 2.5), (.25, .05, 5.6), tuple(top)], .24, 7, lin('#8c7760'), .16)
    for i in range(20):
        a = math.tau * i / 20 * 2.4 + r.random() * .3; up = r.uniform(-.1, 1.1); L = r.uniform(2.6, 3.3); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); prev = None
        for j in range(5):
            t = j / 4; c = top + d * L * t * (1 - .18 * t) + Vector((0, 0, up * 1.5 * t - 2.5 * t * t)); w = .62; n = (Vector((0, 0, 1)) + d * .5 * t).normalized(); g = .75 + .3 * t
            cur = (c - s * w - Vector((0, 0, .22)), c + s * w - Vector((0, 0, .22)), .004 + .492 * (1 - t), n, g)
            if prev:
                x0, y0 = UVQ['palma']; k.face('hoja', [prev[1], prev[0], cur[0], cur[1]], [(x0 + .48, y0 + prev[2]), (x0 + .02, y0 + prev[2]), (x0 + .02, y0 + cur[2]), (x0 + .48, y0 + cur[2])], None, [prev[3], prev[3], n, n], col=[(prev[4],) * 3] * 2 + [(g,) * 3] * 2)
            prev = cur
    return k
def arbusto(seed):
    k = Kit(False); r = random.Random(seed)
    for i in range(26):
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(0, .8)))).normalized() * r.random() ** .4 * .7; g = r.uniform(.7, 1.05); card(k, d + Vector((0, 0, .35)), r.uniform(.3, .45), (0, 0, .1), 'hoja', r, tint=(g, g * 1.02, g * .9))
    return k

def coche(tipo='turismo'):
    """La carrocería se tiñe por instancia: solo los paños de material 'carroceria'."""
    k = Kit(False); W = .9; bus = tipo == 'furgon'
    pr = [(-2.1, .35), (-2.15, .72), (-1.95, .95), (-1.2, 1.0)] ; roof = [(-.75, 1.46), (.55, 1.5), (1.35, 1.02)]; nose = [(2.0, .86), (2.18, .6), (2.12, .35)]
    if bus: pr = [(-2.5, .4), (-2.55, 1.0), (-2.5, 1.35)]; roof = [(-2.4, 2.15), (1.2, 2.2), (1.9, 1.3)]; nose = [(2.45, 1.05), (2.55, .7), (2.5, .4)]
    body = pr + nose; full = pr + roof + nose
    def shell(p0, p1, y0, y1, mat, t=(1, 1, 1), cham=.0):
        a, b = Vector((p0[0], -y0, p0[1])), Vector((p1[0], -y1, p1[1])); q = [a, b, Vector((p1[0], y1, p1[1])), Vector((p0[0], y0, p0[1]))][::-1]; k.face(mat, q, [(0, 0)] * 4, None, None, t)
    wd = lambda z: W if z < 1.03 else W * (1 - .24 * min(1, (z - 1.0) / .5)) if not bus else W * 1.05 * (1 - .06 * max(0, z - 1.3))
    for i in range(len(full) - 1):
        a, b = full[i], full[i + 1]; glass = (.99 < a[1] < 1.2 and b[1] > 1.4) or (a[1] > 1.4 and b[1] < 1.35); 
        if bus: glass = a[1] > 2.1 and b[1] < 1.4
        shell(b, a, wd(b[1]), wd(a[1]), 'vidrio' if glass else 'carroceria', lin('#141a20') if glass else (1, 1, 1))
    for sd in (-1, 1):
        def side(pts, mat, t=(1, 1, 1), off=0):
            q = [Vector((x, sd * (wd(z) + off), z)) for x, z in pts]; q = q if sd < 0 else q[::-1]; k.face(mat, q, [(0, 0)] * len(q), None, None, t)
        side(nose[::-1][:1] + [(2.0, .86) if not bus else nose[0]] + ([pr[-1]] if not bus else [pr[2]]) + pr[:3][::-1][(0 if not bus else 1):], 'carroceria') if False else None
        low = [pr[0], nose[2], nose[1], nose[0]] + ([roof[2]] if not bus else [roof[2]]) + [pr[-1]] + ([pr[2], pr[1]] if not bus else [pr[1]])
        side(low, 'carroceria')
        if bus: side([pr[2], (1.9, 1.3), (1.2, 2.2), (-2.4, 2.15)], 'carroceria'); side([(1.0, 1.35), (1.8, 1.33), (1.2, 2.05), (1.0, 2.05)], 'vidrio', lin('#141a20'), .01)
        else: side([pr[-1], roof[2], roof[1], roof[0]], 'vidrio', lin('#141a20')); side([(-.12, 1.0), (0, 1.0), (0, 1.47), (-.12, 1.47)], 'carroceria', off=.012)
        for wx in ((-1.35, 1.35) if not bus else (-1.6, 1.6)):
            c = Vector((wx, sd * (W - .08), .34)); s = 12; R = .34
            ring = [c + Vector((math.cos(math.tau * i / s) * R, sd * .1, math.sin(math.tau * i / s) * R)) for i in range(s)]; inn = [p - Vector((0, sd * .24, 0)) for p in ring]
            k.face('pintura', ring if sd < 0 else ring[::-1], [(0, 0)] * s, None, None, lin('#17181a'))
            hub = [c + Vector((math.cos(math.tau * i / 8) * .19, sd * .11, math.sin(math.tau * i / 8) * .19)) for i in range(8)]; k.face('metal', hub if sd < 0 else hub[::-1], [(0, 0)] * 8, None, None, lin('#a8adb2'))
            for i in range(s):
                q = [ring[i], ring[(i + 1) % s], inn[(i + 1) % s], inn[i]]; k.face('pintura', q if sd > 0 else q[::-1], [(0, 0)] * 4, None, None, lin('#17181a'))
        fx = nose[1][0] + .01; rx = pr[1][0] - .01
        for x, col, m, s2 in ((fx, '#fff4dc', 'faro', 1), (rx, '#ff2a1a', 'piloto', -1)):
            y0, y1 = sd * .5, sd * .82; z0, z1 = (.62, .76) if s2 > 0 else (.74, .88); q = [Vector((x, y0, z0)), Vector((x, y1, z0)), Vector((x - .04 * s2, y1, z1)), Vector((x - .04 * s2, y0, z1))]
            if (y1 > y0) != (s2 > 0): q = q[::-1]
            k.face(m, q, [(0, 0)] * 4, None, None, lin(col))
    return k

def persona(seed, camisa='#ffffff', pantalon='#2b3348', pelo='#2a1a12', paso=.16):
    k = Kit(False); piel = lin('#c99a7a'); g = lambda c, s, t, m='pintura': k.box(m, c, s, 0, t)
    for sd in (-1, 1): k.tube('pintura', [(sd * .09, sd * paso, 0), (sd * .085, sd * paso * .5, .42), (sd * .07, 0, .84)], .055, 5, lin(pantalon), .085); g((sd * .09, sd * paso + .05, 0), (.09, .24, .07), lin('#1c1c20'))
    k.lathe('ropa', (0, 0, .8), [(.0, 0), (.15, 0), (.145, .25), (.17, .5), (.13, .62), (.05, .66)], 8, (1, 1, 1), sy=.68)
    for sd in (-1, 1): k.tube('ropa', [(sd * .19, 0, 1.38), (sd * .22, -sd * paso * .5, 1.12), (sd * .2, -sd * paso, .9)], .05, 5, (1, 1, 1), .036); k.sphere('pintura', (sd * .2, -sd * paso, .87), .042, 6, 4, piel)
    k.tube('pintura', [(0, 0, 1.44), (0, 0, 1.54)], .05, 5, piel); k.sphere('pintura', (0, 0, 1.63), .105, 8, 6, piel, 1.15); k.sphere('pintura', (0, -.02, 1.665), .112, 8, 5, lin(pelo), 1.0)
    return k
def farola():
    k = Kit(False); t = lin('#2b2f33')
    k.lathe('metal', (0, 0, 0), [(.16, 0), (.16, .5), (.08, .62), (.06, 5.6)], 8, t); k.tube('metal', [(0, 0, 5.5), (.25, 0, 6.05), (1.3, 0, 6.2)], .045, 5, t); k.box('metal', (1.25, 0, 6.12), (.75, .26, .1), 0, t); k.box('luz_calle', (1.25, 0, 6.075), (.6, .2, .05), 0, lin('#ffd9a0'), True); return k
def banco():
    k = Kit(False)
    for i in range(3): k.box('pintura', (0, -.17 + i * .17, .42), (1.7, .14, .05), 0, lin('#8a6240'))
    for i in range(2): k.box('pintura', (0, .27 + i * .03, .6 + i * .17), (1.7, .05, .13), 0, lin('#8a6240'))
    for x in (-.65, .65): k.box('metal', (x, 0, 0), (.06, .5, .42), 0, lin('#2b2f33'))
    return k
def terraza(tela='#f3efe4'):
    k = Kit(False); k.tube('metal', [(0, 0, 0), (0, 0, 2.75)], .035, 6, lin('#d9dcde')); k.lathe('hormigon', (0, 0, 0), [(.28, 0), (.28, .09), (0, .1)], 10); t = lin(tela); d = tuple(c * .86 for c in t)
    k.lathe('toldo', (0, 0, 2.15), [(1.55, 0), (1.5, .12), (.7, .42), (0, .62)], 8, smooth=False, colf=lambda i, j: t if j % 2 else d); k.lathe('toldo', (0, 0, 2.12), [(0, .6), (.7, .42), (1.5, .12)], 8, d, smooth=False)
    k.lathe('metal', (0, 0, 0), [(0, .72), (.42, .72), (.42, .75), (0, .755)][:1] + [(.42, .72), (.42, .755), (0, .76)], 12, lin('#e9e7e1'))
    for i in range(4):
        a = math.tau * i / 4 + .5; x, y = math.cos(a) * .85, math.sin(a) * .85; k.box('pintura', (x, y, .42), (.42, .42, .05), a, lin('#c49a63')); k.box('pintura', (x + math.cos(a) * .2, y + math.sin(a) * .2, .47), (.05, .42, .4), a, lin('#c49a63')); [k.tube('metal', [(x + math.cos(a + b) * .24, y + math.sin(a + b) * .24, 0), (x + math.cos(a + b) * .24, y + math.sin(a + b) * .24, .42)], .015, 3, lin('#3a3f43')) for b in (.78, 2.35, 3.93, 5.5)]
    return k
def velero(vela=False):
    k = Kit(False); n = 9; st = []
    for i in range(n):
        t = i / (n - 1); x = -3.6 + 7.4 * t; w = 1.25 * math.sin(math.pi * (.22 + .78 * t)) ** .75 if t < .98 else .03; st.append((x, w, .85 + .25 * t * t, -.5 * (1 - (2 * t - .9) ** 2 * .7)))
    for i in range(n - 1):
        a, b = st[i], st[i + 1]
        for sd in (-1, 1):
            for z0a, z1a, z0b, z1b, f0, f1, t in ((a[3], .35, b[3], .35, .45, .9, '#20304a'), (.35, a[2], .35, b[2], .9, 1, '#f1f1ec')):
                q = [Vector((a[0], sd * a[1] * f0, z0a)), Vector((b[0], sd * b[1] * f0, z0b)), Vector((b[0], sd * b[1] * f1, z1b)), Vector((a[0], sd * a[1] * f1, z1a))]; k.face('pintura', q if sd < 0 else q[::-1], [(0, 0)] * 4, None, None, lin(t))
        q = [Vector((a[0], -a[1], a[2])), Vector((b[0], -b[1], b[2])), Vector((b[0], b[1], b[2])), Vector((a[0], a[1], a[2]))]; k.face('madera', q, [(p.y, p.x) for p in q], None, None, (1.1, 1.05, 1))
    q = [Vector((-3.6, sd * w, z)) for sd, w, z in ((1, st[0][1] * .5, st[0][3]), (-1, st[0][1] * .5, st[0][3]), (-1, st[0][1], st[0][2]), (1, st[0][1], st[0][2]))]; k.face('pintura', q, [(0, 0)] * 4, None, None, lin('#f1f1ec'))
    k.box('pintura', (.1, 0, .9), (2.6, 1.3, .5), 0, lin('#f4f3ee')); k.box('vidrio', (.1, 0, 1.08), (2.2, 1.34, .2), 0, lin('#1a2630')); k.tube('metal', [(.7, 0, .9), (.7, 0, 10)], .06, 6, lin('#d8dcde')); k.tube('metal', [(.7, 0, 1.9), (-3, 0, 1.95)], .05, 5, lin('#d8dcde'))
    for e in ((3.7, 0, 1.1), (-3.5, 0, 1.0)): k.tube('metal', [e, (.7, 0, 9.8)], .015, 3, lin('#c0c4c6'))
    if vela:
        for (ax, az), (bx, bz), (cx, cz), y in (((.6, 2.1), (-2.9, 2.1), (.6, 9.7), .35), ((3.5, 1.4), (.9, 1.9), (.8, 9), .45)):
            m = 6
            for i in range(m):
                for j in range(m - i):
                    def pt(i, j): u, v = i / m, j / m; x = ax + (bx - ax) * u + (cx - ax) * v; z = az + (bz - az) * u + (cz - az) * v; return Vector((x, y * math.sin(math.pi * min(1, u + v * .6)) * (1 - v), z))
                    for tri in ([(i, j), (i + 1, j), (i, j + 1)],) + (([(i + 1, j), (i + 1, j + 1), (i, j + 1)],) if i + j < m - 1 else ()): k.face('vela', [pt(*t) for t in tri], [(0, 0)] * 3, None, None, lin('#f6f3ea'))
    else: k.tube('pintura', [(.55, 0, 2.05), (-2.9, 0, 2.08)], .13, 6, lin('#2c4470'))
    return k
def dron():
    """Dron de cámara plegable; las hélices van aparte para poder girarlas."""
    k = Kit(False); g, d = lin('#d9dcdf'), lin('#2a2d31'); L = 0
    sec = [(-.98, .2, .05), (-.9, .34, .2), (-.4, .42, .27), (.3, .42, .27), (.78, .34, .22), (1.0, .2, .08)]; S = 14
    def ring(s): return [Vector((s[0], math.copysign(abs(math.cos(a)) ** .55, math.cos(a)) * s[1], math.copysign(abs(math.sin(a)) ** .55, math.sin(a)) * s[2])) for a in (math.tau * i / S for i in range(S))]
    R = [ring(s) for s in sec]
    for i in range(len(R) - 1):
        for j in range(S):
            q = [R[i][j], R[i][(j + 1) % S], R[i + 1][(j + 1) % S], R[i + 1][j]]; q = q[::-1]; nn = [Vector((p.x * .15, p.y * 2.2, p.z * 4.5)).normalized() for p in q]; k.face('pintura', q, [(0, 0)] * 4, None, nn, g if (R[i][j].z + R[i][(j + 1) % S].z) > -.05 else d)
    k.face('pintura', R[0][::1], [(0, 0)] * S, None, None, d); k.face('pintura', R[-1][::-1], [(0, 0)] * S, None, None, d)
    k.box('pintura', (-.35, 0, .24), (.9, .46, .07), 0, lin('#b9bdc1')); k.box('emisor', (-.76, 0, .27), (.05, .3, .03), 0, lin('#3ddc84'))
    hubs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = Vector((sx * .55, sy * .3, .06)); b = Vector((sx * 1.18, sy * 1.28, .14)); k.tube('pintura', [a, (a + b) / 2 + Vector((0, 0, .02)), b], .095, 8, g, .075); hubs.append(tuple(b + Vector((0, 0, .2))))
            k.lathe('metal', tuple(b - Vector((0, 0, .08))), [(0, 0), (.12, 0), (.135, .05), (.135, .22), (.1, .27), (0, .28)], 14, d); k.tube('pintura', [tuple(b), tuple(b - Vector((0, 0, .5)))], .045, 6, d, .03, True); k.box('emisor', (b.x, b.y, b.z - .12), (.07, .07, .035), 0, lin('#ff3b30' if sx > 0 else '#3ddc84'), True)
    k.tube('metal', [(.86, -.2, -.05), (.96, -.24, -.2), (.96, -.2, -.24)], .035, 6, d); k.tube('metal', [(.86, .2, -.05), (.96, .24, -.2), (.96, .2, -.24)], .035, 6, d); k.box('pintura', (.98, 0, -.38), (.34, .32, .28), 0, d); k.lathe('metal', (0, 0, 0), [(0, 0)] * 2, 3) if False else None
    for r, x, t, m in ((.115, 1.17, '#3a3e43', 'metal'), (.085, 1.176, '#0a0e14', 'vidrio')): k.face(m, [Vector((x, math.cos(math.tau * i / 16) * r, -.24 + math.sin(math.tau * i / 16) * r)) for i in range(16)], [(0, 0)] * 16, None, None, lin(t))
    return k, hubs
def helice():
    k = Kit(False)
    for s in (0, math.pi):
        prev = None
        for i in range(7):
            t = i / 6; r = .05 + .78 * t; w = .1 * math.sin(math.pi * (.2 + .72 * t)) + .012; p = [Matrix.Rotation(s, 3, 'Z') @ Vector((r, y, y * (.35 - .25 * t))) for y in (-w, w)]
            if prev: k.face('pintura', [prev[0], p[0], p[1], prev[1]], [(0, 0)] * 4, None, None, lin('#1d2024'))
            prev = p
    k.lathe('metal', (0, 0, -.03), [(0, 0), (.06, 0), (.05, .07), (0, .08)], 10, lin('#c8ccd0')); return k
def globo(cols=('#141a3a', '#ffcf4a', '#f3f1ea', '#e64d8b')):
    k = Kit(False); G = 24; pr = []
    for i in range(19):
        t = i / 18; a = math.pi * (.0 + t); r = 6.4 * math.sin(a) ** (1.0 if t > .45 else .92); z = -math.cos(a) * 7.2
        if t < .5: r = max(.95, 6.4 * math.sin(math.pi / 2 * min(1, t * 2.0 + .06)) ** 1.15)
        pr.append((r if t < 1 else 0, z + 15))
    def colf(i, j):
        if 8 <= i <= 10: return lin(cols[0])
        return lin((cols[1], cols[2])[j % 2] if i > 10 or i < 6 else (cols[3], cols[2])[j % 2])
    k.lathe('globo', (0, 0, 0), pr, G, colf=colf)
    z0 = pr[0][1]
    for sx in (-1, 1):
        for sy in (-1, 1): k.tube('metal', [(sx * .62, sy * .62, z0 - 3.0), (sx * .75, sy * .75, z0 + .2)], .025, 3, lin('#3a3a3a'))
    k.box('madera', (0, 0, z0 - 4.2), (1.5, 1.5, 1.25), 0, lin('#b98a55'), True); k.box('pintura', (0, 0, z0 - 2.98), (1.62, 1.62, .1), 0, lin('#5a3a22')); k.lathe('metal', (0, 0, z0 - 1.5), [(0, 0), (.16, 0), (.2, .4), (0, .42)], 10, lin('#b8bcc0')); return k
def gaviota():
    k = Kit(False)
    for sd in (-1, 1):
        a = [Vector((.18, 0, 0)), Vector((-.16, 0, 0)), Vector((-.1, sd * .55, .14)), Vector((.14, sd * .55, .14))]; b = [a[3], a[2], Vector((-.2, sd * 1.15, .02))]
        k.face('ala', a if sd > 0 else a[::-1], [(0, abs(p.y)) for p in (a if sd > 0 else a[::-1])], None, None, lin('#f4f4f0')); k.face('ala', b if sd > 0 else b[::-1], [(0, abs(p.y)) for p in (b if sd > 0 else b[::-1])], None, None, lin('#9a9fa4'))
    k.lathe('ala', (0, 0, 0), [(0, -.02), (.08, 0), (0, .05)], 6, lin('#ffffff'), sx=4); return k
def gato():
    k = Kit(False); o, w = lin('#d98a3c'), lin('#f5e9d8')
    k.lathe('pintura', (0, 0, 0), [(0, 0), (.17, .02), (.2, .16), (.15, .36), (.09, .46), (0, .5)], 12, o, sy=.8); k.sphere('pintura', (.05, 0, .56), .125, 12, 8, o); k.sphere('pintura', (.14, 0, .52), .055, 8, 6, w)
    for sd in (-1, 1): k.face('pintura', [Vector((.03, sd * .03, .65)), Vector((.03, sd * .12, .63)), Vector((.02, sd * .09, .76))][::sd], [(0, 0)] * 3, None, None, o); k.face('pintura', [Vector((.03, sd * .03, .65)), Vector((.03, sd * .12, .63)), Vector((.02, sd * .09, .76))][::-sd], [(0, 0)] * 3, None, None, o); k.box('pintura', (.15, sd * .07, 0), (.1, .07, .2), 0, w); k.sphere('pintura', (.165, sd * .045, .585), .016, 6, 4, lin('#10140c'))
    k.tube('pintura', [(-.15, 0, .05), (-.35, .1, .08), (-.42, .25, .2), (-.35, .33, .34)], .045, 6, o, .03, True); return k
