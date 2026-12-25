// La ciudad en 3D: carga, tráfico, cámara guiada por el scroll y postproceso.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/loaders/GLTFLoader.js';
import { MeshoptDecoder } from './vendor/libs/meshopt_decoder.module.js';
import { U, HORAS, mezclarHoras, matFijo, matUtil, matHoja, crearCielo, crearAgua, NIVEL } from './luz.js';
import { creaGente } from './gente.js';

const RAIZ = new URL('../assets/mundo/', import.meta.url).href;
const TAU = Math.PI * 2, lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), suave = t => t * t * (3 - 2 * t);

// Encuadres por sección. p = cámara, t = objetivo, f = campo de visión vertical. m* = variante para móvil.
export const VISTAS = {
  inicio:   { p: [-8, 47, 244], t: [4, 22, 10], f: 32, mp: [10, 74, 300], mt: [8, 10, 20], mf: 38 },
  ttd:      { p: [38, 17, 27], t: [-1, 25, -26], f: 40, mp: [30, 20, 42], mt: [-2, 25, -28], mf: 50 },
  ey:       { p: [26, 30, 58], t: [74, 34, -30], f: 46, mp: [34, 34, 74], mt: [74, 30, -30], mf: 56 },
  arena:    { p: [-31, 13, -43], t: [9, 7, -77], f: 42, mp: [31, 30, -14], mt: [-1, 7, -86], mf: 44 },
  lab:      { p: [30, 24, 74], t: [66, 4, 24], f: 38, mp: [36, 30, 82], mt: [64, 3, 26], mf: 46 },
  uc3m:     { p: [-49, 23, 11], t: [-69, 6, -31], f: 44, mp: [-58, 36, 24], mt: [-66, 5, -30], mf: 52 },
  biblioteca: { p: [-59, 13, 66], t: [-67.5, 6, 20], f: 38, mp: [-65, 20, 72], mt: [-66, 3, 22], mf: 44 },
  singapur: { p: [-84, 24, 34], t: [-128, 12, -10], f: 42, mp: [-88, 30, 44], mt: [-128, 11, -12], mf: 50 },
  vacante:  { p: [-70, 92, 118], t: [10, 4, -6], f: 34, mp: [-40, 120, 170], mt: [0, 0, -4], mf: 42 },
  hobbies:  { p: [-94, 20, 122], t: [-104, 3, 68], f: 42, mp: [-96, 26, 134], mt: [-106, 2, 70], mf: 52 },
  prosper:  { p: [96, 22, 14], t: [130, 12, -32], f: 42, mp: [100, 26, 22], mt: [130, 12, -32], mf: 50 },
  post:     { p: [2, 12, 156], t: [38, 5, 114], f: 40, mp: [8, 16, 170], mt: [36, 5, 114], mf: 48 },
};
// Lugares: centro para etiquetas, radio en el que el dron capta la señal, punto de llegada del piloto automático
// y puerta (x, z) a la que se llega a pie o en coche.
export const LUGARES = {
  uc3m:    { c: [-65, 27, -32], r: 34, ir: [-60, 19, 8], mira: [-65, 8, -30], puerta: [-65.3, -21.7] },
  singapur: { c: [-128, 25, -34], r: 30, ir: [-96, 21, 12], mira: [-128, 11, -30], puerta: [-126.3, -21.5] },
  biblioteca: { c: [-66, 20, 14], r: 24, ir: [-64, 13, 52], mira: [-66, 5, 20], puerta: [-65.8, 22.4] },
  ttd:     { c: [-4, 64, -30], r: 30, ir: [14, 22, 14], mira: [-4, 26, -30], puerta: [-4, -20.5] },
  ey:      { c: [74, 86, -30], r: 30, ir: [46, 32, 26], mira: [74, 34, -30], puerta: [75.95, -10.8] },
  arena:   { c: [1, 26, -90], r: 34, ir: [-25, 15, -46], mira: [1, 8, -90], puerta: [1, -65] },
  lab:     { c: [61, 18, 27], r: 28, ir: [56, 17, 66], mira: [61, 5, 27], puerta: [61, 42.6] },
  range:   { c: [-104, 14, 68], r: 34, ir: [-94, 16, 112], mira: [-104, 2, 66], puerta: [-116, 64] },
  prosper: { c: [128, 30, -26], r: 28, ir: [106, 18, 10], mira: [128, 9, -28], puerta: [128.5, -10.8] },
  post:    { c: [36, 17, 115], r: 24, ir: [14, 12, 142], mira: [36, 5, 115], puerta: [33.8, 117.25] },
};

