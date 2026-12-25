// Visita guiada: el dron va solo de un edificio a otro y Cristina cuenta qué hay en cada uno.
import { t, el, quieto } from './comun.js';

const PARADAS = () => [
  ['uc3m', t('Universidad Carlos III', 'Universidad Carlos III'), t('Aquí estudio Ciencia de Datos e Ingeniería de Telecomunicación. El edificio blanco es el Sabatini.', 'This is where I study Data Science and Telecommunication Engineering. The white building is the Sabatini.')],
  ['biblioteca', t('Biblioteca', 'Library'), t('Guarda los nueve artículos que escribí para Business Analytics UC3M.', 'It holds the nine articles I wrote for Business Analytics UC3M.')],
  ['singapur', t('NTU Singapur', 'NTU Singapore'), t('Mi curso de intercambio, a 11.000 km de casa.', 'My exchange year, 11,000 km from home.')],
  ['range', t('Tiro y hobbies', 'Shooting & hobbies'), t('Fuera del trabajo compito en tiro olímpico. Aquí puedes probar diez disparos o jugar al buscaminas.', 'Outside work I compete in Olympic shooting. Here you can try ten shots or play Minesweeper.')],
  ['arena', t('Hackatones', 'Hackathons'), t('Dos hackatones y dos premios en 2026, con un agente de voz para clínicas y una web para aprender idiomas.', 'Two hackathons and two prizes in 2026, with a voice agent for clinics and a language-learning web app.')],
  ['ttd', 'The Trade Desk', t('Mis prácticas de ingeniería de software de 2026. Trabajé en observabilidad de datos en tiempo real.', 'My 2026 software engineering internship. I worked on observability for real-time data.')],
  ['ey', 'EY', t('Mis prácticas de 2025 en el wavespace de Madrid: IA y datos, resumiendo documentos con Python.', 'My 2025 internship at the Madrid wavespace: AI and data, summarising documents with Python.')],
  ['prosper', 'Prosper AI', t('Lo siguiente: en 2027 empiezo aquí como AI Product Manager.', 'What comes next: in 2027 I start here as an AI Product Manager.')],
  ['lab', t('Proyectos', 'Projects'), t('El taller. Aquí están next-hop, BiDATiA y una carrera que puedes jugar.', 'The workshop, with next-hop, BiDATiA and a race you can play.')],
  ['post', t('Contacto', 'Contact'), t('Y en Correos puedes escribirme.', 'And at the post office you can write to me.')],
];

// los juegos de cada parada; el mahjong de la NTU no sale: ese hay que encontrarlo
const JUEGOS = () => ({ biblioteca: [['palabra', t('La palabra del día', 'Word of the day')]], range: [['tiro', t('Diez tiros', 'Ten shots')], ['minas', t('Buscaminas', 'Minesweeper')]], ttd: [['subasta', t('Pujar por un anuncio', 'Bid for an ad')]], ey: [['grafo', t('Del texto al grafo', 'From text to graph')]], prosper: [['llamada', t('Coger el teléfono', 'Pick up the phone')]], lab: [['carrera', t('Correr la carrera', 'Run the race')]] });

export function visita(V, { m, bot }) {
  const P = PARADAS(), J = JUEGOS(); let i = -1, llegado = false, resta = 0, viva = true;
  const paso = el('small'), nombre = el('p'), txt = el('span', { class: 'cuenta' }), juegos = el('div', { class: 'fila', hidden: true }), bE = bot(t('Entrar aquí', 'Go inside'), () => V.entra(P[i][0])), bS = bot('', () => va(i + 1)), av = el('div', { class: 'avance', 'aria-hidden': 'true' }, P.map(() => el('i')));
  const caja = el('div', { class: 'v-mision', role: 'status' }, paso, nombre, txt, juegos, el('div', { class: 'fila' }, bE, bS, bot(t('Ir por libre', 'Explore freely'), () => { deja(); V.suelto(); })), av); m.append(caja); m.classList.add('en-historia');
  V.alPasar = (e, k) => { if (e === 'llega' && k === P[i]?.[0]) { llegado = true; resta = quieto() ? Infinity : 4.5; } if (e === 'cierra') resta = Math.max(resta, 3); };
  function va(n) {
    if (n >= P.length) return final(); i = n; llegado = false; const [k, a, b] = P[n]; if (V.modo !== 'dron') V.pon('dron');
    paso.textContent = t(`Parada ${n + 1} de ${P.length}`, `Stop ${n + 1} of ${P.length}`); nombre.textContent = a; txt.textContent = b; juegos.replaceChildren(...(J[k] || []).map(([j, x]) => bot(x, () => V.juego(j)))); bS.textContent = n === P.length - 1 ? t('Terminar', 'Finish') : t('Siguiente', 'Next'); [...av.children].forEach((e, j) => e.classList.toggle('ya', j <= n)); V.ir(k);
  }
  // al llegar espera un poco y sigue; si has entrado en un edificio o llevas tú el dron, espera a que pulses
  const reloj = setInterval(() => { if (!viva || !caja.isConnected) return clearInterval(reloj); if (i < 0) return; bE.hidden = !!V.sala || !V.salas.hay(P[i][0]); juegos.hidden = !llegado || !!V.sala || !J[P[i][0]]; if (llegado && !m.querySelector('.v-panel') && V.modo === 'dron' && !V.sala && !V.teclas.size && !document.hidden && (resta -= .2) <= 0) va(i + 1); }, 200);
  function deja() { if (!viva) return; viva = false; clearInterval(reloj); V.alPasar = null; V.guiada = false; caja.remove(); m.classList.remove('en-historia'); }
  function final() { deja(); V.di('Cristina', [t('Esa es la ciudad. Puedes escribirme, o bajar a la calle y entrar donde quieras.', 'That’s the city. You can write to me, or go down to street level and walk in anywhere.')], { foto: true, botones: [[t('Escríbeme', 'Write to me'), () => V.salir('post')], [t('Pasear a pie', 'Explore on foot'), () => V.pon('pie'), true]] }); }
  V.guiada = true; va(0); return { va, deja, get i() { return i; }, get viva() { return viva; } };
}
