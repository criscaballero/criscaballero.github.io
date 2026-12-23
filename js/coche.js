// El coche amarillo: conducción sencilla, con choques, polvo de luz de noche y la ruta marcada en el suelo.
import * as THREE from 'three';
import { iluminar, mancha, giro } from './personajes.js';

const mezcla = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const EJE = 2.24, RR = .3;

export function creaCoche(w, tr, { golpe }) {
  const mat = w.sitio(), g = new THREE.Group(), caja = new THREE.Group(), P = n => { const q = new THREE.Group(); for (const p in w.protos[n]) q.add(new THREE.Mesh(w.protos[n][p], mat)); return q; }; caja.add(P('coche_yo')); g.add(caja); const ruedas = [];
  for (const [x, z] of [[1.12, .75], [1.12, -.75], [-1.12, .75], [-1.12, -.75]]) { const d = new THREE.Group(), r = P('rueda'); d.position.set(x, RR, z); d.add(r); g.add(d); ruedas.push([d, r]); }
  w.movs.add(g); const som = mancha(w, 2.5, 4.9, .62);
  // faros: un charco de luz delante, solo de noche
  const gl = new THREE.PlaneGeometry(13, 8); gl.rotateX(-Math.PI / 2); gl.translate(8, 0, 0); const luz = new THREE.Mesh(gl, new THREE.MeshBasicMaterial({ map: w.halo, color: new THREE.Color(1.5, 1.25, .85), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -6 })); luz.renderOrder = 4; w.movs.add(luz);
  const pos = new THREE.Vector3(3, 0, .25), aparcados = []; for (const [n, r] of [['coche', 1.0], ['furgon', 1.15]]) for (const f of w.datos.inst[n] || []) aparcados.push({ x: f[0], z: f[2], r: f[3], a: r });
  tr.evita(aparcados); let yaw = 0, v = 0, dir = 0, bal = 0, cab = 0, gir = 0, der = 0;
  // contornos: el coche son seis puntos; los demás, dos círculos
  const PT = [[1.72, .7], [1.72, -.7], [-1.72, .7], [-1.72, -.7], [0, .82], [0, -.82], [1.86, 0], [-1.86, 0]];
  function toca(x, z, a) {
    const c = Math.cos(a), s = Math.sin(a); for (const [p, q] of PT) if (tr.bloq(x + c * p + s * q, z - s * p + c * q)) return true;
    const otro = (X, Z, R) => { const dx = X - x, dz = Z - z; if (dx * dx + dz * dz > 30) return false; const cc = Math.cos(R), ss = Math.sin(R); for (const e of [-1.15, 0, 1.15]) for (const m of [-1.1, 0, 1.1]) { const ax = X + cc * e - (x + c * m), az = Z - ss * e - (z - s * m); if (ax * ax + az * az < 2.6) return true; } return false; };
    return aparcados.some(o => otro(o.x, o.z, o.r)) || w.coches.some(o => otro(o.x, o.z, o.r));
  }
  // guía hasta el destino, pintada en el suelo
  const N = 220, gR = new THREE.CircleGeometry(.34, 14); gR.rotateX(-Math.PI / 2); const pista = new THREE.InstancedMesh(gR, new THREE.MeshBasicMaterial({ color: new THREE.Color(1.9, 1.25, .2), transparent: true, opacity: .9, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }), N); pista.frustumCulled = false; pista.count = 0; pista.renderOrder = 3; w.marcas.add(pista); const M = new THREE.Matrix4(); let gps = null, tG = 0;
  function traza() { if (!gps) { pista.count = 0; return; } const R = tr.ruta(pos.x, pos.z, gps.x, gps.z, 'coche'); if (!R) { gps = null; pista.count = 0; return; } gps.R = R; let n = 0, s = 0; for (let i = 1; i < R.length && n < N; i++) { const [ax, az] = R[i - 1], [bx, bz] = R[i], L = Math.hypot(bx - ax, bz - az); for (; s < L && n < N; s += 2.4) { const x = ax + (bx - ax) * s / L, z = az + (bz - az) * s / L; M.makeTranslation(x, tr.suelo(x, z) + .07, z); pista.setMatrixAt(n++, M); } s -= L; } pista.count = n; pista.instanceMatrix.needsUpdate = true; }
  const api = {
    g, pos, mat, get yaw() { return yaw; }, get v() { return v; }, get gps() { return gps; },
    pon(x, z, a) { pos.set(x, tr.suelo(x, z), z); yaw = a; v = 0; dir = 0; api.dibuja(0, 1); },
    // sitio en la calzada más cercana, mirando en el sentido de la calle
    trae(x, z) { let m = null; for (let d = 3; d < 70 && !m; d += 1.5) for (let i = 0; i < 28 && !m; i++) { const a = i / 28 * 6.283, X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d; if (!tr.calzada(X, Z)) continue; for (const y of [0, Math.PI / 2, Math.PI, -Math.PI / 2]) { const fx = Math.cos(y), fz = -Math.sin(y); let L = 0; while (L < 16 && tr.calzada(X + fx * L, Z + fz * L) && tr.calzada(X - fx * Math.min(L, 5), Z - fz * Math.min(L, 5))) L += 2; if (L < 14 || toca(X, Z, y)) continue; const lado = s => { let q = 0; while (q < 12 && tr.calzada(X + Math.sin(y) * q * s, Z + Math.cos(y) * q * s)) q += .5; return q; }, der_ = lado(1); if (der_ < 1.9 || der_ > 3 || lado(-1) < 5.5) continue; let li = true; for (let e = 1; e < 9 && li; e++) li = !toca(X + fx * e, Z + fz * e, y); if (li) { m = [X, Z, y]; break; } } } if (m) { api.pon(...m); return true; } return false; },
    ir(x, z, k = null) { gps = { x, z, k }; traza(); return !!gps; }, destino: null, sinRuta() { gps = null; traza(); },
    conduce(dt, ac, gi, freno) {
      const cal = tr.calzada(pos.x, pos.z), top = cal ? 23 : 10, k = 1 - Math.exp(-dt * 7); dir = mezcla(dir, gi, 1 - Math.exp(-dt * (Math.abs(gi) > Math.abs(dir) ? 5 : 9)));
      if (freno) v -= Math.sign(v) * Math.min(Math.abs(v), 26 * dt); else if (ac > 0) v += (v < 0 ? 22 : 9.5 * (1 - Math.max(0, v) / top)) * ac * dt; else if (ac < 0) v += (v > .3 ? -20 : -6.5 * (1 + Math.min(0, v) / 7)) * -ac * dt; else v -= Math.sign(v) * Math.min(Math.abs(v), (2.2 + Math.abs(v) * .22) * dt); if (v > top) v = mezcla(v, top, 1 - Math.exp(-dt * 2.4));
      const av = Math.abs(v), d = dir * mezcla(.62, .085, Math.min(1, av / 21) ** .62), w0 = v / EJE * Math.tan(d), ny = yaw + w0 * dt; gir = d; der = mezcla(der, clamp(w0 * v * .012, -.22, .22), 1 - Math.exp(-dt * 4)); const dd = ny - der, nx = pos.x + Math.cos(dd) * v * dt, nz = pos.z - Math.sin(dd) * v * dt;
      if (av > .01) { if (!toca(nx, nz, ny)) { pos.x = nx; pos.z = nz; yaw = giro(ny); } else if (!toca(pos.x, pos.z, ny) && av < 3) { yaw = giro(ny); v *= .8; } else { // resbala por el lado que queda libre
        const f = av; if (!toca(nx, pos.z, yaw)) { pos.x = nx; v *= 1 - dt * 5; } else if (!toca(pos.x, nz, yaw)) { pos.z = nz; v *= 1 - dt * 5; } else { if (f > 2.5) golpe(f); v = f > 1.2 ? -v * .28 : 0; if (toca(pos.x, pos.z, yaw)) for (const [q, e] of [[-.25, 0], [.25, 0], [0, .25], [0, -.25]]) { const X = pos.x + Math.cos(yaw) * q + Math.sin(yaw) * e, Z = pos.z - Math.sin(yaw) * q + Math.cos(yaw) * e; if (!toca(X, Z, yaw)) { pos.x = X; pos.z = Z; break; } } } } }
      bal = mezcla(bal, clamp(w0 * v * .0042, -.07, .07), k); cab = mezcla(cab, freno && av > 1 ? -.03 : ac * (v > 0 ? .018 : .01), k * .6); if (gps) { tG -= dt; if (tG < 0) { tG = .7; traza(); } if (gps && Math.hypot(gps.x - pos.x, gps.z - pos.z) < 9) { api.destino = gps.k; gps = null; traza(); return 'llega'; } } api.dibuja(dt, 1);
    },
    quieto(dt) { v = mezcla(v, 0, 1 - Math.exp(-dt * 5)); cab = bal = 0; api.dibuja(dt, 0); }, toca: () => toca(pos.x, pos.z, yaw),
    dibuja(dt, on) {
      const c = Math.cos(yaw), s = Math.sin(yaw), a = tr.suelo(pos.x + c * 1.1, pos.z - s * 1.1), b = tr.suelo(pos.x - c * 1.1, pos.z + s * 1.1), h = (a + b) / 2; pos.y = dt ? mezcla(pos.y, h, 1 - Math.exp(-dt * 12)) : h; g.position.copy(pos); g.rotation.set(0, yaw, 0); caja.rotation.set(bal, 0, cab + clamp(Math.atan2(a - b, 2.2), -.4, .4)); caja.position.y = on ? Math.sin(w.t * 31) * .0025 : 0;
      ruedas.forEach(([d, r], i) => { d.rotation.y = i < 2 ? gir * 1.1 : 0; r.rotation.z -= v * dt / RR; }); som.position.set(pos.x, pos.y + .035, pos.z); som.rotation.y = yaw; const n = w.U.u_noche.value; luz.visible = on && n > .3; luz.material.color.setRGB(1.5 * n, 1.25 * n, .85 * n); luz.position.set(pos.x, pos.y + .06, pos.z); luz.rotation.y = yaw; if (dt) iluminar(w, tr, mat, pos.x, pos.z, 0, dt);
    },
    quita() { w.movs.remove(g, som, luz); w.marcas.remove(pista); pista.dispose(); }, aparcados,
  };
  api.pon(3, .25, 0); return api;
}
