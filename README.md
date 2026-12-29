# criscaballero.github.io

Web personal de Cristina Caballero Rivas: [criscaballero.github.io](https://criscaballero.github.io/) ([in English](https://criscaballero.github.io/en/)).

El CV es HTML normal. Detrás hay una ciudad en miniatura que se recorre al hacer scroll, a pie, en coche o con un dron. Si el equipo no tiene gráficos 3D, la página enseña fotografías de cada parada.

## Cómo está hecha

| Carpeta | Contenido |
| --- | --- |
| `index.html`, `en/index.html` | Páginas generadas. No se editan a mano. |
| `bidatia/` | Informe de resultados de BiDATiA, con datos sintéticos (español e inglés). |
| `tools/web/` | Plantilla bilingüe (`[[español||inglés]]`) y su generador. `anterior.html` es la versión sencilla, con el diseño de la web anterior (`cv/` y `en/cv/`). `voz.py` graba la voz de la llamada de Prosper AI (`assets/voz/`). |
| `css/`, `js/` | Estilos y módulos, sin compilación. three.js va incluido en `js/vendor/`. |
| `tools/mundo/` | La ciudad en Python con Blender (`bpy`): piezas, materiales, luz y exportación. |
| `assets/mundo/` | Modelo de la ciudad y de las salas (`salas/`), personas, texturas, mapa de paso y luz precalculada de día, al atardecer y de noche. |
| `lecturas.json` | Los artículos recomendados de la biblioteca. |
| `assets/fotos/` | Fotografías fijas de la ciudad y, en `portadas/`, la portada de cada proyecto. |
| `pixel/` | La versión anterior de la web, un juego en pixel art. |

## Añadir una lectura a la biblioteca

Añade una entrada a `lecturas.json`. No hay que regenerar nada:

```json
[
  {
    "titulo": "Título del artículo",
    "url": "https://ejemplo.com/articulo",
    "autor": "Autor o medio",
    "nota": "Por qué me gustó, en una frase.",
    "nota_en": "Why I liked it, in one sentence.",
    "idioma": "es"
  }
]
```

Solo son obligatorios `titulo` y `url`.

## Cambiar un texto

Edita `tools/web/pagina.html` y regenera las páginas, incluida la versión sencilla:

```bash
python3 tools/web/generar.py
```

Para verla en local:

```bash
python3 -m http.server 8123
```

Con `?3d=1` se fuerza el 3D y con `?3d=0` se ven las fotografías.

## El paseo

| Archivo | Contenido |
| --- | --- |
| `js/explorar.js` | Modos a pie, coche y dron, cámara, mandos y paneles. |
| `js/terreno.js` | Suelo, choques y rutas, a partir de `assets/mundo/paso.png`. |
| `js/personajes.js`, `js/coche.js` | El personaje, el perro y el coche. |
| `js/historia.js` | La historia guiada: siete capítulos con misiones. |
| `js/salas.js`, `js/pantallas.js` | El interior de cada edificio, sus objetos y lo que se ve en carteles y pantallas. |
| `js/gente.js` | La gente de la ciudad y sus animaciones. |
| `js/mahjong.js`, `js/carrera.js`, `js/empresas.js` | Mahjong, estrategia de carrera y las demos de lo que hace cada empresa. |
| `js/cosas.js` | Todo lo que se puede usar: columpios, noria, globo, pelotas, faro... |

Las direcciones `#historia`, `#pasear`, `#conducir` y `#volar` abren cada modo.

## El museo (prototipo)

`tools/museo/` es una propuesta para cambiar la ciudad por un museo con seis salas, cada una a la manera de un artista. Todavía no forma parte de la web.

| Archivo | Contenido |
| --- | --- |
| `plano.json` | Medidas de las salas, puertas, luces y sitio de cada obra. |
| `obras.js` | Los textos. |
| `museo.js`, `index.html` | El visor: paseo, fichas, plano e índice. |
| `edificio.py`, `acabados.py` | Levantan el edificio, calculan la luz con Blender (`bpy` 4.5) y guardan las texturas en `edificio/`. |
| `taller.js`, `pintar.cjs` | Pintan las obras: `node tools/museo/pintar.cjs [clave…]`. |

Al mover una obra o una pared hay que volver a calcular la luz:

```bash
python tools/museo/edificio.py trabajo 44 1536 nave estudios singapur experiencia hackatones proyectos fuera
python tools/museo/acabados.py trabajo
```

## Añadir fotos del equipo en los hackatones

Copia las fotos a `assets/fotos/equipo/` y apúntalas en la lista `FOTOS` de `js/pantallas.js`. Aparecen en la pared del pabellón.

## Cambiar la ciudad

Hace falta Python 3.11 con `bpy`, `numpy`, `pillow`, `shapely` y `fonttools`. Cada script de `tools/mundo/` explica su uso en la cabecera. El orden es `texturas.py`, `montar.py`, `hornear.py` (varios minutos por cada hora del día), `exportar.py`, `empaquetar.sh` y `estampas.js`. `interiores.py` modela y hornea cada sala, `gente.py` y `gente_junta.py` preparan las personas a partir de Microsoft Rocketbox, y `portadas.py` traza las portadas.

Los tipos de letra, three.js y las personas (Microsoft Rocketbox) conservan sus licencias en `assets/fuentes/`, `js/vendor/` y `assets/mundo/LICENSE-rocketbox.txt`.
