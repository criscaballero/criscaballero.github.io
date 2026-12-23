"""Exporta la geometría a GLB (sin comprimir), la luz por instancia, el mapa de alturas y el de costa.
Uso: python exportar.py <trabajo>. Después, empaquetar.sh comprime y copia a assets/."""
import sys, os, json, struct, math, time
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import luz
T = os.path.abspath(sys.argv[1]); t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.join(T, 'mundo.blend')); D = json.load(open(T + '/datos.json')); C = bpy.data.collections
RM = dict(pintura=(.5, 0), ropa=(2.85, 0), carroceria=(2.28, .1), metal=(.38, .85), oro=(.2, 1), vidrio=(.06, .5), vidrio_luz=(.08, .3), toldo=(.95, 0), globo=(.6, 0), vela=(.8, 0), ala=(.8, 0), buzon=(.3, 0), madera=(.8, 0), hormigon=(.85, 0),
          luz_calle=(.5, 2), faro=(.4, 2), piloto=(.4, 2), emisor=(.5, 4), superarbol=(.45, 6), emisor_arena=(.5, 8), baliza=(.4, 8))
# ---------- BVH de lo estático para saber qué está a la sombra ----------
V, F = [], []
for c in ('estatico', 'detalle'):
    for o in C[c].objects:
        me = o.data; n = len(V); a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); V += [tuple(v) for v in a.reshape(-1, 3)]; F += [tuple(i + n for i in p.vertices) for p in me.polygons]
B = BVHTree.FromPolygons(V, F); print('bvh', round(time.time() - t0, 1))
SOL = [luz.dirsol('dia'), luz.dirsol('atardecer')]; rng = np.random.default_rng(1); HEM = []
while len(HEM) < 14:
    v = Vector(rng.normal(size=3)); v.normalize()
    if v.z > .12: HEM.append(v)
LU = [(Vector(l[:3]), l[3]) for l in D['luces']]
def luzpt(p, n=None, r=.25, m=14):
    p = Vector(p); s = [0 if B.ray_cast(p + d * r, d, 400)[0] else 1 for d in SOL]; ao = 0; w = 0
    for v in HEM[:m]:
        k = max(.15, v.dot(n)) if n else 1; w += k; ao += k * (0 if B.ray_cast(p + v * r, v, 40)[0] else 1)
    ln = 0
    for q, e in LU:
        d = (q - p).length_squared
        if d < 900: ln += e / (4 * math.pi * math.pi) / (d + .6)
    return s[0], s[1], .25 + .75 * ao / w, min(1, ln / 6)
# ---------- GLB mínimo ----------
class GLB:
    def __init__(s): s.bin = bytearray(); s.acc = []; s.bv = []; s.mesh = []; s.node = []; s.mat = []; s.mi = {}
    def add(s, a, tipo, target, norm=False):
        while len(s.bin) % 4: s.bin += b'\0'
        ct = {np.float32: 5126, np.uint32: 5125, np.uint8: 5121}[a.dtype.type]; s.bv.append(dict(buffer=0, byteOffset=len(s.bin), byteLength=a.nbytes, target=target)); s.bin += a.tobytes(); d = dict(bufferView=len(s.bv) - 1, componentType=ct, count=len(a), type=tipo)
        if norm: d['normalized'] = True
        if tipo == 'VEC3' and ct == 5126: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        s.acc.append(d); return len(s.acc) - 1
    def malla(s, nombre, mat, d):
        """d: pos, nor, uvs[lista], col"""
        n = len(d['pos']); fl = [np.round(d['pos'], 3), np.round(d['nor'], 2)] + [np.round(u, 4) for u in d['uvs']] + [np.round(d['col'] * 255)]; key = np.concatenate(fl, 1).astype(np.float32); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); p = d['pos'][ix]; no = d['nor'][ix]
        conv = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype(np.float32); at = dict(POSITION=s.add(conv(p), 'VEC3', 34962), NORMAL=s.add(conv(no), 'VEC3', 34962))
        for i, u in enumerate(d['uvs']): u = u[ix].astype(np.float32); u = np.stack([u[:, 0], 1 - u[:, 1] if d.get('flip', True) else u[:, 1]], 1); at[f'TEXCOORD_{i}'] = s.add(u.astype(np.float32), 'VEC2', 34962)
        c = np.ones((len(ix), 4), np.uint8) * 255; c[:, :3] = np.round(d['col'][ix] * 255); at['COLOR_0'] = s.add(c, 'VEC4', 34962, True)
        if mat not in s.mi: s.mi[mat] = len(s.mat); s.mat.append(dict(name=mat))
        s.mesh.append(dict(name=nombre, primitives=[dict(attributes=at, indices=s.add(inv.reshape(-1).astype(np.uint32), 'SCALAR', 34963), material=s.mi[mat])])); s.node.append(dict(name=nombre, mesh=len(s.mesh) - 1)); return len(ix)
    def save(s, f):
        j = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(s.node))))], nodes=s.node, meshes=s.mesh, materials=s.mat, accessors=s.acc, bufferViews=s.bv, buffers=[dict(byteLength=len(s.bin))])).encode(); j += b' ' * (-len(j) % 4); b = bytes(s.bin) + b'\0' * (-len(s.bin) % 4)
        open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(b), 0x4E4942) + b)
