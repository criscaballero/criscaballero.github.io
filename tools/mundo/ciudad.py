"""Modela la ciudad. Unidades: metros. x = este, y = norte, z = arriba.
Cada edificio principal corresponde a una sección de la web."""
import math, random, json, os
import bpy
from mathutils import Vector, geometry
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from kit import Kit, Plane, lin

rnd = random.Random(7)
K = Kit()                 # con lightmap
A = Kit(False)            # detalle fino sin lightmap (barandillas, cables, grúa…)
INST = {}                 # nombre -> [(x, y, z, rot, escala, tinte)]
LUCES = []                # farolas y focos para la noche
FUENTES = {}
def put(name, x, y, z=.15, r=None, s=1, t=None): INST.setdefault(name, []).append((x, y, z, rnd.random() * math.tau if r is None else r, s, t))

VID, VLUZ = lin('#33434f'), lin('#ffd49a')
BLANCO = lin('#e9e7e1')

# ---------- rótulos ----------
def texto(s, font='rotulo', ext=.12):
    """Letras corpóreas a partir de los contornos de la fuente (se unen antes: las variables los traen solapados)."""
    from fontTools.ttLib import TTFont; from fontTools.pens.recordingPen import DecomposingRecordingPen
    if font not in FUENTES: FUENTES[font] = TTFont(os.path.join(TRABAJO, font + '.ttf'))
    F = FUENTES[font]; gs = F.getGlyphSet(); cm = F.getBestCmap(); em = F['head'].unitsPerEm * 1.0; x0 = 0; v, f = [], []
    for ch in s:
        g = gs[cm[ord(ch)]]; pen = DecomposingRecordingPen(gs); g.draw(pen); cs = []; c = []
        for op, a in pen.value:
            if op == 'moveTo': c = [a[0]]
            elif op == 'lineTo': c.append(a[0])
            elif op == 'qCurveTo':
                p = c[-1]; on = list(a)
                for k in range(len(on) - 1):
                    q = on[k]; e = on[-1] if k == len(on) - 2 else ((on[k][0] + on[k + 1][0]) / 2, (on[k][1] + on[k + 1][1]) / 2)
                    for t in (.25, .5, .75, 1): c.append(tuple((1 - t) ** 2 * p[m] + 2 * t * (1 - t) * q[m] + t * t * e[m] for m in (0, 1)))
                    p = e
            elif op == 'curveTo':
                p = c[-1]
                for t in (.2, .4, .6, .8, 1): c.append(tuple((1 - t) ** 3 * p[m] + 3 * t * (1 - t) ** 2 * a[0][m] + 3 * t * t * (1 - t) * a[1][m] + t ** 3 * a[2][m] for m in (0, 1)))
            elif op in ('closePath', 'endPath') and len(c) > 2: cs.append(c)
        area = lambda c: sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c)))
        if cs:
            sg = 1 if area(max(cs, key=lambda c: abs(area(c)))) > 0 else -1; G = unary_union([Polygon(c).buffer(0) for c in cs if area(c) * sg > 0]).difference(unary_union([Polygon(c).buffer(0) for c in cs if area(c) * sg < 0])).simplify(em * .0015)
            for P in geoms(G):
                R = [list(P.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in P.interiors]; R[0] = R[0] if P.exterior.is_ccw else R[0][::-1]; R[1:] = [r[::-1] if Polygon(r).exterior.is_ccw else r for r in R[1:]]
                fl = [p for r in R for p in r]; b = len(v); n = len(fl); v += [((x0 + p[0]) / em, p[1] / em, z) for z in (ext, -ext) for p in fl]
                for t in geometry.tessellate_polygon([[Vector((p[0], p[1], 0)) for p in r] for r in R]):
                    A2 = (fl[t[1]][0] - fl[t[0]][0]) * (fl[t[2]][1] - fl[t[0]][1]) - (fl[t[2]][0] - fl[t[0]][0]) * (fl[t[1]][1] - fl[t[0]][1])
                    if abs(A2) > 1e-3: f.append(tuple(b + i for i in (t if A2 > 0 else t[::-1])))
                k = 0
                for r in R:
                    for i in range(len(r)): a, c = k + i, k + (i + 1) % len(r); f.append((b + n + a, b + n + c, b + c, b + a))
                    k += len(r)
        x0 += g.width
    xm = x0 / em / 2; v = [(x - xm, y, z) for x, y, z in v]; xs = [p[0] for p in v]; ys = [p[1] for p in v]; return v, f, (min(xs), max(xs), min(ys), max(ys))
def rotulo(s, P, a, b, alto, mat='emisor', tint=(1, 1, 1), font='rotulo', ext=.1, sep=.06):
    """Letras corpóreas centradas en (a,b) del plano P, con altura de mayúscula 'alto'."""
    v, f, bb = texto(s, font, ext); k = alto / .72
    pts = [P.p(a + x * k, b + (y - .36) * k, sep + (z + ext) * alto) for x, y, z in v]
    canto = tuple(c * .3 for c in tint)
    for q in f: A.face(mat, [pts[i] for i in q], [(0, 0)] * len(q), tint=tint if len(q) == 3 else canto)
    return (bb[1] - bb[0]) * k

# ---------- fachadas ----------
def ventana(P, a, b, w, h, rec=.22, marco='#e9e7e1', mull=1, lit=None, sill=True, rm='estuco', rt=(1, 1, 1), trav=False, persiana=0):
    ch = K.chart(.8); lit = rnd.random() < .34 if lit is None else lit
    K.quad('vidrio_luz' if lit else 'vidrio', P, a, b, a + w, b + h, -rec, ch, VID if not lit else (rnd.uniform(.75, 1), rnd.uniform(.5, .68), rnd.uniform(.26, .4)), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    m = lin(marco); f = .07; g = -rec + .03
    for q in ((a, b, a + w, b + f), (a, b + h - f, a + w, b + h), (a, b + f, a + f, b + h - f), (a + w - f, b + f, a + w, b + h - f)): K.quad('pintura', P, *q, g, ch, m)
    for i in range(1, mull + 1): x = a + w * i / (mull + 1); K.quad('pintura', P, x - f / 2, b + f, x + f / 2, b + h - f, g, ch, m)
    if trav: K.quad('pintura', P, a + f, b + h * .68, a + w - f, b + h * .68 + f, g, ch, m)
    if persiana: K.quad('chapa', P, a, b + h * (1 - persiana), a + w, b + h, g + .03, ch, lin('#d9d4c8'), uv=[(b * 3, a), (b * 3, a + w), (b * 3 + h * persiana * 3, a + w), (b * 3 + h * persiana * 3, a)])
    p = lambda x, y, c: P.p(x, y, c); c2 = K.chart(.6)
    for (x0, y0, x1, y1), s0, s1 in (((a, b + h, a, b), 0, h), ((a + w, b, a + w, b + h), h, h * 2), ((a, b, a + w, b), 2 * h, 2 * h + w), ((a + w, b + h, a, b + h), 2 * h + w, 2 * h + 2 * w)):
        K.face(rm, [p(x0, y0, 0), p(x1, y1, 0), p(x1, y1, -rec), p(x0, y0, -rec)], [(0, s0), (0, s1), (rec, s1), (rec, s0)], (c2, [(0, s0), (0, s1), (rec, s1), (rec, s0)]), tint=rt)
    if sill: caja(P, a - .08, b - .1, w + .16, .1, .12, 'hormigon', (1.12, 1.1, 1.05))

def caja(P, a, b, w, h, d, mat, tint=(1, 1, 1), c=0, back=False, dd=.5):
    """Prisma apoyado en la fachada que sobresale d."""
    ch = K.chart(dd); K.quad(mat, P, a, b, a + w, b + h, c + d, ch, tint); q = lambda x, y, z: P.p(x, y, c + z)
    for pts, m in (((q(a, b + h, d), q(a + w, b + h, d), q(a + w, b + h, 0), q(a, b + h, 0)), (w, d)), ((q(a, b, 0), q(a + w, b, 0), q(a + w, b, d), q(a, b, d)), (w, d)), ((q(a, b, 0), q(a, b, d), q(a, b + h, d), q(a, b + h, 0)), (d, h)), ((q(a + w, b, d), q(a + w, b, 0), q(a + w, b + h, 0), q(a + w, b + h, d)), (d, h))):
        r = [(0, 0), (m[0], 0), (m[0], m[1]), (0, m[1])]; K.face(mat, list(pts), r, (K.chart(dd), r), tint=tint)

def muro(p0, p1, z0, z1, mat, tint, huecos, win=None):
    """Muro con huecos rectangulares en rejilla: huecos = (xs[(a,w)], ys[(b,h)]). win(P,a,b,w,h,i,j) dibuja cada hueco."""
    d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)); L = d.length; P = Plane((p0[0], p0[1], z0), d, (0, 0, 1)); H = z1 - z0; ch = K.chart(1); xs, ys = huecos
    y = 0
    for j, (b, h) in enumerate(ys):
        if b > y + 1e-4: K.quad(mat, P, 0, y, L, b, 0, ch, tint)
        x = 0
        for i, (a, w) in enumerate(xs):
            if a > x + 1e-4: K.quad(mat, P, x, b, a, b + h, 0, ch, tint)
            if win: win(P, a, b, w, h, i, j)
            x = a + w
        if L > x + 1e-4: K.quad(mat, P, x, b, L, b + h, 0, ch, tint)
        y = b + h
    if H > y + 1e-4: K.quad(mat, P, 0, y, L, H, 0, ch, tint)
    return P, L

