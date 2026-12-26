// Live model of the home page. Uses the same meshes as the 3D viewer (viewer/parts.json).
{
const stage = document.getElementById('stage'), out = document.getElementById('count'), size = document.getElementById('size');
const less = document.getElementById('less'), more = document.getElementById('more');
const PITCH = 100, MAX = 6, BEAM = 106, BEAM_Y = 13.5;
const FR = document.documentElement.lang === 'fr';
const MESHES = new URL('../viewer/parts.json?v=e916bd4d', document.currentScript.src);
let wanted = 2;
const label = () => {
  out.textContent = wanted + (FR ? ' poste' : ' pocket') + (wanted > 1 ? 's' : '');
  size.textContent = wanted * 10 + 15 + (FR
    ? ' cm de long. ' + (wanted > 4 ? 'Il faut un capteur plus puissant.' : 'Un seul capteur pour la rangée.')
    : ' cm long. ' + (wanted > 4 ? 'Needs a stronger beam sensor.' : 'One sensor for the row.'));
  less.disabled = wanted === 1; more.disabled = wanted === MAX;
};
let go = () => {};
less.addEventListener('click', () => { wanted = Math.max(1, wanted - 1); label(); go(); });
more.addEventListener('click', () => { wanted = Math.min(MAX, wanted + 1); label(); go(); });
label();

const start = parts => {
  const canvas = document.createElement('canvas');
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', FR ? 'Modèle 3D du changeur. Glisse sur le côté pour le tourner.' : '3D model of the tool changer. Drag sideways to turn it.');
  const gl = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  gl.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(26, 1, 10, 6000);
  cam.up.set(0, 0, 1);
  const sky = new THREE.HemisphereLight('#ffffff', '#7a5a48', .72); sky.position.set(0, 0, 1); scene.add(sky);
  const sun = new THREE.DirectionalLight('#ffffff', .5); sun.position.set(-300, -260, 420); scene.add(sun);

  const bytes = (s, T) => new T(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer);
  const mm = a => Float32Array.from(a, v => v / 100);
  const geo = {};
  for (const p of parts) {
    const g = new THREE.BufferGeometry(), l = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(mm(bytes(p.v, Int16Array)), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(bytes(p.n, Int8Array), 3, true));
    g.setIndex(new THREE.BufferAttribute(bytes(p.f, Uint16Array), 1));
    l.setAttribute('position', new THREE.BufferAttribute(mm(bytes(p.l, Int16Array)), 3));
    geo[p.id] = { g, l };
  }
  const ink = new THREE.LineBasicMaterial({ color: '#17323a', transparent: true, opacity: .5 }), mats = {};
  const mat = c => mats[c] = mats[c] || new THREE.MeshStandardMaterial({ color: c, roughness: .65, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  const group = list => {
    const g = new THREE.Group();
    for (const [id, colour, x = 0] of list) {
      const m = new THREE.Mesh(geo[id].g, mat(colour)); m.position.x = x;
      m.add(new THREE.LineSegments(geo[id].l, ink)); g.add(m);
    }
    scene.add(g); return g;
  };
  const COVER = '#ffb878', FOOT = '#ff9540';
  const head = group([['tete', FOOT], ['cTete', COVER], ['bouton', '#dfe6ea', -83], ['ecrouM16', '#dfe6ea', -83]]);
  ['#2fe06a', '#7a5a14', '#24466b'].forEach((c, i) => {
    const led = new THREE.Mesh(new THREE.SphereGeometry(2.5, 16, 10), new THREE.MeshBasicMaterial({ color: c }));
    led.position.set(-83 + (i - 1) * 10, -20.5, 112.7); head.add(led);
  });
  const cap = group([['embout', FOOT], ['cEmbout', COVER]]);
  const pockets = Array.from({ length: MAX }, () => group([['embase', FOOT], ['cPoste', COVER], ['corpsBas', '#8fa3ad'], ['capotBas', '#d5dbdc'], ['corpsHaut', '#a9bac0'], ['porte', '#6fb7d6'], ['capotHaut', '#e9eded'], ['ecrou', '#3f7fb5']]));
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 1, 12).rotateZ(Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ff4d4d' }));
  beam.position.set(0, BEAM_Y, BEAM); scene.add(beam);

  // shown = position between two numbers of pockets: 2.4 is "adding the third, 40 % done"
  let shown = wanted, yaw = -.5, frame = 0, last = 0;
  const smooth = (a, b, t) => { t = Math.min(1, Math.max(0, (t - a) / (b - a))); return t * t * (3 - 2 * t); };
  const draw = () => {
    const n = Math.floor(shown + 1e-6), t = Math.max(0, shown - n), wide = n + smooth(.1, .5, t);
    const x0 = 37 - (wide - 1) * PITCH / 2;
    head.position.x = x0 - PITCH / 2;
    // The end cap comes off, the new pocket slides down its dovetails, the end cap goes back on
    cap.position.set(x0 + (wide - .5) * PITCH, 0, 70 * (smooth(0, .25, t) - smooth(.75, 1, t)));
    pockets.forEach((p, i) => {
      p.visible = i < n || (i === n && t > .3);
      p.position.set(x0 + i * PITCH, 0, i === n ? 70 * (1 - smooth(.35, .75, t)) : 0);
    });
    beam.visible = t < .02 || t > .98;
    const left = head.position.x - 50, right = cap.position.x + 9;
    beam.scale.x = right - left; beam.position.x = (left + right) / 2;
    // Closest distance at which every corner of the row, the lifted end cap included, stays in the picture
    const mid = (left - 90 + right + 45) / 2, half = (right + 45 - left + 90) / 2, top = 118 + cap.position.z;
    const dir = new THREE.Vector3(Math.sin(yaw) * .88, -Math.cos(yaw) * .88, .47).normalize();
    const side = new THREE.Vector3(0, 0, 1).cross(dir).normalize(), up = dir.clone().cross(side);
    const tan = Math.tan(cam.fov * Math.PI / 360) * .94;
    let d = 0;
    for (const x of [-half, half]) for (const y of [-52, 52]) for (const z of [-52, top - 52]) {
      const p = new THREE.Vector3(x, y, z);
      d = Math.max(d, p.dot(dir) + Math.max(Math.abs(p.dot(side)) / cam.aspect, Math.abs(p.dot(up))) / tan);
    }
    cam.position.set(mid, 0, 52).addScaledVector(dir, d);
    cam.lookAt(mid, 0, 52);
    gl.render(scene, cam);
  };
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const tick = now => {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    const gap = wanted - shown;
    shown = still.matches || Math.abs(gap) < dt / 1.3 ? wanted : shown + Math.sign(gap) * dt / 1.3;
    draw();
    frame = shown === wanted ? 0 : requestAnimationFrame(tick);
  };
  go = () => { if (!frame) { last = performance.now(); frame = requestAnimationFrame(tick); } };
  let grab = null;
  canvas.addEventListener('pointerdown', e => { grab = e.clientX; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', e => { if (grab === null) return; yaw -= (e.clientX - grab) * .006; grab = e.clientX; if (!frame) draw(); });
  for (const end of ['pointerup', 'pointercancel']) canvas.addEventListener(end, () => { grab = null; });
  stage.append(canvas); stage.classList.add('live');
  const fit = new ResizeObserver(() => {
    gl.setSize(stage.clientWidth, stage.clientHeight, false);
    cam.aspect = stage.clientWidth / stage.clientHeight; cam.updateProjectionMatrix(); draw();
  });
  fit.observe(stage);
};
// Without WebGL or without the meshes, the still picture stays in place
if (window.THREE) fetch(MESHES).then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).then(start).catch(e => console.warn('3D model not shown:', e));
}
