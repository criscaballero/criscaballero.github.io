"""Levanta el edificio del museo a partir de plano.json, calcula la luz de cada sala con Cycles y lo exporta a edificio/.
Uso: python edificio.py <trabajo> <muestras> <tamaño> [sala…]     (bpy 4.5). Sin salas, solo exporta la geometría.
Coordenadas de three.js: x a la derecha, y arriba, z hacia la entrada. Metros."""
import sys, os, json, math, time
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); T, SPP, SZ = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); QUE = sys.argv[4:]
P = json.load(open(os.path.join(AQUI, 'plano.json'))); G = P['grosor']; PW, PH = P['puerta']['w'], P['puerta']['h']; os.makedirs(T, exist_ok=True)
X, Y, Z = np.eye(3); LADO = {'N': (X, 0), 'S': (-X, 0), 'O': (-Z, 0), 'E': (Z, 0)}  # u de cada pared, vista desde dentro
class Sala:
    def __init__(s): s.cartas, s.quads = [], []          # carta: trozo plano del mapa de luz (ancho, alto en metros)
    def carta(s, o, u, v, w, h, esc=1): s.cartas.append([np.array(o, float), u, v, w, h, esc]); return len(s.cartas) - 1
    def trozo(s, c, mat, a, b, w, h, uv=None):            # rectángulo dentro de una carta; uv de color en metros salvo que se diga
        o, u, v = s.cartas[c][:3]; q = [(a, b), (a + w, b), (a + w, b + h), (a, b + h)]; s.quads.append((mat, c, q, [o + u * i + v * j for i, j in q], uv or q))
    def cara(s, mat, o, u, v, w, h, uv=None, esc=1): c = s.carta(o, u, v, w, h, esc); s.trozo(c, mat, 0, 0, w, h, uv)
    def caja(s, mat, c, u, v, n, w, h, d, esc=1, fondo=False):  # c: centro de la cara trasera; n: hacia fuera
        c = np.array(c, float); a = c - u * w / 2 - v * h / 2; s.cara(mat, a + n * d, u, v, w, h, esc=esc); s.cara(mat, a + u * w + n * d, -n, v, d, h, esc=esc); s.cara(mat, a, n, v, d, h, esc=esc); s.cara(mat, a + v * h + n * d, u, -n, w, d, esc=esc); s.cara(mat, a, u, n, w, d, esc=esc)