def rejilla(L, w, paso, m=1.0):
    n = max(1, int((L - 2 * m + (paso - w)) // paso)); g = (L - n * w) / (n + 1); return [(g + i * (w + g), w) for i in range(n)]
def rect(cx, cy, w, d, r=0):
    ca, sa = math.cos(r), math.sin(r); return [(cx + a * ca - b * sa, cy + a * sa + b * ca) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
def inset(q, m): return list(Polygon(q).buffer(-m, join_style=2).exterior.coords)[:-1][::(1 if Polygon(q).exterior.is_ccw else -1)] if m else q
def ccw(q): return q if Polygon(q).exterior.is_ccw else q[::-1]

def peto(q, z, h=.9, t=.25, mat='estuco', tint=(1, 1, 1), cap=True):
    """Peto de cubierta con grosor y albardilla."""
    i = ccw(inset(q, t)); n = len(q); i = i[min(range(n), key=lambda k: math.dist(i[k], q[0])):] + i[:min(range(n), key=lambda k: math.dist(i[k], q[0]))]
    for k in range(n):
        a, b, c, d = i[(k + 1) % n], i[k], q[k], q[(k + 1) % n]; L = math.dist(a, b); K.quad(mat, Plane((a[0], a[1], z), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)), 0, 0, L, h, tint=tint, d=.6)
        ch = K.chart(.6); pts = [(c[0], c[1], z + h), (d[0], d[1], z + h), (a[0], a[1], z + h), (b[0], b[1], z + h)]; m = [(0, 0), (L, 0), (L, t), (0, t)]; K.face('hormigon', pts, m, (ch, m), tint=(1.1, 1.08, 1.04))
def clima(x, y, z, r=0, n=1):
    for i in range(n):
        s = rnd.uniform(1.2, 2.0); xx, yy = x + i * 2.4 * math.cos(r), y + i * 2.4 * math.sin(r); K.box('chapa', (xx, yy, z + .15), (s, 1.1, 1.1), r, lin('#d4d6d4')); K.lathe('metal', (xx, yy, z + 1.25), [(.42, 0), (.42, .12), (.1, .13), (0, .1)], 10, lin('#6d7276'))

TOLDO = [lin(c) for c in ('#2f6b4a', '#2f6b4a', '#3c7a55', '#b2452f', '#d8c7a0')]
def bloque(q, plantas, mat='estuco', tint=(1, 1, 1), tejado=False, balcon=.35, toldos=.25, bajo='tienda', h=3.05, ww=1.15, paso=2.9, zoc=None, marco='#ece8df', cub='grava'):
    """Edificio de viviendas con bajos comerciales, balcones, toldos y cubierta."""
    q = ccw(q); z0 = .15; hb = 4.0; H = z0 + hb + plantas * h; n = len(q); bw = lin('#cfcac0') if zoc is None else lin(zoc)
    for e in range(n):
        a, b = q[e], q[(e + 1) % n]; L = math.dist(a, b); lado = L > 5; st = rnd.random() < balcon
        if lado:
            def win_b(P, x, y, w, hh, i, j): ventana(P, x, y, w, hh, .35, '#3a3d40', 1 if w > 2 else 0, rnd.random() < .7, False, 'hormigon', (1, 1, 1), True)
            P, _ = muro(a, b, z0, z0 + hb, 'hormigon', bw, (rejilla(L, 2.3, 3.4, .8), [(.35, 2.6)]), win_b)
            for x, w in rejilla(L, 2.3, 3.4, .8):
                if rnd.random() < .5:
                    t = rnd.choice(TOLDO + [lin('#e2ddcf'), lin('#33415c')]); c = K.chart(.6); pts = [P.p(x - .1, 2.55, 1.35), P.p(x + w + .1, 2.55, 1.35), P.p(x + w + .1, 3.2, .02), P.p(x - .1, 3.2, .02)]; m = [(0, 0), (w, 0), (w, 1.5), (0, 1.5)]; K.face('toldo', pts, m, (c, m), tint=t); K.face('toldo', pts[::-1], m, (K.chart(.4), m), tint=t); K.quad('toldo', P, x - .1, 2.33, x + w + .1, 2.55, 1.35, tint=t, d=.6)
            bal = set(); xs = rejilla(L, ww, paso, .9)
            if st:
                for i in range(len(xs)):
                    if rnd.random() < .6: bal.add(i)
            def win(P, x, y, w, hh, i, j):
                es = i in bal; ventana(P, x, y, w, hh, .24, marco, 1, None, not es, mat, tint, False, rnd.choice((0, 0, 0, .25, .5, .8)))
                if es: balconada(P, x - .35, y - .12, w + .7)
                elif rnd.random() < toldos: tl = TOLDO[0]; c = K.chart(.5); pts = [P.p(x - .12, y + hh * .3, .8), P.p(x + w + .12, y + hh * .3, .8), P.p(x + w + .12, y + hh + .1, .03), P.p(x - .12, y + hh + .1, .03)]; m = [(0, 0), (w, 0), (w, 1.4), (0, 1.4)]; K.face('toldo', pts, m, (c, m), tint=tl); K.face('toldo', pts[::-1], m, (K.chart(.3), m), tint=tl)
            muro(a, b, z0 + hb, H, mat, tint, (xs, [(j * h + .82 if not st else j * h + .45, 1.45 if not st else 1.85) for j in range(plantas)]), win)
            P2 = Plane((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); caja(P2, 0, z0 + hb - .18, L, .22, .12, 'hormigon', (1.1, 1.08, 1.02)); caja(P2, 0, H - .1, L, .25, .28, 'hormigon', (1.1, 1.08, 1.02))
        else: muro(a, b, z0, H, mat, tint, ([], []))
    cx, cy = sum(p[0] for p in q) / n, sum(p[1] for p in q) / n
    if tejado: tejas(q, H + .1)
    else:
        K.poly(cub, [q], H - .02, d=.5); muros = [(q[i], q[(i + 1) % n]) for i in range(n)]
        for a, b in muros: K.quad(mat, Plane((a[0], a[1], H), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)), 0, 0, math.dist(a, b), .9, tint=tint, d=.6)
        peto(q, H, .9, .25, mat, tint); r = math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]); K.box(mat, (cx, cy, H), (3.2, 4, 2.5), r, tint, top='hormigon'); clima(cx + rnd.uniform(-4, -3), cy + rnd.uniform(-2, 2), H, r, rnd.randint(1, 2))
        if rnd.random() < .5: K.lathe('chapa', (cx + 3.6, cy + rnd.uniform(-2, 2), H), [(.9, 0), (.9, 1.6), (.0, 1.9)], 12, lin('#c3c7c6'))
        A.tube('metal', [(cx, cy, H + 2.4), (cx, cy, H + 5.4)], .03, 4, lin('#8b9094')); [A.tube('metal', [(cx - .5 + k * .1, cy, H + 4 + k * .3), (cx + .5 - k * .1, cy, H + 4 + k * .3)], .02, 3, lin('#8b9094')) for k in range(4)]
    return H
def balconada(P, a, b, w, d=.95, t='#23272b'):
    caja(P, a, b, w, .12, d, 'hormigon', (1.05, 1.03, 1)); c = lin(t); r = .018; p = P.p
    A.tube('metal', [p(a + .03, b + 1.1, 0), p(a + .03, b + 1.1, d - .04), p(a + w - .03, b + 1.1, d - .04), p(a + w - .03, b + 1.1, 0)], .028, 4, c); n = max(4, int(w / .16))
    for i in range(n + 1): x = a + .03 + (w - .06) * i / n; A.tube('metal', [p(x, b + .1, d - .04), p(x, b + 1.1, d - .04)], r, 3, c)
    for i in range(1, 5):
        for x in (a + .03, a + w - .03): A.tube('metal', [p(x, b + .1, (d - .04) * i / 5), p(x, b + 1.1, (d - .04) * i / 5)], r, 3, c)
def tejas(q, z, pend=.42, al=.55):
    """Tejado a cuatro aguas sobre un cuadrilátero."""
    o = ccw(list(Polygon(q).buffer(al, join_style=2).exterior.coords)[:-1]); L = [math.dist(o[i], o[(i + 1) % 4]) for i in range(4)]
    if L[0] < L[1]: o = o[1:] + o[:1]; L = L[1:] + L[:1]
    a, b, c, d = [Vector((p[0], p[1], z)) for p in o]; half = L[1] / 2; u = (b - a).normalized(); m0 = (a + d) / 2 + u * half; m1 = (b + c) / 2 - u * half; m0.z = m1.z = z + half * pend
    for pts in ((a, b, m1, m0), (c, d, m0, m1), (b, c, m1), (d, a, m0)):
        e = (pts[1] - pts[0]).normalized(); nn = geometry.normal(list(pts)); g = nn.cross(e); m = [((p - pts[0]).dot(e), (p - pts[0]).dot(g)) for p in pts]; K.face('teja', list(pts), m, (K.chart(1), m))
    K.poly('hormigon', [o], z, flip=True, d=.4); A.tube('pintura', [m0, m1], .14, 5, lin('#a35f41')); hx, hy = (m0 + m1).x / 2, (m0 + m1).y / 2; K.box('ladrillo', (hx + 1, hy + 1.2, z + half * pend * .4), (.9, .9, 2.4), math.atan2(u.y, u.x), top='hormigon')

# =====================================================================
# SUELO
# =====================================================================
def spline(p, n=10):
    r = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n; a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]; r.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return r + [p[-2]]
COSTA = spline([(150, -92), (152, -78), (160, -50), (163, 0), (158, 56), (142, 92), (112, 112), (60, 121), (0, 119), (-60, 124), (-112, 122), (-148, 104), (-163, 66), (-160, 22), (-157, -16), (-163, -52), (-154, -84), (-128, -104), (-98, -106), (-74, -98), (-60, -92)], 8)
MUELLE = [(-60, -94), (18, -94), (18, -130), (50, -130), (50, -94), (152, -94)]
ISLA = Polygon(COSTA + MUELLE).buffer(0)
def anillo(m, r=16): return sbox(-98 - m + r, -52 - m + r, 98 + m - r, 58 + m - r).buffer(r, quad_segs=8)
EJES = [LineString([(-32, -52), (-32, 58)]), LineString([(34, -94), (34, 58)]), LineString([(-120, 3), (128, 3)])]
RW, AC = 5, 3
CALZ = unary_union([anillo(RW, 16 + RW).difference(anillo(-RW, 16 - RW))] + [e.buffer(RW, cap_style=2) for e in EJES] + [Point(-120, 3).buffer(9), Point(128, 3).buffer(9)])
CALZ = CALZ.buffer(3.2).buffer(-3.2)
CALZ = CALZ.union(Point(34, -98).buffer(8.5)).buffer(2).buffer(-2)
ACERA = CALZ.buffer(AC, quad_segs=6)
CX, CY, CR = -124, 92, 30  # cerro
def cerro(x, y):
    d = math.hypot((x - CX) / 1.12, y - CY) / CR
    return .15 if d >= 1 else .15 + 13 * (.5 + .5 * math.cos(math.pi * d)) ** 1.15 + .35 * math.sin(x * .9) * math.cos(y * .8) * (1 - d)

def rings(g): return [ccw(list(g.exterior.coords)[:-1])] + [list(i.coords)[:-1] for i in g.interiors]
def geoms(g): return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if x.geom_type == 'Polygon' and x.area > .02]
SUELO = None
def suelo(mat, g, z=.15, tint=(1, 1, 1)):
    for p in geoms(g): K.poly(mat, rings(p), z, tint, atlas='suelo', ch=SUELO)
def bordillo(g, z0=0, z1=.15, mat='hormigon', w=.0):
    for p in geoms(g):
        for r in [p.exterior] + list(p.interiors):
            c = list(r.coords); s = 0
            if r.is_ccw != (r is p.exterior): c = c[::-1]
            for a, b in zip(c, c[1:]):
                L = math.dist(a, b)
                if L < 1e-3: continue
                m = [(s, 0), (s + L, 0), (s + L, z1 - z0), (s, z1 - z0)]; K.face(mat, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], m, (SUELO, [a, b, b, a]), atlas='suelo'); s += L

