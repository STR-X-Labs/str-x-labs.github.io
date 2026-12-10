// Mayo Clinic–MML–STR-X BrainBee WebApp experiment, v0.1
// 3D (three.js) + slice atlas + quiz, all from one labelled Human Reference Atlas brain.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

{
const $ = (id) => document.getElementById(id);
const CORTEX = new Set(['frontal', 'parietal', 'temporal', 'occipital', 'insula']);
const QUIZ_SKIP = new Set(['unlabelled', 'wm_fore', 'wm_hind', 'zona_incerta', 'piriform', 'septal', 'basal_forebrain']);

let H, FACTS, VOL, X = 0, Y = 0, Z = 0;
const S = new Map();        // id -> structure
const byNode = new Map();   // glTF node name -> structure
const meshes = new Map();   // id -> mesh
const groupOn = {};
let hemi = 'both', deep = false, selected = null, ghost = false, quizLock = false;

// ---------- colours: group colour with a small per-structure shade so neighbouring gyri differ
function shadeOf(hex, key) {
  let h = 0; for (const ch of key) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const c = new THREE.Color(hex); const hsl = {}; c.getHSL(hsl);
  c.setHSL(hsl.h, hsl.s, Math.min(0.82, Math.max(0.3, hsl.l + ((h % 5) - 2) * 0.06)));
  return c;
}
const sideName = (s) => (s.side === 'L' ? 'Left' : 'Right');
const groupName = (g) => H.groups[g].name;

// ---------- tabs
const tabs = ['3d', 'slices', 'quiz', 'study'];
let current = '3d';
function showTab(name) {
  if (current === 'quiz' && name !== 'quiz' && !quiz.done) endQuiz(true);
  current = name;
  for (const t of tabs) {
    const b = $('tab-' + t), v = $('view-' + t), on = t === name;
    b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; v.hidden = !on;
  }
  mountStages();
}
tabs.forEach((t, i) => {
  const b = $('tab-' + t);
  b.addEventListener('click', () => showTab(t));
  b.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    showTab(n); $('tab-' + n).focus();
  });
});

// ---------- 3D scene
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 0.005, 5);
scene.add(new THREE.HemisphereLight(0xf4f8ff, 0x1a2440, 1.6));
const key = new THREE.DirectionalLight(0xffffff, 1.8); key.position.set(0.4, 0.6, 0.5); camera.add(key);
const rim = new THREE.DirectionalLight(0x9fe8ff, 0.6); rim.position.set(-0.5, -0.2, -0.6); camera.add(rim);
scene.add(camera);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enablePan = true; controls.minDistance = 0.12; controls.maxDistance = 0.9;
controls.addEventListener('change', () => (dirty = true));
let dirty = true;
$('stage-3d').appendChild(renderer.domElement);

function fit() {
  const el = renderer.domElement.parentElement; if (!el) return;
  const w = el.clientWidth, h = el.clientHeight;
  if (!w || !h) return;
  const c = renderer.domElement;
  if (c.width !== Math.round(w * renderer.getPixelRatio()) || c.height !== Math.round(h * renderer.getPixelRatio())) {
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); dirty = true;
  }
}
const HILITE = new THREE.Color(0xeafcff);
const calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
function loop() {
  fit();
  if (selected && !calm) {  // pulse the selected part so it is easy to spot
    const m = meshes.get(selected.id);
    if (m) { m.material.emissiveIntensity = 0.35 + 0.65 * Math.sin(performance.now() / 260) ** 2; dirty = true; }
  }
  if (dirty) { renderer.render(scene, camera); dirty = false; }
  requestAnimationFrame(loop);
}

function setView(v, target = new THREE.Vector3()) {
  const d = 0.36;
  const p = {
    lateral: hemi === 'R' ? [-d, 0.03, 0.02] : [d, 0.03, 0.02], // patient left is +x
    top: [0, d, -0.03], front: [0, 0.03, d], bottom: [0, -d, 0.03],
    medial: hemi === 'R' ? [d, 0.02, 0.02] : [-d, 0.02, 0.02],
  }[v];
  if (v === 'medial' && hemi === 'both') setHemi('L');
  controls.target.copy(target);
  camera.position.set(target.x + p[0], target.y + p[1], target.z + p[2]);
  camera.up.set(0, 1, 0); controls.update(); dirty = true;
}

