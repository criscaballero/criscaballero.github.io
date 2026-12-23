#!/bin/bash
# Comprime el modelo y las texturas y los deja en assets/. Uso: ./empaquetar.sh <trabajo> <node_modules>
set -e
T=$1; NM=$2; A="$(cd "$(dirname "$0")/../.." && pwd)/assets/mundo"; mkdir -p "$A"
"$NM/.bin/gltfpack" -i "$T/mundo.glb" -o "$A/mundo.glb" -cc -kn -km -vp 16 -vn 8 -vc 8 -vtf -kv
cp "$T/alturas.png" "$T/costa.png" "$T/paso.png" "$T/mundo.json" "$A/"
q() { ffmpeg -v error -y -i "$1" ${4:+-vf scale=$4:$4:flags=lanczos} -c:v libwebp -quality "$3" -compression_level 6 "$2"; }
for n in ladrillo ladrillo_claro hormigon estuco asfalto acera plaza cesped tierra arena grava teja madera chapa piedra; do q "$T/tex/$n.png" "$A/$n.webp" 80; [ -f "$T/tex/${n}_n.png" ] && [ $n != ladrillo_claro ] && q "$T/tex/${n}_n.png" "$A/${n}_n.webp" 78 256; done
q "$T/tex/hojas.png" "$A/hojas.webp" 82 768; q "$T/tex/agua_n.png" "$A/agua_n.webp" 88; q "$T/tex/macro.png" "$A/macro.webp" 80 256
for h in dia atardecer noche; do for a in suelo edif; do [ -f "$T/luz_${a}_$h.png" ] && q "$T/luz_${a}_$h.png" "$A/luz_${a}_$h.webp" 84 && q "$T/luz_${a}_$h.png" "$A/luz_${a}_${h}_m.webp" 80 1024; done; done
du -ch "$A"/* | tail -1
