"""Cielo, sol, agua y luces para cada hora. Se comparte entre las fotos fijas y el horneado."""
import bpy, math, json, os
from mathutils import Vector
from kit import lin
# azimut medido desde el norte en sentido horario; la cámara de portada mira al norte desde el puerto
HORAS = dict(dia=dict(az=222, el=46, sol=3.4, col=(1, .93, .82), cielo=.85, sky_el=46), atardecer=dict(az=250, el=9.5, sol=4.2, col=(1, .5, .22), cielo=.6, sky_el=6), noche=dict(az=140, el=38, sol=.075, col=(.55, .7, 1), cielo=0, sky_el=0))
NOCHE = dict(vidrio_luz=.95, emisor=2.6, emisor_arena=9, superarbol=2.0, luz_calle=14, faro=6, piloto=3, baliza=10, pantalla_ttd=1.2, pantalla_arena=1.6)
FACT = dict(dia=0, atardecer=.5, noche=1)
def dirsol(h): c = HORAS[h]; a, e = math.radians(c['az']), math.radians(c['el']); return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
def preparar(hora, T, foto=True):
    S = bpy.context.scene; c = HORAS[hora]; w = bpy.data.worlds.new('m'); S.world = w; w.use_nodes = True; N = w.node_tree.nodes; L = w.node_tree.links; bg = N['Background']
    if hora != 'noche':
        s = N.new('ShaderNodeTexSky'); s.sky_type = 'NISHITA'; s.sun_disc = False; s.sun_elevation = math.radians(c['sky_el']); s.sun_rotation = math.radians(c['az']); s.air_density = 1.0; s.dust_density = 1.6 if hora == 'dia' else 2.6; s.ozone_density = 1.3
        L.new(s.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = c['cielo'] * (.17 if hora == 'dia' else .42)
    else:
        g = N.new('ShaderNodeTexGradient'); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); r = N.new('ShaderNodeValToRGB'); L.new(tc.outputs[0], sp.inputs[0]); L.new(sp.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].color = (.10, .13, .27, 1); e[0].position = 0; e[1].color = (.014, .022, .062, 1); e[1].position = .55; L.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .55
    l = bpy.data.lights.new('sol', 'SUN'); l.energy = c['sol']; l.color = c['col']; l.angle = math.radians(1.1 if hora != 'noche' else 2.5); o = bpy.data.objects.new('sol', l); S.collection.objects.link(o); o.rotation_euler = (-dirsol(hora)).to_track_quat('-Z', 'Y').to_euler()
    f = FACT[hora]
    for m in bpy.data.materials:
        k = m.name.split('_#')[0]
        if k in NOCHE and m.use_nodes: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = NOCHE[k] * (f if k not in ('emisor', 'emisor_arena', 'pantalla_ttd', 'pantalla_arena') else .35 + .65 * f) * (.6 if hora == 'atardecer' and k == 'vidrio_luz' else 1)
    if f > 0:
        for i, (x, y, z, p, col) in enumerate(json.load(open(os.path.join(T, 'datos.json')))['luces']):
            q = bpy.data.lights.new('l', 'POINT'); q.energy = p * f * 1.15; q.color = lin(col); q.shadow_soft_size = .35; oo = bpy.data.objects.new('l', q); oo.location = (x, y, z); S.collection.objects.link(oo)
def agua(hora):
    me = bpy.data.meshes.new('agua'); R = 2500; me.from_pydata([(-R, -R, -2.1), (R, -R, -2.1), (R, R, -2.1), (-R, R, -2.1)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('agua', me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new('agua'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (.012, .06, .075, 1); b.inputs['Roughness'].default_value = .06; b.inputs['IOR'].default_value = 1.33
    tc = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .42; n.inputs['Detail'].default_value = 5; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1.7, 1); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], n.inputs[0]); bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .32; bu.inputs['Distance'].default_value = .5; L.new(n.outputs[0], bu.inputs['Height']); L.new(bu.outputs[0], b.inputs['Normal']); me.materials.append(m); return o
