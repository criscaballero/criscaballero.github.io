import { $, $$, t, lang, lee, guarda, el, quieto } from './comun.js';

const raiz = document.documentElement, param = new URLSearchParams(location.search);
let mundo = null, cargando = null, vuelo = null, marcas = [];

// ---------- idioma: se cambia el contenido sin recargar ----------
const ruta = l => l === 'en' ? '/en/' : '/';
let tocado = false;
// lo escrito se devuelve a su sitio; las demos crean sus campos más tarde, así que lo que no lo tenga aún espera
const escrito = new Map();
function repon() { for (const e of $$('main input:not([type=hidden]), main textarea')) { const n = e.name || e.id; if (escrito.has(n)) { e.value = escrito.get(n); escrito.delete(n); e.dispatchEvent(new Event('input')); } } }
async function idioma(l, recuerda = true) {
  if (recuerda) guarda('cq_lang', l);
  if (l === lang()) return;
  try {
    const r = await fetch(ruta(l)); if (!r.ok) throw 0; const d = new DOMParser().parseFromString(await r.text(), 'text/html');
    $$('main input:not([type=hidden]), main textarea').forEach(e => { const n = e.name || e.id; if (n && e.value) escrito.set(n, e.value); }); const y = scrollY, abiertos = $$('main details').map(x => x.open);
    raiz.lang = l; document.title = d.title; $('meta[name=description]').content = $('meta[name=description]', d).content; $('link[rel=canonical]').href = $('link[rel=canonical]', d).getAttribute('href');
    for (const s of ['main', '.barra', '.pie', '.saltar']) $(s).replaceWith(document.adoptNode($(s, d)));
    history.replaceState(history.state, '', ruta(l) + location.hash); prepara();
    repon(); $$('main details').forEach((x, i) => x.open = abiertos[i]);
    if (location.hash && !tocado) alHash(); else scrollTo({ top: y, behavior: 'instant' });
  } catch { location.href = ruta(l) + location.hash; }
}

// ---------- hora de la ciudad ----------
function hora(h) { raiz.dataset.hora = h; try { sessionStorage.setItem('cc_hora', h); } catch { /* nada */ } $$('.horas button').forEach(b => b.setAttribute('aria-pressed', b.dataset.h === h)); mundo?.ponHora(h); foto(); }
// sin 3D, cada parada enseña su fotografía
let vistaFoto = 'inicio'; const sin3d = () => raiz.classList.contains('sin3d');
let turno = 0; async function foto(v = vistaFoto) {
  vistaFoto = v; if (!sin3d()) return; const n = ++turno, u = `/assets/fotos/${v}-${raiz.dataset.hora}${innerWidth < innerHeight ? '-m' : ''}.webp`, vieja = $$('.cartel').at(-1); if (vieja.dataset.u === u) return;
  const i = new Image(); i.src = u; try { await i.decode(); } catch { return; } if (n !== turno) return; const c = el('div', { class: 'cartel nueva', 'data-u': u }); c.style.backgroundImage = `url(${u})`; vieja.after(c); setTimeout(() => { $$('.cartel').forEach(x => x !== c && !(x.compareDocumentPosition(c) & 2) && x.remove()); }, 700);
}

// ---------- scroll → cámara ----------
function mide() {
  const h = innerHeight; marcas = $$('.portada, .hoja').map(e => { const r = e.getBoundingClientRect(), a = r.top + scrollY, s = e.closest('section'); return { v: e.dataset.vista || s.dataset.vista, id: s.id, i: a - h * .42, f: Math.max(a - h * .4, a + r.height - h * .62), w: r.right / innerWidth }; });
  if (marcas[0]) { marcas[0].i = -1e4; marcas[0].f = innerHeight * .12; } alScroll();
}
let actual = '';
function alScroll() {
  const y = scrollY, h = innerHeight, est = innerWidth < 760; raiz.classList.toggle('bajando', y > 30); raiz.style.setProperty('--velo', Math.max(0, 1 - y / (h * .55)).toFixed(3));
  if (!marcas.length) return; let i = marcas.findIndex(m => y < m.f); if (i < 0) i = marcas.length - 1; const m = marcas[i], p = marcas[i - 1]; let k = 1; if (p && y < m.i) k = Math.max(0, (y - p.f) / Math.max(1, m.i - p.f));
  const des = x => est ? [0, x.v === 'inicio' ? -.2 : -.1] : [x.v === 'inicio' ? .17 : Math.min(.26, x.w * .46), 0], A = des(p || m), B = des(m), s = k * k * (3 - 2 * k), d = [A[0] + (B[0] - A[0]) * s, A[1] + (B[1] - A[1]) * s];
  if (mundo && !vuelo) mundo.guia(p?.v || m.v, m.v, k, d); const v = k > .5 || !p ? m : p; if (v.v !== vistaFoto) foto(v.v);
  if (v.id !== actual) { actual = v.id; const n = { ttd: 'prosper', ey: 'prosper', range: '' }[actual] ?? actual; $$('.barra nav a').forEach(a => {
    if (a.hash !== '#' + n) return a.removeAttribute('aria-current');
    a.setAttribute('aria-current', 'true'); const v = a.parentElement;
    if (v.scrollWidth > v.clientWidth) v.scrollTo({ left: a.offsetLeft - v.clientWidth / 2 + a.offsetWidth / 2, behavior: quieto() ? 'auto' : 'smooth' });
  }); }
}
addEventListener('scroll', alScroll, { passive: true }); new ResizeObserver(() => { mide(); if (location.hash && !tocado && performance.now() < 6000) alHash(); }).observe(document.body); addEventListener('resize', () => mide());

