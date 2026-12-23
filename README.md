# criscaballero.github.io

Web personal de Cristina Caballero Rivas: [criscaballero.github.io](https://criscaballero.github.io/) ([in English](https://criscaballero.github.io/en/)).

El CV es HTML normal. Detrás hay una ciudad en miniatura que se recorre al hacer scroll o pilotando un dron. Si el equipo no tiene gráficos 3D, la página enseña fotografías de cada parada.

## Cómo está hecha

| Carpeta | Contenido |
| --- | --- |
| `index.html`, `en/index.html` | Páginas generadas. No se editan a mano. |
| `tools/web/` | Plantilla bilingüe (`[[español||inglés]]`) y su generador. |
| `css/`, `js/` | Estilos y módulos, sin compilación. three.js va incluido en `js/vendor/`. |
| `tools/mundo/` | La ciudad en Python con Blender (`bpy`): piezas, materiales, luz y exportación. |
| `assets/mundo/` | Modelo comprimido, texturas y luz precalculada de día, al atardecer y de noche. |
| `assets/fotos/` | Fotografías fijas de la ciudad. |
| `pixel/` | La versión anterior de la web, un juego en pixel art. |

## Cambiar un texto

Edita `tools/web/pagina.html` y regenera las dos páginas:

```bash
python3 tools/web/generar.py
```

Para verla en local:

```bash
python3 -m http.server 8123
```

Con `?3d=1` se fuerza el 3D y con `?3d=0` se ven las fotografías.

## Cambiar la ciudad

Hace falta Python 3.11 con `bpy`, `numpy`, `pillow`, `shapely` y `fonttools`. Cada script de `tools/mundo/` explica su uso en la cabecera. El orden es `texturas.py`, `montar.py`, `hornear.py` (varios minutos por cada hora del día), `exportar.py`, `empaquetar.sh` y `estampas.js`.

Los tipos de letra y three.js conservan sus licencias en `assets/fuentes/` y `js/vendor/`.
