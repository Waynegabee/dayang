// Skeleton + two-bone IK pose solver. A pose is authored as hand/foot targets, not joint angles.
import * as THREE from 'three';
import { SK, REST, PARENT, BONES, BI, HEAD } from './body.js';
import { charMaterial, charUniforms } from './material.js';
import { buildAccessories, buildFace } from './accessories.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), QN = () => new THREE.Quaternion();
const RAD = Math.PI / 180;
export function eq(p, y, r, out = QN()) { return out.setFromEuler(new THREE.Euler(p * RAD, y * RAD, r * RAD, 'YXZ')); }

const REL = REST.map((p, i) => (PARENT[i] < 0 ? V(...p) : V(...p).sub(V(...REST[PARENT[i]]))));
const _m1 = new THREE.Matrix4(), _m2 = new THREE.Matrix4(), _x = V(), _y = V(), _z = V();
function basis(dir, hinge, m) { _y.copy(dir).normalize(); _x.copy(hinge).addScaledVector(_y, -hinge.dot(_y)).normalize(); _z.crossVectors(_x, _y); return m.makeBasis(_x, _y, _z); }
const s2 = Math.SQRT1_2;
const restBasis = {
  aL: basis(V(s2, -s2, 0), V(s2, s2, 0), new THREE.Matrix4()).clone().invert(), aR: basis(V(-s2, -s2, 0), V(s2, -s2, 0), new THREE.Matrix4()).clone().invert(),
  legL: basis(V(...SK.ankle).sub(V(...SK.hip)), V(1, 0, 0), new THREE.Matrix4()).clone().invert(), legR: basis(V(-SK.ankle[0] + SK.hip[0], SK.ankle[1] - SK.hip[1], 0), V(1, 0, 0), new THREE.Matrix4()).clone().invert(),
};
const LEN = { ua: SK.ua, fa: SK.fa, th: V(...SK.knee).distanceTo(V(...SK.hip)), sh: V(...SK.ankle).distanceTo(V(...SK.knee)) };

