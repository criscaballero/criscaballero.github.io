"""Pasa la ciudad a objetos de Blender, crea materiales y luces, y guarda mundo.blend + datos.json.
Uso: python montar.py <carpeta de trabajo>"""
import sys, os, json, math, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
T = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, props, ciudad
from kit import lin, pack
t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
info = ciudad.construir(T); print('modelado', round(time.time() - t0, 1), 's', 'cartas', len(ciudad.K.charts))
ATLAS = dict(suelo=2048, edif=2048)
for a, sz in ATLAS.items(): print('atlas', a, 'px/m', pack(ciudad.K.charts, sz, a, 2.0))

props.hojas(os.path.join(T, 'tex', 'hojas.png'))
IMG = {}
def img(n, non=False):
    if n not in IMG: IMG[n] = bpy.data.images.load(os.path.join(T, 'tex', n + '.png')); IMG[n].colorspace_settings.name = 'Non-Color' if non else 'sRGB'
    return IMG[n]
#        rugosidad, metal, textura
MATS = dict(ladrillo=(.9, 0), ladrillo_claro=(.9, 0), hormigon=(.85, 0), estuco=(.92, 0), asfalto=(.88, 0), acera=(.85, 0), plaza=(.8, 0), cesped=(.95, 0), tierra=(.97, 0), arena=(.97, 0), grava=(.97, 0), teja=(.85, 0), madera=(.8, 0), chapa=(.5, .35), piedra=(.95, 0),
            pintura=(.5, 0), ropa=(.85, 0), carroceria=(.28, .1), metal=(.38, .85), oro=(.22, 1), vidrio=(.06, .55), vidrio_luz=(.08, .35), toldo=(.95, 0), globo=(.6, 0), vela=(.8, 0), ala=(.8, 0), buzon=(.3, 0), hoja=(.75, 0),
            emisor=(.5, 0), emisor_arena=(.5, 0), superarbol=(.45, .3), luz_calle=(.5, 0), faro=(.4, 0), piloto=(.4, 0), baliza=(.4, 0), pantalla_ttd=(.4, 0), pantalla_arena=(.4, 0))
