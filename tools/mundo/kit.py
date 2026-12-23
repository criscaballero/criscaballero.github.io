"""Pequeño kit de modelado: acumula caras por material, con UV de textura (en metros)
y UV de lightmap por 'cartas' que luego se empaquetan en un atlas."""
import math, random
import numpy as np
from mathutils import Vector, geometry

TILE = dict(ladrillo=2, ladrillo_claro=2, hormigon=4, estuco=4, asfalto=6, acera=3, plaza=4, cesped=6, tierra=5,
            arena=5, grava=3, teja=2, madera=2, chapa=2, piedra=3)

def lin(h):
    if not isinstance(h, str): return tuple(h)
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)

class Chart:
    __slots__ = ('lo', 'hi', 'd', 'atlas', 'x', 'y', 'w', 'h')
    def __init__(s, atlas, d): s.lo = [1e9, 1e9]; s.hi = [-1e9, -1e9]; s.d = d; s.atlas = atlas
    def add(s, a, b):
        s.lo[0] = min(s.lo[0], a); s.lo[1] = min(s.lo[1], b); s.hi[0] = max(s.hi[0], a); s.hi[1] = max(s.hi[1], b)

class Plane:
    """Plano local: u a lo largo, v hacia arriba, n hacia fuera."""
    def __init__(s, o, u, v): s.o = Vector(o); s.u = Vector(u).normalized(); s.v = Vector(v).normalized(); s.n = s.u.cross(s.v)
    def p(s, a, b, c=0): return s.o + s.u * a + s.v * b + s.n * c