def leer(me):
    """Triángulos por esquina: posición, normal, uvs, color (en raíz para no perder tonos oscuros)."""
    me.calc_loop_triangles(); nt = len(me.loop_triangles); lp = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', lp); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); nr = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', nr); d = dict(pos=co.reshape(-1, 3)[vi[lp]], nor=nr.reshape(-1, 3)[lp], uvs=[])
    for u in me.uv_layers: a = np.empty(len(me.loops) * 2, np.float32); u.data.foreach_get('uv', a); d['uvs'].append(a.reshape(-1, 2)[lp])
    c = np.empty(len(me.loops) * 4, np.float32); me.color_attributes['Color'].data.foreach_get('color', c); d['col'] = np.sqrt(np.clip(c.reshape(-1, 4)[lp, :3], 0, 1)); return d
def unir(L): return dict(pos=np.concatenate([d['pos'] for d in L]), nor=np.concatenate([d['nor'] for d in L]), uvs=[np.concatenate(x) for x in zip(*[d['uvs'] for d in L])], col=np.concatenate([d['col'] for d in L]), flip=L[0].get('flip', True))
G = GLB(); tot = 0
for o in C['estatico'].objects:
    d = leer(o.data); m = o.data.materials[0].name; at = o.name.split('_')[1]
    if m not in ('vidrio', 'vidrio_luz', 'pintura', 'metal', 'toldo'):  # uv cerca de cero para no perder precisión
        u = d['uvs'][0].reshape(-1, 3, 2); d['uvs'][0] = (u - np.floor(u.min(1, keepdims=True))).reshape(-1, 2)
    tot += G.malla(f'E|{at}|{m}', m, d)
print('estático', tot, 'vértices', round(time.time() - t0, 1)); L = []; tot = 0
for o in C['detalle'].objects:
    m = o.data.materials[0].name; d = leer(o.data)
    if m.startswith('pantalla'): G.malla(f'X|{m}', m, d); continue
    r, k = RM[m]; n = len(d['pos']); tri = d['pos'].reshape(-1, 3, 3).mean(1); nor = d['nor'].reshape(-1, 3, 3).mean(1); l = np.array([luzpt(p, Vector(q), .3, 6) for p, q in zip(tri, nor)]) if len(tri) < 30000 else np.array([luzpt(p, Vector(q), .3, 4) for p, q in zip(tri, nor)]); vk = np.floor(d['pos'] / 1.5).astype(np.int64); vk = vk @ np.array([1, 4096, 4096 ** 2]) ; uq, iv = np.unique(vk, return_inverse=True); iv = iv.reshape(-1); l3 = np.repeat(l, 3, 0); cnt = np.bincount(iv); l = np.stack([np.bincount(iv, l3[:, c]) / cnt for c in range(4)], 1)[iv]; d['uvs'] = [np.tile([[r, k]], (n, 1)).astype(np.float32), l[:, :2], l[:, 2:]]; d['flip'] = False; L.append(d)
