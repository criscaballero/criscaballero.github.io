"""Materiales y mallas de Blender que comparten la ciudad y los interiores."""
import os
import numpy as np
import bpy
from mathutils import Vector
T = None      # carpeta de trabajo
ATLAS = {}    # nombre del atlas -> tamaño en píxeles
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
