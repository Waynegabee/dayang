// Cheap skin and eye shading for the Blender-built fighters; patches the compiled MeshStandardMaterial of material.js.
import { ShaderChunk } from 'three';
const sub = (src, a, b) => { if (!(a instanceof RegExp ? a.test(src) : src.includes(a))) console.error('skin shader: chunk changed', String(a).slice(0, 60)); return src.replace(a, b); };

// Light bleeds round the terminator, further in red than in green and blue; bumps are softer in red; a second, tighter lobe gives the oily sheen.
const lights = sub(sub(ShaderChunk.lights_physical_pars_fragment, 'reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );', `
  { vec3 L = directLight.direction; float a = dot(geometryNormal, L), b = dot(gSoft, L); vec3 nl = vec3(mix(a,b,.7), mix(a,b,.35), mix(a,b,.2)), w = vec3(.29,.13,.09);
    vec3 d = max(nl + w, 0.) / (1. + w); reflectedLight.directDiffuse += d * mix(vec3(1.), d, .28) * 1.06 * directLight.color * diffuseBRDF * ( 1.0 - F );
    float oil = smoothstep(.60,.34,material.roughness), nh = saturate(dot(normalize(mix(geometryNormal,gSoft,.25)), halfDir)); reflectedLight.directSpecular += irradiance * oil * (pow(nh, 70.) * .10 + pow(nh, 260.) * .16) * (.35 + 4. * pow(1. - dotVH, 4.)); }`),
'void RE_IndirectDiffuse_Physical', 'vec3 skinShadow(float s, vec3 L){ s = mix(s, 1., smoothstep(.20, -.04, dot(gSoft, L))); return vec3(pow(s, .83), s, s); }\nvoid RE_IndirectDiffuse_Physical');
const begin = sub(ShaderChunk.lights_fragment_begin, /directLight\.color \*= (\([^?;]*\)) \? (get\w*Shadow\([^;]*\)) : 1\.0;/, '$&').replace(/directLight\.color \*= (\([^?;]*\)) \? (get\w*Shadow\([^;]*\)) : 1\.0;/g, 'directLight.color *= skinShadow($1 ? $2 : 1.0, directLight.direction);');
const ao = sub(ShaderChunk.aomap_fragment, 'reflectedLight.indirectDiffuse *= ambientOcclusion;', 'reflectedLight.indirectDiffuse *= pow(vec3(ambientOcclusion), vec3(.8,1.,1.05));');
export function patchSkin(s) {
  s.fragmentShader = sub(s.fragmentShader, '#include <common>', '#include <common>\nvec3 gSoft;');
  s.fragmentShader = sub(s.fragmentShader, '#include <normal_fragment_maps>', '#include <normal_fragment_maps>\ngSoft = normalize(mix(nonPerturbedNormal, normal, .35));');
  s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', lights).replace('#include <lights_fragment_begin>', begin).replace('#include <aomap_fragment>', ao);
}

// Eye: uv is the angle from the optical axis (0.5 = 110°). Iris, limbal ring and veins are procedural, the iris sits below the cornea.
export function patchEye(s) {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vE;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvE = uv;');
  s.fragmentShader = sub(s.fragmentShader, '#include <common>', '#include <common>\nvarying vec2 vE;');
  s.fragmentShader = sub(s.fragmentShader, '#include <color_fragment>', `
    vec2 e = (vE - .5) * 3.84; float eyeR = length(e), cornea = 1. - smoothstep(.50,.60,eyeR);
    { vec3 P = -vViewPosition, px = dFdx(P), py = dFdy(P), n = normalize(vNormal), V = normalize(vViewPosition); vec2 ex = dFdx(e), ey = dFdy(e); vec3 r1 = cross(py,n), r2 = cross(n,px); float dt = dot(px,r1); dt = abs(dt) < 1e-14 ? 1e-14 : dt;
      vec3 in_ = -(V - n*dot(V,n)) / max(.45, dot(V,n)) * .0013; vec2 o = (ex*dot(r1,in_) + ey*dot(r2,in_)) / dt; vec2 q = e + clamp(o,-.16,.16) * cornea; float r = length(q), a = atan(q.y,q.x);
      float vein = smoothstep(.60,.80,n3(vec3(e*7.,3.)+n3(vec3(e*16.,1.))*1.4)) * smoothstep(.65,1.15,abs(e.x)); vec3 white = mix(vec3(.56,.515,.485), vec3(.52,.29,.25), clamp(vein*.35 + smoothstep(.8,1.25,abs(e.x))*.45,0.,1.));
      float f = n3(vec3(cos(a)*11., sin(a)*11., r*3.)), g = n3(vec3(cos(a)*26., sin(a)*26., r*5.)); vec3 iris = diffuse * (.50 + .75*f + .55*g) * mix(1.35, .72, smoothstep(.22,.50,r)); iris += diffuse * vec3(1.5,1.1,.7) * .55 * exp(-pow((r-.27)/.055,2.)); iris *= 1. + 1.1*smoothstep(.15,-.42,q.y);
      iris *= 1. - .85*smoothstep(.42,.555,r); vec3 c = mix(iris, vec3(.004), 1. - smoothstep(.195,.235,r)); float lim = smoothstep(.515,.62,r); c = mix(c, white, lim); c *= 1. - .30*(1.-smoothstep(.58,.76,r))*lim; diffuseColor.rgb = c * vColor.rgb; }`);
  s.fragmentShader = sub(s.fragmentShader, '#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(.24,.07,cornea);');
  s.fragmentShader = sub(s.fragmentShader, '#include <opaque_fragment>', `
    { vec3 V = normalize(vViewPosition), R = reflect(-V, normal); float c = pow(max(dot(R, normalize(vec3(-.42,.60,.68))),0.), 260.) * 1.5 + pow(max(dot(R, normalize(vec3(.5,-.25,.83))),0.), 60.) * .06; outgoingLight -= totalSpecular * (1. - vColor.r); outgoingLight += vec3(1.,.97,.92) * c * smoothstep(.3,.8,vColor.r); }
    #include <opaque_fragment>`);
}
