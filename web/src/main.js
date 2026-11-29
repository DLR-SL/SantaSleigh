import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import parts from './parts.json';

const MODELS = import.meta.env.BASE_URL + 'models/';

const PALETTE = {
  sleigh_red: [0xa50f26, 0.35, 0.15], gold: [0xd9a93a, 0.3, 0.9], velvet: [0x6d0b1c, 0.9, 0.0],
  santa_red: [0xcf2027, 0.75, 0.0], black: [0x161616, 0.5, 0.1], skin: [0xf2c6a4, 0.7, 0.0],
  rosy: [0xe27f7a, 0.6, 0.0], white: [0xf6f4ee, 0.95, 0.0], sack: [0x9b7448, 0.95, 0.0],
  gift_green: [0x1d7a3b, 0.5, 0.0], gift_blue: [0x2252a3, 0.5, 0.0], gift_purple: [0x6a3c9e, 0.5, 0.0],
  fur: [0x8b5a32, 0.85, 0.0], fur_dark: [0x5c391d, 0.85, 0.0], antler: [0xdcc59a, 0.6, 0.0],
  hoof: [0x2a1e16, 0.6, 0.0], leather: [0x5a341a, 0.7, 0.0], rudolph_red: [0xc00000, 0.3, 0.0],
};
const params = new URLSearchParams(location.search);
const view = params.get('view') || 'front';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.1;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
// night sky gradient
const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false,
  uniforms: { top: { value: new THREE.Color(0x03081c) }, bottom: { value: new THREE.Color(0x1b3266) } },
  vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 bottom; varying vec3 p; void main(){ float t = clamp(p.y*1.6+0.1,0.0,1.0); gl_FragColor = vec4(mix(bottom, top, t),1.0); }',
}));
scene.add(sky);
// stars
{
  const n = 1500, pos = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    const u = Math.random() * 2 * Math.PI, v = Math.acos(Math.random() * 0.95);
    pos.set([300 * Math.sin(v) * Math.cos(u), 300 * Math.cos(v), 300 * Math.sin(v) * Math.sin(u)], 3 * i);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  scene.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 1.2, sizeAttenuation: false })));
}
// moon
const moon = new THREE.Mesh(new THREE.SphereGeometry(9, 32, 16), new THREE.MeshBasicMaterial({ color: 0xfff4d6 }));
moon.position.set(-120, 85, -210); scene.add(moon);
// snowy ground
const ground = new THREE.Mesh(new THREE.CircleGeometry(160, 96),
  new THREE.MeshStandardMaterial({ color: 0xe8eef8, roughness: 1.0 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
// falling snow
const snowN = 3000, snowPos = new Float32Array(3 * snowN);
for (let i = 0; i < snowN; i++) snowPos.set([(Math.random() - 0.5) * 60, Math.random() * 20, (Math.random() - 0.5) * 40], 3 * i);
const snowGeo = new THREE.BufferGeometry(); snowGeo.setAttribute('position', new THREE.BufferAttribute(snowPos, 3));
const flake = document.createElement('canvas'); flake.width = flake.height = 32;
{ const c = flake.getContext('2d'); const g = c.createRadialGradient(16, 16, 0, 16, 16, 16);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 32, 32); }
const snow = new THREE.Points(snowGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 0.08, map: new THREE.CanvasTexture(flake),
  transparent: true, depthWrite: false }));
snow.position.x = -6;
scene.add(snow);

scene.add(new THREE.HemisphereLight(0x9bb4ff, 0x2a2440, 1.1));
const moonLight = new THREE.DirectionalLight(0xdfe8ff, 2.2);
moonLight.position.set(-14, 22, 16); moonLight.castShadow = true;
moonLight.shadow.mapSize.set(2048, 2048);
Object.assign(moonLight.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 80 });
moonLight.target.position.set(-6, 0, 0);
scene.add(moonLight, moonLight.target);
const warm = new THREE.PointLight(0xffb060, 25, 12); warm.position.set(1.0, 3.5, 2.5); scene.add(warm);

// CPACS: x aft, y right, z up  ->  three.js: y up
const model = new THREE.Group();
model.rotation.x = -Math.PI / 2;
scene.add(model);