S = {}; EMI, FOCOS, GAP, CARRIL = [], [], [], []
for k, r in P['salas'].items():
    s = S[k] = Sala(); (x0, x1), (z0, z1), H = r['x'], r['z'], r['h']; pared = 'pared_' + k
    ori = {'N': (np.array([x0, 0, z0]), X, x1 - x0), 'S': (np.array([x1, 0, z1]), -X, x1 - x0), 'O': (np.array([x0, 0, z1]), -Z, z1 - z0), 'E': (np.array([x1, 0, z0]), Z, z1 - z0)}; s.ori = ori = {l: (np.array(o, float), u, L) for l, (o, u, L) in ori.items()}
    hue = {l: [] for l in 'NSOE'}
    for a, b, eje, c, p in P['puertas']:
        if k in (a, b): l = ('E' if c > x1 else 'O') if eje == 'x' else ('S' if c > z1 else 'N'); hue[l].append((p, PW, 0, PH))
    V = P['ventana'];
    if V['sala'] == k: hue['O'].append((sum(V['z']) / 2, V['z'][1] - V['z'][0], V['y'][0], V['y'][1]))
    for l, (o, u, L) in ori.items():
        c = s.carta(o, u, Y, L, H); eje = 0 if l in 'NS' else 2; hs = sorted([(p - o[eje]) * u[eje] - w / 2, w, y0, y1] for p, w, y0, y1 in hue[l]); a = 0
        for h0, w, y0, y1 in hs + [(L, 0, 0, 0)]:
            if h0 - a > 1e-4: s.trozo(c, pared, a, 0, h0 - a, H); GAP.append([o + u * a, u, h0 - a])
            if w: s.trozo(c, pared, h0, y1, w, H - y1); a = h0 + w
    s.cara('suelo_' + r['suelo'], [x0, 0, z1], X, -Z, x1 - x0, z1 - z0, uv=[(x0, -z1), (x1, -z1), (x1, -z0), (x0, -z0)])
    # techo con lucernarios
    c = s.carta([x0, H, z0], X, Z, x1 - x0, z1 - z0); L = P['luz'][k]; xs = sorted({0, x1 - x0} | {round(q[0] + e * q[2] / 2 - x0, 4) for q in L for e in (-1, 1)}); zs = sorted({0, z1 - z0} | {round(q[1] + e * q[3] / 2 - z0, 4) for q in L for e in (-1, 1)})
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2 + x0, (zs[j] + zs[j + 1]) / 2 + z0
            if not any(abs(cx - q[0]) < q[2] / 2 and abs(cz - q[1]) < q[3] / 2 for q in L): s.trozo(c, 'techo', xs[i], zs[j], xs[i + 1] - xs[i], zs[j + 1] - zs[j])
    for lx, lz, w, d in L:
        f = .55 if min(w, d) > 1.2 else .22; a, b, e, g = lx - w / 2, lx + w / 2, lz - d / 2, lz + d / 2
        for o, u, n in [([a, H, e], X, w), ([b, H, g], -X, w), ([a, H, g], -Z, d), ([b, H, e], Z, d)]: s.cara('techo', o, u, Y, n, f)
        EMI.append((k, lx, H + f, lz, w, d))
        if min(w, d) > 1.2:  # la perfilería del cristal
            for i in range(1, round(w / 1.2)): s.caja('perfil', [a + i * w / round(w / 1.2), H + f - .02, lz], X, Z, -Y, .035, d, .07, .5)
            for i in range(1, round(d / 1.2)): s.caja('perfil', [lx, H + f - .02, e + i * d / round(d / 1.2)], X, Z, -Y, w, .035, .07, .5)
for a, b, eje, c, p in P['puertas']:  # el grueso del muro y el umbral van con la primera sala
    s = S[a]; m = 'pared_' + a; w = PW / 2; f = 'suelo_' + P['salas'][a]['suelo']; g = G / 2
    if eje == 'x': s.cara(m, [c - g, 0, p - w], X, Y, G, PH); s.cara(m, [c + g, 0, p + w], -X, Y, G, PH); s.cara(m, [c - g, PH, p - w], X, Z, G, PW); s.cara(f, [c - g, 0, p + w], X, -Z, G, PW, uv=[(c - g, -p - w), (c + g, -p - w), (c + g, -p + w), (c - g, -p + w)])
    else: s.cara(m, [p - w, 0, c + g], -Z, Y, G, PH); s.cara(m, [p + w, 0, c - g], Z, Y, G, PH); s.cara(m, [p - w, PH, c - g], X, Z, PW, G); s.cara(f, [p - w, 0, c + g], X, -Z, PW, G, uv=[(p - w, -c - g), (p + w, -c - g), (p + w, -c + g), (p - w, -c + g)])