function visibleFor(s) {
  if (!groupOn[s.group]) return false;
  if (hemi !== 'both' && s.side !== hemi) return false;
  if (deep && (CORTEX.has(s.group) || s.group === 'olf')) return false;
  return true;
}
function applyMaterials() {
  for (const [id, m] of meshes) {
    const s = S.get(id), sel = !!selected && id === selected.id;
    m.visible = !!(visibleFor(s) || sel);
    const mat = m.material;
    mat.color.copy(sel ? HILITE : s.col);
    mat.emissive.set(sel ? 0x22d3ee : 0x000000); mat.emissiveIntensity = sel ? 0.7 : 0;
    const g = ghost && selected && !sel;
    mat.transparent = g; mat.opacity = g ? 0.1 : 1; mat.depthWrite = !g;
  }
  dirty = true;
}
function setHemi(h) {
  hemi = h;
  document.querySelectorAll('[data-hemi]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.hemi === h));
  applyMaterials();
}
document.querySelectorAll('[data-hemi]').forEach((b) => b.addEventListener('click', () => setHemi(b.dataset.hemi)));
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => setView(b.dataset.view)));
$('btn-deep').addEventListener('click', (e) => { deep = !deep; e.currentTarget.setAttribute('aria-pressed', deep); applyMaterials(); });

// picking: a tap, not a drag
const ray = new THREE.Raycaster(); let down = null;
renderer.domElement.addEventListener('pointerdown', (e) => { down = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!down || quizLock) return;
  const moved = Math.hypot(e.clientX - down[0], e.clientY - down[1]); down = null;
  if (moved > 6) return;
  const r = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  const vis = [...meshes.values()].filter((m) => m.visible && !(m.material.transparent && m.material.opacity < 0.5));
  const hit = ray.intersectObjects(vis, false)[0];
  if (hit) select(hit.object.userData.s, { from: '3d' }); else clearSel();
});

function select(s, { from = '3d', focus = false, isolate = null } = {}) {
  selected = s;
  if (isolate !== null) ghost = isolate;
  $('btn-isolate').setAttribute('aria-pressed', ghost);
  applyMaterials();
  if (!quizLock) fillCard('3d', s), fillCard('2d', s);
  if (focus) focusOn(s);
  if (VOL) drawSlice();
}
function clearSel() {
  selected = null; ghost = false; applyMaterials();
  $('info3d').hidden = true; $('info2d').hidden = true; if (VOL) drawSlice();
}
function fillCard(which, s) {
  $(`info${which}-name`).textContent = s.name;
  $(`info${which}-meta`).textContent = `${sideName(s)} side · ${groupName(s.group)}`;
  $(`info${which}-fact`).textContent = FACTS[s.key] || '';
  $(`info${which}-dot`).style.background = '#' + s.col.getHexString();
  $(`info${which}`).hidden = false;
}
$('info3d-close').addEventListener('click', clearSel);
$('info2d-close').addEventListener('click', clearSel);
$('btn-isolate').addEventListener('click', () => { if (selected) { ghost = !ghost; select(selected); } });

