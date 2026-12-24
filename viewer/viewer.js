// 3D viewer for woodplan models. Bundled to woodplan/assets/viewer.bundle.js and inlined into
// the generated pages. Exposes window.woodplan:
//   load(model)                 show a model: { parts: [...] } (replaces the current one)
//   setStain(stain | null)      { color: '#rrggbb', strength: 0..1 } applied to stainable parts
//   setGroupVisible(name, on)   show/hide a part group
//   setJoinery(on)              see-through wood with the dowels, screws and fasteners showing
//   setExplode(t)               0..1: pull the parts apart along the offsets the build worked out
//                               (part.explode, in gaps, times model.gaps inches); tenons and dowels
//                               float between their two parts, screws travel with the part they go through
//   playMotion(i)               play model.motions[i] out, or back if it is out; returns true when
//                               heading out. A motion is stages played in order, each moving some
//                               parts by `move` inches or turning them about a pivot; fasteners follow
//   resize()                    call after the container becomes visible
// Model units are inches with Z up; each part carries a column-major 4x4 matrix that places
// a unit-centred box or cylinder (rotations included).
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Brush, Evaluator, SUBTRACTION } from 'three-bvh-csg';

const container = document.getElementById('view');
const info = document.getElementById('info');

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.shadowMap.enabled = true;
container.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf4f1ec);
const camera = new THREE.PerspectiveCamera(35, 1, 0.5, 3000);
camera.up.set(0, 0, 1);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

const hemi = new THREE.HemisphereLight(0xffffff, 0x8a7a66, 1.6);
hemi.position.set(0, 0, 1);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(80, -60, 140);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -80, right: 80, top: 80, bottom: -80, far: 500 });
scene.add(sun);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(600, 600), new THREE.ShadowMaterial({ opacity: 0.18 }));
floor.receiveShadow = true;
scene.add(floor);