const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.1, 1000);
// keep the horizontal field of view of a 16:10 screen on narrow (portrait) screens
function fitFov() {
  const hfov = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(17.5)) * 1.6);
  const vfov = 2 * Math.atan(Math.tan(hfov / 2) / camera.aspect);
  camera.fov = Math.min(80, Math.max(35, THREE.MathUtils.radToDeg(vfov)));
  camera.updateProjectionMatrix();
}
fitFov();
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
const VIEWS = {   // camera position, target (three.js coordinates)
  hero: [[9.5, 3.6, 11.5], [-4.5, 1.2, 0]],
  front: [[-22, 3.4, 9.5], [-7, 1.6, 0]],
  face: [[-1.2, 2.4, 1.6], [1.4, 1.75, 0]],
  side: [[-6.5, 2.2, 21], [-6.5, 1.4, 0]],
  santa: [[3.8, 2.6, 4.2], [1.4, 1.5, 0]],
  rudolph: [[-19.5, 2.8, 4.5], [-15.2, 2.2, 0]],
  top: [[-6, 26, 0.01], [-6, 0, 0]],
};
// camera flights between the views: position and target are blended with an ease-in-out curve
let flight = null;
function setView(name, animate = false) {
  const [cp, ct] = VIEWS[name] || VIEWS.front;
  const toPos = new THREE.Vector3(...cp), toTarget = new THREE.Vector3(...ct);
  if (!animate) {
    camera.position.copy(toPos); controls.target.copy(toTarget); controls.update();
    return;
  }
  const dist = camera.position.distanceTo(toPos) + controls.target.distanceTo(toTarget);
  flight = { t: 0, duration: THREE.MathUtils.clamp(0.9 + dist / 25, 1.2, 2.8),
             fromPos: camera.position.clone(), fromTarget: controls.target.clone(), toPos, toTarget };
}
function fly(dt) {
  if (!flight) return;
  flight.t = Math.min(1, flight.t + dt / flight.duration);
  const k = flight.t < 0.5 ? 4 * flight.t ** 3 : 1 - (-2 * flight.t + 2) ** 3 / 2;   // easeInOutCubic
  camera.position.lerpVectors(flight.fromPos, flight.toPos, k);
  controls.target.lerpVectors(flight.fromTarget, flight.toTarget, k);
  if (flight.t >= 1) flight = null;
}
controls.addEventListener('start', () => { flight = null; });   // the user takes over
setView(view);
const LABELS = { front: 'Team', hero: 'Sleigh', face: 'Santa', rudolph: 'Rudolph', side: 'Side', top: 'Top' };
for (const [k, label] of Object.entries(LABELS)) {
  const b = document.createElement('button'); b.textContent = label; b.onclick = () => setView(k, true);
  document.getElementById('views').appendChild(b);
}
if (params.has('clean')) for (const id of ['views', 'hint', 'download', 'info']) document.getElementById(id).remove();

const mats = {};
function material(key) {
  if (!mats[key]) {
    const [c, rough, metal] = PALETTE[key] || [0xff00ff, 0.5, 0];
    mats[key] = new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal });
    if (key === 'rudolph_red') { mats[key].emissive = new THREE.Color(0xff0000); mats[key].emissiveIntensity = 0.7; }
  }
  return mats[key];
}

// ---------------------------------------------------------------- geometry
// models.bin holds one block per solid (float32 vertices, uint32 triangles), index.json the offsets.
// Solids are merged per animation group (each reindeer, the sleigh) and colour: few draw calls.
async function fetchWithProgress(url, label) {
  const res = await fetch(url);
  const total = +res.headers.get('Content-Length') || 0;
  if (!res.body || !total) return res.arrayBuffer();
  const reader = res.body.getReader(), chunks = []; let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value); got += value.length;
    label.textContent = `loading geometry … ${Math.round(100 * got / total)} %`;
  }
  const out = new Uint8Array(got); let o = 0;
  for (const c of chunks) { out.set(c, o); o += c.length; }
  return out.buffer;
}
const loadLabel = document.getElementById('load');
const [index, buf] = await Promise.all([
  fetch(MODELS + 'index.json').then(r => r.json()),
  fetchWithProgress(MODELS + 'models.bin', loadLabel),
]);

