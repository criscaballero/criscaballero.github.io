"""Versión sencilla: el mismo contenido de la página, en HTML normal, sin JavaScript, sin imágenes y sin la ciudad.
La llama generar.py, así que siempre dice lo mismo que la web."""
import re
from html import escape
from html.parser import HTMLParser

VACIAS = {'img', 'input', 'br', 'path', 'circle'}
class Nodo:
    def __init__(s, t, a=()): s.t, s.a, s.h = t, dict(a), []
    def clase(s, c): return c in (s.a.get('class') or '').split()
    def texto(s): return ''.join(x if isinstance(x, str) else x.texto() for x in s.h)
class Arbol(HTMLParser):
    def __init__(s, h): super().__init__(convert_charrefs=True); s.r = Nodo('r'); s.p = [s.r]; s.feed(h); assert len(s.p) == 1, 'etiqueta sin cerrar'
    def handle_starttag(s, t, a):
        n = Nodo(t, a); s.p[-1].h.append(n)
        if t not in VACIAS: s.p.append(n)
    def handle_startendtag(s, t, a): s.p[-1].h.append(Nodo(t, a))
    def handle_endtag(s, t):
        if t not in VACIAS: assert s.p[-1].t == t, (s.p[-1].t, t); s.p.pop()
    def handle_data(s, d): s.p[-1].h.append(d)

def fuera(n):   # lo que solo tiene sentido con la ciudad o con JavaScript
    return n.t in {'img', 'svg', 'button', 'form', 'input'} or any(k in n.a for k in ('data-demo', 'data-juego', 'data-abre', 'data-estanteria', 'data-solo-web')) or n.clase('prueba') or n.clase('video') or n.clase('nota') or n.a.get('id') in {'palabra', 'buscaminas', 'ciudad', 'inicio'}

def pinta(n, en, nivel=2):
    if isinstance(n, str): return escape(re.sub(r'\s+', ' ', n), quote=False)
    if fuera(n): return ''
    dentro = lambda: ''.join(pinta(x, en) for x in n.h)
    if n.t == 'details':   # las asignaturas, en una línea por bloque
        tit = next(x for x in n.h if not isinstance(x, str) and x.t == 'summary'); L = [x.texto().strip() for u in n.h if not isinstance(u, str) and u.t == 'ul' for x in u.h if not isinstance(x, str)]
        return f'<p><b>{escape(tit.h[0].strip())}:</b> {escape(", ".join(L), quote=False)}.</p>\n'
    if n.t == 'dl' and n.clase('cifras'): return '<ul>' + ''.join(f'<li>{x.h[1].texto()} {x.h[0].texto()}</li>' for x in n.h if not isinstance(x, str)) + '</ul>\n'
    if n.t == 'a':
        h = n.a['href']
        if n.clase('informe'): return f'<p><a href="{h}">{busca(n, lambda x: x.t == "span").texto()}</a></p>\n'
        if n.clase('gh'): return f' <a href="{h}">{"code" if en else "código"}</a>'
        return f'<a href="{escape(h)}"' + (f' lang="{n.a["lang"]}"' if en and n.a.get('lang') else '') + f'>{dentro().strip()}</a>'
    if n.t == 'span': return '' if n.clase('gh') else ' · ' + dentro()
    if n.t in {'article', 'div', 'header', 'section'}:
        if n.t == 'div' and any(not isinstance(x, str) and x.t in {'dt', 'dd'} for x in n.h): return dentro()
        i = n.a.get('id'); c = dentro().strip(); return (f'<{"section" if n.t in {"section", "article"} else "div"}' + (f' id="{i}"' if i else '') + f'>{c}</{"section" if n.t in {"section", "article"} else "div"}>\n') if c else ''
    if n.t == 'h2' and n.texto() in {'Biblioteca', 'Library'}: return ''   # el apartado ya se llama Artículos
    if n.t in {'h2', 'h3'}: return f'<{"h3" if n.t == "h2" else "h4"}>{dentro().strip()}</{"h3" if n.t == "h2" else "h4"}>'
    c = dentro().strip(); return f'<{n.t}>{c}</{n.t}>\n' if n.t in {'p', 'ul', 'ol', 'li', 'dl', 'dt', 'dd'} and c else f'<{n.t}>{c}</{n.t}>' if c else ''

