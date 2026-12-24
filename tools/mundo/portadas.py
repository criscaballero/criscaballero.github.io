"""Portadas de los proyectos: un diorama por proyecto, trazado con Cycles.
Uso: python portadas.py <trabajo> <salida> <muestras> [portada ...]   (con ROCKETBOX=<carpeta del repositorio> para caras y signos)"""
import sys, os, math, random
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
T, OUT, SPP = sys.argv[1], sys.argv[2], int(sys.argv[3]); PIDE = sys.argv[4:]; os.makedirs(OUT, exist_ok=True); RB = os.environ.get('ROCKETBOX', '')
rad = math.radians
def hexa(h, k=1): h = h.lstrip('#'); f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; return tuple(f(int(h[i:i + 2], 16) / 255) * k for i in (0, 2, 4)) + (1,)
MAT = {}
def mat(c, r=.42, m=0, e=0, tr=0, sub=0, coat=0):
    k = (c, r, m, e, tr, sub, coat)
    if k in MAT: return MAT[k]
    x = bpy.data.materials.new('m'); x.use_nodes = True; b = x.node_tree.nodes['Principled BSDF']; q = hexa(c) if isinstance(c, str) else c; b.inputs['Base Color'].default_value = q; b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m; b.inputs['Transmission Weight'].default_value = tr; b.inputs['Coat Weight'].default_value = coat; b.inputs['Subsurface Weight'].default_value = sub
    if e: b.inputs['Emission Color'].default_value = q; b.inputs['Emission Strength'].default_value = e
    MAT[k] = x; return x
def pon(ob, m=None, suave=True, bis=0, seg=4):
    if m: ob.data.materials.append(m)
    if bis: q = ob.modifiers.new('b', 'BEVEL'); q.width = bis; q.segments = seg; q.limit_method = 'ANGLE'; q.angle_limit = rad(40)
    if suave and ob.type == 'MESH': ob.data.shade_smooth(); w = ob.modifiers.new('n', 'WEIGHTED_NORMAL') if bis else None
    return ob
def malla(n, f):
    me = bpy.data.meshes.new(n); bm = bmesh.new(); f(bm); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
def caja(p, t, m, bis=.05, rot=(0, 0, 0), seg=4):  # p es el centro de la base
    o = malla('caja', lambda b: bmesh.ops.create_cube(b, size=1)); o.scale = t; o.location = (p[0], p[1], p[2] + t[2] / 2); bpy.context.view_layer.update(); o.data.transform(Matrix.Diagonal((*t, 1))); o.scale = (1, 1, 1); o.rotation_euler = [rad(a) for a in rot]; return pon(o, m, True, min(bis, min(t) * .49), seg)
def cil(p, r, h, m, bis=.03, rot=(0, 0, 0), r2=None, n=64):
    o = malla('cil', lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)); o.location = (p[0], p[1], p[2] + h / 2); o.rotation_euler = [rad(a) for a in rot]; return pon(o, m, True, min(bis, h * .49, r * .49))
def bola(p, r, m, esc=(1, 1, 1)): o = malla('bola', lambda b: bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=24, radius=r)); o.location = p; o.scale = esc; return pon(o, m)
def toro(p, R, r, m, rot=(0, 0, 0)): bpy.ops.mesh.primitive_torus_add(location=p, major_radius=R, minor_radius=r, major_segments=80, minor_segments=20, rotation=[rad(a) for a in rot]); return pon(bpy.context.object, m)
def tubo(P, r, m, cerr=False, tipo='BEZIER'):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 6; c.resolution_u = 24; c.use_fill_caps = True; s = c.splines.new(tipo)
    if tipo == 'BEZIER':
        s.bezier_points.add(len(P) - 1)
        for a, q in zip(s.bezier_points, P): a.co = q; a.handle_left_type = a.handle_right_type = 'AUTO'
    else:
        s.points.add(len(P) - 1)
        for a, q in zip(s.points, P): a.co = (*q, 1)
    s.use_cyclic_u = cerr; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