function hexToRgb(h) {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function blend(base, stain) {
  if (!stain || !stain.color) return base;
  const a = hexToRgb(base), b = hexToRgb(stain.color);
  return '#' + a.map((x, i) => Math.round(x + (b[i] - x) * stain.strength).toString(16).padStart(2, '0')).join('');
}

let meshes = [];
let joinMeshes = [];
let stain = null;
let selected = null;
let joineryMode = false;
let explodeT = 0;
let motions = [], motionT = [], motionTo = [], motionRaf = 0;
let gaps = [0, 0, 0];
let viewCenter = null;   // centre of the parts as last framed; the camera follows it as they explode

// ------------------------------------------------------------------ textures
// Procedural, so the page stays a single offline file. Textures are near-white grain patterns;
// the part's colour (species, blended with the stain) tints them.
function rng(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}
const FIG = {
  oak:    { bands: 7,  contrast: 0.22, wave: 0.035, pores: true,  streaks: 0.07 },
  walnut: { bands: 6,  contrast: 0.20, wave: 0.03,  pores: false, streaks: 0.12 },
  maple:  { bands: 5,  contrast: 0.07, wave: 0.025, pores: false, streaks: 0.04 },
  fir:    { bands: 8,  contrast: 0.36, wave: 0.05,  pores: false, streaks: 0.05 },
};
const texCache = {};
function canvasTex(key, w, h, draw) {
  if (texCache[key]) return texCache[key];
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return (texCache[key] = t);
}
// Side grain: u (x) runs along the grain, v (y) across it. One tile = 24" x 6".
function sideGrain(fig) {
  const f = FIG[fig] || FIG.maple;
  return canvasTex('side-' + fig, 1024, 256, (g, W, H) => {
    const r = rng(fig.length * 7919);
    const img = g.createImageData(W, H);
    const phase = [r() * 6, r() * 6, r() * 6];
    const pores = new Float32Array(W * H);
    if (f.pores) for (let k = 0; k < 2600; k++) {
      const x = r() * W, y = r() * H, len = 3 + r() * 10;
      for (let i = 0; i < len; i++) pores[((y | 0) * W + ((x + i) % W | 0))] = 0.18 + r() * 0.12;
    }
    const streak = new Float32Array(H);
    for (let y = 0; y < H; y++) streak[y] = (r() - 0.5) * f.streaks;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const u = x / W * Math.PI * 2, v = y / H;
        // Growth rings seen on the face: bands that wander slowly along the board.
        const wob = f.wave * (Math.sin(u + phase[0]) + 0.6 * Math.sin(2 * u + phase[1]) + 0.15 * Math.sin(3 * u + phase[2]))
          + 0.08 * Math.sin(v * Math.PI * 2 + Math.sin(u + phase[2]) * 0.6);   // rings drift apart and together
        const ring = (v + wob) * f.bands;
        const fr = ring - Math.floor(ring);
        const late = Math.pow(Math.max(0, Math.sin(fr * Math.PI)), 10) + 0.35 * Math.pow(Math.max(0, Math.sin(fr * Math.PI)), 2);   // a narrow darker latewood line per ring
        let k = 1 - f.contrast * late - streak[y] - pores[y * W + x] * 0.6;
        k = Math.max(0.45, Math.min(1.05, k));
        const i = (y * W + x) * 4;
        img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.round(255 * Math.min(1, k + 0.06));
        img.data[i + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
  });
}
// End grain: growth rings around a pith off to one side. One tile = 8" x 8".
function endGrain(fig) {
  const f = FIG[fig] || FIG.maple;
  return canvasTex('end-' + fig, 256, 256, (g, W, H) => {
    const img = g.createImageData(W, H);
    const cx = -W * 0.6, cy = H * 0.3;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const d = Math.hypot(x - cx, y - cy) / W * f.bands * 3;
      const fr = d - Math.floor(d);
      const k = 0.78 - f.contrast * 0.8 * Math.pow(Math.sin(fr * Math.PI), 8);
      const i = (y * W + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.round(235 * k);
      img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  });
}
// Plywood edge: alternating plies across the thickness (v = 0..1 over the panel).
function plyEdge() {
  return canvasTex('ply-edge', 256, 64, (g, W, H) => {
    const n = 7;
    for (let k = 0; k < n; k++) {
      const face = k === 0 || k === n - 1;
      g.fillStyle = face ? '#ececec' : (k % 2 ? '#d2d2d2' : '#f2f2f2');
      g.fillRect(0, k * H / n, W, H / n + 1);
      g.fillStyle = 'rgba(80,80,80,0.35)';
      g.fillRect(0, (k + 1) * H / n - 0.6, W, 1.2);
    }
  });
}
function brushed() {
  return canvasTex('steel', 512, 128, (g, W, H) => {
    const r = rng(42);
    g.fillStyle = '#d8d8d8'; g.fillRect(0, 0, W, H);
    for (let k = 0; k < 900; k++) {
      const v = 190 + r() * 60 | 0;
      g.fillStyle = `rgba(${v},${v},${v},0.5)`;
      g.fillRect(r() * W, r() * H, 40 + r() * 200, 1);
    }
  });
}

// Planar UVs per triangle, chosen by which way the triangle faces relative to the grain, and
// triangles regrouped as 0 = face grain, 1 = end grain, 2 = plywood edge.
function grainUVs(geo, p) {
  geo = geo.index ? geo.toNonIndexed() : geo;
  geo.computeVertexNormals();
  geo.computeBoundingBox();
  const pos = geo.attributes.position, nor = geo.attributes.normal;
  const g = p.shape === 'prism' ? 0 : p.grain, t = p.shape === 'prism' ? 2 : p.thick;
  const ply = p.figure.startsWith('ply-');
  const lo = geo.boundingBox.min.toArray(), hi = geo.boundingBox.max.toArray();
  const T = hi[t] - lo[t] || 1;
  const nTri = pos.count / 3;
  const buckets = [[], [], []];
  for (let tri = 0; tri < nTri; tri++) {
    const n = [0, 0, 0];
    for (let k = 0; k < 3; k++) { n[0] += nor.getX(tri * 3 + k); n[1] += nor.getY(tri * 3 + k); n[2] += nor.getZ(tri * 3 + k); }
    const len = Math.hypot(...n) || 1;
    const a = n.map((x) => Math.abs(x / len));
    let cls = 0;
    if (a[g] > 0.7) cls = 1;
    else if (ply && a[t] < 0.7) cls = 2;
    buckets[cls].push([tri, a]);
  }
  const P = [], N = [], U = [];
  const out = new THREE.BufferGeometry();
  let start = 0;
  buckets.forEach((list, cls) => {
    for (const [tri, a] of list) {
      const normal = a.indexOf(Math.max(...a));
      for (let k = 0; k < 3; k++) {
        const i = tri * 3 + k;
        const q = [pos.getX(i), pos.getY(i), pos.getZ(i)];
        P.push(...q); N.push(nor.getX(i), nor.getY(i), nor.getZ(i));
        const other = [0, 1, 2].find((ax) => ax !== normal && ax !== g);
        if (cls === 0) {
          let v = q[other] / 6;
          if (p.shape === 'cylinder') {
            const [b0, b1] = [0, 1, 2].filter((ax) => ax !== g);
            v = Math.atan2(q[b0], q[b1]) * (hi[b0] - lo[b0]) / 2 / 6;
          }
          U.push(q[g] / 32, v * 6 / 10 + (p.seed || 0));
        } else if (cls === 1) {
          const [e0, e1] = [0, 1, 2].filter((ax) => ax !== g);
          U.push((q[e0] - lo[e0]) / 8, (q[e1] - lo[e1]) / 8);
        } else {
          const along = [0, 1, 2].find((ax) => ax !== normal && ax !== t);
          U.push(q[along] / 24, (q[t] - lo[t]) / T);
        }
      }
    }
    out.addGroup(start, list.length * 3, cls);
    start += list.length * 3;
  });
  out.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  out.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  out.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  return out;
}

function woodMaterials(p) {
  const fig = p.figure.replace('ply-', '');
  const side = sideGrain(fig), end = endGrain(fig);
  const mk = (map) => new THREE.MeshStandardMaterial({ color: new THREE.Color(p.color), map, roughness: 0.72 });
  return [mk(side), mk(end), mk(p.figure.startsWith('ply-') ? plyEdge() : side)];
}

// Notches, dados, cutouts and holes, subtracted from the board. Each cut is a convex outline swept
// along `dir`; the build already pushed it a hair past the board's faces.
const csg = new Evaluator();
csg.attributes = ['position', 'normal'];
csg.useGroups = false;
function prismGeometry(pts, dir) {
  const n = pts.length, top = pts.map((q) => q.map((x, i) => x + dir[i]));
  const P = [];
  const tri = (a, b, c) => P.push(...a, ...b, ...c);
  for (let i = 1; i < n - 1; i++) { tri(pts[0], pts[i + 1], pts[i]); tri(top[0], top[i], top[i + 1]); }
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    tri(pts[i], pts[j], top[j]); tri(pts[i], top[j], top[i]);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  // The outline may wind either way: flip the triangles if the solid came out inside-out.
  g.computeBoundingBox();
  const c = g.boundingBox.getCenter(new THREE.Vector3());
  const a = new THREE.Vector3(...P.slice(0, 3)), b = new THREE.Vector3(...P.slice(3, 6)), d = new THREE.Vector3(...P.slice(6, 9));
  const nrm = b.clone().sub(a).cross(d.clone().sub(a));
  if (nrm.dot(a.clone().sub(c)) < 0) {
    for (let i = 0; i < P.length; i += 9) for (let k = 0; k < 3; k++) [P[i + 3 + k], P[i + 6 + k]] = [P[i + 6 + k], P[i + 3 + k]];
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  }
  g.computeVertexNormals();
  return g;
}
function cutAway(geo, cuts) {
  geo = geo.toNonIndexed(); geo.deleteAttribute('uv');
  let brush = new Brush(geo);
  brush.updateMatrixWorld();
  for (const c of cuts) {
    const cutter = new Brush(prismGeometry(c.pts, c.dir));
    cutter.updateMatrixWorld();
    brush = csg.evaluate(brush, cutter, SUBTRACTION);
  }
  return brush.geometry;
}

// Edges where the surface turns by more than `deg`. Like EdgesGeometry, but a cut-away mesh has
// T-junctions (one side of an edge split where the other isn't), which EdgesGeometry draws as edges
// across flat faces. Here an unshared edge is matched with the collinear edges facing it instead.
function featureEdges(geo, deg) {
  const pos = geo.attributes.position, cos = Math.cos(deg * Math.PI / 180);
  const P = (i) => [pos.getX(i), pos.getY(i), pos.getZ(i)];
  const key = (q) => q.map((x) => Math.round(x * 1e3)).join(',');
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const unit = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); };
  const edges = new Map();
  for (let t = 0; t < pos.count; t += 3) {
    const v = [P(t), P(t + 1), P(t + 2)];
    const n = unit(cross(sub(v[1], v[0]), sub(v[2], v[0])));
    if (!n.some((x) => x)) continue;                       // degenerate sliver
    for (let k = 0; k < 3; k++) {
      const a = v[k], b = v[(k + 1) % 3], ka = key(a), kb = key(b);
      if (ka === kb) continue;
      const id = ka < kb ? ka + '|' + kb : kb + '|' + ka;
      if (!edges.has(id)) edges.set(id, { a, b, ns: [] });
      edges.get(id).ns.push(n);
    }
  }
  const out = [], loose = [];
  for (const e of edges.values()) {
    if (e.ns.length === 2) { if (dot(e.ns[0], e.ns[1]) < cos) out.push(...e.a, ...e.b); }
    else loose.push(e);
  }
  // Unshared edges: group by the line they lie on, then each one is a crease only if an overlapping
  // edge on that line belongs to a face at an angle to its own.
  const lines = new Map();
  for (const e of loose) {
    const d = unit(sub(e.b, e.a));
    const s = d.find((x) => Math.abs(x) > 1e-6) < 0 ? -1 : 1;
    const dd = d.map((x) => x * s + 0);
    const foot = sub(e.a, dd.map((x) => x * dot(e.a, dd)));
    const k = key(dd.map((x) => x * 10)) + '@' + key(foot);
    e.t = [dot(e.a, dd), dot(e.b, dd)].sort((x, y) => x - y);
    if (!lines.has(k)) lines.set(k, []);
    lines.get(k).push(e);
  }
  for (const group of lines.values()) {
    for (const e of group) {
      const n = e.ns[0];
      const flat = group.some((f) => f !== e && f.t[0] < e.t[1] - 1e-4 && e.t[0] < f.t[1] - 1e-4 && dot(f.ns[0], n) >= cos);
      if (!flat) out.push(...e.a, ...e.b);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(out, 3));
  return g;
}

function makeMesh(p, idx) {
  let geo;
  if (p.shape === 'prism') {
    const shape = new THREE.Shape(p.profile.map(([x, y]) => new THREE.Vector2(x, y)));
    for (const h of p.holes || []) shape.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))));
    geo = new THREE.ExtrudeGeometry(shape, { depth: p.depth, bevelEnabled: false });
    if (p.cuts && p.cuts.length) geo = cutAway(geo, p.cuts);
  } else if (p.shape === 'cylinder') {
    const la = p.axis;
    const d = p.size[[0, 1, 2].find((i) => i !== la)];
    geo = new THREE.CylinderGeometry(d / 2, d / 2, p.size[la], 40, 1, !!p.open);
    if (la === 0) geo.rotateZ(-Math.PI / 2);
    if (la === 2) geo.rotateX(Math.PI / 2);
  } else {
    geo = new THREE.BoxGeometry(...p.size);
    if (p.cuts && p.cuts.length) geo = cutAway(geo, p.cuts);
  }
  const wood = p.figure && p.figure !== 'steel' && p.opacity >= 1;
  let mat;
  if (wood) {
    p.seed = (idx * 0.37) % 1;                     // each board starts at a different place in the grain
    geo = grainUVs(geo, p);
    mat = woodMaterials(p);
  } else {
    mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(p.color), roughness: p.figure === 'steel' ? 0.38 : 0.75,
      metalness: p.figure === 'steel' ? 0.75 : 0, map: p.figure === 'steel' ? brushed() : null,
      transparent: p.opacity < 1, opacity: p.opacity,
      side: p.open ? THREE.DoubleSide : THREE.FrontSide,
      emissive: new THREE.Color(p.glow ? 0xffe2a8 : 0x000000), emissiveIntensity: p.glow ? 0.6 : 0,
    });
  }
  const mesh = new THREE.Mesh(geo, mat);
  mesh.matrixAutoUpdate = false;
  mesh.matrix.fromArray(p.matrix);
  mesh.castShadow = p.opacity >= 1;
  mesh.receiveShadow = true;
  mesh.userData = p;
  if (p.shape !== 'cylinder') {
    // A higher threshold keeps the facets of arcs from drawing as edges.
    mesh.add(new THREE.LineSegments(p.cuts && p.cuts.length ? featureEdges(geo, 30)
      : new THREE.EdgesGeometry(geo, p.shape === 'prism' ? 15 : 1),
      new THREE.LineBasicMaterial({ color: 0x5a4632, transparent: true, opacity: 0.3 })));
  }
  return mesh;
}
const mats = (m) => (Array.isArray(m.material) ? m.material : [m.material]);