def hacer_suelo():
    global SUELO
    SUELO = K.chart(1, 'suelo'); SUELO.add(-170, -140); SUELO.add(170, 130)
    playa = Polygon([(-185, -20), (-150, -22), (-146, -58), (-134, -84), (-112, -95), (-76, -94), (-66, -84), (-60, -125), (-185, -125)]).buffer(4).buffer(-4)
    suelo('asfalto', CALZ, 0); tierra = ISLA.difference(CALZ); bordillo(tierra)
    acera = ACERA.difference(CALZ).intersection(ISLA); resto = ISLA.difference(ACERA)
    zona_c = Polygon([(CX + math.cos(a) * CR * 1.12, CY + math.sin(a) * CR) for a in [math.tau * i / 48 for i in range(48)]]).intersection(ISLA)
    cesped = unary_union([sbox(-112, -66, -52, -93).buffer(.1), Polygon([(-170, 130), (-170, 40), (-105, 66), (-100, 130)]), sbox(-22, -42, 24, -7).buffer(0), sbox(104, -72, 152, -8), sbox(-150, -20, -104, -6), sbox(-60, 112, 45, 130), sbox(-58, -88, 14, -84), sbox(54, -88, 100, -84), sbox(-76, 20, -54, 36)])
    plz = Point(1, -24.5).buffer(11, quad_segs=16).union(LineString([(-22, -24.5), (24, -24.5)]).buffer(2.2)).union(LineString([(1, -44), (1, -5)]).buffer(2.2)); camp = sbox(-112, -90, -70, -66)
    puerto = sbox(-60, -140, 152, -88).difference(sbox(-60, -88.01, 152, -80)); obra = sbox(108, 12, 152, 50)
    g_playa = resto.intersection(playa); resto = resto.difference(playa); zona_c = zona_c.difference(playa).difference(ACERA); resto = resto.difference(zona_c)
    g_plz = resto.intersection(plz); resto = resto.difference(plz); g_obra = resto.intersection(obra); resto = resto.difference(obra); g_ces = resto.intersection(cesped); resto = resto.difference(cesped); g_pue = resto.intersection(puerto); resto = resto.difference(puerto)
    suelo('acera', acera); suelo('arena', g_playa); suelo('plaza', g_plz); suelo('tierra', g_obra); suelo('cesped', g_ces); suelo('plaza', g_pue, tint=(.93, .93, .95)); suelo('plaza', resto, tint=(.97, .96, .94))
    # cerro en malla fina, recortado a la costa
    st = 2.5; x0, y0 = CX - CR * 1.15, CY - CR * 1.02; nx, ny = int(CR * 2.3 / st) + 1, int(CR * 2.04 / st) + 1
    for i in range(nx):
        for j in range(ny):
            c = sbox(x0 + i * st, y0 + j * st, x0 + (i + 1) * st, y0 + (j + 1) * st).intersection(zona_c)
            for p in geoms(c):
                q = rings(p)[0]
                for t in geometry.tessellate_polygon([[Vector((a[0], a[1], 0)) for a in q]]):
                    v = [q[k] for k in t]
                    if (v[1][0] - v[0][0]) * (v[2][1] - v[0][1]) - (v[2][0] - v[0][0]) * (v[1][1] - v[0][1]) < 0: v = v[::-1]
                    e = .6; nn = [Vector((-(cerro(a[0] + e, a[1]) - cerro(a[0] - e, a[1])) / (2 * e), -(cerro(a[0], a[1] + e) - cerro(a[0], a[1] - e)) / (2 * e), 1)).normalized() for a in v]
                    K.face('cesped', [(a[0], a[1], cerro(*a)) for a in v], [tuple(a) for a in v], (SUELO, [tuple(a) for a in v]), nn, atlas='suelo')
    # muros del puerto y taludes hasta el fondo
    c = list(ISLA.exterior.coords); c = c if ISLA.exterior.is_ccw else c[::-1]; s = 0; ch = K.chart(.8)
    for a, b in zip(c, c[1:]):
        L = math.dist(a, b); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if L < 1e-3: continue
        nx_, ny_ = (b[1] - a[1]) / L, -(b[0] - a[0]) / L; quay = mid[1] < -92.5 and mid[0] > -61; pl = playa.buffer(1).contains(Point(mid)); zt = .15
        off = lambda p, k: (p[0] + nx_ * k, p[1] + ny_ * k)
        if quay: K.face('piedra', [(a[0], a[1], -4), (b[0], b[1], -4), (b[0], b[1], zt), (a[0], a[1], zt)], [(s, -4), (s + L, -4), (s + L, zt), (s, zt)], (ch, [(s, -4), (s + L, -4), (s + L, zt), (s, zt)])); caja(Plane((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)), 0, -.2, L, .42, .25, 'hormigon', (1.05, 1.03, 1))
        else:
            k = 17 if pl else 3.2; z1 = -3.4; r = 1.0
            A0 = lambda p: (p[0], p[1], zt)
            def B0(p):
                j = min(range(len(c)), key=lambda t: math.dist(c[t], p)); u, w = c[j - 1 if j else -2], c[(j + 1) % (len(c) - 1)]; d = math.dist(u, w) or 1; q = playa.buffer(2).contains(Point(p)) and p[1] > -93.9; kk = 17 if q else 3.2; return (p[0] + (w[1] - u[1]) / d * kk, p[1] - (w[0] - u[0]) / d * kk, z1)
            pts = [B0(a), B0(b), A0(b), A0(a)]; K.face('arena' if pl else 'piedra', pts, [(q[0], q[1]) for q in pts] if pl else [(s, 0), (s + L, 0), (s + L, 4), (s, 4)], (SUELO, [(q[0], q[1]) for q in pts]), atlas='suelo', tint=(1, 1, 1) if pl else (.95, .95, .92))
        s += L
    marcas(); return playa
def marca(pts, z=.012, t=(.82, .82, .8)): K.face('pintura', [(p[0], p[1], z) for p in pts], [(0, 0)] * len(pts), (SUELO, [(p[0], p[1]) for p in pts]), tint=t, atlas='suelo')
def tira(a, b, w, z=.012, t=(.82, .82, .8)):
    L = math.dist(a, b); nx, ny = (b[1] - a[1]) / L * w / 2, -(b[0] - a[0]) / L * w / 2; marca([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], z, t)
CRUCES = []
def marcas():
    def discont(l, skip):
        L = l.length; s = 0
        while s < L - 2:
            a, b = l.interpolate(s), l.interpolate(s + 1.6); m = l.interpolate(s + .8)
            if not any(math.hypot(m.x - x, m.y - y) < 12 for x, y in skip): tira((a.x, a.y), (b.x, b.y), .16)
            s += 4
    nod = [(-32, -52), (-32, 3), (-32, 58), (34, -52), (34, 3), (34, 58), (-98, 3), (98, 3)]
    discont(LineString(list(anillo(0, 16).exterior.coords)), nod); [discont(e, nod + [(-120, 3), (128, 3), (34, -96)]) for e in EJES]
    def cebra(x, y, hor):
        CRUCES.append((x, y, hor))
        for k in range(8): d = -4.2 + k * 1.2; tira((x + d, y - 1.4) if hor else (x - 1.4, y + d), (x + d, y + 1.4) if hor else (x + 1.4, y + d), .55)
    for x, y in nod:
        if y in (3,) or abs(y) > 50:
            if y < 57 and not (y == 3 and False): cebra(x, y + 10.5, True)
            if y > -51 or x == 34: cebra(x, y - 10.5, True)
            if x > -97: cebra(x - 10.5, y, False)
            if x < 97: cebra(x + 10.5, y, False)