function centroidWorld(s) {
  const v = s.inside || s.c; if (!v) return new THREE.Vector3();
  const o = H.origin_m, sp = H.spacing_m;
  return new THREE.Vector3(o[0] + (v[0] + 0.5) * sp, o[1] + (v[1] + 0.5) * sp, o[2] + (v[2] + 0.5) * sp);
}
function focusOn(s) {
  const c = centroidWorld(s);
  let dir = c.clone(); dir.y *= 0.5;
  if (dir.length() < 0.02 || !CORTEX.has(s.group)) dir.set(s.side === 'L' ? 1 : -1, 0.25, 0.15);
  dir.normalize();
  controls.target.copy(c);
  camera.position.copy(c).addScaledVector(dir, 0.3);
  camera.up.set(0, 1, 0); controls.update(); dirty = true;
}
const ID_RT = new THREE.WebGLRenderTarget(96, 96);
const ID_ON = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide });
const ID_OFF = new THREE.MeshBasicMaterial({ color: 0x000000, side: THREE.DoubleSide });
const idPix = new Uint8Array(96 * 96 * 4);
function countPixels(target, alone) {
  const saved = [];
  for (const m of meshes.values()) {
    saved.push([m, m.material, m.visible]);
    if (m === target) { m.material = ID_ON; m.visible = true; } else { m.material = ID_OFF; if (alone) m.visible = false; }
  }
  const cc = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha();
  renderer.setClearColor(0x000000, 1); renderer.setRenderTarget(ID_RT); renderer.clear(); renderer.render(scene, camera);
  renderer.readRenderTargetPixels(ID_RT, 0, 0, 96, 96, idPix); renderer.setRenderTarget(null); renderer.setClearColor(cc, ca);
  for (const [m, mat, v] of saved) { m.material = mat; m.visible = v; }
  let n = 0; for (let i = 0; i < idPix.length; i += 4) if (idPix[i] > 128) n++;
  return n;
}
const DIRS = [[1, 0, 0], [-1, 0, 0], [0, 1, 0.2], [0, -1, 0.2], [0, 0, 1], [0, 0, -1],
  [1, 1, 1], [1, 1, -1], [1, -1, 1], [1, -1, -1], [-1, 1, 1], [-1, 1, -1], [-1, -1, 1], [-1, -1, -1]].map((v) => new THREE.Vector3(...v).normalize());
// Try the whole brain first, then the part's own hemisphere alone (a midline view, like a Brain Bee half-brain).
// If neither shows at least 55% of the part, make everything else see-through.
function showBest(s) {
  const m = meshes.get(s.id), c = centroidWorld(s);
  let best = null;
  for (const h of ['both', s.side]) {
    hemi = h; applyMaterials();
    for (const d of DIRS) {
      camera.position.copy(c).addScaledVector(d, 0.3); camera.up.set(0, 1, 0); camera.lookAt(c); camera.updateMatrixWorld();
      const vis = countPixels(m, false); if (vis < 12) continue;
      const f = vis / countPixels(m, true);
      if (f >= 0.55 && (!best || vis > best.vis)) best = { h, d, vis };
    }
    if (best) break;
  }
  const see = !best;
  if (see) best = { h: 'both', d: new THREE.Vector3(s.side === 'L' ? 1 : -1, 0.25, 0.15).normalize() };
  setHemi(best.h);
  // move closer for small parts (olive, nuclei) so they are not lost in the frame
  if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere();
  const dist = Math.min(0.3, Math.max(0.17, 0.12 + m.geometry.boundingSphere.radius * 3));
  controls.target.copy(c); camera.position.copy(c).addScaledVector(best.d, dist); camera.up.set(0, 1, 0); controls.update();
  dirty = true;
  return see;
}
function makeVisible(s) {
  if (!groupOn[s.group]) { groupOn[s.group] = true; syncGroupChips(); }
  if (deep && (CORTEX.has(s.group) || s.group === 'olf')) { deep = false; $('btn-deep').setAttribute('aria-pressed', false); }
  if (hemi !== 'both' && hemi !== s.side) setHemi('both');
}

// group chips
function syncGroupChips() {
  document.querySelectorAll('#groupchips .chip').forEach((b) => b.setAttribute('aria-pressed', !!groupOn[b.dataset.g]));
  applyMaterials();
}

