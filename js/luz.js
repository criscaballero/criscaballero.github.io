// Luz, cielo y agua de la ciudad. La iluminación de lo estático viene calculada de antemano
// (lightmaps); aquí se mezclan las tres horas y se ilumina lo que se mueve con la misma luz.
import * as THREE from 'three';

const v = (x, y, z) => new THREE.Vector3(x, y, z);
const c = h => { const k = new THREE.Color(h); return v(k.r, k.g, k.b); };
const sol = (az, el) => { const a = az * Math.PI / 180, e = el * Math.PI / 180; return v(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)); };

export const HORAS = {
  dia: { sol: sol(222, 46), solCol: v(3.4, 3.16, 2.79), amb: v(.40, .46, .56), rebote: v(.30, .28, .24), cenit: v(.060, .200, .56), horiz: v(.50, .66, .84), horizSol: v(.86, .84, .78), halo: v(1.0, .92, .75), agua: v(.006, .062, .098), orilla: v(.035, .235, .255), exp: 1.18, contr: 0, sat: 1, dina: 1, noche: 0, bloom: .10, niebla: .00062, nubes: .75 },
  atardecer: { sol: sol(250, 9.5), solCol: v(4.2, 2.1, .92), amb: v(.30, .29, .36), rebote: v(.22, .17, .14), cenit: v(.060, .110, .34), horiz: v(.50, .30, .34), horizSol: v(1.7, .62, .17), halo: v(2.8, 1.2, .36), agua: v(.010, .036, .075), orilla: v(.07, .17, .20), exp: .80, contr: .75, sat: 1.8, dina: 1.6, noche: .5, bloom: .3, niebla: .0008, nubes: 1 },
  noche: { sol: sol(140, 38), solCol: v(.04, .052, .075), amb: v(.040, .056, .105), rebote: v(.03, .03, .035), cenit: v(.0055, .010, .032), horiz: v(.045, .062, .125), horizSol: v(.075, .085, .15), halo: v(.06, .07, .11), agua: v(.002, .009, .018), orilla: v(.008, .03, .04), exp: 1.12, contr: .55, sat: 1.3, dina: 1.7, noche: 1, bloom: .5, niebla: .0007, nubes: .35 },
};
// dentro de los edificios: luz de techo suave
HORAS.sala = { ...HORAS.dia, sol: v(-.3, .82, .48).normalize(), solCol: v(1.75, 1.66, 1.5), amb: v(.36, .36, .36), rebote: v(.22, .2, .18), exp: 1.02, bloom: .16, sat: .9, niebla: 0, dina: 1 };
const CLAVES = Object.keys(HORAS.dia);

export const U = { uT: { value: 0 }, uCerca: { value: 0 }, uMezcla: { value: 0 }, uMacro: { value: null }, uCostaTex: { value: null }, uAguaN: { value: null }, uReflejo: { value: null }, uReflejoM: { value: new THREE.Matrix4() }, uHayReflejo: { value: 0 }, uFaro: { value: v(0, 0, 0) } };
for (const k of CLAVES) { const x = HORAS.dia[k]; U['u_' + k] = { value: x.clone ? x.clone() : x }; }

export function mezclarHoras(a, b, k) {
  for (const n of CLAVES) { const A = HORAS[a][n], B = HORAS[b][n], u = U['u_' + n]; if (A.clone) u.value.copy(A).lerp(B, k); else u.value = A + (B - A) * k; }
  U.u_sol.value.normalize(); U.uMezcla.value = k;
}