print('detalle', G.malla('D|detalle', 'utileria', unir(L)), round(time.time() - t0, 1))
PR = {}
for c in ('protos', 'moviles'):
    for o in C[c].objects:
        if '.' in o.name: continue
        m = o.data.materials[0].name; PR.setdefault(o.name[2:-len(m) - 1], {})[m] = leer(o.data)
for n, ms in PR.items():
    U = []
    for m, d in ms.items():
        if m == 'hoja': G.malla(f'P|{n}|hoja', 'hoja', d)
        else: r, k = RM[m]; d['uvs'] = [np.tile([[r, k]], (len(d['pos']), 1)).astype(np.float32)]; d['flip'] = False; U.append(d)
    if U: G.malla(f'P|{n}|util', 'utileria', unir(U))
G.save(T + '/mundo.glb'); print('glb', os.path.getsize(T + '/mundo.glb') >> 10, 'KB', round(time.time() - t0, 1))
# ---------- instancias: x,z,-y, giro, escala, sol día, sol tarde, ao, noche, tinte ----------
AL = dict(frondoso=6, frondoso2=5.5, pino=8.5, cipres=5, palmera=8, arbusto=.8, coche=1.6, furgon=2.4, persona=1.8, persona2=1.8, farola=4, banco=.8, velero=2, terraza=2.8, terraza2=2.8); out = {}
for n, L in D['inst'].items():
    R = []
    for x, y, z, r, s, t in L: q = luzpt((x, y, z + AL[n] * s), None, .3); R.append([round(x, 2), round(z, 2), round(-y, 2), round(r, 3), round(s, 3)] + [round(a, 2) for a in q] + ([t] if t else []))
    out[n] = R
# ---------- alturas (choques del dron): 1 m por píxel ----------
x0, x1, y0, y1 = -190, 190, -190, 150; W, H = x1 - x0, y1 - y0; Z = np.zeros((H, W), np.float32) - 2.1; dn = Vector((0, 0, -1))
for j in range(H):
    for i in range(W):
        h = B.ray_cast(Vector((x0 + i + .5, y1 - j - .5, 200)), dn)[0]
        if h: Z[j, i] = max(-2.1, h.z)
Z0 = Z.copy()
for n, rr in (('frondoso', 2.4), ('frondoso2', 2.2), ('pino', 3), ('cipres', .8), ('palmera', 1.8), ('velero', .5)):
    for x, y, z, r, s, t in D['inst'].get(n, []):
        i, j = int(x - x0), int(y1 - y); k = int(math.ceil(rr * s)); hh = z + dict(frondoso=8, frondoso2=7.4, pino=10, cipres=8.6, palmera=8.6, velero=10)[n] * s; sl = np.s_[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1]; Z[sl] = np.maximum(Z[sl], hh)
