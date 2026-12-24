"""Prepara a la gente de la ciudad a partir de Microsoft Rocketbox (MIT): reduce mallas, junta texturas y traduce las
animaciones a un formato propio y compacto. Uso: python gente.py <rocketbox/Assets> <trabajo> avatar|clips <nombre…>
Cada pieza se guarda suelta en <trabajo>; gente_junta.py las une en assets/mundo/gente.{json,bin}."""
import bpy, sys, os, glob, json, math
import numpy as np
from mathutils import Matrix, Vector
R, T, que = sys.argv[1:4]; NOM = sys.argv[4:]
C = Matrix(((0, -1, 0, 0), (0, 0, 1, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))  # de Blender (mira a -y, z arriba) a la web (mira a +x, y arriba)
B = 'Bip01 '; LADO = ['Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Thigh', 'Calf', 'Foot', 'Toe0']
HUESOS = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{s} {n}' for s in 'LR' for n in LADO]
CARA = ['REye', 'LEye', 'MJaw', 'REyeBlinkTop', 'LEyeBlinkTop', 'REyeBlinkBottom', 'LEyeBlinkBottom', 'LMouthCorner', 'RMouthCorner']
def limpio(): bpy.ops.wm.read_factory_settings(use_empty=True)
def rig(M): l, r, _ = M.decompose(); return Matrix.LocRotScale(l, r, None)
def carga(f):
    pre = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f, use_image_search=False); nu = [o for o in bpy.data.objects if o not in pre]
    return [o for o in nu if o.type == 'ARMATURE'][0], [o for o in nu if o.type == 'MESH']
def f16(a): return np.asarray(a, np.float32)

