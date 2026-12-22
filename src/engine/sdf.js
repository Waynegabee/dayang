// Signed-distance-field sculpting + surface-nets meshing. All character geometry is sculpted here at load time.
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export function smin(a, b, k) { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; }
export const smax = (a, b, k) => -smin(-a, -b, k);

export function hash3(x, y, z) { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); }
export function noise3(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  let fx = x - xi, fy = y - yi, fz = z - zi;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  const h = (a, b, c) => hash3(xi + a, yi + b, zi + c);
  return lerp(lerp(lerp(h(0, 0, 0), h(1, 0, 0), fx), lerp(h(0, 1, 0), h(1, 1, 0), fx), fy),
    lerp(lerp(h(0, 0, 1), h(1, 0, 1), fx), lerp(h(0, 1, 1), h(1, 1, 1), fx), fy), fz) * 2 - 1;
}

// ---- primitives (return closures f(x,y,z)) ----
export function cone(a, b, ra, rb, sq = [1, 1, 1]) {
  // round cone with optional per-axis squash of the cross-section
  const [sx, sy, sz] = sq, m = Math.min(sx, sy, sz);
  const ax = a[0] / sx, ay = a[1] / sy, az = a[2] / sz;
  const bx = b[0] / sx - ax, by = b[1] / sy - ay, bz = b[2] / sz - az;
  const il = 1 / Math.max(1e-9, bx * bx + by * by + bz * bz);
  const f = (x, y, z) => {
    const px = x / sx - ax, py = y / sy - ay, pz = z / sz - az;
    let t = (px * bx + py * by + pz * bz) * il; t = t < 0 ? 0 : t > 1 ? 1 : t;
    const dx = px - bx * t, dy = py - by * t, dz = pz - bz * t;
    return (Math.sqrt(dx * dx + dy * dy + dz * dz) - (ra + (rb - ra) * t)) * m;
  };
  return f;
}
export function ell(c, r, rotX = 0, rotZ = 0) {
  const [cx, cy, cz] = c, [rx, ry, rz] = r, m = Math.min(rx, ry, rz);
  const cX = Math.cos(rotX), sX = Math.sin(rotX), cZ = Math.cos(rotZ), sZ = Math.sin(rotZ);
  return (x, y, z) => {
    let px = x - cx, py = y - cy, pz = z - cz;
    if (rotZ) { const t = px * cZ + py * sZ; py = -px * sZ + py * cZ; px = t; }
    if (rotX) { const t = py * cX + pz * sX; pz = -py * sX + pz * cX; py = t; }
    const k0 = Math.sqrt((px / rx) ** 2 + (py / ry) ** 2 + (pz / rz) ** 2);
    const k1 = Math.sqrt((px / (rx * rx)) ** 2 + (py / (ry * ry)) ** 2 + (pz / (rz * rz)) ** 2);
    return k1 < 1e-6 ? -m : (k0 * (k0 - 1)) / k1;
  };
}
export function rbox(c, h, r, rotX = 0, rotY = 0) {
  const cX = Math.cos(rotX), sX = Math.sin(rotX), cY = Math.cos(rotY), sY = Math.sin(rotY);
  return (x, y, z) => {
    let px = x - c[0], py = y - c[1], pz = z - c[2];
    if (rotY) { const t = px * cY - pz * sY; pz = px * sY + pz * cY; px = t; }
    if (rotX) { const t = py * cX + pz * sX; pz = -py * sX + pz * cX; py = t; }
    const qx = Math.abs(px) - h[0] + r, qy = Math.abs(py) - h[1] + r, qz = Math.abs(pz) - h[2] + r;
    const ox = Math.max(qx, 0), oy = Math.max(qy, 0), oz = Math.max(qz, 0);
    return Math.sqrt(ox * ox + oy * oy + oz * oz) + Math.min(Math.max(qx, qy, qz), 0) - r;
  };
}
export function torus(c, R, r, sq = [1, 1, 1]) { // ring in the XZ plane
  return (x, y, z) => {
    const px = (x - c[0]) / sq[0], py = y - c[1], pz = (z - c[2]) / sq[2];
    const q = Math.sqrt(px * px + pz * pz) - R; return (Math.sqrt(q * q + py * py) - r) * Math.min(sq[0], sq[2]);
  };
}