// ---------- 3D: se carga cuando la página ya se puede leer ----------
function puede3d() {
  if (param.get('3d') === '1') return true; if (param.get('3d') === '0' || navigator.connection?.saveData) return false;
  try { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return false; const x = g.getExtension('WEBGL_debug_renderer_info'), n = x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''; g.getExtension('WEBGL_lose_context')?.loseContext(); return !/swiftshader|llvmpipe|software|basic render/i.test(n); } catch { return false; }
}
function carga3d(forzar) {
  if (mundo) return Promise.resolve(mundo); if (cargando) return cargando; if (!forzar && !puede3d()) { raiz.classList.add('sin3d'); foto(); return Promise.resolve(null); }
  return cargando = import('./mundo.js').then(async m => {
    await Promise.race([document.fonts.load('700 40px "Mona Sans"'), new Promise(r => setTimeout(r, 1500))]).catch(() => {});
    const w = await m.crearMundo($('#lienzo'), { hora: raiz.dataset.hora, forzar: true, calidad: param.has('q') ? +param.get('q') : undefined, fijo: param.has('q') }); mundo = w; raiz.classList.remove('sin3d'); foto();
    if (raiz.dataset.hora !== w.hora) w.ponHora(raiz.dataset.hora); if (quieto()) w.pausa = true; mide(); w.salta(); if (scrollY < innerHeight * .3 && !quieto()) w.entra(); w.arranca(); textoPausa();
    requestAnimationFrame(() => requestAnimationFrame(() => raiz.classList.add('con3d'))); setTimeout(() => w.precarga(), 5000); return w;
  }).catch(e => { console.warn('3D no disponible:', e); cargando = null; raiz.classList.add('sin3d'); foto(); return null; });
}

// ---------- pasear por la ciudad: a pie, en coche o con el dron ----------
async function volar(b, modo) {
  if (vuelo) return; const txt = b?.textContent, caja = b?.parentElement; if (b) { b.disabled = true; if (!mundo) b.textContent = t('Preparando la ciudad…', 'Getting the city ready…'); }
  const avisa = x => { if (!caja) return; $('.estado', caja)?.remove(); caja.append(el('p', { class: 'estado mal', role: 'status' }, x)); }, falla = e => { console.warn('El paseo no ha podido empezar:', e); avisa(t('No se ha podido empezar el paseo. Comprueba la conexión y recarga la página.', 'The walk could not start. Check your connection and reload the page.')); };
  let w, m; try { [w, m] = await Promise.all([carga3d(true), import('./explorar.js')]); } catch (e) { return falla(e); } finally { if (b) { b.disabled = false; b.textContent = txt; } }
  if (!w) return avisa(t('Este navegador no puede mostrar gráficos 3D.', 'This browser cannot show 3D graphics.'));
  if (vuelo) return; const y = scrollY; if (caja) $('.estado', caja)?.remove(); raiz.classList.add('vuelo'); vuelo = {};
  try { vuelo = await m.explorar(w, { hora, modo, alSalir(id) { vuelo = null; raiz.classList.remove('vuelo'); mide(); const d = id && document.getElementById(id); if (d) d.scrollIntoView({ behavior: 'instant' }); else scrollTo({ top: y, behavior: 'instant' }); mide(); $('[data-volar]')?.focus({ preventScroll: true }); } }); }
  catch (e) { vuelo = null; w.control(null); $('#mando')?.remove(); raiz.classList.remove('vuelo', 'tactil'); mide(); scrollTo({ top: y, behavior: 'instant' }); falla(e); }
}

// ---------- lecturas: la lista se edita en lecturas.json ----------
let lecturas; async function estanteria() {
  const u = $('[data-lecturas]'); if (!u) return; lecturas ??= fetch('/lecturas.json').then(r => r.ok ? r.json() : []).catch(() => []); const L = (await lecturas).filter(x => x.titulo && /^https?:/.test(x.url || '')); if (!L.length) return; const en = lang() === 'en';
  u.replaceChildren(...L.map(x => { const n = en ? x.nota_en || x.nota : x.nota; return el('li', {}, el('a', { href: x.url, target: '_blank', rel: 'noopener', lang: x.idioma || null }, x.titulo), x.autor ? el('span', {}, x.autor) : null, n ? el('p', {}, n) : null); }));
}

