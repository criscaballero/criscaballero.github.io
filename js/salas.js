// El interior de los edificios: una sala por sitio, con su luz calculada, su gente y cosas que se pueden usar.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/loaders/GLTFLoader.js';
import { MeshoptDecoder } from './vendor/libs/meshopt_decoder.module.js';
import { matFijo, matUtil } from './luz.js';
import { LUGARES } from './mundo.js';
import { t } from './comun.js';
import { PINTA, IMAGENES } from './pantallas.js';
import { creaPuesto, PUESTO } from './puesto.js';

const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), TAU = Math.PI * 2;
// qué se puede hacer con cada cosa de cada sala: nombre corto y texto del botón
export const COSAS = {
  uc3m: { titulo: ['El doble grado', 'The double degree', 'Leer la pizarra', 'Read the blackboard'], asignaturas: ['Asignaturas', 'Courses', 'Ver las asignaturas', 'See the courses'], club: ['Business Analytics UC3M', 'Business Analytics UC3M', 'Leer el cartel', 'Read the poster'] },
  singapur: { cursos: ['Asignaturas en NTU', 'NTU courses', 'Ver las asignaturas', 'See the courses'], intercambio: ['El intercambio', 'The exchange', 'Mirar el mapa', 'Look at the map'], mahjong: [null, null, 'Sentarse a jugar', 'Sit down and play'], comida: ['Butter chicken', 'Butter chicken', 'Comer butter chicken', 'Eat butter chicken'], bao: ['Xiao long bao', 'Xiao long bao', 'Comer xiao long bao', 'Eat xiao long bao'], milo: ['Milo', 'Milo', 'Beber Milo', 'Drink Milo'] },
  biblioteca: { articulos: ['Artículos que escribí', 'Articles I wrote', 'Hojear los artículos', 'Browse the articles'], palabra: ['La palabra del día', 'Word of the day', 'Jugar', 'Play'], revista: ['Business Analytics UC3M', 'Business Analytics UC3M', 'Leer', 'Read'] },
  ttd: { que: ['Qué hace la empresa', 'What the company does', 'Ver la explicación', 'See how it works'], subasta: ['Subasta en 100 ms', 'Auction in 100 ms', 'Pujar por un anuncio', 'Bid for an ad'], trabajo: ['Mi mesa', 'My desk', 'Ver qué hice aquí', 'See what I did here'] },
  ey: { que: ['Qué hace la empresa', 'What the company does', 'Ver la explicación', 'See how it works'], trabajo: ['Mi mesa', 'My desk', 'Ver qué hice aquí', 'See what I did here'], grafo: ['Del texto al grafo', 'From text to graph', 'Probar', 'Try it'] },
  prosper: { que: ['Qué hace la empresa', 'What the company does', 'Ver la explicación', 'See how it works'], llamada: ['Llamada con un agente de voz', 'Call with a voice agent', 'Contestar', 'Pick up'], fellowship: ['Excellence Fellowship 2027', 'Excellence Fellowship 2027', 'Leer', 'Read'] },
  arena: { vortex: ['Vortex', 'Vortex', 'Ver la demo de Vortex', 'Watch the Vortex demo'], preply: ['Language Progress Tracker', 'Language Progress Tracker', 'Ver la demo', 'Watch the demo'], equipo: ['Fotos', 'Photos', 'Ver las fotos', 'See the photos'] },
  lab: { nexthop: ['next-hop', 'next-hop', 'Ver next-hop', 'See next-hop'], bidatia: ['BiDATiA', 'BiDATiA', 'Ver BiDATiA', 'See BiDATiA'], columnas: ['Base de datos por columnas', 'Column database', 'Ver el proyecto', 'See the project'], web: ['Esta web', 'This website', 'Ver el proyecto', 'See the project'], caras: ['Anonimizador de caras', 'Face anonymizer', 'Ver el proyecto', 'See the project'], signos: ['Lengua de signos', 'Sign language', 'Ver el proyecto', 'See the project'], aventura: ['Plan your adventure', 'Plan your adventure', 'Ver el proyecto', 'See the project'], carrera: ['Estrategia de carrera', 'Race strategy', 'Sentarse y correr', 'Sit down and race'] },
  post: { carta: ['Escríbeme', 'Write to me', 'Escribir una carta', 'Write a letter'], cv: ['Mi CV', 'My CV', 'Coger el CV', 'Take the CV'], enlaces: ['LinkedIn y GitHub', 'LinkedIn & GitHub', 'Ver los enlaces', 'See the links'] },
};
// lo que dice quien está en la sala cuando se le habla
const GUIAS = {
  uc3m: ['En la pizarra está el doble grado de Cristina, y en la pared de la derecha las asignaturas.', 'Cristina’s double degree is on the blackboard, and her courses are on the right-hand wall.'],
  singapur: ['Aquí vino de intercambio. En el puesto hay butter chicken, que era su favorito, xiao long bao y Milo para beber. Y si sabes jugar, en la mesa del fondo falta una persona.', 'This is where she came on exchange. The stall has butter chicken, her favourite, plus xiao long bao and Milo to drink. And if you know how to play, that table at the back is one person short.'],
  biblioteca: ['Los nueve artículos de la mesa los escribió ella. En el ordenador hay una palabra nueva cada día.', 'She wrote the nine articles on the table. There’s a new word on the computer every day.'],
  ttd: ['¿Primera vez? La pantalla grande explica qué hace la empresa. En el tótem puedes pujar por un anuncio.', 'First time here? The big screen explains what the company does. You can bid for an ad on the kiosk.'],
  ey: ['Este es el wavespace de Madrid. La pantalla cuenta a qué se dedica EY. La mesa de Cristina es la del fondo a la derecha.', 'This is the Madrid wavespace. The screen explains what EY does. Cristina’s desk is at the back on the right.'],
  prosper: ['Si suena el teléfono del mostrador, cógelo: contesta un agente de voz.', 'If the phone on the counter rings, pick it up: a voice agent will answer.'],
  arena: ['Hay dos trofeos, uno por cada hackatón. Acércate y mira las demos.', 'There are two trophies, one per hackathon. Walk up and watch the demos.'],
  lab: ['Cada panel es un proyecto. Y ese asiento de carreras funciona.', 'Each panel is a project. And that racing seat works.'],
  post: ['Puedes dejar una carta en el mostrador o llevarte el CV.', 'You can leave a letter at the counter or take a CV with you.'],
};
// las que cuelgan de la pared llevan el rótulo por debajo, para no taparlas
const BAJAS = new Set(['uc3m.titulo', 'uc3m.asignaturas', 'uc3m.club', 'singapur.cursos', 'singapur.intercambio', 'ttd.que', 'ey.que', 'prosper.que', 'prosper.fellowship', 'arena.equipo']);
// hacia dónde da la ventana de cada sala: punto de vista en la ciudad, altura y giro
const VENTANA = { ey: [66, 62, -24, 2.2], ttd: [-4, 21, -20, -1.2], singapur: [-120, 16, -14, -.5], uc3m: [-62, 5, -12, -.9], biblioteca: [-64, 4, 26, -1.2], prosper: [122, 6, -14, -1.9], post: [30, 4, 121, -2.4] };

