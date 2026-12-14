// 3D preview for woodplan models. Bundled to woodplan/assets/viewer.bundle.js
// and inlined into each generated preview.html. Expects window.WOODPLAN_MODEL.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const model = window.WOODPLAN_MODEL;
const container = document.getElementById('view');
const info = document.getElementById('info');

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.shadowMap.enabled = true;
container.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf4f1ec);

// Model units are inches, Z up. three.js is Y up, so map (x, y, z) -> (x, z, y).
const camera = new THREE.PerspectiveCamera(35, 1, 0.5, 2000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7a66, 1.6));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(60, 120, 80);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, far: 400 });
scene.add(sun);

const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(400, 400),
  new THREE.ShadowMaterial({ opacity: 0.18 })
);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

const meshes = [];
const bounds = new THREE.Box3();
for (const p of model.parts) {
  const [x, y, z] = p.origin;
  const [dx, dy, dz] = p.size;
  const geo = new THREE.BoxGeometry(dx, dz, dy);
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(p.color),
    roughness: 0.75,
    transparent: p.opacity < 1,
    opacity: p.opacity,
    emissive: p.glow ? new THREE.Color(0xffe2a8) : new THREE.Color(0x000000),
    emissiveIntensity: p.glow ? 0.6 : 0,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set(x + dx / 2, z + dz / 2, y + dy / 2);
  mesh.castShadow = p.opacity >= 1;
  mesh.receiveShadow = true;
  mesh.userData = p;
  const edges = new THREE.LineSegments(
    new THREE.EdgesGeometry(geo),
    new THREE.LineBasicMaterial({ color: 0x5a4632, transparent: true, opacity: 0.45 })
  );
  mesh.add(edges);
  scene.add(mesh);
  meshes.push(mesh);
  bounds.expandByObject(mesh);
}

const center = bounds.getCenter(new THREE.Vector3());
const size = bounds.getSize(new THREE.Vector3());
controls.target.copy(center);
const dist = Math.max(size.x, size.y, size.z) * 1.9;
camera.position.set(center.x + dist * 0.55, center.y + dist * 0.25, center.z + dist * 0.8);

function resize() {
  const w = container.clientWidth, h = container.clientHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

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
    info.innerHTML = `<b>${p.label}</b><br>${p.dims}<br><span>${p.material}</span>`;
  } else {
    info.innerHTML = 'Click a part for details';
  }
});

// Toggles for part groups (e.g. hide the shade to see inside).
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