// ------------------------------------------------------------------ joinery
const markMat = new THREE.MeshBasicMaterial({ color: 0x2a2018, side: THREE.DoubleSide });
const recessMat = new THREE.MeshBasicMaterial({ color: 0x6b5a48, side: THREE.DoubleSide });
function joineryMeshes(model) {
  const out = [];
  for (const p of model.parts) for (const mk of p.marks || []) {
    const pts = mk.pts.map((q) => new THREE.Vector3(...q));
    const c = pts.reduce((a, b) => a.add(b), new THREE.Vector3()).multiplyScalar(1 / pts.length);
    const P = [];
    for (let i = 0; i < pts.length; i++) P.push(...c.toArray(), ...pts[i].toArray(), ...pts[(i + 1) % pts.length].toArray());
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    const m = new THREE.Mesh(g, mk.kind === 'recess' ? recessMat : markMat);
    m.userData = { group: p.group, mark: true, ia: model.parts.indexOf(p) };
    out.push(m);
  }
  for (const j of model.joints || []) {
    const a = new THREE.Vector3(...j.a), b = new THREE.Vector3(...j.b);
    const len = a.distanceTo(b);
    let geo, mat;
    if (j.kind === 'tenon') {
      // A flat, round-edged key: width along wdir, thickness across, length from a to b.
      const shape = new THREE.Shape();
      const hw = j.w / 2, r = j.d / 2;
      shape.absarc(0, hw - r, r, 0, Math.PI, false);
      shape.absarc(0, -hw + r, r, Math.PI, Math.PI * 2, false);
      geo = new THREE.ExtrudeGeometry(shape, { depth: len, bevelEnabled: false });
      geo.translate(0, 0, -len / 2);
      mat = new THREE.MeshStandardMaterial({ color: 0xe9cf9c, roughness: 0.8 });
      const m = new THREE.Mesh(geo, mat);
      m.position.copy(a.clone().add(b).multiplyScalar(0.5));
      const z = b.clone().sub(a).normalize(), y = new THREE.Vector3(...j.wdir), x = y.clone().cross(z);
      m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
      m.userData = { group: j.group, fastener: true, ia: j.ia, ib: j.ib, base: m.position.clone() };
      out.push(m);
      continue;
    }
    if (j.kind === 'fig8') {
      // A flat steel 8: one lobe sits flush in the recess in the apron (screwed down into it), the
      // other reaches past the apron's face and is screwed up into the top. Top face on the joint plane.
      const t = 0.09, r = j.d * 0.45, L = len, lift = 0.02;   // lift: just proud of the recess mark
      const shape = new THREE.Shape();
      const k = Math.acos(Math.min(1, (L / 2) / (r * 1.3)));    // where the lobes meet, leaving a waist
      shape.absarc(0, 0, r, k, 2 * Math.PI - k, false);
      shape.absarc(L, 0, r, Math.PI + k, Math.PI - k + 2 * Math.PI, false);
      for (const cx of [0, L]) {
        const h = new THREE.Path(); h.absarc(cx, 0, 0.09, 0, 2 * Math.PI, true); shape.holes.push(h);
      }
      const plate = new THREE.ExtrudeGeometry(shape, { depth: t, bevelEnabled: false, curveSegments: 20 });
      plate.translate(0, 0, lift - t);
      const steel = new THREE.MeshStandardMaterial({ color: 0x9a9a9a, metalness: 0.7, roughness: 0.4 });
      const g = new THREE.Group();
      g.add(new THREE.Mesh(plate, steel));
      // Screw heads: down into the apron at the first lobe, up into the top at the second.
      const screwMat = new THREE.MeshStandardMaterial({ color: 0x6e7176, metalness: 0.7, roughness: 0.35 });
      for (const [cx, dir] of [[0, -1], [L, 1]]) {
        const s = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.6, 10), screwMat);
        s.rotation.x = Math.PI / 2;
        s.position.set(cx, 0, lift + (dir > 0 ? 0.3 : -0.3 - t));
        const head = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.05, 14), screwMat);
        head.rotation.x = Math.PI / 2;
        head.position.set(cx, 0, lift + (dir > 0 ? -t - 0.025 : 0.025));
        g.add(s, head);
      }
      const n = new THREE.Vector3(...(j.n || [0, 0, 1]));
      const x = b.clone().sub(a).normalize(), y = n.clone().cross(x);
      g.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, n));
      g.position.copy(a);
      g.userData = { group: j.group, fastener: true, ia: j.ia, ib: j.ia, base: g.position.clone() };
      out.push(g);
      continue;
    } else {
      geo = new THREE.CylinderGeometry(j.d / 2, j.d / 2, len, 12);
      mat = j.kind === 'dowel'
        ? new THREE.MeshStandardMaterial({ color: 0xe6c690, roughness: 0.8 })
        : new THREE.MeshStandardMaterial({ color: 0x8c8f94, metalness: 0.7, roughness: 0.35 });
    }
    const m = new THREE.Mesh(geo, mat);
    m.position.copy(a.clone().add(b).multiplyScalar(0.5));
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    if (j.kind === 'fig8') m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1));
    // Dowels float between their two parts; screws and figure-8s travel with the part they go through.
    m.userData = { group: j.group, fastener: true, ia: j.ia, ib: j.kind === 'dowel' ? j.ib : j.ia, base: m.position.clone() };
    out.push(m);
  }
  return out;
}