Image.fromarray(np.clip((nd.maximum_filter(Z, 2) + 3) * 2.5, 0, 255).astype(np.uint8)).save(T + '/alturas.png')
# ---------- mapa para andar y conducir, a 0,5 m por píxel ----------
# R = altura del suelo ((z+4)*10) · G = 128 no se pisa, 64 calzada, 32 macizo · B = sol de día (4 bits altos) y de tarde (4 bajos)
import ciudad; from shapely.prepared import prep; from shapely.geometry import Point as Pt
E = .5; w2, h2 = int(W / E), int(H / E); sue = np.zeros((h2, w2), np.float32) - 4; no = np.ones((h2, w2), bool); cal = np.zeros((h2, w2), bool); lz = np.ones((2, h2, w2), np.float32); up = Vector((0, 0, 1)); HO = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]; caz = prep(ciudad.CALZ); isl = prep(ciudad.ISLA.buffer(6)); pin = isl.contains
for j in range(h2):
    y = y1 - (j + .5) * E
    for i in range(w2):
        x = x0 + (i + .5) * E
        if Z0[j // 2, i // 2] <= -2.05: continue
        b = ciudad.cerro(x, y); h, *_ = B.ray_cast(Vector((x, y, b + 2.05)), dn)
        if h is None or h.z < -1.3: continue
        g = h.z; sue[j, i] = g
        if g > b + .5: continue
        a, n, *_ = B.ray_cast(Vector((x, y, g + .9)), up)
        if a is not None and n.z > .1: continue  # dentro de un edificio
        if any(B.ray_cast(Vector((x, y, g + z)), v, .3)[0] for z in (.55, 1.15) for v in HO): continue
        no[j, i] = False; cal[j, i] = caz.contains(Pt(x, y)); p = Vector((x, y, g + .9))
        for k in (0, 1): lz[k, j, i] = 0 if B.ray_cast(p, SOL[k], 400)[0] else 1
mz = no.copy()  # macizo: paredes y edificios, para que la cámara no los atraviese
def disco(m, x, y, r, v, op=None):
    a, b, k = (x - x0) / E, (y1 - y) / E, int(r / E) + 2; jj, ii = np.mgrid[max(0, int(b) - k):min(h2, int(b) + k + 1), max(0, int(a) - k):min(w2, int(a) + k + 1)]; d = np.hypot(ii + .5 - a, jj + .5 - b) * E <= r; s = m[jj, ii]; m[jj, ii] = np.where(d, v if op is None else op(s, v), s)
for n, r in dict(frondoso=.42, frondoso2=.42, pino=.5, cipres=.6, palmera=.45, farola=.35, terraza=.85, terraza2=.85).items():
    for x, y, z, _, s, _ in D['inst'].get(n, []): disco(no, x, y, r, True)
for x, y, z, r, s, _ in D['inst'].get('banco', []): [disco(no, x + math.cos(r) * k, y + math.sin(r) * k, .36, True) for k in (-.6, -.2, .2, .6)]
for n, (hc, r) in dict(frondoso=(5.6, 2.6), frondoso2=(5.2, 2.3), pino=(9, 3.2), palmera=(8, 1.8)).items():  # sombra de las copas
    for x, y, z, _, s, _ in D['inst'].get(n, []):
        for k in (0, 1):
            d = SOL[k]; q = hc * s / d.z
            if q < 40: disco(lz[k], x - d.x * q, y - d.y * q, r * s, .35, np.minimum)
lab, _ = nd.label(~no); no |= lab != lab[int((y1 + 40) / E), int((1 - x0) / E)]  # solo queda libre lo que se alcanza andando desde la plaza
lz = np.stack([nd.uniform_filter(l, 3) for l in lz]); o = np.zeros((h2, w2, 3), np.uint8); o[..., 0] = np.clip((sue + 4) * 10 + .5, 0, 255); o[..., 1] = no * 128 + cal * 64 + mz * 32; o[..., 2] = np.where(no, 0, np.round(lz[0] * 15) * 16 + np.round(lz[1] * 15)); Image.fromarray(o).save(T + '/paso.png', optimize=True); print('paso', os.path.getsize(T + '/paso.png') >> 10, 'KB', round(time.time() - t0, 1))
# ---------- costa: distancia a tierra a 512 px sobre 700 m ----------
from shapely.geometry import Polygon, Point
from PIL import ImageDraw
N = 1024; e = N / 700; im = Image.new('L', (N, N), 0); ImageDraw.Draw(im).polygon([((x + 350) * e, (350 - y) * e) for x, y in D['isla']], fill=255); a = np.array(im); yy, xx = np.mgrid[0:H, 0:W]; m = nd.zoom((Z0 > -1.9).astype(float), e, order=1); oy, ox = int((350 - y1) * e), int((x0 + 350) * e); a[oy:oy + m.shape[0], ox:ox + m.shape[1]] = np.maximum(a[oy:oy + m.shape[0], ox:ox + m.shape[1]], (m > .5) * 255)
di = nd.distance_transform_edt(a < 128) / e; Image.fromarray(np.clip(np.sqrt(di / 60) * 255, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(T + '/costa.png')
json.dump(dict(inst=out, hubs=[[round(a, 3), round(c, 3), round(-b, 3)] for a, b, c in D['hubs']], info={k: ([round(v[0], 2), round(v[2], 2), round(-v[1], 2)] + v[3:] if isinstance(v, list) else round(v, 2)) for k, v in D['info'].items() if v is not None}, calles=[[[round(p[0], 2), round(-p[1], 2)] for p in c] for c in D['calles']]), open(T + '/mundo.json', 'w'), separators=(',', ':')); print('fin', round(time.time() - t0, 1), 's')
