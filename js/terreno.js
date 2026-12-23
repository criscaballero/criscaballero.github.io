// Por dónde se puede ir: altura del suelo, obstáculos, calzada, sombra y rutas a pie o en coche.
const W = 760, H = 680, E = .5, X0 = -190, Z0 = -150, clamp = (x, a, b) => Math.min(b, Math.max(a, x));

export async function creaTerreno(raiz) {
  const im = new Image(); im.src = raiz + 'paso.png'; await im.decode();
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0); const D = g.getImageData(0, 0, W, H).data, N = W * H, alt = new Float32Array(N), pas = new Uint8Array(N), luz = new Uint8Array(N);
  for (let i = 0; i < N; i++) { alt[i] = D[i * 4] / 10 - 4; pas[i] = D[i * 4 + 1]; luz[i] = D[i * 4 + 2]; }
  const ix = (x, z) => { const i = Math.floor((x - X0) / E), j = Math.floor((z - Z0) / E); return i < 0 || j < 0 || i >= W || j >= H ? -1 : j * W + i; };
  const bloq = (x, z) => { const k = ix(x, z); return k < 0 || pas[k] > 127; }, macizo = (x, z) => { const k = ix(x, z); return k >= 0 && (pas[k] & 32) > 0; }, calzada = (x, z) => { const k = ix(x, z); return k >= 0 && (pas[k] & 64) > 0; };
  // altura con interpolación, sin mezclar con lo que está mucho más alto o más bajo (bordes, obstáculos)
  function suelo(x, z) { const k0 = ix(x, z); if (k0 < 0) return -4; const h0 = alt[k0], u = (x - X0) / E - .5, v = (z - Z0) / E - .5, i = clamp(Math.floor(u), 0, W - 2), j = clamp(Math.floor(v), 0, H - 2), a = u - i, b = v - j; let s = 0, p = 0; for (const [di, dj, w] of [[0, 0, (1 - a) * (1 - b)], [1, 0, a * (1 - b)], [0, 1, (1 - a) * b], [1, 1, a * b]]) { const h = alt[(j + dj) * W + i + di]; if (Math.abs(h - h0) < .5) { s += h * w; p += w; } } return p > 1e-4 ? s / p : h0; }
  function choca(x, z, r) { if (bloq(x, z)) return true; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; if (bloq(x + Math.cos(a) * r, z + Math.sin(a) * r)) return true; } return false; }
  const sol = (x, z) => { const k = ix(x, z), b = k < 0 ? 255 : pas[k] > 127 ? 119 : luz[k]; return [(b >> 4) / 15, (b & 15) / 15]; };
  // punto libre más cercano, buscando en espiral
  function cerca(x, z, r = .4, prueba) { for (let d = 0; d < 60; d += .5) for (let i = 0, n = Math.max(1, Math.ceil(d * 6)); i < n; i++) { const a = i / n * Math.PI * 2, X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d; if (!choca(X, Z, r) && (!prueba || prueba(X, Z))) return [X, Z]; } return [x, z]; }

  // ---------- rutas: A* sobre una rejilla de 1 m ----------
  const w = W / 2, h = H / 2, n = w * h, base = { pie: new Float32Array(n), coche: new Float32Array(n) };
  { const lib = new Uint8Array(n); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { let b = 0, r = 0; for (const [a, c] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const p = pas[(j * 2 + c) * W + i * 2 + a]; if (p > 127) b++; if (p & 64) r++; } lib[j * w + i] = b ? 0 : r > 1 ? 2 : 1; }
    for (let j = 2; j < h - 2; j++) for (let i = 2; i < w - 2; i++) { const k = j * w + i, L = lib[k]; if (!L) continue; let v1 = 0, v2 = 0; for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) if (!lib[k + y * w + x]) { if (Math.abs(x) < 2 && Math.abs(y) < 2) v1++; v2++; } base.pie[k] = (L === 2 ? 1.7 : 1) + (v1 ? 2.2 : 0); base.coche[k] = v1 ? 0 : (L === 2 ? 1 : 9) + (v2 ? 6 : 0); } }
  // por la derecha: cuánta calzada queda a cada lado de cada celda (este, oeste, sur, norte)
  const lado = [new Uint8Array(n), new Uint8Array(n), new Uint8Array(n), new Uint8Array(n)], via = k => base.coche[k] > 0 && base.coche[k] < 9; [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(([a, b], q) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const k = j * w + i; if (!via(k)) continue; let s = 0; while (s < 16) { const I = i + a * (s + 1), J = j + b * (s + 1); if (I < 0 || J < 0 || I >= w || J >= h || !via(J * w + I)) break; s++; } lado[q][k] = s; } });
  const contra = (k, dx, dy) => { let p = 0; if (dx) { const r = lado[dx > 0 ? 2 : 3][k], l = lado[dx > 0 ? 3 : 2][k]; if (r + l < 13 && r > l) p += Math.abs(dx) * 3; } if (dy) { const r = lado[dy > 0 ? 1 : 0][k], l = lado[dy > 0 ? 0 : 1][k]; if (r + l < 13 && r > l) p += Math.abs(dy) * 3; } return p; };
  function ruta(ax, az, bx, bz, modo = 'pie') {
    const auto = modo === 'coche';
    const C = base[modo], cel = (x, z) => { let i = clamp(Math.floor(x - X0), 2, w - 3), j = clamp(Math.floor(z - Z0), 2, h - 3); if (C[j * w + i]) return j * w + i; for (let d = 1; d < 40; d++) for (let y = -d; y <= d; y++) for (let q = -d; q <= d; q++) if (Math.max(Math.abs(y), Math.abs(q)) === d) { const I = i + q, J = j + y; if (I > 1 && J > 1 && I < w - 2 && J < h - 2 && C[J * w + I]) return J * w + I; } return -1; };
    const A = cel(ax, az), B = cel(bx, bz); if (A < 0 || B < 0) return null; const gs = new Float32Array(n).fill(1e9), de = new Int32Array(n).fill(-1), M = [], bi = B % w, bj = (B / w) | 0, eu = k => { const x = Math.abs(k % w - bi), y = Math.abs(((k / w) | 0) - bj); return Math.max(x, y) + .414 * Math.min(x, y); };
    const mete = (k, f) => { M.push([f, k]); let i = M.length - 1; while (i) { const p = (i - 1) >> 1; if (M[p][0] <= M[i][0]) break; [M[p], M[i]] = [M[i], M[p]]; i = p; } }, saca = () => { const t = M[0], u = M.pop(); if (M.length) { M[0] = u; let i = 0; for (;;) { let m = i; const l = i * 2 + 1; if (l < M.length && M[l][0] < M[m][0]) m = l; if (l + 1 < M.length && M[l + 1][0] < M[m][0]) m = l + 1; if (m === i) break; [M[m], M[i]] = [M[i], M[m]]; i = m; } } return t; };
    gs[A] = 0; mete(A, eu(A)); while (M.length) { const [f, k] = saca(); if (k === B) break; if (f > gs[k] + eu(k) + 1e-3) continue; for (let d = 0; d < 8; d++) { const dx = [1, -1, 0, 0, 1, 1, -1, -1][d], dy = [0, 0, 1, -1, 1, -1, 1, -1][d], q = k + dy * w + dx; if (!C[q] || (d > 3 && (!C[k + dx] || !C[k + dy * w]))) continue; const g2 = gs[k] + (d > 3 ? 1.414 : 1) * ((C[k] + C[q]) / 2 + (auto ? contra(q, dx, dy) / (d > 3 ? 2 : 1) : 0)); if (g2 < gs[q] - 1e-4) { gs[q] = g2; de[q] = k; mete(q, g2 + eu(q)); } } }
    if (de[B] < 0 && A !== B) return null; const P = []; for (let k = B; k >= 0; k = de[k]) { P.push([k % w + .5 + X0, ((k / w) | 0) + .5 + Z0]); if (k === A) break; } P.reverse();
    // se quitan los puntos que sobran mientras la línea recta siga siendo igual de buena
    const S = [P[0]]; let i = 0; while (i < P.length - 1) { let j = Math.min(P.length - 1, i + 60); for (; j > i + 1; j--) { const [x, z] = P[i], dx = P[j][0] - x, dz = P[j][1] - z, L = Math.hypot(dx, dz); let ok = true, m = 0; for (let s = 1; s < L && ok; s++) { const k = Math.floor(z + dz * s / L - Z0) * w + Math.floor(x + dx * s / L - X0); if (!C[k] || (auto && contra(k, dx / L, dz / L) > .9)) ok = false; m = Math.max(m, C[k]); } if (ok) { let mm = 0; for (let q = i; q <= j; q++) mm = Math.max(mm, C[Math.floor(P[q][1] - Z0) * w + Math.floor(P[q][0] - X0)]); if (m <= mm + .01) break; } } S.push(P[j]); i = j; } return S;
  }
  // coches aparcados: la ruta en coche los esquiva
  function evita(L) { for (const o of L) for (let y = -4; y <= 4; y++) for (let x = -4; x <= 4; x++) { const X = o.x + x, Z = o.z + y, c = Math.cos(o.r), s = Math.sin(o.r), a = Math.abs(x * c - y * s), b = Math.abs(x * s + y * c), k = Math.floor(Z - Z0) * w + Math.floor(X - X0); if (base.coche[k] && a < 4 && b < 2.9) base.coche[k] = a < 3.2 && b < 1.9 ? 0 : base.coche[k] + 5; } }
  return { evita, suelo, bloq, macizo, calzada, choca, sol, cerca, ruta, W, H, E, X0, Z0, pas, alt };
}
