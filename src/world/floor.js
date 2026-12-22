// Ground with real planar reflections in the puddles.
import * as THREE from 'three';
export class Floor {
  constructor({ map, size = 26, wet = 0.6, tint = '#ffffff', rough = 0.75, rain = 0 }) {
    this.rt = new THREE.WebGLRenderTarget(512, 288, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.vcam = new THREE.PerspectiveCamera(); this.tm = new THREE.Matrix4(); this.on = true;
    this.u = { tRef: { value: this.rt.texture }, uTM: { value: this.tm }, uWet: { value: wet }, uT: { value: 0 }, uRain: { value: rain }, uOn: { value: 1 } };
    const mat = new THREE.MeshStandardMaterial({ map, color: tint, roughness: rough });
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
    };
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(size, size), mat); this.mesh.rotation.x = -Math.PI / 2; this.mesh.receiveShadow = true;
  }
  render(r, scene, cam) {
    this.u.uOn.value = this.on ? 1 : 0; if (!this.on) return; const c = this.vcam, p = cam.getWorldPosition(new THREE.Vector3()), t = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.getWorldQuaternion(new THREE.Quaternion())).add(p); p.y *= -1; t.y *= -1; c.position.copy(p); c.up.set(0, 1, 0); c.lookAt(t); c.projectionMatrix.copy(cam.projectionMatrix); c.updateMatrixWorld(); c.matrixWorldInverse.copy(c.matrixWorld).invert();
    // looking up from below keeps left/right mirrored correctly because only y is flipped
    this.tm.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    const cl = [new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.01)], old = r.getRenderTarget(), au = r.shadowMap.autoUpdate; this.mesh.visible = false; r.shadowMap.autoUpdate = false; r.clippingPlanes = cl; r.setRenderTarget(this.rt); r.clear(); r.render(scene, c); r.setRenderTarget(old); r.clippingPlanes = []; r.shadowMap.autoUpdate = au; this.mesh.visible = true;
  }
  dispose() { this.rt.dispose(); this.mesh.geometry.dispose(); this.mesh.material.map?.dispose(); this.mesh.material.dispose(); this.mesh.removeFromParent(); }
}