def forma(P, h, m, p=(0, 0, 0), rot=(0, 0, 0), bis=.03, agujeros=()):  # contorno plano con grosor
    c = bpy.data.curves.new('f', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = h / 2; c.bevel_depth = bis; c.bevel_resolution = 4
    for Q in (P, *agujeros): s = c.splines.new('POLY'); s.points.add(len(Q) - 1); s.use_cyclic_u = True; [setattr(a, 'co', (*q, 0, 1)) for a, q in zip(s.points, Q)]
    o = bpy.data.objects.new('f', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.location = p; o.rotation_euler = [rad(a) for a in rot]; return o
def redondo(w, h, r, n=8): return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [rad(a0 + 90 * i / n) for i in range(n + 1)]]
FU = None
def texto(s, p, t, m, rot=(90, 0, 0), h=.03, al='CENTER'):
    global FU
    FU = FU or bpy.data.fonts.load(os.path.join(T, 'rotulo_limpio.ttf')); c = bpy.data.curves.new('x', 'FONT'); c.body = s; c.font = FU; c.size = t; c.extrude = h; c.bevel_depth = min(.008, h * .3); c.align_x = al; c.align_y = 'CENTER'; o = bpy.data.objects.new('x', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.location = p; o.rotation_euler = [rad(a) for a in rot]; return o
def bien(p, s, m, rot=(90, 0, 0), h=.08): return forma([(-.5 * s, .02 * s), (-.34 * s, .19 * s), (-.12 * s, -.03 * s), (.36 * s, .46 * s), (.52 * s, .3 * s), (-.12 * s, -.36 * s)], h, m, p, rot, .02)

def escena(fondo, cam=(0, -10.5, 5.2), mira=(0, 0, 1.15), lente=52, sol=900, suelo=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); MAT.clear(); global FU; FU = None; S = bpy.context.scene
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = hexa(fondo); w.node_tree.nodes['Background'].inputs[1].default_value = .75
    # fondo infinito: suelo que sube en curva
    n, R = 24, 4; P = [(-9, 0)] + [(-9 + 13 + R * math.sin(rad(90 * i / n)), R - R * math.cos(rad(90 * i / n))) for i in range(n + 1)] + [(-9 + 13 + R, 16)]
    def f(b):
        A = [b.verts.new((-22, y, z)) for y, z in P]; B = [b.verts.new((22, y, z)) for y, z in P]
        for i in range(len(P) - 1): b.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    pon(malla('fondo', f), mat(suelo or fondo, .9))
    def area(p, a, e, t, c=(1, 1, 1)): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = t; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(a) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    area((-5.5, -5, 8.5), (0, 0, .8), sol, 2.6, (1, .95, .87)); area((7, -3, 4.5), (0, 0, 1), sol * .28, 5, (.82, .9, 1)); area((2, 5, 7), (0, 0, 1), sol * .4, 3)
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); S.collection.objects.link(o); S.camera = o; o.location = cam; o.rotation_euler = (Vector(mira) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); c.lens = lente; c.dof.use_dof = True; c.dof.focus_distance = (Vector(mira) - Vector(cam)).length - .6; c.dof.aperture_fstop = 3.2; return o
def traza(n, w=960, h=600, spp=None):
    S = bpy.context.scene; S.render.engine = 'CYCLES'; c = S.cycles; c.samples = spp or SPP; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 7; c.caustics_reflective = c.caustics_refractive = False; S.render.resolution_x, S.render.resolution_y = w, h; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .25; S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(OUT, n + '.png'); bpy.ops.render.render(write_still=True)
BL, NE, AM, RO, AZ, VE, MO, NA = '#f6f4ee', '#1b1f33', '#ffc22e', '#ff4f8b', '#2f6bff', '#19b987', '#7a4dff', '#ff7a2e'

def nexthop():
    escena('#1c6f8c', cam=(-1.6, -11.2, 8.6), mira=(0, 0, .5), lente=50); caja((0, 0, 0), (8.2, 5.2, .28), mat('#e8efe9', .7), .14); random.seed(7)
    for x in (-2.7, -.9, .9, 2.7): caja((x, 0, .275), (.34, 5.0, .02), mat('#c3ccd2', .8), .005)
    for y in (-1.25, .35, 1.75): caja((0, y, .275), (8.0, .34, .025), mat('#c3ccd2', .8), .005)
    for i, x in enumerate((-3.4, -1.8, 0, 1.8, 3.4)):
        for j, (y, d) in enumerate(((-1.95, .85), (-.45, 1.0), (1.05, .85), (2.2, .4))):
            if (i, j) in ((2, 1), (3, 2)): caja((x, y, .27), (1.2, d, .06), mat('#79bf7e', .9), .02); [(cil((x + a, y + b, .3), .04, .16, mat('#8a5a3a'), 0), bola((x + a, y + b, .62), .2, mat('#3f9a5a', .8))) for a, b in ((-.36, .16), (.1, -.2), (.4, .2))]; continue
            for k in range(2): h = random.uniform(.35, 1.05) * (1.2 if j > 1 else .8); c = random.choice(['#ffffff', '#f3e3cf', '#f7c6a5', '#fff4da', '#e9d9f2', '#f0a58a']); X = x - .3 + k * .6; caja((X, y, .27), (.54, d * .9, h), mat(c, .6), .035); caja((X, y, .27 + h), (.3, d * .4, .06), mat(NE, .6), .015); [caja((X - .13 + a * .26, y - d * .45 - .004, .42 + b * .22), (.12, .02, .12), mat('#5b7fa3', .2), .004) for a in range(2) for b in range(int((h - .15) / .22))]
    Q = [(-2.7, -1.25), (-.9, .35), (.9, -1.25), (2.7, 1.75)]
    for a, b in zip(Q, Q[1:]):
        for i in range(17): u = i / 16; h = math.sin(math.pi * u) * 1.45; bola((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, .5 + h), .065, mat(AM, .3, e=1.1))
    for i, (x, y) in enumerate(Q): c = mat([RO, AM, RO, VE][i], .25, coat=.6); cil((x, y, .3), .0, .62, c, 0, r2=.22); bola((x, y, 1.1), .34, c); bola((x, y - .27, 1.17), .14, mat(BL, .4)); toro((x, y, .3), .3, .035, mat(BL, .4, e=.4))
    traza('nexthop')
def bidatia():
    escena('#5a3fc0', mira=(0, 0, 1.25)); H = [.9, 1.35, 1.1, 1.75, 1.5, 2.9, 1.55, 1.9]; caja((0, .2, 0), (8, 2.2, .22), mat('#efeafd', .5), .1)
    for i, h in enumerate(H): X = -3.15 + i * .9; mal = i == 5; caja((X, .3, .22), (.62, .62, h), mat('#ff4d3d' if mal else ['#8fe3c8', '#7ec8ff'][i % 2], .28, coat=.5), .07); (None if mal else (cil((X, -.68, .4), .23, .09, mat(VE, .4), .02, (74, 0, 0)), bien((X, -.75, .46), .3, mat(BL, .4), (74, 0, 0), .04)))
    X = -3.15 + 5 * .9; cil((X, -.68, .4), .23, .09, mat('#ff4d3d', .4), .02, (74, 0, 0)); texto('!', (X, -.76, .455), .34, mat(BL, .4), (74, 0, 0), .02); tubo([(-3.9, -.05, 2.35), (X - .55, -.05, 2.35)], .025, mat(BL, .4), tipo='POLY'); tubo([(X + .55, -.05, 2.35), (3.9, -.05, 2.35)], .025, mat(BL, .4), tipo='POLY')
    toro((X, -.7, 2.45), .92, .1, mat(NE, .25, coat=.8), (82, 0, 0)); d = cil((X, -.7, 2.42), .86, .05, mat('#dff1ff', .02, tr=1), .01, (82, 0, 0)); tubo([(X + .68, -.82, 1.8), (X + 1.45, -1.05, 1.02)], .15, mat(AM, .3, coat=.6), tipo='POLY'); traza('bidatia')
def carrera():
    escena('#d8432b', cam=(-5.6, -8.2, 3.3), mira=(.1, .1, .75), lente=52, suelo='#4a4e59'); r = mat(AM, .22, coat=1); n = mat(NE, .4); go = mat('#17181d', .75); W = mat(BL, .5)
    for i in range(16): caja((-7.5 + i, 2.35, 0), (1, .62, .09), mat('#e8322a' if i % 2 else '#ffffff', .6), .02); 
    [caja((-6 + i * 2.6, -2.2, .001), (1.5, .14, .006), W, 0) for i in range(6)]
    # coche: morro hacia -x
    forma([(-3.05, .1), (-2.95, .3), (-1.3, .62), (-.75, .66), (-.55, .55), (.35, .55), (.55, .98), (.95, 1.02), (2.35, .55), (2.45, .22), (-.9, .12)], .34, r, (0, 0, .1), (90, 0, 0), .09)
    for s in (-1, 1):
        caja((.72, s * .58, .16), (1.75, .62, .42), r, .16); caja((-.16, s * .6, .24), (.05, .46, .26), n, .02); caja((.7, s * .9, .22), (1.2, .012, .16), W, 0)
        for x, R, a in ((-1.75, .4, .34), (1.75, .43, .42)):
            cil((x, s * 1.02, R - a / 2), R, a, go, .09, (90, 0, 0)); toro((x, s * (1.02 + a / 2), R), R * .78, .025, mat('#ff3b30', .4), (90, 0, 0)); cil((x, s * (1.02 + a * .5 - .02) - .03, R - .03), R * .5, .07, mat('#c9ccd4', .25, 1), .01, (90, 0, 0)); tubo([(x, s * .2, .42), (x, s * .9, R)], .03, n, tipo='POLY')
        caja((-2.95, s * .98, .06), (.55, .04, .26), n, .02); caja((2.45, s * .72, .3), (.62, .04, .78), n, .03)
    caja((-2.92, 0, .08), (.5, 1.95, .05), W, .02, (0, 6, 0)); caja((-2.72, 0, .17), (.26, 1.9, .04), r, .02, (0, 12, 0)); caja((2.5, 0, .92), (.42, 1.44, .06), W, .02, (0, -10, 0)); caja((2.6, 0, .72), (.3, 1.4, .05), r, .02, (0, -10, 0))
    bola((.05, 0, .9), .24, mat(RO, .2, coat=1), (1.1, 1, 1)); caja((-.13, 0, .86), (.16, .34, .1), mat('#14161c', .1), .03); tubo([(.42, .3, .72), (-.05, .32, 1.1), (-.5, .12, 1.12), (-.62, 0, .74)], .035, n); tubo([(.42, -.3, .72), (-.05, -.32, 1.1), (-.5, -.12, 1.12), (-.62, 0, .74)], .035, n); [texto('27', (.95, s * .7, .92), .42, W, (90, 0, 0 if s < 0 else 180), .01) for s in (-1,)]
    for i, c in enumerate(('#ff3b30', '#ffd23f', '#ffffff')): x, y = [(4.0, .95), (4.7, 1.3), (4.35, 1.1)][i]; z = .3 if i > 1 else 0; cil((x, y, z), .46, .3, go, .09); toro((x, y, z + .29), .33, .03, mat(c, .4))
    traza('carrera')
def columnas():
    escena('#0f8a68', cam=(-1.2, -12, 5.4), mira=(0, 0, 1.55)); C = [AZ, AM, RO, MO, '#38d0ff', NA]; caja((0, .35, 0), (7.4, 1.5, .2), mat('#e7f3ee', .5), .08)
    for x in [-3.6 + 1.2 * i for i in range(7)]: caja((x, .35, .2), (.07, 1.2, 3.15), mat('#dfe7ea', .3, .4), .02)
    caja((0, .35, 3.35), (7.4, 1.5, .14), mat('#e7f3ee', .5), .06); random.seed(3)
    for i, c in enumerate(C):
        y = -1.15 if i == 2 else .35; X = -3 + 1.2 * i
        for k in range(5): caja((X, y, .22 + k * .61), (.92, .92, .55), mat(c, .26 if i == 2 else .36, coat=.6, e=.12 if i == 2 else 0), .1); [caja((X - .22 + q * .16, y - .465, .4 + k * .61), (.1, .012, random.uniform(.08, .24)), mat(BL, .5), 0) for q in range(3)]
    traza('columnas')
def aventura():
    escena('#3aa0e6', cam=(-.6, -12, 5.8), mira=(.1, 0, 1.15))
    # mapa plegado
    for i in range(4): forma([(-.6, -.95), (.6, -.95), (.6, .95), (-.6, .95)], .02, mat(['#f4ecd0', '#e9dfbd'][i % 2], .8), (-1.95 + i * 1.12, -1.55, .24), (0, 14 if i % 2 else -14, 0), .004)
    tubo([(-2.3, -1.9, .42), (-1.5, -1.1, .42), (-.4, -1.8, .42), (.4, -1.2, .42), (1.4, -1.6, .42)], .035, mat(RO, .5)); cil((1.4, -1.6, .42), 0, .45, mat(RO, .3), 0, r2=.17); bola((1.4, -1.6, 1.0), .24, mat(RO, .25, coat=.7))
    # calendario
    caja((-2.35, .75, 0), (2.5, .55, .1), mat('#d9dee8', .5), .04); caja((-2.35, .75, .1), (2.4, .16, 2.35), mat(BL, .6), .08, (-9, 0, 0)); caja((-2.35, .62, 1.95), (2.4, .2, .52), mat('#f0453a', .4), .08, (-9, 0, 0)); [toro((-3.1 + i * .5, .58, 2.52), .11, .03, mat('#b9c0cc', .25, 1), (90, 90, 0)) for i in range(4)]
    for r in range(4):
        for c in range(6): v = (r, c) in ((1, 2), (1, 3), (1, 4)); caja((-3.26 + c * .365, .59 - .155 * (.35 + r * .36) + .13, .4 + (3 - r) * .37), (.27, .05, .27), mat(VE if v else '#e3e7f0', .5), .04, (-9, 0, 0))
    # mochila
    y = mat(AM, .55); caja((1.75, .9, 0), (1.75, 1.05, 2.3), y, .42, seg=8); caja((1.75, .32, .18), (1.3, .45, 1.05), mat('#f0a80f', .55), .2, seg=6); tubo([(1.2, .02 + .06, 1.0), (1.75, .04, 1.03), (2.3, .08, 1.0)], .03, mat(NE, .5)); tubo([(1.05, .36, 1.75), (1.75, .33, 1.92), (2.45, .36, 1.75)], .035, mat(NE, .5)); tubo([(1.5, .9, 2.25), (1.5, .9, 2.6), (2.0, .9, 2.6), (2.0, .9, 2.25)], .06, mat(NE, .5)); cil((1.75, .9, 2.28), .32, 2.1, mat('#2b7a5c', .8), .1, (0, 90, 0)).location = (1.75, 1.2, 2.55)
    # brújula y montañas
    cil((3.0, -1.35, 0), .55, .2, mat('#c8963a', .25, 1), .05); cil((3.0, -1.35, .19), .47, .03, mat(BL, .5), .005); forma([(-.09, 0), (0, .38), (.09, 0)], .02, mat('#f0453a', .4), (3.0, -1.35, .25), (0, 0, -35), .003); forma([(-.09, 0), (0, -.38), (.09, 0)], .02, mat(NE, .4), (3.0, -1.35, .25), (0, 0, -35), .003)
    for x, h, r in ((-5.2, 2.6, 2.2), (4.7, 3.3, 2.5), (6.9, 2.4, 2)): cil((x, 4.6, 0), r, h, mat('#e8f4ff', .8), 0, r2=0, n=6)
    traza('aventura')
def vortex():
    escena('#e23a78', cam=(0, -12, 5.2), mira=(.1, 0, 1.6)); cr = mat(BL, .28, coat=.8); d = mat(NE, .35, coat=.5)
    # auricular flotando sobre su base, con ondas
    caja((-1.6, .4, 0), (2.9, 2.0, .6), d, .28, seg=8); caja((-1.6, .4, .58), (2.2, 1.3, .25), d, .12); cil((-1.6, -.3, .78), .5, .1, mat(BL, .5), .03, (18, 0, 0)); [bola((-1.6 + .34 * math.cos(a), -.33 + .32 * math.cos(rad(18)) * math.sin(a), .89 + .1 * math.sin(a)), .055, d) for a in [math.tau * i / 10 for i in range(10)]]
    G = [(-3.0, .3, 2.05), (-2.55, .3, 2.62), (-1.6, .3, 2.82), (-.65, .3, 2.62), (-.2, .3, 2.05)]; tubo(G, .25, cr); [cil((x, .3, 1.72), .46, .42, cr, .14) for x in (-3.0, -.2)]; [cil((x, .3, 1.62), .34, .14, d, .03) for x in (-3.0, -.2)]
    for i in range(4): R = .55 + i * .42; tubo([(.3 + R * math.cos(a), .3, 2.05 + R * math.sin(a)) for a in [rad(-48 + 12 * k) for k in range(9)]], .07, mat(AM, .3, e=.8 - i * .15))
    caja((2.75, .5, 0), (1.95, .18, 2.05), mat(BL, .5), .09, (-10, 0, 0)); caja((2.75, .37, 1.65), (1.95, .2, .42), mat(VE, .4), .08, (-10, 0, 0)); bien((2.75, .3, .92), 1.05, mat(VE, .3, coat=.6), (80, 0, 0), .1)
    traza('vortex')
def preply():
    escena('#1e5bd6', cam=(0, -13.2, 5.0), mira=(-.25, 0, 2.1)); C = ['#ffd27a', '#ffb347', '#ff8f5a', '#ff6b8a', '#ff4f8b']; N = ['A1', 'A2', 'B1', 'B2', 'C1']
    for i in range(5): h = .45 + i * .48; X = -2.9 + i * 1.12; caja((X, .3, 0), (1.06, 1.35, h), mat(C[i], .4, coat=.4), .09); texto(N[i], (X, -.39, h - .26), .36, mat(BL, .4), (90, 0, 0), .02)
    def bocadillo(p, w, h, c, L, s=1): o = forma(redondo(w, h, .26), .3, mat(c, .32, coat=.6), p, (88, 0, 0), .06); forma([(-.2 * s, -h / 2 + .06), (.26 * s, -h / 2 + .06), (-.32 * s, -h / 2 - .42)][::s], .3, mat(c, .32, coat=.6), p, (88, 0, 0), .04); texto(L, (p[0], p[1] - .24, p[2] + .02), h * .56, mat(NE if c == BL else BL, .4), (88, 0, 0), .03)
    bocadillo((-2.55, .2, 2.2), 1.75, 1.0, BL, 'Hola'); bocadillo((-.55, .5, 3.15), 1.7, 1.0, VE, 'Hello', -1)
    g = mat('#ffcf4a', .16, 1); X, Z = -2.9 + 4 * 1.12, 2.37; caja((X - .96 + .96, .3, Z), (.62, .62, .2), mat(NE, .4), .04); cil((X, .3, Z + .2), .09, .4, g, .02); o = bola((X, .3, Z + 1.0), .46, g, (1, 1, 1.05)); cil((X, .3, Z + 1.0), .47, .42, g, .05, r2=.56); toro((X, .3, Z + 1.42), .53, .045, g); [tubo([(X + s * .45, .3, Z + 1.3), (X + s * .92, .3, Z + 1.2), (X + s * .78, .3, Z + .78), (X + s * .36, .3, Z + .72)], .055, g) for s in (-1, 1)]; traza('preply')
def persona(n, pose=None, vale=None):
    """un avatar de Rocketbox como malla fija; vale(grupos) elige qué vértices se quedan"""
    import glob, numpy as np
    pre = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=glob.glob(f'{RB}/Assets/Avatars/*/{n}/Export/{n}.fbx')[0], use_image_search=False); nu = [o for o in bpy.data.objects if o not in pre]; arm = next(o for o in nu if o.type == 'ARMATURE'); ob = next(o for o in nu if o.type == 'MESH' and len(o.data.vertices) > 1500)
    if arm.animation_data: arm.animation_data_clear()
    bpy.context.view_layer.update(); H = {b.name: arm.matrix_world @ b.head for b in arm.pose.bones}
    if pose: pose(arm); bpy.context.view_layer.update(); H = {b.name: arm.matrix_world @ b.head for b in arm.pose.bones}
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(ob.matrix_world); q = bpy.data.objects.new('persona', me); bpy.context.scene.collection.objects.link(q)
    if vale:
        gn = [g.name for g in ob.vertex_groups]; mal = [v.index for v in ob.data.vertices if not vale([(gn[g.group], g.weight) for g in v.groups], ob.matrix_world @ v.co)]; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in mal], context='VERTS'); b.to_mesh(me); b.free()
    tx = os.path.dirname(os.path.dirname(glob.glob(f'{RB}/Assets/Avatars/*/{n}/Export/{n}.fbx')[0])) + '/Textures'
    for i, m0 in enumerate(list(me.materials)):
        k = next((k for k in ('head', 'body', 'opacity') if k in m0.name.lower()), 'body'); m = bpy.data.materials.new('p_' + k); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(glob.glob(f'{tx}/*_{k}_color.tga')[0]); L.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; b.inputs['Subsurface Weight'].default_value = .12 if k != 'opacity' else 0; b.inputs['Subsurface Scale'].default_value = .03
        if k == 'opacity': L.new(im.outputs[1], b.inputs['Alpha'])
        elif glob.glob(f'{tx}/*_{k}_normal.tga'): j = N.new('ShaderNodeTexImage'); j.image = bpy.data.images.load(glob.glob(f'{tx}/*_{k}_normal.tga')[0]); j.image.colorspace_settings.name = 'Non-Color'; nm = N.new('ShaderNodeNormalMap'); L.new(j.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs['Normal'])
        me.materials[i] = m
    for o in nu: bpy.data.objects.remove(o, do_unlink=True)
    return q, H
