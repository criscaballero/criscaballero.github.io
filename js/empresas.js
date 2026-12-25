// Cómo funciona cada empresa, para tocarlo: una subasta de anuncios, una llamada con un agente de voz y un grafo sacado de un texto.
// Todo es inventado: ni marcas, ni pacientes, ni datos reales.
import { t, el, num, lang, quieto } from './comun.js';

const espera = s => new Promise(r => setTimeout(r, quieto() ? Math.min(150, s * 1000) : s * 1000)), az = (a, b) => a + Math.random() * (b - a);

// ---------- subasta de anuncios ----------
export function subasta(sitio) {
  // interés: probabilidad de que mil personas así den una visita; "otros" es lo que suele pagar la competencia por mil anuncios
  const SITIOS = () => [
    [t('Un blog de correr', 'A running blog'), t('gente que prepara su primera media maratón', 'people training for their first half marathon'), 9, 9],
    [t('Una receta de lentejas', 'A lentil recipe'), t('alguien haciendo la cena', 'someone making dinner'), 1.2, 4],
    [t('Un juego de móvil', 'A mobile game'), t('jugadores entre partida y partida', 'players between rounds'), .8, 2],
    [t('La tele del salón', 'A living-room TV'), t('una final de atletismo en directo', 'a live athletics final'), 7, 14],
    [t('Un periódico', 'A newspaper'), t('la sección de deportes', 'the sports section'), 4, 7],
    [t('Un pódcast', 'A podcast'), t('de los que se escuchan corriendo', 'the kind people listen to on a run'), 6, 6],
    [t('El tiempo de mañana', 'Tomorrow’s weather'), t('mirando si va a llover', 'checking whether it will rain'), 2.5, 4],
    [t('Un vídeo de gatos', 'A cat video'), t('nadie en particular', 'nobody in particular'), .6, 3],
  ];
  let i = 0, din, vis, maq, mvis, L; const PUJAS = [0, 3, 8, 16], MIL = 10, cab = el('div', { class: 'marcador' }), cu = el('div', { class: 'subasta' }), st = el('p', { class: 'resumen', role: 'status' }), bs = el('div', { class: 'fila' });
  const pasos = [t('Se abre la página', 'Page opens'), t('Se anuncia el hueco', 'Slot is announced'), t('Pujas', 'Bids'), t('Sale el anuncio', 'Ad is shown')], pista = el('ol', { class: 'pasos' }, pasos.map(p => el('li', {}, p))), marca = k => [...pista.children].forEach((li, j) => li.classList.toggle('ya', j <= k));
  const euros = v => lang() === 'en' ? '€' + num(v) : num(v) + ' €', pie = () => cab.replaceChildren(el('span', {}, t('Presupuesto: ', 'Budget: ') + euros(din)), el('span', {}, t(`${num(vis)} visitas`, `${num(vis)} visits`)));
  function ronda(e) {
    const t0 = performance.now(); // un doble clic en «Siguiente hueco» no debe pujar en el siguiente
    const [a, b, q] = L[i]; pie(); marca(1); const barras = Math.max(1, Math.round(q / 2)); st.textContent = ''; cu.replaceChildren(el('p', { class: 'tele' }, t(`Hueco ${i + 1} de ${L.length}`, `Slot ${i + 1} of ${L.length}`)), el('h3', {}, a), el('p', {}, b), el('p', { class: 'interes', 'aria-label': t(`Interés por unas zapatillas: ${barras} de 5`, `Interest in trainers: ${barras} out of 5`) }, el('span', {}, t('Interés por unas zapatillas', 'Interest in trainers')), Array.from({ length: 5 }, (_, k) => el('i', { class: k < barras ? 'si' : null }))));
    bs.replaceChildren(...PUJAS.map(p => el('button', { type: 'button', class: 'opcion', disabled: p * MIL > din, onclick: () => { if (performance.now() - t0 > 350) puja(p); } }, p ? t(`Pujar ${p} €`, `Bid €${p}`) : t('Pasar', 'Skip')))); if (e) bs.firstChild.focus({ preventScroll: true });
  }
  const valor = q => q * 1.35; // lo que de verdad compensa pagar
  async function puja(p) {
    const [, , q, o] = L[i], R = Array.from({ length: 3 }, () => o * az(.45, 1.25)), mx = Math.max(...R), gana = p > mx, m = Math.min(valor(q), maq / MIL); [...bs.children].forEach(b => b.disabled = true); marca(2); if (m > mx) { maq -= m * .92 * MIL; mvis += q * MIL * .9; }
    const fila = (n, v, yo) => el('li', { class: yo ? 'yo' : null }, el('span', {}, n), el('div', { class: 'tubo' }, el('i', { style: `width:${Math.min(100, v / 18 * 100)}%` })), el('b', {}, v ? (lang() === 'en' ? '€' + num(v, 1) : num(v, 1) + ' €') : '–')); const ul = el('ul', { class: 'pujas' }); cu.append(ul); const T = [[t('Tú', 'You'), p, true], ...R.map((v, k) => [t(['Una tienda de muebles', 'Un banco', 'Otra marca de deporte'], ['A furniture shop', 'A bank', 'Another sports brand'])[k], v])]; for (const x of T) { ul.append(fila(...x)); await espera(.22); }
    marca(3); await espera(.25); if (gana) { const v = Math.round(q * MIL * az(.75, 1.15)); din -= p * MIL; vis += v; st.textContent = t(`Ganas el hueco por ${p * MIL} € los diez mil anuncios: ${v} visitas.`, `You win the slot for €${p * MIL} per ten thousand ads: ${v} visits.`); } else st.textContent = p ? t('Otro ha pujado más. No pagas nada.', 'Someone bid more. You pay nothing.') : t('Lo dejas pasar.', 'You let it go.'); pie(); i++;
    bs.replaceChildren(el('button', { type: 'button', class: 'boton', onclick: i < L.length && din >= 30 ? ronda : fin }, i < L.length && din >= 30 ? t('Siguiente hueco', 'Next slot') : t('Ver el resultado', 'See the result'))); bs.firstChild.focus({ preventScroll: true });
  }
  function fin() {
    const g = 1000 - din, c = vis ? g / vis : 0; marca(3); cu.replaceChildren(el('h3', {}, t(`${num(vis)} visitas con ${euros(g)}`, `${num(vis)} visits for ${euros(g)}`)), el('p', {}, vis && vis >= mvis ? t(`Cada visita te ha costado ${num(c, 2)} €. Has sacado más visitas que un programa que calcula cuánto vale cada hueco: se queda en unas ${num(mvis)}.`, `Each visit cost you €${num(c, 2)}. You got more visits than a program that works out what each slot is worth: it stops at about ${num(mvis)}.`) : vis ? t(`Cada visita te ha costado ${num(c, 2)} €. Un programa que calcula cuánto vale cada hueco habría conseguido unas ${num(mvis)} en la misma subasta.`, `Each visit cost you €${num(c, 2)}. A program that works out what each slot is worth would have got about ${num(mvis)} in the same auction.`) : t('Sin ganar huecos no hay visitas. Prueba a pujar donde el interés es alto.', 'No slots won, no visits. Try bidding where interest is high.')), el('p', {}, t('Eso es lo que hace una plataforma de compra de anuncios: decide en cada hueco si pujar y cuánto, en unas centésimas de segundo.', 'That is what an ad-buying platform does: for every slot it decides whether to bid and how much, within a few hundredths of a second.')));
    st.textContent = ''; bs.replaceChildren(el('button', { type: 'button', class: 'boton', onclick: empieza }, t('Otra campaña', 'Another campaign'))); bs.firstChild.focus({ preventScroll: true });
  }
  function empieza(e) { i = 0; din = maq = 1000; vis = mvis = 0; L = SITIOS().sort(() => Math.random() - .5); ronda(e); }
  sitio.replaceChildren(cab, pista, cu, st, bs); empieza();
}

