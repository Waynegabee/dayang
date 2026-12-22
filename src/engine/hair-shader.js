// Strand lighting for hair cards. Called by charMaterial for kind 'hair'; edits the three.js shader source in place.
// Cards carry volume normals (they follow the hairdo, not the card), so faces are never flipped; strands run along the card's v direction.
// Direct light: soft wrapped diffuse + two highlights shifted along the strand (Kajiya-Kay / Marschner style), each strand shifted a little by its roughness texel.
import { ShaderChunk } from 'three';
// cards sit millimetres apart: push the shadow lookup past the neighbouring card and let some light through, or the hair fills with black specks
const LOOP = ShaderChunk.lights_fragment_begin.replaceAll('getShadow(', 'hairShadow(');
const LIGHT = `
#include <lights_physical_pars_fragment>
vec3 hairT = vec3(0.,1.,0.), hairN = vec3(0.,0.,1.); float hairJ = 0., hairO = 1.;
void RE_Direct_Hair( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 cN, const in PhysicalMaterial m, inout ReflectedLight R ) {
  float nl = dot(mix(N, hairN, .6), L.direction), lumW = clamp(dot(m.diffuseColor, vec3(.3,.6,.1)) * 1.6, 0., 1.), w0 = mix(.25, .55, lumW), wrap = clamp((nl + w0) / (1. + w0), 0., 1.); wrap *= mix(wrap, 1., mix(.35, .7, lumW));
  float tl = dot(hairT, L.direction), kk = sqrt(max(0., 1. - tl*tl));
  vec3 alb = m.diffuseColor, H = normalize(L.direction + V); float lum = dot(alb, vec3(.3,.6,.1));
  R.directDiffuse += L.color * alb * RECIPROCAL_PI * wrap * mix(1., kk, .45) * hairO;
  vec3 T1 = normalize(hairT + N * (-.10 + hairJ)), T2 = normalize(hairT + N * (.16 + hairJ * 1.5));
  float a = dot(T1, H), b = dot(T2, H), s1 = pow(max(0., 1. - a*a), 90.), s2 = pow(max(0., 1. - b*b), 16.);
  float vis = smoothstep(-.15, .45, nl) * hairO * smoothstep(.0005, .004, lum), fr = .55 + .45 * pow(1. - clamp(dot(V, H), 0., 1.), 3.);
  vec3 tint = mix(vec3(.92,.96,1.), alb / max(max(alb.r, max(alb.g, alb.b)), .02), smoothstep(.015, .10, lum));
  R.directSpecular += L.color * vis * fr * (s1 * mix(vec3(1.), tint, .35) * (.055 + .05 * lum) + s2 * tint * (.018 + .16 * lum));
  float back = pow(clamp(dot(-V, L.direction), 0., 1.), 5.) * smoothstep(.5, -.4, nl); // light coming through thin hair from behind
  R.directDiffuse += L.color * tint * back * (.015 + .16 * lum) * hairO;
}
#define hairShadow(map, size, power, bias, radius, coord) mix(1., getShadow(map, size, power, (bias) - .0012, radius, coord), .82)
#undef RE_Direct
#define RE_Direct RE_Direct_Hair`;
const NORMAL = `
float faceDirection = 1.; vec3 normal = normalize(vNormal);
{ vec3 vv = normalize(vViewPosition); float f = dot(normal, vv); normal = normalize(normal + vv * max(0., .12 - f)); }
mat3 tbn = getTangentFrame(-vViewPosition, normal, vNormalMapUv);
hairT = normalize(tbn[1] - normal * dot(tbn[1], normal));
vec3 nonPerturbedNormal = normal; hairN = normal;`;
export function patchHair(s) {
  const r = (a, b) => { if (!s.fragmentShader.includes(a)) console.warn('hair shader: missing', a); s.fragmentShader = s.fragmentShader.replace(a, b); };
  s.fragmentShader = s.fragmentShader.replaceAll('gl_FrontFacing', 'true');
  r('#include <lights_physical_pars_fragment>', LIGHT);
  r('#include <normal_fragment_begin>', NORMAL);
  // mip levels average thin strands away: grow alpha with distance so the hair keeps its density
  r('#include <alphatest_fragment>', `{ vec2 q = vMapUv * vec2(textureSize(map, 0)); float lod = max(0., .5 * log2(max(dot(dFdx(q), dFdx(q)), dot(dFdy(q), dFdy(q))))); diffuseColor.a *= 1. + lod * .24; }
    #include <alphatest_fragment>`);
  r('#include <lights_physical_fragment>', `{ vec4 o = texture2D(aoMap, vAoMapUv); hairJ = (o.g - .5) * .34; hairO = mix(1., o.r, mix(.75, .45, clamp(diffuseColor.g * 1.6, 0., 1.))); }
    #include <lights_physical_fragment>`);
  s.fragmentShader = s.fragmentShader.replace('uRimC*fr*rl*uRimP', 'uRimC*fr*rl*uRimP*hairO*(.3+.7*smoothstep(.02,.3,diffuseColor.g))'); // the rim light outlines every card on dark hair
  r('#include <lights_fragment_begin>', LOOP);
  r('#include <aomap_fragment>', `#include <aomap_fragment>
    reflectedLight.indirectSpecular *= .55 * hairO; reflectedLight.indirectDiffuse *= .5 + .5 * hairO;`);
  return s;
}
