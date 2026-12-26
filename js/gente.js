// Las personas: mallas con esqueleto y animación capturada (avatares Microsoft Rocketbox, licencia MIT).
// La multitud se dibuja en grupos por avatar; quien pasea mezcla sus poses aquí, hueso a hueso.
import * as THREE from 'three';
import { matGente } from './luz.js';

const mezcla = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), PI = Math.PI, NH = 22;
const Q = () => new THREE.Quaternion(), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), M4 = () => new THREE.Matrix4();

async function lee(raiz) {
  const [J, crudo] = await Promise.all([fetch(raiz + 'gente.json').then(r => r.json()), fetch(raiz + 'gente.bin.gz').then(r => r.arrayBuffer())]), c = new Uint8Array(crudo, 0, 2);
  const B = c[0] === 0x1f && c[1] === 0x8b ? await new Response(new Blob([crudo]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : crudo; // algún servidor ya lo entrega descomprimido
  const i16 = (o, n) => new Int16Array(B, o, n), clips = {};
  for (const k in J.clips) { const d = J.clips[k], q = Float32Array.from(i16(d.q, d.n * NH * 4), v => v / 32767), h = Float32Array.from(i16(d.h, d.n * 3), v => v / J.escala); clips[k] = { ...d, q, h, dur: d.n / d.fps, sexo: k[0], paso: d.vel * d.n / d.fps }; }
  const geo = d => { const g = new THREE.BufferGeometry(), pos = Float32Array.from(i16(d.pos, d.n * 3), v => v / J.escala); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(B, d.nor, d.n * 3), 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(B, d.uv, d.n * 2), 2, true)); g.setAttribute('aSi', new THREE.BufferAttribute(new Uint8Array(B, d.si, d.n * 4), 4)); g.setAttribute('aSw', new THREE.BufferAttribute(new Uint8Array(B, d.sw, d.n * 4), 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(B, d.idx, d.i), 1)); g.boundingSphere = new THREE.Sphere(V(0, .9, 0), 1.6); return g; };
  return { avatares: J.avatares.map(a => ({ ...a, geos: a.lod.map(geo) })), clips };
}

// esqueleto de un avatar: de rotaciones locales a matrices de piel
function esqueleto(a) {
  const H = a.huesos, n = H.length, P = H.map(h => h.p), T = H.map(h => V(...h.t)), R = H.map(h => new THREE.Quaternion(...h.q)), W = H.map(M4), I = H.map(M4), uno = V(1, 1, 1), L = M4(), idx = Object.fromEntries(a.nombres.map((k, i) => [k, i]));
  const monta = (q, cad) => { for (let i = 0; i < n; i++) { L.compose(i ? T[i] : cad, q[i], uno); if (P[i] < 0) W[i].copy(L); else W[i].multiplyMatrices(W[P[i]], L); } return W; };
  monta(R, T[0]); W.forEach((w, i) => I[i].copy(w).invert());
  const S = M4(), escribe = (out, o) => { for (let i = 0; i < n; i++) { const e = S.multiplyMatrices(W[i], I[i]).elements; let k = o + i * 12; out[k++] = e[0]; out[k++] = e[4]; out[k++] = e[8]; out[k++] = e[12]; out[k++] = e[1]; out[k++] = e[5]; out[k++] = e[9]; out[k++] = e[13]; out[k++] = e[2]; out[k++] = e[6]; out[k++] = e[10]; out[k] = e[14]; } };
  return { n, P, T, R, W, monta, escribe, idx, alto: T[0].y };
}
const texHuesos = (d, w, h) => { const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t; };

