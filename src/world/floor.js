// Ground with real planar reflections in the puddles.
import * as THREE from 'three';
import { keyOnly } from './env.js';
const _a = new THREE.Vector3(), _b = new THREE.Vector3();
export class Floor {
  /** env: ground of a scene built in Blender: texture set in metres, painted markings, baked light */
  constructor({ map, size = 26, wet = 0.6, tint = '#ffffff', rough = 0.75, rain = 0, env = null }) {
    this.rt = new THREE.WebGLRenderTarget(...(env ? [896, 504] : [512, 288]), { type: THREE.HalfFloatType, samples: env ? 4 : 0, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.vcam = new THREE.PerspectiveCamera(); this.tm = new THREE.Matrix4(); this.on = true;
    this.u = { tRef: { value: this.rt.texture }, uTM: { value: this.tm }, uWet: { value: wet }, uT: { value: 0 }, uRain: { value: rain }, uOn: { value: 1 } };
    const F = env?.H.floor, T = env?.floorTile, mat = env ? new THREE.MeshStandardMaterial({ map: T?.color || null, normalMap: T?.normal || null, roughnessMap: T?.orm || null, color: new THREE.Color(...F.tint), roughness: F.rough, envMap: env.probe, envMapIntensity: 0.6 }) : new THREE.MeshStandardMaterial({ map, color: tint, roughness: rough });
    if (env) Object.assign(this.u, env.u, { tPaint: { value: env.paint || env.light }, uFl: { value: new THREE.Vector4(1 / F.scale, 1 / F.size, env.paint ? 1 : 0, 0) }, uFr: { value: new THREE.Vector4(...F.light) }, uFeet: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, 0, 0)) } });
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec4 vR; varying vec3 vW; uniform mat4 uTM;').replace('#include <project_vertex>', '#include <project_vertex>\nvec4 wp=modelMatrix*vec4(transformed,1.); vW=wp.xyz; vR=uTM*wp;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec4 vR; varying vec3 vW; uniform sampler2D tRef; uniform float uWet,uT,uRain,uOn; float gWet;
        float hh(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
        float nn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y); }
        vec2 rip(vec2 p){ vec2 o=vec2(0.); for(int k=0;k<2;k++){ vec2 q=p*(2.2+float(k)*1.3)+float(k)*7.3; vec2 c=floor(q); vec2 f=fract(q)-.5; float t=fract(uT*(.9+.3*float(k))+hh(c)); vec2 d=f-(vec2(hh(c+3.),hh(c+9.))-.5)*.5; float l=length(d); float w=sin((l-t*.5)*44.)*smoothstep(.09,.0,abs(l-t*.5))*(1.-t); o+=normalize(d+1e-4)*w; } return o; }`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        float pn=nn(vW.xz*.55)*.6+nn(vW.xz*1.7+4.)*.28+nn(vW.xz*6.)*.12; gWet=smoothstep(1.-uWet-.08,1.-uWet+.1,pn); roughnessFactor=mix(roughnessFactor,.12,gWet*.9); float fwf=length(fwidth(vW.xz)); float gr=(nn(vW.xz*85.)-.5)*(1.-smoothstep(.004,.016,fwf))+(nn(vW.xz*34.)-.5)*.7*(1.-smoothstep(.01,.05,fwf))+(hh(floor(vW.xz*150.))-.5)*.5*(1.-smoothstep(.002,.007,fwf)); diffuseColor.rgb*=mix(1.+gr*.42,.5,gWet); roughnessFactor=clamp(roughnessFactor+gr*.22*(1.-gWet),.08,1.);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { float k=(1.-gWet)*(1.-smoothstep(.006,.03,length(fwidth(vW.xz)))); vec2 q=vW.xz*60.; float n0=nn(q); vec3 bn=vec3(n0-nn(q+vec2(.6,0.)),0.,n0-nn(q+vec2(0.,.6)))*k*.5; normal=normalize(normal+(viewMatrix*vec4(bn,0.)).xyz); }`)
        .replace('#include <opaque_fragment>', `
        if(uOn>.5){ vec2 uv=vR.xy/vR.w; vec2 dn=(vec2(nn(vW.xz*9.),nn(vW.xz*9.+31.))-.5)*.012*(1.6-gWet)+rip(vW.xz)*uRain*.012*gWet; float fr=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),3.);
          vec3 rf=vec3(0.); float lod=mix(3.4,.4,gWet); for(int k=0;k<4;k++) rf+=texture2D(tRef,uv+dn+vec2(0.,float(k)-1.5)*.004*(2.2-gWet*1.6),lod).rgb; rf*=.25; rf=rf/(1.+max(rf.r,max(rf.g,rf.b))*1.1);
          outgoingLight += rf*mix(.03+.09*fr,.22+.5*fr,gWet); }
        #include <opaque_fragment>`);
      if (env) this.ground(s, !!T);
    };
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(size, size), mat); this.mesh.rotation.x = -Math.PI / 2; this.mesh.receiveShadow = true;
  }
  /** photographic ground: two turned layers of the texture set hide the repeat. Large damp areas (dark, blurred reflections) and in their middle a few puddles with a clear edge */
  ground(s, T) {
    const between = (a, b, t) => { const i = s.fragmentShader.indexOf(a), j = s.fragmentShader.indexOf(b, i) + b.length; if (i < 0 || j < i) throw new Error('floor shader'); s.fragmentShader = s.fragmentShader.slice(0, i) + t + s.fragmentShader.slice(j); };
    between('float pn=', 'gr*.22*(1.-gWet),.08,1.);', `float pn=nn(vW.xz*.46)*.6+nn(vW.xz*1.5+4.)*.28+nn(vW.xz*5.3)*.12-(gT.r-.8)*.16; // hollows fill first
        gDamp=smoothstep(.75-.75*uWet,.95-.75*uWet,pn); float tp=.795-.27*uWet-max(0.,uWet-.55)*.6; gWet=smoothstep(tp,tp+.015,pn); diffuseColor.rgb*=mix(1.,.52,gDamp)*mix(1.,.5,gWet); roughnessFactor=mix(roughnessFactor*mix(1.,.6,gDamp),.12,gWet);`);
    between('{ float k=(1.-gWet)*(1.-smoothstep(.006', '.xyz); }', T ? '{ vec3 a=texture2D(normalMap,P0).xyz*2.-1., b=texture2D(normalMap,P1).xyz*2.-1.; b.xy=b.xy*vec2(1.,-1.)*TW*vec2(1.,-1.); a=normalize(mix(a,b,gK)); gN=a.xy; a.xy*=1.-gWet*.97; normal=normalize((viewMatrix*vec4(a.x,a.z,-a.y,0.)).xyz); }' : '');
    between('if(uOn>.5){', 'gWet); }', `reflectedLight.directSpecular*=1.-.85*gWet; if(uOn>.5){ // the lamp itself is not in the mirror image, so its glint is kept small
          vec2 uv=vR.xy/vR.w, w=rip(vW.xz)*uRain*gWet; float c=1.-clamp(dot(normalize(vViewPosition),normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz)),0.,1.), fr=c*c*c;
          ivec2 z=textureSize(tRef,0); vec2 p=(uv+w*.016+(vec2(nn(vW.xz*3.+uT*.2),nn(vW.xz*3.+17.-uT*.17))-.5)*.0022)*vec2(z)-.5, f=fract(p); ivec2 i=ivec2(floor(p)); vec3 A=vec3(0.), B=vec3(0.);
          vec4 X=bs(f.x), Y=bs(f.y); if(gWet>.01) for(int k=0;k<16;k++){ ivec2 o=ivec2(k&3,k>>2); vec3 q=texelFetch(tRef,clamp(i+o-1,ivec2(0),z-1),0).rgb; float m=max(q.r,max(q.g,q.b)); A+=q*min(1./(1.+m*.45),.56/max(m,.01))*X[o.x]*Y[o.y]; } // darkened before it is blended, over 4 x 4 points: a lamp stays round and is no white hole
          for(int k=0;k<5;k++) B+=texture2D(tRef,uv+gN*.02+vec2(0.,(float(k)-1.4)*.024),3.4).rgb; B*=.2;
          B/=1.+max(B.r,max(B.g,B.b))*.7; outgoingLight-=reflectedLight.indirectSpecular*max(gWet,gDamp*.6);
          outgoingLight=outgoingLight*(1.-gWet*fr*.6)+A*gWet*(.1+.85*fr)+B*(1.-gWet)*mix(.02+.06*fr,.07+.42*fr,gDamp); }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform sampler2D tLight, tPaint; uniform float uTop, uDim, uAvg; uniform vec4 uFl, uFr, uFeet[6]; float gDamp; vec2 gN; vec3 gE; vec4 gT; vec4 bs(float t){ float s=1.-t; return vec4(s*s*s, 3.*t*t*t-6.*t*t+4., 3.*s*s*s-6.*s*s+4., t*t*t)/6.; } const mat2 TW=mat2(.8,-.6,.6,.8);`)
      .replace('#include <map_fragment>', `vec2 P0=vW.xz*uFl.x, P1=TW*P0*.87+.37; float gK=smoothstep(.36,.64,nn(vW.xz*.42+11.)); ${T ? 'diffuseColor.rgb*=mix(texture2D(map,P0).rgb,texture2D(map,P1).rgb,gK); gT=mix(texture2D(roughnessMap,P0),texture2D(roughnessMap,P1),gK);' : 'gT=vec4(1.);'} diffuseColor.rgb*=.86+.3*nn(vW.xz*.23+3.);
        if(uFl.z>.5){ vec2 q=vW.xz*uFl.y+.5; vec4 c=texture2D(tPaint,q); vec2 e=min(q,1.-q); c.a*=step(0.,min(e.x,e.y)); diffuseColor.rgb=mix(diffuseColor.rgb,c.rgb,c.a); gT.g=mix(gT.g,gT.g*.82,c.a); }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=roughness*gT.g;')
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
        { vec3 t=texture2D(tLight,uFr.xy+(vW.xz/26.+.5)*uFr.zw).rgb; float ao=gT.r; for(int k=0;k<6;k++){ vec2 d=(vW.xz-uFeet[k].xy)/max(uFeet[k].z,.01); ao*=1.-uFeet[k].w*exp(-dot(d,d)); } gE=t*t*uTop*uDim*ao; }`);
    keyOnly(s);
  }
  /** contact shadows under the fighters: the baked light knows nothing of them */
  feet(rigs) {
    const U = this.u.uFeet?.value; if (!U) return;
    rigs.forEach((r, i) => ['L', 'R'].forEach((s, k) => { const a = r.worldPos('foot' + s, _a), b = r.worldPos('toe' + s, _b); U[i * 3 + k].set((a.x + b.x) / 2, (a.z + b.z) / 2, 0.2, 0.8 * Math.max(0, 1 - Math.max(0, a.y - 0.09) / 0.32)); const h = r.worldPos('hips', _a); U[i * 3 + 2].set(h.x, h.z, 0.55, 0.25 + 0.5 * Math.max(0, 1 - Math.max(0, h.y - 0.15) / 0.5)); }));
  }
  render(r, scene, cam) {
    this.u.uOn.value = this.on ? 1 : 0; if (!this.on) return; const c = this.vcam, p = cam.getWorldPosition(new THREE.Vector3()), t = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.getWorldQuaternion(new THREE.Quaternion())).add(p); p.y *= -1; t.y *= -1; c.position.copy(p); c.up.set(0, 1, 0); c.lookAt(t); c.projectionMatrix.copy(cam.projectionMatrix); c.updateMatrixWorld(); c.matrixWorldInverse.copy(c.matrixWorld).invert();
    // looking up from below keeps left/right mirrored correctly because only y is flipped
    this.tm.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    const cl = [new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.01)], old = r.getRenderTarget(), au = r.shadowMap.autoUpdate; this.mesh.visible = false; r.shadowMap.autoUpdate = false; r.clippingPlanes = cl; r.setRenderTarget(this.rt); r.clear(); r.render(scene, c); r.setRenderTarget(old); r.clippingPlanes = []; r.shadowMap.autoUpdate = au; this.mesh.visible = true;
  }
  dispose() { this.rt.dispose(); this.mesh.geometry.dispose(); this.mesh.material.map?.dispose(); this.mesh.material.dispose(); this.mesh.removeFromParent(); }
}