# =====================================================================
# EDIFICIOS PROTAGONISTAS
# =====================================================================
def torre_ttd():
    """The Trade Desk: torre de vidrio con costillas verticales y una pantalla de métricas en vivo."""
    cx, cy, w, d, hp, n = -4, 30, 21, 19, 3.7, 14; z0 = .15; teal = lin('#0f8f80'); q = rect(cx, cy, w, d); lob = 5.4; H = z0 + lob + n * hp; r = random.Random(3)
    K.prism('plaza', rect(cx, cy, w + 7, d + 7), .15, .45, (.9, .9, .9), d=.6); z0 = .45
    for e in range(4):
        a, b = q[e], q[(e + 1) % 4]; L = math.dist(a, b); P = Plane((a[0], a[1], z0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); ch = K.chart(.75); m = round(L / 1.75); s = L / m
        for i in range(m):
            lit = True; K.quad('vidrio_luz', P, i * s, 0, (i + 1) * s, lob - .7, -1.6, ch, (.95, .72, .45), uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); K.quad('metal', P, i * s - .03, 0, i * s + .03, lob - .7, -1.55, ch, lin('#8b9498'))
        K.face('hormigon', [P.p(0, lob - .7, -1.6), P.p(0, lob - .7, 0), P.p(L, lob - .7, 0), P.p(L, lob - .7, -1.6)][::-1], tint=(1.05, 1.05, 1.05))
        for x in (.45, L / 3, 2 * L / 3, L - .45): bx, by, _ = P.p(x, 0, -.45); K.lathe('hormigon', (bx, by, z0), [(.38, 0), (.38, lob - .7)], 12, (1.1, 1.1, 1.08))
        ch = K.chart(.8)
        for j in range(n):
            y = lob + j * hp; K.quad('metal', P, 0, y - .7 if j == 0 else y - .02, L, y + .75, 0, ch, lin('#5e7276'))
            for i in range(m):
                lit = r.random() < .42; g = r.uniform(.82, 1.12); K.quad('vidrio_luz' if lit else 'vidrio', P, i * s, y + .75, (i + 1) * s, y + hp - .02, 0, ch, (.86, .72, .46) if lit else (.075 * g, .20 * g, .215 * g), uv=[(2, 0), (3, 0), (3, 1), (2, 1)], tilt=(r.gauss(0, .006), r.gauss(0, .006)))
        for i in range(m + 1): caja(P, i * s - .05, lob - .7, .1, n * hp + 2.4, .34, 'metal', lin('#c9d6d6'), dd=.3)
        K.quad('metal', P, 0, lob + n * hp - .02, L, lob + n * hp + 1.7, 0, tint=lin('#5e7276'))
    zt = z0 + lob + n * hp; K.poly('grava', [q], zt, d=.7); peto(q, zt, 1.7, .3, 'metal', lin('#7d8f92')); K.box('chapa', (cx - 3, cy + 2, zt), (8, 6.5, 3.6), 0, lin('#b9c4c4'), top='grava'); clima(cx + 4, cy - 4, zt, 0, 2); clima(cx + 4, cy + 4, zt, 0, 2)
    for k in range(3): K.lathe('pintura', (cx + 6.5, cy - 6 + k * 3.4, zt), [(.09, 0), (.09, 1.3)], 6, lin('#dfe3e3')); K.lathe('pintura', (cx + 6.7, cy - 6 + k * 3.4, zt + 1.7), [(0, 0), (.6, .12), (1.0, .5)], 14, lin('#e9ecec'))
    A.tube('metal', [(cx - 3, cy + 2, zt + 3.6), (cx - 3, cy + 2, zt + 13)], .16, 6, lin('#c8ccce'), .05); A.sphere('baliza', (cx - 3, cy + 2, zt + 13.1), .28, 8, 6, lin('#ff3b2a'))
    S = Plane((q[0][0], q[0][1], z0), (1, 0, 0), (0, 0, 1)); rotulo('The Trade Desk', S, w / 2, lob + n * hp + .85, 1.5, 'emisor', lin('#dffaf4'), 'rotulo', .12, .4); W = Plane((q[3][0], q[3][1], z0), (0, -1, 0), (0, 0, 1)); rotulo('The Trade Desk', W, d / 2, lob + n * hp + .85, 1.4, 'emisor', lin('#dffaf4'), 'rotulo', .12, .4)
    # pantalla de métricas (la web pinta la señal en vivo)
    caja(S, 3.2, lob + 3.0, 14.4, 8.6, .55, 'metal', lin('#1b2226'), dd=.4); A.face('pantalla_ttd', [S.p(a, b, .6) for a, b in ((3.5, lob + 3.3), (17.3, lob + 3.3), (17.3, lob + 11.3), (3.5, lob + 11.3))], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # marquesina y cuerpo bajo
    caja(S, w / 2 - 4, lob - 1.2, 8, .25, 3.4, 'metal', lin('#c9d6d6')); b2 = rect(cx + 18.2, cy + 5.5, 15, 17); bloque(b2, 2, 'hormigon', (1.12, 1.12, 1.1), h=3.6, ww=2.6, paso=3.4, balcon=0, toldos=0, marco='#2b3033')
    LUCES.append((cx, cy - d / 2 - 4, 4, 900, '#ffd9a8')); return zt + 13

def torre_ey():
    """EY: prisma oscuro de planta oblicua, coronación inclinada y una viga amarilla."""
    q = [(60, 16), (82, 16), (87, 42), (65, 42)]; z0 = .15; n = 10; hp = 3.6; lob = 5; am = lin('#ffd91a'); r = random.Random(9); top = lambda x, y: z0 + lob + n * hp + (y - 16) / 26 * 9
    for e in range(4):
        a, b = q[e], q[(e + 1) % 4]; L = math.dist(a, b); P = Plane((a[0], a[1], z0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); ch = K.chart(.8); m = round(L / 2.0); s = L / m
        for i in range(m): K.quad('vidrio_luz', P, i * s, 0, (i + 1) * s, lob - .8, -.5, ch, (.9, .7, .45), uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); K.quad('metal', P, i * s - .04, 0, i * s + .04, lob - .8, -.45, ch, lin('#22262a'))
        K.face('metal', [P.p(0, lob - .8, 0), P.p(0, lob - .8, -.5), P.p(L, lob - .8, -.5), P.p(L, lob - .8, 0)], tint=lin('#33383c'))
        for j in range(n + 4):
            y0 = lob - .8 if j == 0 else lob + j * hp - .02
            for i in range(m):
                x0, x1 = i * s, (i + 1) * s; A_, B_ = P.p(x0, 0), P.p(x1, 0); t0, t1 = top(A_.x, A_.y) - z0, top(B_.x, B_.y) - z0; ya, yb = lob + j * hp + .9, lob + (j + 1) * hp - .02
                for lo, hi, mat, tint in ((y0, ya, 'metal', lin('#3b4146')), (ya, yb, 'vidrio_luz' if r.random() < .4 else 'vidrio', None)):
                    if lo >= max(t0, t1) - .05: continue
                    if tint is None: g = r.uniform(.8, 1.15); tint = (.86, .74, .5) if mat == 'vidrio_luz' else (.085 * g, .1 * g, .115 * g)
                    c = [(x0, lo), (x1, lo), (x1, min(hi, t1)), (x0, min(hi, t0))]
                    if min(hi, t1) <= lo + .01 and min(hi, t0) <= lo + .01: continue
                    c = [(x, max(y, lo)) for x, y in c]; c = [p for k, p in enumerate(c) if p != c[k - 1]]
                    if len(c) < 3: continue
                    K.face(mat, [P.p(x, y) for x, y in c], [((x - x0) / s, (y - lo) / (hi - lo)) for x, y in c] if 'vidrio' in mat else c, (ch, c), tint=tint)
        for i in range(0, m + 1, 2): x = i * s; g = P.p(x, 0); caja(P, x - .07, lob - .8, .14, top(g.x, g.y) - z0 - lob + 1.3, .3, 'metal', lin('#6b7278'), dd=.3)
    t3 = [(p[0], p[1], top(*p) + .5) for p in q]; K.face('metal', t3, tint=lin('#8d9499'))
    for e in range(4): a, b = t3[e], t3[(e + 1) % 4]; P = [(a[0], a[1], a[2] - .6), (b[0], b[1], b[2] - .6), (b[0], b[1], b[2]), (a[0], a[1], a[2])]; K.face('metal', P, tint=lin('#33383c'))
    for k in range(4): K.lathe('metal', (68 + k * 4, 30, top(0, 30) + .4), [(.6, 0), (.6, .6), (0, .75)], 12, lin('#5a6166'))
    # viga amarilla que cruza la fachada (sin copiar el logotipo)
    S = Plane((60, 16, z0), (1, 0, 0), (0, 0, 1)); c = K.chart(.8); pts = [(1.2, 17), (20.8, 30), (20.8, 31.6), (1.2, 18.6)]
    A.face('emisor', [S.p(x, y, .5) for x, y in pts], [(0, 0)] * 4, tint=am); A.face('emisor', [S.p(x, y, .5) for x, y in ((1.2, 18.6), (20.8, 31.6))] + [S.p(20.8, 31.6, 0), S.p(1.2, 18.6, 0)], [(0, 0)] * 4, tint=am); A.face('emisor', [S.p(1.2, 17, 0), S.p(20.8, 30, 0), S.p(20.8, 30, .5), S.p(1.2, 17, .5)], [(0, 0)] * 4, tint=am)
    rotulo('EY', S, 5.4, 35.0, 3.4, 'emisor', lin('#fff7d0'), 'rotulo', .08, .4); LUCES.append((71, 12, 4, 700, '#ffe2a8')); bloque(rect(50, 40, 12, 14), 4, 'ladrillo_claro', balcon=.6); bloque(rect(50.5, 21, 12, 15), 3, 'estuco', lin('#d9b98a'), True, .7)

def arco(P, a, w, h, ch, mat, tint, H, rec, seg=10):
    """Paño de ancho w+2m con un hueco en arco."""
    m = (P[1] - w) / 2; Pl = P[0]; r = w / 2; hs = h - r; cx = a + m + r; pts = [(cx + r * math.cos(t), hs + r * math.sin(t)) for t in (math.pi * i / seg for i in range(seg + 1))]
    K.quad(mat, Pl, a, 0, a + m, H, 0, ch, tint); K.quad(mat, Pl, a + m + w, 0, a + 2 * m + w, H, 0, ch, tint)
    for i in range(seg):
        (x0, y0), (x1, y1) = pts[i + 1], pts[i]; q = [(x0, y0), (x1, y1), (x1, H), (x0, H)]; K.face(mat, [Pl.p(x, y) for x, y in q], q, (ch, q), tint=tint)
        c = K.chart(.6); mm = [(0, 0), (rec, 0), (rec, .5), (0, .5)]; K.face(mat, [Pl.p(x1, y1), Pl.p(x0, y0), Pl.p(x0, y0, -rec), Pl.p(x1, y1, -rec)], mm, (c, mm), tint=tint)
    for x, s in ((a + m, 1), (a + m + w, -1)): q = [Pl.p(x, 0, 0), Pl.p(x, 0, -rec), Pl.p(x, hs, -rec), Pl.p(x, hs, 0)]; mm = [(0, 0), (rec, 0), (rec, hs), (0, hs)]; K.face(mat, q[::s] if s < 0 else q[::-1], mm, (K.chart(.6), mm), tint=tint)

def uc3m():
    """Campus de ladrillo alrededor de un patio, con soportales."""
    x0, x1, y0, y1 = -88, -42, 13, 48; D = 10; h = 3.7; n = 2; z0 = .15; hb = 4.6; H = z0 + hb + n * h; mat = 'ladrillo'
    U = [(x0, y0), (x0 + D, y0), (x0 + D, y1 - D), (x1 - D, y1 - D), (x1 - D, y0), (x1, y0), (x1, y1), (x0, y1)]
    def win(P, a, b, w, hh, i, j): ventana(P, a, b, w, hh, .28, '#e8e6df', 1, rnd.random() < .45, True, mat, (1, 1, 1), True)
    for e in range(len(U)):
        a, b = U[e], U[(e + 1) % len(U)]; L = math.dist(a, b); patio = e in (1, 2, 3)
        if patio:
            m = round(L / 3.9); s = L / m; P = Plane((a[0], a[1], z0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); ch = K.chart(1)
            for i in range(m): arco((P, s), i * s, 2.7, 3.7, ch, mat, (1, 1, 1), hb, .55)
            K.quad('estuco', P, 0, 0, L, hb, -2.6, tint=(.95, .92, .85), d=.5); K.quad('hormigon', P, 0, 0, 0.01, .01, -1)
            for i in range(m): K.quad('vidrio_luz' if i % 3 else 'pintura', P, i * s + .9, .1, i * s + 2.6, 2.9, -2.55, tint=(.9, .68, .42) if i % 3 else lin('#3c2a20'), uv=[(0, 0), (1, 0), (1, 1), (0, 1)], d=.5)
            q = [P.p(0, hb - .3, -2.6), P.p(L, hb - .3, -2.6), P.p(L, hb - .3, 0), P.p(0, hb - .3, 0)]; K.face('estuco', q, tint=(.95, .93, .88))
        else: muro(a, b, z0, z0 + hb, mat, (1, 1, 1), (rejilla(L, 1.9, 3.3, .9), [(1.1, 2.5)]), win)
        muro(a, b, z0 + hb, H, mat, (1, 1, 1), (rejilla(L, 1.7, 2.8, .8), [(j * h + .95, 2.1) for j in range(n)]), win); P2 = Plane((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1))
        for zz in (z0 + hb - .15, H - .05): caja(P2, 0, zz, L, .3, .2, 'hormigon', (1.15, 1.12, 1.05))
        K.quad(mat, P2, 0, H, L, H + .9, tint=(1, 1, 1), d=.6)
    K.poly('grava', [U], H - .02, d=.6); peto(U, H, .9, .3, mat); [clima(x0 + 5, y0 + 6 + k * 7, H, 1.57, 1) for k in range(3)]; [clima(x1 - 5, y0 + 6 + k * 7, H, 1.57, 1) for k in range(3)]
    # paneles solares en el ala norte
    for i in range(9):
        for j in range(2):
            x, y = x0 + 13 + i * 2.5, y1 - 7.4 + j * 3.4; q = [Vector((x, y, H + .3)), Vector((x + 2.2, y, H + .3)), Vector((x + 2.2, y + 1.5, H + 1.15)), Vector((x, y + 1.5, H + 1.15))]; m = [(0, 0), (2.2, 0), (2.2, 1.7), (0, 1.7)]; K.face('vidrio', q, [(0, 0), (1, 0), (1, 1), (0, 1)], (K.chart(.7), m), tint=lin('#1a2a52')); K.face('metal', q[::-1], m, (K.chart(.3), m), tint=lin('#8b9094'))
    # torre del reloj en la esquina
    tx, ty = x0 + D + 13, y1 - D / 2; K.box(mat, (tx, ty, H), (6, 6, 9), 0, top='hormigon'); T = Plane((tx - 3, ty - 3, H), (1, 0, 0), (0, 0, 1)); rotulo('uc3m', Plane((x0, y0, z0), (1, 0, 0), (0, 0, 1)), D / 2, hb + 2 * h + .45, .0001) if False else None
    for v in ((1, 0), (0, -1), (-1, 0), (0, 1)):
        o = Vector((tx, ty, H + 6)); u = Vector((v[0], v[1], 0)); P = Plane(o - u * 0 + u.cross(Vector((0, 0, 1))) * 3.02, u, (0, 0, 1)); s = 28; A.face('emisor', [P.p(math.cos(math.tau * i / s) * 1.7, math.sin(math.tau * i / s) * 1.7, .08) for i in range(s)], [(0, 0)] * s, tint=lin('#fbf3dd'))
        for i in range(12): a = math.tau * i / 12; A.face('pintura', [P.p(math.cos(a) * r + math.sin(a) * o_, math.sin(a) * r - math.cos(a) * o_, .1) for r, o_ in ((1.3, -.05), (1.3, .05), (1.55, .05), (1.55, -.05))], [(0, 0)] * 4, tint=lin('#1c2030'))
        for a, L in ((math.pi / 2 - 1.0, .85), (math.pi / 2 + .9, 1.25)): A.face('pintura', [P.p(math.cos(a) * r + math.sin(a) * o_, math.sin(a) * r - math.cos(a) * o_, .12) for r, o_ in ((-.2, -.07), (-.2, .07), (L, .04), (L, -.04))], [(0, 0)] * 4, tint=lin('#1c2030'))
    c = [(tx - 3.3, ty - 3.3), (tx + 3.3, ty - 3.3), (tx + 3.3, ty + 3.3), (tx - 3.3, ty + 3.3)]; ap = Vector((tx, ty, H + 13))
    for i in range(4): a, b = c[i], c[(i + 1) % 4]; m = [(0, 0), (6.6, 0), (3.3, 4.6)]; K.face('teja', [(a[0], a[1], H + 9), (b[0], b[1], H + 9), ap], m, (K.chart(1), m))
    # muro de entrada con el nombre, césped y caminos del patio
    K.box('hormigon', (-65, 11.6, .15), (13, .7, 2.4), 0, (1.15, 1.13, 1.08)); rotulo('uc3m', Plane((-71.5, 11.25, .15), (1, 0, 0), (0, 0, 1)), 6.5, 1.25, 1.35, 'emisor', lin('#1d3a8a')); K.lathe('hormigon', (-65, 28, .15), [(3.4, 0), (3.4, .5), (3.0, .5), (3.0, .3), (0, .3)], 28)
    for x in (-73, -57):
        for y in (24, 32): put('frondoso', x, y, .15, s=.8)
    for y in (18, 36): put('frondoso', -65 + (y - 27) * .5, y, .15, s=.75)
    for x, y in ((-70, 21), (-60, 21), (-70, 35), (-60, 35)): put('banco', x, y, .15, 0); LUCES.append((-65, 27, 5, 500, '#ffdca8'))

def singapur():
    """NTU Singapur: torres apiladas como The Hive, superárboles y noria."""
    tint = lin('#c9a488'); cen = (-128, 27); r = random.Random(5)
    T = [(0, 0, 4.6, 7)] + [(math.cos(a) * 8.7, math.sin(a) * 8.7, 4.9, 6 + (i * 2) % 3) for i, a in enumerate([math.tau * k / 6 + .3 for k in range(6)])]
    for i, (dx, dy, R, n) in enumerate(T):
        x, y = cen[0] + dx, cen[1] + dy; pr = []; h = 3.3; z = 3.2
        K.lathe('hormigon', (x, y, .15), [(1.1, 0), (1.1, z)], 12, tint)
        for j in range(n):
            g = 1 + .045 * j; k = 1 if j % 2 else .955; b = z + j * h; col = tuple(c * r.uniform(.92, 1.06) for c in tint)
            K.lathe('hormigon', (x, y, .15), [(R * .72 * g * k, b), (R * .84 * g * k, b + .35), (R * .97 * g * k, b + 1.3), (R * g * k, b + 2.05), (R * .985 * g * k, b + 2.12), (R * .86 * g * k, b + 2.14)], 26, col, sup=2.5, rot=i * .5 + j * .12)
            K.lathe('vidrio_luz' if (i + j) % 2 else 'vidrio', (x, y, .15), [(R * .84 * g * k, b + 2.14), (R * .84 * g * k, b + h + .05)], 26, (.9, .68, .42) if (i + j) % 2 else VID, sup=2.5, rot=i * .5 + j * .12, smooth=False)
        t = z + n * h; K.lathe('hormigon', (x, y, .15), [(R * 1.0, t), (R * 1.04, t + .5), (R * .95, t + .5), (R * .95, t + .2), (0, t + .2)], 26, tint, sup=2.5)
        for _ in range(5): a = r.random() * math.tau; q = r.random() * R * .7; put('arbusto', x + math.cos(a) * q, y + math.sin(a) * q, .15 + t + .2, s=1.3)
    rotulo('NTU', Plane((-133, 13.2, .15), (1, 0, 0), (0, 0, 1)), 5, 1.3, 1.3, 'emisor', lin('#c8102e')); K.box('hormigon', (-128, 13.6, .15), (8, .7, 2.3), 0, (1.2, 1.18, 1.15))
    # superárboles
    for i, (x, y, H) in enumerate(((-143, -9, 21), (-134, -14, 17), (-126, -7, 24), (-118, -14, 16), (-150, -1, 15))):
        R = H * .36; col = (lin('#6a3b52'), lin('#7a4a5e'))[i % 2]; prof = lambda t: .75 + 1.1 * (1 - t) ** 2.2 if t < .62 else .75 + (R - .75) * ((t - .62) / .38) ** 1.7
        K.lathe('hormigon', (x, y, .15), [(1.25, 0), (.8, H * .2), (.62, H * .7), (.5, H * .86)], 12, (.8, .78, .78)); m = 22
        for k in range(m):
            a = math.tau * k / m; A.tube('superarbol', [(x + math.cos(a + tt * .35) * prof(tt), y + math.sin(a + tt * .35) * prof(tt), .15 + H * (tt if tt < .62 else .62 + .38 * ((tt - .62) / .38) ** .72)) for tt in (0, .15, .3, .45, .62, .72, .82, .91, 1)], .055, 3, col)
            if k % 2 == 0: A.tube('superarbol', [(x + math.cos(a + .35) * R, y + math.sin(a + .35) * R, .15 + H), (x + math.cos(a + .35 + math.tau / m * 1) * R * 1.13, y + math.sin(a + .35 + math.tau / m) * R * 1.13, .55 + H)], .05, 3, col)
        for tt in (.2, .4, .58, .8, .93, 1): rr = prof(tt); zz = .15 + H * (tt if tt < .62 else .62 + .38 * ((tt - .62) / .38) ** .72); A.tube('superarbol', [(x + math.cos(b) * rr, y + math.sin(b) * rr, zz) for b in (math.tau * k / 22 for k in range(23))], .045, 3, col)
        for _ in range(26): a = r.random() * math.tau; tt = r.uniform(.05, .6); put('arbusto', x + math.cos(a) * prof(tt) * .9, y + math.sin(a) * prof(tt) * .9, H * tt, s=r.uniform(.6, 1.0))
        LUCES.append((x, y, H * .55, 500, ('#c86bff', '#ff6bb0', '#6bb8ff')[i % 3]))
    for _ in range(26): put('palmera', rnd.uniform(-152, -108), rnd.uniform(-19, 8) if rnd.random() < .7 else rnd.uniform(38, 46), .15, s=rnd.uniform(.7, 1.05))

def arena():
    """Arena de hackatones: óvalo con costillas, cubierta de chapa y dos trofeos en la entrada."""
    cx, cy, rx, ry, H = 1, 90, 27, 19, 13.5; mor = lin('#8a4fd0'); n = 72
    K.lathe('hormigon', (cx, cy, .15), [(1.04, 0), (1.04, .6), (1.0, .6)], 60, (1.05, 1.04, 1.02), rx, ry, d=.5); K.lathe('vidrio_luz', (cx, cy, .15), [(.93, .6), (.93, H - 1.5)], 60, (.72, .5, .85), rx, ry, d=.35, uvs=.3)
    for i in range(n):
        a = math.tau * i / n; tw = .17; front = abs(math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))) < .2
        def pt(a, k, z): return Vector((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k, z))
        z0 = 5.6 if front else .75; b = [(pt(a + tw * t, 1.0 + .06 * t, z0 + (H + .4 - z0) * t), pt(a + tw * t, .93, z0 + (H + .4 - z0) * t)) for t in (0, .33, .66, 1)]
        for (o0, i0), (o1, i1) in zip(b, b[1:]):
            th = Vector((-math.sin(a), math.cos(a), 0)) * .16
            for q in ([o0 + th, i0 + th, i1 + th, o1 + th], [i0 - th, o0 - th, o1 - th, i1 - th], [o0 - th, o0 + th, o1 + th, o1 - th]): m = [(0, 0), (2, 0), (2, 4), (0, 4)] if q[0] - q[1] and (q[0] - q[1]).length > 1 else [(0, 0), (.32, 0), (.32, 4), (0, 4)]; K.face('pintura', q, m, (K.chart(.35), m), tint=lin('#efeaf7'))
    pr = [(1.06, H), (1.085, H + .5), (1.06, H + 1.1), (.98, H + 1.7), (.8, H + 3.4), (.6, H + 4.5), (.36, H + 5.1)]; K.lathe('chapa', (cx, cy, .15), pr, 72, lin('#d9d3e6'), rx, ry, d=.7, uvs=.8); K.lathe('hormigon', (cx, cy, .15), [(.93, H - .2), (1.06, H)], 60, tint=(.8, .78, .85), sx=rx, sy=ry, d=.3)
    K.lathe('metal', (cx, cy, .15), [(.36, H + 5.1), (.365, H + 5.6), (.33, H + 5.6)], 48, lin('#8d8a99'), rx, ry, d=.4); K.lathe('vidrio_luz', (cx, cy, .15), [(.33, H + 5.5), (0, H + 6.6)], 48, (.62, .5, .85), rx, ry, d=.4, uvs=.3); A.tube('emisor_arena', [(cx + math.cos(a) * rx * 1.09, cy + math.sin(a) * ry * 1.09, H + .65) for a in (math.tau * i / 96 for i in range(97))], .2, 5, lin('#a95cff'))
    S = Plane((cx - 11, cy - ry - .9, .15), (1, 0, 0), (0, 0, 1)); caja(S, 0, 5.3, 22, 6.4, .8, 'metal', lin('#1d1828'), dd=.4); A.face('pantalla_arena', [S.p(a, b, .86) for a, b in ((.3, 5.6), (21.7, 5.6), (21.7, 11.4), (.3, 11.4))], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(6): K.quad('vidrio_luz', S, 2.4 + i * 2.9, .1, 5 + i * 2.9, 4.6, .16, tint=(.95, .74, .5), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    K.box('metal', (cx, cy - ry - .2, .15), (18.6, 1.6, 5.2), 0, lin('#2a2336'))
    for x in (cx - 15, cx + 15):  # una copa por hackatón ganado
        o = lin('#ffd884'); K.lathe('plaza', (x, cy - 21.5, .15), [(1.7, 0), (1.7, .5), (1.3, .5), (1.3, 2.1), (1.45, 2.1), (1.45, 2.35), (0, 2.35)], 4, (.45, .43, .5), smooth=False, rot=math.pi / 4)
        A.lathe('oro', (x, cy - 21.5, 2.5), [(.85, 0), (.8, .2), (.3, .5), (.2, 1.0), (.34, 1.25), (.9, 1.8), (1.2, 2.6), (1.28, 3.6), (1.36, 3.7), (1.24, 3.7), (1.1, 2.7), (.5, 2.0), (0, 1.9)], 28, o)
        for sd in (-1, 1): A.tube('oro', [(x + sd * (1.15 + .75 * math.sin(math.pi * t)), cy - 21.5, 2.5 + 3.4 - 1.7 * t) for t in [k / 10 for k in range(11)]], .11, 8, o)
        LUCES.append((x, cy - 25, 3, 260, '#ffe0a0'))
    LUCES.append((cx, cy - 24, 5, 500, '#c9a0ff'))

def lab():
    """Personal Projects: nave con cubierta en diente de sierra y un contenedor por proyecto."""
    x0, x1, y0, y1 = 44, 78, -40, -14; z0 = .15; H = 7.2; mat = 'ladrillo'
    def win(P, a, b, w, hh, i, j): ventana(P, a, b, w, hh, .3, '#2d3338', 3, rnd.random() < .75, True, mat, (1, 1, 1), True)
    def lado(a, b, puerta=False):
        L = math.dist(a, b); xs = rejilla(L, 3.4, 4.9, .9); P, _ = muro(a, b, z0, H, mat, (.95, .93, .92), (xs, [(1.2, 4.2)]), win); return P, L
    P, L = lado((x0, y0), (x1, y0)); lado((x1, y1), (x0, y1)); n = 4; d = (y1 - y0) / n; hs = 3.6
    lado((x1, y0), (x1, y1)); lado((x0, y1), (x0, y0))
    for i in range(n):  # dientes: vidrio hacia el puerto, chapa bajando al norte
        a, b = y0 + i * d, y0 + (i + 1) * d; sl = math.hypot(d, hs); m = [(0, 0), (x1 - x0, 0), (x1 - x0, sl), (0, sl)]; K.face('chapa', [(x0, a, H + hs), (x1, a, H + hs), (x1, b, H), (x0, b, H)], m, (K.chart(1), m), tint=lin('#c4cbcf'))
        P2 = Plane((x0, a, H), (1, 0, 0), (0, 0, 1)); g = 14; s = (x1 - x0) / g; ch = K.chart(.7); K.quad('metal', P2, 0, 0, x1 - x0, .7, 0, ch, lin('#4a5156')); K.quad('metal', P2, 0, hs - .25, x1 - x0, hs, 0, ch, lin('#4a5156'))
        for k in range(g): K.quad('vidrio_luz' if k % 3 else 'vidrio', P2, k * s, .7, (k + 1) * s, hs - .25, 0, ch, (.92, .74, .48) if k % 3 else VID, uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); K.quad('metal', P2, k * s - .05, .7, k * s + .05, hs - .25, .03, ch, lin('#4a5156'))
        for x, sg in ((x0, 1), (x1, -1)): q = [(x, b, H), (x, a, H), (x, a, H + hs)]; m = [(b, 0), (a, 0), (a, hs)]; K.face(mat, q[::sg], m[::sg], (K.chart(1), m[::sg]), tint=(.95, .93, .92))
    rotulo('PERSONAL PROJECTS', P, L / 2, 6.3, .95, 'emisor', lin('#fff1d6'), 'rotulo', .12)
    # contenedores, uno por proyecto
    cols = ['#d4483b', '#1f6fb5', '#f0b429', '#2d8f6f', '#e07a2f', '#6b4fa0', '#e8e4d8']
    for i, (x, y, z, r) in enumerate(((84, -20, 0, 0), (84, -23, 0, 0), (84, -20, 2.6, .05), (84, -30, 0, 0), (84.4, -33, 0, 0), (84, -33, 2.6, -.04), (84.2, -30, 2.6, 0))): K.box('chapa', (x, y, .15 + z), (6.1, 2.44, 2.55), r, lin(cols[i]), d=1)
    K.lathe('madera', (47, -11, 5.3), [(0, 0), (1.9, 0), (1.9, 3.6), (0, 4.8)], 18, (.9, .85, .8), d=.7); [A.tube('metal', [(47 + a * 1.4, -11 + b * 1.4, .15), (47 + a * 1.1, -11 + b * 1.1, 5.4)], .1, 5, lin('#3a3f43')) for a in (-1, 1) for b in (-1, 1)]
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))): A.tube('metal', [(47 + a[0] * 1.35, -11 + a[1] * 1.35, .8), (47 + b[0] * 1.15, -11 + b[1] * 1.15, 4.6)], .035, 4, lin('#3a3f43'))
    LUCES.append((61, -44, 5, 600, '#ffd6a0')); LUCES.append((84, -26.5, 6, 260, '#ffd6a0'))
    # helipuerto: base del dron
    K.lathe('hormigon', (84.5, -10.5, .15), [(3.6, 0), (3.6, .35), (0, .35)], 32, (.8, .8, .82)); A.lathe('emisor', (84.5, -10.5, .52), [(3.1, 0), (2.85, 0)], 40, lin('#ffcf4a')) if False else None
    for a in range(40): t0, t1 = math.tau * a / 40, math.tau * (a + 1) / 40; A.face('pintura', [(84.5 + math.cos(t) * r, -10.5 + math.sin(t) * r, .52) for t, r in ((t0, 2.8), (t0, 3.05), (t1, 3.05), (t1, 2.8))], [(0, 0)] * 4, tint=lin('#ffcf4a'))
    for dx, dy, w, h in ((-.9, 0, .32, 2.4), (.9, 0, .32, 2.4), (0, 0, 1.6, .32)): A.face('pintura', [(84.5 + dx + a * w / 2, -10.5 + dy + b * h / 2, .52) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0)] * 4, tint=lin('#ffcf4a'))