// ---------- contacto: el formulario se envía de forma normal y vuelve aquí ----------
function enviar(e) {
  const f = e.target, v = n => (f.elements[n]?.value || '').trim(), st = $('.estado', f), di = (x, ok) => { st.textContent = x; st.className = 'estado ' + (ok ? 'bien' : 'mal'); };
  if (v('_honey')) return e.preventDefault();
  if (!v('mensaje')) { e.preventDefault(); di(t('Escribe un mensaje antes de enviarlo.', 'Write a message before sending it.')); return f.elements.mensaje.focus(); }
  if (v('email') && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v('email'))) { e.preventDefault(); di(t('Revisa tu correo: parece que le falta algo.', 'Check your email address: something seems to be missing.')); return f.elements.email.focus(); }
  const oculto = { _subject: 'Web · ' + (v('asunto') || t('Nuevo mensaje', 'New message')), _template: 'table', _captcha: 'false', _next: location.origin + ruta(lang()) + '?enviado=1#post', idioma: lang() };
  for (const n in oculto) { let i = f.elements[n]; if (!i) f.append(i = el('input', { type: 'hidden', name: n })); i.value = oculto[n]; } di(t('Enviando…', 'Sending…'), true);
}

// ---------- preparar el contenido (al cargar y tras cambiar de idioma) ----------
const perezoso = new IntersectionObserver(es => es.forEach(async e => {
  if (!e.isIntersecting) return; perezoso.unobserve(e.target); const d = e.target, sitio = $('.aqui', d) || d;
  if (d.dataset.demo === 'encaje') (await import('./encaje.js')).encaje(d); else if (d.dataset.demo) (await import('./demos.js'))[d.dataset.demo](sitio); else (await import('./juegos.js'))[d.dataset.juego](d);
  repon();
}), { rootMargin: '60% 0px' });
function textoPausa() { const p = $('[data-pausa]'); if (p) p.textContent = (mundo ? mundo.pausa : quieto()) ? t('Activar el movimiento', 'Turn motion on') : t('Pausar el movimiento', 'Pause motion'); }
function prepara() {
  $$('.horas button').forEach(b => { b.setAttribute('aria-pressed', b.dataset.h === raiz.dataset.hora); b.onclick = () => hora(b.dataset.h); });
  $('[data-idioma]').onclick = e => { e.preventDefault(); idioma(e.currentTarget.dataset.idioma); }; $$('[data-volar]').forEach(b => b.onclick = () => volar(b)); estanteria();
  $$('[data-demo],[data-juego]').forEach(d => perezoso.observe(d)); $('#carta').onsubmit = enviar; $('#carta').noValidate = true;
  if (param.has('enviado')) { const s = $('#carta .estado'); s.textContent = t('Mensaje enviado. ¡Gracias!', 'Message sent. Thank you!'); s.className = 'estado bien'; }
  $$('.video button').forEach(b => b.onclick = () => { const v = b.parentElement; v.replaceChildren(el('iframe', { src: `https://www.youtube-nocookie.com/embed/${v.dataset.video}?autoplay=1&rel=0`, title: v.dataset.titulo, allow: 'autoplay; encrypted-media; picture-in-picture; fullscreen', allowfullscreen: true })); });
  $$('[data-copiar]').forEach(b => b.onclick = async () => { const o = b.textContent; try { await navigator.clipboard.writeText(b.dataset.copiar); b.textContent = t('Copiado', 'Copied'); } catch { const r = document.createRange(); r.selectNodeContents(b.previousElementSibling); getSelection().removeAllRanges(); getSelection().addRange(r); b.textContent = t('Seleccionado', 'Selected'); } setTimeout(() => b.textContent = o, 1800); });
  $('[data-pausa]').onclick = () => { if (mundo) mundo.pausa = !mundo.pausa; textoPausa(); }; textoPausa(); mide();
}
prepara();
// enlaces de la versión anterior
function alHash() { const h = location.hash.slice(1); document.getElementById({ word: 'palabra' }[h] || h)?.scrollIntoView({ behavior: 'instant' }); }
if (location.hash === '#word') alHash(); for (const e of ['wheel', 'touchstart', 'keydown', 'pointerdown']) addEventListener(e, () => { tocado = true; }, { once: true, passive: true });
const pedido = param.get('lang'), guardado = lee('cq_lang'), robot = /bot|crawl|spider|lighthouse|preview/i.test(navigator.userAgent);
if (pedido === 'en' || pedido === 'es') idioma(pedido); else if (location.pathname === '/' && !robot) { const l = guardado || (/^(es|ca|gl|eu)\b/i.test(navigator.language || 'es') ? 'es' : 'en'); if (l !== 'es') idioma(l, false); }
const entrada = { '#pasear': 'pie', '#conducir': 'coche', '#volar': 'dron' }[location.hash]; if (entrada) volar($('[data-volar]'), entrada);
const empieza = () => (window.requestIdleCallback || (f => setTimeout(f, 200)))(() => carga3d(), { timeout: 1500 }); if (document.readyState === 'complete') empieza(); else addEventListener('load', empieza);
window.__cc = { get mundo() { return mundo; }, volar, hora, get vuelo() { return vuelo; } };