def caras():
    from bpy_extras.object_utils import world_to_camera_view as wc
    cam = escena('#f2b98f', cam=(0, -9, 2.3), mira=(0, 0, 2.0), lente=62); q, H = persona(os.environ.get('CARA', 'Male_Adult_08')); c = H['Bip01 Head']; k = 8.6
    q.data.transform(Matrix.Translation((0, .2, 2.05)) @ Matrix.Scale(k, 4) @ Matrix.Translation(-(c + Vector((0, 0, .07))))); q.data.update(); bpy.context.view_layer.update(); ys = min(v.co.y for v in q.data.vertices if v.co.z > 1.4 and abs(v.co.x) < 1)
    # primera pasada: la cara tal cual, para saber de qué color va cada bloque
    traza('_cara', spp=8); S = bpy.context.scene; im = bpy.data.images.load(os.path.join(OUT, '_cara.png')); import numpy as np; A = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[..., :3]; L = .29
    for i in range(-2, 3):
        for j in range(-2, 3):
            p = Vector((i * L * .93, ys - .1, 1.93 + j * L * .93))
            if abs(i) + abs(j) > 3: continue
            u = wc(S, cam, p); x, y = int(u.x * im.size[0]), int(u.y * im.size[1]); col = A[max(0, y - 14):y + 14, max(0, x - 14):x + 14].mean((0, 1)); random.seed(i * 9 + j); caja((p.x, p.y + random.uniform(-.12, .1), p.z - L / 2), (L * .9, L * .9, L * .9), mat(tuple(((v + .055) / 1.055) ** 2.4 if v > .04 else v / 12.92 for v in col) + (1,), .35, coat=.4), .05)
    for sx in (-1, 1):
        for sz in (-1, 1): tubo([(sx * .85, ys - .4, 2.02 + sz * 1.3), (sx * 1.35, ys - .4, 2.02 + sz * 1.3), (sx * 1.35, ys - .4, 2.02 + sz * .8)], .055, mat(MO, .3, e=.8), tipo='POLY')
    traza('caras'); os.remove(os.path.join(OUT, '_cara.png'))