export class Rig {
  constructor(layers, spec, scene) {
    this.spec = spec; this.scale = spec.height || 1; this.root = new THREE.Group(); this.root.scale.setScalar(this.scale);
    this.bones = BONES.map((n) => { const b = new THREE.Bone(); b.name = n; return b; });
    this.bones.forEach((b, i) => { b.position.copy(REL[i]); if (PARENT[i] >= 0) this.bones[PARENT[i]].add(b); });
    this.root.add(this.bones[0]); this.root.updateMatrixWorld(true);
    this.skel = new THREE.Skeleton(this.bones, REST.map((p) => new THREE.Matrix4().makeTranslation(-p[0], -p[1], -p[2])));
    this.u = charUniforms(); this.meshes = [];
    for (const L of layers) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(L.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(L.nor, 3)); g.setAttribute('color', new THREE.BufferAttribute(L.col, 3));
      g.setAttribute('skinIndex', new THREE.BufferAttribute(L.si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(L.sw, 4)); g.setIndex(new THREE.BufferAttribute(L.ind, 1));
      const m = new THREE.SkinnedMesh(g, charMaterial(L.mat, this.u)); m.bind(this.skel, new THREE.Matrix4()); m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; m.name = L.name;
      this.root.add(m); this.meshes.push(m);
    }
    this.face = buildFace(spec, this.bones[BI.head], REST[BI.head]);
    buildAccessories(spec, (n) => this.bones[BI[n]], (n) => REST[BI[n]]);
    this.root.traverse((o) => { if (o.isMesh && !o.isSkinnedMesh) { o.castShadow = o.userData.cast !== false; } });
    this.gq = BONES.map(QN); this.gp = BONES.map(() => V()); // root-local bone transforms
    this.lq = BONES.map(QN); this.hipPos = V(); this.snapQ = BONES.map(QN); this.snapHip = V(); this.blendT = 1; this.blendDur = 0.1;
    this.flinch = V(); this.flinchV = V(); this.headF = V(); this.headFV = V();
    scene?.add(this.root);
  }
  dispose() { this.root.removeFromParent(); this.root.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } }); this.skel.dispose(); }
  startBlend(d = 0.09) { for (let i = 0; i < BONES.length; i++) this.snapQ[i].copy(this.lq[i]); this.snapHip.copy(this.hipPos); this.blendT = 0; this.blendDur = Math.max(0.001, d); }
  kick(x, y, z, head = 1) { this.flinchV.add(V(x, y, z)); this.headFV.add(V(x, y, z).multiplyScalar(1.5 * head)); }
  worldPos(name, out = V()) { return out.setFromMatrixPosition(this.bones[BI[name]].matrixWorld); }
  // P: evaluated pose from poses.js; partner: other rig for grips; look: world position for the head to face
  solve(P, dt, partner, look) {
    const gq = this.gq, gp = this.gp, set = (i, q, p) => { gq[i].copy(q); gp[i].copy(p); };
    const k = 260, c = 20; for (const [f, v] of [[this.flinch, this.flinchV], [this.headF, this.headFV]]) { v.addScaledVector(f, -k * dt).multiplyScalar(Math.exp(-c * dt)); f.addScaledVector(v, dt); f.clampLength(0, 0.9); }
    const inv = _m2.copy(this.root.matrixWorld).invert().clone();
    const hipP = V(REST[0][0] + P.hip.x, REST[0][1] + P.hip.y, REST[0][2] + P.hip.z);
    set(0, P.hipQ, hipP);
    const fl = QN().setFromEuler(new THREE.Euler(this.flinch.z * 0.5, this.flinch.y * 0.6, -this.flinch.x * 0.5));
    const half = QN().slerp(P.spQ, 0.45), rest = QN().slerp(P.spQ, 0.55);
    const child = (i, par, rel) => { gp[i].copy(REL[i]).applyQuaternion(gq[par]).add(gp[par]); gq[i].copy(gq[par]).multiply(rel); };
    child(1, 0, half); child(2, 1, rest.multiply(fl)); 
    child(3, 2, QN().slerp(P.hdQ, 0.4));
    child(4, 3, QN().slerp(P.hdQ, 0.6));
    if (look && P.look > 0) {
      const t = look.clone().applyMatrix4(inv).sub(gp[4]).normalize(), lq = gq[2].clone().invert(); t.applyQuaternion(lq);
      const yaw = THREE.MathUtils.clamp(Math.atan2(t.x, t.z), -1.1, 1.1), pit = THREE.MathUtils.clamp(-Math.asin(t.y), -0.6, 0.7);
      const q = gq[2].clone().multiply(QN().setFromEuler(new THREE.Euler(pit, yaw, 0, 'YXZ'))).multiply(QN().slerp(P.hdQ, 0.5));
      gq[4].slerp(q, P.look); gq[3].slerp(gq[2].clone().slerp(gq[4], 0.45), P.look);
    }
    gq[4].multiply(QN().setFromEuler(new THREE.Euler(this.headF.z * 0.9, this.headF.y, -this.headF.x * 0.9)));
    gp[4].copy(REL[4]).applyQuaternion(gq[3]).add(gp[3]);

    const resolve = (T, out) => { // limb target → root-local position
      const one = (t, o) => {
        o.set(t.p[0], t.p[1], t.p[2]); const sp = t.sp; if (!sp) return o;
        if (sp[0] === 'v' && partner) { const b = partner.bones[BI[sp.slice(2)]]; return o.applyMatrix4(b.matrixWorld).applyMatrix4(inv); }
        const b = BI[sp] ?? 0; return o.applyQuaternion(gq[b]).add(gp[b]);
      };
      one(T.a, out); if (T.t > 0 && T.b) out.lerp(one(T.b, V()), T.t); if (T.aim && T.aw > 0) out.lerp(T.aim.clone().applyMatrix4(inv), T.aw); return out;
    };
    for (let s = 0; s < 2; s++) {
      const A = s ? 11 : 5, sg = s ? -1 : 1, H = P.hand[s];
      child(A, 2, QN()); const tgt = resolve(H, V());
      let sh = REL[A + 1].clone().applyQuaternion(gq[A]).add(gp[A]);
      const d0 = tgt.clone().sub(sh), ext = THREE.MathUtils.clamp(d0.length() - (LEN.ua + LEN.fa) * 0.82, 0, 0.085);
      const from = sh.clone().sub(gp[A]).normalize(), to = sh.clone().add(d0.normalize().multiplyScalar(ext + Math.max(0, d0.y) * 0.04)).sub(gp[A]).normalize();
      gq[A].premultiply(QN().setFromUnitVectors(from, to));
      sh = REL[A + 1].clone().applyQuaternion(gq[A]).add(gp[A]);
      const el = H.pole * RAD, pole = V(sg * Math.sin(el), -Math.cos(el), -0.35).applyQuaternion(gq[2]);
      this.ik(A + 1, sh, tgt, LEN.ua, LEN.fa, pole, s ? restBasis.aR : restBasis.aL, 1);
      const ax = gp[A + 3].clone().sub(gp[A + 2]).normalize(), roll = -sg * H.roll * RAD;
      gq[A + 2].premultiply(QN().setFromAxisAngle(ax, roll * 0.5));
      gq[A + 3].copy(gq[A + 2]).premultiply(QN().setFromAxisAngle(ax, roll * 0.5)).multiply(QN().setFromAxisAngle(V(0, 0, 1), -sg * H.bend * RAD));
      const f = H.fist, curl = (i, par, a) => { gp[i].copy(REL[i]).applyQuaternion(gq[par]).add(gp[par]); gq[i].copy(gq[par]).multiply(QN().setFromAxisAngle(V(0, 0, 1), -sg * a * RAD)); };
      curl(A + 4, A + 3, 12 + 70 * f); curl(A + 5, A + 4, 16 + 84 * f);
    }
    for (let s = 0; s < 2; s++) {
      const A = s ? 21 : 17, sg = s ? -1 : 1, F = P.foot[s], tgt = resolve(F, V()), pit = F.pitch * RAD;
      const hj = REL[A].clone().applyQuaternion(gq[0]).add(gp[0]), yawQ = QN().setFromAxisAngle(V(0, 1, 0), F.yaw * RAD * sg);
      if (F.flat > 0.001) { // planted: author gives floor contact, ankle height comes from the foot pitch around the ball
        const an = V(0, 0.085, 0), ball = V(0, 0.0, 0.1), r = an.clone().sub(ball).applyAxisAngle(V(1, 0, 0), pit).add(ball); if (pit < 0) r.copy(an).applyAxisAngle(V(1, 0, 0), pit * 0.5);
        r.applyQuaternion(yawQ); tgt.add(r.multiplyScalar(F.flat));
      }
      const kn = F.pole * RAD, body = QN().slerp(gq[0], 1 - F.flat * 0.65), pole = V(sg * Math.sin(kn), 0.12, Math.cos(kn)).applyQuaternion(body);
      this.ik(A, hj, tgt, LEN.th, LEN.sh, pole, s ? restBasis.legR : restBasis.legL, -1);
      const flatQ = yawQ.clone().multiply(QN().setFromAxisAngle(V(1, 0, 0), pit)), free = gq[A + 1].clone().multiply(QN().setFromAxisAngle(V(1, 0, 0), pit));
      gq[A + 2].copy(free).slerp(flatQ, F.flat);
      gp[A + 3].copy(REL[A + 3]).applyQuaternion(gq[A + 2]).add(gp[A + 2]);
      gq[A + 3].copy(gq[A + 2]).multiply(QN().setFromAxisAngle(V(1, 0, 0), F.flat * (pit > 0 ? -pit * 0.85 : 0)));
    }
    // to local, with cross-fade from the previous animation
    this.blendT = Math.min(1, this.blendT + dt / this.blendDur); const bt = this.blendT * this.blendT * (3 - 2 * this.blendT);
    for (let i = 0; i < BONES.length; i++) {
      const q = this.lq[i]; if (PARENT[i] < 0) q.copy(gq[i]); else q.copy(gq[PARENT[i]]).invert().multiply(gq[i]);
      if (bt < 1) { const t = this.snapQ[i].clone().slerp(q, bt); q.copy(t); } this.bones[i].quaternion.copy(q);
    }
    this.hipPos.copy(gp[0]); if (bt < 1) this.hipPos.lerpVectors(this.snapHip, gp[0], bt);
    this.bones[0].position.copy(this.hipPos);
    this.root.updateMatrixWorld(true); this.skel.update();
  }
  ik(i, S, T, a, b, pole, rb, sign) {
    const { gq, gp } = this, d = T.clone().sub(S); let L = d.length(); const max = (a + b) * 0.9985, mn = Math.abs(a - b) + 0.05;
    if (L < 1e-4) { d.set(0, -1, 0); L = 1e-4; } d.divideScalar(L); L = THREE.MathUtils.clamp(L, mn, max);
    const pd = pole.clone().addScaledVector(d, -pole.dot(d)); if (pd.lengthSq() < 1e-6) pd.set(0, 0, 1).addScaledVector(d, -d.z); pd.normalize();
    const ca = (a * a + L * L - b * b) / (2 * a * L), sa = Math.sqrt(Math.max(0, 1 - ca * ca));
    const mid = S.clone().addScaledVector(d, a * ca).addScaledVector(pd, a * sa), end = S.clone().addScaledVector(d, L);
    const d1 = mid.clone().sub(S).normalize(), d2 = end.clone().sub(mid).normalize(), hinge = V().crossVectors(d, pd).multiplyScalar(sign).normalize();
    gq[i].setFromRotationMatrix(_m1.copy(basis(d1, hinge, _m1)).multiply(rb)); gp[i].copy(S);
    gq[i + 1].setFromRotationMatrix(_m1.copy(basis(d2, hinge, _m1)).multiply(rb)); gp[i + 1].copy(mid);
    gp[i + 2].copy(end);
  }
}