// ---------- llamada con un agente de voz ----------
export function llamada(sitio) {
  const G = () => ({
    inicio: { a: t('Clínica, buenos días. Soy un asistente virtual. ¿En qué puedo ayudarte?', 'Good morning, clinic speaking. I’m a virtual assistant. How can I help?'), h: [t('Contesta al primer tono', 'Picks up on the first ring'), t('Avisa de que es una máquina', 'Says it is a machine')], o: [[t('Quiero pedir una cita', 'I’d like an appointment'), 'cita'], [t('¿Mi seguro cubre esto?', 'Does my insurance cover this?'), 'seguro'], [t('Me duele mucho el pecho', 'My chest hurts a lot'), 'grave']] },
    cita: { a: t('Claro. Tengo hueco el martes a las 10:00 o el jueves a las 17:30. ¿Cuál te viene mejor?', 'Of course. I have Tuesday at 10:00 or Thursday at 17:30. Which suits you?'), h: [t('Entiende: pedir cita', 'Understands: book a visit'), t('Consulta la agenda de la clínica', 'Checks the clinic’s calendar'), t('Encuentra 2 huecos', 'Finds 2 free slots')], o: [[t('El martes', 'Tuesday'), 'hecho'], [t('El jueves', 'Thursday'), 'hecho'], [t('Ninguno me va bien', 'Neither works for me'), 'espera']] },
    espera: { a: t('Te apunto en la lista de espera y te llamo si se libera una hora por la mañana. ¿Te parece bien?', 'I’ll add you to the waiting list and call you if a morning slot opens up. Is that all right?'), h: [t('Guarda la preferencia', 'Saves the preference'), t('Deja una tarea para volver a llamar', 'Leaves a task to call back')], o: [[t('Perfecto, gracias', 'Perfect, thank you'), 'adios']] },
    hecho: { a: t('Hecho, ya tienes la cita. Te mando un mensaje con la hora y la dirección. ¿Algo más?', 'Done, you’re booked in. I’ll text you the time and address. Anything else?'), h: [t('Reserva el hueco', 'Books the slot'), t('Comprueba que ha quedado guardado', 'Checks that it was saved'), t('Envía el recordatorio', 'Sends the reminder')], o: [[t('¿Lo cubre mi seguro?', 'Is it covered by my insurance?'), 'seguro'], [t('Nada más, gracias', 'That’s all, thanks'), 'adios']] },
    seguro: { a: t('Lo miro con tu aseguradora. Mientras tanto puedes colgar: te llamo cuando tenga la respuesta.', 'I’ll check with your insurer. You can hang up in the meantime: I’ll call you when I have the answer.'), h: [t('Entiende: consulta de cobertura', 'Understands: coverage question'), t('Llama a la aseguradora y espera en línea', 'Calls the insurer and waits on hold'), t('Apunta la respuesta en la ficha', 'Writes the answer in the record')], o: [[t('Qué bien, gracias', 'Great, thank you'), 'adios'], [t('Prefiero hablar con una persona', 'I’d rather talk to a person'), 'persona']] },
    grave: { a: t('Eso no puede esperar. Si te cuesta respirar, llama ahora a emergencias. Te paso con una enfermera.', 'That can’t wait. If you’re struggling to breathe, call emergency services now. I’m putting you through to a nurse.'), h: [t('Detecta una posible urgencia', 'Spots a possible emergency'), t('No intenta diagnosticar', 'Does not try to diagnose'), t('Pasa la llamada a una persona', 'Hands the call to a person')], o: [], fin: true },
    persona: { a: t('Por supuesto. Te paso con recepción y les cuento lo que hemos hablado para que no lo repitas.', 'Of course. I’ll put you through to reception and tell them what we’ve covered, so you don’t have to repeat it.'), h: [t('Resume la llamada', 'Summarises the call'), t('Pasa la llamada a una persona', 'Hands the call to a person')], o: [], fin: true },
    adios: { a: t('Gracias a ti. Que te mejores.', 'Thank you. Get well soon.'), h: [t('Cuelga y guarda el resumen', 'Hangs up and saves the summary')], o: [], fin: true },
  });
  const chat = el('div', { class: 'llamada', 'aria-live': 'polite' }), dentro = el('ul', { class: 'por-dentro' }), ops = el('div', { class: 'fila' }), au = new Audio(); let voz = false, turno = 0, clave = 'inicio'; au.ontimeupdate = () => { if (!chat.isConnected) au.pause(); };
  const bV = el('button', { type: 'button', class: 'mini', 'aria-pressed': false, onclick: () => { voz = !voz; bV.setAttribute('aria-pressed', voz); bV.textContent = voz ? t('Silenciar', 'Mute') : t('Oír la voz', 'Hear the voice'); if (voz) dice(); else au.pause(); } }, t('Oír la voz', 'Hear the voice'));
  // las frases están grabadas (tools/web/voz.py)
  function dice() { au.pause(); if (!voz || !clave || !chat.isConnected) return; au.src = new URL(`../assets/voz/${lang()}-${clave}.mp3`, import.meta.url).href; au.play().catch(() => {}); }
  async function va(k, dicho, foco = dicho) {
    const n = ++turno, N = G()[k]; clave = ''; au.pause(); if (dicho) chat.append(el('p', { class: 'pa' }, dicho)); ops.replaceChildren(); const p = el('p', { class: 'ia espera' }, '···'); chat.append(p); chat.scrollTop = 1e6; for (const h of N.h) { await espera(.38); if (n !== turno) return; dentro.append(el('li', {}, h)); while (dentro.children.length > 6) dentro.firstChild.remove(); } p.classList.remove('espera'); p.textContent = N.a; clave = k; dice(); chat.scrollTop = 1e6;
    ops.replaceChildren(...(N.fin ? [el('button', { type: 'button', class: 'boton', onclick: empieza }, t('Otra llamada', 'Another call'))] : N.o.map(([x, s]) => el('button', { type: 'button', class: 'opcion', onclick: () => va(s, x) }, x)))); if (foco) ops.firstChild?.focus({ preventScroll: true });
  }
  function empieza(e) { chat.replaceChildren(); dentro.replaceChildren(); va('inicio', null, !!e); }
  sitio.replaceChildren(el('div', { class: 'telefono' }, el('div', {}, chat, ops), el('div', {}, el('h4', {}, t('Lo que hace por dentro', 'What it does behind the scenes')), dentro, bV)));
  sitio.closest('details')?.addEventListener('toggle', e => { if (!e.target.open) au.pause(); });
  new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); empieza(sitio.closest('.v-panel')); } }).observe(sitio);
}