const batches = new Map();          // "group|color" -> {group, color, blocks: []}
for (const e of index) {
  const info = parts[e.uid] || {};
  const color = info.colors ? info.colors[e.part] : info.color;
  const group = info.group || 'sleigh';
  const key = group + '|' + color;
  if (!batches.has(key)) batches.set(key, { group, color, blocks: [] });
  batches.get(key).blocks.push(e);
}
const groups = {};                  // animation group -> THREE.Group
const pickRanges = new Map();       // mesh -> [{start, count, uid}]
const partRanges = {};              // uid -> [{mesh, start, count}]
for (const { group, color, blocks } of batches.values()) {
  const nv = blocks.reduce((n, e) => n + e.verts, 0), nt = blocks.reduce((n, e) => n + e.tris, 0);
  const pos = new Float32Array(3 * nv), idx = new Uint32Array(3 * nt);
  const ranges = []; let v0 = 0, t0 = 0;
  for (const e of blocks) {
    pos.set(new Float32Array(buf, e.offset, 3 * e.verts), 3 * v0);
    const tri = new Uint32Array(buf, e.offset + 12 * e.verts, 3 * e.tris);
    for (let i = 0; i < tri.length; i++) idx[3 * t0 + i] = tri[i] + v0;
    const last = ranges[ranges.length - 1];
    if (last && last.uid === e.uid) last.count += 3 * e.tris;
    else ranges.push({ start: 3 * t0, count: 3 * e.tris, uid: e.uid });
    v0 += e.verts; t0 += e.tris;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeVertexNormals();
  const mesh = new THREE.Mesh(g, material(color));
  mesh.castShadow = mesh.receiveShadow = true;
  if (!groups[group]) { groups[group] = new THREE.Group(); groups[group].name = group; model.add(groups[group]); }
  groups[group].add(mesh);
  pickRanges.set(mesh, ranges);
  for (const r of ranges) (partRanges[r.uid] ||= []).push({ mesh, start: r.start, count: r.count });
}
loadLabel.remove();

// Rudolph's nose glows
if (partRanges.rudolph_nose) {
  const { mesh } = partRanges.rudolph_nose[0];
  mesh.geometry.computeBoundingSphere();
  const glow = new THREE.PointLight(0xff2a10, 0.6, 0.6);
  glow.position.copy(mesh.geometry.boundingSphere.center);
  mesh.parent.add(glow);
}

// galloping: every reindeer bobs up and down, the pairs out of step
model.updateMatrixWorld(true);
const bobbers = Object.values(groups).filter(g => g.name !== 'sleigh').map(g => {
  const box = new THREE.Box3().setFromObject(g), c = box.getCenter(new THREE.Vector3());
  // model space is CPACS (x aft, y right, z up) inside the rotated model group
  const local = model.worldToLocal(c.clone());
  return { g, phase: 1.3 * local.x + (local.y > 0.1 ? Math.PI * 0.6 : 0) };
});
const bob = !params.has('clean');

// ---------------------------------------------------------------- click a part
const card = document.getElementById('card');
let highlight = [];
const hlMat = new THREE.MeshBasicMaterial({ color: 0xffe066, transparent: true, opacity: 0.45, depthWrite: false,
                                            polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
function clearSelection() {
  for (const h of highlight) h.parent.remove(h);
  highlight = [];
  card.hidden = true;
}
function select(uid) {
  clearSelection();
  for (const { mesh, start, count } of partRanges[uid] || []) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', mesh.geometry.getAttribute('position'));
    g.setIndex(mesh.geometry.getIndex());
    g.setDrawRange(start, count);
    const h = new THREE.Mesh(g, hlMat);
    mesh.parent.add(h); highlight.push(h);
  }
  const p = parts[uid] || {};
  const row = (label, text, cls) => {
    if (!text) return;
    const d = document.createElement('div'); if (cls) d.className = cls;
    if (label) { const b = document.createElement('b'); b.textContent = label + ' '; d.appendChild(b); }
    d.appendChild(document.createTextNode(text)); card.appendChild(d);
  };
  card.replaceChildren();
  const close = document.createElement('button'); close.textContent = '×'; close.className = 'close';
  close.onclick = clearSelection; card.appendChild(close);
  row(null, p.name || uid, 'title');
  row('CPACS', p.where);
  row('uID', uid, 'mono');
  if (p.element) row(p.element.tag, `${p.element.name} (${p.element.uid})`);
  row(null, p.description, 'desc');
  if (p.element) row(null, p.element.description, 'desc');
  card.hidden = false;
}
const ray = new THREE.Raycaster(), ptr = new THREE.Vector2();
let down = null;
renderer.domElement.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', e => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;
  ptr.set(2 * e.clientX / innerWidth - 1, -2 * e.clientY / innerHeight + 1);
  ray.setFromCamera(ptr, camera);
  const hit = ray.intersectObjects([...pickRanges.keys()], false)[0];
  if (!hit) return clearSelection();
  const i = 3 * hit.faceIndex;
  const r = pickRanges.get(hit.object).find(r => i >= r.start && i < r.start + r.count);
  if (r) select(r.uid);
});
if (params.has('select')) select(params.get('select'));
window.ready = true;

const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.25);   // keep flights smooth after a stall
  fly(dt);
  if (bob) {
    const t = clock.elapsedTime;
    for (const { g, phase } of bobbers) g.position.z = 0.035 * Math.sin(2 * Math.PI * 1.6 * t + phase);
  }
  const p = snowGeo.attributes.position;
  for (let i = 0; i < snowN; i++) {
    let y = p.getY(i) - dt * 0.8; if (y < 0) y += 20;
    p.setY(i, y);
  }
  p.needsUpdate = true;
  controls.update();
  renderer.render(scene, camera);
});
addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; fitFov();
  renderer.setSize(innerWidth, innerHeight);
});