export const GLSL_COMUN = /* glsl */`
uniform float uT, uMezcla, u_noche, u_niebla, u_nubes, u_contr, u_sat, u_dina;
uniform vec3 u_sol, u_solCol, u_amb, u_rebote, u_cenit, u_horiz, u_horizSol, u_halo;
uniform sampler2D uMacro;
float az(float n){ return fract(sin(n)*43758.5453); }
vec3 cieloBase(vec3 d){
  float h = max(d.y, 0.0); vec2 p = normalize(d.xz + 1e-5), q = normalize(u_sol.xz);
  float lado = pow(0.5 + 0.5*dot(p, q), 3.0);
  vec3 hz = mix(u_horiz, u_horizSol, lado * exp(-h*5.0));
  vec3 col = mix(hz, u_cenit, 1.0 - exp(-h*4.2));
  float s = max(dot(d, u_sol), 0.0);
  return col + u_halo*(0.10*pow(s, 5.0) + 0.28*pow(s, 48.0));
}
vec3 conNiebla(vec3 col, vec3 pos, vec3 cam){
  vec3 r = pos - cam; float d = length(r); vec3 n = r/d;
  float f = 1.0 - exp(-pow(d*u_niebla, 1.35)); f *= exp(-max(pos.y, 0.0)*0.004);
  return mix(col, cieloBase(vec3(n.x, 0.015, n.z)), clamp(f, 0.0, 1.0));
}`;

const luzPropia = /* glsl */`
  irradiance = irradianciaPropia(geometryNormal);
  #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
    radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * oclEsp;
  #endif
`;
const cabV = /* glsl */`varying vec3 vMundo;\n`;
const posV = /* glsl */`
#ifdef USE_INSTANCING
  vMundo = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
#else
  vMundo = (modelMatrix * vec4(transformed, 1.0)).xyz;
#endif
`;
function base(sh) {
  for (const k in U) sh.uniforms[k] = U[k];
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + cabV).replace('#include <project_vertex>', '#include <project_vertex>\n' + posV);
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + cabV + GLSL_COMUN + '\n//@propio')
    .replace('#include <opaque_fragment>', '#include <opaque_fragment>\n gl_FragColor.rgb = conNiebla(gl_FragColor.rgb, vMundo, cameraPosition);');
}

// ---------- superficies fijas con lightmap ----------
const PARAM = { ladrillo: [2, .9, 0], ladrillo_claro: [2, .9, 0], hormigon: [4, .85, 0], estuco: [4, .92, 0], asfalto: [6, .82, 0], acera: [3, .8, 0], plaza: [4, .74, 0], cesped: [6, .95, 0], tierra: [5, .97, 0], arena: [5, .97, 0], grava: [3, .97, 0], teja: [2, .8, 0], madera: [2, .8, 0], chapa: [2, .45, .35], piedra: [3, .9, 0], pintura: [0, .5, 0], metal: [0, .34, .85], vidrio: [0, .05, .62], vidrio_luz: [0, .06, .45], toldo: [0, .95, 0] };
export function matFijo(nombre, atlas, luces, tex) {
  const [t, rug, met] = PARAM[nombre] || [0, .8, 0];
  const m = new THREE.MeshStandardMaterial({ roughness: rug, metalness: met, vertexColors: true });
  if (t) { m.map = tex(nombre); m.normalMap = tex((nombre === 'ladrillo_claro' ? 'ladrillo' : nombre) + '_n', true); m.normalScale.set(.9, .9); }
  m.lightMap = luces[atlas].a.value || luces.vacio;
  const suelo = atlas === 'suelo', luzV = nombre === 'vidrio_luz', vid = nombre.startsWith('vidrio');
  if (luzV) { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -6; }
  m.onBeforeCompile = sh => {
    base(sh); sh.uniforms.uLuzA = luces[atlas].a; sh.uniforms.uLuzB = luces[atlas].b;
    sh.fragmentShader = sh.fragmentShader.replace('//@propio', /* glsl */`
      uniform sampler2D uLuzA, uLuzB; vec3 luzLM; float oclEsp;
      ${vid ? 'varying vec2 vUvV;' : ''}
      vec3 irradianciaPropia(vec3 n){ return luzLM * PI; }`)
      .replace('#include <color_fragment>', /* glsl */`
        vec3 tinte = vColor.rgb * vColor.rgb; vec3 brillo = vec3(0.0);
        ${luzV ? /* glsl */`
          float verde = step(1.5, vUvV.x); diffuseColor.rgb = mix(vec3(.045,.060,.075), vec3(.08,.20,.21), verde);
          vec2 q = fract(vUvV); float r1 = az(floor(tinte.r*251.0) + floor(vMundo.y*0.31)*7.0 + floor((vMundo.x + vMundo.z)*0.6));
          float techo = smoothstep(0.0, 1.0, q.y); float encendida = step(0.16, r1);
          brillo = tinte * mix(vec3(1.0, 0.70, 0.38), vec3(0.92, 0.95, 1.0), step(0.86, fract(r1*7.31))) * (0.20 + 0.95*techo*techo) * (0.55 + 0.6*r1) * encendida * (1.55*sin(u_noche*1.5708) + 0.035);
        ` : `diffuseColor.rgb *= tinte;`}
        ${suelo ? /* glsl */`float mac = texture2D(uMacro, vMundo.xz*0.0105).r; diffuseColor.rgb *= 0.80 + 0.36*mac;` : ''}
        ${nombre === 'cesped' ? /* glsl */`diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * texture2D(map, vMapUv*0.23).g * 3.1, 0.55);` : ''}`)
      .replace('#include <lights_fragment_maps>', /* glsl */`
        vec3 la = texture2D(uLuzA, vLightMapUv).rgb, lb = texture2D(uLuzB, vLightMapUv).rgb;
        luzLM = mix(la*la, lb*lb, uMezcla) * 4.0; float lx = dot(luzLM, vec3(0.25, 0.6, 0.15)); luzLM = max(vec3(0.0), mix(vec3(lx), luzLM, u_sat)) * pow(max(lx, 0.004) / 0.36, u_contr);
        oclEsp = clamp(dot(luzLM, vec3(0.333)) / (0.55*max(dot(u_amb, vec3(0.333)), 0.02)), ${vid ? '0.55' : '0.0'}, 1.0);
        ${luzPropia}`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += brillo;');
    if (vid) sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n varying vec2 vUvV;').replace('#include <uv_vertex>', '#include <uv_vertex>\n vUvV = uv;');
  };
  m.customProgramCacheKey = () => 'fijo' + nombre + suelo;
  return m;
}

