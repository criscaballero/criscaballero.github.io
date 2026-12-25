// La historia: ocho capítulos cortos, en orden, que se juegan andando por la ciudad y entrando en los edificios.
import { t, el, $, lee, guarda, lang } from './comun.js';

// desde: a cuántos metros de la puerta empieza el capítulo. usa: la cosa de la sala que lo completa.
const CAPITULOS = () => [
  { k: 'uc3m', hora: 'dia', cuando: '2022', donde: t('Universidad Carlos III', 'Universidad Carlos III'), sub: t('Leganés, Madrid', 'Leganés, Madrid'), usa: 'uc3m.titulo',
    llega: [t('Hola, soy Cristina. Te enseño cómo he llegado hasta aquí: son siete paradas y unos cinco minutos.', 'Hi, I’m Cristina. Let me show you how I got here: seven stops, about five minutes.'), t('Empieza en este edificio blanco, el Sabatini. Fue un cuartel del siglo XVIII y ahora es mi universidad.', 'It starts in this white building, the Sabatini. It was an 18th-century barracks and now it’s my university.')],
    entra: t('Entra en la universidad', 'Go into the university'), dentro: [t('Me matriculé en dos carreras a la vez: Ciencia de Datos e Ingeniería de Telecomunicación.', 'I signed up for two degrees at once: Data Science and Telecommunication Engineering.')], mision: t('Acércate a la pizarra', 'Walk up to the blackboard'),
    fin: [t('Acabo en junio de 2027.', 'I finish in June 2027.')] },
  { k: 'singapur', hora: 'dia', cuando: '2024 – 2025', donde: t('Singapur', 'Singapore'), sub: t('Un curso a 11.000 km de casa', 'A year, 11,000 km from home'), usa: 'singapur.cursos',
    llega: [t('El curso siguiente al otro lado del mundo: intercambio en la NTU.', 'Then a year on the other side of the world: an exchange at NTU.')], entra: t('Entra en la NTU', 'Go into NTU'), dentro: [t('Sistemas distribuidos, cloud computing y datos a gran escala. Lo que uso ahora empezó aquí.', 'Distributed systems, cloud computing and large-scale data. What I use now started here.')], mision: t('Mira qué estudié aquí', 'See what I studied here'),
    fin: [t('Si vuelves por tu cuenta, fíjate bien en las mesas. Hay una que no sale en ninguna lista.', 'If you come back on your own, look closely at the tables. One of them isn’t on any list.')] },
  { k: 'ey', hora: 'atardecer', coche: true, cuando: t('Verano de 2025', 'Summer 2025'), donde: 'EY', sub: t('Mis primeras prácticas en una empresa', 'My first internship at a company'), usa: 'ey.grafo',
    llega: [t('De vuelta en Madrid. EY está al otro lado de la ciudad, así que vamos en coche.', 'Back in Madrid. EY is across town, so let’s drive.')], entra: t('Ve a EY. El coche va solo; si quieres conducir tú, coge el volante.', 'Get to EY. The car drives itself; grab the wheel if you’d rather drive.'), dentro: [t('Hice programas en Python que resumen textos. Procesar los documentos pasó a costar la mitad de tiempo.', 'I built Python programs that summarise text. Processing documents went on to take half the time.'), t('También sacaba lo que decían en forma de grafo. Pruébalo tú.', 'I also turned what they said into a graph. Try it yourself.')], mision: t('Prueba la pantalla táctil del grafo', 'Try the graph touchscreen') },
  { k: 'arena', hora: 'noche', cuando: '2026', donde: t('Dos hackatones', 'Two hackathons'), sub: 'HackSpain · Project Europe', usa: 'arena.vortex',
    llega: [t('En un hackatón tienes un fin de semana para construir algo que funcione. Fui a dos, y ganamos un premio en cada uno.', 'At a hackathon you have a weekend to build something that works. I went to two, and we won a prize at each.')], entra: t('Entra en el pabellón', 'Go into the hall'), dentro: [t('En HackSpain hicimos Vortex, un agente de voz que coge el teléfono de una clínica y reserva citas de verdad.', 'At HackSpain we built Vortex, a voice agent that answers a clinic’s phone and really books appointments.'), t('En Barcelona, con otras dos personas, una web que mide cómo mejora quien aprende un idioma.', 'In Barcelona, with two teammates, a web app that measures how a language learner improves.')], mision: t('Busca el trofeo de Vortex y mira la demo', 'Find the Vortex trophy and watch the demo') },
  { k: 'ttd', hora: 'dia', cuando: t('Junio a septiembre de 2026', 'June to September 2026'), donde: 'The Trade Desk', sub: t('Prácticas de ingeniería de software', 'Software engineering internship'), usa: 'ttd.subasta',
    llega: [t('Cada anuncio que ves en internet se ha subastado mientras cargaba la página. Aquí se hacen esas pujas.', 'Every ad you see online was auctioned while the page was loading. This is where those bids are made.')], entra: t('Entra en The Trade Desk', 'Go into The Trade Desk'), dentro: [t('Mi trabajo era la observabilidad: que un fallo en los datos se vea pronto y se sepa dónde mirar.', 'My job was observability: making data failures show up early, so people know where to look.')], mision: t('Puja por un anuncio en el tótem', 'Bid for an ad on the kiosk') },
  { k: 'lab', hora: 'atardecer', cuando: t('Desde septiembre de 2026', 'Since September 2026'), donde: 'next-hop', sub: t('Lo que estoy montando ahora', 'What I’m building now'), usa: 'lab.nexthop',
    llega: [t('Este es el taller. Marta Sierra y yo estamos montando next-hop: dices a dónde vas, cuándo y con quién, y te prepara el viaje.', 'This is the workshop. Marta Sierra and I are building next-hop: say where you’re going, when and who with, and it plans the trip.')], entra: t('Entra en el taller', 'Go into the workshop'), dentro: [t('Cada panel es un proyecto. El de next-hop es el primero, y el asiento de carreras funciona.', 'Each panel is a project. next-hop is the first one, and the racing seat works.')], mision: t('Mira el panel de next-hop', 'Look at the next-hop panel') },
  { k: 'prosper', hora: 'dia', cuando: '2027', donde: 'Prosper AI', sub: t('Lo siguiente', 'What comes next'), usa: 'prosper.llamada',
    llega: [t('¿Te acuerdas de Vortex, el que coge el teléfono de una clínica? Ganamos el reto de esta empresa.', 'Remember Vortex, the one that answers a clinic’s phone? We won this company’s challenge with it.'), t('En 2027 empiezo aquí como AI Product Manager.', 'In 2027 I start here as an AI Product Manager.')], entra: t('Entra en Prosper AI', 'Go into Prosper AI'), dentro: [t('Hacen agentes de voz para clínicas. Está sonando el teléfono.', 'They make voice agents for clinics. The phone is ringing.')], mision: t('Coge el teléfono del mostrador', 'Pick up the phone on the counter') },
];

