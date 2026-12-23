// Quien pasea por la ciudad y el perro que se apunta: esqueletos sencillos movidos por código.
import * as THREE from 'three';

const mezcla = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), PI = Math.PI;
export const giro = a => Math.atan2(Math.sin(a), Math.cos(a));

// luz del sitio: sombra de los edificios de día y al atardecer, y farolas cercanas de noche
export function iluminar(w, tr, mat, x, z, y, dt) {
  const s = mat.userData.sitio.value, [a, b] = y > 4 ? [1, 1] : tr.sol(x, z), k = 1 - Math.exp(-dt * 9); let l = 0; for (const f of w.farolas) { const d = (f[0] - x) ** 2 + (f[2] - z) ** 2; if (d < 260) l += 5.5 / (d + 9); }
  s.x = mezcla(s.x, a, k); s.y = mezcla(s.y, b, k); s.z = mezcla(s.z, .55 + .45 * a, k); s.w = mezcla(s.w, Math.min(.9, .12 + l), k);
}
// mancha de contacto bajo lo que se mueve
export function mancha(w, ancho, largo, op = .5) { const g = new THREE.PlaneGeometry(largo, ancho); g.rotateX(-PI / 2); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: w.halo, color: 0x000000, transparent: true, opacity: op, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -4 })); m.material.alphaMap = null; m.material.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'float k_ = texture2D(map, vMapUv).a; diffuseColor = vec4(vec3(0.0), smoothstep(0.0, 0.55, k_)*opacity);'); }; m.renderOrder = 3; w.movs.add(m); return m; }

export function creaPersona(w, tr) {
  const mat = w.sitio(), g = new THREE.Group(), pel = new THREE.Group(), P = n => { const q = new THREE.Group(); for (const p in w.protos[n]) q.add(new THREE.Mesh(w.protos[n][p], mat)); return q; }, cuerpo = P('yo_cuerpo'), brazos = [], muslos = [], piernas = []; pel.add(cuerpo);
  for (const s of [-1, 1]) { const b = P('yo_brazo'); b.position.set(-.005, .435, s * .178); b.rotation.x = -s * .09; cuerpo.add(b); brazos.push(b); const m = P('yo_muslo'); m.position.set(0, 0, s * .082); pel.add(m); muslos.push(m); const p = P('yo_pierna'); p.position.set(0, -.43, 0); m.add(p); piernas.push(p); }
  g.add(pel); g.scale.setScalar(1.02); w.movs.add(g); const som = mancha(w, .95, .95, .55); let f = 0, sen = 0, aire = 0, inc = 0, vel = 0;
  // helado de la heladería
  const cono = new THREE.Group(); cono.add(new THREE.Mesh(w.pinta(new THREE.ConeGeometry(.035, .13, 12).rotateX(PI), '#c98a48', .8), mat)); for (const [y, c, r] of [[.075, '#ff9ec4', .045], [.13, '#ffe08a', .036]]) { const b = new THREE.Mesh(w.pinta(new THREE.SphereGeometry(r, 14, 10), c, .5), mat); b.position.y = y; cono.add(b); } cono.position.set(.1, -.53, 0); cono.rotation.z = -PI / 2; cono.visible = false; brazos[1].add(cono); let hel = 0;
  const api = {
    g, pel, mat, som, cono, sentada: false, recta: false, brazosArriba: 0, saluda: 0,
    helado(s) { hel = s; cono.visible = s > 0; },
    // v = velocidad en m/s, enAire = está saltando, y0 = altura del suelo bajo los pies
    anima(dt, v, enAire, y0) {
      vel = mezcla(vel, v, 1 - Math.exp(-dt * 10)); const cor = clamp((vel - 3.6) / 3.4, 0, 1), an = clamp(vel / 1.6, 0, 1), paso = mezcla(1.36, 2.5, cor); f += vel * dt / paso * PI * 2; const k = 1 - Math.exp(-dt * 11); sen = mezcla(sen, api.sentada ? 1 : 0, k); aire = mezcla(aire, enAire ? 1 : 0, k); if (hel > 0 && (hel -= dt) <= 0) cono.visible = false;
      const A = mezcla(.5, .92, cor) * an * (1 - sen), T = w.t;
      [0, 1].forEach(i => { const h = f + i * PI, s = Math.sin(h), c = Math.cos(h); let m = s * A + cor * .16 * an, r = (.12 + Math.max(0, c) * mezcla(.95, 1.75, cor)) * an + .03; m = mezcla(m, i ? .75 : -.1, aire); r = mezcla(r, i ? 1.25 : .5, aire); m = mezcla(m, PI / 2 - .06, sen); r = mezcla(r, (api.recta ? .12 : 1.42) + Math.sin(T * 1.3 + i) * .05, sen); muslos[i].rotation.z = m; piernas[i].rotation.z = -r;
        let b = -s * A * .85, o = .09; const ag = i === 1 && hel > 0; if (cor > .02 || ag) b += cor * .15; if (sen > .01) b = mezcla(b, .55, sen); if (api.brazosArriba) { b = mezcla(b, 1.25, api.brazosArriba); } if (ag) { b = 1.25; } brazos[i].rotation.z = b; if (i === 1 && api.saluda > 0) { brazos[i].rotation.z = 2.75; o = -.35 + Math.sin(T * 11) * .28; } brazos[i].rotation.x = (i ? -1 : 1) * o; });
      if (api.saluda > 0) api.saluda -= dt; inc = mezcla(inc, -(.03 + cor * .2) * an, k); cuerpo.rotation.set(Math.sin(f) * .025 * an, Math.sin(f) * .1 * an, inc * (1 - sen) + Math.sin(T * 1.6) * .006); pel.position.y = mezcla(.905 + (Math.abs(Math.cos(f)) - .62) * mezcla(.035, .1, cor) * an - .008, .12, sen); som.position.set(g.position.x, y0 + .03, g.position.z); const al = g.position.y - y0; som.visible = g.visible && al < 5 && al > -.6; som.scale.setScalar(1 + al * .3); som.material.opacity = .55 / (1 + al * 1.6);
    },
    ve(b) { g.visible = b; som.visible = b; }, quita() { w.movs.remove(g, som); },
  };
  return api;
}

