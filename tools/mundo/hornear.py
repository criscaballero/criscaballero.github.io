"""Calcula la luz de toda la ciudad y la guarda en lightmaps (codificados: raíz(v/RANGO)).
Uso: python hornear.py <trabajo> <hora> <atlas> <muestras> [tamaño]"""
import sys, os, time
import numpy as np
import bpy
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import luz
T, hora, atlas, spp = sys.argv[1:5]; SZ = int(sys.argv[5]) if len(sys.argv) > 5 else 2048; RANGO = 4.0
bpy.ops.wm.open_mainfile(filepath=os.path.join(T, 'mundo.blend')); S = bpy.context.scene; luz.preparar(hora, T, False); t0 = time.time()
for o in bpy.data.collections['moviles'].objects: o.hide_render = True
im = bpy.data.images.new('luz', SZ, SZ, alpha=False, float_buffer=True)
bpy.ops.object.select_all(action='DESELECT') if bpy.context.object else None
obs = [o for o in bpy.data.collections['estatico'].objects if o.name.startswith(f'E_{atlas}_')]
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active
for i in range(len(ob.material_slots)):  # difuso puro para que el horneado mida solo la luz que llega
    m = ob.material_slots[i].material; N = m.node_tree.nodes; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = 0; b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Roughness'].default_value = 1
    t = N.new('ShaderNodeTexImage'); t.image = im; uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'Luz'; m.node_tree.links.new(uv.outputs[0], t.inputs[0]); N.active = t; t.select = True
    for l in list(b.inputs['Normal'].links): m.node_tree.links.remove(l)
ob.data.uv_layers['Luz'].active = True
S.render.engine = 'CYCLES'; c = S.cycles; c.samples = int(spp); c.use_denoising = False; c.max_bounces = 5; c.diffuse_bounces = 4; c.transparent_max_bounces = 10; c.sample_clamp_indirect = 4; c.caustics_reflective = False; c.use_adaptive_sampling = False; c.use_light_tree = True
S.render.bake.margin = 3; S.render.bake.margin_type = 'EXTEND'; S.render.bake.use_clear = True
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, uv_layer='Luz'); print('horneado', hora, atlas, round(time.time() - t0), 's')
a = np.array(im.pixels[:], np.float32).reshape(SZ, SZ, 4)[..., :3]; np.save(os.path.join(T, f'luz_{atlas}_{hora}.npy'), a.astype(np.float16)); print('media', a.mean((0, 1)), 'p99', np.percentile(a, 99))
# reducir ruido con el compositor (OIDN)
im.filepath_raw = os.path.join(T, f'_{atlas}_{hora}.exr'); im.file_format = 'OPEN_EXR'; im.save()
s2 = bpy.data.scenes.new('c'); s2.use_nodes = True; N = s2.node_tree.nodes; N.clear(); i = N.new('CompositorNodeImage'); i.image = bpy.data.images.load(im.filepath_raw); d = N.new('CompositorNodeDenoise'); d.use_hdr = True; co = N.new('CompositorNodeComposite'); s2.node_tree.links.new(i.outputs[0], d.inputs[0]); s2.node_tree.links.new(d.outputs[0], co.inputs[0])
s2.render.resolution_x = s2.render.resolution_y = SZ; s2.render.image_settings.file_format = 'OPEN_EXR'; s2.render.image_settings.color_depth = '32'; s2.render.filepath = os.path.join(T, f'_{atlas}_{hora}_d.exr'); s2.view_settings.view_transform = 'Raw'; cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s2.collection.objects.link(cam); s2.camera = cam
bpy.context.window.scene = s2 if bpy.context.window else s2; bpy.ops.render.render(write_still=True, scene='c')
r = bpy.data.images.load(s2.render.filepath); r.colorspace_settings.name = 'Non-Color'; b = np.array(r.pixels[:], np.float32).reshape(SZ, SZ, -1)[..., :3]; print('tras ruido', b.mean((0, 1)))
e = np.sqrt(np.clip(b, 0, RANGO) / RANGO); Image.fromarray((np.flipud(e) * 255 + .5).astype(np.uint8)).save(os.path.join(T, f'luz_{atlas}_{hora}.png')); print('total', round(time.time() - t0), 's')
