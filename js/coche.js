// Los coches: se puede coger cualquiera, el amarillo, los aparcados y los que circulan. Conducción sencilla,
// choques que resbalan, piloto automático hasta el destino y la ruta marcada en el suelo.
import * as THREE from 'three';
import { iluminar, mancha, giro } from './personajes.js';

const mezcla = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), PI = Math.PI;
const EJE = 2.24, RR = .3, AMARILLO = '#ffc400', DISCOS = [[1.18, .84], [0, .86], [-1.18, .84]];

export function creaCoche(w, tr, { golpe }) {
  const mat = w.sitio(), g = new THREE.Group(), caja = new THREE.Group(), P = n => { const q = new THREE.Group(); for (const p in w.protos[n]) { const m = new THREE.Mesh(w.protos[n][p], mat); q.add(m); } return q; }, col = new THREE.Color();
  // la carrocería se repinta: las partes que se tiñen llevan la marca en el uv
  const cuerpos = {}, cuerpo = n => { if (!cuerpos[n]) { const q = P(n); q.traverse(o => { if (o.isMesh) { const a = o.geometry; o.geometry = a.clone(); const c = a.attributes.color, N = c.count, f = new Float32Array(N * 3), u = a.attributes.uv, ti = []; for (let i = 0; i < N; i++) { f[i * 3] = c.getX(i); f[i * 3 + 1] = c.getY(i); f[i * 3 + 2] = c.getZ(i); if (u.getX(i) > 1.5) ti.push(i); } o.geometry.setAttribute('color', new THREE.BufferAttribute(f, 3)); o.userData.ti = ti; } }); caja.add(q); cuerpos[n] = q; } return cuerpos[n]; };
  const pinta = (n, c) => { col.set(c); const r = Math.sqrt(col.r), v = Math.sqrt(col.g), a = Math.sqrt(col.b); cuerpo(n).traverse(o => { if (o.isMesh) { for (const i of o.userData.ti) o.geometry.attributes.color.setXYZ(i, r, v, a); o.geometry.attributes.color.needsUpdate = true; } }); for (const k in cuerpos) cuerpos[k].visible = k === n; };
  g.add(caja); const ruedas = []; for (const [x, z] of [[1.12, .75], [1.12, -.75], [-1.12, .75], [-1.12, -.75]]) { const d = new THREE.Group(), r = P('rueda'); d.position.set(x, RR, z); d.add(r); g.add(d); ruedas.push([d, r]); }
  w.movs.add(g); const som = mancha(w, 2.5, 4.9, .62);
  // faros: un charco de luz delante, solo de noche
  const gl = new THREE.PlaneGeometry(13, 8); gl.rotateX(-PI / 2); gl.translate(8, 0, 0); const luz = new THREE.Mesh(gl, new THREE.MeshBasicMaterial({ map: w.halo, color: new THREE.Color(1.5, 1.25, .85), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -6 })); luz.renderOrder = 4; w.movs.add(luz);
  const pos = new THREE.Vector3(3, 0, .25), aparcados = [], M = new THREE.Matrix4(), QQ = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0);
  for (const n in w.flota) w.flota[n].filas.forEach((f, i) => { if (f[1] > -10) aparcados.push({ x: f[0], z: f[2], r: f[3], tipo: n, i, c: f[9] || '#e9eaea' }); });
  tr.evita(aparcados); let yaw = 0, v = 0, dir = 0, bal = 0, cab = 0, gir = 0, der = 0, tipo = 'coche', color = AMARILLO, atasco = 0, salida = 0, ladoS = 1; pinta('coche_yo', color);

  // ---------- choques ----------
  // tres discos a lo largo del coche contra las paredes y contra los discos de los demás coches
  const otros = (x, z) => { const L = []; for (const l of [aparcados, w.coches]) for (const o of l) if ((o.x - x) ** 2 + (o.z - z) ** 2 < 36) L.push(o); return L; };
  function empuje(x, z, a, L, out) { // cuánto hay que apartarse, y cuánto girar, para no pisar nada
    const c = Math.cos(a), s = Math.sin(a); let px = 0, pz = 0, gi = 0, m = 0; const suma = (ex, ez, d, k) => { px += ex; pz += ez; gi += d * (-ex * s - ez * c) * .42 * k; m = Math.max(m, Math.hypot(ex, ez)); };
    for (const [d, r] of DISCOS) { const X = x + c * d, Z = z - s * d, q = tr.lejos(X, Z); if (q < r) { let nx = tr.lejos(X + .3, Z) - tr.lejos(X - .3, Z), nz = tr.lejos(X, Z + .3) - tr.lejos(X, Z - .3); const n = Math.hypot(nx, nz); if (n > 1e-3) suma(nx / n * (r - q), nz / n * (r - q), d, 1); }
      for (const o of L) { const co = Math.cos(o.r), so = Math.sin(o.r); for (const e of [-1.15, 0, 1.15]) { const dx = X - o.x - co * e, dz = Z - o.z + so * e, n = Math.hypot(dx, dz) || .01, f = r + .82 - n; if (f > 0) suma(dx / n * f, dz / n * f, d, 1); } } }
    out.x = px; out.z = pz; out.g = gi; out.m = m; return m;
  } const e = {};
  const toca = (x, z, a) => empuje(x, z, a, otros(x, z), e) > .12;

  // ---------- guía hasta el destino, pintada en el suelo ----------
  const N = 220, gR = new THREE.CircleGeometry(.34, 14); gR.rotateX(-PI / 2); const pista = new THREE.InstancedMesh(gR, new THREE.MeshBasicMaterial({ color: new THREE.Color(1.9, 1.25, .2), transparent: true, opacity: .9, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }), N); pista.frustumCulled = false; pista.count = 0; pista.renderOrder = 3; w.marcas.add(pista); let gps = null, tG = 0;
  function traza() { if (!gps) { pista.count = 0; return; } const R = tr.ruta(pos.x, pos.z, gps.x, gps.z, 'coche'); if (!R) { gps = null; pista.count = 0; return; } gps.R = R; let n = 0, s = 0; for (let i = 1; i < R.length && n < N; i++) { const [ax, az] = R[i - 1], [bx, bz] = R[i], L = Math.hypot(bx - ax, bz - az); for (; s < L && n < N; s += 2.4) { const x = ax + (bx - ax) * s / L, z = az + (bz - az) * s / L; M.makeTranslation(x, tr.suelo(x, z) + .07, z); pista.setMatrixAt(n++, M); } s -= L; } pista.count = n; pista.instanceMatrix.needsUpdate = true; }
  // punto de la ruta que queda a L metros por delante, y cuánto falta para llegar
  function delante(L) { const R = gps.R; let m = 1e9, k = 0, q = 0; for (let i = 1; i < R.length; i++) { const [ax, az] = R[i - 1], dx = R[i][0] - ax, dz = R[i][1] - az, l2 = dx * dx + dz * dz || 1, u = clamp(((pos.x - ax) * dx + (pos.z - az) * dz) / l2, 0, 1), d = Math.hypot(ax + dx * u - pos.x, az + dz * u - pos.z); if (d < m - .01) { m = d; k = i; q = u; } } let x = R[k - 1] ? R[k - 1][0] + (R[k][0] - R[k - 1][0]) * q : pos.x, z = R[k - 1] ? R[k - 1][1] + (R[k][1] - R[k - 1][1]) * q : pos.z, r = L, falta = 0; let sale = null; for (let i = k; i < R.length; i++) { const l = Math.hypot(R[i][0] - x, R[i][1] - z); if (!sale && l >= r) sale = [x + (R[i][0] - x) * r / l, z + (R[i][1] - z) * r / l]; r -= l; falta += l; x = R[i][0]; z = R[i][1]; } return [...(sale || R.at(-1)), falta, m]; }
  function piloto(dt) {
    const av = Math.abs(v), [x, z, falta, fuera] = delante(3.6 + av * .55), [x2, z2] = delante(9 + av * 1.1), ang = giro(Math.atan2(-(z - pos.z), x - pos.x) - yaw), curva = Math.abs(giro(Math.atan2(-(z2 - z), x2 - x) - yaw)); let tope = clamp(15 - curva * 9 - Math.abs(ang) * 7, 3.2, 14); tope = Math.min(tope, 2.6 + falta * .55); const c = Math.cos(yaw), s = Math.sin(yaw);
    for (const o of w.coches) { const dx = o.x - pos.x, dz = o.z - pos.z, a = dx * c - dz * s, b = Math.abs(dx * s + dz * c); if (a > 1 && a < 13 && b < 1.9) { const mismo = Math.cos(o.r - yaw) > .3; tope = Math.min(tope, mismo ? Math.max(0, (a - 5.2) * 1.3) : a < 7 ? 1.2 : 5); } }
    if (!gps.hito || Math.hypot(pos.x - gps.hito[0], pos.z - gps.hito[1]) > 5) gps.hito = [pos.x, pos.z, 0]; gps.hito[2] += dt; if (gps.hito[2] > 7) { gps.hito[2] = 4; gps.quieto = 9; gps.saltos = 1; } else gps.quieto = av < .5 ? (gps.quieto || 0) + dt : 0; if (Math.abs(ang) > 2 && av < 2.5) { gps.atras = 1.1; }
    if (gps.atras > 0) { gps.atras -= dt; return [-.75, -Math.sign(ang), false]; }
    if (gps.quieto > 3.2) { gps.quieto = 0; gps.saltos = (gps.saltos || 0) + 1; if (gps.saltos > 1) for (const L of [5, 9, 13, 18]) { const [a, b] = delante(L), q = delante(L + 4), y = Math.atan2(-(q[1] - b), q[0] - a); if (!toca(a, b, y)) { pos.x = a; pos.z = b; yaw = y; v = 3; gps.hito = null; break; } } else gps.atras = 1.2; }
    return [v < tope ? clamp((tope - v) * .5, .15, 1) : v > tope + 1.5 ? -.7 : 0, clamp(ang * 2.1, -1, 1), v > tope + 4];
  }

  // ---------- dejar un coche y coger otro ----------
  function deja() { // el coche que se llevaba se queda aparcado donde está
    const F = w.flota[tipo] || w.flota.coche; let i = F.libres.pop(); if (i == null) { const o = aparcados.find(a => a.tipo === tipo && a.suelto); if (!o) return; i = o.i; aparcados.splice(aparcados.indexOf(o), 1); }
    const [a, b] = tr.sol(pos.x, pos.z); M.compose(new THREE.Vector3(pos.x, pos.y, pos.z), QQ.setFromAxisAngle(UP, yaw), new THREE.Vector3(1, 1, 1)); col.set(color); for (const m of F.ms) { m.setMatrixAt(i, M); m.instanceMatrix.needsUpdate = true; const t = m.geometry.attributes.aTinte, l = m.geometry.attributes.aLuz; t.setXYZ(i, col.r, col.g, col.b); t.needsUpdate = true; l.setXYZW(i, a, b, .8, .3); l.needsUpdate = true; } const o = { x: pos.x, z: pos.z, r: yaw, tipo, i, c: color, suelto: true }; aparcados.push(o); if (tr.calzada(pos.x, pos.z)) tr.evita([o]);
  }
  function coge(o) {
    deja(); if (o.tipo) { const F = w.flota[o.tipo]; M.makeScale(.001, .001, .001).setPosition(0, -50, 0); for (const m of F.ms) { m.setMatrixAt(o.i, M); m.instanceMatrix.needsUpdate = true; } F.libres.push(o.i); aparcados.splice(aparcados.indexOf(o), 1); tipo = o.tipo; color = o.c; }
    else { tipo = 'coche'; color = o.t; } const { x, z, r } = o; if (!o.tipo) o.fuera = 14; const furgo = tipo === 'furgon'; pinta(furgo ? 'furgon' : 'coche_yo', color); for (const [d] of ruedas) d.visible = !furgo; gps = null; traza(); api.pon(x, z, r);
  }

  const api = {
    g, pos, mat, get yaw() { return yaw; }, get v() { return v; }, get gps() { return gps; }, get tipo() { return tipo; }, get color() { return color; }, coge, auto: false,
    pon(x, z, a) { pos.set(x, tr.suelo(x, z), z); yaw = a; v = 0; dir = 0; atasco = salida = 0; api.dibuja(0, 1); },
    // el coche más cercano al que se puede subir: el propio, uno aparcado o uno que pasa
    cerca(x, z, r = 3) { let m = null, d = r; const q = (o, X, Z) => { const k = Math.hypot(X - x, Z - z); if (k < d) { d = k; m = o; } }; q(api, pos.x, pos.z); d -= .01; for (const o of aparcados) q(o, o.x, o.z); d = Math.min(d, r); for (const o of w.coches) q(o, o.x, o.z); return m; },
    // sitio en la calzada más cercana, mirando en el sentido de la calle
    trae(x, z) { let m = null; for (let d = 3; d < 70 && !m; d += 1.5) for (let i = 0; i < 28 && !m; i++) { const a = i / 28 * 6.283, X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d; if (!tr.calzada(X, Z)) continue; for (const y of [0, PI / 2, PI, -PI / 2]) { const fx = Math.cos(y), fz = -Math.sin(y); let L = 0; while (L < 16 && tr.calzada(X + fx * L, Z + fz * L) && tr.calzada(X - fx * Math.min(L, 5), Z - fz * Math.min(L, 5))) L += 2; if (L < 14 || toca(X, Z, y)) continue; const lado = s => { let q = 0; while (q < 12 && tr.calzada(X + Math.sin(y) * q * s, Z + Math.cos(y) * q * s)) q += .5; return q; }, der_ = lado(1); if (der_ < 1.9 || der_ > 3 || lado(-1) < 5.5) continue; let li = true; for (let e = 1; e < 9 && li; e++) li = !toca(X + fx * e, Z + fz * e, y); if (li) { m = [X, Z, y]; break; } } } if (m) { api.pon(...m); return true; } return false; },
    ir(x, z, k = null) { gps = { x, z, k }; api.auto = true; traza(); return !!gps; }, destino: null, sinRuta() { gps = null; api.auto = false; traza(); },
    conduce(dt, ac, gi, freno) {
      const mano = Math.abs(ac) > .15 || Math.abs(gi) > .15 || freno; if (mano) api.auto = false; if (gps && api.auto) [ac, gi, freno] = piloto(dt);
      const cal = tr.calzada(pos.x, pos.z), top = (cal ? 23 : 11) * (tipo === 'furgon' ? .82 : 1), k = 1 - Math.exp(-dt * 7);
      // si empuja contra algo y no avanza, el coche se separa solo y gira hacia el lado libre
      if (ac > .4 && Math.abs(v) < .6 && !salida) { atasco += dt; if (atasco > .75) { atasco = 0; salida = 1; const c = Math.cos(yaw), s = Math.sin(yaw), l = q => tr.lejos(pos.x + c * 2 + s * q, pos.z - s * 2 + c * q); ladoS = l(1.6) > l(-1.6) ? 1 : -1; } } else if (!salida) atasco = Math.max(0, atasco - dt * 2); if (salida > 0) { salida = Math.max(0, salida - dt); ac = salida ? -.95 : ac; gi = salida ? ladoS : gi; freno = false; }
      dir = mezcla(dir, gi, 1 - Math.exp(-dt * (Math.abs(gi) > Math.abs(dir) ? 5 : 9)));
      if (freno) v -= Math.sign(v) * Math.min(Math.abs(v), 26 * dt); else if (ac > 0) v += (v < 0 ? 22 : 9.5 * (1 - Math.max(0, v) / top)) * ac * dt; else if (ac < 0) v += (v > .3 ? -20 : -6.5 * (1 + Math.min(0, v) / 7)) * -ac * dt; else v -= Math.sign(v) * Math.min(Math.abs(v), (2.2 + Math.abs(v) * .22) * dt); if (v > top) v = mezcla(v, top, 1 - Math.exp(-dt * 2.4));
      const av = Math.abs(v), d = dir * mezcla(.62, .085, Math.min(1, av / 21) ** .62), w0 = v / EJE * Math.tan(d); yaw = giro(yaw + w0 * dt); gir = d; der = mezcla(der, clamp(w0 * v * .012, -.22, .22), 1 - Math.exp(-dt * 4)); const dd = yaw - der, ax = pos.x, az = pos.z, hx = Math.cos(dd), hz = -Math.sin(dd); pos.x += hx * v * dt; pos.z += hz * v * dt;
      const L = otros(pos.x, pos.z); let hubo = 0; for (let i = 0; i < 4 && empuje(pos.x, pos.z, yaw, L, e) > .004; i++) { const m = Math.min(1, .5 / (Math.hypot(e.x, e.z) || 1)); pos.x += e.x * m; pos.z += e.z * m; yaw = giro(yaw + clamp(e.g, -.05, .05)); hubo = 1; }
      if (hubo && dt) { const real = ((pos.x - ax) * hx + (pos.z - az) * hz) / dt, n = Math.abs(v) > .01 ? clamp(real / v, 0, 1) : 1, pierde = av * (1 - n); if (pierde > 2.2) { golpe(pierde); v = v * n - Math.sign(v) * Math.min(2.4, pierde * .22); } else v *= mezcla(1, n, .85); }
      bal = mezcla(bal, clamp(w0 * v * .0042, -.07, .07), k); cab = mezcla(cab, freno && av > 1 ? -.03 : ac * (v > 0 ? .018 : .01), k * .6); if (gps) { tG -= dt; if (tG < 0) { tG = .7; const { quieto, atras, saltos, hito } = gps; traza(); if (gps) Object.assign(gps, { quieto, atras, saltos, hito }); } if (gps && Math.hypot(gps.x - pos.x, gps.z - pos.z) < 10) { api.destino = gps.k; gps = null; api.auto = false; traza(); return 'llega'; } } api.dibuja(dt, 1);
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