export function historia(V, { m, bot, w, LUGARES, hora }) {
  const C = CAPITULOS(), yoSoy = { foto: true }, espera = s => new Promise(r => setTimeout(r, s * 1000)); let turno = 0, pend = null, i = 0, viva = true, llevame = null, reloj = 0;
  const paso = el('small'), txt = el('p'), av = el('div', { class: 'avance', 'aria-hidden': 'true' }, C.map(() => el('i'))), bL = bot(t('Llévame', 'Take me there'), () => llevame?.()), caja = el('div', { class: 'v-mision', role: 'status', hidden: true }, paso, txt, el('div', { class: 'fila' }, bL, bot(t('Saltar capítulo', 'Skip chapter'), () => va(i + 1)), bot(t('Ir por libre', 'Explore freely'), () => deja())), av); m.append(caja); m.classList.add('en-historia');
  // lo que pasa en el paseo llega por aquí; cada capítulo espera lo suyo
  V.alPasar = (e, x) => { if (pend && pend.q.some(([a, b]) => a === e && (b == null || b === x))) { const { r } = pend; pend = null; r([e, x]); } };
  const hasta = (...q) => new Promise(r => { pend = { q, r }; }), dice = L => new Promise(r => V.di('Cristina', L, { ...yoSoy, alAcabar: r }));
  function mision(x, f) { caja.hidden = false; txt.textContent = x; llevame = f; bL.hidden = !f; paso.textContent = t(`Capítulo ${i + 1} de ${C.length}`, `Chapter ${i + 1} of ${C.length}`); [...av.children].forEach((e, j) => e.classList.toggle('ya', j <= i)); }
  function lamina(c) { const e = el('div', { class: 'v-capitulo' }, el('span', {}, c.cuando), el('b', {}, c.donde), el('p', {}, c.sub)); m.append(e); return e; }
  // «Llévame» sirve desde cualquier sitio: otra sala, el coche, el dron, un banco…
  function lleva() { const c = C[i]; V.charla?.cierra(); if (V.modo === 'dron') V.pon('pie'); V.ir(c.k); if (V.modo === 'pie' && !V.camino) V.situa(c.k, 5); }
  function usa() {
    const c = C[i], q = V.sala?.cosas.find(x => c.k + '.' + x.id === c.usa); if (!q) return lleva(); V.charla?.cierra(); V.anda(q.x, q.z); clearInterval(reloj);
    reloj = setInterval(() => { if (!viva || caja.hidden || V.sala?.k !== c.k) return clearInterval(reloj); if (Math.hypot(q.x - V.yo.pos.x, q.z - V.yo.pos.z) < q.r) { clearInterval(reloj); V.quieta(); V.usaCosa(q); } else if (!V.camino) clearInterval(reloj); }, 200);
  }
  async function va(n) {
    const yo = ++turno, sigue = () => viva && yo === turno && m.isConnected, dentro = () => V.sala?.k === c.k; pend = null; clearInterval(reloj); V.charla?.cierra(); V.cierraPan(); caja.hidden = true; i = n; if (n >= C.length) return final(yo); guarda('cq_historia', n); const c = C[n], lam = lamina(c); $('.v-ayuda', m)?.remove();
    await espera(.45); if (!sigue()) return lam.remove(); if (w.hora !== c.hora) hora(c.hora); V.situa(c.k, c.coche ? 0 : c.lejos || 17, c.coche); V.salas.carga(c.k).catch(() => {}); if (C[n + 1]) setTimeout(() => sigue() && V.salas.carga(C[n + 1].k).catch(() => {}), 9000);
    await Promise.race([espera(2.5), new Promise(r => { lam.onclick = r; })]); lam.classList.add('fuera'); setTimeout(() => lam.remove(), 520); if (!sigue()) return;
    await dice(c.llega); if (!sigue()) return; let e, contado = false; if (c.coche) V.ir(c.k);
    // si se sale sin haberlo hecho, la misión vuelve a ser entrar: para pasar de largo está «Saltar capítulo»
    do {
      if (!dentro()) { mision(c.entra, lleva); await hasta(['entra', c.k]); if (!sigue()) return; }
      if (!contado) { caja.hidden = true; await espera(.9); if (!sigue()) return; contado = true; await dice(c.dentro); if (!sigue()) return; }
      if (!dentro()) continue; mision(c.mision, usa); e = await hasta(['usa', c.usa], ['sale', c.k]); if (!sigue()) return;
    } while (e?.[0] !== 'usa');
    caja.hidden = true; e = await hasta(['cierra'], ['sale', c.k]); if (!sigue()) return;
    if (c.fin && e[0] !== 'sale') { await dice(c.fin); if (!sigue()) return; } va(n + 1);
  }
  async function final(yo) {
    guarda('cq_historia', 'fin'); const lam = lamina({ cuando: t('Hoy', 'Today'), donde: t('Y ahora, tú', 'Now it’s your turn'), sub: t('Gracias por acompañarme hasta aquí.', 'Thanks for coming along this far.') }); const vale = () => viva && yo === turno && m.isConnected; await espera(.45); if (!vale()) return lam.remove(); hora('atardecer'); V.situa('post', 24); await espera(2.4); lam.classList.add('fuera'); setTimeout(() => lam.remove(), 520); if (!vale()) return; V.fuegos();
    V.di('Cristina', [t('Esa es mi historia por ahora. Si buscas a alguien para tu equipo, o te apetece hablar, me encantará leerte.', 'That’s my story so far. If you’re looking for someone for your team, or just want to talk, I’d love to hear from you.')], { ...yoSoy, botones: [[t('Escríbeme', 'Write to me'), () => { deja(); V.lee('post.carta'); }], [t('Descargar el CV', 'Download my CV'), () => { const a = el('a', { href: lang() === 'en' ? '/cv-en.pdf' : '/cv-es.pdf', download: `Cristina-Caballero-CV-${lang().toUpperCase()}.pdf` }); a.click(); deja(); }, true], [t('Seguir paseando', 'Keep exploring'), () => deja(), true]], alCortar: () => deja() });
  }
  function deja() { if (!viva) return; viva = false; turno++; pend = null; V.alPasar = null; caja.remove(); m.classList.remove('en-historia'); V.charla?.cierra(); V.suelto(); }
  const g = lee('cq_historia', ''), n = +g; if (n > 0 && C[n]) V.di('Cristina', [t(`La última vez te quedaste en «${C[n].donde}».`, `Last time you stopped at “${C[n].donde}”.`)], { ...yoSoy, botones: [[t('Seguir desde ahí', 'Pick up there'), () => va(n)], [t('Empezar de nuevo', 'Start again'), () => va(0), true]], alCortar: () => va(n) }); else va(0);
  return { va, deja, get i() { return i; }, get viva() { return viva; }, C };
}
