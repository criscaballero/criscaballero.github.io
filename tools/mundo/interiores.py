"""Modela una sala, calcula su luz y la exporta.
Uso: python interiores.py <trabajo> <sala> [muestras] [tamaño]   (sala: uc3m singapur biblioteca ttd ey prosper arena lab post)
Coordenadas: x a la derecha, y hacia el fondo (se entra por y = -D/2 mirando hacia +y), z arriba. Metros."""
import sys, os, json, math, random, time
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ciudad, escena, kit
from kit import Kit, Plane, lin, pack
from glb import GLB, leer, unir

T = os.path.abspath(sys.argv[1]); SALA = sys.argv[2]; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 96; SZ = int(sys.argv[4]) if len(sys.argv) > 4 else 1024
S = os.path.join(T, 'salas'); os.makedirs(S, exist_ok=True); rnd = random.Random(sum(map(ord, SALA))); TAU = math.tau; ciudad.TRABAJO = T
K, A, B = Kit(), Kit(False), Kit(False)      # con luz calculada · detalle · detalle en sombra (libros, huecos)
ciudad.K, ciudad.A = K, A; caja, muro, rotulo = ciudad.caja, ciudad.muro, ciudad.rotulo
X, OBS, COSAS, GENTE, INFO = {}, [], [], [], {}
MAD, ROBLE, NOGAL, BLA, GRIS, NEG, ORO = lin('#c49a63'), lin('#d9b98a'), lin('#6b4a30'), lin('#f1efe9'), lin('#8d9298'), lin('#22252a'), lin('#ffc93c')

class En:
    """Marco local de un mueble: posición, giro y ayudas para colocar piezas."""
    def __init__(s, x, y, r=0, z=0): s.x, s.y, s.r, s.z = x, y, math.radians(r), z; s.c, s.s = math.cos(s.r), math.sin(s.r)
    def p(s, a, b, z=0): return (s.x + a * s.c - b * s.s, s.y + a * s.s + b * s.c, s.z + z)
    def box(s, mat, c, t, tint=(1, 1, 1), k=None, rot=0, bottom=True, **q): (k or A).box(mat, s.p(*c), t, s.r + rot, tint, bottom, **q)
    def lathe(s, mat, c, prof, seg=16, tint=(1, 1, 1), k=None, **q): (k or A).lathe(mat, s.p(*c), prof, seg, tint, rot=s.r, **q)
    def tube(s, mat, pts, r, seg=6, tint=(1, 1, 1), k=None, **q): (k or A).tube(mat, [s.p(*c) for c in pts], r, seg, tint, **q)
    def plano(s, o, u, v): q = lambda d: (d[0] * s.c - d[1] * s.s, d[0] * s.s + d[1] * s.c, d[2]); return Plane(s.p(*o), q(u), q(v))
    def obs(s, w, d, a=0, b=0): x, y, _ = s.p(a, b); OBS.append([round(x, 2), round(-y, 2), round(w, 2), round(d, 2), round(s.r, 3)])
    def en(s, a, b, r=0, z=0): x, y, zz = s.p(a, b, z); return En(x, y, math.degrees(s.r) + r, zz)
def pant(n, P, a, b, w, h, c=0, uv=None):  # pantalla, cartel o luz: la textura la pone la web
    X.setdefault(n, []).append(([P.p(a, b, c), P.p(a + w, b, c), P.p(a + w, b + h, c), P.p(a, b + h, c)], uv or [(0, 0), (1, 0), (1, 1), (0, 1)], None, None, [(1, 1, 1)] * 4))
def cosa(i, x, y, z=1.5, r=1.9): COSAS.append(dict(id=i, x=round(x, 2), z=round(-y, 2), y=z, r=r))
def quien(x, y, r, clip='quieta', sexo='', y0=0): GENTE.append(dict(x=round(x, 2), z=round(-y, 2), y=y0, r=round(math.radians(r), 3), clip=clip, sexo=sexo))
blando = lambda w, h, e=.06: [(0, 0), (w - e, 0), (w - e * .3, e * .3), (w, e), (w, h - e), (w - e * .3, h - e * .3), (w - e, h), (0, h)]