def busca(n, f):
    for x in n.h:
        if isinstance(x, str): continue
        if f(x): return x
        r = busca(x, f)
        if r: return r

CSS = 'body{max-width:44rem;margin:0 auto;padding:2rem 1.25rem 4rem;font:1rem/1.55 system-ui,sans-serif;color:#1a1d2e;background:#fff}h1{font-size:2rem;line-height:1.15;margin:0 0 .4rem}h2{font-size:1.45rem;margin:2.6rem 0 .8rem;padding-bottom:.3rem;border-bottom:2px solid #1a1d2e}h3{display:inline-block;font-size:1.15rem;margin:1.6rem .4rem 0 0}h4{font-size:1rem;margin:1rem 0 .2rem}p{margin:.4rem 0}ul,ol{margin:.4rem 0;padding-left:1.3rem}li{margin:.2rem 0}dl{margin:.4rem 0}dt{font-weight:700;margin-top:.4rem}dd{margin:0}a{color:#1c3fa8}nav a{margin-right:1rem}@media print{nav{display:none}body{padding:0;max-width:none;font-size:10pt}h2{margin-top:1.2rem}h3,h4{break-after:avoid}}'

def sencilla(html, en):
    t = lambda a, b: b if en else a
    r = Arbol(re.search(r'<main.*</main>', html, re.S)[0]).r; ident = lambda i: busca(r, lambda x: x.a.get('id') == i); P = lambda *I: ''.join(pinta(ident(i), en) for i in I)
    arriba = ident('inicio'); lema, busco = (pinta(busca(arriba, lambda x: x.clase(c)), en) for c in ('lema', 'busco')); pila = busca(ident('encaje'), lambda x: x.clase('pila'))
    B = 'https://criscaballero.github.io'; u = '/en/cv/' if en else '/cv/'; web = '/en/' if en else '/'; pdf = '/cv-en.pdf' if en else '/cv-es.pdf'
    S = [('experiencia', t('Experiencia', 'Experience'), P('prosper', 'ttd', 'ey')), ('hackatones', t('Hackatones', 'Hackathons'), P('arena')), ('proyectos', t('Proyectos', 'Projects'), P('lab')), ('estudios', t('Estudios', 'Education'), P('uc3m')), ('articulos', t('Artículos', 'Articles'), P('biblioteca')), ('tecnologias', t('Con qué trabajo', 'What I work with'), pinta(pila, en)), ('deporte', t('Deporte', 'Sport'), P('range'))]
    cuerpo = '\n'.join(f'<section>\n<h2 id="{i}">{n}</h2>\n{c}</section>' for i, n, c in S); titulo = 'Cristina Caballero Rivas · CV'
    h = f'''<!doctype html>
<html lang="{t('es', 'en')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{t('CV completo de Cristina Caballero Rivas en una página sencilla: experiencia, hackatones, proyectos y estudios.', "Cristina Caballero Rivas's full CV on one simple page: experience, hackathons, projects and education.")}">
<link rel="canonical" href="{B}{u}">
<link rel="alternate" hreflang="es" href="{B}/cv/">
<link rel="alternate" hreflang="en" href="{B}/en/cv/">
<link rel="icon" href="/assets/icono.svg" type="image/svg+xml">
<style>{CSS}</style>
</head>
<body>
<nav><a href="{web}">{t('Ver la web en 3D', 'See the 3D website')}</a><a href="{pdf}">{t('CV en PDF', 'CV (PDF)')}</a><a href="{t('/en/cv/', '/cv/')}" hreflang="{t('en', 'es')}" lang="{t('en', 'es')}">{t('English', 'Español')}</a></nav>
<header>
<h1>Cristina Caballero Rivas</h1>
{lema}{busco}<p><a href="mailto:cristina.caballero.rivas@gmail.com">cristina.caballero.rivas@gmail.com</a> · <a href="https://linkedin.com/in/cristina-caballero-rivas">LinkedIn</a> · <a href="https://github.com/criscaballero">GitHub</a></p>
</header>
<main>
{cuerpo}
</main>
</body>
</html>
'''
    ids = set(re.findall(r'id="([^"]+)"', h)); return re.sub(r'<a href="#([^"]+)">(.*?)</a>', lambda m: m[0] if m[1] in ids else m[2], h)