V = P['ventana']; s = S[V['sala']]; vx = P['salas'][V['sala']]['x'][0]; (a, b), (e, g) = V['z'], V['y']  # derrame del ventanal
s.cara('pared_singapur', [vx, 0, a], -X, Y, .4, g); s.cara('pared_singapur', [vx - .4, 0, b], X, Y, .4, g); s.cara('pared_singapur', [vx - .4, g, a], X, Z, .4, b - a); s.cara('suelo_roble', [vx - .4, 0, b], X, -Z, .4, b - a, uv=[(vx - .4, -b), (vx, -b), (vx, -a), (vx - .4, -a)])
for i in range(5): s.caja('carpinteria', [vx - .36, g / 2, a + .03 + (b - a - .06) * i / 4], -Z, Y, X, .05, g, .08, .5)
for y in (.03, g - .03): s.caja('carpinteria', [vx - .36, y, (a + b) / 2], -Z, Y, X, b - a, .06, .08, .5)
MARCO = {'negro': (.028, .035), 'roble': (.03, .04), 'blanco': (.022, .035), 'nada': (0, .045)}
for k, (sa, l, p, w, y, r, m) in P['cuelga'].items():
    s = S[sa]; o, u, L = s.ori[l]; n = np.cross(u, Y); eje = 0 if l in 'NS' else 2; c = o.copy(); c[eje] = p; c = c + Y * y; h = w / r; uv = [(0, 0), (1, 0), (1, 1), (0, 1)]; H = P['salas'][sa]['h']
    if m:
        t, d = MARCO[m]; zo = d - .012 if t else d; s.cara('obra_' + k, c - u * w / 2 - Y * h / 2 + n * zo, u, Y, w, h, uv, esc=1.25)
        if t:
            for e in (-1, 1): s.caja('marco_' + m, c + u * e * (w + t) / 2, u, Y, n, t, h + 2 * t, d, 1.5); s.caja('marco_' + m, c + Y * e * (h + t) / 2, u, Y, n, w, t, d, 1.5)
        else: s.caja('canto', c, u, Y, n, w, h, d - .001)
    for i in range(max(1, round(w / 1.7))): FOCOS.append((k, sa, c + u * (i - (max(1, round(w / 1.7)) - 1) / 2) * 1.5, n, H, h, w))
    CARRIL.append([sa, *(c + n * (1.75 if H < 5 else 2.3)).tolist(), u.tolist(), max(1.6, w * .9), H])
for x, z, w, d, m in P['bancos']:
    s = S[next(k for k, r in P['salas'].items() if r['x'][0] < x < r['x'][1] and r['z'][0] < z < r['z'][1])]
    if m == 'roble': s.caja('banco', [x, .39, z], X, -Z, Y, w, d, .06); [s.caja('banco', [x + (0 if w < d else e * (w / 2 - .25)), 0, z + (e * (d / 2 - .25) if w < d else 0)], X, -Z, Y, w - .1 if w < d else .06, .06 if w < d else d - .1, .39) for e in (-1, 1)]
    else: s.caja('cuero', [x, .26, z], X, -Z, Y, w, d, .17); [s.caja('acero', [x + i * (w / 2 - .12), 0, z + j * (d / 2 - .12)], X, -Z, Y, .03, .03, .26) for i in (-1, 1) for j in (-1, 1)]

# ---------- reparto de las cartas en el mapa de luz ----------
def reparte(s):
    lo, hi = 5, 400
    for _ in range(24):
        d = (lo + hi) / 2; q = [(max(3, math.ceil(w * d * e)) + 4, max(3, math.ceil(h * d * e)) + 4, i) for i, (_, _, _, w, h, e) in enumerate(s.cartas)]; ok, x, y, alto, pos = True, 0, 0, 0, {}
        for w, h, i in sorted(((max(a, b), min(a, b), i) for a, b, i in q), key=lambda t: -t[1]):
            if x + w > SZ: x, y, alto = 0, y + alto, 0
            if w > SZ or y + h > SZ: ok = False; break
            pos[i] = (x, y); x += w; alto = max(alto, h)
        if ok: lo, res = d, (pos, {i: (a, b) for a, b, i in q})
        else: hi = d
    s.pos, s.tam = res; return lo
def luz_uv(s, c, a, b):
    _, _, _, w, h, _ = s.cartas[c]; x, y = s.pos[c]; tw, th = s.tam[c]; fa, fb = 2 + a / w * (tw - 4), 2 + b / h * (th - 4); return ((x + fa) / SZ, (y + fb) / SZ) if tw >= th else ((x + fb) / SZ, (y + tw - fa) / SZ)
for k, s in S.items(): print(k, round(reparte(s)), 'px/m', len(s.quads))
bin_, mallas = [], []; n = 0
for k, s in S.items():
    for m in sorted({q[0] for q in s.quads}):
        A = []
        for mat, c, q, pt, uv in s.quads:
            if mat == m: L = [luz_uv(s, c, *e) for e in q]; A += [[*pt[i], *uv[i], *L[i]] for i in (0, 1, 2, 0, 2, 3)]
        A = np.array(A, np.float32); bin_.append(A); mallas.append([k, m, n, len(A)]); n += len(A)