// ---------- del texto al grafo ----------
export function grafo(sitio) {
  const T = t(['*Marta* dirige el *proyecto Faro*. El *proyecto Faro* se paga con el *contrato 12*, firmado con *Puerto Norte*. *Luis* revisa el *contrato 12* y trabaja en la *oficina de Vigo*, la misma que *Marta*.'], ['*Marta* leads *project Beacon*. *Project Beacon* is paid for by *contract 12*, signed with *North Harbour*. *Luis* reviews *contract 12* and works at the *Vigo office*, the same as *Marta*.'])[0];
  const K = ['marta', 'faro', 'c12', 'puerto', 'luis', 'vigo'], POS = { marta: [.2, .24], faro: [.52, .16], c12: [.6, .52], puerto: [.86, .28], luis: [.36, .82], vigo: [.12, .64] }, C = { marta: '#ff8fbb', luis: '#ff8fbb', faro: '#ffc93c', c12: '#7fc8ff', puerto: '#8ff0c8', vigo: '#d5b8ff' };
  const REL = [['marta', 'faro', t('dirige', 'leads')], ['c12', 'faro', t('paga', 'pays for')], ['c12', 'puerto', t('firmado con', 'signed with')], ['luis', 'c12', t('revisa', 'reviews')], ['luis', 'vigo', t('trabaja en', 'works at')], ['marta', 'vigo', t('trabaja en', 'works at')]], NOM = {}, ya = new Set();
  const orden = ['marta', 'faro', 'faro', 'c12', 'puerto', 'luis', 'c12', 'vigo', 'marta']; let i = 0; const tx = el('p', { class: 'entrada texto-grafo' }); T.split(/\*([^*]+)\*/).forEach((s, j) => { if (j % 2 === 0) return tx.append(s); const k = orden[i++]; NOM[k] ??= s[0].toUpperCase() + s.slice(1); tx.append(el('button', { type: 'button', 'data-k': k, style: `--c:${C[k]}`, onclick: () => { ya.add(k); pinta(); } }, s)); });
  const svg = el('div', { class: 'grafo', role: 'img' }), st = el('p', { class: 'resumen', role: 'status' }), bs = el('div', { class: 'fila' }); let camino = [];
  function pinta() {
    tx.querySelectorAll('button').forEach(b => b.classList.toggle('ya', ya.has(b.dataset.k))); const W = 640, H = 300, X = k => POS[k][0] * W, Y = k => POS[k][1] * H, R = REL.filter(r => ya.has(r[0]) && ya.has(r[1]));
    svg.setAttribute('aria-label', R.map(r => `${NOM[r[0]]} ${r[2]} ${NOM[r[1]]}`).join('. ')); svg.innerHTML = `<svg viewBox="0 0 ${W} ${H}">${R.map(([a, b, n]) => { const on = camino.includes(a) && camino.includes(b) && Math.abs(camino.indexOf(a) - camino.indexOf(b)) === 1, mx = (X(a) + X(b)) / 2, my = (Y(a) + Y(b)) / 2; return `<line x1="${X(a)}" y1="${Y(a)}" x2="${X(b)}" y2="${Y(b)}" class="${on ? 'on' : ''}"/><text class="rel" x="${mx}" y="${my - 5}">${n}</text>`; }).join('')}${K.filter(k => ya.has(k)).map(k => `<circle cx="${X(k)}" cy="${Y(k)}" r="${camino.includes(k) ? 17 : 13}" fill="${C[k]}"/><text x="${X(k)}" y="${Y(k) + 32}">${NOM[k]}</text>`).join('')}</svg>`;
    const f = K.length - ya.size; st.textContent = f ? t(`Pulsa las palabras marcadas. ${f === 1 ? 'Falta 1' : 'Faltan ' + f}.`, `Tap the marked words. ${f} to go.`) : t('Ya se le puede preguntar.', 'Now you can ask it questions.'); bs.replaceChildren(...(f ? [el('button', { type: 'button', class: 'opcion', onclick: () => { K.forEach(k => ya.add(k)); pinta(); bs.firstChild.focus({ preventScroll: true }); } }, t('Marcar todas', 'Mark them all'))] : PREG.map(([q, c, r]) => el('button', { type: 'button', class: 'opcion', onclick: () => { camino = c; pinta(); st.textContent = r; bs.children[PREG.findIndex(p => p[0] === q)]?.focus({ preventScroll: true }); } }, q))));
  }
  const PREG = [[t('¿A quién pregunto por el dinero de Faro?', 'Who do I ask about Beacon’s funding?'), ['faro', 'c12', 'luis'], t('A Luis: revisa el contrato 12, que es el que paga el proyecto. El texto no lo dice en ninguna frase; sale de unir dos.', 'Luis, who reviews contract 12, the one that pays for the project. No sentence in the text says so; it comes from joining two.')], [t('¿Qué une a Marta con Puerto Norte?', 'What links Marta to North Harbour?'), ['marta', 'faro', 'c12', 'puerto'], t('El proyecto que dirige se paga con un contrato firmado con Puerto Norte. Son tres saltos en el grafo.', 'The project Marta leads is paid for by a contract signed with North Harbour. That is three hops in the graph.')]];
  sitio.replaceChildren(tx, svg, st, bs); pinta();
}