NOCHE = dict(vidrio_luz=2.2, emisor=2.6, emisor_arena=9, superarbol=1.6, luz_calle=14, faro=6, piloto=3, baliza=10, pantalla_ttd=1.2, pantalla_arena=1.6)
def material(n):
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']; r, me = MATS[n]; b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = me
    ca = N.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'; out = ca.outputs['Color']
    tx = 'ladrillo ladrillo_claro hormigon estuco asfalto acera plaza cesped tierra arena grava teja madera chapa piedra'.split()
    if n in tx or n == 'hoja':
        i = N.new('ShaderNodeTexImage'); i.image = img(n if n != 'hoja' else 'hojas'); uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; L.new(uv.outputs[0], i.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L.new(i.outputs[0], mx.inputs[6]); L.new(ca.outputs[0], mx.inputs[7]); out = mx.outputs[2]
        if n == 'hoja': L.new(i.outputs[1], b.inputs['Alpha']); b.inputs['Specular IOR Level'].default_value = .2
        else:
            nn = 'ladrillo' if n.startswith('ladrillo') else n; j = N.new('ShaderNodeTexImage'); j.image = img(nn + '_n', True); L.new(uv.outputs[0], j.inputs[0]); nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; L.new(j.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs['Normal'])
    L.new(out, b.inputs['Base Color'])
    if n == 'vidrio_luz':  # de día es vidrio normal; el color por vértice es la luz interior
        L.remove(b.inputs['Base Color'].links[0]); uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; sx = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sx.inputs[0]); gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 1.5; L.new(sx.outputs[0], gt.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(gt.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (.045, .06, .075, 1); mx.inputs[7].default_value = (.08, .20, .21, 1); L.new(mx.outputs[2], b.inputs['Base Color'])
    if n == 'hoja':
        tr = N.new('ShaderNodeBsdfTranslucent'); L.new(out, tr.inputs[0]); tp = N.new('ShaderNodeBsdfTransparent'); m1 = N.new('ShaderNodeMixShader'); m1.inputs[0].default_value = .35; df = N.new('ShaderNodeBsdfDiffuse'); L.new(out, df.inputs[0]); L.new(df.outputs[0], m1.inputs[1]); L.new(tr.outputs[0], m1.inputs[2]); m2 = N.new('ShaderNodeMixShader'); L.new(i.outputs[1], m2.inputs[0]); L.new(tp.outputs[0], m2.inputs[1]); L.new(m1.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], N['Material Output'].inputs[0])
    if n in NOCHE: L.new(out, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0
    return m
def objeto(nombre, caras, atlas=None):
    """caras = lista (pts, uv, lm, nrm, col) de un solo material."""
    nl = sum(len(f[0]) for f in caras); V = np.empty((nl, 3), np.float32); U = np.empty((nl, 2), np.float32); U2 = np.zeros((nl, 2), np.float32); C = np.ones((nl, 4), np.float32); NR = np.empty((nl, 3), np.float32); ls = np.empty(len(caras), np.int32); lt = np.empty(len(caras), np.int32); k = 0; sz = ATLAS.get(atlas, 1)
    from mathutils import geometry
    for i, (p, uv, lm, nr, col) in enumerate(caras):
        n = len(p); ls[i] = k; lt[i] = n; V[k:k + n] = p if not isinstance(p[0], Vector) else [tuple(q) for q in p]; U[k:k + n] = uv; C[k:k + n, :3] = col
        if nr is None: q = geometry.normal([Vector(a) for a in p]); NR[k:k + n] = q
        else: NR[k:k + n] = [tuple(q) for q in nr]
        if lm:
            c, loc = lm; w, h = c.hi[0] - c.lo[0], c.hi[1] - c.lo[1]; px = 1 / sz
            for j, (a, b) in enumerate(loc): U2[k + j] = (c.x + .5 * px + ((a - c.lo[0]) / w if w > 1e-6 else .5) * (c.w - px), c.y + .5 * px + ((b - c.lo[1]) / h if h > 1e-6 else .5) * (c.h - px))
        k += n
    me = bpy.data.meshes.new(nombre); me.vertices.add(nl); me.vertices.foreach_set('co', V.ravel()); me.loops.add(nl); me.loops.foreach_set('vertex_index', np.arange(nl, dtype=np.int32)); me.polygons.add(len(caras)); me.polygons.foreach_set('loop_start', ls); me.polygons.foreach_set('loop_total', lt); me.update(calc_edges=True)
    a = me.uv_layers.new(name='UVMap'); a.data.foreach_set('uv', U.ravel())
    if atlas: b = me.uv_layers.new(name='Luz'); b.data.foreach_set('uv', U2.ravel())
    c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', C.ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(caras), bool)); me.normals_split_custom_set(NR)
    return me
def desde(kitobj, pre, col, atlas=False):
    obs = []
    for (at, mat), f in kitobj.f.items():
        me = objeto(f'{pre}{at + "_" if at else ""}{mat}', f, at or None); me.materials.append(material(mat)); o = bpy.data.objects.new(me.name, me); col.objects.link(o); obs.append(o)
    return obs
def coleccion(n): c = bpy.data.collections.new(n); S.collection.children.link(c); return c
cEst, cDet, cPro, cIns, cMov = [coleccion(n) for n in ('estatico', 'detalle', 'protos', 'instancias', 'moviles')]
print('caras estático', {k: len(v) for k, v in ciudad.K.f.items()}); desde(ciudad.K, 'E_', cEst); desde(ciudad.A, 'D_', cDet)
print('tris', sum(len(p.vertices) - 2 for o in cEst.objects for p in o.data.polygons), sum(len(p.vertices) - 2 for o in cDet.objects for p in o.data.polygons))

P = dict(frondoso=props.frondoso(1), frondoso2=props.frondoso(2, 8.2, 2.9, 130, col=(.86, 1.0, .72)), pino=props.pino(3), cipres=props.cipres(4), palmera=props.palmera(5), arbusto=props.arbusto(6), coche=props.coche(), furgon=props.coche('furgon'), persona=props.persona(1), persona2=props.persona(2, pantalon='#6b6f78', pelo='#8a5a34', paso=.05), farola=props.farola(), banco=props.banco(), terraza=props.terraza(), terraza2=props.terraza('#22386b'), velero=props.velero())
dr, hubs = props.dron(); M = dict(dron=dr, helice=props.helice(), globo=props.globo(), velero_vela=props.velero(True), gaviota=props.gaviota(), gato=props.gato())
from kit import Kit
pl = Kit(False); c = lin('#f2b01e'); ciudad.celosia(pl, (0, 0, 0), (1, 0, 0), 30, .6, 18, c, .055); ciudad.celosia(pl, (0, 0, 0), (-1, 0, 0), 10, .6, 6, c, .055); pl.box('hormigon', (-9, 0, -2.2), (2.2, 1.3, 2.2), 0, (1, 1, 1), True); celo = ciudad.celosia(pl, (0, 0, 0), (0, 0, 1), 6, .55, 4, c, .06); pl.box('pintura', (1.2, -1.3, -2.1), (1.6, 1.3, 1.9), 0, lin('#f4f4f0'), True); pl.box('vidrio', (1.75, -1.3, -1.5), (.7, 1.34, 1.1), 0, lin('#1a2630')); [pl.tube('metal', [(0, 0, 6), (x, 0, .5)], .04, 4, lin('#33383c')) for x in (25, 14, -9)]; pl.tube('metal', [(20, .2, -.6), (20, .2, -17)], .03, 3, lin('#33383c')); pl.tube('metal', [(20, -.2, -.6), (20, -.2, -17)], .03, 3, lin('#33383c')); pl.box('pintura', (20, 0, -17.8), (.5, .5, .8), 0, c, True); pl.box('metal', (20, 0, -20), (5.5, .3, .35), 0, lin('#b05a30'), True); M['pluma'] = pl
no = Kit(False); w = lin('#eef0f0'); R = info['noria'][3]; nn = 24
for sy in (-1, 1):
    y = sy * 1.3
    for rr, th in ((R, .16), (R * .86, .09)): no.tube('pintura', [(math.cos(math.tau * i / 48) * rr, y, math.sin(math.tau * i / 48) * rr) for i in range(49)], th, 5, w)
    for i in range(nn): a = math.tau * i / nn; no.tube('metal', [(0, y * .7, 0), (math.cos(a) * R, y, math.sin(a) * R)], .035, 3, lin('#c9cdd0'))
    no.tube('emisor_arena', [(math.cos(math.tau * i / 48) * (R + .2), y, math.sin(math.tau * i / 48) * (R + .2)) for i in range(49)], .07, 4, lin('#ff7ac0'))
for i in range(16): a = math.tau * i / 16; no.tube('pintura', [(math.cos(a) * R, -1.3, math.sin(a) * R), (math.cos(a) * R, 1.3, math.sin(a) * R)], .07, 4, w)
M['noria'] = no; ca = Kit(False); ca.lathe('vidrio', (0, 0, -1.9), [(0, 0), (.75, .08), (.95, .7), (.8, 1.35), (0, 1.6)], 12, lin('#33434f')); ca.lathe('pintura', (0, 0, -1.95), [(0, 0), (.8, .1), (.95, .45), (.98, .55)], 12, lin('#f4f1ea')); ca.tube('metal', [(0, 0, -.4), (0, 0, 0)], .06, 5, lin('#c9cdd0')); M['cabina'] = ca
for n in 'columpio balancin carrusel pelota yo_cuerpo yo_brazo yo_muslo yo_pierna perro perro_pata perro_rabo coche_yo rueda'.split(): M[n] = getattr(props, n)()
protos = {}
for d, col in ((P, cPro), (M, cMov)):
    for n, kk in d.items():
        kk.f = {(n + '|' + a[0], a[1]): f for a, f in kk.f.items()}; obs = []
        for (at, mat), f in kk.f.items():
            me = objeto(f'P_{n}_{mat}', f); me.materials.append(material(mat)); o = bpy.data.objects.new(me.name, me); col.objects.link(o); obs.append(o)
        protos[n] = obs
        for o in obs: o.location = (0, 0, -500)
# materiales teñidos por instancia (coches y ropa)
def tenido(mat, h):
    n = f'{mat}_{h}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = material(mat).copy(); m.name = n; b = m.node_tree.nodes['Principled BSDF']; [m.node_tree.links.remove(l) for l in list(b.inputs['Base Color'].links)]; b.inputs['Base Color'].default_value = (*lin(h), 1); return m
ni = 0
for n, L in ciudad.INST.items():
    for x, y, z, r, s, t in L:
        for o in protos[n]:
            q = o.copy(); cIns.objects.link(q); q.location = (x, y, z); q.rotation_euler = (0, 0, r); q.scale = (s, s, s); ni += 1
            if t and o.data.materials[0].name in ('carroceria', 'ropa'): q.material_slots[0].link = 'OBJECT'; q.material_slots[0].material = tenido(o.data.materials[0].name, t)
print('instancias', {k: len(v) for k, v in ciudad.INST.items()}, ni); print('tris por proto', {n: sum(len(p.vertices) - 2 for o in ob for p in o.data.polygons) for n, ob in protos.items()})
json.dump(dict(inst=ciudad.INST, luces=ciudad.LUCES, info={k: v for k, v in info.items() if k != 'playa'}, hubs=hubs, calles=[[list(p) for p in ciudad.anillo(0, 16).exterior.coords]] + [[list(p) for p in e.coords] for e in ciudad.EJES], isla=[list(p) for p in ciudad.ISLA.exterior.coords]), open(os.path.join(T, 'datos.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(T, 'mundo.blend')); print('total', round(time.time() - t0, 1), 's')