np.concatenate(bin_).tofile(os.path.join(AQUI, 'edificio', 'edificio.bin'))
fo = [[sa, *(c + n_ * (1.75 if H < 5 else 2.3))[[0, 2]].round(3).tolist(), H, *c.round(3).tolist()] for k, sa, c, n_, H, h, w in FOCOS]
json.dump(dict(mallas=mallas, cristales=EMI, zocalo=[[*np.round(o, 3).tolist(), *u.tolist(), round(l, 3)] for o, u, l in GAP], carriles=CARRIL, focos=fo), open(os.path.join(AQUI, 'edificio', 'edificio.json'), 'w'))
if not QUE: sys.exit()

# ---------- la luz ----------
import bpy
from mathutils import Vector
from PIL import Image
bpy.ops.wm.read_factory_settings(use_empty=True); E = bpy.context.scene; b3 = lambda p: (float(p[0]), -float(p[2]), float(p[1]))
lin = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)); COL = dict(techo=(.86,) * 3, suelo_roble=(.42, .29, .18), suelo_hormigon=(.36, .355, .345), marco_negro=(.02,) * 3, marco_roble=(.45, .3, .18), marco_blanco=(.8,) * 3, canto=(.8,) * 3, banco=(.45, .3, .18), cuero=(.03, .025, .022), acero=(.4,) * 3, perfil=(.7,) * 3, carpinteria=(.05,) * 3)
for k, r in P['salas'].items(): COL['pared_' + k] = (.36, .35, .34) if r['pared'] == 'cemento' else lin(r['pared'])
def material(n, im=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (*COL.get(n, (.35, .33, .3)), 1); o = N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(d.outputs[0], o.inputs[0])
    if im: t = N.new('ShaderNodeTexImage'); t.image = im; N.active = t; t.select = True
    return m
OB, IM = {}, {}
for k, s in S.items():
    IM[k] = im = bpy.data.images.new('luz_' + k, SZ, SZ, float_buffer=True) if k in QUE else None; me = bpy.data.meshes.new(k); ps = [b3(p) for q in s.quads for p in q[3]]; me.from_pydata(ps, [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(s.quads))]); ms = sorted({q[0] for q in s.quads})
    for m in ms: me.materials.append(material(m, im) if im else material(m))
    uv = me.uv_layers.new(name='Luz'); j = 0
    for i, q in enumerate(s.quads):
        me.polygons[i].material_index = ms.index(q[0])
        for e in q[2]: uv.data[j].uv = luz_uv(s, q[1], *e); j += 1
    OB[k] = bpy.data.objects.new(k, me); E.collection.objects.link(OB[k])
def area(p, w, d, pot, color, rot=(0, 0, 0)): l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = w, d; l.energy = pot; l.color = color; o = bpy.data.objects.new('a', l); o.location = b3(p); o.rotation_euler = rot; E.collection.objects.link(o); return o
W = dict(nave=30, estudios=17, singapur=15, experiencia=15, hackatones=70, proyectos=20)
for k, x, y, z, w, d in EMI: area((x, y - .03, z), w - .02, d - .02, W[k] * w * d, (.95, .975, 1))
for k, sa, c, n_, H, h, w in FOCOS:
    l = bpy.data.lights.new('f', 'SPOT'); l.energy = {'nave': 210, 'fuera': 330, 'experiencia': 190}.get(sa, 120); l.color = (1, .89, .76) if sa != 'hackatones' else (1, .95, .9); l.spot_size = math.radians(58 if sa == 'fuera' else 50); l.spot_blend = 1; l.shadow_soft_size = .05; o = bpy.data.objects.new('f', l); a = Vector(b3(c + n_ * (1.75 if H < 5 else 2.3) + Y * (H - .28 - c[1]))); o.location = a; o.rotation_euler = (Vector(b3(c)) - a).to_track_quat('-Z', 'Y').to_euler(); E.collection.objects.link(o)
