// Las cosas con las que se puede hacer algo: el parque, las fuentes, los bancos, la noria, el globo, el faro, el perro, las pelotas…
import * as THREE from 'three';
import { t, el } from './comun.js';
import { giro } from './personajes.js';

const PI = Math.PI, TAU = PI * 2, mezcla = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), suave = k => k * k * (3 - 2 * k);

export function creaCosas(J) {
  const { w, tr, yo, perro, coche, avisa, panel, pita, empieza } = J, { cosas } = w, V = new THREE.Vector3();
  // coloca a la persona sentada: (x, y, z) es el asiento y "a" hacia dónde mira
  const sienta = (x, y, z, a) => { yo.p.sentada = true; yo.pos.set(x, y - .13, z); yo.yaw = a; };
  const de_pie = (x, z, a) => { yo.p.sentada = yo.p.recta = false; yo.p.brazosArriba = 0; yo.p.g.rotation.set(0, 0, 0); const c = tr.cerca(x, z, .34); yo.pos.set(c[0], tr.suelo(...c), c[1]); if (a != null) yo.yaw = a; };

  // ---------- parque infantil ----------
  function columpia(i) {
    const c = cosas.columpios[i], x = c.position.x, y = c.position.y, z = c.position.z; let am = .12, f = 0; cosas.mandos['columpio' + i] = 1; yo.p.brazosArriba = .8;
    empieza({ txt: t('Bajar del columpio', 'Get off the swing'), d: 5.2, y: 1.1, giro: .12,
      cuadro(dt) { f += dt * 2.02; am = Math.min(.92, am + dt * .085); const a = Math.sin(f) * am; c.rotation.x = a; sienta(x, 0, z, PI / 2); V.set(0, -2.32 + .13, 0).applyAxisAngle(new THREE.Vector3(1, 0, 0), a); yo.pos.set(x, y + V.y - .13 * Math.cos(a) - .13, z + V.z - .13 * Math.sin(a)); yo.pos.y += .13; yo.p.g.rotation.set(a, PI / 2, 0); yo.inclina = true; },
      fin() { delete cosas.mandos['columpio' + i]; de_pie(x, z - 1.7, PI / 2); } });
  }
  function tobogan() {
    let k = 0; const X = [-13.75, -12.95, -12.4, -11.8], pend = s => 1.85 - 1.6 * suave(clamp(s, 0, 1));
    empieza({ txt: null, d: 5.4, y: .9,
      cuadro(dt) { k += dt; if (k < 1.1) { const q = k / 1.1; yo.pos.set(mezcla(X[0], X[2], q), .15 + 1.65 * Math.min(1, q * 1.35), 33.2); yo.yaw = 0; yo.andando = 1.4; } else if (k < 1.55) { sienta(X[3] + .1, 1.98, 33.2, 0); yo.andando = 0; if (k - dt < 1.1) pita([520]); } else { const q = (k - 1.55) / 1.25, s = q * q; if (q >= 1) { J.para(); pita([880, 660]); return; } const x = X[3] + 4.7 * s, h = pend(s), h2 = pend(s + .03); sienta(x, h + .13, 33.2, 0); yo.p.recta = true; yo.p.g.rotation.set(0, 0, -Math.atan2(h - h2, .14)); yo.inclina = true; yo.p.brazosArriba = .9; } },
      fin() { yo.andando = 0; de_pie(-6.3, 33.2, 0); } });
  }
  function balancea() {
    let f = 0; const b = cosas.balancin, y0 = b.position.y; cosas.mandos.balancin = 1; perro.ocupado = true; perro.amigo = true;
    empieza({ txt: t('Bajar del balancín', 'Get off the seesaw'), d: 5, y: 1, giro: .1, yaw: PI / 2 + .3,
      cuadro(dt) { f += dt * 2.7; const a = Math.sin(f) * .2; b.rotation.z = a; const c = Math.cos(a), s = Math.sin(a); sienta(b.position.x + 1.6 * c, y0 + 1.6 * s + .2, b.position.z, PI); yo.p.g.rotation.set(0, PI, -a); yo.inclina = true; yo.p.brazosArriba = .35; perro.pon(b.position.x - 1.52 * c, y0 - 1.52 * s + .06, b.position.z, 0); perro.sentado(dt); if (Math.abs(Math.cos(f)) < dt * 1.4) pita([a > 0 ? 330 : 262]); },
      fin() { delete cosas.mandos.balancin; perro.ocupado = false; const q = tr.cerca(b.position.x - 2.6, b.position.z + 1.6, .3); perro.pon(q[0], tr.suelo(...q), q[1], 0); de_pie(b.position.x + 2.6, b.position.z, 0); } });
    avisa(t('El perro se apunta.', 'The dog joins in.'), 2.4);
  }
  function gira() {
    let v = 0, a = cosas.carrusel.rotation.y; const c = cosas.carrusel.position; cosas.mandos.carrusel = 1;
    empieza({ txt: t('Bajar del carrusel', 'Get off the roundabout'), d: 5.6, y: 1,
      cuadro(dt) { v = Math.min(3, v + dt * .5); a += v * dt; cosas.carrusel.rotation.y = a; const b = a + .4 + PI / 4; yo.pos.set(c.x + Math.cos(b) * .98, c.y + .1, c.z - Math.sin(b) * .98); yo.yaw = b + PI; yo.p.brazosArriba = .55; yo.p.sentada = false; },
      fin() { delete cosas.mandos.carrusel; de_pie(c.x + 2.3, c.z, 0); } });
  }
  // ---------- descansar y comer algo ----------
  function banco(b) { const a = b[3] - PI / 2, x = b[0] + Math.cos(a) * .02, z = b[2] - Math.sin(a) * .02; empieza({ txt: t('Levantarse', 'Stand up'), d: 5.4, y: 1, giro: .1, yaw: a + PI * .82, cuadro() { sienta(x, b[1] + .6, z, a); }, fin() { de_pie(b[0] + Math.cos(a) * .95, b[2] - Math.sin(a) * .95, a); } }); }
  let helados = 0; const helado = () => { yo.p.helado(45); yo.yaw = J.yawCam() + PI - .5; pita([660, 990]); avisa([t('De fresa y limón. Invita la casa.', 'Strawberry and lemon. On the house.'), t('Otro más. Nadie lleva la cuenta.', 'Another one. Nobody is counting.'), t('Con este ya van tres.', 'That makes three.')][Math.min(helados++, 2)]); };
  const fuerza = [1, 1]; const fuente = i => { fuerza[i] = 9; pita([392, 494, 587, 784]); avisa(t('Fuente al máximo. Baja sola en unos segundos.', 'Fountain on full. It settles down in a few seconds.'), 2.6); };
  // ---------- las alturas: noria, globo y faro ----------
  function noria() {
    const n = w.datos.info.noria, R = n[3]; let i = -1, m = 1e9; for (let k = 0; k < 16; k++) { const a = TAU * k / 16 - w.t * .09, y = Math.sin(a) + (Math.cos(a) < 0 ? .12 : 0); if (y < m) { m = y; i = k; } }
    empieza({ txt: t('Bajar de la noria', 'Leave the wheel'), d: 8.5, y: 0, giro: .05, yaw: 1.1, alto: true, cuadro() { const a = TAU * i / 16 - w.t * .09; sienta(n[0] + Math.cos(a) * R, n[1] + Math.sin(a) * R - 1.32, n[2], PI / 2); }, fin() { de_pie(n[0], n[2] + 5.4, .8 - PI / 2); } }); avisa(t('Una vuelta completa dura poco más de un minuto.', 'A full turn takes just over a minute.'));
  }
  function globo() {
    let k = 0; const g = w.globo, base = { x: g.position.x, z: g.position.z }; J.capta('globo', true);
    empieza({ txt: t('Bajar del globo', 'Leave the balloon'), d: 17, y: 3.5, giro: .07, yaw: 2.6, alto: true, cuadro(dt) { k = Math.min(1, k + dt / 26); g.userData.alto = 46 * suave(k); yo.p.sentada = false; const a = g.rotation.y; yo.pos.set(g.position.x + Math.cos(a) * .25, g.position.y + 3.68, g.position.z - Math.sin(a) * .25); yo.yaw = PI; }, fin() { bajaGlobo = 46 * suave(k); de_pie(base.x - 3.4, base.z + 1.5, PI); } });
  }
  let bajaGlobo = 0;
  function faro() { const [fx, , fz] = w.datos.info.faro, y = 19.42; let a = 2.5; empieza({ txt: t('Bajar del faro', 'Come down'), d: 0, y: 1.62, giro: 0, yaw: 2.2, alto: true, primera: true, cuadro() { a = J.yawCam(); yo.p.sentada = false; yo.pos.set(fx + Math.cos(a) * 1.55, y, fz - Math.sin(a) * 1.55); yo.yaw = a; }, fin() { de_pie(fx - 4.3, fz - .2, -2.6); } }); avisa(t('Arrastra para mirar alrededor.', 'Drag to look around.')); }

  // ---------- pelotas ----------
  const RP = .2, balones = cosas.pelotas.map(m => ({ m, p: m.position, v: new THREE.Vector3(), casa: m.position.clone(), q: new THREE.Quaternion(), en: null })), eje = new THREE.Vector3(), dq = new THREE.Quaternion(); let puntos = 0, lanzada = null;
  const PALOS = [-91 - 18.8, -91 + 18.8];
  function patada(b, f = 11.5, h = 9.4) { const q = Math.atan2(-(b.p.z - yo.pos.z), b.p.x - yo.pos.x); if (Math.abs(giro(q - yo.yaw)) > .5) yo.yaw = q; b.t = 0; b.v.set(Math.cos(yo.yaw) * f, h, -Math.sin(yo.yaw) * f); b.p.y += .05; pita([180, 120]); if (perro.amigo && !perro.ocupado && !perro.lleva) lanzada = b; }
  const tapa = p => tr.macizo(p.x, p.z) ? w.altura(p.x, p.z) > p.y - .3 : p.y < 3 && tr.bloq(p.x, p.z) && tr.suelo(p.x, p.z) + RP > p.y - .3;
  function bola(b, dt) {
    if (b.en) { perro.boca(b.p); return; } const v = b.v, p = b.p, x0 = p.x;
    if (J.modo === 'pie' && !J.act) { const dx = p.x - yo.pos.x, dz = p.z - yo.pos.z, d = Math.hypot(dx, dz); if (d < .52 && p.y - yo.pos.y < 1) { const s = Math.max(1.6, yo.v * 1.45), n = d || 1; if (v.x * dx + v.z * dz < s * d * .8) { v.x = dx / n * s; v.z = dz / n * s; v.y = Math.max(v.y, yo.v > 5 ? 1.6 : .4); if (yo.v > 5 && perro.amigo && !perro.lleva && lanzada !== b) { b.t = 0; lanzada = b; } } } }
    if (J.modo === 'coche') { const dx = p.x - coche.pos.x, dz = p.z - coche.pos.z, d = Math.hypot(dx, dz); if (d < 1.9) { const s = Math.abs(coche.v) * 1.3 + 2; v.set(dx / d * s, 3, dz / d * s); } }
    v.y -= 11 * dt; const g = tr.suelo(p.x, p.z) + RP; p.x += v.x * dt; if (tapa(p)) { p.x -= v.x * dt; v.x *= -.55; } p.z += v.z * dt; if (tapa(p)) { p.z -= v.z * dt; v.z *= -.55; } p.y += v.y * dt;
    if (p.y < g) { p.y = g; if (v.y < -1.2) v.y *= -.52; else v.y = 0; const k = Math.exp(-dt * 1.7); v.x *= k; v.z *= k; } const s = Math.hypot(v.x, v.z); if (s > .02) { eje.set(v.z / s, 0, -v.x / s); b.q.premultiply(dq.setFromAxisAngle(eje, s * dt / RP)); b.m.quaternion.copy(b.q); }
    for (const X of PALOS) if ((x0 - X) * (p.x - X) < 0 && Math.abs(p.z - 78) < 2.8 && p.y > 3) { puntos++; pita([523, 659, 784, 1047]); avisa(puntos === 1 ? t('Entre palos. ¡Buena patada!', 'Between the posts. Great kick!') : t(`Entre palos. Van ${puntos}.`, `Between the posts. That's ${puntos}.`), 3); }
    if (p.y < -1.6 || tr.suelo(p.x, p.z) < -1.4 || (v.length() < .4 && tr.bloq(p.x, p.z)) || (lanzada === b && b.t > 20)) { b.espera = (b.espera || 0) + dt; if (b.espera > 1.4) { b.espera = 0; p.copy(b.casa); v.set(0, 0, 0); if (lanzada === b) lanzada = null; avisa(t('La pelota ha vuelto a su sitio.', 'The ball is back where it was.')); } }
  }
  // ---------- perro ----------
  const mirando = { x: 0, z: 0 };
  function can(dt) {
    if (perro.ocupado) return; let ob = null, r = 1.7, pr = 7.8; const dueno = J.modo === 'coche' ? coche.pos : yo.pos;
    if (lanzada && !lanzada.en) { ob = { x: lanzada.p.x, z: lanzada.p.z, fijo: true }; r = .55; pr = 9.5; lanzada.t += dt; if (lanzada.t > .8 && Math.hypot(perro.pos.x - ob.x, perro.pos.z - ob.z) < .9 && lanzada.p.y - perro.pos.y < .9) { lanzada.en = perro; perro.lleva = lanzada; } if (tr.suelo(ob.x, ob.z) < -1.4) lanzada = null; }
    else if (perro.lleva) { ob = { x: yo.pos.x, z: yo.pos.z, fijo: true }; r = 1.35; pr = 7; if (Math.hypot(perro.pos.x - yo.pos.x, perro.pos.z - yo.pos.z) < 1.7) { const b = perro.lleva; b.en = null; perro.lleva = null; lanzada = null; b.v.set(0, 0, 0); const f = perro.yaw; b.p.set(perro.pos.x + Math.cos(f) * .55, perro.pos.y + .35, perro.pos.z - Math.sin(f) * .55); perro.salto = .7; pita([700, 900]); } }
    else if (perro.amigo) { mirando.x = dueno.x; mirando.z = dueno.z; ob = { x: dueno.x, z: dueno.z, mira: mirando }; r = J.modo === 'coche' ? 3.4 : 1.7; }
    perro.cuadro(dt, ob, tr, r, pr);
  }

  // ---------- lista de acciones: dónde, a qué distancia, qué pone en el botón y qué pasa ----------
  const fijos = [
    ...cosas.columpios.map((c, i) => ({ x: c.position.x, z: 32.4, r: 2.6, y: 1.7, txt: t('Columpiarse', 'Swing'), haz: () => columpia(i) })),
    { x: -13.6, z: 33.2, r: 2.2, y: 3, txt: t('Tirarse por el tobogán', 'Go down the slide'), haz: tobogan },
    { x: -17.6, z: 38.8, r: 3.3, y: 2, txt: t('Subir al balancín', 'Ride the seesaw'), haz: balancea },
    { x: -10.6, z: 38, r: 2.5, y: 2.2, txt: t('Girar en el carrusel', 'Spin the roundabout'), haz: gira },
    { x: 1, z: 24.5, r: 6.6, y: 5.6, txt: t('Abrir la fuente', 'Turn the fountain up'), andando: true, haz: () => fuente(0), si: () => fuerza[0] < 1.2 },
    { x: -65, z: -14.1, r: 3.9, y: 3.6, txt: t('Abrir la fuente', 'Turn the fountain up'), andando: true, haz: () => fuente(1), si: () => fuerza[1] < 1.2 },
    { x: 15.5, z: 26.4, r: 3.4, y: 3.4, txt: t('Pedir un helado', 'Get an ice cream'), andando: true, haz: helado },
    { x: w.datos.info.noria[0], z: 62.5, r: 5, y: 4, txt: t('Subir a la noria', 'Ride the wheel'), haz: noria },
    { x: 129, z: 42, r: 5, y: 5, txt: t('Subir al globo', 'Ride the balloon'), haz: globo, si: () => bajaGlobo < 1 },
    { x: 101.4, z: 135.6, r: 4.6, y: 4, txt: t('Subir al faro', 'Climb the lighthouse'), haz: faro },
    { x: -64, z: 76, r: 3.6, y: 4.2, txt: t('Jugar al buscaminas', 'Play Minesweeper'), haz: () => J.juego('minas') },
    { x: -137, z: 59.6, r: 6, y: 3.6, txt: t('Tirar diez tiros', 'Shoot ten shots'), haz: () => J.juego('tiro') },
    { x: -116, z: 62.4, r: 2.6, y: 2.6, txt: t('Leer el cartel', 'Read the sign'), haz: () => { J.capta('range', true); J.lee('range.cartel'); } },
    ...(w.datos.inst.banco || []).filter((_, i) => !w.ocupados.has(i)).map(b => ({ x: b[0], z: b[2], r: 1.9, y: 0, txt: t('Sentarse', 'Sit down'), haz: () => banco(b), menos: .8 })),
  ];
  const moviles = [
    { get x() { return (this.o = coche.cerca(yo.pos.x, yo.pos.z, 3.1)) ? (this.o.pos || this.o).x : 1e6; }, get z() { return this.o ? (this.o.pos || this.o).z : 1e6; }, r: 3.1, get txt() { return this.o === coche ? t('Subir al coche', 'Get in the car') : t('Subir a este coche', 'Get in this car'); }, haz() { const o = coche.cerca(yo.pos.x, yo.pos.z, 3.1); if (o && o !== coche) coche.coge(o); J.pon('coche', false); } },
    { get x() { return perro.pos.x; }, get z() { return perro.pos.z; }, r: 1.9, get menos() { return perro.amigo ? 1.9 : .5; }, andando: true, txt: t('Acariciar al perro', 'Pet the dog'), si: () => !perro.lleva && !lanzada && (!perro.amigo || caricias < 1), haz: () => { caricias = 14; perro.salto = 1.1; pita([700, 940]); if (!perro.amigo) { perro.amigo = true; avisa(t('Te sigue. Si chutas una pelota, te la trae.', 'It follows you now. Kick a ball and it will fetch it.'), 5); } } },
    ...balones.map(b => ({ get x() { return b.p.x; }, get z() { return b.p.z; }, r: 1.7, txt: t('Chutar', 'Kick'), andando: true, si: () => !b.en && b.v.length() < 3, haz: () => patada(b) })),
  ]; let caricias = 0;
  // puntos amarillos sobre lo que se puede usar
  const conPunto = fijos.filter(f => f.y), gP = new THREE.BufferGeometry(); gP.setAttribute('position', new THREE.Float32BufferAttribute(conPunto.flatMap(f => [f.x, f.y, f.z]), 3)); const puntosG = new THREE.InstancedMesh(new THREE.OctahedronGeometry(.17), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, .82, .06) }), conPunto.length), M = new THREE.Matrix4(); puntosG.frustumCulled = false; w.marcas.add(puntosG);

  return {
    fijos, balones,
    cerca(x, z) { let m = null, d = 1e9; for (const a of [...moviles, ...fijos]) { const q = Math.hypot(a.x - x, a.z - z); if (q < a.r && (!a.si || a.si())) { const k = q / a.r + (a.menos || 0); if (k < d) { d = k; m = a; } } } return m; },
    cuadro(dt, T) {
      if (caricias > 0) caricias -= dt; if (!J.act && bajaGlobo > 0) { bajaGlobo = Math.max(0, bajaGlobo - dt * 9); w.globo.userData.alto = bajaGlobo; } fuerza.forEach((f, i) => { if (f > 1) fuerza[i] = Math.max(1, f - dt); w.chorros[i].F.value = mezcla(w.chorros[i].F.value, f > 1.2 ? 5 : 1, 1 - Math.exp(-dt * 2.4)); });
      const N = Math.ceil(dt / .017); for (let i = 0; i < N; i++) balones.forEach(b => bola(b, dt / N)); can(dt); puntosG.visible = J.modo !== 'dron' && !J.act; if (puntosG.visible) { conPunto.forEach((f, i) => { const d = Math.hypot(f.x - yo.pos.x, f.z - yo.pos.z), s = clamp((70 - d) / 20, 0, 1) * (d < f.r ? 1.5 : 1) * (f.si && !f.si() ? 0 : 1); M.makeRotationY(T * 1.6 + i).scale(new THREE.Vector3(s, s * 1.35, s)).setPosition(f.x, f.y + .15 + Math.sin(T * 2.4 + i) * .1, f.z); puntosG.setMatrixAt(i, M); }); puntosG.instanceMatrix.needsUpdate = true; }
    },
    quita() { w.marcas.remove(puntosG); puntosG.dispose(); for (const k in cosas.mandos) delete cosas.mandos[k]; w.globo.userData.alto = 0; w.chorros.forEach(c => c.F.value = 1); balones.forEach(b => { b.en = null; b.p.copy(b.casa); }); },
  };
}
