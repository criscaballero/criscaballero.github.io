"""Une las piezas que deja gente.py en assets/mundo/gente.{json,bin} y av_*.webp. Uso: python3 gente_junta.py <trabajo>"""
import sys, os, json, gzip, glob, subprocess
import numpy as np
from PIL import Image, ImageFilter
T = sys.argv[1]; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'mundo'); PROTA = 'Female_Adult_08'
AV = [PROTA, 'Female_Adult_01', 'Male_Adult_08', 'Female_Adult_03', 'Male_Adult_04', 'Business_Female_01', 'Business_Male_02', 'Female_Adult_14', 'Male_Adult_06', 'Female_Adult_12', 'Male_Adult_10', 'Male_Adult_12', 'Business_Male_06']
CL = ['f_anda', 'f_corre', 'f_quieta', 'f_quieta2', 'f_habla', 'f_sienta', 'f_mesa', 'f_saluda', 'f_trabaja', 'm_anda', 'm_quieta', 'm_quieta2', 'm_habla', 'm_sienta', 'm_mesa']
bin_ = bytearray(); J = dict(avatares=[], clips={}, escala=16000)
def mete(a):
    while len(bin_) % 4: bin_.append(0)
    o = len(bin_); bin_.extend(a.tobytes()); return o
def malla(f, op):
    d = np.load(f); n = len(d['pos']); return dict(n=n, i=len(d['idx']), op=op, pos=mete(np.round(d['pos'] * 16000).astype(np.int16)), nor=mete(np.round(d['nor'] * 127).astype(np.int8)), uv=mete(np.round(d['uv'] * 65535).astype(np.uint16)), si=mete(d['si']), sw=mete(d['sw']), idx=mete(d['idx']))
for a in AV:
    j = json.load(open(f'{T}/av_{a}.json')); J['avatares'].append(dict(n=a, sexo='f' if 'Female' in a else 'm', nombres=j['nombres'], huesos=j['huesos'], lod=[malla(f'{T}/av_{a}.npz', j['op'][0])] + ([malla(f'{T}/av_{a}_l.npz', j['op'][1])] if os.path.exists(f'{T}/av_{a}_l.npz') else [])))
for c in CL:
    d = np.load(f'{T}/clip_{c}.npz'); j = json.load(open(f'{T}/clip_{c}.json')); J['clips'][c] = dict(n=j['n'], fps=j['fps'], vel=j['vel'], q=mete(d['Q']), h=mete(np.round(d['H'] * 16000).astype(np.int16)))
open(f'{A}/gente.bin.gz', 'wb').write(gzip.compress(bytes(bin_), 9, mtime=0)); json.dump(J, open(f'{A}/gente.json', 'w'), separators=(',', ':'))
def dilata(im):  # color bajo lo transparente, para que el borde del pelo no se oscurezca
    a = np.array(im).astype(np.float32); al = a[..., 3:] / 255
    if al.min() > .99: return im
    pre = Image.fromarray(np.concatenate([a[..., :3] * al, al * 255], -1).astype(np.uint8), 'RGBA'); r = a[..., :3].copy(); hecho = al[..., 0] > .02
    for s in (2, 4, 8, 16, 32): b = np.array(pre.filter(ImageFilter.BoxBlur(s))).astype(np.float32); m = ~hecho & (b[..., 3] > 6); r[m] = b[m][:, :3] / b[m][:, 3:] * 255; hecho |= m
    a[..., :3] = np.clip(r, 0, 255); return Image.fromarray(a.astype(np.uint8))
def ropa(im):  # camiseta lisa y de otro color, ojos castaños
    a = np.array(im).astype(np.float32); s = 2560 / 1500; y0, y1, x0, x1 = [int(v * s) for v in (284, 372, 254, 346)]; H = y1 - y0; src = a[y1:y1 + H, x0:x1, :3][::-1].copy(); yy, xx = np.mgrid[0:H, 0:x1 - x0]; m = np.clip(np.minimum.reduce([yy, H - 1 - yy, xx, x1 - x0 - 1 - xx]) / 14, 0, 1)[..., None]; a[y0:y1, x0:x1, :3] = a[y0:y1, x0:x1, :3] * (1 - m) + src * m
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]] / s; r = a[..., :3]; gris = (r.max(-1) - r.min(-1)) < 34; tela = (X > 201) & (X < 398) & (Y < 470) & gris; l = r.mean(-1, keepdims=True) / 150; col = np.array([62, 84, 128]) * np.clip(l, 0, 1.6) ** 1.15; a[..., :3] = np.where(tela[..., None], col, r)
    d = np.hypot(X - 758, Y - 559); iris = (d < 11.5) & (a[..., :3].mean(-1) > 40); g = a[..., :3].mean(-1, keepdims=True) / 130; a[..., :3] = np.where(iris[..., None], np.array([112, 70, 40]) * np.clip(g, .3, 1.7), a[..., :3]); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
for a in AV:
    im = dilata(Image.open(f'{T}/av_{a}.png')); im = ropa(im) if a == PROTA else im; im.save(f'{A}/av_{a}.webp', quality=82 if a == PROTA else 74, method=6, exact=True)
Image.open(f'{T}/av_{PROTA}_n.png').crop((0, 0, 2048, 1024)).resize((1024, 512), Image.LANCZOS).save(f'{A}/av_{PROTA}_n.webp', quality=80, method=6)
print('bin', len(bin_), os.path.getsize(f'{A}/gente.bin.gz'), 'json', os.path.getsize(f'{A}/gente.json')); print({os.path.basename(f): os.path.getsize(f) // 1024 for f in sorted(glob.glob(f'{A}/av_*.webp'))})
