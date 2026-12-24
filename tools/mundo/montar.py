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
import escena; escena.T = T; escena.ATLAS.update(ATLAS); from escena import material, objeto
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