// a sculpt is an ordered list of add / subtract operations
export class Sculpt {
  constructor() { this.ops = []; }
  add(f, k = 0.02) { this.ops.push([f, k, 0]); return this; }
  sub(f, k = 0.01) { this.ops.push([f, k, 1]); return this; }
  both(fn, k) { this.add(fn(1), k); this.add(fn(-1), k); return this; }
  subBoth(fn, k) { this.sub(fn(1), k); this.sub(fn(-1), k); return this; }
  field() {
    const ops = this.ops, n = ops.length;
    return (x, y, z) => {
      let d = 1e3;
      for (let i = 0; i < n; i++) {
        const o = ops[i], v = o[0](x, y, z), k = o[1];
        if (o[2] === 0) { if (v < d + k) { const h = Math.max(k - Math.abs(d - v), 0) / k; d = Math.min(d, v) - h * h * k * 0.25; } }
        else if (-v > d - k) { const h = Math.max(k - Math.abs(d + v), 0) / k; d = Math.max(d, -v) + h * h * k * 0.25; }
      }
      return d;
    };
  }
}

// ---- naive surface nets with block culling and projection onto the true surface ----
export function mesh(f, min, max, res, { project = 2 } = {}) {
  const nx = Math.ceil((max[0] - min[0]) / res) + 1, ny = Math.ceil((max[1] - min[1]) / res) + 1, nz = Math.ceil((max[2] - min[2]) / res) + 1;
  const g = new Float32Array(nx * ny * nz), idx = (i, j, k) => i + nx * (j + ny * k);
  const B = 6;
  for (let k0 = 0; k0 < nz; k0 += B) for (let j0 = 0; j0 < ny; j0 += B) for (let i0 = 0; i0 < nx; i0 += B) {
    const c = B / 2 * res, d = f(min[0] + i0 * res + c, min[1] + j0 * res + c, min[2] + k0 * res + c);
    const i1 = Math.min(nx, i0 + B), j1 = Math.min(ny, j0 + B), k1 = Math.min(nz, k0 + B);
    const far = Math.abs(d) > c * 2.7;
    for (let k = k0; k < k1; k++) for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++)
      g[idx(i, j, k)] = far ? d : f(min[0] + i * res, min[1] + j * res, min[2] + k * res);
  }
  const pos = [], ind = [], vi = new Int32Array(nx * ny * nz).fill(-1);
  const E = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]];
  const v = new Float32Array(8);
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let mask = 0;
    for (let c = 0; c < 8; c++) { v[c] = g[idx(i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2))]; if (v[c] < 0) mask |= 1 << c; }
    if (mask === 0 || mask === 255) continue;
    let x = 0, y = 0, z = 0, n = 0;
    for (const [a, b] of E) {
      if ((v[a] < 0) === (v[b] < 0)) continue;
      const t = v[a] / (v[a] - v[b]);
      x += lerp(a & 1, b & 1, t); y += lerp((a >> 1) & 1, (b >> 1) & 1, t); z += lerp(a >> 2, b >> 2, t); n++;
    }
    vi[idx(i, j, k)] = pos.length / 3;
    pos.push(min[0] + (i + x / n) * res, min[1] + (j + y / n) * res, min[2] + (k + z / n) * res);
  }
  const quad = (a, b, c, d, flip) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; if (flip) ind.push(a, c, b, a, d, c); else ind.push(a, b, c, a, c, d); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const s = g[idx(i, j, k)] < 0;
    if (s !== g[idx(i + 1, j, k)] < 0) quad(vi[idx(i, j - 1, k - 1)], vi[idx(i, j, k - 1)], vi[idx(i, j, k)], vi[idx(i, j - 1, k)], !s);
    if (s !== g[idx(i, j + 1, k)] < 0) quad(vi[idx(i - 1, j, k - 1)], vi[idx(i - 1, j, k)], vi[idx(i, j, k)], vi[idx(i, j, k - 1)], !s);
    if (s !== g[idx(i, j, k + 1)] < 0) quad(vi[idx(i - 1, j - 1, k)], vi[idx(i, j - 1, k)], vi[idx(i, j, k)], vi[idx(i - 1, j, k)], !s);
  }
  const P = new Float32Array(pos), N = new Float32Array(pos.length), e = Math.min(0.002, res * 0.3);
  for (let q = 0; q < P.length; q += 3) {
    let x = P[q], y = P[q + 1], z = P[q + 2], gx = 0, gy = 0, gz = 0;
    for (let it = 0; it <= project; it++) {
      const a = f(x + e, y - e, z - e), b = f(x - e, y - e, z + e), c = f(x - e, y + e, z - e), d4 = f(x + e, y + e, z + e); gx = a - b - c + d4; gy = -a - b + c + d4; gz = -a + b - c + d4;
      const l = Math.hypot(gx, gy, gz) || 1;
      if (it < project) { const d = clamp(f(x, y, z) / Math.max(l / (4 * e), 0.4), -res * 0.6, res * 0.6); x -= gx / l * d; y -= gy / l * d; z -= gz / l * d; }
      gx /= l; gy /= l; gz /= l;
    }
    P[q] = x; P[q + 1] = y; P[q + 2] = z; N[q] = gx; N[q + 1] = gy; N[q + 2] = gz;
  }
  return { pos: P, nor: N, ind };
}