// ---------- AR (model-viewer, loaded only when asked)
let mvLoaded = false;
$('btn-ar').addEventListener('click', async () => {
  $('ardlg').hidden = false; $('ardlg-close').focus();
  if (mvLoaded) return;
  try {
    await import('./vendor/model-viewer.min.js');
    const mv = document.createElement('model-viewer');
    for (const [k, v] of Object.entries({ src: 'brain.glb', 'ios-src': 'brain.usdz', alt: 'Life-size 3D model of the human brain', ar: '', 'ar-modes': 'webxr scene-viewer quick-look', 'ar-scale': 'fixed', 'camera-controls': '', 'touch-action': 'pan-y', 'shadow-intensity': '1', exposure: '1.1' })) mv.setAttribute(k, v);
    $('ardlg-mv').appendChild(mv); mvLoaded = true;
    mv.addEventListener('load', () => {
      $('ardlg-note').textContent = mv.canActivateAR
        ? 'Tap the AR button in the corner of the viewer, then point your phone at a table or the floor. The brain appears life size, about 17 cm front to back.'
        : 'AR is not available on this device or browser. On a phone, open this page in Chrome (Android) or Safari (iPhone). You can still turn the model here, or download the GLB from the Study tab.';
    });
  } catch (e) { $('ardlg-note').textContent = 'The AR viewer could not load. Try again on a phone with a recent browser.'; }
});
// iPhone/iPad: Safari opens rel="ar" links in AR Quick Look; elsewhere the link downloads the USDZ.
if (document.createElement('a').relList.supports('ar')) {
  $('ios-ar-note').textContent = "Opens Apple's AR Quick Look with a life-size brain. Move your phone slowly until the brain lands on a table or the floor; pinch to resize.";
  $('btn-ios-ar').classList.add('bb-primary');
}
$('ardlg-close').addEventListener('click', () => { $('ardlg').hidden = true; $('btn-ar').focus(); });
$('ardlg').addEventListener('keydown', (e) => { if (e.key === 'Escape') $('ardlg-close').click(); });