def hobbies():
    """Galería de tiro, campo de touch y recreativos."""
    # campo
    cx, cy, L, W = -91, -78, 37, 21
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))): tira((cx + a[0] * L / 2, cy + a[1] * W / 2), (cx + b[0] * L / 2, cy + b[1] * W / 2), .22, .17, (.9, .9, .88))
    for k in (-.5, -.28, 0, .28, .5): tira((cx + L * k * .82, cy - W / 2), (cx + L * k * .82, cy + W / 2), .18, .17, (.9, .9, .88))
    for x in (cx - L / 2 - .3, cx + L / 2 + .3):
        for y in (-2.8, 2.8): A.tube('pintura', [(x, cy + y, .1), (x, cy + y, 9)], .08, 6, lin('#f4f4f0'))
        A.tube('pintura', [(x, cy - 2.8, 3), (x, cy + 2.8, 3)], .08, 6, lin('#f4f4f0'))
    for x, y in ((cx - L / 2 - 2, cy + W / 2 + 1.5), (cx + L / 2 + 2, cy + W / 2 + 1.5)):
        A.tube('metal', [(x, y, .1), (x, y, 11)], .13, 7, lin('#a8adb2'), .08); A.box('luz_calle', (x, y - .3, 11), (2.2, .3, .9), 0, lin('#fff4e0')); LUCES.append((x, y - 2, 10.6, 900, '#fff0d8'))
    # galería: puesto cubierto, calles y parapeto con cinco dianas
    gx, gy = -138, -58; K.box('madera', (gx + 1, gy + 1.5, 3.1), (17, 6.5, .22), 0, (.85, .8, .75), True); [K.box('madera', (gx - 7 + i * 4, gy - 1.2, .15), (.28, .28, 3), 0, (.7, .66, .6)) for i in range(5)]
    K.box('estuco', (gx + 1, gy + 4.6, .15), (17, .3, 3), 0, lin('#d8cdb8')); K.box('hormigon', (gx + 1, gy + 1.8, .1), (17, 6, .12), 0); [K.box('madera', (gx - 5 + i * 3, gy - .6, .15), (1.5, .6, .95), 0) for i in range(5)]
    K.prism('tierra', [(gx - 8, gy - 19), (gx + 10, gy - 19), (gx + 9.4, gy - 17), (gx - 7.4, gy - 17)], .1, 2.8, d=.8); W2 = Plane((gx - 7, gy - 16.6, .15), (-1, 0, 0), (0, 0, 1)); W2 = Plane((gx + 9, gy - 16.6, .15), (-1, 0, 0), (0, 0, 1))
    for i in range(5):
        x = gx - 5 + i * 3; A.tube('pintura', [(x, gy - 15.8, .1), (x, gy - 15.8, 1.1)], .05, 5, lin('#5a4a3a')); P = Plane((x, gy - 15.7, 1.75), (-1, 0, 0), (0, 0, 1)); A.face('pintura', [P.p(a, b, 0) for a, b in ((-.75, -.75), (.75, -.75), (.75, .75), (-.75, .75))], [(0, 0)] * 4, tint=lin('#f2ecd9')); A.face('pintura', [P.p(a, b, -.03) for a, b in ((-.75, .75), (.75, .75), (.75, -.75), (-.75, -.75))], [(0, 0)] * 4, tint=lin('#c9b48c'))
        for r, c in ((.58, '#17181c'), (.42, '#f2ecd9'), (.39, '#17181c'), (.24, '#f2ecd9'), (.21, '#17181c'), (.09, '#e8484a')): A.face('pintura', [P.p(math.cos(math.tau * k / 28) * r, math.sin(math.tau * k / 28) * r, .02 + .008 * (.6 - r) * 10) for k in range(28)], [(0, 0)] * 28, tint=lin(c))
    LUCES.append((gx + 1, gy + 1, 2.8, 260, '#ffe2b8'))
    # recreativos: contenedor con luminoso
    K.box('chapa', (-64, -72, .15), (9, 5, 3.4), .0, lin('#22305c'), top='grava'); S = Plane((-68.5, -74.5, .15), (1, 0, 0), (0, 0, 1)); K.quad('vidrio_luz', S, .8, .3, 8.2, 2.5, .03, tint=(.95, .55, .8), uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); rotulo('ARCADE', S, 4.5, 3.0, .62, 'emisor', lin('#ff5fa8'), 'rotulo', .1); LUCES.append((-64, -77, 2.4, 200, '#ff8ac0'))