def signos():
    escena('#7a45e0', cam=(0, -10, 2.7), mira=(0, 0, 2.2), lente=60); D = {}
    def pose(arm):
        W = arm.matrix_world; P = arm.pose.bones; h = lambda n: W @ P['Bip01 R ' + n].head; ej = (h('Finger2') - h('Hand')).normalized(); an = (h('Finger1') - h('Finger4')).normalized(); no = ej.cross(an).normalized()
        if (h('Finger0') - h('Hand')).dot(no) < 0: no = -no    # el pulgar cae hacia la palma
        D.update(ej=ej, no=no)
        def gira(n, eje, g):
            b = P['Bip01 R ' + n]; m = W @ b.matrix; p = m.translation.copy(); b.matrix = W.inverted() @ (Matrix.Translation(p) @ Matrix.Rotation(rad(g), 4, eje) @ Matrix.Translation(-p) @ m); bpy.context.view_layer.update()
        # corazón y anular doblados hacia la palma; índice, meñique y pulgar estirados
        cv = ej.cross(no)
        for d in ('2', '3'):
            for n, g in ((d, 82), (d + '1', 95), (d + '2', 55)): gira('Finger' + n, cv, g)
        gira('Finger1', no, 0); gira('Finger0', no, 0)
    q, H = persona('Female_Adult_12', pose, lambda g, c: sum(w for n, w in g if n.startswith('Bip01 R ') and any(k in n for k in ('Hand', 'Finger', 'Forearm', 'ForeTwist'))) > .5)
    z, y = D['ej'], -D['no']; y = (y - z * y.dot(z)).normalized(); x = y.cross(z); R = Matrix((x, y, z)).to_4x4(); k = 13.6; o = (H['Bip01 R Hand'] + H['Bip01 R Finger2']) / 2; q.data.transform(Matrix.Translation((0, 0, 2.15)) @ Matrix.Rotation(rad(-6), 4, 'Y') @ Matrix.Rotation(rad(14), 4, 'Z') @ Matrix.Scale(k, 4) @ R @ Matrix.Translation(-o)); q.data.update()
    random.seed(5)
    for (X, Z), c in zip(((-2.4, 3.15), (2.45, 3.25), (-2.3, 1.25), (2.5, 1.3)), (AM, RO, '#38d0ff', VE)): [bola((X + random.gauss(0, .42), .6 + random.gauss(0, .4), Z + random.gauss(0, .34)), random.uniform(.09, .17), mat(c, .25, coat=.7)) for _ in range(20)]
    traza('signos')
SOLO = dict(caras=caras, signos=signos, nexthop=nexthop, bidatia=bidatia, carrera=carrera, columnas=columnas, aventura=aventura, vortex=vortex, preply=preply)
if __name__ == '__main__':
    for n in PIDE or SOLO: SOLO[n]()