class Kit:
    def __init__(s, lit=True): s.f = {}; s.charts = []; s.lit = lit; s.density = 1
    def chart(s, d=1, atlas='edif'):
        c = Chart(atlas, d * s.density); s.charts.append(c); return c
    # --- caras ---
    def face(s, mat, pts, uv=None, lm=None, nrm=None, tint=(1, 1, 1), atlas='edif', col=None):
        if s.lit and lm is None:
            c = s.chart(1, atlas); o = Vector(pts[0]); e = Vector(pts[1]) - o
            n = geometry.normal([Vector(q) for q in pts]) if len(pts) > 2 else Vector((0, 0, 1))
            e = e.normalized(); g = n.cross(e); lm = (c, [((Vector(q) - o).dot(e), (Vector(q) - o).dot(g)) for q in pts])
        if lm:
            for a, b in lm[1]: lm[0].add(a, b)
        if uv is None:
            n = geometry.normal([Vector(q) for q in pts])
            if abs(n.z) > .7: uv = [(q[0], q[1]) for q in pts]
            elif abs(n.x) > abs(n.y): uv = [(q[1], q[2]) for q in pts]
            else: uv = [(q[0], q[2]) for q in pts]
        t = TILE.get(mat); uv = [(a / t, b / t) for a, b in uv] if t else uv
        s.f.setdefault((atlas if s.lit else '', mat), []).append((pts, uv, lm, nrm, col or [tint] * len(pts)))
    def quad(s, mat, P, a0, b0, a1, b1, c=0, ch=None, tint=(1, 1, 1), uv=None, tilt=None, d=1):
        ch = ch or (s.chart(d) if s.lit else None)
        q = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        n = None
        if tilt: m = (P.n + P.u * tilt[0] + P.v * tilt[1]).normalized(); n = [m] * 4
        s.face(mat, [P.p(a, b, c) for a, b in q], uv or [(a, b) for a, b in q], (ch, q) if ch else None, n, tint)
    def box(s, mat, c, size, rot=0, tint=(1, 1, 1), bottom=False, top=None, topt=None, d=.6):
        """Caja apoyada en z=c[2]."""
        x, y, z = c; sx, sy, sz = size[0] / 2, size[1] / 2, size[2]; ca, sa = math.cos(rot), math.sin(rot)
        q = [(x + a * ca - b * sa, y + a * sa + b * ca) for a, b in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))]
        s.prism(mat, q, z, z + sz, tint, top or mat, topt or tint, bottom, d)
    def prism(s, mat, q, z0, z1, tint=(1, 1, 1), top=None, topt=None, bottom=False, d=1, cap=True):
        n = len(q)
        for i in range(n):
            a, b = q[i], q[(i + 1) % n]; L = math.dist(a, b)
            if L < 1e-4: continue
            P = Plane((a[0], a[1], z0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, 1)); s.quad(mat, P, 0, 0, L, z1 - z0, tint=tint, d=d)
        if cap: s.poly(top or mat, [q], z1, topt or tint, d=d)
        if bottom: s.poly(mat, [q], z0, tint, flip=True, d=d)
    def poly(s, mat, rings, z=0, tint=(1, 1, 1), flip=False, d=1, atlas='edif', ch=None, zf=None):
        """Polígono plano con agujeros. rings[0] exterior."""
        rings = [[(p[0], p[1]) for p in r] for r in rings]
        flat = [p for r in rings for p in r]
        tris = geometry.tessellate_polygon([[Vector((p[0], p[1], 0)) for p in r] for r in rings])
        ch = ch or (s.chart(d, atlas) if s.lit else None)
        for t in tris:
            q = [flat[i] for i in t]; ar = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])
            if abs(ar) < 1e-6: continue
            if (ar < 0) != flip: q = q[::-1]
            s.face(mat, [(p[0], p[1], zf(p) if zf else z) for p in q], [(p[0], p[1]) for p in q], (ch, q) if ch else None, None, tint, atlas)
    def lathe(s, mat, c, prof, seg=24, tint=(1, 1, 1), sx=1, sy=1, smooth=True, a0=0, a1=math.tau, d=.8, sup=2, rot=0, colf=None, uvs=1, skew=None):
        """Revolución de un perfil [(r,z)...] de abajo a arriba. sup = exponente de superelipse."""
        def ring(a):
            ca, sa = math.cos(a), math.sin(a)
            if sup != 2: k = (abs(ca) ** sup + abs(sa) ** sup) ** (-1 / sup); ca *= k; sa *= k
            x, y = ca * sx, sa * sy; cr, sr = math.cos(rot), math.sin(rot); return x * cr - y * sr, x * sr + y * cr
        R = max(p[0] for p in prof); ch = s.chart(d) if s.lit else None
        ls = [0]
        for i in range(1, len(prof)): ls.append(ls[-1] + math.dist(prof[i - 1], prof[i]))
        dirs = [ring(a0 + (a1 - a0) * i / seg) for i in range(seg + 1)]
        def pn(i, k):
            r, z = prof[i]; dx, dy = dirs[k]; dzx = skew(z) if skew else (0, 0)
            return Vector((c[0] + dx * r + dzx[0], c[1] + dy * r + dzx[1], c[2] + z))
        for i in range(len(prof) - 1):
            dr, dz = prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]; L = math.hypot(dr, dz)
            if L < 1e-5: continue
            for k in range(seg):
                pts = [pn(i, k), pn(i, k + 1), pn(i + 1, k + 1), pn(i + 1, k)]
                w = (a1 - a0) * R * max(sx, sy) / seg; loc = [(k * w, ls[i]), ((k + 1) * w, ls[i]), ((k + 1) * w, ls[i + 1]), (k * w, ls[i + 1])]
                nn = None
                if smooth:
                    nn = []
                    for kk in (k, k + 1, k + 1, k):
                        dx, dy = dirs[kk]; m = Vector((dx / max(sx, .01) ** 2 * dz, dy / max(sy, .01) ** 2 * dz, -dr * 1.0)); nn.append(m.normalized() if m.length else Vector((0, 0, 1)))
                keep = [0, 1, 2, 3]
                if prof[i][0] < 1e-4: keep = [0, 2, 3]
                if prof[i + 1][0] < 1e-4: keep = [0, 1, 2]
                t = colf(i, k) if colf else tint
                uvq = [(0, 0), (1, 0), (1, 1), (0, 1)] if mat.startswith('vidrio') else [(a * uvs, b * uvs) for a, b in loc]
                s.face(mat, [pts[j] for j in keep], [uvq[j] for j in keep], (ch, [loc[j] for j in keep]) if ch else None, [nn[j] for j in keep] if nn else None, t)
    def tube(s, mat, path, r, seg=5, tint=(1, 1, 1), r1=None, cap=False):
        path = [Vector(p) for p in path]; n = len(path); rings = []; ref = Vector((0, 0, 1))
        for i, p in enumerate(path):
            t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
            u = t.cross(ref if abs(t.dot(ref)) < .95 else Vector((1, 0, 0))).normalized(); v = t.cross(u)
            rr = r if r1 is None else r + (r1 - r) * i / (n - 1)
            rings.append([(p + (u * math.cos(a) + v * math.sin(a)) * rr, u * math.cos(a) + v * math.sin(a)) for a in (math.tau * k / seg for k in range(seg))])
        ch = s.chart(.3) if s.lit else None
        for i in range(n - 1):
            for k in range(seg):
                q = [rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % seg], rings[i][(k + 1) % seg]]
                loc = [(k * r, i), (k * r, i + 1), ((k + 1) * r, i + 1), ((k + 1) * r, i)]
                nr = geometry.normal([a[0] for a in q])
                if nr.dot(q[0][1]) < 0: q = q[::-1]; loc = loc[::-1]
                s.face(mat, [a[0] for a in q], loc, (ch, loc) if ch else None, [a[1] for a in q], tint)
        if cap:
            for ring, sg in ((rings[0], -1), (rings[-1], 1)):
                q = [a[0] for a in ring]; t = (path[1] - path[0]) if sg < 0 else (path[-1] - path[-2])
                if geometry.normal(q).dot(t) * sg < 0: q = q[::-1]
                s.face(mat, q, tint=tint) if s.lit else s.face(mat, q, [(0, 0)] * len(q), tint=tint)
    def sphere(s, mat, c, r, seg=10, rings=6, tint=(1, 1, 1), sz=1):
        s.lathe(mat, (c[0], c[1], c[2]), [(r * math.sin(math.pi * i / rings), -r * sz * math.cos(math.pi * i / rings)) for i in range(rings + 1)], seg, tint)

def pack(charts, size, atlas, pad=1.0, dens=None):
    """Empaqueta en estantes; busca la densidad máxima (px/m) que cabe."""
    cs = [c for c in charts if c.atlas == atlas and c.hi[0] > -1e8]
    def attempt(D):
        r = []
        for c in cs:
            k = D * c.d; r.append((max(2, math.ceil((c.hi[1] - c.lo[1]) * k) + 1), max(2, math.ceil((c.hi[0] - c.lo[0]) * k) + 1), c))
        rot = [(h, w, c) for h, w, c in r]; rot.sort(key=lambda t: (-t[0], -t[1])); x = y = pad; sh = 0; out = []
        for h, w, c in rot:
            if w + 2 * pad > size: return None
            if x + w + pad > size: x = pad; y += sh + pad * 1; sh = 0
            if y + h + pad > size: return None
            out.append((c, x, y, w, h)); x += w + pad; sh = max(sh, h)
        return out
    lo, hi = .1, 60
    for _ in range(26):
        m = (lo + hi) / 2
        if attempt(m): lo = m
        else: hi = m
    if dens: lo = min(lo, dens)
    for c, x, y, w, h in attempt(lo): c.x, c.y, c.w, c.h = x / size, y / size, w / size, h / size
    return lo, len(cs)