function applyJoineryMode() {
  for (const m of meshes) for (const mt of mats(m)) {
    if (!m.userData.figure || m.userData.figure === 'steel' || m.userData.opacity < 1) continue;
    mt.transparent = joineryMode;
    mt.opacity = joineryMode ? 0.28 : 1;
    mt.depthWrite = !joineryMode;
    mt.needsUpdate = true;
  }
  for (const m of joinMeshes) if (m.userData.fastener) m.visible = fastenersOn() && groupOn(m.userData.group);
}
const fastenersOn = () => joineryMode || explodeT > 0;

function partOffset(i) {
  const p = meshes[i]?.userData;
  if (!p || !p.explode) return new THREE.Vector3();
  return new THREE.Vector3(p.explode[0] * gaps[0], p.explode[1] * gaps[1], p.explode[2] * gaps[2]).multiplyScalar(explodeT);
}
// Where part i has got to in the motions: a 4x4 transform, applied before the explode offset.
const AXES = { x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 1, 0), z: new THREE.Vector3(0, 0, 1) };
function motionMatrix(i) {
  const M = new THREE.Matrix4();
  motions.forEach((mo, k) => {
    const t = motionT[k];
    if (!t) return;
    mo.stages.forEach((st, s) => {
      const p = Math.min(Math.max(t - s, 0), 1);
      if (!p || !st.parts.includes(i)) return;
      const e = p * p * (3 - 2 * p);     // ease in and out
      const S = new THREE.Matrix4();
      if (st.move) S.makeTranslation(st.move[0] * e, st.move[1] * e, st.move[2] * e);
      else {
        const [px, py, pz] = st.turn.pivot;
        S.makeTranslation(px, py, pz)
          .multiply(new THREE.Matrix4().makeRotationAxis(AXES[st.turn.axis], THREE.MathUtils.degToRad(st.turn.deg * e)))
          .multiply(new THREE.Matrix4().makeTranslation(-px, -py, -pz));
      }
      M.premultiply(S);
    });
  });
  return M;
}
function applyExplode(pan = true) {
  meshes.forEach((m, i) => {
    const o = partOffset(i);
    m.matrix.fromArray(m.userData.matrix).premultiply(motionMatrix(i));
    m.matrix.elements[12] += o.x; m.matrix.elements[13] += o.y; m.matrix.elements[14] += o.z;
    m.matrixWorldNeedsUpdate = true;
  });
  for (const m of joinMeshes) {
    const u = m.userData;
    if (u.ia === undefined) continue;
    const o = partOffset(u.ia).add(partOffset(u.ib ?? u.ia)).multiplyScalar(0.5);
    if (!u.base0) { m.updateMatrix(); u.base0 = m.matrix.clone(); m.matrixAutoUpdate = false; }
    m.matrix.copy(u.base0).premultiply(motionMatrix(u.ia));
    m.matrix.elements[12] += o.x; m.matrix.elements[13] += o.y; m.matrix.elements[14] += o.z;
    m.matrixWorldNeedsUpdate = true;
  }
  if (!pan) return;
  // Pan with the piece so a tall exploded view stays framed (zoom is left alone).
  const box = new THREE.Box3();
  for (const m of meshes) { m.updateMatrixWorld(true); box.expandByObject(m); }
  const c = box.getCenter(new THREE.Vector3());
  if (viewCenter) {
    const d = c.clone().sub(viewCenter);
    camera.position.add(d);
    controls.target.add(d);
  }
  viewCenter = c;
}
function setExplode(t) {
  explodeT = t;
  applyExplode();
  applyJoineryMode();
}
const hidden = new Set();
const groupOn = (g) => !hidden.has(g);
function setJoinery(on) { joineryMode = on; applyJoineryMode(); }

