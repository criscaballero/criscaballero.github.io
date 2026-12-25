// El puesto de butter chicken de la sala de Singapur: mostrador, perola humeante, plato que se va vaciando y cartel.
import * as THREE from 'three';
import { mergeGeometries } from './vendor/utils/BufferGeometryUtils.js';
import { t } from './comun.js';

const X = 4.15, Z = 1.5, GIRO = Math.PI - .35, BOCADOS = 4, DURA = 9.5;  // el frente mira al centro de la sala
export const PUESTO = { obs: [X, Z, .75, 1.75, GIRO], cosa: { id: 'comida', x: X + Math.cos(GIRO) * .75 + Math.sin(GIRO) * .36, z: Z - Math.sin(GIRO) * .75 + Math.cos(GIRO) * .36, y: 1.62, r: 1.5 } };

export function creaPuesto(w) {
  const g = new THREE.Group(), mat = w.sitio(); mat.userData.sitio.value.set(.75, .7, .9, 0); g.position.set(X, 0, Z); g.rotation.y = GIRO;
  const pon = (geo, c, rug, x, y, z, padre = g) => { const m = new THREE.Mesh(w.pinta(geo, c, rug), mat); m.position.set(x, y, z); padre.add(m); return m; }, caja = (a, b, c) => new THREE.BoxGeometry(a, b, c), cil = (a, b, h, n = 28) => new THREE.CylinderGeometry(a, b, h, n), casco = (r, alto) => new THREE.SphereGeometry(r, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2).scale(1, alto, 1);
  // mostrador de madera con un paño y dos postes con toldo
  pon(caja(.6, .86, 1.6), '#8a4f2a', .7, 0, .43, 0); for (let i = 0; i < 8; i++) pon(caja(.02, .74, .17), i % 2 ? '#a9633a' : '#9b5731', .7, .305, .43, -.7 + i * .2);
  pon(caja(.72, .05, 1.74), '#c98d55', .5, 0, .885, 0); pon(caja(.735, .012, .62), '#c8352b', .9, 0, .912, .42); for (const z of [.14, .7]) pon(caja(.74, .014, .03), '#f2b632', .8, 0, .912, z);
  for (const z of [-.8, .8]) pon(cil(.022, .022, 1.5, 12), '#6f3f22', .6, -.27, 1.65, z);
  for (let i = 0; i < 8; i++) { const m = pon(caja(.72, .025, .222), i % 2 ? '#fff3df' : '#d8452f', .85, 0, 2.33, -.777 + i * .222); m.rotation.z = -.2; pon(caja(.02, .11, .222), i % 2 ? '#fff3df' : '#d8452f', .85, .355, 2.205, -.777 + i * .222); }
  // perola de cobre con el guiso, los trozos de pollo, la nata y el cilantro
  const salsa = '#e2701c', P = new THREE.Group(); P.position.set(-.02, .91, -.42); g.add(P);
  pon(cil(.235, .16, .15, 32), '#b8683a', .3, 0, .085, 0, P); pon(new THREE.TorusGeometry(.235, .014, 8, 36).rotateX(Math.PI / 2), '#d98a55', .3, 0, .16, 0, P); pon(cil(.222, .222, .01, 32), salsa, .35, 0, .158, 0, P); for (const s of [-1, 1]) pon(new THREE.TorusGeometry(.05, .011, 8, 16), '#d98a55', .3, 0, .15, s * .25, P).rotation.y = Math.PI / 2;
  const trozos = (n, R, y, r, p) => { for (let i = 0; i < n; i++) { const a = i * 2.4, q = R * Math.sqrt((i + .5) / n); pon(new THREE.IcosahedronGeometry(r * (1 + (i % 3) * .14), 1).scale(1.2, .6, 1), i % 2 ? '#c9571a' : '#d8681f', .5, Math.cos(a) * q, y, Math.sin(a) * q, p); } }; trozos(9, .18, .165, .036, P);
  pon(new THREE.TorusGeometry(.1, .006, 6, 28, 5).rotateX(Math.PI / 2), '#fff0d6', .5, 0, .178, 0, P); for (let i = 0; i < 7; i++) pon(caja(.022, .004, .012), '#3f8f3a', .8, Math.cos(i * 1.9) * .13, .186, Math.sin(i * 1.9) * .13, P).rotation.y = i;
  // el plato: arroz, curry y pan naan; lo de comer mengua con cada bocado
  const L = new THREE.Group(); L.position.set(.12, .92, .42); g.add(L); pon(cil(.17, .11, .022, 36), '#f7f4ee', .25, 0, .011, 0, L); const comida = new THREE.Group(); comida.position.y = .02; L.add(comida);
  pon(casco(.075, .75), '#fffaf0', .9, 0, 0, -.06, comida); pon(casco(.085, .28), salsa, .35, .005, 0, .055, comida); trozos(4, .055, .024, .02, comida); comida.children.slice(-4).forEach(m => { m.position.z += .055; });
  const cesta = new THREE.Group(); cesta.position.set(-.17, .92, .5); g.add(cesta); for (let i = 0; i < 3; i++) { const m = pon(new THREE.SphereGeometry(.1, 20, 10).scale(1.25, .13, .85), ['#e9c483', '#dfb26b', '#edcc92'][i], .9, i * .012, .016 + i * .022, i * -.014, cesta); m.rotation.y = i * .5; for (let k = 0; k < 4; k++) pon(new THREE.SphereGeometry(.016, 8, 6).scale(1, .2, 1), '#a8692f', .9, Math.cos(k * 1.8 + i) * .06, .029 + i * .022, Math.sin(k * 1.8 + i) * .04, cesta); }
  // cartel pintado, sombra en el suelo y vapor
  const lz = (a, b) => { const c = document.createElement('canvas'); c.width = a; c.height = b; return c; }, c = lz(1024, 300), k = c.getContext('2d'), tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 4;
  const rotulo = () => { k.fillStyle = '#7d1f1a'; k.fillRect(0, 0, 1024, 300); k.strokeStyle = '#ffd45a'; k.lineWidth = 8; k.strokeRect(18, 18, 988, 264); k.textAlign = 'center'; k.fillStyle = '#ffd45a'; k.font = `800 128px ${getComputedStyle(document.body).fontFamily}`; k.fillText('Butter chicken', 512, 158, 940); k.fillStyle = '#fff3df'; k.font = `600 62px ${getComputedStyle(document.body).fontFamily}`; k.fillText(t('con arroz y pan naan', 'with rice and naan'), 512, 242, 900); tx.needsUpdate = true; };
  rotulo(); const car = new THREE.Mesh(new THREE.PlaneGeometry(1.5, .44), new THREE.MeshBasicMaterial({ map: tx, color: 0xe6e6e6 })); car.position.set(-.245, 1.9, 0); car.rotation.y = Math.PI / 2; g.add(car); pon(caja(.02, .48, 1.56), '#5a1512', .8, -.262, 1.9, 0);
  const s = lz(64, 64), q = s.getContext('2d'), gr = q.createRadialGradient(32, 32, 4, 32, 32, 32); gr.addColorStop(0, '#fff'); gr.addColorStop(1, 'rgba(255,255,255,0)'); q.fillStyle = gr; q.fillRect(0, 0, 64, 64); const bola = new THREE.CanvasTexture(s);
  const som = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.6).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: bola, color: 0, transparent: true, opacity: .55, depthWrite: false })); som.position.y = .012; g.add(som);
  const vapor = Array.from({ length: 5 }, (_, i) => { const v = new THREE.Sprite(new THREE.SpriteMaterial({ map: bola, transparent: true, depthWrite: false, opacity: 0 })); g.add(v); return v; });
  // todo lo fijo en una sola malla, y la comida en otra
  const junta = (r, menos) => { r.updateMatrixWorld(true); const inv = r.matrixWorld.clone().invert(), M = []; r.traverse(o => { if (o.material !== mat) return; for (let p = o; p && p !== r; p = p.parent) if (p === menos) return; M.push(o); }); const G = mergeGeometries(M.map(o => { const q = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone(); return q.applyMatrix4(inv.clone().multiply(o.matrixWorld)); })); M.forEach(o => { o.geometry.dispose(); o.removeFromParent(); }); r.add(new THREE.Mesh(G, mat)); };
  junta(comida); junta(g, comida);
  let ini = -99, T = 0, veces = 0; const queda = () => { const p = (T - ini) / DURA; return p > 1.6 || p < 0 ? 1 : p > 1 ? 0 : 1 - Math.floor(p * BOCADOS + .35) / BOCADOS; };
  return {
    g, rotulo, frente: Math.PI + GIRO, get comiendo() { return T - ini < DURA; }, deja() { ini = -99; },
    paso(x) { T = x; const m = Math.max(.001, queda()); comida.scale.setScalar(m > .01 ? .45 + m * .55 : .001); vapor.forEach((v, i) => { const f = (x * .32 + i / 5) % 1; v.position.set(-.02 + Math.sin(x * .9 + i * 2) * .03, 1.1 + f * .55, -.42 + Math.cos(x * .7 + i * 3) * .05); v.scale.setScalar(.1 + f * .2); v.material.opacity = Math.sin(f * Math.PI) * .2; }); },
    come(persona) { if (T - ini < DURA) return null; ini = T; persona.come(DURA); return [t('Butter chicken con arroz y naan. Mi comida favorita en Singapur.', 'Butter chicken with rice and naan. My favourite food in Singapore.'), t('Otro plato. Con el naan se rebaña la salsa.', 'Another plate. The naan is for mopping up the sauce.'), t('Tercer plato. Así pasé un curso entero.', 'Third plate. That’s how I spent a whole year.')][Math.min(veces++, 2)]; },
  };
}