export async function creaGente(w, tex) {
  const D = await lee(w.RAIZ), rep = n => { const t = tex(n, false, false); return t; }, CAB = { f: .9233, m: 0 };
  // ---------- multitud ----------
  const grupo = new THREE.Group(), tipos = [], CAP = 64; w.esc.add(grupo);
  for (const a of D.avatares.slice(1)) {
    const E = esqueleto(a), cl = Object.keys(D.clips).filter(k => k[0] === a.sexo), filas = {}, N = cl.reduce((s, k) => s + D.clips[k].n, 0), dat = new Float32Array(N * NH * 12), q = Array.from({ length: E.n }, Q), cad = V(); let f = 0;
    for (const k of cl) { const c = D.clips[k]; filas[k] = f; for (let i = 0; i < c.n; i++, f++) { for (let b = 0; b < NH; b++) q[b].fromArray(c.q, (i * NH + b) * 4); cad.fromArray(c.h, i * 3); E.monta(q, cad); E.escribe(dat, f * NH * 12); } }
    const tx = texHuesos(dat, NH * 3, N), mapa = rep('av_' + a.n), mallas = a.geos.map((g, l) => { const mat = matGente(mapa, tx, { varios: true, pesos: l ? 2 : 4, doble: l === 0 }), m = new THREE.InstancedMesh(g, mat, CAP), al = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4), an = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4); al.setUsage(THREE.DynamicDrawUsage); an.setUsage(THREE.DynamicDrawUsage); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aLuz', al); g.setAttribute('aAnim', an); m.frustumCulled = false; m.count = 0; grupo.add(m); return { m, al, an, n: 0 }; });
    tipos.push({ n: a.n, sexo: a.sexo, filas, mallas });
  }
  // sombra de contacto de todos
  const NS = 320, gS = new THREE.PlaneGeometry(.95, .95).rotateX(-PI / 2), mS = new THREE.MeshBasicMaterial({ map: w.halo, transparent: true, opacity: .5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -4 }); mS.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'diffuseColor = vec4(vec3(0.0), smoothstep(0.0, 0.55, texture2D(map, vMapUv).a)*opacity);'); };
  const som = new THREE.InstancedMesh(gS, mS, NS); som.frustumCulled = false; som.renderOrder = 3; som.count = 0; grupo.add(som);
  const LIM = [9, 17, 30][w.nivel] ?? 17, M = M4(), dir = V();
  let lista = []; const luzCiudad = [];
  // p: { a: avatar, x, y, z, r, clip, vel?, fase, luz: [4], s, sin: sin sombra }
  function pinta(cam, sitio = 0) {
    for (const t of tipos) for (const l of t.mallas) l.n = 0; let ns = 0; cam.getWorldDirection(dir); const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z;
    for (const p of lista) {
      if (p.oculta) continue; const dx = p.x - cx, dy = p.y + .9 - cy, dz = p.z - cz, d = Math.hypot(dx, dy, dz); if (d > 210 || dx * dir.x + dy * dir.y + dz * dir.z < -2.5) continue;
      const T = tipos[p.a % tipos.length], l = T.mallas[d < LIM * (cam.fov < 40 ? 1.5 : 1) || T.mallas.length < 2 ? 0 : 1]; if (l.n >= CAP) continue; const i = l.n++, s = p.s || 1, c = Math.cos(p.r) * s, q = Math.sin(p.r) * s, e = l.m.instanceMatrix.array, o = i * 16;
      e[o] = c; e[o + 1] = 0; e[o + 2] = -q; e[o + 3] = 0; e[o + 4] = 0; e[o + 5] = s; e[o + 6] = 0; e[o + 7] = 0; e[o + 8] = q; e[o + 9] = 0; e[o + 10] = c; e[o + 11] = 0; e[o + 12] = p.x; e[o + 13] = p.y; e[o + 14] = p.z; e[o + 15] = 1; l.al.array.set(p.luz, i * 4);
      const k = T.sexo + '_' + p.clip, C = D.clips[k] || D.clips[T.sexo + '_quieta'], A = l.an.array; A[i * 4] = T.filas[k] ?? T.filas[T.sexo + '_quieta']; A[i * 4 + 1] = C.n; A[i * 4 + 2] = C.fps * (p.vel && C.vel ? p.vel / C.vel : 1); A[i * 4 + 3] = p.fase || 0;
      if (ns < NS && !p.sin && d < 90) som.setMatrixAt(ns++, M.makeTranslation(p.x, (p.suelo ?? p.y) + .035, p.z));
    }
    for (const t of tipos) for (const l of t.mallas) { l.m.count = l.n; l.m.visible = l.n > 0; if (l.n) { l.m.instanceMatrix.needsUpdate = l.al.needsUpdate = l.an.needsUpdate = true; } } som.count = ns; som.visible = ns > 0; som.instanceMatrix.needsUpdate = true;
  }
  const deSexo = { f: tipos.map((t, i) => i).filter(i => tipos[i].sexo === 'f'), m: tipos.map((t, i) => i).filter(i => tipos[i].sexo === 'm') }, porNombre = n => tipos.findIndex(t => t.n === n);
  return { D, tipos, deSexo, porNombre, grupo, pinta, get lista() { return lista; }, set lista(v) { lista = v; }, rep };
}