def obra():
    """Prosper AI: estructura en construcción con su grúa."""
    x0, y0, nx, ny, s, h = 118, 20, 4, 3, 6, 3.6; am = lin('#ffc400')
    for f in range(5):
        z = .15 + f * h; lim = nx if f < 4 else 3
        if f: K.box('hormigon', (x0 + (lim - 1) * s / 2, y0 + (ny - 1) * s / 2, z - .3), ((lim - 1) * s + 1.6, (ny - 1) * s + 1.6, .3), 0, (1.05, 1.03, 1), True, d=.9)
        for i in range(lim):
            for j in range(ny):
                if f < 4: K.box('hormigon', (x0 + i * s, y0 + j * s, z), (.5, .5, h - .3), 0, (.95, .94, .92), d=.8)
                else: [A.tube('pintura', [(x0 + i * s + a, y0 + j * s + b, z), (x0 + i * s + a, y0 + j * s + b, z + 1.3)], .025, 3, lin('#7a4630')) for a in (-.17, .17) for b in (-.17, .17)]
    K.box('hormigon', (x0 + s * 1.5, y0 + s, .15), (4, 4, 5 * h + 1.5), 0, (.9, .89, .87), d=.8)
    for f in range(4):  # andamio
        for i in range(10): x = x0 - .8 + i * 2.15; A.tube('metal', [(x, y0 - 1.6, .15 + f * h), (x, y0 - 1.6, .15 + (f + 1) * h)], .035, 4, lin('#b9bdc0')); A.tube('metal', [(x, y0 - 2.7, .15 + f * h), (x, y0 - 2.7, .15 + (f + 1) * h)], .035, 4, lin('#b9bdc0'))
        z = .15 + (f + 1) * h - .5; A.box('madera', (x0 + 9, y0 - 2.15, z), (19.6, 1.0, .06), 0, (1, 1, 1), True); [A.tube('metal', [(x0 - .8, y0 - 2.7, z + k), (x0 + 18.6, y0 - 2.7, z + k)], .03, 4, lin('#b9bdc0')) for k in (.5, 1.0)]
        for i in range(0, 9, 3): A.tube('metal', [(x0 - .8 + i * 2.15, y0 - 2.7, .15 + f * h), (x0 - .8 + (i + 2) * 2.15, y0 - 2.7, .15 + (f + 1) * h)], .03, 4, lin('#b9bdc0'))
    # valla de obra
    V = [(109.5, 13), (150, 13), (150, 48), (109.5, 48)]
    for e in range(4):
        a, b = V[e], V[(e + 1) % 4]; L = math.dist(a, b); m = int(L / 2.4)
        for k in range(m): t = (k + .5) / m; K.box('chapa', (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, .15), (L / m - .06, .08, 2.1), math.atan2(b[1] - a[1], b[0] - a[0]), am if k % 2 else lin('#23262e'), d=.6)
    S = Plane((117, 17.1, .15), (1, 0, 0), (0, 0, 1)); A.face('toldo', [S.p(a, b, .15) for a, b in ((0, 7.4), (19, 7.4), (19, 11.2), (0, 11.2))], [(0, 0)] * 4, tint=lin('#1a1d26')); rotulo('PROSPER AI', S, 9.5, 9.9, 1.25, 'emisor', lin('#ffd84a'), 'rotulo', .03, .17); rotulo('COMING SOON', S, 9.5, 8.25, .7, 'emisor', lin('#ffffff'), 'rotulo', .03, .17)
    # grúa torre: el mástil es fijo; la pluma se exporta aparte para girarla
    gx, gy, H, w = 144, 40, 36, .85; c = lin('#f2b01e'); K.box('hormigon', (gx, gy, .1), (5, 5, .9), 0)
    celosia(A, (gx, gy, 1), (0, 0, 1), H, w, 20, c)
    K.prism('tierra', [(112, 38), (117, 37), (118, 43), (113, 44)], .1, 1.1, d=.6); [K.box('madera', (140, 18 + k * 1.6, .15), (4, 1.2, .9), 0) for k in range(3)]; [K.lathe('hormigon', (131 + k * 1.4, 45, .15), [(.6, 0), (.6, 1.4), (.5, 1.4), (.5, 0)], 14) for k in range(4)]; K.box('chapa', (146, 17.5, .15), (6, 2.4, 2.5), 0, lin('#e9ecec'))
    LUCES.append((127, 14, 6, 380, '#ffe6b0')); return (gx, gy, H + 1)
