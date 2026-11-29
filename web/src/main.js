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
moonLight.shadow.mapSize.set(4096, 4096);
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
if (params.has('clean')) { document.getElementById('views').remove(); document.getElementById('download').remove(); }

const mats = {};
function material(key) {
  if (!mats[key]) {
    const [c, rough, metal] = PALETTE[key] || [0xff00ff, 0.5, 0];
    mats[key] = new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal });
    if (key === 'rudolph_red') { mats[key].emissive = new THREE.Color(0xff0000); mats[key].emissiveIntensity = 0.7; }
  }
  return mats[key];
}

const index = await (await fetch(MODELS + 'index.json')).json();
let done = 0;
await Promise.all(index.map(async (e) => {
  const buf = await (await fetch(MODELS + e.file)).arrayBuffer();
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(buf, 0, 3 * e.verts), 3));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(buf, 12 * e.verts, 3 * e.tris), 1));
  g.computeVertexNormals();
  const info = parts[e.uid] || {};
  const mesh = new THREE.Mesh(g, material(info.colors ? info.colors[e.part] : info.color));
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.name = e.uid;
  model.add(mesh);
  document.getElementById('load').textContent = `loading geometry … ${++done}/${index.length}`;
}));
document.getElementById('load').remove();

// Rudolph's nose glows
const nose = model.getObjectByName('rudolph_nose');
if (nose) {
  nose.geometry.computeBoundingSphere();
  const glow = new THREE.PointLight(0xff2a10, 0.6, 0.6);
  glow.position.copy(nose.geometry.boundingSphere.center);
  model.add(glow);
}
window.ready = true;

const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.25);   // keep flights smooth after a stall
  fly(dt);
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