export function creaPerro(w, tr) {
  const mat = w.sitio(), g = new THREE.Group(), P = n => { const q = new THREE.Group(); for (const p in w.protos[n]) q.add(new THREE.Mesh(w.protos[n][p], mat)); return q; }, cu = P('perro'), rabo = P('perro_rabo'), patas = []; rabo.position.set(-.38, .47, 0); cu.add(rabo); g.add(cu);
  for (const [x, z] of [[.24, .085], [.24, -.085], [-.28, .08], [-.28, -.08]]) { const p = P('perro_pata'); p.position.set(x, .37, z); g.add(p); patas.push(p); }
  w.movs.add(g); const som = mancha(w, .6, 1.1, .5), pos = new THREE.Vector3(13.5, .15, 33.5); let yaw = 2.4, f = 0, v = 0, met = null, esp = 1, cam = null, tCam = 0;
  return {
    g, pos, mat, amigo: false, lleva: null, salto: 0,
    // va hacia (x, z) y se para a "cerca" metros; si hay un obstáculo en línea recta, busca camino
    cuadro(dt, obj, tr2, radio = 1.6, prisa = 7.5) {
      let ox = 0, oz = 0, d = 0; const libre = this.amigo || obj?.fijo;
      if (!libre) { esp -= dt; if (esp < 0) { if (met) { met = null; esp = 2 + Math.random() * 4; } else { const c = tr.cerca(13 + (Math.random() - .5) * 12, 33 + (Math.random() - .5) * 9, .4); met = { x: c[0], z: c[1] }; esp = 5; } } obj = met; radio = .4; prisa = 1.3; }
      if (obj) { let X = obj.x, Z = obj.z; d = Math.hypot(X - pos.x, Z - pos.z); tCam -= dt; if (d > 3 && tCam < 0) { tCam = .8; let recto = true; for (let s = .5; s < d && recto; s += .5) recto = !tr.bloq(pos.x + (X - pos.x) * s / d, pos.z + (Z - pos.z) * s / d); cam = recto ? null : tr.ruta(pos.x, pos.z, X, Z, 'pie'); } if (d <= 3) cam = null; if (cam?.length > 1) { while (cam.length > 2 && Math.hypot(cam[1][0] - pos.x, cam[1][1] - pos.z) < .9) cam.shift(); X = cam[1][0]; Z = cam[1][1]; } const e = Math.hypot(X - pos.x, Z - pos.z) || 1; ox = (X - pos.x) / e; oz = (Z - pos.z) / e; if (d > 45 && this.amigo && !obj.fijo) { const c = tr.cerca(obj.x - ox * 6, obj.z - oz * 6, .35); pos.set(c[0], tr.suelo(...c), c[1]); } }
      const q = obj && d > radio ? clamp((d - radio) * 1.6, .8, prisa) : 0; v = mezcla(v, q, 1 - Math.exp(-dt * 5)); if (q || v > .3) { const y = Math.atan2(-oz, ox); yaw += giro(y - yaw) * (1 - Math.exp(-dt * 9)); const nx = pos.x + Math.cos(yaw) * v * dt, nz = pos.z - Math.sin(yaw) * v * dt; if (!tr.bloq(nx, pos.z)) pos.x = nx; if (!tr.bloq(pos.x, nz)) pos.z = nz; } else if (obj?.mira) yaw += giro(Math.atan2(-(obj.mira.z - pos.z), obj.mira.x - pos.x) - yaw) * (1 - Math.exp(-dt * 4));
      pos.y = mezcla(pos.y, tr.suelo(pos.x, pos.z), 1 - Math.exp(-dt * 14)); f += v * dt * 5.4; const an = clamp(v / 1.2, 0, 1), cor = clamp((v - 3) / 3, 0, 1), sen = an < .1 && this.amigo ? 1 : 0; this.sen = mezcla(this.sen || 0, this.salto > 0 ? 0 : sen, 1 - Math.exp(-dt * 5)); if (this.salto > 0) this.salto -= dt; const s = this.sen, br = this.salto > 0 ? Math.abs(Math.sin(this.salto * 9)) * .28 : 0;
      patas.forEach((p, i) => { const h = f + (cor > .5 ? (i > 1 ? 1.1 : 0) + (i % 2) * .5 : ((i === 0 || i === 3) ? 0 : PI)); p.rotation.z = Math.sin(h) * mezcla(.5, .95, cor) * an + (i > 1 ? s * 1.25 : 0); p.position.y = .37 + (i > 1 ? -s * .22 : 0); p.position.x = (i < 2 ? .24 : -.28 + s * .06); }); cu.rotation.z = s * .42 + Math.sin(f) * .05 * cor; cu.position.y = Math.abs(Math.sin(f)) * .05 * cor - s * .04; cu.position.x = -s * .02; rabo.rotation.y = Math.sin(w.t * (this.amigo ? 15 : 6)) * (this.amigo ? .7 : .3);
      g.position.set(pos.x, pos.y + br, pos.z); g.rotation.y = yaw; g.scale.setScalar(1.12); som.position.set(pos.x, pos.y + .03, pos.z); som.rotation.y = yaw; return d;
    },
    // sentado en el balancín
    sentado(dt) { this.sen = mezcla(this.sen || 0, 1, 1 - Math.exp(-dt * 5)); const s = this.sen; patas.forEach((p, i) => { p.rotation.z = i > 1 ? s * 1.25 : 0; p.position.y = .37 - (i > 1 ? s * .22 : 0); }); cu.rotation.z = s * .42; cu.position.y = -s * .04; rabo.rotation.y = Math.sin(w.t * 15) * .7; v = 0; },
    boca(o) { o.set(pos.x + Math.cos(yaw) * .72, pos.y + .72, pos.z - Math.sin(yaw) * .72); return o; }, get yaw() { return yaw; }, pon(x, y, z, a) { pos.set(x, y, z); yaw = a; g.position.copy(pos); g.rotation.y = yaw; som.position.set(x, y - 5, z); }, quita() { w.movs.remove(g, som); },
  };
}