function load(model) {
  for (const m of [...meshes, ...joinMeshes]) {
    scene.remove(m);
    m.traverse((o) => { o.geometry?.dispose(); });
  }
  meshes = [];
  joinMeshes = [];
  hidden.clear();
  selected = null;
  if (info) info.innerHTML = 'Tap a part for details';
  const bounds = new THREE.Box3();
  model.parts.forEach((p, i) => {
    const mesh = makeMesh(p, i);
    scene.add(mesh);
    mesh.updateMatrixWorld(true);
    meshes.push(mesh);
    bounds.expandByObject(mesh);
  });
  joinMeshes = joineryMeshes(model);
  for (const m of joinMeshes) scene.add(m);
  motions = model.motions || [];
  motionT = motions.map(() => 0);
  motionTo = motions.map(() => 0);
  gaps = model.gaps || [0, 0, 0];
  const center = bounds.getCenter(new THREE.Vector3());
  viewCenter = null;
  const size = bounds.getSize(new THREE.Vector3());
  controls.target.copy(center);
  const dist = Math.max(size.x, size.y, size.z) * 2.2;
  camera.position.set(center.x + dist * 0.6, center.y - dist * 0.8, center.z + dist * 0.25);
  viewCenter = center.clone();
  applyExplode();
  applyJoineryMode();
  setStain(stain);
  resize();
}

