"""Escritor GLB mínimo y lectura de mallas de Blender."""
import json, struct
import numpy as np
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