if 'fuera' in S: area((9.9, 4.55, -13.6), 9, 7, 60, (.8, .88, 1))
wd = bpy.data.worlds.new('w'); E.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.72, .86, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 5
sol = bpy.data.lights.new('sol', 'SUN'); sol.energy = 26; sol.color = (1, .9, .74); sol.angle = math.radians(.8); so = bpy.data.objects.new('sol', sol); so.rotation_euler = Vector(b3((.82, -.62, .42))).to_track_quat('-Z', 'Y').to_euler(); E.collection.objects.link(so)
# por fuera, todo tapado menos el ventanal
def tapa(q): me = bpy.data.meshes.new('t'); me.from_pydata([b3(p) for p in q], [], [(0, 1, 2, 3)]); me.materials.append(material('tapa')); E.collection.objects.link(bpy.data.objects.new('t', me))
a, b = V['z']; g = V['y'][1]; ox = vx - .41
for z0, z1, y0, y1 in [(-19, a, -1, 8), (b, 10, -1, 8), (a, b, g, 8)]: tapa([(ox, y0, z0), (ox, y0, z1), (ox, y1, z1), (ox, y1, z0)])
tapa([(ox, 8, -19), (16, 8, -19), (16, 8, 10), (ox, 8, 10)]); tapa([(ox, -.02, -19), (16, -.02, -19), (16, -.02, 10), (ox, -.02, 10)]); tapa([(ox, -1, 10), (16, -1, 10), (16, 8, 10), (ox, 8, 10)]); tapa([(ox, -1, -19), (16, -1, -19), (16, 8, -19), (ox, 8, -19)]); tapa([(16, -1, -19), (16, -1, 10), (16, 8, 10), (16, 8, -19)])
E.render.engine = 'CYCLES'; c = E.cycles; c.samples = SPP; c.use_denoising = False; c.max_bounces = 7; c.diffuse_bounces = 6; c.sample_clamp_indirect = 6; c.use_adaptive_sampling = False; c.use_light_tree = True; E.render.bake.margin = 3; E.render.bake.margin_type = 'EXTEND'
for k in QUE:
    t0 = time.time(); [o.select_set(False) for o in E.objects]; OB[k].select_set(True); bpy.context.view_layer.objects.active = OB[k]; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, uv_layer='Luz')
    im = IM[k]; im.filepath_raw = f'{T}/{k}.exr'; im.file_format = 'OPEN_EXR'; im.save(); s2 = bpy.data.scenes.new('c' + k); s2.use_nodes = True; N = s2.node_tree.nodes; N.clear(); i = N.new('CompositorNodeImage'); i.image = bpy.data.images.load(im.filepath_raw); d = N.new('CompositorNodeDenoise'); d.use_hdr = True; co = N.new('CompositorNodeComposite'); s2.node_tree.links.new(i.outputs[0], d.inputs[0]); s2.node_tree.links.new(d.outputs[0], co.inputs[0])
    s2.render.resolution_x = s2.render.resolution_y = SZ; s2.render.image_settings.file_format = 'OPEN_EXR'; s2.render.filepath = f'{T}/{k}_d.exr'; s2.view_settings.view_transform = 'Raw'; cam = bpy.data.objects.new('cam' + k, bpy.data.cameras.new('cam')); s2.collection.objects.link(cam); s2.camera = cam; bpy.ops.render.render(write_still=True, scene=s2.name)
    r = bpy.data.images.load(f'{T}/{k}_d.exr'); r.colorspace_settings.name = 'Non-Color'; q = np.array(r.pixels[:], np.float32).reshape(SZ, SZ, -1)[..., :3]; np.save(f'{T}/{k}.npy', q.astype(np.float16)); print('LUZ', k, 'mediana', np.round(np.median(q[q.sum(2) > .01], 0), 2), 'p98', round(float(np.percentile(q, 98)), 2), round(time.time() - t0), 's', flush=True)