export function creaSalas(w) {
  const lector = new GLTFLoader(); lector.setMeshoptDecoder(MeshoptDecoder); const R = w.RAIZ + 'salas/', listas = {}, mD = matUtil('uv'); let act = null;
  // ---------- por dónde se puede andar ----------
  function terreno(d) {
    const hw = d.W / 2, hd = d.D / 2, O = d.obs.map(([x, z, a, b, r]) => ({ x, z, a: a / 2, b: b / 2, c: Math.cos(r), s: Math.sin(r) })), en = (x, z, m = 0) => d.radio ? Math.hypot(x, z) < d.radio - m : Math.abs(x) < hw - m && Math.abs(z) < hd - m;
    const dist = (o, x, z) => { const X = x - o.x, Z = z - o.z, p = Math.abs(X * o.c - Z * o.s) - o.a, q = Math.abs(X * o.s + Z * o.c) - o.b; return p < 0 && q < 0 ? Math.max(p, q) : Math.hypot(Math.max(p, 0), Math.max(q, 0)); };
    const choca = (x, z, r) => !en(x, z, r) || O.some(o => dist(o, x, z) < r), bloq = (x, z) => choca(x, z, 0);
    function cerca(x, z, r = .3, prueba) { for (let a = 0; a < 14; a += .2) for (let i = 0, n = Math.max(1, Math.ceil(a * 12)); i < n; i++) { const g = i / n * TAU, X = x + Math.cos(g) * a, Z = z + Math.sin(g) * a; if (!choca(X, Z, r) && (!prueba || prueba(X, Z))) return [X, Z]; } return [0, hd - 1.2]; }
    const E = .25, nx = Math.ceil(d.W / E), nz = Math.ceil(d.D / E), lib = new Uint8Array(nx * nz); for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) lib[j * nx + i] = choca((i + .5) * E - hw, (j + .5) * E - hd, .3) ? 0 : 1;
    function ruta(ax, az, bx, bz) { // anchura desde el destino, y después se suaviza
      const cel = (x, z) => { const [X, Z] = cerca(x, z, .32); return clamp(Math.floor((Z + hd) / E), 0, nz - 1) * nx + clamp(Math.floor((X + hw) / E), 0, nx - 1); }, A = cel(ax, az), B = cel(bx, bz), D = new Float32Array(nx * nz).fill(1e9), q = [B]; D[B] = 0;
      for (let h = 0; h < q.length; h++) { const k = q[h], i = k % nx, j = (k / nx) | 0; for (const [p, r] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const I = i + p, J = j + r, n = J * nx + I; if (I < 0 || J < 0 || I >= nx || J >= nz || !lib[n]) continue; const c = D[k] + (p && r ? 1.414 : 1); if (c < D[n] - .01) { D[n] = c; q.push(n); } } }
      if (D[A] > 1e8) return null; const P = []; let k = A; for (let s = 0; s < 900; s++) { P.push([(k % nx + .5) * E - hw, (((k / nx) | 0) + .5) * E - hd]); if (k === B) break; let m = k; const i = k % nx, j = (k / nx) | 0; for (const [p, r] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const I = i + p, J = j + r, n = J * nx + I; if (I >= 0 && J >= 0 && I < nx && J < nz && D[n] < D[m]) m = n; } if (m === k) break; k = m; }
      const recta = (a, b) => { const L = Math.hypot(b[0] - a[0], b[1] - a[1]); for (let s = 0; s < L; s += .12) if (choca(a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L, .27)) return false; return true; }, S = [P[0]]; let i = 0; while (i < P.length - 1) { let j = P.length - 1; while (j > i + 1 && !recta(P[i], P[j])) j--; S.push(P[j]); i = j; } return S;
    }
    return { bloq, choca, cerca, ruta, suelo: () => 0, sol: () => [.6, .6], macizo: (x, z) => !en(x, z, .18), calzada: () => false, techo: d.H };
  }
  // ---------- pantallas y carteles ----------
  function pantallas(k, malla, n, asp, s) {
    const im = IMAGENES[n]; let tx; const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color().setScalar(im?.luz ?? .95) });
    if (im) { const src = typeof im.src === 'function' ? im.src() : im.src; tx = w.tl.load(src); tx.colorSpace = THREE.SRGBColorSpace; tx.flipY = false; tx.anisotropy = 4; mat.map = tx; }
    else { const base = n.replace(/\d+$/, ''), P = PINTA[n] || PINTA[base] || PINTA.pc, H = P.px || 512, W = Math.round(H * asp), c = document.createElement('canvas'); c.width = Math.min(2048, W); c.height = Math.round(c.width / asp); const g = c.getContext('2d'); tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.flipY = false; tx.anisotropy = 4; mat.map = tx; mat.color.setScalar(P.luz ?? .95); const i = +(n.match(/\d+$/)?.[0] ?? 0); let ult = -1; const pinta = T => { g.setTransform(1, 0, 0, 1, 0, 0); P(g, c.width, c.height, T, i); tx.needsUpdate = true; }; pinta(0); if (P.cada) s.vivas.push({ paso(T) { const q = Math.floor(T / P.cada); if (q !== ult) { ult = q; pinta(T); } } }); s.repinta.push(() => pinta(w.t)); }
    malla.material = mat;
  }
  // la ciudad de verdad, vista por la ventana
  const camV = new THREE.PerspectiveCamera(58, 2, 1, 1500), rtV = new THREE.WebGLRenderTarget(1024, 512, { type: THREE.HalfFloatType }), mV = new THREE.MeshBasicMaterial({ map: rtV.texture }); rtV.texture.repeat.set(1, -1); rtV.texture.offset.set(0, 1); rtV.texture.wrapT = THREE.RepeatWrapping;
  function vista(k) { const L = LUGARES[k], v = VENTANA[k] || [L.puerta[0], 4, L.puerta[1], -Math.PI / 2]; camV.position.set(v[0], v[1], v[2]); const a = v[3], b = v[1] > 15 ? -.2 : .12; camV.lookAt(v[0] + Math.cos(a), v[1] + b, v[2] - Math.sin(a)); w.fotoCiudad(camV, rtV); mV.color.setScalar(w.expCiudad / 1.02); }

  // ---------- cargar una sala ----------
  const carga = k => listas[k] ??= (async () => {
    const [g, d, lm] = await Promise.all([lector.loadAsync(R + k + '.glb'), fetch(R + k + '.json').then(r => { if (!r.ok) throw new Error(k); return r.json(); }), w.tl.loadAsync(R + k + '.webp')]); lm.flipY = false; lm.channel = 1; lm.minFilter = THREE.LinearMipmapLinearFilter; lm.anisotropy = 4;
    if (k === 'singapur') { d.obs.push(PUESTO.obs); d.cosas.push(...PUESTO.cosas); }
    const s = { k, d, g: new THREE.Group(), tr: terreno(d), vivas: [], repinta: [] }, luces = { vacio: lm, sala: { a: { value: lm }, b: { value: lm } } }; g.scene.updateMatrixWorld(true); const M = []; g.scene.traverse(o => { if (o.isMesh) M.push(o); });
    for (const o of M) { let q = o; while (q && !q.name.includes('|')) q = q.parent; const n = q?.name || '|', [tipo, a] = n.split('|'), m = new THREE.Mesh(o.geometry, null); m.matrixAutoUpdate = false; m.matrix.copy(o.matrixWorld); s.g.add(m);
      if (tipo === 'E') m.material = matFijo(a, 'sala', luces, w.tex); else if (tipo === 'D') m.material = mD; else if (a === 'luz') m.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(5.5, 5, 4.3) }); else if (a === 'neon1') m.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(5, .7, 2.6) }); else if (a === 'neon2') m.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(.6, 3.6, 3.2) }); else if (a === 'ventana') m.material = mV; else pantallas(k, m, a, d.aspecto[a] || 1.6, s); }
    if (k === 'singapur') { s.puesto = creaPuesto(w); s.g.add(s.puesto.g); s.vivas.push(s.puesto); s.repinta.push(s.puesto.rotulo); }
    // la gente de la sala: avatares variados, sin repetir hasta que se acaben
    const G = await w.conGente, usa = { m: [...G.deSexo.f], h: [...G.deSexo.m] }, sig = { m: k.length * 3, h: k.length * 5 }; s.gente = d.gente.map((p, i) => { const q = usa[p.sexo] || usa.m, z = p.sexo === 'h' ? 'h' : 'm'; return { ...p, a: q[sig[z]++ % q.length], s: 1, fase: i * 7.3 + 1, luz: [.6, .6, .85, 0], sin: /mesa|sienta/.test(p.clip) }; }); s.guia = s.gente.find(p => p.clip === 'habla') || s.gente.find(p => /quieta/.test(p.clip));
    s.expo = { biblioteca: 1.5, uc3m: 1.12, arena: 1.35 }[k] || 1; s.cosas = d.cosas.filter(c => COSAS[k]?.[c.id] && (c.id !== 'equipo' || IMAGENES.hayFotos)).map(c => { const T = COSAS[k][c.id]; return { ...c, y: BAJAS.has(k + '.' + c.id) ? .6 : c.y, k, get nombre() { return T[0] && t(T[0], T[1]); }, get txt() { return t(T[2], T[3]); } }; }); return s;
  })().catch(e => { delete listas[k]; throw e; });

  return {
    carga, hay: k => k in COSAS, get act() { return act; }, get guia() { return t(...GUIAS[act.k]); },
    async entra(k) { const s = await carga(k); act = s; if (!s.lista) { w.esc.add(s.g); s.lista = true; } s.repinta.forEach(f => f()); w.dentro(s, () => vista(k)); return s; },
    sal() { if (!act) return; w.dentro(null); act = null; },
    cuadro(T) { act?.vivas.forEach(v => v.paso(T)); },
  };
}