// ---------- utilería: el UV guarda rugosidad, metal, si se tiñe y cuánto brilla ----------
// luz: 'uv' (por vértice, detalle fijo), 'inst' (por instancia) o 'libre' (al sol)
export function matUtil(luz, extra = '') {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, side: extra === 'doble' ? THREE.DoubleSide : THREE.FrontSide });
  if (extra === 'sitio') m.userData.sitio = { value: new THREE.Vector4(1, 1, 1, .15) };  // sol de día, sol de tarde, cielo abierto y farolas cercanas
  m.onBeforeCompile = sh => {
    base(sh); if (extra === 'sitio') sh.uniforms.uSitio = m.userData.sitio;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', /* glsl */`#include <common>
      varying vec2 vCod; varying vec4 vLuz; uniform float uT; ${extra === 'sitio' ? 'uniform vec4 uSitio;' : ''}
      ${luz === 'inst' ? 'attribute vec4 aLuz; attribute vec3 aTinte; varying vec3 vTinte;' : ''}
      ${luz === 'uv' ? 'attribute vec2 uv1; attribute vec2 uv2;' : ''}`)
      .replace('#include <begin_vertex>', /* glsl */`#include <begin_vertex>
        vCod = uv; vLuz = ${luz === 'inst' ? 'aLuz' : luz === 'uv' ? 'vec4(uv1, uv2)' : extra === 'sitio' ? 'uSitio' : 'vec4(1.0, 1.0, 1.0, 0.15)'}; ${luz === 'inst' ? 'vTinte = aTinte;' : ''}
        ${extra === 'anda' ? /* glsl */`{ float f = instanceMatrix[3][0]*3.1 + instanceMatrix[3][2]*2.3; float s = sin(uT*7.0 + f); if (position.y < 0.86 || abs(position.x) > 0.175) transformed.z *= s; transformed.y += abs(s)*0.03; }` : ''}
        ${extra === 'flota' ? /* glsl */`{ float f = instanceMatrix[3][0]*0.7 + instanceMatrix[3][2]; float a = sin(uT*0.9 + f)*0.035, b = sin(uT*0.7 + f*1.7)*0.02; transformed.z += transformed.y*a; transformed.x += transformed.y*b; transformed.y += sin(uT*0.8 + f)*0.10; }` : ''}
        ${extra === 'ala' ? /* glsl */`{ float f = instanceMatrix[3][0]*0.4; transformed.y += abs(position.z)*sin(uT*6.5 + f)*0.55*(0.6 + 0.4*sin(uT*0.7 + f)); }` : ''}`);
    sh.fragmentShader = sh.fragmentShader.replace('//@propio', /* glsl */`
      varying vec2 vCod; varying vec4 vLuz; ${luz === 'inst' ? 'varying vec3 vTinte; uniform float uCerca;' : ''} float oclEsp;
      vec3 irradianciaPropia(vec3 nv){ vec3 n = inverseTransformDirection(nv, viewMatrix); float d = max(dot(n, u_sol), 0.0);
        float vis = mix(vLuz.x, vLuz.y, smoothstep(0.0, 0.5, u_noche)); vis = mix(vis, 1.0, smoothstep(0.7, 1.0, u_noche));
        oclEsp = vLuz.z; return u_dina*(u_solCol*d*vis + PI*vLuz.z*mix(u_rebote, u_amb, 0.5 + 0.5*n.y) + vec3(1.0,.66,.34)*vLuz.w*u_noche*2.6); }`)
      .replace('#include <color_fragment>', /* glsl */`
        vec3 tinte = vColor.rgb * vColor.rgb; diffuseColor.rgb *= tinte; ${luz === 'inst' ? 'if (vCod.x > 1.5) diffuseColor.rgb *= vTinte; { float dc = distance(cameraPosition, vMundo), lc = uCerca*0.72; if (dc < lc && fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) > smoothstep(lc*0.4, lc, dc)) discard; }' : ''}
        float cat = floor(vCod.y*0.5 + 0.02); vec3 brillo = vec3(0.0);
        if (cat > 3.5) brillo = tinte*(0.6 + 7.0*u_noche); else if (cat > 2.5) brillo = tinte*u_noche*(2.6 + 1.6*sin(uT*0.6 + vMundo.y*0.35)); else if (cat > 1.5) brillo = tinte*(0.55 + 1.9*u_noche); else if (cat > 0.5) brillo = tinte*u_noche*7.0;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vCod.x > 1.5 ? vCod.x - 2.0 : vCod.x;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = clamp(vCod.y - 2.0*cat, 0.0, 1.0);')
      .replace('#include <lights_fragment_maps>', luzPropia)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += brillo;');
  };
  m.customProgramCacheKey = () => 'util' + luz + extra;
  return m;
}