# ---------- la caja de la sala ----------
def sala(W, D, H, piso, muros, techo=(1, 1, 1), zoc='#e9e7e1', huecos={}, nada=()):
    """muros = (material, tinte) o por lado; huecos = lado -> (lista de (a, ancho), base, alto, travesaños)"""
    INFO.update(W=W, D=D, H=H); K.poly(piso[0], [[(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]], 0, piso[1], d=1.5)
    K.poly('estuco', [[(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]], H, techo, flip=True, d=.55); R = {}
    for l, a, b in (('N', (-W / 2, D / 2), (W / 2, D / 2)), ('E', (W / 2, D / 2), (W / 2, -D / 2)), ('S', (W / 2, -D / 2), (-W / 2, -D / 2)), ('O', (-W / 2, -D / 2), (-W / 2, D / 2))):
        m, t = muros[l] if isinstance(muros, dict) else muros; L = math.dist(a, b); hu = [(h, None) for h in [huecos.get(l)] if h]
        if l == 'S': xs, z, h, tr = [(L / 2 - 1.15, 2.3)], 0, 2.55, 1
        elif hu: xs, z, h, tr = hu[0][0]
        else: xs, z, h, tr = [], 0, 0, 0
        def cierre(P, a, b, w, h, i, j, l=l, L=L, tr=tr):
            f = lin('#2b2f33') if l == 'S' or tr != 1 else lin('#efece4'); rec = -.26; ch = K.chart(.6)
            for o, u, v, w1, h1 in ((P.p(a, b), P.n * -1, P.v, .26, h), (P.p(a + w, b, -.26), P.n, P.v, .26, h), (P.p(a, b + h), P.u, P.n * -1, w, .26), (P.p(a, b, -.26), P.u, P.n, w, .26)): q = Plane(o, u, v); K.quad('estuco', q, 0, 0, w1, h1, 0, None, BLA, d=.6)
            pant('ventana', P, a, b, w, h, rec, [(a / L, b / 5), ((a + w) / L, b / 5), ((a + w) / L, (b + h) / 5), (a / L, (b + h) / 5)])
            for q in [(a, b, .07, h), (a + w - .07, b, .07, h), (a, b, w, .07), (a, b + h - .07, w, .07)] + [(a + w * (k + 1) / (tr + 1) - .03, b, .06, h) for k in range(tr)]: caja(P, *q, .06, 'pintura', f, rec + .01)
            if l == 'S':
                for sx in (-.16, .1): caja(P, a + w / 2 + sx, .95, .06, .5, .07, 'metal', lin('#d9dcde'), rec + .07)
        R[l], _ = muro(a, b, 0, H, m, t, (xs, [(z, h)] if xs else []), cierre)
        if zoc and l not in nada:
            P = R[l]
            for a0, a1 in ([(0, L / 2 - 1.15), (L / 2 + 1.15, L)] if l == 'S' else [(0, L)] if z > .2 or not xs else []): caja(P, a0, 0, a1 - a0, .12, .02, 'pintura', lin(zoc))
    P = R['S']; caja(P, W / 2 - .35, 2.75, .7, .22, .06, 'pintura', lin('#1f7a4d')); rotulo('SALIDA', P, W / 2, 2.86, .1, 'pintura', (1, 1, 1), 'rotulo', .02, .07); INFO['puerta'] = [0, round(D / 2 - 1.1, 2)]
    return R
def luz(x, y, w, d, H, r=0, e=1, marco=True):  # panel del techo
    e_ = En(x, y, r, H - .035); P = e_.plano((-w / 2, -d / 2, 0), (1, 0, 0), (0, -1, 0)); P = Plane(e_.p(-w / 2, d / 2), P.u, P.v); pant('luz', P, 0, 0, w, d, 0)
    if marco: e_.box('pintura', (0, 0, .002), (w + .06, d + .06, .03), BLA, bottom=False)
def colgante(x, y, z, H, col=NEG, r=.2):
    A.tube('metal', [(x, y, H), (x, y, z + r * .8)], .008, 4, NEG); A.lathe('pintura', (x, y, z), [(r, 0), (r * .92, r * .35), (r * .5, r * .75), (.03, r * .85)], 18, col); A.lathe('pintura', (x, y, z), [(.03, r * .82), (r * .48, r * .72), (r * .9, r * .33), (r * .98, 0)], 18, BLA); P = Plane((x - r * .6, y + r * .6, z + .02), (1, 0, 0), (0, -1, 0)); pant('luz', P, 0, 0, r * 1.2, r * 1.2)

# ---------- muebles ----------
def mesa(e, w, d, h=.74, t=ROBLE, pie=NEG, obs=True):
    e.box('madera', (0, 0, h - .04), (w, d, .04), t, K, d=1)
    for a in (-1, 1):
        for b in (-1, 1): e.box('metal', (a * (w / 2 - .07), b * (d / 2 - .07), 0), (.05, .05, h - .04), pie)
    if obs: e.obs(w, d)
def silla(e, col=BLA, pata=MAD):
    e.lathe('pintura', (0, 0, .43), [(0, 0), (.21, .0), (.23, .025), (.21, .05), (0, .045)], 14, col, sup=4); e.box('pintura', (0, -.215, .5), (.4, .03, .36), col)
    for a in (-1, 1):
        for b in (-1, 1): e.tube('madera', [(a * .15, b * .15, .43), (a * .2, b * .2, 0)], .016, 5, pata)
        e.box('pintura', (a * .15, -.21, .43), (.03, .03, .12), col)
def silla_of(e, col=NEG):
    e.lathe('ropa', (0, 0, .43), [(0, 0), (.22, 0), (.25, .03), (.25, .06), (.21, .09), (0, .1)], 14, col, sup=4); e.box('ropa', (0, -.24, .56), (.44, .06, .5), col); e.box('metal', (0, -.25, .48), (.06, .03, .2), GRIS); e.tube('metal', [(0, 0, .1), (0, 0, .43)], .03, 8, GRIS)
    for i in range(5): a = TAU * i / 5; e.tube('metal', [(0, 0, .1), (math.cos(a) * .28, math.sin(a) * .28, .05)], .018, 5, GRIS); e.lathe('pintura', (math.cos(a) * .28, math.sin(a) * .28, 0), [(0, 0), (.03, .01), (.03, .05), (0, .06)], 8, NEG)
def monitor(e, w=.62, n='pc', h=None, pie=True):
    h = h or w * .58; z = .12 if pie else 0; e.box('pintura', (0, .02, z), (w + .03, .03, h + .03), NEG); pant(n, e.plano((-w / 2, 0, z + .015), (1, 0, 0), (0, 0, 1)), 0, 0, w, h, .003)
    if pie: e.box('metal', (0, .04, 0), (.05, .03, .2), GRIS); e.box('metal', (0, .02, 0), (.24, .18, .012), GRIS)
def teclado(e): e.box('pintura', (0, 0, 0), (.42, .13, .014), lin('#e6e8ea')); e.box('pintura', (.32, 0, 0), (.06, .1, .02), lin('#e6e8ea'))
def portatil(e, n='pc'):
    e.box('metal', (0, 0, 0), (.34, .24, .014), lin('#b9bdc2')); e.box('pintura', (0, -.01, .0145), (.29, .11, .001), NEG); c, s = math.cos(.28), math.sin(.28); P = e.plano((-.17, .12, .014), (1, 0, 0), (0, s, c)); q = [P.p(0, 0, -.008), P.p(0, .225, -.008), P.p(.34, .225, -.008), P.p(.34, 0, -.008)]; A.face('metal', q, [(0, 0)] * 4, tint=lin('#b9bdc2')); A.face('pintura', [P.p(0, 0, 0), P.p(.34, 0, 0), P.p(.34, .225, 0), P.p(0, .225, 0)], [(0, 0)] * 4, tint=NEG); pant(n, P, .008, .01, .324, .205, .002)
def taza(e, col=BLA): e.lathe('pintura', (0, 0, 0), [(0, 0), (.036, 0), (.04, .09), (.034, .088), (.032, .02), (0, .02)], 12, col)
def papeles(e, n=3):
    for i in range(n): e.box('pintura', (0, 0, i * .004), (.21, .297, .003), (.92, .91, .88), rot=rnd.uniform(-.25, .25))
def puesto(e, w=1.5, n='pc', doble=False, col=NEG, t=BLA):
    mesa(e, w, .75, .74, t); q = e.en(0, .12, 0, .74)
    for a in ((-.34, .34) if doble else (0,)): monitor(q.en(a, 0, -a * 28), .6, n)
    teclado(e.en(0, -.18, 0, .74)); taza(e.en(w * .4, -.05, 0, .74), rnd.choice([ORO, BLA, lin('#4fa3a0')])); silla_of(e.en(rnd.uniform(-.1, .1), -.72, rnd.uniform(-14, 14)), col)
def planta(e, h=1.1, col='#3d7a45', maceta=BLA, n=15):
    r = .15 + h * .05; e.lathe('pintura', (0, 0, 0), [(0, 0), (r * .78, 0), (r, r * 1.9), (r * .9, r * 1.9), (r * .86, r * 1.7), (0, r * 1.7)], 18, maceta, K); z0 = r * 1.7; c0 = lin(col)
    for i in range(n):
        a = i * 2.4; f = .35 + .65 * (i % 5) / 4; L = h * (.55 + .3 * rnd.random()); inc = .25 + .75 * f; dx, dy = math.cos(a), math.sin(a); pts = [(dx * L * inc * t ** 1.5, dy * L * inc * t ** 1.5, z0 + L * (t * 1.15 - .55 * t * t * inc)) for t in (0, .35, .65, .85, 1)]; wi = [.012, .07, .1, .07, .004]; col_ = tuple(k * rnd.uniform(.7, 1.25) for k in c0)
        for j in range(4):
            p, q = pts[j], pts[j + 1]; w1, w2 = wi[j] * h, wi[j + 1] * h; F = [e.p(p[0] - dy * w1, p[1] + dx * w1, p[2]), e.p(p[0] + dy * w1, p[1] - dx * w1, p[2]), e.p(q[0] + dy * w2, q[1] - dx * w2, q[2]), e.p(q[0] - dy * w2, q[1] + dx * w2, q[2])]; A.face('ropa', F, [(0, 0)] * 4, tint=col_); A.face('ropa', F[::-1], [(0, 0)] * 4, tint=tuple(k * .7 for k in col_))
    e.obs(.4, .4)
def sofa(e, w=2.1, col='#3f5f7a'):
    t = lin(col); e.box('ropa', (0, 0, .1), (w, .85, .22), t, K); e.box('ropa', (0, .36, .3), (w, .16, .48), t, K); n = 3 if w > 1.8 else 2 if w > 1.2 else 1
    for s in (-1, 1): e.box('ropa', (s * (w / 2 - .09), 0, .3), (.18, .85, .26), t, K)
    for i in range(n): u = (w - .4) / n; x = -w / 2 + .2 + u * (i + .5); e.lathe('ropa', (x, -.06, .31), [(0, 0), (u * .46, 0), (u * .5, .05), (u * .49, .11), (u * .4, .14), (0, .15)], 20, tuple(c * 1.08 for c in t), sup=6, sy=.62 / u); e.lathe('ropa', (x, .22, .42), [(0, 0), (u * .44, .02), (u * .48, .2), (u * .4, .37), (0, .4)], 16, tuple(c * 1.05 for c in t), sup=4, sy=.2)
    e.obs(w, .85)
def puff(e, col): t = lin(col); e.lathe('ropa', (0, 0, 0), [(0, 0), (.36, .02), (.46, .16), (.44, .32), (.3, .5), (.12, .62), (0, .64)], 18, t, K, skew=lambda z: (0, z * .18)); e.obs(.8, .8)
def alfombra(x, y, w, d, c1, c2=None, r=0): e = En(x, y, r); e.box('ropa', (0, 0, .001), (w, d, .012), lin(c1), K, bottom=False, d=1.2); [e.box('ropa', (0, s * (d / 2 - .22), .0125), (w - .3, .07, .002), lin(c2), bottom=False) for s in (-1, 1) if c2]
def libros(e, w, prof=.2, llena=.93, altos=(.2, .3)):
    PAL = ['#7b2d26', '#1f3a5f', '#3f5a3a', '#c9a24b', '#e6dfd0', '#5a3d5c', '#22262e', '#b5532d', '#3b7a85', '#8c8f94']; x = -w / 2
    while x < w / 2 - .03:
        g = rnd.uniform(.022, .055); h = rnd.uniform(*altos)
        if rnd.random() < llena: e.box('pintura', (x + g / 2, rnd.uniform(-.015, .015), 0), (g * .94, prof * rnd.uniform(.8, 1), h), tuple(k * rnd.uniform(.7, 1.1) for k in lin(rnd.choice(PAL))), B, bottom=False)
        else: x += g
        x += g
def estanteria(e, w, h, t=NOGAL, balda=.38, llena=.93, obs=True, d=.32):
    n = int((h - .1) / balda)
    for s in (-1, 1): e.box('madera', (s * (w / 2 - .02), 0, 0), (.04, d, h), t, K)
    e.box('madera', (0, d / 2 - .01, 0), (w, .02, h), tuple(k * .7 for k in t), K)
    m = max(1, round(w / 1.2)); u = w / m
    for i in range(n + 1):
        z = .08 + i * balda if i < n else h - .04; e.box('madera', (0, 0, z), (w - .06, d, .03), t, K, d=.5)
        if i < n: [libros(e.en(-w / 2 + u * (j + .5), .02, 0, z + .03), u - .08, d * .66, llena, (balda * .5, balda * .82)) for j in range(m)]
    for j in range(1, m): e.box('madera', (-w / 2 + u * j, 0, .08), (.03, d, h - .1), t, B)
    if obs: e.obs(w, d + .06)
def cuadro(P, a, b, w, h, n, marco=NEG, f=.03, prof=.035): caja(P, a - f, b - f, w + 2 * f, h + 2 * f, prof, 'pintura', marco); pant(n, P, a, b, w, h, prof + .004)
def pedestal(e, h=1, w=.5, t=BLA): e.box('pintura', (0, 0, 0), (w, w, h), t, K); e.obs(w, w)
def trofeo(e, k=1, base=NEG): e.lathe('pintura', (0, 0, 0), [(0, 0), (.09 * k, 0), (.09 * k, .07 * k), (0, .07 * k)], 20, base); e.lathe('oro', (0, 0, .07 * k), [(.06 * k, 0), (.02 * k, .03 * k), (.018 * k, .1 * k), (.05 * k, .14 * k), (.1 * k, .22 * k), (.115 * k, .34 * k), (.105 * k, .34 * k), (.09 * k, .23 * k), (0, .16 * k)], 24, lin('#ffcf5a')); [e.tube('oro', [(s * .1 * k, 0, .37 * k), (s * .17 * k, 0, .35 * k), (s * .165 * k, 0, .27 * k), (s * .085 * k, 0, .23 * k)], .01 * k, 6, lin('#ffcf5a')) for s in (-1, 1)]
def rack(e, h=2.1):
    e.box('pintura', (0, 0, 0), (.62, .8, h), NEG, K); e.obs(.62, .8)
    for i in range(int(h / .11) - 2): z = .12 + i * .11; e.box('metal', (0, -.402, z), (.54, .01, .085), lin('#3a4046')); [e.box('emisor', (-.22 + j * .04, -.409, z + .035), (.014, .004, .014), lin(rnd.choice(['#3ddc84', '#3ddc84', '#49e2c4', '#ffc93c']))) for j in range(3)]
def totem(e, n, w=.62, h=1.05): e.box('pintura', (0, .05, 0), (w + .1, .09, 1.9), NEG, K); e.box('metal', (0, .05, 0), (w + .3, .42, .03), GRIS); pant(n, e.plano((-w / 2, 0, .72), (1, 0, 0), (0, 0, 1)), 0, 0, w, h, .004); e.obs(w + .2, .4)
def atril(e, n, w=.5, h=.36): e.tube('metal', [(0, .06, 0), (0, .06, .95)], .028, 8, NEG); e.box('metal', (0, .06, 0), (.36, .36, .02), NEG); P = e.plano((-w / 2, -.12, .96), (1, 0, 0), (0, .72, .69)); A.face('madera', [P.p(-.03, -.03), P.p(w + .03, -.03), P.p(w + .03, h + .03), P.p(-.03, h + .03)], tint=NOGAL); A.face('madera', [P.p(-.03, -.03), P.p(-.03, h + .03), P.p(w + .03, h + .03), P.p(w + .03, -.03)], tint=NOGAL); pant(n, P, 0, 0, w, h, .012); e.obs(.4, .4)
def panel_pie(e, n, w=1.5, h=.94, col=NEG): e.box('pintura', (0, .05, .55), (w + .1, .06, h + .75), col, K); [e.box('metal', (s * (w / 2 - .1), .05, 0), (.06, .5, .55), GRIS) for s in (-1, 1)]; pant(n, e.plano((-w / 2, .02, 1.12), (1, 0, 0), (0, 0, 1)), 0, 0, w, h, .004); e.obs(w + .1, .5)

# ---------- las nueve salas ----------
def uc3m():
    R = sala(14, 11, 4.6, ('madera', lin('#e2c398')), ('estuco', lin('#f4efe2')), huecos=dict(O=([(1.2, 2), (4.5, 2), (7.8, 2)], .95, 2.8, 1)), zoc='#6b4a30'); H = 4.6
    for l, L in (('N', 14), ('E', 11)): caja(R[l], 0, .12, L, 1.0, .03, 'madera', MAD); caja(R[l], 0, 1.12, L, .06, .055, 'madera', NOGAL)
    cuadro(R['N'], 3.6, 1.15, 6.8, 2.2, 'pizarra', NOGAL, .09, .06); caja(R['N'], 3.6, 1.03, 6.8, .05, .16, 'madera', NOGAL); cosa('titulo', 0, 4.4, 2.2, 2.3)
    e = En(-4.4, 3.5, 180); mesa(e, 2, .85, .78, NOGAL); portatil(e.en(.3, .05, 0, .78)); papeles(e.en(-.45, 0, 12, .78)); silla(e.en(0, -.75), NOGAL, NOGAL); g = e.en(-.8, .15, 0, .78); g.lathe('metal', (0, 0, 0), [(0, 0), (.1, 0), (.02, .03), (.015, .1)], 14, ORO); g.lathe('pintura', (0, 0, .1), [(.16 * math.sin(math.pi * i / 10), .16 - .16 * math.cos(math.pi * i / 10)) for i in range(11)], 22, lin('#3f7fa8'), colf=lambda i, k: lin('#6f9a58') if (i * 7 + k * 5) % 11 < 4 else lin('#3f7fa8'))
    for j, y in enumerate((1.1, -.8, -2.7)):
        for i, x in enumerate((-4.2, 0, 3.4)):
            if i == 1: continue
            e = En(x, y); e.box('madera', (0, 0, .7), (3.4, .5, .04), ROBLE, K, d=1); e.box('madera', (0, .22, .12), (3.4, .03, .58), MAD, K); e.box('madera', (0, -.62, .42), (3.4, .36, .04), ROBLE, K); e.box('madera', (0, -.82, .46), (3.4, .03, .42), MAD, K); [e.box('madera', (s * 1.6, -.25, 0), (.05, .9, .7), MAD, K) for s in (-1, 1)]; e.obs(3.4, 1.25, 0, -.28)
            for a in (-1.1, 0, 1.1):
                if rnd.random() < .5: rnd.choice([lambda q: portatil(q), lambda q: papeles(q)])(e.en(a, 0, 0, .74))
    quien(-4.9, .5, 90, 'mesa', 'm'); quien(-3.7, .5, 90, 'mesa', 'h'); quien(3.0, -1.42, 90, 'mesa', 'h'); quien(4.3, -3.32, 90, 'mesa', 'm'); quien(1.9, 3.7, 215, 'habla', 'h')
    P = R['E']; cuadro(P, 6.35, 1.35, 2.3, 1.55, 'temario', NOGAL, .05); cosa('asignaturas', 6.2, -2, 2.1, 2)
    for i in range(4): cuadro(P, 1.0 + (i % 2) * .95, 1.4 + (i // 2) * .85, .72, .54, 'diploma', NOGAL, .03)
    cosa('becas', 6.2, 3.6, 2, 1.7); cuadro(P, 3.75, 1.35, 1.6, 1.55, 'club', NEG); cosa('club', 6.2, .9, 2.1, 1.7)
    for x in (-4.2, 0, 4.2):
        for y in (-3, .4, 3.4): colgante(x, y, 3.0, H, lin('#e9e4d6'), .27)
    planta(En(6.3, 4.8), 1.2); planta(En(-6.3, 4.9), 1.0, maceta=lin('#b5532d')); quien(5, 2.2, 0, 'quieta', 'm')
def singapur():
    Rr = 6.6; H = 4.2; N = 28; INFO.update(W=13.2, D=13.2, H=H, radio=6.35, puerta=[0, 5.35]); ring = [(math.cos(TAU * (i + .5) / N - math.pi / 2) * Rr, math.sin(TAU * (i + .5) / N - math.pi / 2) * Rr) for i in range(N)]
    K.poly('madera', [ring], 0, lin('#d8c3a0'), d=1.5); K.poly('estuco', [ring], H, (1, 1, 1), flip=True, d=.55); segs = []
    for i in range(N):
        a, b = ring[i], ring[(i + 1) % N]; u = (a[0] - b[0], a[1] - b[1], 0); P = Plane((b[0], b[1], 0), u, (0, 0, 1)); L = math.dist(a, b); an = math.degrees(math.atan2((a[1] + b[1]) / 2, (a[0] + b[0]) / 2)); segs.append((an, P, L)); puerta = i == N - 1; vent = 45 < an < 135 or puerta
        if vent:
            z0, z1 = (0, 2.6) if puerta else (.5, 3.6)
            if z0: K.quad('hormigon', P, 0, 0, L, z0, 0, None, lin('#d9c7a8')); caja(P, 0, z0 - .06, L, .06, .14, 'madera', ROBLE)
            K.quad('hormigon', P, 0, z1, L, H, 0, None, lin('#d9c7a8')); f = (((an - 45) / 90) if not puerta else .5); pant('ventana', P, 0, z0, L, z1 - z0, -.1, [(1 - f - .035, z0 / 5), (1 - f + .035, z0 / 5), (1 - f + .035, z1 / 5), (1 - f - .035, z1 / 5)]); [caja(P, x, z0, .05, z1 - z0, .05, 'pintura', NEG, -.08) for x in (0, L - .05)]; caja(P, 0, z1 - .06, L, .06, .05, 'pintura', NEG, -.08)
        else:
            K.quad('hormigon', P, 0, 0, L, H, 0, None, lin('#d9c7a8')); [caja(P, L * k / 6 + .04, .1, .06, H - .1, .03, 'madera', lin('#c8a878')) for k in range(6)] if int(an / 26) % 3 == 0 else None
    pared = lambda a: En(math.cos(math.radians(a)) * (Rr - .32), math.sin(math.radians(a)) * (Rr - .32), a - 90)
    e = pared(172); e.box('pintura', (0, .1, .75), (3.3, .06, 1.75), BLA, K); pant('cursos', e.plano((-1.55, .066, .85), (1, 0, 0), (0, 0, 1)), 0, 0, 3.1, 1.55); cosa('cursos', -5.4, .75, 2.2, 2)
    e = pared(8); e.box('pintura', (0, .1, .85), (3.3, .06, 1.75), NEG, K); pant('mapa', e.plano((-1.6, .066, .9), (1, 0, 0), (0, 0, 1)), 0, 0, 3.2, 1.65); cosa('intercambio', 5.4, .75, 2.2, 2)
    for x, y in ((-2.7, 2.6), (-1.3, -1.6)):
        e = En(x, y); e.lathe('madera', (0, 0, .7), [(0, 0), (.72, 0), (.75, .02), (.74, .04), (0, .04)], 28, ROBLE, K); e.tube('metal', [(0, 0, 0), (0, 0, .7)], .05, 10, NEG); e.lathe('metal', (0, 0, 0), [(0, 0), (.36, 0), (.36, .02), (0, .03)], 20, NEG); e.obs(1.3, 1.3)
        for k in range(4): silla(En(x + math.cos(k * 1.571 + .5) * .98, y + math.sin(k * 1.571 + .5) * .98, math.degrees(k * 1.571 + .5) + 90), rnd.choice([lin('#d1495b'), BLA, lin('#2f7f86')]))
        portatil(e.en(.25, .1, 30, .74)); papeles(e.en(-.25, -.2, 50, .74)); a = .5; quien(x + math.cos(a) * .98, y + math.sin(a) * .98, 208.6, 'mesa', 'm'); quien(x + math.cos(a + math.pi) * .98, y + math.sin(a + math.pi) * .98, 28.6, 'mesa', 'h')
    # mesa de mahjong
    e = En(2.7, 2.7, 12); e.box('madera', (0, 0, .68), (1.1, 1.1, .06), NOGAL, K); e.box('ropa', (0, 0, .741), (.98, .98, .004), lin('#1f6b4a'), K, bottom=False, d=2); [e.box('madera', (s * .52, 0, .74), (.06, 1.1, .035), NOGAL) for s in (-1, 1)]; [e.box('madera', (0, s * .52, .74), (1.1, .06, .035), NOGAL) for s in (-1, 1)]
    for a in (-1, 1):
        for b in (-1, 1): e.box('madera', (a * .45, b * .45, 0), (.07, .07, .68), NOGAL)
    for k in range(4):
        q = En(*e.p(0, 0)[:2], 12 + 90 * k, .745); silla(En(*q.p(0, -.95)[:2], 12 + 90 * k), lin('#8a1f24'), NOGAL)
        for i in range(13): q.box('pintura', (-.27 + i * .045, -.36, 0), (.036, .028, .05), lin('#f4efdd')); q.box('pintura', (-.27 + i * .045, -.375, 0), (.036, .004, .05), lin('#2e8b57'))
        for i in range(14): q.box('pintura', (-.3 + i * .046, -.24, 0), (.04, .052, .03), lin('#2e8b57')); q.box('pintura', (-.3 + i * .046, -.24, .03), (.04, .052, .028), lin('#2e8b57') if i % 5 else lin('#f4efdd'))
    e.obs(1.1, 1.1); cosa('mahjong', 2.7, 2.7, 1.25, 1.9); INFO['huevo'] = 'mahjong'
    for a, h in ((205, 1.6), (150, 1.3), (128, 1.8), (52, 1.7), (30, 1.4), (-24, 1.8), (-50, 1.3), (232, 1.2)): x, y = math.cos(math.radians(a)) * 5.65, math.sin(math.radians(a)) * 5.65; planta(En(x, y, a), h, rnd.choice(['#2f7a45', '#4c8a3a', '#28694f']), rnd.choice([BLA, lin('#b5532d'), NEG]), 20)
    for i in range(3): r = 1.5 + i * 1.7; n = 6 + i * 6; [pant('luz', Plane((math.cos(TAU * k / n) * r - .28, math.sin(TAU * k / n) * r + .28, H - .03), (1, 0, 0), (0, -1, 0)), 0, 0, .56, .56) for k in range(n)]
    alfombra(-1.9, .5, .01, .01, '#ffffff'); quien(.9, -3.2, 60, 'habla', 'm'); quien(1.6, -2.1, 240, 'quieta', 'h')
def biblioteca():
    H = 5.4; R = sala(15, 12, H, ('madera', lin('#b98a5a')), ('estuco', lin('#efe6d2')), techo=lin('#f3ead8'), huecos=dict(O=([(1.3, 1.7), (5.15, 1.7), (9, 1.7)], 1.1, 3.4, 1)), zoc='#4a3020')
    estanteria(En(-3.1, 5.75, 0), 6.6, 2.75); estanteria(En(4.1, 5.75, 0), 5.8, 2.75); estanteria(En(7.25, 1.2, -90), 7.4, 2.75); e = En(0, 5.35)
    # galería
    e.box('madera', (0, 0, 2.78), (15, 1.35, .1), NOGAL, K); estanteria(En(0, 5.75, 0, 2.88), 14.6, 2.2, NOGAL, .38, .95, False); [A.tube('oro', [(-7.5, 4.75, 2.88 + z), (7.5, 4.75, 2.88 + z)], .018 if z < .9 else .03, 6, lin('#d9b25a')) for z in (.1, .5, .95)]; [A.tube('oro', [(-7.4 + i * .74, 4.75, 2.88), (-7.4 + i * .74, 4.75, 3.83)], .014, 5, lin('#d9b25a')) for i in range(21)]
    for x in (-6.6, .35, 7.0): K.box('madera', (x, 4.85, 0), (.16, .16, 2.78), 0, NOGAL); OBS.append([x, -4.85, .2, .2, 0])
    q = En(-5.2, 5.2); [q.tube('madera', [(s * .22, -.55, 0), (s * .2, .2, 2.7)], .025, 6, ROBLE) for s in (-1, 1)]; [q.box('madera', (0, -.55 + .75 * k / 9, 2.7 * k / 9), (.42, .06, .025), ROBLE) for k in range(1, 9)]
    # mesas de lectura con lámparas verdes
    alfombra(-2.3, -.2, 5.4, 5.6, '#6e2a2a', '#c9a24b')
    for y in (1.1, -1.7):
        e = En(-2.3, y); mesa(e, 3.4, 1.15, .76, NOGAL, NOGAL)
        for a in (-1, 0, 1): l = e.en(a * 1.05, 0, 0, .76); l.lathe('oro', (0, 0, 0), [(0, 0), (.08, 0), (.07, .02), (.012, .03), (.012, .3)], 14, lin('#d9b25a')); l.lathe('vidrio_luz', (0, 0, .27), [(.17, 0), (.15, .06), (.06, .11), (0, .12)], 16, lin('#2e8b57'), sy=.6)
        for a in (-1.1, 0, 1.1): [silla(e.en(a, s * .85, 0 if s < 0 else 180), NOGAL, NOGAL) for s in (-1, 1)]
        for a in (-1.3, -.5, .6, 1.3): papeles(e.en(a, rnd.uniform(-.3, .3), rnd.uniform(-20, 20), .76), 2)
    quien(-3.4, .25, 90, 'mesa', 'm'); quien(-1.2, 1.95, -90, 'mesa', 'h'); quien(-2.3, -2.55, 90, 'mesa', 'h'); quien(-3.4, -.85, -90, 'mesa', 'm')
    # los nueve artículos, expuestos
    e = En(3.6, .9, 0); e.box('madera', (0, 0, 0), (3.5, .95, .8), NOGAL, K); e.box('madera', (0, .16, .8), (3.5, .6, .28), NOGAL, K); e.obs(3.5, .95)
    for i in range(9): j = i % 5 if i < 5 else i - 5; n = 5 if i < 5 else 4; x = (j - (n - 1) / 2) * .66; f = i < 5; b = e.en(x, -.33 if f else -.02, 0, .81 if f else 1.09); P = b.plano((-.17, 0, .02), (1, 0, 0), (0, .38, .925)); c = [P.p(-.006, -.006, -.02), P.p(-.006, .456, -.02), P.p(.346, .456, -.02), P.p(.346, -.006, -.02)]; A.face('pintura', c, [(0, 0)] * 4, tint=BLA); [A.face('pintura', q, [(0, 0)] * 4, tint=BLA) for q in ([P.p(-.006, -.006, -.02), P.p(.346, -.006, -.02), P.p(.346, -.006, 0), P.p(-.006, -.006, 0)], [P.p(.346, -.006, -.02), P.p(.346, .456, -.02), P.p(.346, .456, 0), P.p(.346, -.006, 0)], [P.p(-.006, .456, -.02), P.p(-.006, -.006, -.02), P.p(-.006, -.006, 0), P.p(-.006, .456, 0)], [P.p(.346, .456, -.02), P.p(-.006, .456, -.02), P.p(-.006, .456, 0), P.p(.346, .456, 0)])]; pant(f'libro{i + 1}', P, 0, 0, .34, .45, .001)
    cosa('articulos', 3.6, .4, 1.8, 2.2); atril(En(1.2, -3.7, 160), 'ba', .56, .4); cosa('revista', 1.2, -3.7, 1.55, 1.7)
    e = En(5.2, -3.6, -90); mesa(e, 1.5, .8, .76, NOGAL, NOGAL); silla(e.en(0, -.75), NOGAL, NOGAL); monitor(e.en(0, .15, 0, .76), .66, 'palabra'); teclado(e.en(0, -.18, 0, .76)); cosa('palabra', 5.0, -3.6, 1.6, 1.8)
    sofa(En(-6.4, -4.4, 90), 1.9, '#5a3a2a'); planta(En(-6.6, 3.9), 1.5); planta(En(6.7, -5.2), 1.3)
    for x in (-5, 0, 5): [colgante(x, y, 3.5, H, lin('#2a4a3a'), .3) for y in (-3.4, .2, 3.4)]
    quien(1.9, 3.6, 95, 'quieta2', 'm')
def ttd():
    H = 4.1; R = sala(16, 12, H, ('ropa', lin('#5b6670')), ('estuco', lin('#e9edee')), techo=lin('#dfe5e6'), huecos=dict(O=([(.7, 3.3), (4.35, 3.3), (8, 3.3)], .35, 3.1, 2)), zoc='#22252a'); P = R['N']; caja(P, 0, 0, 16, H, .03, 'pintura', lin('#0e4a55'))
    cuadro(P, 5.2, 1.0, 5.6, 2.35, 'ttd_que', NEG, .05, .1); cosa('que', 0, 5.0, 2.2, 2.2); rotulo('THE TRADE DESK', P, 2.55, 2.45, .3, 'pintura', (1, 1, 1), 'rotulo', .05, .06); rotulo('MADRID', P, 2.55, 1.95, .16, 'pintura', lin('#49e2c4'), 'rotulo', .05, .06)
    P = R['E']; cuadro(P, 2.4, .95, 4.4, 2.1, 'ttd_panel', NEG, .05, .1); cosa('panel', 7.0, 1.4, 2.1, 2.1); [caja(P, 8.4 + i * .5, 0, .08, H, .06, 'madera', MAD) for i in range(7)]
    totem(En(3.2, 4.4, 0), 'ttd_subasta', .9, 1.1); cosa('subasta', 3.2, 4.2, 2.2, 1.8)
    for x in (-4.6, -1.2): [puesto(En(x + a, y, r), 1.6, 'pc', True) for a in (-.82, .82) for y, r in ((.78, 0), (1.56, 180))]
    for x in (-4.6, -1.2): [puesto(En(x + a, y, r), 1.6, 'pc', True) for a in (-.82, .82) for y, r in ((-2.9, 0), (-2.12, 180))]
    puesto(En(4.2, -1.5, 180), 1.7, 'ttd_mio', True, lin('#22386b'), ROBLE); cosa('trabajo', 4.2, -1.3, 1.6, 1.9); En(4.75, -1.45, 0, .74).lathe('pintura', (0, 0, 0), [(0, 0), (.05, 0), (.06, .1), (0, .1)], 12, lin('#4f8f5a'))
    quien(-5.42, .06, 90, 'mesa', 'm'); quien(-2.02, 2.28, -90, 'mesa', 'h'); quien(-.38, -3.62, 90, 'mesa', 'h'); quien(-3.78, -1.4, -90, 'mesa', 'm'); quien(5.6, 2.6, 0, 'habla', 'h'); quien(6.5, 2.9, 200, 'quieta', 'm')
    sofa(En(5.6, -4.9, 180), 2.3, '#0f766e'); alfombra(5.6, -4.0, 3, 2.2, '#c7ced2'); e = En(5.6, -3.75); e.lathe('madera', (0, 0, .36), [(0, 0), (.4, 0), (.4, .03), (0, .03)], 24, ROBLE, K); e.tube('metal', [(0, 0, 0), (0, 0, .36)], .03, 8, NEG); e.obs(.7, .7); planta(En(7.3, -5.3), 1.7); planta(En(-7.4, 5.3), 1.5); planta(En(1.9, -5.4), 1.2); planta(En(7.4, 5.4), 1.4)
    for y in (-4.4, -1.5, 1.4, 4.2): [luz(x, y, 3.4, .16, H, marco=False) for x in (-5.4, -1.2, 3, 6.6)]
def ey():
    H = 3.8; R = sala(14, 11, H, ('ropa', lin('#4a4d52')), ('estuco', lin('#eceae6')), huecos=dict(N=([(.4, 4.2), (4.9, 4.2), (9.4, 4.2)], .1, 3.4, 2), O=([(.5, 4.7), (5.8, 4.7)], .1, 3.4, 2)), zoc='#22252a'); P = R['E']
    caja(P, 0, 0, 11, H, .02, 'pintura', lin('#2e2e38')); q = [P.p(0, H - .5, .03), P.p(0, H - .95, .03), P.p(5.2, H - .02, .03), P.p(3.4, H - .02, .03)]; K.face('pintura', q, tint=lin('#ffe600')); rotulo('EY', P, 9.7, 2.5, .62, 'pintura', lin('#ffe600'), 'rotulo', .06, .04)
    cuadro(P, 4.3, .95, 4.2, 2.15, 'ey_que', NEG, .05, .09); cosa('que', 6.2, -.9, 2.1, 2.1); alfombra(-1.2, 1.7, 6.4, 3.8, '#6a6d73')
    e = En(-1.2, 1.7); e.box('madera', (0, 0, .7), (4.4, 1.4, .05), lin('#a58763'), K, d=1); [e.box('pintura', (s * 1.4, 0, 0), (.1, .9, .7), NEG, K) for s in (-1, 1)]; e.obs(4.4, 1.4)
    for i in range(4): x = -1.6 + i * 1.07; silla_of(e.en(x, -1.05, rnd.uniform(-10, 10)), lin('#3a3d44')); silla_of(e.en(x, 1.05, 180 + rnd.uniform(-10, 10)), lin('#3a3d44')); rnd.random() < .6 and portatil(e.en(x, -.42, 0, .75)); rnd.random() < .5 and papeles(e.en(x, .4, 180, .75)); taza(e.en(x + .3, -.3, 0, .75))
    quien(-2.8, .65, 90, 'mesa', 'm'); quien(.35, 2.75, -90, 'mesa', 'h'); quien(-1.73, 2.75, -90, 'mesa', 'm'); quien(-.66, .65, 90, 'mesa', 'h')
    puesto(En(4.7, 3.7, 0), 1.7, 'ey_mio', True, NEG, ROBLE); cosa('trabajo', 4.7, 3.5, 1.6, 1.8); totem(En(-4.9, -3.6, 130), 'ey_grafo', .95, 1.1); cosa('grafo', -4.8, -3.5, 2.2, 1.9)
    e = En(3.4, -4.3, 180); sofa(e, 2.2, '#5b5e66'); planta(En(5.9, -4.6), 1.6); planta(En(6.3, 4.9), 1.3); planta(En(-6.3, 4.8), 1.5); planta(En(1.7, -4.9), 1.1); quien(2.9, -1.6, 20, 'habla', 'm'); quien(3.9, -1.3, 200, 'quieta', 'h')
    for y in (-3.7, -.3, 3.1): [luz(x, y, 1.2, .6, H) for x in (-5, -1.7, 1.7, 5)]
def prosper():
    H = 3.7; R = sala(12.5, 10, H, ('madera', lin('#e8d6b8')), ('estuco', lin('#f4f3fa')), huecos=dict(O=([(1, 3.6), (5.4, 3.6)], .5, 2.8, 2)), zoc='#ffffff'); P = R['N']; caja(P, 0, 0, 12.5, H, .02, 'pintura', lin('#3a3fb8')); [caja(P, .2 + i * .16, .12, .07, H - .12, .05, 'madera', ROBLE) for i in range(18)]
    rotulo('Prosper AI', P, 9.9, 2.75, .36, 'pintura', (1, 1, 1), 'rotulo', .05, .06); cuadro(P, 3.6, 1.0, 4.4, 2.1, 'prosper_que', NEG, .05, .09); cosa('que', -.6, 4.1, 2.1, 2.1)
    e = En(3.7, 2.7, 0); e.box('madera', (0, 0, 0), (3.2, .7, 1.02), ROBLE, K); e.box('pintura', (0, -.02, 1.02), (3.36, .8, .05), BLA, K); e.obs(3.36, .8); monitor(e.en(.95, .1, 180, 1.07), .5, 'pc'); f = e.en(-.55, -.1, -8, 1.07); f.box('pintura', (0, 0, 0), (.24, .22, .06), NEG); f.tube('pintura', [(-.09, -.09, .09), (-.09, 0, .115), (-.09, .09, .09)], .024, 8, NEG); [f.lathe('pintura', (-.09, s * .09, .06), [(0, 0), (.035, 0), (.035, .035), (0, .04)], 12, NEG) for s in (-1, 1)]; [f.box('pintura', (.02 + (i % 3) * .034, .06 - (i // 3) * .034, .06), (.024, .024, .008), BLA) for i in range(12)]; pant('telefono', f.plano((-.02, .085, .062), (1, 0, 0), (0, 1, 0)), 0, 0, .12, .02); cosa('llamada', 3.1, 2.3, 1.7, 1.9); quien(3.9, 3.6, -90, 'habla', 'm')
    cuadro(R['E'], 5.4, .7, 1.7, 2.35, 'prosper_2027', BLA, .03); cosa('fellowship', 5.8, -1.3, 2.2, 1.9)
    alfombra(-3.2, -1.6, 4, 3.2, '#d6d3ee', '#8d88d8'); sofa(En(-3.2, -3.0, 180), 2.3, '#5a56b8'); sofa(En(-5.2, -1.4, 90), 1.3, '#8d88d8'); e = En(-3.1, -1.4); e.lathe('madera', (0, 0, .36), [(0, 0), (.45, 0), (.45, .035), (0, .035)], 26, ROBLE, K); [e.tube('madera', [(math.cos(a) * .25, math.sin(a) * .25, .36), (math.cos(a) * .36, math.sin(a) * .36, 0)], .018, 6, ROBLE) for a in (.5, 2.6, 4.7)]; e.obs(.8, .8); papeles(e.en(.1, 0, 20, .395)); quien(-3.6, -2.9, 90, 'sienta', 'h', -.02)
    puesto(En(-3.6, 2.4, 0), 1.6, 'pc', True, lin('#4a47a3')); puesto(En(-1.9, 2.4, 0), 1.6, 'pc', True, lin('#4a47a3')); quien(-3.6, 1.68, 90, 'mesa', 'm'); quien(-1.9, 1.68, 90, 'mesa', 'h')
    planta(En(5.6, 4.4), 1.5); planta(En(5.6, -4.4), 1.7); planta(En(-5.6, 4.3), 1.3); planta(En(1.9, -4.5), 1.1); [colgante(3.7 + a, 2.7, 2.35, H, lin('#ffc93c'), .17) for a in (-1.1, 0, 1.1)]
    for y in (-3, 0, 3): [luz(x, y, 1.5, .3, H) for x in (-4, 0, 4)]
def arena():
    H = 6.2; R = sala(18, 15, H, ('hormigon', lin('#5a5d66')), ('pintura', lin('#23253a')), techo=lin('#1b1c28'), zoc='#111218'); P = R['N']; K.box('madera', (0, 6.3, 0), (13, 2.4, .5), 0, lin('#3a2f3a')); OBS.append([0, -6.3, 13.1, 2.5, 0]); [pant('neon1', Plane((-6.5, 5.09, .42), (1, 0, 0), (0, 0, 1)), 0, 0, 13, .05)]
    cuadro(P, 4.3, 1.6, 9.4, 3.9, 'arena_escenario', NEG, .08, .3); [pant('neon2' if i % 2 else 'neon1', R[l], a, 0, .06, H, .02) for l, a, i in (('O', 3, 0), ('O', 7.5, 1), ('O', 12, 0), ('E', 3, 1), ('E', 7.5, 0), ('E', 12, 1))]
    for s, n in ((-1, 'vortex'), (1, 'preply')):
        x = s * 5.3; pedestal(En(x, 3.6), 1.0, .6, lin('#e9e7f4')); trofeo(En(x, 3.6, 0, 1.0), 1.5); e = En(x + s * 1.75, 4.0, -s * 24); panel_pie(e, 'v_' + n, 1.9, 1.07); cosa(n, x + s * .7, 3.5, 2.1, 2.2)
    for i, (x, y) in enumerate(((-4.6, .4), (-1.5, .4), (1.6, .4), (-4.6, -2.8), (-1.5, -2.8))):
        e = En(x, y, 0); mesa(e, 2.2, 1.0, .74, BLA, NEG)
        for a in (-.6, .5): portatil(e.en(a, -.15, rnd.uniform(-10, 10), .74)); silla(e.en(a, -.8), lin(['#7b3ff2', '#ff5fa8', '#22c3b0', '#ffc93c'][(i + (a > 0)) % 4])); silla(e.en(a, .8, 180), lin(['#22c3b0', '#ffc93c', '#7b3ff2', '#ff5fa8'][(i + (a > 0)) % 4]))
        q = e.en(rnd.uniform(-.1, .2), .25, rnd.uniform(0, 40), .74); q.box('pintura', (0, 0, 0), (.36, .36, .045), lin('#d9b98a')); [e.lathe('metal', (rnd.uniform(-.9, .9), rnd.uniform(.05, .4), .74), [(0, 0), (.03, 0), (.033, .1), (.028, .115), (0, .115)], 12, lin(c)) for c in ('#c0262d', '#2a6bd8')]
        if i in (0, 2, 4): quien(x - .6, y - .8, 90, 'mesa', 'm' if i % 4 else 'h')
        if i in (0, 1, 3): quien(x + .5, y + .8, -90, 'mesa', 'h' if i else 'm')
    P = R['E']; cuadro(P, 8.6, 1.05, 3.6, 2.3, 'fotos', BLA, .04); cosa('equipo', 8.2, -2.9, 2.2, 2.1); puff(En(5.6, -4.8), '#7b3ff2'); puff(En(6.7, -5.7), '#ff5fa8'); puff(En(4.6, -5.9), '#22c3b0'); puff(En(-7.6, -5.6), '#ffc93c')
    quien(3.4, -1.4, 100, 'habla', 'm'); quien(3.2, -.4, -80, 'quieta2', 'h'); quien(-7, -1.6, 20, 'quieta', 'm'); P = R['O']; rotulo('HACKATHON', P, 7.5, 3.7, .62, 'emisor', (1, 1, 1), 'rotulo', .05, .06); rotulo('48 H', P, 7.5, 2.7, .5, 'emisor', lin('#ffc93c'), 'rotulo', .05, .06)
    for x in (-6, -2, 2, 6): A.tube('metal', [(x, 7.3, H - .4), (x, -7.3, H - .4)], .05, 6, NEG); [luz(x, y, .5, 1.6, H - .45, marco=False) for y in (-5, -1.5, 2, 5)]
def lab():
    H = 4.7; R = sala(17, 14, H, ('hormigon', lin('#a7a49c')), dict(N=('ladrillo', (1, 1, 1)), S=('ladrillo', (1, 1, 1)), E=('estuco', lin('#eeebe3')), O=('estuco', lin('#eeebe3'))), techo=lin('#d9d6cf'), huecos=dict(N=([(.8, 3.2), (4.9, 3.2), (8.9, 3.2), (13, 3.2)], 2.5, 1.8, 3)), zoc='#3a3d42'); [A.tube('metal', [(-8.5, y, H - .35), (8.5, y, H - .35)], .09, 10, lin('#c0392b' if i else '#8d9298')) for i, y in enumerate((-3.4, 3.6))]
    Q = [('nexthop', -6.4, 6.0, 0), ('bidatia', -2.2, 6.0, 0), ('columnas', 2.2, 6.0, 0), ('web', 6.4, 6.0, 0), ('caras', -7.6, 1.6, 90), ('signos', -7.6, -2.8, 90), ('aventura', 7.6, -2.8, -90)]
    for n, x, y, r in Q: e = En(x, y, r); panel_pie(e, 'pro_' + n, 2.5, 1.5625, lin('#2a2d33')); c = e.en(0, -.9); cosa(n, c.x, c.y, 2.4, 1.7)
    # simulador de carreras
    e = En(4.2, .6, 25); alfombra(e.x, e.y, 3.6, 3.4, '#2a2d33', '#c0262d', 25); e.box('metal', (0, .1, .02), (.7, 1.9, .08), NEG, K); e.lathe('ropa', (0, -.55, .12), [(0, 0), (.26, 0), (.28, .1), (.24, .18), (0, .16)], 16, lin('#c0262d'), sup=4); e.lathe('ropa', (0, -.88, .2), [(0, 0), (.25, .05), (.27, .5), (.2, .8), (.14, .98), (0, 1.02)], 16, lin('#c0262d'), sup=4, sy=.42); e.tube('metal', [(0, .55, .08), (0, .3, .78)], .035, 8, GRIS); w = [(math.cos(TAU * i / 20) * .15, .27 + math.sin(TAU * i / 20) * .05, .8 + math.sin(TAU * i / 20) * .14) for i in range(21)]; e.tube('pintura', w, .016, 8, NEG); e.box('pintura', (0, .29, .77), (.22, .03, .05), lin('#c0262d'))
    e.box('metal', (0, .95, 0), (.1, .1, .9), NEG); [monitor(e.en(a, .95 - abs(a) * .28, -a * 38, .85), .98, 'carrera' + str(i), .56, False) for i, a in enumerate((-1.02, 0, 1.02))]; e.obs(.9, 1.7, 0, -.1); e.obs(2.9, .35, 0, .95); cosa('carrera', e.x, e.y, 1.9, 2.2)
    # banco de trabajo con brazo robótico
    e = En(-2.2, -.6, 0); mesa(e, 3.2, 1.1, .92, MAD, lin('#3a3d42')); r = e.en(.9, .1, 0, .92); r.lathe('pintura', (0, 0, 0), [(0, 0), (.13, 0), (.13, .08), (.08, .14), (0, .14)], 18, lin('#f28c28')); r.tube('pintura', [(0, 0, .12), (.12, 0, .55)], .045, 10, lin('#f28c28')); r.lathe('metal', (.12, 0, .5), [(0, 0), (.06, 0), (.06, .1), (0, .1)], 14, NEG); r.tube('pintura', [(.12, 0, .55), (-.38, -.05, .62)], .035, 10, lin('#f28c28')); r.tube('metal', [(-.38, -.05, .62), (-.44, -.05, .42)], .02, 8, GRIS); portatil(e.en(-.5, -.1, 8, .92)); papeles(e.en(-1.1, 0, 30, .92)); [e.box('pintura', (.1 + i * .16, .3, .92), (.13, .13, .13), lin(c)) for i, c in enumerate(('#7b3ff2', '#22c3b0', '#ffc93c'))]
    quien(-2.6, -1.6, 90, 'quieta', 'm'); quien(-1.5, .5, -90, 'habla', 'h'); quien(5.2, 4.2, 100, 'quieta2', 'h'); rack(En(8.0, 3.0, -90)); rack(En(8.0, 2.3, -90)); sofa(En(3.6, -6.2, 180), 2.1, '#2f7f86'); planta(En(7.7, 6.3), 1.5); planta(En(-7.8, 6.3), 1.3); planta(En(5.6, -6.2), 1.4); planta(En(-3.6, -6.3), 1.6)
    for x in (-5.6, 0, 5.6): [luz(x, y, .22, 3.2, H - .5, marco=False) for y in (-3.9, .2, 4.1)]
def post():
    H = 4.3; R = sala(11.5, 9.5, H, ('plaza', lin('#e9ddc6')), ('estuco', lin('#f0e6d0')), huecos=dict(E=([(1.4, 1.9), (6.2, 1.9)], 1.0, 2.6, 1)), zoc='#6b4a30'); P = R['N']; caja(P, 0, .12, 11.5, 1.1, .03, 'madera', MAD); rotulo('CORREOS', P, 5.75, 3.7, .42, 'pintura', lin('#8a1f24'), 'rotulo', .05, .05)
    # casilleros
    e = En(0, 4.55); e.box('madera', (0, .02, 1.2), (7.2, .3, 2.1), NOGAL, K)
    for i in range(24):
        for j in range(7): x = -3.45 + i * .3; z = 1.28 + j * .285; e.box('pintura', (x, -.135, z), (.26, .01, .24), lin('#2a1c12'), B); rnd.random() < .6 and [e.box('pintura', (x + rnd.uniform(-.03, .03), -.145, z), (.2, .012, rnd.uniform(.08, .17)), rnd.choice([BLA, lin('#e8d9b0'), lin('#f0c0c0'), lin('#c9dff0')]), B) for _ in range(1)]
    e = En(0, 2.3); e.box('madera', (0, 0, 0), (7.4, .75, 1.05), NOGAL, K); e.box('madera', (0, -.03, 1.05), (7.6, .9, .05), ROBLE, K); [e.box('madera', (-3 + i * 1.5, -.38, .12), (1.3, .02, .8), MAD, K) for i in range(5)]; e.obs(7.6, .9); [e.tube('oro', [(x, .2, 1.1), (x, .2, 2.0)], .012, 5, lin('#d9b25a')) for x in [-3.7 + k * .12 for k in range(62)] if abs(x - .1) > .55 and abs(x + 2.5) > .5]; e.tube('oro', [(-3.75, .2, 2.0), (3.75, .2, 2.0)], .025, 6, lin('#d9b25a')); quien(.1, 3.2, -90, 'habla', 'm')
    papeles(e.en(.2, -.15, 10, 1.1), 4); g = e.en(-.5, -.05, 0, 1.1); g.lathe('oro', (0, 0, 0), [(0, 0), (.07, 0), (.065, .03), (.03, .06), (0, .065)], 16, lin('#d9b25a')); cosa('carta', .1, 1.8, 1.8, 2.0)
    e = En(-4.9, -.6, 90); e.box('madera', (0, .1, 0), (1.9, .35, 2.1), NOGAL, K); e.obs(1.9, .45); [pant('cv_es' if (i + j) % 2 == 0 else 'cv_en', e.plano((-.82 + i * .56, -.12 - j * .001, .75 + j * .66), (1, 0, 0), (0, .2, .98)), 0, 0, .42, .56) for i in range(3) for j in range(2)]; [e.box('madera', (0, -.1, .7 + j * .66), (1.8, .1, .05), ROBLE) for j in range(2)]; cosa('cv', -4.4, -.6, 2.3, 1.8)
    e = En(4.2, -.7, -70); e.lathe('buzon', (0, 0, 0), [(0, 0), (.34, 0), (.34, .1), (.3, .12), (.3, 1.25), (.35, 1.28), (.35, 1.36), (.24, 1.48), (0, 1.55)], 26, lin('#f2b705'), K); e.box('pintura', (0, -.3, 1.08), (.32, .03, .05), NEG); e.obs(.7, .7); cosa('enlaces', 4.1, -.7, 1.9, 1.7)
    e = En(-1.4, -2.0, 0); mesa(e, 1.7, .8, .76, NOGAL, NOGAL); silla(e.en(0, -.75), NOGAL, NOGAL); papeles(e.en(0, -.05, 6, .76)); e.tube('oro', [(.3, .1, .76), (.36, .16, .98)], .008, 5, lin('#d9b25a')); quien(-1.4, -2.75, 90, 'mesa', 'h'); planta(En(5.1, 4.1), 1.3); planta(En(-5.1, -4.1), 1.5); planta(En(5.0, -4.1), 1.2); [colgante(x, y, 2.9, H, lin('#8a1f24'), .28) for x in (-3.4, 0, 3.4) for y in (-2.4, .8)]

# ---------- construir ----------
t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context.scene; globals()[SALA](); escena.T = T; escena.ATLAS['edif'] = SZ; dens, nc = pack(K.charts, SZ, 'edif', 2.0); print(SALA, 'modelado', round(time.time() - t0, 1), 's · cartas', nc, 'px/m', round(dens, 1))
escena.MATS.setdefault('luz', (.5, 0)); est, det = [], []
def poner(f, n, m, atlas=None): me = escena.objeto(n, f, atlas); me.materials.append(m); o = bpy.data.objects.new(n, me); C.collection.objects.link(o); return o
for (at, mat), f in K.f.items(): est.append((mat, poner(f, 'E_' + mat, escena.material(mat), 'edif')))
for k, ao in ((A, .9), (B, .45)): det += [(mat, ao, poner(f, 'D_' + mat, escena.material(mat))) for (at, mat), f in k.f.items()]
EMI = dict(luz=((1, .93, .82), 15), ventana=((.82, .91, 1), 5.5), neon1=((1, .25, .62), 9), neon2=((.2, .85, .8), 9)); FU = dict(biblioteca=(17, 5), uc3m=(13, 6), post=(14, 6), arena=(24, 0), lab=(19, 6), singapur=(11, 6), ey=(11, 3.4), ttd=(26, 3.6), prosper=(12, 5)).get(SALA, (15, 5.5))
for n, f in X.items():
    m = bpy.data.materials.new('X_' + n); m.use_nodes = True; N = m.node_tree.nodes; b = N['Principled BSDF']; c, e = EMI.get(n, ((.55, .75, .9), .7)); e = FU[0] if n == 'luz' else FU[1] if n == 'ventana' else e; b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = e; b.inputs['Base Color'].default_value = (.1, .1, .1, 1); poner(f, 'X_' + n, m)
if '--sin' not in sys.argv:
    W = bpy.data.worlds.new('w'); C.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (1, .97, .92, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .06
    im = bpy.data.images.new('luz', SZ, SZ, alpha=False, float_buffer=True)
    for o in bpy.context.selected_objects: o.select_set(False)
    for _, o in est: o.select_set(True)
    copias = []; bpy.context.view_layer.objects.active = est[0][1]; bpy.ops.object.duplicate(); copias = list(bpy.context.selected_objects); bpy.context.view_layer.objects.active = copias[0]; bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active
    for _, o in est: o.hide_render = True
    for sl in ob.material_slots:
        m = sl.material = sl.material.copy(); N = m.node_tree.nodes; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = 0; b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Roughness'].default_value = 1; t = N.new('ShaderNodeTexImage'); t.image = im; uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'Luz'; m.node_tree.links.new(uv.outputs[0], t.inputs[0]); N.active = t; t.select = True; [m.node_tree.links.remove(l) for l in list(b.inputs['Normal'].links)]
    ob.data.uv_layers['Luz'].active = True; C.render.engine = 'CYCLES'; c = C.cycles; c.samples = SPP; c.use_denoising = False; c.max_bounces = 6; c.diffuse_bounces = 5; c.sample_clamp_indirect = 5; c.use_adaptive_sampling = False; c.use_light_tree = True; C.render.bake.margin = 3; C.render.bake.margin_type = 'EXTEND'
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, uv_layer='Luz'); a = np.array(im.pixels[:], np.float32).reshape(SZ, SZ, 4)[..., :3]; im.filepath_raw = f'{S}/_{SALA}.exr'; im.file_format = 'OPEN_EXR'; im.save(); u = a[a.sum(-1) > .001]; print(SALA, 'media', u.mean(0).round(2), 'p99', np.percentile(u, 99).round(2), round(time.time() - t0), 's')
    s2 = bpy.data.scenes.new('c'); s2.use_nodes = True; N = s2.node_tree.nodes; N.clear(); i = N.new('CompositorNodeImage'); i.image = bpy.data.images.load(im.filepath_raw); d = N.new('CompositorNodeDenoise'); d.use_hdr = True; co = N.new('CompositorNodeComposite'); s2.node_tree.links.new(i.outputs[0], d.inputs[0]); s2.node_tree.links.new(d.outputs[0], co.inputs[0]); s2.render.resolution_x = s2.render.resolution_y = SZ; s2.render.image_settings.file_format = 'OPEN_EXR'; s2.render.image_settings.color_depth = '32'; s2.render.filepath = f'{S}/_{SALA}_d.exr'; s2.view_settings.view_transform = 'Raw'; cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s2.collection.objects.link(cam); s2.camera = cam; bpy.ops.render.render(write_still=True, scene='c')
    from PIL import Image
    r = bpy.data.images.load(s2.render.filepath); r.colorspace_settings.name = 'Non-Color'; b = np.array(r.pixels[:], np.float32).reshape(SZ, SZ, -1)[..., :3]; e = np.sqrt(np.clip(b, 0, 4) / 4); Image.fromarray((np.flipud(e) * 255 + .5).astype(np.uint8)).save(f'{S}/{SALA}.png')

# ---------- exportar ----------
RM = dict(pintura=(.5, 0), ropa=(.9, 0), metal=(.36, .85), oro=(.2, 1), vidrio_luz=(.1, 2), madera=(.55, 0), emisor=(.5, 2), buzon=(.3, 0)); G = GLB(); L = []
for m, o in est:
    d = leer(o.data)
    if m not in ('vidrio', 'vidrio_luz', 'pintura', 'metal', 'ropa', 'buzon'): u = d['uvs'][0].reshape(-1, 3, 2); d['uvs'][0] = (u - np.floor(u.min(1, keepdims=True))).reshape(-1, 2)
    G.malla(f'E|{m}', m, d)
for m, ao, o in det: d = leer(o.data); r, k = RM[m]; n = len(d['pos']); d['uvs'] = [np.tile([[r, k]], (n, 1)).astype(np.float32), np.tile([[.55 * ao, .55 * ao]], (n, 1)).astype(np.float32), np.tile([[ao, 0]], (n, 1)).astype(np.float32)]; d['flip'] = False; L.append(d)
if L: G.malla('D|detalle', 'utileria', unir(L))
for n, f in X.items(): d = leer(bpy.data.objects['X_' + n].data); G.malla(f'X|{n}', n, d)
G.save(f'{S}/{SALA}.glb'); json.dump(dict(INFO, obs=OBS, cosas=COSAS, gente=GENTE, aspecto={n: round(math.dist(f[0][0][0], f[0][0][1]) / max(.01, math.dist(f[0][0][1], f[0][0][2])), 3) for n, f in X.items() if n not in ('luz', 'ventana', 'neon1', 'neon2')}), open(f'{S}/{SALA}.json', 'w'), separators=(',', ':')); print(SALA, 'glb', os.path.getsize(f'{S}/{SALA}.glb') >> 10, 'KB total', round(time.time() - t0, 1), 's')