// ---------- quien pasea ----------
export function creaProtagonista(w, tr, som) {
  const G = w.gente, { D } = G, a = D.avatares[0], E = esqueleto(a), g = new THREE.Group(), n = E.n, dat = new Float32Array(n * 12), tx = texHuesos(dat, n * 3, 1), mat = matGente(G.rep('av_' + a.n), tx, { normales: (() => { const t = w.tex('av_' + a.n + '_n', true, false); return t; })(), doble: true });
  mat.normalScale.set(.8, .8); if (w.nivel) mat.alphaToCoverage = false; const piel = new THREE.Mesh(a.geos[0], mat); piel.frustumCulled = false; g.add(piel); w.actores.add(g); const ix = E.idx, C = k => D.clips['f_' + k];
  // la mochila amarilla y lo que lleve en la mano siguen a su hueso
  const mAcc = w.sitio(); mAcc.userData.sitio = mat.userData.sitio; const cuelga = h => { const q = new THREE.Group(); q.matrixAutoUpdate = false; g.add(q); return { q, h: ix[h] }; }, esp = cuelga('Spine2'), man = cuelga('R Hand');
  const colg = [esp, man], redondo = (x, y, z, r, c, rug = .75) => { const s = new THREE.Shape(), X = x / 2 - r, Y = y / 2 - r; s.absarc(X, Y, r, 0, PI / 2); s.absarc(-X, Y, r, PI / 2, PI); s.absarc(-X, -Y, r, PI, PI * 1.5); s.absarc(X, -Y, r, PI * 1.5, PI * 2); const b = Math.min(.028, z * .3), e = new THREE.ExtrudeGeometry(s, { depth: z - b * 2, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 3, curveSegments: 7 }); e.translate(0, 0, -z / 2 + b); e.deleteAttribute('uv'); return w.pinta(e, c, rug); };
  // se modela en el espacio de la persona de pie (mira a +x) y se pasa al del hueso
  E.monta(E.R, E.T[0]); const inv = M4().copy(E.W[ix.Spine2]).invert(), mochila = new THREE.Group(); mochila.applyMatrix4(inv); esp.q.add(mochila); const pB = E.W[ix.Spine2].elements, yB = pB[13], xB = pB[12];
  const caja = (x, y, z, r, c, px, py, pz, ry = -PI / 2) => { const m = new THREE.Mesh(redondo(x, y, z, r, c), mAcc); m.position.set(px, py, pz); m.rotation.y = ry; mochila.add(m); return m; };
  caja(.27, .38, .13, .075, '#f2b01e', xB - .165, yB - .02, 0); caja(.21, .17, .06, .04, '#e09c10', xB - .245, yB - .1, 0); caja(.12, .012, .015, .005, '#2b2f3a', xB - .28, yB - .035, 0);
  for (const s of [-1, 1]) { const c = new THREE.CatmullRomCurve3([[-.12, .13, .085], [-.03, .185, .092], [.075, .12, .1], [.1, 0, .105], [.05, -.13, .13], [-.08, -.17, .1]].map(([x, y, z]) => V(xB + x, yB + y, z * s))), t = new THREE.TubeGeometry(c, 24, .013, 6); const m = new THREE.Mesh(w.pinta(t, '#d99a12', .8), mAcc); mochila.add(m); }
  const cono = new THREE.Group(); cono.add(new THREE.Mesh(w.pinta(new THREE.ConeGeometry(.032, .12, 14).rotateX(PI), '#c98a48', .8), mAcc)); for (const [y, c, r] of [[.07, '#ff9ec4', .042], [.12, '#ffe08a', .034]]) { const b = new THREE.Mesh(w.pinta(new THREE.SphereGeometry(r, 16, 12), c, .45), mAcc); b.position.y = y; cono.add(b); } cono.visible = false; man.q.add(cono);
  const cuch = new THREE.Group(); for (const [ge, c, x, y] of [[new THREE.CapsuleGeometry(.0045, .13, 4, 8).rotateZ(PI / 2), '#cfd3da', .03, 0], [new THREE.SphereGeometry(.021, 14, 8).scale(1.35, .3, 1), '#cfd3da', .115, 0], [new THREE.SphereGeometry(.016, 12, 8).scale(1.2, .7, 1), '#d8681f', .115, .008]]) { const b = new THREE.Mesh(w.pinta(ge, c, .35), mAcc); b.position.set(x, y, 0); cuch.add(b); } cuch.visible = false; man.q.add(cuch);
  // palillos con un xiao long bao, y el vaso de Milo
  const pieza = (G, ge, c, rug, x, y, z) => { const b = new THREE.Mesh(w.pinta(ge, c, rug), mAcc); b.position.set(x, y, z); G.add(b); return b; }, pali = new THREE.Group(), vaso = new THREE.Group();
  for (const s of [-1, 1]) pieza(pali, new THREE.CylinderGeometry(.003, .0045, .2, 8).rotateZ(-PI / 2), '#8a3b22', .5, .08, 0, s * .012).rotation.y = s * -.03; const bao = new THREE.Group(); bao.position.set(.175, 0, 0); pali.add(bao); pieza(bao, new THREE.SphereGeometry(.028, 16, 12).scale(1, .8, 1), '#fbf3e4', .5, 0, 0, 0); pieza(bao, new THREE.ConeGeometry(.014, .014, 10), '#efe2cb', .6, 0, .024, 0);
  pieza(vaso, new THREE.CylinderGeometry(.037, .03, .125, 24), '#7a4a2c', .25, 0, 0, 0); pieza(vaso, new THREE.CylinderGeometry(.0385, .0372, .02, 24), '#dfe9ec', .1, 0, .071, 0); pieza(vaso, new THREE.CylinderGeometry(.031, .031, .02, 20), '#dfe9ec', .1, 0, -.053, 0); pieza(vaso, new THREE.SphereGeometry(.027, 16, 8, 0, PI * 2, 0, PI / 2).scale(1, .5, 1), '#4a2813', 1, 0, .08, 0); pali.visible = vaso.visible = false; man.q.add(pali, vaso); let plato = 'comida';
  // ---------- poses ----------
  const nq = () => Array.from({ length: n }, (_, i) => E.R[i].clone()), P = nq(), B = nq(), cad = V(), cB = V(), q1 = Q(), q2 = Q(), v1 = V(), v2 = V(), v3 = V(), X = V(1, 0, 0);
  const lee1 = (c, t, out, hip) => { let f = t * c.n; f = ((f % c.n) + c.n) % c.n; const i = Math.floor(f), j = (i + 1) % c.n, k = f - i; for (let b = 0; b < NH; b++) { out[b].fromArray(c.q, (i * NH + b) * 4); q1.fromArray(c.q, (j * NH + b) * 4); out[b].slerp(q1, k); } hip.fromArray(c.h, i * 3).lerp(v1.fromArray(c.h, j * 3), k); };
  const suma = (k, desde = 0, hasta = NH) => { if (k <= .001) return; for (let b = desde; b < hasta; b++) P[b].slerp(B[b], k); if (!desde) cad.lerp(cB, k); };
  // en qué momento del ciclo está el pie izquierdo más adelante, para casar andar y correr
  const fase0 = c => { let m = -9, r = 0; for (let i = 0; i < c.n; i++) { lee1(c, i / c.n, B, cB); E.monta(B, cB); const x = E.W[ix['L Foot']].elements[12] - cB.x; if (x > m) { m = x; r = i / c.n; } } return r; }, f0 = { anda: fase0(C('anda')), corre: fase0(C('corre')) };
  const media = Array.from({ length: NH }, Q); { const c = C('corre'); for (let b = 0; b < NH; b++) { let x = 0, y = 0, z = 0, u = 0; for (let i = 0; i < c.n; i++) { q1.fromArray(c.q, (i * NH + b) * 4); q2.fromArray(c.q, b * 4); const s = q1.dot(q2) < 0 ? -1 : 1; x += q1.x * s; y += q1.y * s; z += q1.z * s; u += q1.w * s; } media[b].set(x, y, z, u).normalize(); } }
  // gira un hueso para que apunte a una dirección (en el espacio de la persona), con fuerza k
  const mundo = i => { q2.copy(P[i]); for (let p = E.P[i]; p >= 0; p = E.P[p]) q2.premultiply(P[p]); return q2; };
  const apunta = (h, x, y, z, k) => { if (k <= .001) return; const i = ix[h], W0 = mundo(i).clone(), d = v2.copy(X).applyQuaternion(W0), qg = Q().setFromUnitVectors(d, v3.set(x, y, z).normalize()); const Wn = qg.multiply(W0), Wp = mundo(E.P[i]).clone().invert(); P[i].slerp(Wp.multiply(Wn), k); };
  let vel = 0, f = 0, sen = 0, aire = 0, tq = 0, br = 0, sal = 0, hel = 0, hK = 0, com = 0, cK = 0, cT = 0, parp = 2, mir = 0, idle = 0, tI = 0;
  const api = {
    g, pel: piel, mat, som, cono, sentada: false, recta: false, brazosArriba: 0, saluda: 0, habla: 0, mira: null,
    helado(s) { hel = s; }, come(s, que = 'comida') { com = s; cT = 0; hel = 0; plato = que; },
    anima(dt, v, enAire, y0) {
      const K = r => 1 - Math.exp(-dt * r); vel = mezcla(vel, v, K(10)); sen = mezcla(sen, api.sentada ? 1 : 0, K(9)); aire = mezcla(aire, enAire ? 1 : 0, K(11)); br = mezcla(br, api.brazosArriba, K(8)); tq += dt; if (hel > 0) hel -= dt; hK = mezcla(hK, hel > 0 ? 1 : 0, K(6)); cono.visible = hK > .3; if (com > 0) { com = v > .4 && cT > 1.2 ? 0 : com - dt; cT += dt; } cK = mezcla(cK, com > 0 ? 1 : 0, K(6)); { const v = cK > .3; cuch.visible = v && plato === 'comida'; pali.visible = v && plato === 'bao'; vaso.visible = v && plato === 'milo'; } if (api.saluda > 0) api.saluda -= dt; sal = mezcla(sal, api.saluda > 0 ? 1 : 0, K(6)); api.habla = Math.max(0, api.habla - dt);
      const an = clamp(vel / .7, 0, 1), co = clamp((vel - 2.1) / .9, 0, 1), largo = clamp((vel - 2.8) / 3.4, 0, 1), paso = mezcla(C('anda').paso, C('corre').paso * mezcla(1.08, 1.5, largo), co); f = (f + vel * dt / paso) % 1;
      tI += dt; if (tI > 9) { tI = 0; idle = idle ? 0 : 1; } mir = mezcla(mir, idle, K(1.5)); lee1(C('quieta'), tq / C('quieta').dur, P, cad); if (mir > .01) { lee1(C('quieta2'), tq / C('quieta2').dur, B, cB); suma(mir); }
      if (an > .001) { lee1(C('anda'), f + f0.anda, B, cB); if (co > .001) { const S = B.map(q => q.clone()), h = cB.clone(); lee1(C('corre'), f + f0.corre, B, cB); if (largo > 0) for (let b = 1; b < NH; b++) { q2.copy(media[b]).invert().multiply(B[b]); const w_ = q2.w < 0 ? -1 : 1, ang = 2 * Math.acos(clamp(q2.w * w_, -1, 1)), s = Math.sqrt(Math.max(1e-9, 1 - q2.w * q2.w)) * w_; if (ang > 1e-3) { q1.setFromAxisAngle(v1.set(q2.x / s, q2.y / s, q2.z / s), ang * (1 + largo * .34)); B[b].copy(media[b]).multiply(q1); } } for (let b = 0; b < NH; b++) B[b].slerpQuaternions(S[b], B[b].clone(), co); cB.lerpVectors(h, cB.clone(), co); } suma(an); }
      cad.x = 0; cad.z *= .6;
      if (aire > .001) { lee1(C('corre'), f0.corre + .06, B, cB); suma(aire * .85); }
      if (sen > .001) { lee1(C('sienta'), tq / C('sienta').dur, B, cB); cB.set(0, .27, 0); suma(sen); if (api.recta) for (const s of 'LR') { P[ix[s + ' Calf']].slerp(E.R[ix[s + ' Calf']], sen * .9); apunta(s + ' Thigh', 1, .02, s === 'L' ? -.1 : .1, sen * .9); } }
      if (sal > .001) { lee1(C('saluda'), (tq * .9 % C('saluda').dur) / C('saluda').dur, B, cB); suma(sal, 4, 6); suma(sal, ix['R Clavicle'], ix['R Hand'] + 1); }
      if (br > .001) for (const [s, z] of [['L', -1], ['R', 1]]) { const k = clamp(br * 1.15, 0, 1); apunta(s + ' UpperArm', .72, -.42, z * .34, k); apunta(s + ' Forearm', .5, .86, z * .06, k); }
      if (hK > .001) { apunta('R UpperArm', .42, -.86, .22, hK); apunta('R Forearm', .72, .62, -.3 + Math.sin(tq * 1.1) * .06, hK); }
      // del plato a la boca y vuelta
      if (cK > .001) { const s = .5 - .5 * Math.cos(cT * PI * 2 / 2.3), u = s * s * (3 - 2 * s); apunta('R UpperArm', mezcla(.5, .42, u), mezcla(-.8, -.72, u), mezcla(.2, .24, u), cK); apunta('R Forearm', mezcla(.95, .06, u), mezcla(-.12, .86, u), mezcla(-.2, -.52, u), cK); cuch.children[2].visible = bao.visible = cT % 2.3 < 1.25; }
      if (api.habla > 0) { const s = Math.sin(tq * 3.1) * .5 + .5; apunta('R Forearm', .8, .25 + s * .35, -.15, .7); }
      // parpadeo
      parp -= dt; if (parp < 0) parp = 2.2 + Math.random() * 3.6; const pc = parp < .16 ? Math.sin(parp / .16 * PI) : 0; for (const [h, s] of [['REyeBlinkTop', 1], ['LEyeBlinkTop', 1], ['REyeBlinkBottom', -.25], ['LEyeBlinkBottom', -.25]]) { const i = ix[h]; if (i != null) P[i].copy(E.R[i]).multiply(q1.setFromAxisAngle(v1.set(...EJE_P), pc * s * ANG_P)); }
      E.monta(P, cad); E.escribe(dat, 0); tx.needsUpdate = true; for (const c of colg) { c.q.matrix.copy(E.W[c.h]); c.q.matrixWorldNeedsUpdate = true; } if (cono.visible) { cono.position.set(.095, .02, .03); q1.setFromRotationMatrix(E.W[ix['R Hand']]).invert(); cono.quaternion.copy(q1); }
      if (vaso.visible) { const u = .5 - .5 * Math.cos(cT * PI * 2 / 2.3); vaso.position.set(.095, .02, .03); vaso.quaternion.setFromRotationMatrix(E.W[ix['R Hand']]).invert().multiply(q2.setFromAxisAngle(v1.set(0, 0, 1), u * u * .8)); }
      if (cuch.visible || pali.visible) { const cu = cuch.visible ? cuch : pali; cu.position.set(.085, .01, .02); q1.setFromRotationMatrix(E.W[ix['R Hand']]).invert(); cu.quaternion.copy(q1).multiply(q2.setFromAxisAngle(v1.set(0, 1, 0), .5 + (.5 - .5 * Math.cos(cT * PI * 2 / 2.3)) * 1.5)); }
      som.position.set(g.position.x, y0 + .03, g.position.z); const al = g.position.y - y0; som.visible = g.visible && al < 5 && al > -.6; som.scale.setScalar(1 + Math.max(0, al) * .3); som.material.opacity = .55 / (1 + Math.max(0, al) * 1.6);
    },
    ve(b) { g.visible = b; som.visible = b; }, quita() { g.parent?.remove(g); som.parent?.remove(som); tx.dispose(); }, E, P, ix,
  };
  return api;
}
const EJE_P = [0, 0, 1], ANG_P = .5;
