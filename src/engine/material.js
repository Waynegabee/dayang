import * as THREE from 'three';
import { patchHair } from './hair-shader.js';
import { patchSkin, patchEye } from './skin-shader.js';

export const rim = { color: { value: new THREE.Color('#9fd0ff') }, dir: { value: new THREE.Vector3(0.3, 0.5, -1) }, power: { value: 1 } };
const BUMP = { none: 0, knit: 1, denim: 2, fine: 3, skin: 4, pores: 5 };
const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); blank.needsUpdate = true;

export function charMaterial(m, shared) {
  const T = m.tex, mat = !m.kind ? new THREE.MeshStandardMaterial({ vertexColors: true, roughness: m.rough ?? 0.8, metalness: m.metal ?? 0, side: THREE.DoubleSide }) : new THREE.MeshStandardMaterial({
    vertexColors: !!m.vcol, color: m.mul || m.color ? new THREE.Color(...(m.mul || m.color)) : '#ffffff', map: T?.color || null, normalMap: T?.normal || null, normalScale: new THREE.Vector2(1, -1), aoMap: T?.orm || null, roughnessMap: T?.orm || null, metalnessMap: T?.orm || null,
    roughness: T?.orm ? 1 : m.rough ?? 0.8, metalness: T?.orm ? 1 : m.metal ?? 0, side: m.kind === 'hair' || m.kind === 'cloth' ? THREE.DoubleSide : THREE.FrontSide, alphaTest: m.alpha ? 0.35 : 0, alphaToCoverage: !!m.alpha,
  });
  const skin = m.skin || m.kind === 'skin';
  const u = {
    uBump: { value: m.kind === 'skin' && m.bump === 'skin' ? BUMP.pores : BUMP[m.bump] ?? 0 }, uPat: { value: m.pattern || blank }, uPatOn: { value: m.pattern ? 1 : 0 }, uPS: { value: m.pscale || 3 },
    uDF: { value: m.decalF?.tex || blank }, uDFr: { value: new THREE.Vector4(...(m.decalF?.rect || [0, 0, 1, 1])) },
    uDB: { value: m.decalB?.tex || blank }, uDBr: { value: new THREE.Vector4(...(m.decalB?.rect || [0, 0, 1, 1])) },
    uTat: { value: m.tattoo || blank }, uSkin: { value: skin ? 1 : 0 }, uAO: { value: T?.orm ? 1 : 0 }, uFace: { value: m.face || m.kind === 'skin' ? 1 : 0 }, uRimC: rim.color, uRimD: rim.dir, uRimP: rim.power, ...shared,
  };
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u, m.scalp && { uScalp: { value: new THREE.Vector3(...m.scalp) } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vB; varying vec3 vBN;' + (m.scalp ? ' attribute float aScalp; varying float vScalp;' : '')).replace('#include <begin_vertex>', '#include <begin_vertex>\nvB = position; vBN = normal;' + (m.scalp ? ' vScalp = aScalp;' : ''));
    if (m.lift) s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
      { float l = length(mvPosition.xyz), f = smoothstep(.1, .45, dot(normalize(transformedNormal), -mvPosition.xyz / l)); vec4 c = projectionMatrix * vec4(mvPosition.xyz * (1. - ${m.lift.toFixed(4)} * f / l), 1.); gl_Position.z = c.z / c.w * gl_Position.w; } // the outermost garment: drawn as if this much nearer to the camera, so that what it covers does not show through it when a leg comes up`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vB; varying vec3 vBN; ${m.scalp ? 'varying float vScalp; uniform vec3 uScalp;' : ''}
      uniform int uBump; uniform sampler2D uPat, uDF, uDB, uTat; uniform vec4 uDFr, uDBr; uniform vec3 uEye; uniform float uPatOn, uPS, uSkin, uFace, uBruise, uSweat, uFlash, uGlow;
      uniform vec3 uRimC, uRimD; uniform float uRimP;
      float h31(vec3 p){ p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
      float n3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
        return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
      float bumpH(vec3 p){
        float fw = length(fwidth(p)), R = 0.;
        if(uBump==1){ float k=1.-smoothstep(.0005,.0016,fw); R = k*(sin(p.x*900.)*.5+sin(p.y*700.+sin(p.x*900.))*.5)*.00035 + n3(p*60.)*.0006; }
        if(uBump==2){ float k=1.-smoothstep(.0005,.0016,fw); R = k*sin((p.x+p.y*1.3+p.z)*950.)*.0004 + n3(p*vec3(80.,26.,80.))*.0011; }
        if(uBump==3) R = n3(p*vec3(55.,24.,55.))*.0011;
        if(uBump==4){ float k=1.-smoothstep(.001,.004,fw); R = k*n3(p*640.)*.00028 + n3(p*90.)*.0004; }
        if(uBump==5) R = (1.-smoothstep(.0006,.0024,fw))*(n3(p*1150.)*.00011+n3(p*520.)*.00012);
        return R; }
      vec4 tri(sampler2D t, vec3 p, vec3 n){ vec3 w=pow(abs(n),vec3(4.)); w/=(w.x+w.y+w.z); return texture2D(t,p.zy)*w.x+texture2D(t,p.xz)*w.y+texture2D(t,p.xy)*w.z; }
      vec4 dec(sampler2D t, vec4 r, vec2 p){ vec2 q=(p-r.xy)/r.zw+.5; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) return vec4(0.); return texture2D(t,q); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      vec3 bn = normalize(vBN);
      if(uPatOn>.5){ vec4 pt = tri(uPat, vB*uPS, bn); diffuseColor.rgb = mix(diffuseColor.rgb, pt.rgb, pt.a); }
      if(bn.z>.1){ vec4 d = dec(uDF,uDFr,vB.xy); diffuseColor.rgb = mix(diffuseColor.rgb,d.rgb,d.a*smoothstep(.1,.3,bn.z)); }
      if(bn.z<-.1){ vec4 d = dec(uDB,uDBr,vec2(-vB.x,vB.y)); diffuseColor.rgb = mix(diffuseColor.rgb,d.rgb,d.a*smoothstep(.1,.3,-bn.z)); }
      if(uSkin>.5){
        ${m.kind ? '' : `vec4 tt = tri(uTat, vB*3.2, bn); diffuseColor.rgb = mix(diffuseColor.rgb, tt.rgb, tt.a*.82*smoothstep(.2,.24,abs(vB.x))*(1.-smoothstep(.53,.56,abs(vB.x))));`}
        float b = smoothstep(.62,.86,n3(vB*26.+7.)*.6+n3(vB*60.)*.4+uBruise*.32-.1)*uBruise;
        if(uFace>.5) b = max(b, uBruise*(1.-smoothstep(.012,.034,length(vB.xy-uEye.xy)))*.9);
        diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(.78,.5,.5), b*.55);
      }
      ${m.kind ? '' : 'float cav = .86+.14*n3(vB*18.); diffuseColor.rgb *= cav;'}
      ${m.scalp ? `{ float far = smoothstep(.0004, .0014, length(fwidth(vB))); vec3 q = vB*vec3(1500.,900.,1500.); float hairs = smoothstep(.36, .60, n3(q)*.65 + n3(q*.45+9.)*.35); // shaved scalp: single hairs up close, an even shade from afar
        diffuseColor.rgb = mix(diffuseColor.rgb, uScalp, vScalp*mix(mix(.42, 1., hairs), .9, far)); }` : ''}`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nif(uSkin>.5) roughnessFactor = mix(roughnessFactor, .3, uSweat*(.4+.6*n3(vB*40.)));' + (m.scalp ? '\nroughnessFactor = mix(roughnessFactor, .82, vScalp);' : ''))
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 sp = -vViewPosition; vec3 sx=dFdx(sp), sy=dFdy(sp); float bh=bumpH(vB); vec2 dh=vec2(dFdx(bh),dFdy(bh));
        vec3 r1=cross(sy,normal), r2=cross(normal,sx); float det=dot(sx,r1); vec3 g=sign(det)*(dh.x*r1+dh.y*r2); normal=normalize(abs(det)*normal-g); }`)
      .replace('#include <opaque_fragment>', `
      { vec3 V=normalize(vViewPosition); float fr=pow(1.-clamp(dot(normal,V),0.,1.),2.6);
        vec3 rd=normalize((viewMatrix*vec4(uRimD,0.)).xyz); vec3 gn=normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition))); float ok=smoothstep(.15,.6,dot(gn,normal)*(gl_FrontFacing?1.:-1.)); fr*=ok*smoothstep(.03,.1,length(vec2(abs(vB.x)-.205,vB.y-1.3))); float rl=smoothstep(-.1,.7,dot(normal,rd))*(gl_FrontFacing?1.:0.); if(!gl_FrontFacing) outgoingLight*=.35;
        outgoingLight += uRimC*fr*rl*uRimP*${T?.orm && m.kind === 'skin' ? '.55*smoothstep(.45,.85,ambientOcclusion)' : T?.orm && m.kind === 'cloth' ? '.42*smoothstep(.4,.8,ambientOcclusion)' : '(uSkin>.5?.55:.42)'};
        if(uSkin>.5) outgoingLight += diffuseColor.rgb*vec3(.5,.12,.06)*fr*.22;
        outgoingLight = mix(outgoingLight, vec3(1.,.93,.82), uFlash*.22*fr); outgoingLight += vec3(1.,.86,.62)*fr*uFlash*1.6;
        outgoingLight += vec3(1.,.62,.18)*fr*uGlow*.7; }
      #include <opaque_fragment>`);
    if (m.mask) s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'vec4 sampledDiffuseColor = texture2D(map, vMapUv); diffuseColor.rgb = sampledDiffuseColor.rgb * mix(vec3(1.), diffuse, sampledDiffuseColor.a);'); // the alpha channel says how much of the chosen colour applies
    if (m.kind === 'cloth') s.fragmentShader = s.fragmentShader.replace('if(!gl_FrontFacing) outgoingLight*=.35;', 'if(!front) outgoingLight*=.35;').replace('#include <normal_fragment_begin>', 'bool front = gl_FrontFacing || dot(normalize(vNormal), normalize(vViewPosition)) > .08; // cloth that a raised arm squeezes inside out still shows its outside: the smooth normal tells\n' + THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing', 'front'));
    if (m.kind === 'hair') patchHair(s);
    if (m.kind === 'skin') patchSkin(s);
    if (m.kind === 'eye') patchEye(s);
  };
  mat.customProgramCacheKey = () => ({ hair: 'char3', skin: 'char4', eye: 'char5' }[m.kind] || (m.kind ? 'char2' : 'char1')) + (m.kind === 'cloth' ? 'c' : '') + (T?.orm ? 'o' : '') + (m.mask ? 'm' : '') + (m.scalp ? 's' : '') + (m.lift ? 'l' + m.lift : '');
  return mat;
}
export const charUniforms = () => ({ uBruise: { value: 0 }, uSweat: { value: 0 }, uFlash: { value: 0 }, uGlow: { value: 0 }, uEye: { value: new THREE.Vector3(0.044, 1.665, 0) } });
