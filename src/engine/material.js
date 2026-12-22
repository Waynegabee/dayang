import * as THREE from 'three';

export const rim = { color: { value: new THREE.Color('#9fd0ff') }, dir: { value: new THREE.Vector3(0.3, 0.5, -1) }, power: { value: 1 } };
const BUMP = { none: 0, knit: 1, denim: 2, fine: 3, skin: 4 };
const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); blank.needsUpdate = true;

export function charMaterial(m, shared) {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: m.rough ?? 0.8, metalness: m.metal ?? 0, side: THREE.DoubleSide });
  const u = {
    uBump: { value: BUMP[m.bump] ?? 0 }, uPat: { value: m.pattern || blank }, uPatOn: { value: m.pattern ? 1 : 0 }, uPS: { value: m.pscale || 3 },
    uDF: { value: m.decalF?.tex || blank }, uDFr: { value: new THREE.Vector4(...(m.decalF?.rect || [0, 0, 1, 1])) },
    uDB: { value: m.decalB?.tex || blank }, uDBr: { value: new THREE.Vector4(...(m.decalB?.rect || [0, 0, 1, 1])) },
    uTat: { value: m.tattoo || blank }, uSkin: { value: m.skin ? 1 : 0 }, uFace: { value: m.face ? 1 : 0 }, uRimC: rim.color, uRimD: rim.dir, uRimP: rim.power, ...shared,
  };
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vB; varying vec3 vBN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvB = position; vBN = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vB; varying vec3 vBN;
      uniform int uBump; uniform sampler2D uPat, uDF, uDB, uTat; uniform vec4 uDFr, uDBr; uniform float uPatOn, uPS, uSkin, uFace, uBruise, uSweat, uFlash, uGlow;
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
        return R; }
      vec4 tri(sampler2D t, vec3 p, vec3 n){ vec3 w=pow(abs(n),vec3(4.)); w/=(w.x+w.y+w.z); return texture2D(t,p.zy)*w.x+texture2D(t,p.xz)*w.y+texture2D(t,p.xy)*w.z; }
      vec4 dec(sampler2D t, vec4 r, vec2 p){ vec2 q=(p-r.xy)/r.zw+.5; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) return vec4(0.); return texture2D(t,q); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      vec3 bn = normalize(vBN);
      if(uPatOn>.5){ vec4 pt = tri(uPat, vB*uPS, bn); diffuseColor.rgb = mix(diffuseColor.rgb, pt.rgb, pt.a); }
      if(bn.z>.1){ vec4 d = dec(uDF,uDFr,vB.xy); diffuseColor.rgb = mix(diffuseColor.rgb,d.rgb,d.a*smoothstep(.1,.3,bn.z)); }
      if(bn.z<-.1){ vec4 d = dec(uDB,uDBr,vec2(-vB.x,vB.y)); diffuseColor.rgb = mix(diffuseColor.rgb,d.rgb,d.a*smoothstep(.1,.3,-bn.z)); }
      if(uSkin>.5){
        vec4 tt = tri(uTat, vB*3.2, bn); diffuseColor.rgb = mix(diffuseColor.rgb, tt.rgb, tt.a*.82*smoothstep(.2,.24,abs(vB.x))*(1.-smoothstep(.53,.56,abs(vB.x))));
        float b = smoothstep(.62,.86,n3(vB*26.+7.)*.6+n3(vB*60.)*.4+uBruise*.32-.1)*uBruise;
        if(uFace>.5) b = max(b, uBruise*(1.-smoothstep(.012,.034,length(vB.xy-vec2(.044,1.665))))*.9);
        diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(.78,.5,.5), b*.55);
      }
      float cav = .86+.14*n3(vB*18.); diffuseColor.rgb *= cav;`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nif(uSkin>.5) roughnessFactor = mix(roughnessFactor, .3, uSweat*(.4+.6*n3(vB*40.)));')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 sp = -vViewPosition; vec3 sx=dFdx(sp), sy=dFdy(sp); float bh=bumpH(vB); vec2 dh=vec2(dFdx(bh),dFdy(bh));
        vec3 r1=cross(sy,normal), r2=cross(normal,sx); float det=dot(sx,r1); vec3 g=sign(det)*(dh.x*r1+dh.y*r2); normal=normalize(abs(det)*normal-g); }`)
      .replace('#include <opaque_fragment>', `
      { vec3 V=normalize(vViewPosition); float fr=pow(1.-clamp(dot(normal,V),0.,1.),2.6);
        vec3 rd=normalize((viewMatrix*vec4(uRimD,0.)).xyz); vec3 gn=normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition))); float ok=smoothstep(.15,.6,dot(gn,normal)*(gl_FrontFacing?1.:-1.)); fr*=ok*smoothstep(.03,.1,length(vec2(abs(vB.x)-.205,vB.y-1.3))); float rl=smoothstep(-.1,.7,dot(normal,rd))*(gl_FrontFacing?1.:0.); if(!gl_FrontFacing) outgoingLight*=.35;
        outgoingLight += uRimC*fr*rl*uRimP*(uSkin>.5?.55:.42);
        if(uSkin>.5) outgoingLight += diffuseColor.rgb*vec3(.5,.12,.06)*fr*.22;
        outgoingLight = mix(outgoingLight, vec3(1.,.93,.82), uFlash*.22*fr); outgoingLight += vec3(1.,.86,.62)*fr*uFlash*1.6;
        outgoingLight += vec3(1.,.62,.18)*fr*uGlow*.7; }
      #include <opaque_fragment>`);
  };
  mat.customProgramCacheKey = () => 'char1';
  return mat;
}
export const charUniforms = () => ({ uBruise: { value: 0 }, uSweat: { value: 0 }, uFlash: { value: 0 }, uGlow: { value: 0 } });