// ---------- personas: malla con esqueleto; las matrices de los huesos van en una textura (3 téxeles por hueso, una fila por cuadro) ----------
// varios: muchas a la vez, cada una con su animación (aAnim = fila inicial, cuadros, cuadros por segundo, fase)
export function matGente(mapa, huesos, { varios = false, normales = null, pesos = 4, doble = false } = {}) {
  const m = new THREE.MeshStandardMaterial({ map: mapa, normalMap: normales, roughness: .72, metalness: 0, alphaTest: .42, side: doble ? THREE.DoubleSide : THREE.FrontSide }); m.userData.huesos = { value: huesos }; if (!varios) m.userData.sitio = { value: new THREE.Vector4(1, 1, 1, .15) };
  m.onBeforeCompile = sh => {
    base(sh); sh.uniforms.uHuesos = m.userData.huesos; if (!varios) sh.uniforms.uSitio = m.userData.sitio;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', /* glsl */`#include <common>
      uniform highp sampler2D uHuesos; attribute vec4 aSi, aSw; varying vec4 vLuz; ${varios ? 'attribute vec4 aLuz, aAnim; uniform float uT;' : 'uniform vec4 uSitio;'}`)
      .replace('#include <beginnormal_vertex>', /* glsl */`
        vec4 h0 = vec4(0.0), h1 = vec4(0.0), h2 = vec4(0.0);
        { ${varios ? 'float cq = mod(uT*aAnim.z + aAnim.w, aAnim.y), cc = floor(cq); int f0 = int(aAnim.x + cc + 0.5), f1 = int(aAnim.x + mod(cc + 1.0, aAnim.y) + 0.5); float kf = cq - cc;' : 'const int f0 = 0;'}
          for (int i = 0; i < ${pesos}; i++) { float p = aSw[i]; if (p <= 0.0) continue; int b = int(aSi[i] + 0.5)*3;
            ${varios ? 'h0 += p*mix(texelFetch(uHuesos, ivec2(b, f0), 0), texelFetch(uHuesos, ivec2(b, f1), 0), kf); h1 += p*mix(texelFetch(uHuesos, ivec2(b + 1, f0), 0), texelFetch(uHuesos, ivec2(b + 1, f1), 0), kf); h2 += p*mix(texelFetch(uHuesos, ivec2(b + 2, f0), 0), texelFetch(uHuesos, ivec2(b + 2, f1), 0), kf);'
      : 'h0 += p*texelFetch(uHuesos, ivec2(b, f0), 0); h1 += p*texelFetch(uHuesos, ivec2(b + 1, f0), 0); h2 += p*texelFetch(uHuesos, ivec2(b + 2, f0), 0);'} }
          float su = ${['', 'aSw.x', 'aSw.x + aSw.y', 'aSw.x + aSw.y + aSw.z', 'aSw.x + aSw.y + aSw.z + aSw.w'][pesos]}; su = max(su, 0.01); h0 /= su; h1 /= su; h2 /= su; }
        vec3 objectNormal = vec3(dot(h0.xyz, normal), dot(h1.xyz, normal), dot(h2.xyz, normal)); { float ln = length(objectNormal); objectNormal = ln > 0.05 ? objectNormal/ln : vec3(0.0, 1.0, 0.0); }`)
      .replace('#include <begin_vertex>', 'vec4 p4 = vec4(position, 1.0); vec3 transformed = vec3(dot(h0, p4), dot(h1, p4), dot(h2, p4)); vLuz = ' + (varios ? 'aLuz' : 'uSitio') + ';');
    sh.fragmentShader = sh.fragmentShader.replace('//@propio', /* glsl */`
      varying vec4 vLuz; uniform float uCerca; float oclEsp;
      vec3 irradianciaPropia(vec3 nv){ vec3 n = inverseTransformDirection(nv, viewMatrix); float d = max((dot(n, u_sol) + 0.18)/1.18, 0.0);
        float vis = mix(vLuz.x, vLuz.y, smoothstep(0.0, 0.5, u_noche)); vis = mix(vis, 1.0, smoothstep(0.7, 1.0, u_noche)); oclEsp = vLuz.z*0.55;
        return u_dina*(u_solCol*d*vis*0.92 + PI*vLuz.z*mix(u_rebote, u_amb, 0.5 + 0.5*n.y)*1.08 + vec3(1.0,.72,.46)*vLuz.w*u_noche*2.6); }`)
      .replace('#include <map_fragment>', /* glsl */`#include <map_fragment>
        ${varios ? '{ float dc = distance(cameraPosition, vMundo), lc = uCerca*0.72; if (dc < lc && fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) > smoothstep(lc*0.4, lc, dc)) discard; }' : ''}`)
      .replace('#include <lights_fragment_maps>', luzPropia);
  };
  m.customProgramCacheKey = () => 'gente' + varios + pesos + !!normales + doble; return m;
}

// ---------- follaje ----------
export function matHoja(tex) {
  const m = new THREE.MeshStandardMaterial({ map: tex, vertexColors: true, alphaTest: .42, side: THREE.DoubleSide, roughness: .8, metalness: 0 });
  m.onBeforeCompile = sh => {
    base(sh);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n attribute vec4 aLuz; varying vec4 vLuz; uniform float uT;')
      .replace('#include <begin_vertex>', /* glsl */`#include <begin_vertex>
        vLuz = aLuz; { float f = instanceMatrix[3][0]*0.35 + instanceMatrix[3][2]*0.5; float k = max(0.0, position.y - 1.0)*0.012; transformed.x += k*(sin(uT*1.1 + f) + 0.5*sin(uT*2.7 + position.z*2.0 + f)); transformed.z += k*0.7*sin(uT*1.4 + f*1.3 + position.x*1.5); }`);
    sh.fragmentShader = sh.fragmentShader.replace('//@propio', /* glsl */`
      varying vec4 vLuz; uniform float uCerca; float oclEsp;
      vec3 irradianciaPropia(vec3 nv){ vec3 n = inverseTransformDirection(nv, viewMatrix); float d = dot(n, u_sol);
        float vis = mix(vLuz.x, vLuz.y, smoothstep(0.0, 0.5, u_noche)); vis = mix(vis, 1.0, smoothstep(0.7, 1.0, u_noche)); oclEsp = 0.0;
        vec3 vista = normalize(cameraPosition - vMundo); float tras = pow(max(dot(-vista, u_sol), 0.0), 3.0);
        return u_dina*1.12*(u_solCol*vis*(max(d, 0.0)*0.8 + 0.22*max(0.0, 0.5 - 0.5*d) + 0.5*tras) + PI*vLuz.z*mix(u_rebote, u_amb, 0.5 + 0.5*n.y)*0.95 + vec3(1.0,.7,.38)*vLuz.w*u_noche*1.9); }`)
      .replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb*vColor.rgb; { float dc = distance(cameraPosition, vMundo), lc = uCerca*1.0; if (dc < lc && fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) > smoothstep(lc*0.4, lc, dc)) discard; }')
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal; float faceDirection = 1.0;')
      .replace('#include <lights_fragment_maps>', luzPropia);
  };
  m.customProgramCacheKey = () => 'hoja';
  return m;
}

// ---------- cielo ----------
export function crearCielo() {
  const m = new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, depthWrite: false, fog: false, vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix*mat4(mat3(viewMatrix))*vec4(position, 1.0); gl_Position = p.xyww; }', fragmentShader: GLSL_COMUN + /* glsl */`
    varying vec3 vD;
    float cresta(float a){ float s = 0.0; s += sin(a*3.0 + 1.3)*0.5 + sin(a*7.0 + 0.4)*0.28 + sin(a*17.0)*0.12 + sin(a*39.0 + 2.0)*0.05 + sin(a*83.0)*0.02; return s; }
    void main(){
      vec3 d = normalize(vD); vec3 col = cieloBase(d);
      if (d.y > 0.0){
        vec2 p = d.xz/(d.y + 0.16); float n = texture2D(uMacro, p*0.055 + vec2(uT*0.00045, 0.0)).r*0.62 + texture2D(uMacro, p*0.17 + vec2(uT*0.0009, 0.3)).r*0.38;
        float nb = smoothstep(0.50, 0.80, n)*smoothstep(0.02, 0.16, d.y)*u_nubes; float s = max(dot(d, u_sol), 0.0);
        vec3 cn = mix(u_amb*1.55, u_solCol*0.36, 0.45 + 0.4*pow(s, 3.0)) + u_halo*pow(s, 12.0)*0.35; col = mix(col, cn, nb*0.72);
        float e = smoothstep(0.75, 1.0, u_noche); if (e > 0.0){ vec3 g = floor(d*230.0); float r = az(dot(g, vec3(1.0, 57.0, 113.0))); float t = smoothstep(0.9965, 1.0, r); col += e*(1.0 - nb)*t*smoothstep(0.03, 0.35, d.y)*(0.55 + 0.45*sin(uT*2.0 + r*900.0))*vec3(0.8, 0.88, 1.0); }
        col += u_solCol*smoothstep(0.99985, 0.99997, dot(d, u_sol))*(1.0 - nb)*mix(14.0, 26.0, step(0.9, u_noche));
      }
      float a = atan(d.x, -d.z); float h1 = 0.030 + 0.020*cresta(a), h2 = 0.016 + 0.011*cresta(a*1.7 + 4.0); float mar = smoothstep(-0.2, 0.5, cos(a*1.0 + 0.3));
      vec3 lejos = cieloBase(vec3(d.x, 0.02, d.z)); float bru = 0.45*exp(-max(d.y, 0.0)*95.0); vec3 m1 = mix(u_cenit*0.75 + u_amb*0.14, lejos, 0.62), m2 = mix(u_cenit*0.5 + u_amb*0.10, lejos, 0.42);
      col = mix(col, mix(m1, lejos, bru), mar*smoothstep(h1 + 0.0012, h1 - 0.0012, d.y)); col = mix(col, mix(m2, lejos, bru), mar*smoothstep(h2 + 0.001, h2 - 0.001, d.y));
      if (d.y < 0.0) col = lejos;
      gl_FragColor = vec4(col, 1.0);
    }` });
  const s = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), m); s.frustumCulled = false; s.renderOrder = 5; return s;
}

// ---------- agua ----------
export const NIVEL = -2.1;
export function crearAgua() {
  const g = new THREE.PlaneGeometry(6000, 6000, 1, 1); g.rotateX(-Math.PI / 2);
  const m = new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec3 vP; varying vec4 vR; uniform mat4 uReflejoM; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vP = w.xyz; vR = uReflejoM*w; gl_Position = projectionMatrix*viewMatrix*w; }', fragmentShader: GLSL_COMUN + /* glsl */`
    varying vec3 vP; varying vec4 vR; uniform sampler2D uAguaN, uCostaTex, uReflejo; uniform float uHayReflejo; uniform vec3 u_agua, u_orilla, uFaro;
    void main(){
      vec3 r = vP - cameraPosition; float dist = length(r); vec3 V = -r/dist; vec2 p = vP.xz;
      vec2 n1 = texture2D(uAguaN, p*0.034 + vec2(0.012, 0.018)*uT*0.55).xy - 0.5, n2 = texture2D(uAguaN, p*0.095 - vec2(0.021, 0.011)*uT*0.6).xy - 0.5, n3 = texture2D(uAguaN, p*0.0068 + vec2(0.003, -0.002)*uT).xy - 0.5;
      float f = 1.0/(1.0 + dist*0.0045); vec2 n = (n1*1.0 + n2*0.7*f + n3*0.9)*(0.34*f + 0.05);
      vec3 N = normalize(vec3(n.x, 1.0, n.y));
      vec2 cu = vec2((p.x + 350.0)/700.0, 1.0 - (p.y + 350.0)/700.0); float dentro = step(0.0, cu.x)*step(cu.x, 1.0)*step(0.0, cu.y)*step(cu.y, 1.0);
      float ds = mix(60.0, pow(texture2D(uCostaTex, cu).r, 2.0)*60.0, dentro);
      float F = 0.02 + 0.98*pow(1.0 - max(dot(N, V), 0.0), 5.0); float lejos = smoothstep(60.0, 700.0, dist); F *= mix(1.0, 0.58, lejos); vec3 R = reflect(-V, N); R.y = abs(R.y) + 0.02 + 0.16*lejos; R = normalize(R);
      vec3 refl = cieloBase(R); float nb = smoothstep(0.5, 0.8, texture2D(uMacro, R.xz/(R.y + 0.16)*0.055).r)*smoothstep(0.02, 0.16, R.y)*u_nubes; refl = mix(refl, u_amb*1.3 + u_solCol*0.13, nb*0.55);
      if (uHayReflejo > 0.5){ vec2 q = vR.xy/vR.w; q += n*vec2(0.16, 0.42)*(0.4 + 0.6*f); vec4 t = texture2D(uReflejo, clamp(q, 0.001, 0.999)); refl = mix(refl, t.rgb, t.a); }
      vec3 fondo = mix(u_agua, u_orilla, exp(-ds*0.20)*0.85);
      vec3 col = mix(fondo, refl, F);
      vec3 H = normalize(V + u_sol); float br = pow(max(dot(normalize(vec3(n.x*1.7, 1.0, n.y*1.7)), H), 0.0), 420.0); col += u_solCol*br*2.2*(1.0 - smoothstep(0.6, 1.0, u_noche)*0.6);
      float man = texture2D(uMacro, p*0.045 + vec2(0.004, -0.003)*uT).r, fino = texture2D(uMacro, p*0.19 - vec2(0.006, 0.004)*uT).r; float rom = 0.5 + 0.5*sin(ds*1.5 - uT*0.7 + man*9.0);
      float esp = smoothstep(2.4, 0.1, ds)*smoothstep(0.42, 0.72, fino*0.62 + rom*0.30 + man*0.12); col = mix(col, u_amb*1.5 + u_solCol*0.22, esp*0.72*dentro);
      gl_FragColor = vec4(conNiebla(col, vP, cameraPosition), 1.0);
    }` });
  const a = new THREE.Mesh(g, m); a.position.y = NIVEL; a.frustumCulled = false; a.renderOrder = 4; return a;
}