def celosia(k, o, u, L, w, n, tint, r=.07):
    """Viga de celosía cuadrada."""
    o = Vector(o); u = Vector(u).normalized(); a = Vector((1, 0, 0)) if abs(u.x) < .9 else Vector((0, 1, 0)); b = u.cross(a); c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; p = lambda i, t: o + u * t + a * c[i % 4][0] * w + b * c[i % 4][1] * w
    for i in range(4):
        k.tube('pintura', [p(i, 0), p(i, L)], r, 4, tint)
        for j in range(n): s = L / n; k.tube('pintura', [p(i, j * s), p(i + 1, (j + 1) * s)] if j % 2 else [p(i + 1, j * s), p(i, (j + 1) * s)], r * .6, 3, tint)

def correos():
    """Contacto: edificio de Correos en el muelle, buzón amarillo y faro."""
    am = lin('#ffcc1a'); x0, x1, y0, y1 = 36, 48, -124, -106; z0 = .15; cr = lin('#ecdcb4'); hb = 5; H = 9.4
    q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for e in range(4):
        a, b = q[e], q[(e + 1) % 4]; L = math.dist(a, b); m = round(L / 4); s = L / m; P = Plane((a[0], a[1], z0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); ch = K.chart(1)
        for i in range(m): arco((P, s), i * s, 2.3, 3.8, ch, 'estuco', cr, hb, .3); K.quad('vidrio_luz', P, i * s + (s - 2.3) / 2, 0, i * s + (s + 2.3) / 2, 3.8, -.3, tint=(.95, .74, .45), uv=[(0, 0), (1, 0), (1, 1), (0, 1)], d=.6)
        muro(a, b, z0 + hb, z0 + H, 'estuco', cr, (rejilla(L, 1.2, 3.6, 1.0), [(1.1, 2.0)]), lambda P, a, b, w, hh, i, j: ventana(P, a, b, w, hh, .26, '#7a2f22', 1, True, True, 'estuco', cr)); P2 = Plane((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); caja(P2, 0, hb, L, .3, .22, 'hormigon', (1.15, 1.12, 1.05)); caja(P2, 0, z0 + H - .1, L, .35, .4, 'hormigon', (1.15, 1.12, 1.05))
    tejas(q, z0 + H + .25); W = Plane((x0, y1, z0), (0, -1, 0), (0, 0, 1)); 
    for Q, m in ((W, 9), (Plane((x0, y0, z0), (1, 0, 0), (0, 0, 1)), 6)):  # cartela azul con las letras en amarillo
        q = [(m - 3.7, 8.02), (m + 3.7, 8.02), (m + 3.7, 9.48), (m - 3.7, 9.48)]; A.face('toldo', [Q.p(a, b, .42) for a, b in q], [(0, 0)] * 4, tint=lin('#16265c'))
        for i in range(4): (a, b), (c, d) = q[i], q[(i + 1) % 4]; A.face('toldo', [Q.p(c, d, .42), Q.p(a, b, .42), Q.p(a, b, 0), Q.p(c, d, 0)], [(0, 0)] * 4, tint=lin('#16265c'))
        rotulo('CORREOS', Q, m, 8.75, .92, 'emisor', lin('#ffd23a'), ext=.05, sep=.46)
    # buzón español, a escala de monumento
    bx, by = 27.5, -122; am2 = lin('#f6c400'); A.lathe('buzon', (bx, by, .15), [(1.5, 0), (1.5, .5), (1.3, .6), (1.3, 5.0), (1.52, 5.05), (1.52, 5.5), (1.35, 5.9), (.9, 6.35), (.35, 6.55), (0, 6.6)], 36, am2); K.lathe('piedra', (bx, by, .1), [(2.4, 0), (2.4, .3), (0, .3)], 28)
    P = Plane((bx, by, .15), (1, 0, 0), (0, 0, 1)); s = 12
    for a0, a1, z, hh, c in ((-.75, .75, 3.9, .32, '#14161c'), (-.8, .8, 1.5, 1.7, '#e0b000')):
        for i in range(s): t0, t1 = [-math.pi / 2 + a0 + (a1 - a0) * (i + k) / s for k in (0, 1)]; R = 1.32; A.face('pintura', [(bx + math.cos(t) * R, by + math.sin(t) * R, z + v) for t, v in ((t0, 0), (t1, 0), (t1, hh), (t0, hh))], [(0, 0)] * 4, tint=lin(c))
    LUCES.append((bx, by - 3, 3, 260, '#ffe6b0')); LUCES.append((33, -115, 4, 420, '#ffdca8'))
    # espigón y faro
    from shapely.geometry import LineString as LS
    e = LS(spline([(40, -126), (46, -131), (62, -139), (80, -143), (98, -141), (110, -134), (116, -130)], 6)).buffer(3.2)
    for p in geoms(e): r = rings(p)[0]; K.prism('piedra', r, -4, .1, d=.7, cap=False); K.poly('hormigon', [r], .1, (.95, .94, .9), d=.8)
    r = random.Random(2)
    for i in range(130): t = r.random(); s_ = e.exterior.interpolate(t, True); K.box('piedra', (s_.x + r.uniform(-1.6, 1.6), s_.y + r.uniform(-1.6, 1.6), -2.6 + r.random() * .9), (r.uniform(1, 2.2), r.uniform(1, 2), r.uniform(.8, 1.6)), r.random() * 3, tuple([r.uniform(.8, 1.05)] * 3), d=.4)
    fx, fy = 106, -136.5; bl, ro = lin('#f4f1ea'), lin('#c8352b'); K.lathe('hormigon', (fx, fy, .1), [(3.6, 0), (3.6, .7), (0, .7)], 28); N = 6; hh = 18
    for i in range(N): t0, t1 = i / N, (i + 1) / N; K.lathe('estuco', (fx, fy, .8), [(2.2 - .85 * t0, hh * t0), (2.2 - .85 * t1, hh * t1)], 28, ro if i % 2 else bl)
    K.lathe('hormigon', (fx, fy, .8), [(1.35, hh), (2.0, hh + .4), (2.0, hh + .6), (0, hh + .6)], 28); K.lathe('vidrio_luz', (fx, fy, .8), [(.95, hh + .6), (.95, hh + 2.7)], 12, (1, .85, .55), smooth=False); K.lathe('pintura', (fx, fy, .8), [(1.2, hh + 2.7), (1.2, hh + 2.9), (.5, hh + 3.8), (0, hh + 4.1)], 24, ro); A.tube('metal', [(fx + math.cos(a) * 1.9, fy + math.sin(a) * 1.9, hh + 2.4) for a in (math.tau * i / 24 for i in range(25))], .035, 4, lin('#e8e8e8')); [A.tube('metal', [(fx + math.cos(a) * 1.9, fy + math.sin(a) * 1.9, hh + 1.4), (fx + math.cos(a) * 1.9, fy + math.sin(a) * 1.9, hh + 2.4)], .025, 3, lin('#e8e8e8')) for a in (math.tau * i / 14 for i in range(14))]
    return (fx, fy, .8 + hh + 1.7)

def torre_telecom():
    """La torre de comunicaciones del cerro: la parte de Telecomunicación de la carrera."""
    x, y = CX, CY; z = cerro(x, y) - .6; K.lathe('hormigon', (x, y, z), [(6, 0), (6, 1.3), (0, 1.3)], 32, (1.05, 1.04, 1.02)); K.lathe('hormigon', (x, y, z), [(2.6, 1.2), (1.75, 14), (1.45, 34), (1.4, 48)], 28, (1.12, 1.1, 1.06))
    K.lathe('hormigon', (x, y, z), [(1.5, 38), (3.4, 40.2), (5.6, 41.2), (5.9, 41.6)], 40, (1.15, 1.13, 1.1)); K.lathe('vidrio_luz', (x, y, z), [(5.7, 41.6), (6.0, 43.8)], 40, (.9, .76, .5), smooth=False, uvs=.6); K.lathe('hormigon', (x, y, z), [(6.1, 43.8), (6.1, 44.3), (4.6, 45.1), (4.6, 46)], 40, (1.15, 1.13, 1.1)); K.lathe('vidrio', (x, y, z), [(4.5, 46), (4.3, 47.6)], 32, VID, smooth=False); K.lathe('hormigon', (x, y, z), [(4.5, 47.6), (4.4, 48.1), (0, 48.6)], 32, (1.15, 1.13, 1.1))
    seg = [(1.1, 48.4, 54), (.8, 54, 60), (.55, 60, 66), (.35, 66, 72)]
    for i, (r, a, b) in enumerate(seg): K.lathe('pintura', (x, y, z), [(r, a), (r, b)], 14, lin('#d6362b') if i % 2 == 0 else lin('#f3f1ec'))
    A.tube('metal', [(x, y, z + 72), (x, y, z + 77)], .08, 6, lin('#d0d4d6')); A.sphere('baliza', (x, y, z + 77.1), .35, 8, 6, lin('#ff3b2a')); [A.sphere('baliza', (x + math.cos(a) * 6.2, y + math.sin(a) * 6.2, z + 44), .22, 8, 6, lin('#ff3b2a')) for a in (0, 2.09, 4.19)]
    for i in range(7):
        a = math.tau * i / 7 + .2; zz = z + (50 + (i % 3) * 2.6); o = Vector((x + math.cos(a) * 1.5, y + math.sin(a) * 1.5, zz)); d = Vector((math.cos(a), math.sin(a), 0)); u = Vector((-math.sin(a), math.cos(a), 0)); up = Vector((0, 0, 1)); R = .85; s = 16; c = o - d * .05
        for k in range(s):
            t0, t1 = math.tau * k / s, math.tau * (k + 1) / s; e0, e1 = [o + d * .38 + (u * math.cos(t) + up * math.sin(t)) * R for t in (t0, t1)]
            for q in ([c, e0, e1], [c, e1, e0]): A.face('pintura', q, [(0, 0)] * 3, tint=lin('#e6e8e8'))
        A.tube('metal', [(x, y, zz), tuple(o)], .08, 5, lin('#a0a5a8'))
    K.box('estuco', (x + 9.5, y - 5, cerro(x + 9.5, y - 5) - .8), (7, 4.5, 4.4), .3, lin('#e6e0d2'), top='grava'); LUCES.append((x, y - 9, z + 6, 500, '#ffe0b0')); return z + 78

def noria_base():
    x, y, R = -112, -58, 13; w = lin('#eef0f0')
    for sy in (-1, 1):
        for sx in (-1, 1): A.tube('pintura', [(x + sx * 7, y + sy * 4, .1), (x, y + sy * 1.6, R + 3.2)], .3, 7, w, .2)
    A.tube('pintura', [(x, y - 1.9, R + 3.2), (x, y + 1.9, R + 3.2)], .5, 10, lin('#c9cdd0'), cap=True); K.box('madera', (x, y, .1), (12, 7, .5), 0); LUCES.append((x, y - 6, 6, 500, '#ffd0e8')); return (x, y, R + 3.2, R)

# =====================================================================
# RELLENO: viviendas, plaza, puerto, arbolado, tráfico y gente
# =====================================================================
PAL = ['#d9b98a', '#d8a68c', '#e6dcc6', '#cfa27a', '#e2cfa8', '#c98f74', '#dfe0da', '#c7b8a0', '#e4c7a4']
def ciudad_resto():
    B = [  # cx, cy, ancho, fondo, plantas, material, tejado
        (-82.5, -34, 14, 17, 4, 'estuco', 1), (-66, -36, 15, 13, 5, 'ladrillo_claro', 0), (-49, -34, 14, 17, 4, 'estuco', 1), (-82.5, -14, 14, 16, 5, 'ladrillo', 0), (-49, -14, 14, 16, 4, 'estuco', 0), (-65.5, -12, 15, 12, 3, 'estuco', 1),
        (-80, 75, 16, 13, 4, 'estuco', 1), (-61, 75, 15, 13, 5, 'ladrillo', 0), (-43, 76, 14, 14, 4, 'estuco', 1), (-82, 96, 14, 14, 3, 'estuco', 1), (-62, 97, 16, 14, 4, 'ladrillo_claro', 0), (-42, 99, 14, 14, 3, 'estuco', 1),
        (46, 76, 14, 14, 5, 'ladrillo_claro', 0), (63, 75, 14, 12, 4, 'estuco', 1), (80, 76, 14, 14, 5, 'estuco', 0), (50, 98, 15, 13, 3, 'estuco', 1), (69, 97, 14, 14, 4, 'ladrillo', 0), (88, 95, 14, 13, 3, 'estuco', 1), (99, 76, 14, 14, 4, 'estuco', 1),
        (113, 61, 13, 14, 4, 'ladrillo', 0), (132, 63, 14, 14, 3, 'estuco', 1), (118, 82, 14, 13, 3, 'estuco', 1),
        (53, -70, 15, 11, 2, 'estuco', 1), (72, -70, 15, 11, 3, 'ladrillo_claro', 0), (91, -70, 14, 11, 2, 'estuco', 1), (-20, -70, 15, 11, 2, 'estuco', 1), (-1, -70, 15, 11, 3, 'estuco', 0), (17, -70, 13, 11, 2, 'ladrillo', 1), (-41, -70, 15, 11, 3, 'ladrillo_claro', 1)]
    for i, (x, y, w, d, n, m, t) in enumerate(B): bloque(rect(x, y, w, d), n, m, lin(PAL[i % len(PAL)]) if m == 'estuco' else (1, 1, 1), bool(t), rnd.uniform(.35, .85), .22)
    # plaza: fuente, quiosco, bancos y arbolado
    fx, fy = 1, -24.5; K.lathe('piedra', (fx, fy, .15), [(4.6, 0), (4.6, .55), (4.75, .6), (4.75, .75), (4.2, .75), (4.2, .3)], 36, (1.25, 1.22, 1.15)); K.lathe('piedra', (fx, fy, .15), [(.6, .1), (.45, 1.6), (.7, 1.9), (2.0, 2.3), (2.1, 2.5), (1.8, 2.45), (.4, 2.2), (.3, 3.0), (.55, 3.2), (.9, 3.45), (.8, 3.5), (0, 3.4)], 28, (1.3, 1.27, 1.2)); LUCES.append((fx, fy, 1.4, 300, '#bfe0ff'))
    for x, y in ((-17, -37), (-10, -39), (-17, -30), (-10, -31.5), (12, -39), (19, -37), (12, -32), (19.5, -30), (-17, -18), (-10, -17), (-17, -11), (-10, -10), (12, -17), (19, -18), (12, -10), (19, -11)): put('frondoso' if (x + y) % 3 else 'frondoso2', x, y, .15, s=rnd.uniform(.85, 1.15))
    for a in range(8): t = math.tau * a / 8 + .4; put('banco', fx + math.cos(t) * 8.4, fy + math.sin(t) * 8.4, .15, t + math.pi / 2)
    K.lathe('pintura', (15.5, -24.5, .15), [(1.6, 0), (1.6, 1.1)], 8, lin('#245a48'), smooth=False); K.lathe('vidrio_luz', (15.5, -24.5, .15), [(1.5, 1.1), (1.5, 2.5)], 8, (.95, .75, .5), smooth=False); K.lathe('pintura', (15.5, -24.5, .15), [(2.3, 2.5), (2.3, 2.65), (.5, 3.5), (0, 3.9)], 8, lin('#245a48'), smooth=False)
    # pantalanes y barcos
    for x in (-46, -24, -2):
        K.box('madera', (x, -109, -1.0), (2.2, 28, .35), 0, d=.8); [K.lathe('madera', (x + sx * 1.3, -97 - k * 6, -4), [(.17, 0), (.17, 4.6)], 7, (.6, .55, .5), d=.4) for sx in (-1, 1) for k in range(5)]
        for k in range(5):
            for sx in (-1, 1):
                if rnd.random() < .82: put('velero', x + sx * 6.2, -98.5 - k * 5.2, -1.9, (0 if sx > 0 else math.pi) + rnd.uniform(-.04, .04), rnd.uniform(.85, 1.1))
        K.face('madera', [(x - 1, -93.9, .15), (x - 1, -96.5, -.62), (x + 1, -96.5, -.62), (x + 1, -93.9, .15)])
    # paseo marítimo y resto de árboles
    for i in range(27):
        x = -56 + i * 5.8
        if abs(x - 34) > 9: put('palmera', x, -86.4, .15, s=rnd.uniform(.8, 1.05))
        if i % 2 == 0 and abs(x - 34) > 10: put('banco', x + 2.9, -88.6, .15, math.pi)
    for x0, n, t in ((-46, 4, 'terraza'), (-24, 4, 'terraza2'), (-4, 4, 'terraza'), (13, 3, 'terraza2'), (48, 4, 'terraza2'), (67, 4, 'terraza'), (87, 4, 'terraza2')):
        for i in range(n):
            for j in range(2): put(t, x0 + i * 3.7, -78.6 - j * 3.3, .15, rnd.random(), 1)
    for x, y in ((9, -36), (12.5, -36.6), (15.7, -35.6), (16.5, -12.5), (13.2, -12.8)): put('terraza', x, y, .15)
    for i in range(12): put('arbusto', -56 + i * 6 + rnd.random(), -84.8, .15, s=1.4)
    libre = lambda x, y: not ACERA.buffer(1).contains(Point(x, y)) and ISLA.buffer(-3).contains(Point(x, y))
    for _ in range(150):
        a, r = rnd.random() * math.tau, CR * rnd.uniform(.32, 1.05); x, y = CX + math.cos(a) * r * 1.12, CY + math.sin(a) * r
        if libre(x, y): put(rnd.choice(('pino', 'pino', 'cipres', 'frondoso2', 'arbusto')), x, y, cerro(x, y) - .1, s=rnd.uniform(.65, 1.05))
    for _ in range(70):
        x, y = rnd.uniform(104, 154), rnd.uniform(-76, -10)
        if libre(x, y) and math.hypot(x - 129, y + 42) > 12: put(rnd.choice(('frondoso', 'frondoso2', 'pino', 'arbusto', 'cipres')), x, y, .15, s=rnd.uniform(.7, 1.1))
    for _ in range(46):
        x, y = rnd.uniform(-60, 44), rnd.uniform(110, 119)
        if libre(x, y): put(rnd.choice(('pino', 'cipres', 'frondoso2')), x, y, .15, s=rnd.uniform(.7, 1))
    for x, y in ((-115, -90), (-112, -66.5), (-104, -65), (-96, -65), (-86, -65), (-77, -65), (-70, -91), (-60, -66), (-56, -78)): put('pino' if x < -100 else 'frondoso', x, y, .15, s=.8)
    # arbolado de alineación, farolas, coches aparcados
    an = LineString(list(anillo(0, 16).exterior.coords)); ejes = [an] + EJES; cruz = [(-32, -52), (-32, 3), (-32, 58), (34, -52), (34, 3), (34, 58), (-98, 3), (98, 3), (34, -96), (-120, 3), (128, 3)]; colc = ['#c9ccd0', '#17191d', '#8a1f24', '#e9eaea', '#23406b', '#5c646b', '#e9eaea', '#3f5b48', '#b7793a']
    for l in ejes:
        s = 5
        while s < l.length - 4:
            p, q = l.interpolate(s), l.interpolate(s + .5); dx, dy = (q.x - p.x) * 2, (q.y - p.y) * 2; k = int(s / 7)
            for sd in (-1, 1):
                nx, ny = -dy * sd, dx * sd; x, y = p.x + nx * 6.4, p.y + ny * 6.4; near = any(math.hypot(p.x - a, p.y - b) < 13.5 for a, b in cruz)
                if near or not ISLA.buffer(-2).contains(Point(x, y)): continue
                if k % 3 == (0 if sd > 0 else 1): put('farola', x, y, .15, math.atan2(-ny, -nx)); LUCES.append((x - nx * 1.25, y - ny * 1.25, 6, 120, '#ffcf96'))
                elif not (p.x == 34 and p.y < -60): put('frondoso' if k % 2 else 'frondoso2', x + rnd.uniform(-.2, .2), y, .1, s=rnd.uniform(.62, .84))
                if rnd.random() < .34 and l is not EJES[1]: put('coche' if rnd.random() < .85 else 'furgon', p.x + nx * 4.05 + dx * 2, p.y + ny * 4.05 + dy * 2, 0, math.atan2(dy, dx) + (0 if sd < 0 else math.pi), 1, rnd.choice(colc))
            s += 7
    # gente paseando
    ropa = ['#e64d8b', '#ffcf4a', '#3a6ad8', '#f3f1ea', '#2fb8a0', '#c8352b', '#5b6b8c', '#141a3a', '#e08a3a', '#8fae6a']
    zonas = [((-22, 24), (-40, -8), 26), ((-58, 12), (-92.5, -85), 22), ((52, 96), (-92.5, -85), 12), ((-20, 22), (66, 69), 16), ((-74, -56), (14, 36), 14), ((20, 48), (-128, -106), 9), ((-150, -106), (-18, 10), 14), ((104, 124), (-60, -20), 8), ((-140, -118), (-94, -84), 8), ((-104, -76), (-86, -70), 10), ((-24, 12), (11, 18), 10)]
    bl = unary_union([Polygon(rect(x, y, w + 1, d + 1)) for x, y, w, d, *_ in B] + [Point(1, -24.5).buffer(5.4), sbox(35, -125, 49, -105), Point(27.5, -122).buffer(2.6)])
    for (xa, xb), (ya, yb), n in zonas:
        for _ in range(n):
            x, y = rnd.uniform(xa, xb), rnd.uniform(ya, yb)
            if not bl.contains(Point(x, y)) and not CALZ.contains(Point(x, y)): put(rnd.choice(('persona', 'persona2')), x, y, .15, None, rnd.uniform(.94, 1.06), rnd.choice(ropa))
    for l in (EJES[0], EJES[2], an):
        for _ in range(16):
            s = rnd.random() * l.length; p, q = l.interpolate(s), l.interpolate(min(l.length, s + .4)); d = math.hypot(q.x - p.x, q.y - p.y) or 1; sd = rnd.choice((-1, 1)); nx, ny = -(q.y - p.y) / d * sd, (q.x - p.x) / d * sd; x, y = p.x + nx * 7.4, p.y + ny * 7.4
            if not CALZ.contains(Point(x, y)): put(rnd.choice(('persona', 'persona2')), x, y, .15, math.atan2(q.y - p.y, q.x - p.x) + rnd.choice((0, math.pi)) + math.pi / 2, 1, rnd.choice(ropa))
    # parque del globo: anclaje y rótulo
    K.lathe('madera', (129, -42, .15), [(5, 0), (5, .4), (0, .4)], 32, d=.8); K.box('hormigon', (129, -50.5, .15), (12, .6, 2.1), 0, (1.15, 1.13, 1.1)); rotulo('next-hop', Plane((123, -50.8, .15), (1, 0, 0), (0, 0, 1)), 6, 1.05, 1.05, 'emisor', lin('#141a3a'))

TRABAJO = '.'
def construir(trabajo):
    global TRABAJO; TRABAJO = trabajo; info = {}
    info['playa'] = None; hacer_suelo(); info['ttd'] = torre_ttd(); torre_ey(); uc3m(); singapur(); arena(); lab(); hobbies(); info['grua'] = obra(); info['faro'] = correos(); info['torre'] = torre_telecom(); info['noria'] = noria_base(); ciudad_resto(); return info
