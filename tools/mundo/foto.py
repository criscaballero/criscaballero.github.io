"""Fotos fijas trazadas por rayos. Uso: python foto.py <trabajo> <hora> <carpeta> ancho alto muestras fstop nombre:x,y,z:tx,ty,tz:lente ..."""
import sys, os, math
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import luz
T, hora, out, W, H, spp, fs = sys.argv[1:8]; fs = float(fs)
bpy.ops.wm.open_mainfile(filepath=os.path.join(T, 'mundo.blend')); S = bpy.context.scene; luz.preparar(hora, T); luz.agua(hora)
import json; D = json.load(open(T + '/datos.json')); from mathutils import Euler
def mover(n, loc, rot=(0, 0, 0), s=1):
    for o in list(bpy.data.collections['moviles'].objects):
        if o.name.startswith('P_' + n + '_') and o.location.z < -400 or o.name.startswith('P_' + n + '_') and False: q = o.copy(); bpy.data.collections['instancias'].objects.link(q); q.location = loc; q.rotation_euler = rot; q.scale = (s, s, s)
g = D['info']['grua']; mover('pluma', (g[0], g[1], g[2]), (0, 0, 2.6)); n = D['info']['noria']; mover('noria', n[:3]); [mover('cabina', (n[0] + math.cos(math.tau * i / 16) * n[3], n[1], n[2] + math.sin(math.tau * i / 16) * n[3])) for i in range(16)]; mover('globo', (129, -42, 14)); mover('velero_vela', (-92, -140, -1.9), (0, 0, .5), 1.4); mover('velero_vela', (74, -176, -1.9), (0, 0, 2.7), 1.5)
c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); S.collection.objects.link(o); S.camera = o; c.clip_end = 6000
S.render.engine = 'CYCLES'; S.cycles.samples = int(spp); S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 12; S.cycles.sample_clamp_indirect = 6; S.cycles.caustics_reflective = False; S.cycles.caustics_refractive = False; S.render.resolution_x = int(W); S.render.resolution_y = int(H); S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .55 if hora == 'dia' else .7 if hora == 'atardecer' else 1.1
S.render.image_settings.file_format = 'PNG'
for s in sys.argv[8:]:
    n, cam, tgt, lens = s.split(':'); o.location = [float(v) for v in cam.split(',')]; t = Vector([float(v) for v in tgt.split(',')]); o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler(); c.lens = float(lens)
    if fs: c.dof.use_dof = True; c.dof.focus_distance = (t - o.location).length; c.dof.aperture_fstop = fs
    S.render.filepath = os.path.join(out, n + '.png'); bpy.ops.render.render(write_still=True)