export async function crearMundo(lienzo, opc = {}) {
  const movil = matchMedia('(pointer: coarse)').matches || innerWidth < 760, reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ren = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, powerPreference: 'high-performance', stencil: false, alpha: false });
  const gl = ren.getContext(), dbg = gl.getExtension('WEBGL_debug_renderer_info'), gpu = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '';
  const porSoftware = /swiftshader|llvmpipe|software|basic render/i.test(gpu);
  ren.toneMapping = THREE.AgXToneMapping; ren.outputColorSpace = THREE.SRGBColorSpace; ren.autoClear = true; ren.info.autoReset = false;
  let nivel = opc.calidad ?? (porSoftware ? 0 : movil ? 1 : 2);   // 0 mínimo · 1 móvil · 2 escritorio
  const maxTex = Math.min(ren.capabilities.getMaxAnisotropy(), 8);
  const esc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, 1, 1, 3200); esc.matrixWorldAutoUpdate = true;
  const avance = opc.avance || (() => {});

  // ---------- texturas ----------
  const tl = new THREE.TextureLoader(), cache = {};
  function tex(n, datos = false, rep = true) {
    if (cache[n]) return cache[n];
    const t = tl.load(RAIZ + n + '.webp'); if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; if (!datos) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = maxTex; return cache[n] = t;
  }
  const px = new THREE.DataTexture(new Uint8Array([128, 128, 128, 255]), 1, 1); px.needsUpdate = true;
  const luces = { vacio: px, suelo: { a: { value: px }, b: { value: px } }, edif: { a: { value: px }, b: { value: px } } }, suf = nivel >= 2 ? '' : '_m', horasListas = {};
  const cargaLuz = h => horasListas[h] ??= Promise.all(['suelo', 'edif'].map(a => tl.loadAsync(`${RAIZ}luz_${a}_${h}${suf}.webp`).then(t => { t.flipY = false; t.channel = 1; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; ren.initTexture(t); return t; }))).catch(e => { delete horasListas[h]; throw new Error('No se ha podido cargar la luz: ' + h); });

  U.uMacro.value = tex('macro', true); U.uAguaN.value = tex('agua_n', true);
  const costa = tl.load(RAIZ + 'costa.png'); costa.generateMipmaps = false; costa.minFilter = THREE.LinearFilter; U.uCostaTex.value = costa;

  const lector = new GLTFLoader(); lector.setMeshoptDecoder(MeshoptDecoder);
  let hora = opc.hora || 'dia', leido = 0;
  const paso = p => { leido += p; avance(Math.min(.98, leido)); };
  const [gltf, datos] = await Promise.all([
    lector.loadAsync(RAIZ + 'mundo.glb').then(g => (paso(.5), g)), fetch(RAIZ + 'mundo.json').then(r => r.json()),
    cargaLuz(hora).then(l => { luces.suelo.a.value = luces.suelo.b.value = l[0]; luces.edif.a.value = luces.edif.b.value = l[1]; paso(.3); }),
  ]);
  mezclarHoras(hora, hora, 0);

  // ---------- montar la escena ----------
  const fijo = new THREE.Group(), movs = new THREE.Group(), actores = new THREE.Group(), protos = {}, pant = {}; esc.add(fijo, movs, actores);
  const mU = matUtil('uv'), mI = matUtil('inst'), mL = matUtil('libre'), mLD = matUtil('libre', 'doble'), sitio = () => { const m = matUtil('libre', 'sitio'); return m; };
  gltf.scene.updateMatrixWorld(true);
  const mallas = []; gltf.scene.traverse(o => { if (o.isMesh) mallas.push(o); });
  for (const o of mallas) {
    let n = o.name, q = o; while (!/[|]/.test(n) && q.parent) { q = q.parent; n = q.userData.name || q.name; } // three limpia los nombres: '|' puede llegar como ''
    n = o.userData.name || (gltf.parser.json.nodes[gltf.parser.associations.get(q)?.nodes ?? gltf.parser.associations.get(o)?.nodes]?.name) || n;
    const [tipo, a, b] = n.split('|'); const g = o.geometry, quieta = m => { m.matrixAutoUpdate = false; m.matrix.copy(o.matrixWorld); return m; };
    if (tipo === 'P') { // las posiciones vienen cuantizadas: aquí hacen falta en metros
      const q0 = g.attributes.position, f = new Float32Array(q0.count * 3); for (let i = 0; i < q0.count; i++) { f[i * 3] = q0.getX(i); f[i * 3 + 1] = q0.getY(i); f[i * 3 + 2] = q0.getZ(i); }
      g.setAttribute('position', new THREE.BufferAttribute(f, 3)); g.applyMatrix4(o.matrixWorld); g.computeBoundingSphere();
    }
    if (tipo === 'E') { const m = quieta(new THREE.Mesh(g, matFijo(b, a, luces, tex))); m.name = b; fijo.add(m); }
    else if (tipo === 'D') fijo.add(quieta(new THREE.Mesh(g, mU)));
    else if (tipo === 'X') { const m = quieta(new THREE.Mesh(g, null)); pant[a] = m; fijo.add(m); }
    else (protos[a] ??= {})[b] = g;
  }
  // instancias quietas
  const col = new THREE.Color(), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const pon = (x, y, z, r, s) => M.compose(P.set(x, y, z), Q.setFromAxisAngle(UP, r), typeof s === 'number' ? S.setScalar(s) : S.fromArray(s));
  const hojas = tex('hojas', false, false); hojas.flipY = true; const mH = matHoja(hojas), mFlota = matUtil('inst', 'flota'), mAla = matUtil('inst', 'ala');
  mAla.side = THREE.DoubleSide;
  function instanciar(n, filas, mat, rec = true) {
    const out = [];
    for (const parte in protos[n]) {
      const g = protos[n][parte].clone(), N = filas.length, L = new Float32Array(N * 4), T = new Float32Array(N * 3).fill(1), m = new THREE.InstancedMesh(g, parte === 'hoja' ? mH : mat, N);
      filas.forEach((f, i) => { m.setMatrixAt(i, pon(f[0], f[1], f[2], f[3], f[4])); L.set(f.slice(5, 9), i * 4); if (f[9]) { col.set(f[9]); T.set([col.r, col.g, col.b], i * 3); } });
      g.setAttribute('aLuz', new THREE.InstancedBufferAttribute(L, 4)); g.setAttribute('aTinte', new THREE.InstancedBufferAttribute(T, 3)); m.computeBoundingSphere(); m.frustumCulled = rec; out.push(m);
    }
    return out;
  }
  const denso = nivel >= 1 ? 1 : .6, flota = {};
  for (const n in datos.inst) { if (/persona/.test(n)) continue; let f = datos.inst[n]; if (nivel < 2 && n === 'arbusto') f = f.filter((_, i) => i % 3 < 2); if (denso < 1 && /frondoso|pino|cipres/.test(n)) f = f.filter((_, i) => i % 3 < 2); if (n === 'coche' || n === 'furgon') f = [...f, ...Array(14).fill([0, -50, 0, 0, .001, 1, 1, 1, .2, '#ffffff'])]; const ms = instanciar(n, f, n === 'velero' ? mFlota : mI, !/coche|furgon/.test(n)); if (n === 'coche' || n === 'furgon') flota[n] = { ms, filas: f, libres: Array.from({ length: 14 }, (_, i) => f.length - 14 + i) }; fijo.add(...ms); }

  // ---------- pantallas gigantes ----------
  const lz = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }, cT = lz(690, 400), cA = lz(1085, 290), tT = new THREE.CanvasTexture(cT), tA = new THREE.CanvasTexture(cA);
  for (const t of [tT, tA]) { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.flipY = false; }
  const mPant = t => { const m = new THREE.MeshBasicMaterial({ map: t }); m.onBeforeCompile = s => { for (const k in U) s.uniforms[k] = U[k]; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float u_noche;').replace('#include <opaque_fragment>', 'outgoingLight *= 0.75 + 0.75*u_noche;\n#include <opaque_fragment>'); }; return m; };
  if (pant.pantalla_ttd) pant.pantalla_ttd.material = mPant(tT); if (pant.pantalla_arena) pant.pantalla_arena.material = mPant(tA);
  let ptA = -1; const serie = Array.from({ length: 70 }, (_, i) => .5 + .12 * Math.sin(i * .4));
  function pintaTTD(t) {
    const g = cT.getContext('2d'), w = 690, h = 400; serie.push(clamp(.5 + .13 * Math.sin(t * 1.3) + .06 * Math.sin(t * 4.1) + (Math.random() - .5) * .06 + ((t % 14) > 12.6 ? .32 : 0), .05, .95)); serie.shift();
    g.fillStyle = '#07171a'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(120,220,205,.13)'; g.lineWidth = 2; for (let i = 1; i < 6; i++) { g.beginPath(); g.moveTo(0, 76 + i * 50); g.lineTo(w, 76 + i * 50); g.stroke(); }
    g.fillStyle = '#d9fbf4'; g.font = '700 40px "Mona Sans", sans-serif'; g.fillText(document.documentElement.lang === 'en' ? 'Real-time data' : 'Datos en tiempo real', 30, 56); const al = serie.slice(-9).some(v => v > .8);
    g.fillStyle = al ? '#ff6b52' : '#3ddc84'; g.beginPath(); g.arc(w - 44, 42, 14, 0, TAU); g.fill(); g.strokeStyle = al ? '#ff8a70' : '#49e2c4'; g.lineWidth = 7; g.lineJoin = 'round'; g.beginPath(); serie.forEach((v, i) => g.lineTo(i / 69 * w, h - 24 - v * 250)); g.stroke(); g.lineTo(w, h); g.lineTo(0, h); g.fillStyle = al ? 'rgba(255,107,82,.16)' : 'rgba(73,226,196,.14)'; g.fill();
    g.setLineDash([14, 12]); g.strokeStyle = 'rgba(255,207,74,.8)'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, h - 24 - .8 * 250); g.lineTo(w, h - 24 - .8 * 250); g.stroke(); g.setLineDash([]); tT.needsUpdate = true;
  }
  function pintaArena(k) {
    const g = cA.getContext('2d'), w = 1085, h = 290, A = [['HACKSPAIN 2026', 'Vortex · Prosper track', '#7b3ff2', '#ff5fa8'], ['PROJECT EUROPE 2026', 'Language Progress Tracker · Preply', '#1f4fd8', '#22c3b0']][k], G = g.createLinearGradient(0, 0, w, h); G.addColorStop(0, A[2]); G.addColorStop(1, A[3]); g.fillStyle = G; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(255,255,255,.09)'; for (let i = 0; i < 9; i++) { g.beginPath(); g.moveTo(i * 150 - 80, h); g.lineTo(i * 150 + 40, 0); g.lineTo(i * 150 + 90, 0); g.lineTo(i * 150 - 30, h); g.fill(); }
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = '800 108px "Mona Sans", sans-serif'; let f = 108; while (g.measureText(A[0]).width > w - 90) g.font = `800 ${--f}px "Mona Sans", sans-serif`; g.fillText(A[0], w / 2, 148); g.font = '600 46px "Mona Sans", sans-serif'; g.fillText(A[1], w / 2, 222); tA.needsUpdate = true;
  }
  pintaTTD(0); pintaArena(0);

  // ---------- cielo, agua, luces nocturnas ----------
  const cielo = crearCielo(), agua = crearAgua(); esc.add(cielo, agua);
  const halo = (() => { const c = lz(64, 64), g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.18, 'rgba(255,255,255,.42)'); r.addColorStop(.5, 'rgba(255,255,255,.09)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
  const farolas = (datos.inst.farola || []).map(f => [f[0] + Math.cos(f[3]) * 1.25, f[1] + 6.05, f[2] - Math.sin(f[3]) * 1.25]);
  const gF = new THREE.BufferGeometry(); gF.setAttribute('position', new THREE.Float32BufferAttribute(farolas.flat(), 3)); const mF = new THREE.PointsMaterial({ map: halo, color: new THREE.Color(3.2, 1.9, .85), size: 5.5, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, sizeAttenuation: true }); const pF = new THREE.Points(gF, mF); pF.renderOrder = 8; esc.add(pF);
  const F = datos.info.faro, haz = new THREE.Group(), gH = new THREE.CylinderGeometry(7, .5, 110, 20, 1, true); gH.translate(0, 55, 0); gH.rotateZ(-Math.PI / 2);
  const mHz = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 } }, vertexShader: 'varying float v; varying vec3 n, w; void main(){ v = position.x/110.0; n = normalize(normalMatrix*normal); vec4 p = modelViewMatrix*vec4(position,1.0); w = normalize(-p.xyz); gl_Position = projectionMatrix*p; }', fragmentShader: 'varying float v; varying vec3 n, w; uniform float k; void main(){ float e = pow(abs(dot(n, w)), 1.6); gl_FragColor = vec4(vec3(1.0,.86,.58)*k*e*pow(1.0 - v, 1.8)*0.9, 1.0); }' });
  haz.add(new THREE.Mesh(gH, mHz)); const hz2 = new THREE.Mesh(gH, mHz); hz2.rotation.y = Math.PI; haz.add(hz2); haz.position.set(...F); haz.renderOrder = 9; esc.add(haz);

  // ---------- lo que se mueve ----------
  const malla = (n, mat = mL) => { const g = new THREE.Group(); for (const p in protos[n]) g.add(new THREE.Mesh(protos[n][p], mat)); movs.add(g); return g; };
  const pluma = malla('pluma'); pluma.position.set(...datos.info.grua.slice(0, 3)); const noria = malla('noria', mLD); noria.position.set(...datos.info.noria.slice(0, 3)); const globo = malla('globo', mLD); globo.position.set(129, 14, 42);
  const amarre = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(129, .6, 42), new THREE.Vector3(129, 18, 42)]), new THREE.LineBasicMaterial({ color: 0x2b2b2b })); movs.add(amarre);
  const gato = malla('gato'); gato.scale.setScalar(2.4); gato.position.set(17, 13.05, 65.8);
  const velas = [[-96, 146, 46, 20, .05, 0], [96, 206, 70, 26, -.034, 2], [-190, 40, 30, 90, .03, 4]].map(d => { const g = malla('velero_vela', mLD); g.scale.setScalar(1.55); g.userData.d = d; return g; });
  const libre = [0, 0, 0, 0, 1, 1, 1, 1, .1], cab = instanciar('cabina', Array(16).fill(libre), mI, false), gav = instanciar('gaviota', Array(movil ? 9 : 16).fill([0, 0, 0, 0, 1, 1, 1, 1, .05]), mAla, false); movs.add(...cab, ...gav);
  // coches y peatones siguen el eje de cada calle
  const ruta = pts => { const v = pts.map(p => new THREE.Vector2(p[0], p[1])), L = [0]; for (let i = 1; i < v.length; i++) L.push(L[i - 1] + v[i].distanceTo(v[i - 1])); const T = L.at(-1), cerr = v[0].distanceTo(v.at(-1)) < 1; return { T, cerr, en(s, o, out) { s = cerr ? ((s % T) + T) % T : clamp(s, 0, T); let i = 1; while (i < L.length - 1 && L[i] < s) i++; const a = v[i - 1], b = v[i], k = (s - L[i - 1]) / (L[i] - L[i - 1] || 1), dx = (b.x - a.x), dy = (b.y - a.y), d = Math.hypot(dx, dy) || 1; out.x = lerp(a.x, b.x, k) - dy / d * o; out.z = lerp(a.y, b.y, k) + dx / d * o; out.r = Math.atan2(-dy, dx); return out; } }; };
  const calles = datos.calles.map(ruta), al = (() => { let s = 5; return () => (s = (s * 16807) % 2147483647) / 2147483647; })(), COL = ['#e9eaea', '#17191d', '#8a1f24', '#c9ccd0', '#23406b', '#e0a81e', '#5c646b', '#2d6b52'];
  const nC = nivel >= 2 ? 20 : 11, coches = Array.from({ length: nC }, (_, i) => ({ c: 0, s: calles[0].T * (i + .5 * al()) / nC * (1), dir: i % 2 ? 1 : -1, v: 7.5, k: 1, x: 0, z: 0, r: 0, t: COL[i % COL.length] }));
  coches.forEach((k, i) => { k.s = calles[0].T * (Math.floor(i / 2) + .3 * al()) / (nC / 2); });
  const autos = instanciar('coche', coches.map(k => [0, 0, 0, 0, 1, 1, .5, .9, .4, k.t]), mI, false); movs.add(...autos);
  // la gente: quien pasea por el anillo, quien está de pie en las plazas y quien se sienta en bancos y terrazas
  const nP = nivel >= 2 ? 46 : nivel ? 26 : 10, nadie = () => Math.floor(al() * 12), anda = Array.from({ length: nP }, (_, i) => ({ s0: al() * calles[0].T, o: (i % 2 ? 1 : -1) * (6.9 + al() * .8), dir: al() < .5 ? 1 : -1, v: 1.1 + al() * .5, a: nadie(), x: 0, y: .15, z: 0, r: 0, s: .97 + al() * .07, clip: 'anda', fase: al() * 18, luz: [.8, .4, .85, .4] })); for (const p of anda) p.vel = p.v;
  const quieta = [...datos.inst.persona || [], ...datos.inst.persona2 || []].filter((_, i) => nivel >= 2 || i % 3 < (nivel ? 2 : 1)).map(f => ({ x0: f[0], y0: f[1], z0: f[2], x: f[0], y: f[1], z: f[2], r: f[3], s: .97 + al() * .07, a: nadie(), clip: al() < .5 ? 'quieta' : 'quieta2', fase: al() * 43, luz: f.slice(5, 9), e: {} })), ocupados = new Set();
  // quien está de pie no puede pisar un banco
  for (const p of quieta) for (const b of datos.inst.banco || []) { const dx = p.x0 - b[0], dz = p.z0 - b[2], d = Math.hypot(dx, dz); if (d < 1.5) { p.x0 = p.x = b[0] + (d > .05 ? dx / d : 1) * 1.5; p.z0 = p.z = b[2] + (d > .05 ? dz / d : 0) * 1.5; } }
  for (const p of quieta) { if (p.con) continue; let m = null, d = 3.2; for (const o of quieta) if (o !== p && !o.con) { const q = Math.hypot(o.x0 - p.x0, o.z0 - p.z0); if (q < d && q > .4) { d = q; m = o; } } if (!m) continue; p.con = m; m.con = p; p.r = Math.atan2(-(m.z0 - p.z0), m.x0 - p.x0); m.r = p.r + Math.PI; (al() < .5 ? p : m).clip = 'habla'; if (d > 1.35) { const k = (d - 1.2) / 2 / d, dx = (m.x0 - p.x0) * k, dz = (m.z0 - p.z0) * k; p.x0 += dx; p.z0 += dz; m.x0 -= dx; m.z0 -= dz; } }
  const sentada = []; for (const n of ['terraza', 'terraza2']) for (const f of datos.inst[n] || []) for (let i = 0; i < 4; i++) { if (al() > (nivel >= 2 ? .3 : .14)) continue; const a = f[3] + TAU * i / 4 + .5; sentada.push({ x: f[0] + Math.cos(a) * .86, y: f[1], z: f[2] - Math.sin(a) * .86, r: a + Math.PI, a: nadie(), clip: al() < .5 ? 'sienta' : 'mesa', fase: al() * 33, luz: [.12, .1, .6, f[8] ?? .4], sin: 1 }); }
  (datos.inst.banco || []).forEach((f, i) => { if (i % 4 !== 1) return; ocupados.add(i); const a = f[3] - Math.PI / 2, k = (al() - .5) * .8; sentada.push({ x: f[0] + Math.cos(f[3]) * k, y: f[1], z: f[2] - Math.sin(f[3]) * k, r: a, a: nadie(), clip: 'sienta', fase: al() * 33, luz: f.slice(5, 9), sin: 1 }); });
  const vecinos = [...anda, ...quieta, ...sentada];
  // la gente se aparta de lo que se le acerca
  const estorbos = [], ap = { x: 0, y: 0, z: 0, m: 0 }; let tM = 0;
  function aparta(x, z, e, dt) { let px = 0, pz = 0; for (const o of estorbos) { const dx = x - o.x, dz = z - o.z, d = Math.hypot(dx, dz) || .01, R = o.r + .75; if (d < R) { px += dx / d * (R - d); pz += dz / d * (R - d); } } const k = 1 - Math.exp(-dt * 9), ax = e.ax || 0, az = e.az || 0; e.ax = ax + (px - ax) * k; e.az = az + (pz - az) * k; ap.x = e.ax; ap.z = e.az; ap.m = Math.hypot(e.ax, e.az); ap.y = Math.min(.25, Math.hypot(px - e.ax, pz - e.az) * .3); return ap; }
  const o1 = {}, pone = (lista, i, x, y, z, r, s = 1) => { pon(x, y, z, r, s); for (const m of lista) m.setMatrixAt(i, M); }, sube = l => l.forEach(m => m.instanceMatrix.needsUpdate = true);
  // ---------- parque infantil, pelotas y fuentes ----------
  // tiñe una geometría cualquiera con el mismo código que usa el resto (uv = rugosidad y metal; color en raíz)
  const pinta = (g, c, rug = .6, met = 0) => { const n = g.attributes.position.count, k = new THREE.Color(c), C = new Float32Array(n * 3), V = new Float32Array(n * 2); for (let i = 0; i < n; i++) { C.set([Math.sqrt(k.r), Math.sqrt(k.g), Math.sqrt(k.b)], i * 3); V.set([rug, met], i * 2); } g.setAttribute('color', new THREE.BufferAttribute(C, 3)); g.setAttribute('uv', new THREE.BufferAttribute(V, 2)); return g; };
  const coloca = (n, x, y, z, m) => { const g = malla(n, m); g.position.set(x, y, z); return g; };
  const cosas = { columpios: [coloca('columpio', -19, 2.88, 32.4), coloca('columpio', -16.2, 2.88, 32.4)], balancin: coloca('balancin', -17.6, .82, 38.8), carrusel: coloca('carrusel', -10.6, .3, 38), pelotas: [coloca('pelota', -1.5, .36, 38.5), coloca('pelota', -84, .36, 78)], mandos: {} };
  cosas.ocio = t => { const m = cosas.mandos; if (!m.columpio0) cosas.columpios[0].rotation.x = Math.sin(t * 2) * .05; if (!m.columpio1) cosas.columpios[1].rotation.x = Math.sin(t * 2 + 1.3) * .09; if (!m.balancin) cosas.balancin.rotation.z = -.19; if (!m.carrusel) cosas.carrusel.rotation.y = t * .12; };
  // fuentes: F es el caudal (1 normal), A la fase de las gotas y D = altura del caño, radio del plato, altura de su borde y radio del pilón
  const chorros = [[1, .15, 24.5, 3.5, 2.1, 2.5, 4.2], [-65, .15, -14.1, 2, .95, 1.6, 1.95]].map(([x, y, z, h, r, l, R]) => {
    const u = { uT: U.uT, u_solCol: U.u_solCol, u_amb: U.u_amb, u_noche: U.u_noche, F: { value: 1 }, A: { value: 0 }, C: { value: new THREE.Vector3(x, y, z) }, D: { value: new THREE.Vector4(h, r, l, R) }, px: { value: 600 } }, luzAgua = 'uniform vec3 u_solCol, u_amb; uniform float u_noche, F; vec3 agua(){ return u_amb*1.7 + u_solCol*0.26 + vec3(0.22, 0.45, 0.62)*u_noche*(0.5 + 0.12*F); }';
    const mat = o => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: u, ...o }), pon3 = (g, n, v) => g.setAttribute(n, new THREE.Float32BufferAttribute(v, 3));
    // gotas: la mitad salen del caño y la otra mitad caen del plato
    const N = nivel >= 1 ? 700 : 320, g = new THREE.BufferGeometry(), a = [], b = []; for (let i = 0; i < N; i++) { a.push(Math.floor(al() * 24) / 24 * TAU + (al() - .5) * .2, al(), i % 2); b.push(al(), al(), al()); } pon3(g, 'position', a); pon3(g, 'azar', b);
    const p = new THREE.Points(g, mat({ vertexShader: `attribute vec3 azar; uniform float A, F, px; uniform vec3 C; uniform vec4 D; varying float o;
      void main(){ float k = position.z, a = position.x, v = 3.1*sqrt(F)*(0.88 + 0.16*azar.x), T = k < 0.5 ? v/4.6 : 0.7, t = fract(A*(k < 0.5 ? 1.0 : 1.6) + position.y)*T, r, y;
        if (k < 0.5){ r = 0.04 + (0.12 + 0.5*azar.y)*t*D.y*0.4; y = D.x + v*t - 4.9*t*t; } else { r = D.y + (0.45 + 0.14*F + 0.3*azar.x)*t; y = D.z + 0.25*sqrt(F)*t - 4.9*t*t; }
        o = (1.0 - t/T*0.45)*step(0.46, y); vec4 m = viewMatrix*vec4(C + vec3(cos(a)*r, y, sin(a)*r), 1.0); gl_Position = projectionMatrix*m; gl_PointSize = clamp(px*(0.03 + 0.05*azar.z)/-m.z, 1.0, 26.0); }`, fragmentShader: `${luzAgua} varying float o; void main(){ vec2 p = gl_PointCoord - 0.5; float d = dot(p, p); if (d > 0.25) discard; gl_FragColor = vec4(agua(), o*0.6*(1.0 - d*3.0)); }` }));
    // láminas de agua: 0 el surtidor, 1 la cortina que cae del plato y 2 las ondas del pilón
    const U_ = 48, V_ = 16, q = [], ix = []; for (let k = 0; k < 3; k++) for (let j = 0; j <= V_; j++) for (let i = 0; i <= U_; i++) { q.push(i / U_, j / V_, k); if (i < U_ && j < V_) { const n = q.length / 3 - 1, m = n + U_ + 1; ix.push(n, m, n + 1, n + 1, m, m + 1); } } const gl_ = new THREE.BufferGeometry(); pon3(gl_, 'position', q); gl_.setIndex(ix);
    const lam = new THREE.Mesh(gl_, mat({ vertexShader: `uniform float F; uniform vec3 C; uniform vec4 D; varying vec3 q;
      void main(){ q = position; float a = q.x*6.28318, r, y, v = 3.1*sqrt(F), t; if (q.z < 0.5){ t = q.y*v/4.7; r = 0.05 + 0.015*F + t*(0.1 + D.y*0.07); y = D.x - 0.1 + v*t - 4.9*t*t; } else { float T = sqrt((D.z - 0.48)/4.9), c = D.y + (0.45 + 0.14*F)*T; if (q.z < 1.5){ t = q.y*T; r = D.y + (0.45 + 0.14*F)*t; y = D.z - 4.9*t*t; } else { r = mix(c - 0.12, D.w, q.y); y = 0.49; } }
        gl_Position = projectionMatrix*viewMatrix*vec4(C + vec3(cos(a)*r, y, sin(a)*r), 1.0); }`, fragmentShader: `${luzAgua} uniform float uT; varying vec3 q; float az(vec2 p){ return fract(sin(dot(vec2(mod(p.x, 40.0), p.y), vec2(12.99, 78.23)))*43758.55); } float ru(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0 - 2.0*f); return mix(mix(az(i), az(i + vec2(1, 0)), f.x), mix(az(i + vec2(0, 1)), az(i + vec2(1, 1)), f.x), f.y); }
      void main(){ float ab = clamp((F - 1.0)/4.0, 0.0, 1.0), o; if (q.z < 0.5) o = smoothstep(0.1, 0.8, ru(vec2(q.x*20.0, q.y*6.0 - uT*4.5)))*mix(0.85, 0.15, q.y)*(0.7 + 0.3*ab); else if (q.z < 1.5) o = smoothstep(0.5 - 0.3*ab, 0.95 - 0.25*ab, ru(vec2(q.x*80.0, q.y*2.5 - uT*3.2)))*(0.5 + 0.3*ab); else { float s = q.y*mix(9.0, 7.0, ab) - uT*1.5; o = (smoothstep(0.55, 1.0, ru(vec2(q.x*40.0, s)))*0.5 + 0.35*ab*smoothstep(0.3, 0.0, q.y))*(1.0 - q.y); }
        gl_FragColor = vec4(agua(), o); }` })); lam.frustumCulled = p.frustumCulled = false; lam.renderOrder = 6; p.renderOrder = 7; movs.add(lam, p);
    const ag = new THREE.Mesh(pinta(new THREE.CircleGeometry(R + .02, 40).rotateX(-Math.PI / 2), '#2f6f7c', .04, .55), mL); ag.position.set(x, .62, z); movs.add(ag); return u; });
  function mover(t) {
    pluma.rotation.y = Math.sin(t * .045) * 1.7 - 1.2; noria.rotation.z = -t * .09; const R = datos.info.noria[3]; for (let i = 0; i < 16; i++) { const a = TAU * i / 16 - t * .09; pone(cab, i, noria.position.x + Math.cos(a) * R, noria.position.y + Math.sin(a) * R, noria.position.z, 0); } sube(cab);
    globo.position.y = 14 + Math.sin(t * .35) * 1.1 + (globo.userData.alto || 0); globo.rotation.y = t * .05; amarre.scale.y = (globo.position.y + 4) / 18;
    for (const g of velas) { const [cx, cz, rx, rz, w, f] = g.userData.d, a = t * w + f; g.position.set(cx + Math.cos(a) * rx, NIVEL + .2 + Math.sin(t * .8 + f) * .12, cz + Math.sin(a) * rz); g.rotation.set(Math.sin(t * .6 + f) * .05 + .1, -Math.atan2(Math.cos(a) * rz * w, -Math.sin(a) * rx * w), 0); }
    const dt = clamp(t - tM, 0, .1), Lr = calles[0].T; tM = t; for (const c of chorros) c.A.value += dt * 1.55 / Math.sqrt(c.F.value);
    coches.forEach((k, i) => { if (k.fuera > 0) { k.fuera -= dt; k.x = k.z = 999; pone(autos, i, 0, -60, 0, 0, .001); if (k.fuera <= 0) { const c = estorbos[0]; let m = -1, s0 = 0; for (let q = 0; q < 24; q++) { const s = Lr * q / 24; calles[0].en(s, 0, o1); let d = c ? Math.hypot(o1.x - c.x, o1.z - c.z) : 99; for (const o of coches) if (o !== k) d = Math.min(d, Math.hypot(o1.x - o.x, o1.z - o.z) * 2); if (d > m) { m = d; s0 = s; } } k.s = s0; k.k = 0; } return; } // frenan si tienen delante a otro coche o a quien pasea
      let q = 1, la = 2.45; k.o ??= la; const fx = Math.cos(k.r), fz = -Math.sin(k.r); for (const o of estorbos) { const dx = o.x - k.x, dz = o.z - k.z, a = dx * fx + dz * fz; if (o.fijo && a > -6 && a < 16) { const p = k.o - (dx * fz - dz * fx), h = o.a === undefined ? 2.1 : 1.05 + .92 * Math.abs(Math.cos(o.a - k.r)) + 2.15 * Math.abs(Math.sin(o.a - k.r)); if (Math.abs(p - 2.45) < h) la = p > 2.1 ? p - h : p + h; } if (a > -1 && a < 11 && Math.abs(dx * fz - dz * fx) < 1.3 + o.r) q = Math.min(q, clamp((a - 4 - o.r) / 5, 0, 1)); }
      for (const c of coches) if (c !== k && c.dir === k.dir) { const a = (((c.s - k.s) * k.dir) % Lr + Lr) % Lr; if (a < 11) q = Math.min(q, clamp((a - 6) / 4, 0, 1)); }
      k.k += clamp(q - k.k, -dt * 3.5, dt * .8); k.s += k.dir * k.v * k.k * dt; k.o += clamp(la - k.o, -dt * 2, dt * 2) * Math.max(.3, k.k); calles[0].en(k.s, k.o * k.dir, o1); k.x = o1.x; k.z = o1.z; k.r = o1.r + (k.dir > 0 ? 0 : Math.PI); pone(autos, i, k.x, 0, k.z, k.r); }); sube(autos);
    for (const k of anda) { calles[0].en(k.s0 + k.dir * k.v * t, k.o, o1); const a = aparta(o1.x, o1.z, k, dt); k.x = o1.x + a.x; k.y = .15; k.z = o1.z + a.z; k.r = o1.r + (k.dir > 0 ? 0 : Math.PI); }
    for (const k of quieta) { const a = aparta(k.x0, k.z0, k.e, dt); k.x = k.x0 + a.x; k.z = k.z0 + a.z; }
    cosas.ocio?.(t);
    const nG = gav[0].count; for (let i = 0; i < nG; i++) { const f = i * 1.9, w = .11 + (i % 4) * .012, a = t * w + f, R2 = 34 + (i % 5) * 13; pone(gav, i, -12 + Math.cos(a) * R2 * 1.5, 17 + (i % 6) * 4 + Math.sin(t * .4 + f) * 2.5, 112 + Math.sin(a) * R2 * .7, Math.PI / 2 - a + (Math.PI) * 0 + Math.PI, 1.1); } sube(gav);
    haz.rotation.y = t * .55;
  }

  // ---------- reflejo plano del agua ----------
  let rtR = null; const camR = new THREE.PerspectiveCamera(), plano = new THREE.Plane(), v4 = new THREE.Vector4(), q4 = new THREE.Vector4(), miraR = new THREE.Vector3(), dirR = new THREE.Vector3();
  function reflejo() {
    if (!rtR || cam.position.y < NIVEL + .5) { U.uHayReflejo.value = 0; return; }
    cam.getWorldDirection(dirR); camR.position.set(cam.position.x, 2 * NIVEL - cam.position.y, cam.position.z); miraR.set(dirR.x, -dirR.y, dirR.z).add(camR.position); camR.up.set(0, -1, 0).applyQuaternion(cam.quaternion); camR.up.set(0, 1, 0).applyQuaternion(cam.quaternion); camR.up.y *= -1; camR.up.negate(); camR.lookAt(miraR); camR.near = cam.near; camR.far = 900; camR.projectionMatrix.copy(cam.projectionMatrix); camR.projectionMatrix.elements[9] *= -1; camR.updateMatrixWorld(); // en el espejo la vertical va al revés, también el encuadre
    U.uReflejoM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(camR.projectionMatrix).multiply(camR.matrixWorldInverse.copy(camR.matrixWorld).invert());
    plano.set(UP, -NIVEL - .05).applyMatrix4(camR.matrixWorldInverse); v4.set(plano.normal.x, plano.normal.y, plano.normal.z, plano.constant); const m = camR.projectionMatrix, e = m.elements; q4.set((Math.sign(v4.x) + e[8]) / e[0], (Math.sign(v4.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); v4.multiplyScalar(2 / v4.dot(q4)); e[2] = v4.x; e[6] = v4.y; e[10] = v4.z + 1; e[14] = v4.w; camR.projectionMatrixInverse.copy(m).invert();
    agua.visible = cielo.visible = false; const vis = [pF, haz, marcas].map(o => { const v = o.visible; if (o !== pF) o.visible = false; return v; }); ren.setRenderTarget(rtR); ren.setClearColor(0, 0); ren.clear(); ren.render(esc, camR); [pF, haz, marcas].forEach((o, i) => o.visible = vis[i]); agua.visible = cielo.visible = true; U.uReflejo.value = rtR.texture; U.uHayReflejo.value = 1;
  }
  const marcas = new THREE.Group(); esc.add(marcas); let sala = null;

  // ---------- mapa de entorno: la propia ciudad y su cielo, para que se reflejen en los cristales ----------
  const pm = new THREE.PMREMGenerator(ren); let env = null;
  const capCubo = new THREE.WebGLCubeRenderTarget(nivel >= 2 ? 512 : 256, { type: THREE.HalfFloatType, generateMipmaps: false }), camCubo = new THREE.CubeCamera(1, 2000, capCubo); camCubo.position.set(20, 21, 6);
  let envPend = false; function entorno() { if (sala) { envPend = true; return; } const v = [movs.visible, marcas.visible, haz.visible]; movs.visible = marcas.visible = haz.visible = false; const h = U.uHayReflejo.value; U.uHayReflejo.value = 0; esc.environment = env?.texture || null; camCubo.update(ren, esc); const n = pm.fromCubemap(capCubo.texture); env?.dispose(); env = n; esc.environment = n.texture; [movs.visible, marcas.visible, haz.visible] = v; U.uHayReflejo.value = h; }

  // ---------- postproceso: desenfoque de maqueta, brillo y revelado ----------
  const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); const cam2 = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), VS = 'varying vec2 u; void main(){ u = position.xy*0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }', escP = new THREE.Scene(), mt = new THREE.Mesh(tri, null); mt.frustumCulled = false; escP.add(mt);
  const sh = (f, un) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 u; uniform sampler2D a, b, c, d; uniform vec2 px;' + f, uniforms: Object.assign({ a: { value: null }, b: { value: null }, c: { value: null }, d: { value: null }, px: { value: new THREE.Vector2() } }, un), depthTest: false, depthWrite: false, toneMapped: false });
  const mBaja = sh('void main(){ vec3 s = vec3(0.0); s += texture2D(a, u + px*vec2(-1.0,-1.0)).rgb; s += texture2D(a, u + px*vec2(1.0,-1.0)).rgb; s += texture2D(a, u + px*vec2(-1.0,1.0)).rgb; s += texture2D(a, u + px*vec2(1.0,1.0)).rgb; s = min(s*0.25, vec3(24.0)); gl_FragColor = vec4(s.r >= 0.0 && s.g >= 0.0 && s.b >= 0.0 ? s : vec3(0.0), 1.0); }'), mSube = sh('uniform float r; void main(){ vec3 s = texture2D(a, u).rgb*4.0; for (int i = 0; i < 4; i++){ float t = float(i)*1.5708; vec2 e = vec2(cos(t), sin(t)); s += texture2D(a, u + px*e*r).rgb*2.0; s += texture2D(a, u + px*vec2(cos(t + .785), sin(t + .785))*1.414*r).rgb; } gl_FragColor = vec4(s/16.0 + texture2D(b, u).rgb, 1.0); }', { r: { value: 1.2 } });
  const mDof = sh(/* glsl */`uniform float n, f, foco, fza; uniform float asp; float z(vec2 p){ float d = texture2D(b, p).r; return n*f/(f - d*(f - n)); } float coc(float d){ return clamp(abs(1.0/foco - 1.0/max(d, 1.0))*fza, 0.0, 1.0); }
    void main(){ float d0 = z(u), c0 = coc(d0); vec3 s = texture2D(a, u).rgb; float w = 1.0; for (int i = 0; i < 28; i++){ float k = float(i) + 0.5, r = sqrt(k/28.0), t = k*2.39996; vec2 q = u + vec2(cos(t)/asp, sin(t))*r*0.0105; float d = z(q), c = coc(d); if (d > d0) c = min(c, c0*1.6 + 0.02); float m = smoothstep(r - 0.12, r + 0.12, c); s += texture2D(a, q).rgb*m; w += m; } gl_FragColor = vec4(s/w, c0); }`, { n: { value: 1 }, f: { value: 1 }, foco: { value: 100 }, fza: { value: 0 }, asp: { value: 1 } });
  const mFin = sh(/* glsl */`uniform float br, dofOn, gr, vi, uT, fundido; void main(){ vec3 col = texture2D(a, u).rgb; if (dofOn > 0.5){ vec4 q = texture2D(c, u); col = mix(col, q.rgb, smoothstep(0.02, 0.22, q.a)); } col += texture2D(b, u).rgb*br; vec2 e = u - 0.5; col *= 1.0 - vi*dot(e, e)*1.1; gl_FragColor = vec4(col, 1.0);
    #include <tonemapping_fragment>
    vec3 k = gl_FragColor.rgb; float l = dot(k, vec3(0.2126, 0.7152, 0.0722)); k = mix(vec3(l), k, 1.34); vec3 g2 = pow(max(k, 0.0), vec3(0.4545)); g2 = mix(g2, g2*g2*(3.0 - 2.0*g2), 0.62); k = pow(g2, vec3(2.2)); k *= fundido; gl_FragColor.rgb = clamp(k, 0.0, 1.0);
    #include <colorspace_fragment>
    float g = fract(sin(dot(gl_FragCoord.xy + fract(uT)*61.0, vec2(12.9898, 78.233)))*43758.5453) - 0.5; gl_FragColor.rgb += g*gr; }`, { br: { value: .1 }, dofOn: { value: 0 }, gr: { value: .012 }, vi: { value: .55 }, uT: U.uT, fundido: { value: 1 } }); mFin.toneMapped = true;
  let rt = null, rD = null, cad = [], sub = [], W = 0, H = 0, dpr = 1, foco = 160, fzaDof = 14;
  const HF = { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter };
  function tamano() {
    W = lienzo.clientWidth || innerWidth; H = lienzo.clientHeight || innerHeight; dpr = opc.dpr || Math.min(devicePixelRatio || 1, [.8, 1.35, 1.75][nivel]) * escalaDin; ren.setPixelRatio(dpr); ren.setSize(W, H, false); for (const c of chorros) c.px.value = H * dpr * 1.1; cam.aspect = W / H; const w = Math.round(W * dpr), h = Math.round(H * dpr); [rt, rD, rtR, ...cad, ...sub].forEach(r => r?.dispose()); cad = []; sub = [];
    rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: nivel ? 4 : 0, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) }); if (nivel >= 2) { rD = new THREE.WebGLRenderTarget(w >> 1, h >> 1, HF); rtR = new THREE.WebGLRenderTarget(w >> 1, h >> 1, { type: THREE.HalfFloatType, samples: 0 }); } else rD = rtR = null;
    let a = w >> 1, b = h >> 1; for (let i = 0; i < 5; i++) { cad.push(new THREE.WebGLRenderTarget(Math.max(2, a), Math.max(2, b), HF)); if (i < 4) sub.push(new THREE.WebGLRenderTarget(Math.max(2, a), Math.max(2, b), HF)); a >>= 1; b >>= 1; }
    desplaza(); 
  }
  const pasa = (m, dst) => { mt.material = m; ren.setRenderTarget(dst); ren.render(escP, cam2); };
  function dibuja() {
    ren.info.reset(); ren.setClearColor(0, 1); ren.toneMappingExposure = U.u_exp.value; if (rtR && !sala) reflejo(); else U.uHayReflejo.value = 0; ren.setRenderTarget(rt); ren.setClearColor(0, 1); ren.clear(); ren.render(esc, cam);
    let s = rt; for (const c of cad) { mBaja.uniforms.a.value = s.texture; mBaja.uniforms.px.value.set(.5 / s.width * 1.2, .5 / s.height * 1.2); pasa(mBaja, c); s = c; }
    let up = cad.at(-1); for (let i = sub.length - 1; i >= 0; i--) { mSube.uniforms.a.value = up.texture; mSube.uniforms.b.value = cad[i].texture; mSube.uniforms.px.value.set(1 / up.width, 1 / up.height); pasa(mSube, sub[i]); up = sub[i]; }
    const d = rD && fzaDof > .1; if (d) { const x = mDof.uniforms; x.a.value = cad[0].texture; x.b.value = rt.depthTexture; x.n.value = cam.near; x.f.value = cam.far; x.foco.value = foco; x.fza.value = fzaDof; x.asp.value = W / H; pasa(mDof, rD); }
    const x = mFin.uniforms; x.a.value = rt.texture; x.b.value = sub[0].texture; x.c.value = d ? rD.texture : null; x.dofOn.value = d ? 1 : 0; x.br.value = U.u_bloom.value * .2; x.gr.value = opc.sinGrano ? 0 : .014; pasa(mFin, null);
  }

  // ---------- cámara guiada ----------
  const pos = new THREE.Vector3(), mira = new THREE.Vector3(), tp = new THREE.Vector3(), tt = new THREE.Vector3(); let campo = 34, tf = 34, dx = 0, dy = 0, tdx = 0, tdy = 0, rx = 0, ry = 0, ultimo = null, ctrl = null;
  const alto = () => W / H < .8; const vista = n => { const v = VISTAS[n]; return alto() ? { p: v.mp, t: v.mt, f: v.mf } : v; };
  function guia(a, b, k, d) { // entre dos encuadres, elevando el arco para no atravesar edificios
    const A = vista(a), B = vista(b), s = suave(clamp(k, 0, 1)), L = Math.hypot(A.p[0] - B.p[0], A.p[2] - B.p[2]); tp.set(lerp(A.p[0], B.p[0], s), lerp(A.p[1], B.p[1], s) + Math.sin(Math.PI * s) * Math.min(46, L * .32), lerp(A.p[2], B.p[2], s)); tt.set(lerp(A.t[0], B.t[0], s), lerp(A.t[1], B.t[1], s), lerp(A.t[2], B.t[2], s)); tf = lerp(A.f, B.f, s); if (d) { tdx = d[0]; tdy = d[1]; }
  }
  function desplaza() { if (Math.abs(dx) > .001 || Math.abs(dy) > .001) cam.setViewOffset(W, H, -dx * W, -dy * H, W, H); else cam.clearViewOffset(); cam.updateProjectionMatrix(); }
  function salta() { pos.copy(tp); mira.copy(tt); campo = tf; dx = tdx; dy = tdy; }
  if (!movil && !reducido) addEventListener('pointermove', e => { rx = e.clientX / innerWidth - .5; ry = e.clientY / innerHeight - .5; }, { passive: true });
  let prx = 0, pry = 0, lento = 0; const lat = new THREE.Vector3();
  function camara(dt, t) {
    lento = Math.max(0, lento - dt * .28); const k = 1 - Math.exp(-dt * (reducido ? 40 : lerp(3.1, .9, lento))); pos.lerp(tp, k); mira.lerp(tt, k); campo = lerp(campo, tf, k); dx = lerp(dx, tdx, k); dy = lerp(dy, tdy, k); prx = lerp(prx, rx, k * .7); pry = lerp(pry, ry, k * .7);
    cam.position.copy(pos); if (!reducido) { const D = pos.distanceTo(mira); lat.subVectors(mira, pos).cross(UP).normalize(); cam.position.addScaledVector(lat, prx * D * .07 + Math.sin(t * .13) * D * .012); cam.position.y += -pry * D * .035 + Math.sin(t * .17) * D * .006; }
    cam.lookAt(mira); cam.fov = campo; foco = pos.distanceTo(mira); fzaDof = lerp(fzaDof, 26, .05); desplaza();
  }

  // ---------- hora ----------
  let camb = null, pedida = 0;
  async function ponHora(h, ya) { const n = ++pedida; if (h === hora && !camb) return; let l; try { l = await cargaLuz(h); } catch { return; } if (n !== pedida) return; if (camb) { luces.suelo.a.value = luces.suelo.b.value; luces.edif.a.value = luces.edif.b.value; hora = camb.a; } camb = { de: hora, a: h, k: 0 }; luces.suelo.b.value = l[0]; luces.edif.b.value = l[1]; if (ya || reducido) camb.k = 1; objetivo = h; }
  let objetivo = hora, envT = 0;
  function avanzaHora(dt) { if (!camb) return; camb.k = Math.min(1, camb.k + dt / 2.4); mezclarHoras(camb.de, camb.a, suave(camb.k)); envT -= dt; if (envT <= 0 && nivel) { envT = .3; entorno(); } if (camb.k >= 1) { luces.suelo.a.value = luces.suelo.b.value; luces.edif.a.value = luces.edif.b.value; hora = camb.a; mezclarHoras(hora, hora, 0); camb = null; entorno(); } }

  // ---------- dentro de un edificio: se esconde la ciudad y manda la luz de la sala ----------
  let miraFuera = null, tV = 0, horaV = '', expC = 1; const deFuera = [fijo, movs, agua, cielo, marcas];
  const mezclaAhora = () => camb ? mezclarHoras(camb.de, camb.a, suave(camb.k)) : mezclarHoras(hora, hora, 0);
  function ve(ciudad) { for (const o of deFuera) o.visible = ciudad; for (const x of [pF, haz]) x.visible = ciudad && U.u_noche.value > .3; if (sala) sala.g.visible = !ciudad; actores.visible = !ciudad || !sala; if (w.gente) w.gente.grupo.visible = !ciudad || !sala; }
  function fotoCiudad(c, rt) { const e = esc.environment; ve(true); if (env) esc.environment = env.texture; U.uHayReflejo.value = 0; c.updateMatrixWorld(); const mm = ren.getRenderTarget(); ren.setRenderTarget(rt); ren.setClearColor(0, 1); ren.clear(); ren.render(esc, c); ren.setRenderTarget(mm); ve(false); esc.environment = e; }
  function interior(dt) { tV -= dt; if ((camb && tV <= 0) || horaV !== hora) { mezclaAhora(); expC = U.u_exp.value; miraFuera?.(); horaV = hora; tV = .35; } mezclarHoras('sala', 'sala', 0); U.u_exp.value *= sala.expo; }
  function dentro(s, fuera) { if (sala) sala.g.visible = false; sala = s; miraFuera = fuera; if (!s) { mezclaAhora(); ve(true); esc.environment = env?.texture || null; if (w.gente) w.gente.lista = vecinos; if (envPend) { envPend = false; entorno(); } pide(); return; }
    horaV = ''; ve(false); interior(1); if (w.gente) w.gente.lista = s.gente; if (!s.env) { const v = actores.visible, q = w.gente?.grupo.visible; actores.visible = false; if (w.gente) w.gente.grupo.visible = false; esc.environment = null; camCubo.position.set(0, 1.9, 0); camCubo.near = .2; camCubo.update(ren, esc); s.env = pm.fromCubemap(capCubo.texture); camCubo.position.set(20, 21, 6); actores.visible = v; if (w.gente) w.gente.grupo.visible = q; } esc.environment = s.env.texture; pide(); }

  // ---------- bucle con calidad adaptable ----------
  let escalaDin = 1, t = 0, ant = 0, vivo = false, pausa = false, pend = false, cuenta = 0, acum = 0, tPant = 0, sinCiudad = false; const cbs = [];
  function cuadro(ahora) {
    if (!vivo) return; requestAnimationFrame(cuadro); const real = (ahora - ant) / 1000; ant = ahora; if (document.hidden) return; const dt = Math.max(0, Math.min(real, .05)); if (porSoftware && !opc.forzar && !pend) { return; } pend = false;
    if (!pausa) { t += dt; } avance1(dt); 
    if (real < .5) { cuenta++; acum += real; if (cuenta >= 45) { const m = acum / cuenta; cuenta = acum = 0; if (m > .031 && !opc.fijo) { if (escalaDin > .62) { escalaDin *= .84; tamano(); } else if (nivel === 2) { nivel = 1; escalaDin = .9; tamano(); } } } }
  }
  function avance1(dt) {
    U.uT.value = t; if (!pausa && !sala) mover(t); tPant -= dt; if (tPant <= 0 && !pausa && !sala) { tPant = .13; pintaTTD(t); const k = Math.floor(t / 7) % 2; if (k !== ptA) { ptA = k; pintaArena(k); } } avanzaHora(dt); if (sala) interior(dt);
    const n = U.u_noche.value; mF.color.setRGB(3.2 * n, 1.9 * n, .85 * n); pF.visible = n > .05 && !sala; mHz.uniforms.k.value = Math.max(0, n - .35) * 1.5; haz.visible = n > .36 && !sala; if (ctrl) { const r = ctrl(dt, t, cam); foco = r?.foco ?? foco; fzaDof = r?.dof ?? 8; dx = lerp(dx, r?.dx ?? 0, .07); dy = lerp(dy, r?.dy ?? 0, .07); desplaza(); } else camara(dt, t); for (const f of cbs) f(dt, t); w.gente?.pinta(cam); dibuja();
  }
  ren.compile(esc, cam); tamano(); guia('inicio', 'inicio', 0); salta(); mover(0); entorno(); 
  addEventListener('resize', () => { if (lienzo.clientWidth !== W || Math.abs(lienzo.clientHeight - H) > 90 || !movil) { tamano(); pide(); } }); const pide = () => { pend = true; };
  const altImg = await new Promise(r => { const i = new Image(); i.onload = () => { const c = lz(i.width, i.height), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0); const d = g.getImageData(0, 0, i.width, i.height).data, a = new Uint8Array(i.width * i.height); for (let k = 0; k < a.length; k++) a[k] = d[k * 4]; r({ w: i.width, h: i.height, a }); }; i.onerror = () => r(null); i.src = RAIZ + 'alturas.png'; });
  const altura = (x, z) => { if (!altImg) return 0; const i = Math.floor(x + 190), j = Math.floor(z + 150); return i < 0 || j < 0 || i >= altImg.w || j >= altImg.h ? NIVEL : altImg.a[j * altImg.w + i] / 2.5 - 3; };
  await Promise.all(Object.values(cache).map(x => x.image ? 0 : new Promise(r => { const k = setInterval(() => { if (x.image) { clearInterval(k); r(); } }, 30); setTimeout(() => { clearInterval(k); r(); }, 6000); }))); entorno(); avance(1);

  const w = {
    esc, cam, ren, movs, actores, tex, tl, dentro, fotoCiudad, get expCiudad() { return expC; }, flota, cambiaAuto(i, c) { coches[i].t = c; col.set(c); for (const m of autos) { m.geometry.attributes.aTinte.setXYZ(i, col.r, col.g, col.b); m.geometry.attributes.aTinte.needsUpdate = true; } }, ocupados, vecinos, gente: null, conGente: null, marcas, protos, mL, mLD, sitio, pinta, malla, instanciar, datos, altura, gato, globo, noria, cosas, chorros, estorbos, coches, farolas, velas, RAIZ, mueve: mover, movil, reducido, porSoftware, U, halo, pantalla: { lz },
    get hora() { return objetivo; }, get nivel() { return nivel; }, get t() { return t; }, set t(v) { t = v; }, ponHora, precarga: () => ['dia', 'atardecer', 'noche'].forEach(h => cargaLuz(h).catch(() => {})),
    guia(a, b, k, d) { guia(a, b, k, d); pide(); }, salta() { salta(); pide(); }, entra() { pos.add(new THREE.Vector3(26, 30, 74)); lento = 1; pide(); }, control(f) { ctrl = f; if (!f) { pos.copy(cam.position); mira.copy(cam.position).add(cam.getWorldDirection(new THREE.Vector3()).multiplyScalar(60)); campo = cam.fov; } pide(); },
    alCuadro: f => cbs.push(f), arranca() { if (!vivo) { vivo = true; ant = performance.now(); requestAnimationFrame(cuadro); pend = true; } }, para() { vivo = false; }, set pausa(v) { pausa = v; }, get pausa() { return pausa; }, pide,
    foto(tt_ = 3, h) { if (h && h !== hora) { } t = tt_; avance1(.016); if (!ctrl) { for (let i = 0; i < 60; i++) camara(.1, t); dibuja(); } }, proyecta(p, o) { o.set(p[0], p[1], p[2]).project(cam); return o; }, info: () => ({ nivel, dpr, gpu, tris: ren.info.render.triangles, llamadas: ren.info.render.calls }), THREE,
  };
  w.conGente = creaGente(w, tex).then(g => { g.lista = vecinos; w.gente = g; pide(); return g; }); w.conGente.catch(() => {});
  return w;
}
export { HORAS, NIVEL };