def clips():
    out = {}
    for spec in NOM:  # nombre=archivo:inicio:fin:paso:bucle
        n, r = spec.split('='); arch, a, b, paso, modo = r.split(':'); limpio(); arm, _ = carga(glob.glob(f'{R}/Animations/*/{arch}.max.fbx')[0]); act = arm.animation_data.action; f0, f1 = act.frame_range; a = f0 + int(a); b = min(f1, f0 + int(b)) if int(b) else f1; paso = int(paso)
        fr = np.arange(a, b + .001, paso); dedos = {}; Q = []; H = []
        for f in fr:
            bpy.context.scene.frame_set(int(f)); W = {p.name: rig(C @ arm.matrix_world @ p.matrix) for p in arm.pose.bones}; q = []
            for h in HUESOS:
                p = arm.pose.bones[B + h].parent; L = W[B + h] if h == 'Pelvis' else W[p.name].inverted() @ W[B + h]; k = L.to_quaternion(); q.append((k.x, k.y, k.z, k.w))
            Q.append(q); H.append(W[B + 'Pelvis'].to_translation()[:])
            if f == fr[0]:
                for p in arm.pose.bones:
                    if 'Finger' in p.name: k = (W[p.parent.name].inverted() @ W[p.name]).to_quaternion(); dedos[p.name[6:]] = [round(v, 4) for v in (k.x, k.y, k.z, k.w)]
        Q = np.array(Q); H = np.array(H); dur = (b - a) / 30
        for i in range(1, len(Q)): s = np.sign((Q[i] * Q[i - 1]).sum(-1, keepdims=True)); Q[i] *= np.where(s == 0, 1, s)
        vel = 0
        if modo == 'anda':  # se quita el avance: queda el ciclo en el sitio
            av = (H[-1] - H[0]) / dur; vel = float(math.hypot(av[0], av[2])); t = np.linspace(0, dur, len(H)); H = H - t[:, None] * np.array([av[0], 0, av[2]]); print(n, 'avance', av)
            H[:, 0] -= H[:, 0].mean(); H[:, 2] -= H[:, 2].mean(); Q, H = Q[:-1], H[:-1]
        elif modo == 'bucle':  # el final se funde con el principio
            H[:, 0] -= H[0, 0]; H[:, 2] -= H[0, 2]; m = min(8, len(Q) // 4); N = len(Q) - m
            for i in range(m):
                k = (i + 1) / (m + 1); q0, q1 = Q[N + i], Q[i]; s = np.sign((q0 * q1).sum(-1, keepdims=True)); q = q0 * (1 - k) + q1 * s * k; Q[i] = q / np.linalg.norm(q, axis=-1, keepdims=True); H[i] = H[N + i] * (1 - k) + H[i] * k
            Q, H = Q[:N], H[:N]
        else: H[:, 0] -= H[0, 0]; H[:, 2] -= H[0, 2]
        out[n] = dict(fps=30 / paso, n=len(Q), vel=round(vel, 3)); np.savez(f'{T}/clip_{n}.npz', Q=np.round(Q * 32767).astype(np.int16), H=f16(H)); json.dump(dict(**out[n], dedos=dedos), open(f'{T}/clip_{n}.json', 'w')); print(n, out[n], 'cadera', H[:, 1].min().round(3), H[:, 1].max().round(3))

def avatar(n, prota):
    limpio(); arm, ms = carga(glob.glob(f'{R}/Avatars/*/{n}/Export/{n}.fbx')[0]); ob = ms[0]; me = ob.data; ded = json.load(open(f'{T}/clip_{"f" if "Female" in n else "m"}_quieta.json'))['dedos']
    rest = {b.name: rig(C @ arm.matrix_world @ b.matrix_local) for b in arm.data.bones}; pad = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
    # dedos relajados
    W = {}
    for b in arm.data.bones:
        p = pad[b.name]
        if not p: W[b.name] = rest[b.name]; continue
        L = rest[p].inverted() @ rest[b.name]; k = ded.get(b.name[6:]); L = Matrix.LocRotScale(L.to_translation(), type(L.to_quaternion())((k[3], k[0], k[1], k[2])), None) if k else L; W[b.name] = W[p] @ L
    DEF = {b: W[b] @ rest[b].inverted() for b in W}; P = C @ ob.matrix_world; VG = [g.name for g in ob.vertex_groups]; pesos = []
    for v in me.vertices:
        w = [(VG[g.group], g.weight) for g in v.groups if g.weight > 1e-4 and VG[g.group] in rest]; s = sum(x for _, x in w) or 1; p = P @ v.co; q = Vector((0, 0, 0))
        for b, x in w: q += (DEF[b] @ p) * (x / s)
        pesos.append(w); v.co = q
    ob.parent = None; ob.modifiers.clear(); ob.matrix_world = Matrix.Identity(4)
    # huesos que se guardan: los demás ceden su peso al antepasado más cercano
    HU = HUESOS + (CARA if prota else []); idx = {B + h: i for i, h in enumerate(HU)}
    def ant(b):
        while b not in idx: b = pad[b]
        return idx[b]
    me.shade_smooth() if hasattr(me, 'shade_smooth') else None
    mats = [s.material.name.lower() for s in ob.material_slots]; tipo = [2 if 'opac' in m else 1 if 'head' in m else 0 for m in mats]
    vg = ob.vertex_groups.new(name='_red'); cab = {VG.index(b) for b in rest if b in (B + 'Head',) or pad[b] == B + 'Head'} if True else set()
    for v in me.vertices: c = sum(g.weight for g in v.groups if g.group in cab); vg.add([v.index], max(0, min(1, 1 - .72 * c)), 'REPLACE')
    def saca(ratio, suf):
        m = ob.modifiers.new('t', 'TRIANGULATE')
        if ratio < 1: d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; d.vertex_group = '_red'; d.vertex_group_factor = 1.0
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); q.calc_loop_triangles(); uv = q.uv_layers[0].data; N = q.corner_normals; clave = {}; V = []; I = []; G = [g.name for g in ob.vertex_groups]
        lados = sorted(q.loop_triangles, key=lambda t: tipo[t.material_index] == 2)
        for t in lados:
            k = tipo[t.material_index]; u0 = [uv[l].uv for l in t.loops]; du, dv = math.floor(min(a[0] for a in u0) + 1e-4), math.floor(min(a[1] for a in u0) + 1e-4)
            for l, vi, u in zip(t.loops, t.vertices, u0):
                no = N[l].vector; c = (vi, round(u[0] - du, 4), round(u[1] - dv, 4), k, round(no.x, 1), round(no.y, 1), round(no.z, 1))
                if c not in clave: clave[c] = len(V); V.append((vi, u[0] - du, u[1] - dv, k, no.copy()))
                I.append(clave[c])
        pos = np.array([q.vertices[v[0]].co[:] for v in V]); nor = np.array([v[4][:] for v in V]); UV = np.array([[v[1], v[2]] for v in V]); K = np.array([v[3] for v in V]); si = np.zeros((len(V), 4), np.uint8); sw = np.zeros((len(V), 4), np.uint8)
        for i, v in enumerate(V):
            w = {}
            for g in q.vertices[v[0]].groups:
                b = G[g.group]
                if b in rest and g.weight > 1e-4: a = ant(b); w[a] = w.get(a, 0) + g.weight
            L = sorted(w.items(), key=lambda x: -x[1])[:4]; s = sum(x for _, x in L) or 1; r = [round(x / s * 255) for _, x in L]; r[0] += 255 - sum(r); si[i, :len(L)] = [a for a, _ in L]; sw[i, :len(L)] = r
        # tres recortes en fila: cuerpo, cabeza y pelo suelto (este a media altura)
        UV = np.clip(UV, 0, 1); A = np.empty_like(UV); s = np.array([1, 1, .5])[K] ; A[:, 0] = (np.array([0, 1, 2])[K] + UV[:, 0] * s) / 2.5; A[:, 1] = 1 - s + UV[:, 1] * s
        np.savez(f'{T}/av_{n}{suf}.npz', pos=f16(pos), nor=f16(nor), uv=f16(A), si=si, sw=sw, idx=np.array(I, np.uint16)); print(n, suf, len(V), 'vértices', len(I) // 3, 'triángulos', 'opaco hasta', sum(1 for t in lados if tipo[t.material_index] != 2)); op = sum(1 for t in lados if tipo[t.material_index] != 2) * 3; e.to_mesh_clear(); ob.modifiers.clear(); return op
    info = dict(op=[saca(1, '')] if prota else [saca(.34, ''), saca(.075, '_l')])
    P0 = []; IB = []
    for h in HU:
        b = B + h; p = pad[b]
        while p and p not in idx: p = pad[p]
        L = rest[b] if h == 'Pelvis' else rest[p].inverted() @ rest[b]; k = L.to_quaternion(); P0.append(dict(p=-1 if h == 'Pelvis' else idx[p], t=[round(v, 4) for v in L.to_translation()], q=[round(v, 5) for v in (k.x, k.y, k.z, k.w)]))
    info.update(huesos=P0, nombres=HU); json.dump(info, open(f'{T}/av_{n}.json', 'w'))
    # textura única
    from PIL import Image
    D = glob.glob(f'{R}/Avatars/*/{n}/Textures')[0]; S = 1024 if prota else 512; im = Image.new('RGBA', (S * 5 // 2, S), (0, 0, 0, 255)); g = lambda k: Image.open(glob.glob(f'{D}/*_{k}.tga')[0])
    im.paste(g('body_color').convert('RGB').resize((S, S), Image.LANCZOS), (0, 0)); im.paste(g('head_color').convert('RGB').resize((S, S), Image.LANCZOS), (S, 0))
    if glob.glob(f'{D}/*_opacity_color.tga'): im.paste(g('opacity_color').convert('RGBA').resize((S // 2, S // 2), Image.LANCZOS), (S * 2, 0))
    im.save(f'{T}/av_{n}.png')
    if prota:
        nm = Image.new('RGB', (S * 5 // 2, S), (128, 128, 255)); nm.paste(g('body_normal').convert('RGB').resize((S, S), Image.LANCZOS), (0, 0)); nm.paste(g('head_normal').convert('RGB').resize((S, S), Image.LANCZOS), (S, 0)); nm.save(f'{T}/av_{n}_n.png')
if que == 'clips': clips()
else:
    for n in NOM: avatar(n.strip('*'), n.endswith('*'))
