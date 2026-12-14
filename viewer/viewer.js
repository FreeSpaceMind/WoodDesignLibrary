// 3D preview for woodplan models. Bundled to woodplan/assets/viewer.bundle.js and
// inlined into each generated project page. Expects window.WOODPLAN_MODEL:
//   { parts: [...], stains: [{name, color, strength}], stain: "<initial>" }
// Model units are inches with Z up; each part carries a column-major 4x4 matrix
// that places a unit-centred box or cylinder (rotations included).
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const model = window.WOODPLAN_MODEL;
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

const meshes = [];
const bounds = new THREE.Box3();
for (const p of model.parts) {
  const [sx, sy, sz] = p.size;
  let geo;
  if (p.shape === 'cylinder') {
    // CylinderGeometry runs along Y; turn it to the part's length axis.
    const la = p.axis;
    const others = [0, 1, 2].filter((i) => i !== la);
    geo = new THREE.CylinderGeometry(p.size[others[0]] / 2, p.size[others[0]] / 2, p.size[la], 40, 1, !!p.open);
    if (la === 0) geo.rotateZ(-Math.PI / 2);
    if (la === 2) geo.rotateX(Math.PI / 2);
  } else {
    geo = new THREE.BoxGeometry(sx, sy, sz);
  }
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(p.color),
    roughness: 0.75,
    transparent: p.opacity < 1,
    opacity: p.opacity,
    side: p.open ? THREE.DoubleSide : THREE.FrontSide,
    emissive: new THREE.Color(p.glow ? 0xffe2a8 : 0x000000),
    emissiveIntensity: p.glow ? 0.6 : 0,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.matrixAutoUpdate = false;
  mesh.matrix.fromArray(p.matrix);
  mesh.matrixWorldNeedsUpdate = true;
  mesh.castShadow = p.opacity >= 1;
  mesh.receiveShadow = true;
  mesh.userData = p;
  if (p.shape !== 'cylinder') {
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo),
      new THREE.LineBasicMaterial({ color: 0x5a4632, transparent: true, opacity: 0.45 })));
  }
  scene.add(mesh);
  mesh.updateMatrixWorld(true);
  meshes.push(mesh);
  bounds.expandByObject(mesh);
}

const center = bounds.getCenter(new THREE.Vector3());
const size = bounds.getSize(new THREE.Vector3());
controls.target.copy(center);
const dist = Math.max(size.x, size.y, size.z) * 2.2;
camera.position.set(center.x + dist * 0.6, center.y - dist * 0.8, center.z + dist * 0.25);

function resize() {
  const w = container.clientWidth, h = container.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

// Stain: recolour every stainable part.
let currentStain = null;
function setStain(name) {
  currentStain = model.stains.find((s) => s.name === name) || null;
  for (const m of meshes) {
    if (m.userData.stainable) m.material.color.set(blend(m.userData.color, currentStain));
  }
}
window.woodplanSetStain = setStain;
const stainSelect = document.getElementById('stain');
if (stainSelect) {
  for (const s of model.stains) stainSelect.add(new Option(s.name, s.name));
  stainSelect.value = model.stain;
  stainSelect.addEventListener('change', () => setStain(stainSelect.value));
}
setStain(model.stain);

// Click a part to see what it is.
const ray = new THREE.Raycaster();
const ptr = new THREE.Vector2();
let selected = null;
renderer.domElement.addEventListener('click', (e) => {
  const r = renderer.domElement.getBoundingClientRect();
  ptr.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ptr, camera);
  const hit = ray.intersectObjects(meshes.filter((m) => m.visible), false)[0];
  if (selected) selected.material.emissive.setHex(selected.userData.glow ? 0xffe2a8 : 0x000000);
  selected = hit ? hit.object : null;
  if (selected) {
    selected.material.emissive.setHex(0x3a6ea5);
    const p = selected.userData;
    info.innerHTML = `<b>${p.letter ? p.letter + ' · ' : ''}${p.label}</b><br>${p.dims}<br><span>${p.material}</span>`;
  } else {
    info.innerHTML = 'Click a part for details';
  }
});

for (const box of document.querySelectorAll('input[data-group]')) {
  box.addEventListener('change', () => {
    for (const m of meshes) if (m.userData.group === box.dataset.group) m.visible = box.checked;
  });
}

(function loop() {
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(loop);
})();