function setStain(s) {
  stain = s;
  for (const m of meshes) if (m.userData.stainable) for (const mt of mats(m)) mt.color.set(blend(m.userData.color, stain));
}

function setGroupVisible(group, on) {
  if (on) hidden.delete(group); else hidden.add(group);
  for (const m of meshes) if (m.userData.group === group) m.visible = on;
  for (const m of joinMeshes) if (m.userData.group === group) m.visible = on && (m.userData.mark || fastenersOn());
}

function resize() {
  const w = container.clientWidth, h = container.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

const ray = new THREE.Raycaster();
const ptr = new THREE.Vector2();
renderer.domElement.addEventListener('click', (e) => {
  const r = renderer.domElement.getBoundingClientRect();
  ptr.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ptr, camera);
  const hit = ray.intersectObjects(meshes.filter((m) => m.visible), false)[0];
  if (selected) for (const mt of mats(selected)) mt.emissive.setHex(selected.userData.glow ? 0xffe2a8 : 0x000000);
  selected = hit ? hit.object : null;
  if (!info) return;
  if (selected) {
    for (const mt of mats(selected)) mt.emissive.setHex(0x3a6ea5);
    const p = selected.userData;
    info.innerHTML = `<b>${p.letter ? p.letter + ' · ' : ''}${p.label}</b><br>${p.dims}<br><span>${p.material}</span>`;
  } else {
    info.innerHTML = 'Tap a part for details';
  }
});

function playMotion(i) {
  const n = motions[i].stages.length;
  motionTo[i] = motionTo[i] > 0 ? 0 : n;
  if (!motionRaf) {
    let last = performance.now();
    const step = (now) => {
      const dt = (now - last) / 1000;
      last = now;
      let busy = false;
      motionT.forEach((t, k) => {
        if (t === motionTo[k]) return;
        const d = dt / 0.8;            // a stage takes 0.8 s
        motionT[k] = t < motionTo[k] ? Math.min(t + d, motionTo[k]) : Math.max(t - d, motionTo[k]);
        busy = true;
      });
      applyExplode(false);
      motionRaf = busy ? requestAnimationFrame(step) : 0;
    };
    motionRaf = requestAnimationFrame(step);
  }
  return motionTo[i] > 0;
}

(function loop() {
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(loop);
})();

window.woodplan = { load, setStain, setGroupVisible, setJoinery, setExplode, playMotion, resize, blend };
window.dispatchEvent(new Event('woodplan-ready'));