// ---------- slices
const cv = $('slicecv'), ctx = cv.getContext('2d');
let plane = 'axial'; const sliceIdx = { axial: 0, coronal: 0, sagittal: 0 }; let marker = null;
const ORIENT = { axial: ['A', 'P', 'R', 'L'], coronal: ['S', 'I', 'R', 'L'], sagittal: ['S', 'I', 'A', 'P'] };
const PLANE_NAME = { axial: 'Axial', coronal: 'Coronal', sagittal: 'Sagittal' };
function dims(p) { return p === 'axial' ? [X, Z, Y] : p === 'coronal' ? [X, Y, Z] : [Z, Y, X]; }
function vox(p, c, r, k) {
  if (p === 'axial') return [c, k, Z - 1 - r];   // radiology view: patient right (x = 0) on the viewer's left
  if (p === 'coronal') return [c, Y - 1 - r, k];
  return [k, Y - 1 - r, Z - 1 - c];
}
function toCR(p, x, y, z) {
  if (p === 'axial') return [x, Z - 1 - z, y];
  if (p === 'coronal') return [x, Y - 1 - y, z];
  return [Z - 1 - z, Y - 1 - y, x];
}
const at = (x, y, z) => VOL[x + X * (y + Y * z)];
let LUT;
function drawSlice() {
  if (!VOL) return;
  const [w, h, n] = dims(plane), k = Math.min(n - 1, Math.max(0, sliceIdx[plane]));
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  const lab = new Uint8Array(w * h);
  for (let r = 0; r < h; r++) for (let c = 0; c < w; c++) { const [x, y, z] = vox(plane, c, r, k); lab[r * w + c] = at(x, y, z); }
  const img = ctx.createImageData(w, h), d = img.data, sel = selected ? selected.id : -1;
  for (let i = 0; i < w * h; i++) {
    const l = lab[i], o = i * 4; if (!l) { d[o + 3] = 255; continue; }
    const c = i % w, r = (i / w) | 0;
    const edge = (c > 0 && lab[i - 1] !== l) || (c < w - 1 && lab[i + 1] !== l) || (r > 0 && lab[i - w] !== l) || (r < h - 1 && lab[i + w] !== l);
    let R = LUT[l * 3], G = LUT[l * 3 + 1], B = LUT[l * 3 + 2];
    if (l === sel) { R = R + (255 - R) * 0.5; G = G + (255 - G) * 0.5; B = B + (255 - B) * 0.5; if (edge) { R = 34; G = 211; B = 238; } }
    else if (edge) { R *= 0.62; G *= 0.62; B *= 0.62; }
    d[o] = R; d[o + 1] = G; d[o + 2] = B; d[o + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  if (marker && marker.plane === plane && marker.k === k) {
    ctx.fillStyle = '#22d3ee';
    ctx.fillRect(marker.c - 4, marker.r, 9, 1); ctx.fillRect(marker.c, marker.r - 4, 1, 9);
  }
  const o = ORIENT[plane]; $('or-t').textContent = o[0]; $('or-b').textContent = o[1]; $('or-l').textContent = o[2]; $('or-r').textContent = o[3];
  const sl = $('slicer'); sl.max = n - 1; sl.value = k;
  $('slicepos').textContent = `${PLANE_NAME[plane]} ${k + 1}/${n}`;
}
function setPlane(p) {
  plane = p;
  document.querySelectorAll('[data-plane]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.plane === p));
  drawSlice();
}
document.querySelectorAll('[data-plane]').forEach((b) => b.addEventListener('click', () => setPlane(b.dataset.plane)));
$('slicer').addEventListener('input', (e) => { sliceIdx[plane] = +e.target.value; drawSlice(); });
cv.addEventListener('click', (e) => {
  if (!VOL || quizLock) return;
  const r = cv.getBoundingClientRect(), [w, h, n] = dims(plane);
  const sc = Math.min(r.width / w, r.height / h), ox = (r.width - w * sc) / 2, oy = (r.height - h * sc) / 2;
  const c = Math.floor((e.clientX - r.left - ox) / sc), rr = Math.floor((e.clientY - r.top - oy) / sc);
  if (c < 0 || rr < 0 || c >= w || rr >= h) return;
  const [x, y, z] = vox(plane, c, rr, sliceIdx[plane]), l = at(x, y, z);
  marker = { plane, k: sliceIdx[plane], c, r: rr };
  if (l) select(S.get(l), { from: '2d' }); else { selected = null; $('info2d').hidden = true; drawSlice(); applyMaterials(); }
});
function showInSlices(s, p = 'coronal') {
  const v = s.inside; if (!v) return;
  const [c, r, k] = toCR(p, v[0], v[1], v[2]);
  sliceIdx[p] = k; marker = { plane: p, k, c, r }; setPlane(p);
}
$('btn-toslice').addEventListener('click', () => { if (selected) { showInSlices(selected); showTab('slices'); } });
$('btn-to3d').addEventListener('click', () => { if (selected) { const s = selected; showTab('3d'); makeVisible(s); selected = s; ghost = false; const see = showBest(s); select(s, { isolate: see }); } });

// ---------- moving the 3D canvas and slice view into the quiz stage
const sliceHome = $('stage-slices').previousElementSibling;
let qmode = '3d';
function mountStages() {
  const q = $('stage-quiz');
  if (current === 'quiz' && qmode === '3d') q.appendChild(renderer.domElement);
  else $('stage-3d').appendChild(renderer.domElement);
  if (current === 'quiz' && qmode === 'slice') q.appendChild($('stage-slices'));
  else sliceHome.after($('stage-slices'));
  dirty = true;
}

// ---------- quiz
const quiz = { n: 0, score: 0, total: 10, s: null, done: true };
function best() { try { return +localStorage.getItem('bb-best-' + qmode) || 0; } catch { return 0; } }
function saveBest(v) { try { if (v > best()) localStorage.setItem('bb-best-' + qmode, v); } catch { /* storage unavailable */ } }
function scoreLine() { $('qscore').textContent = quiz.done ? (best() ? `Best: ${best()}/${quiz.total}` : '') : `Question ${quiz.n}/${quiz.total} · Score ${quiz.score}`; }
document.querySelectorAll('[data-qmode]').forEach((b) => b.addEventListener('click', () => {
  qmode = b.dataset.qmode;
  document.querySelectorAll('[data-qmode]').forEach((o) => o.setAttribute('aria-pressed', o === b));
  endQuiz(true); mountStages(); scoreLine();
}));
function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; }
function pool() { return [...S.values()].filter((s) => !QUIZ_SKIP.has(s.key) && s.inside); }
function nextQ() {
  quiz.n++; quizLock = true;
  const all = pool();
  let s; do { s = all[(Math.random() * all.length) | 0]; } while (quiz.s && s.key === quiz.s.key);
  quiz.s = s;
  const names = new Set([s.name]);
  const same = shuffle(all.filter((o) => o.group === s.group && o.name !== s.name));
  const other = shuffle(all.filter((o) => o.group !== s.group));
  for (const o of [...same, ...other]) { if (names.size >= 4) break; names.add(o.name); }
  const opts = shuffle([...names]);
  if (qmode === '3d') {
    for (const g of Object.keys(groupOn)) groupOn[g] = !g.startsWith('wm');
    syncGroupChips(); deep = false; $('btn-deep').setAttribute('aria-pressed', false);
    selected = s; ghost = false;
    const see = showBest(s);
    select(s, { isolate: see });
    $('q-xray').hidden = false; $('q-xray').setAttribute('aria-pressed', see);
    $('qtext').textContent = see ? 'Name the flashing structure. It is deep inside, so the rest of the brain is see-through.' : 'Name the flashing structure. Drag to turn the brain if you need a better look.';
  } else {
    $('q-xray').hidden = true;
    const p = ['axial', 'coronal', 'sagittal'][(Math.random() * 3) | 0];
    selected = s; showInSlices(s, p); applyMaterials();
    $('qtext').textContent = `Name the highlighted structure on this ${p} slice.`;
  }
  $('qfb').textContent = '';
  const box = $('qopts'); box.textContent = '';
  for (const name of opts) {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = name;
    b.addEventListener('click', () => answer(b, name)); box.appendChild(b);
  }
  $('qgo').hidden = true; scoreLine();
}
function answer(btn, name) {
  if (quiz.answered) return; quiz.answered = true;
  const s = quiz.s, ok = name === s.name;
  if (ok) quiz.score++;
  [...$('qopts').children].forEach((b) => { if (b.textContent === s.name) b.classList.add('ok'); else if (b === btn) b.classList.add('no'); b.disabled = true; });
  $('qfb').textContent = (ok ? 'Correct. ' : `Not quite: it is the ${s.name}. `) + (FACTS[s.key] || '');
  $('qgo').hidden = false; $('qgo').textContent = quiz.n >= quiz.total ? 'See score' : 'Next question';
  scoreLine();
}
$('q-xray').addEventListener('click', () => { if (!selected) return; ghost = !ghost; $('q-xray').setAttribute('aria-pressed', ghost); applyMaterials(); });
function endQuiz(silent) {
  $('q-xray').hidden = true;
  quiz.done = true; quizLock = false; quiz.answered = false;
  if (!silent) { saveBest(quiz.score); $('qtext').textContent = `You scored ${quiz.score} out of ${quiz.total}.`; $('qfb').textContent = quiz.score >= 8 ? 'Brain Bee ready on this round. Try the other quiz type next.' : 'Review the ones you missed in the 3D and Slices tabs, then try again.'; }
  else { $('qtext').textContent = 'Press start for 10 questions.'; $('qfb').textContent = ''; }
  $('qopts').textContent = ''; $('qgo').hidden = false; $('qgo').textContent = 'Start quiz';
  scoreLine();
}
$('qgo').addEventListener('click', () => {
  if (quiz.done) { Object.assign(quiz, { n: 0, score: 0, done: false, s: null }); }
  else if (quiz.n >= quiz.total) { endQuiz(false); return; }
  quiz.answered = false; nextQ();
});

// ---------- load data
async function gunzip(buf) {
  const u = new Uint8Array(buf);
  if (u[0] !== 0x1f || u[1] !== 0x8b) return u; // already decoded by the server
  if ('DecompressionStream' in window) {
    const ds = new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip')));
    return new Uint8Array(await ds.arrayBuffer());
  }
  throw new Error('This browser cannot unpack the slice data; please update it.');
}
async function init() {
  [H, FACTS] = await Promise.all([fetch('labels.json').then((r) => r.json()), fetch('facts.json').then((r) => r.json())]);
  for (const s of H.structures) { s.col = shadeOf(s.colour, s.key); S.set(s.id, s); byNode.set(`${s.key}__${s.side}`, s); }
  for (const g of Object.keys(H.groups)) groupOn[g] = !g.startsWith('wm');
  $('groupchips').innerHTML = Object.entries(H.groups).map(([g, v]) => `<button class="chip" data-g="${g}" aria-pressed="${groupOn[g]}"><i style="background:${v.colour}"></i>${v.name}</button>`).join('');
  document.querySelectorAll('#groupchips .chip').forEach((b) => b.addEventListener('click', () => { groupOn[b.dataset.g] = !groupOn[b.dataset.g]; syncGroupChips(); }));
  LUT = new Uint8ClampedArray(256 * 3);
  for (const s of S.values()) { LUT[s.id * 3] = s.col.r * 255; LUT[s.id * 3 + 1] = s.col.g * 255; LUT[s.id * 3 + 2] = s.col.b * 255; }

  const gltf = await new GLTFLoader().loadAsync('brain.glb', (e) => { if (e.total) $('load3dbar').style.width = (100 * e.loaded / e.total).toFixed(0) + '%'; });
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    let n = o, s = null; while (n && !s) { s = byNode.get(n.name); n = n.parent; }
    if (!s) return;
    if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
    o.material = new THREE.MeshStandardMaterial({ color: s.col, roughness: 0.62, metalness: 0, side: THREE.DoubleSide });
    o.userData.s = s; meshes.set(s.id, o);
  });
  scene.add(gltf.scene);
  $('load3d').remove();
  applyMaterials(); setView('lateral'); loop();
  if (location.search.includes('debug')) window.__bb = { S, meshes, showBest, countPixels, select, centroidWorld };

  // slices: load volume, find a point inside each structure
  [X, Y, Z] = H.shape_xyz;
  VOL = await gunzip(await (await fetch('labels.bin.gz')).arrayBuffer());
  const acc = new Float64Array(256 * 4);
  for (let z = 0, i = 0; z < Z; z++) for (let y = 0; y < Y; y++) for (let x = 0; x < X; x++, i++) {
    const l = VOL[i]; if (!l) continue; const o = l * 4; acc[o] += x; acc[o + 1] += y; acc[o + 2] += z; acc[o + 3]++;
  }
  const bestD = new Float64Array(256).fill(Infinity);
  for (const s of S.values()) { const o = s.id * 4; if (acc[o + 3]) s.c = [acc[o] / acc[o + 3], acc[o + 1] / acc[o + 3], acc[o + 2] / acc[o + 3]]; }
  for (let z = 0, i = 0; z < Z; z += 1) for (let y = 0; y < Y; y++) for (let x = 0; x < X; x++, i++) {
    const l = VOL[i]; if (!l) continue; const s = S.get(l); if (!s || !s.c) continue;
    const d = (x - s.c[0]) ** 2 + (y - s.c[1]) ** 2 + (z - s.c[2]) ** 2;
    if (d < bestD[l]) { bestD[l] = d; s.inside = [x, y, z]; }
  }
  sliceIdx.axial = Math.round(Y * 0.55); sliceIdx.coronal = Math.round(Z * 0.5); sliceIdx.sagittal = Math.round(X * 0.47);
  drawSlice(); scoreLine();
}
init().catch((e) => {
  const l = $('load3d'); if (l) l.innerHTML = `<span>Could not load the brain: ${String(e.message || e).replace(/[<>&]/g, '')}</span>`;
  console.error(e);
});
}
