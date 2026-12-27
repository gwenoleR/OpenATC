// Live model of the home page: a short tool change in a loop, on a row whose number of pockets can be set.
// Uses the same meshes as the 3D viewer (viewer/parts.json).
{
const stage = document.getElementById('stage'), out = document.getElementById('count'), size = document.getElementById('size');
const less = document.getElementById('less'), more = document.getElementById('more'), pause = document.getElementById('pause'), caption = document.getElementById('caption');
const PITCH = 100, MAX = 6, BEAM = 106, BEAM_Y = 13.5;
const FR = document.documentElement.lang === 'fr';
const MESHES = new URL('../viewer/parts.json?v=ef802952', document.currentScript.src);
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
  canvas.setAttribute('aria-label', FR ? 'Modèle 3D animé : la broche vide est contrôlée au-dessus du trou de la tête, prend un outil, le mesure sur le palpeur, puis en prend un autre à la place. Glisse sur le côté pour tourner.'
    : 'Animated 3D model: the empty spindle is checked above the hole in the head, picks up a tool, measures it on the tool setter, then swaps it for another one. Drag sideways to turn it.');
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
    for (const [id, colour, x = 0, y = 0] of list) {
      const m = new THREE.Mesh(geo[id].g, mat(colour)); m.position.set(x, y, 0);
      m.add(new THREE.LineSegments(geo[id].l, ink)); g.add(m); g[id] = m;
    }
    scene.add(g); return g;
  };
  const COVER = '#ffb878', FOOT = '#ff9540';
  const head = group([['tete', COVER], ['bouchon', COVER, -100, -37.5], ['bouchon', COVER, -10, -37.5], ['bouchon', COVER, -60, 37.5], ['bouton', '#dfe6ea', -83], ['ecrouM16', '#dfe6ea', -83]]);
  const LIT = ['#2fe06a', '#ffb000', '#4aa0ff'], DARK = ['#1d5b34', '#5a4520', '#24466b'];
  const leds = LIT.map((c, i) => {
    const led = new THREE.Mesh(new THREE.SphereGeometry(2.5, 16, 10), new THREE.MeshBasicMaterial({ color: c }));
    led.position.set(-83 + (i - 1) * 10, -20.5, 112.7); head.add(led);
    led.glow = new THREE.Mesh(new THREE.SphereGeometry(5.5, 16, 10), new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: .4, depthWrite: false }));
    led.add(led.glow); return led;
  });
  const cap = group([['embout', COVER], ['bouchon', COVER, 28, -37.5], ['bouchon', COVER, 28, 37.5]]);
  const pockets = Array.from({ length: MAX }, () => group([['embase', FOOT], ['cPoste', COVER], ['corpsBas', '#8fa3ad'], ['capotBas', '#d5dbdc'], ['corpsHaut', '#a9bac0'], ['porte', '#6fb7d6'], ['capotHaut', '#e9eded']]));

  // Simplified spindle and cutters. Spindle: z = 0 at the nose. Tool: z = 0 under the nut.
  const solid = (parent, colour, shape) => { const m = new THREE.Mesh(shape, mat(colour)); parent.add(m); return m; };
  const rod = (low, high, z0, z1, n = 40) => new THREE.CylinderGeometry(high, low, z1 - z0, n).rotateX(Math.PI / 2).translate(0, 0, (z0 + z1) / 2);
  const tools = pockets.map((_, i) => {
    const g = new THREE.Group(), r = i % 2 ? 3 : 2;
    const nut = solid(g, '#2f6fa8', geo.ecrou.g); nut.position.z = -76.9; nut.add(new THREE.LineSegments(geo.ecrou.l, ink));
    solid(g, '#d9c9a0', rod(7.6, 10.3, 0, 24)); solid(g, '#d9c9a0', rod(10.3, 8.4, 24, 31.5));
    solid(g, '#c9ced0', rod(r, r, -12, 0, 24)); solid(g, '#c9ced0', rod(r * .55, r * .55, -30, -11, 12));
    const flute = new THREE.BoxGeometry(2 * r, r * .7, 20, 1, 1, 40), at = flute.attributes.position;
    for (let k = 0; k < at.count; k++) {
      const a = at.getZ(k) * .3, x = at.getX(k), y = at.getY(k);
      at.setXY(k, x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a));
    }
    flute.computeVertexNormals(); solid(g, '#c9ced0', flute.translate(0, 0, -21));
    solid(g, '#f2d24a', new THREE.BoxGeometry(2, 3, 12).translate(16.4, 0, 12));   // mark that shows the rotation
    scene.add(g); return g;
  });
  const spindle = new THREE.Group(), shaft = new THREE.Group(); scene.add(spindle); spindle.add(shaft);
  solid(shaft, '#c9ced0', rod(11.6, 11.6, .2, 20)); solid(shaft, '#c9ced0', rod(15, 15, 14, 24, 6));
  solid(shaft, '#f2d24a', new THREE.BoxGeometry(2, 3, 8).translate(14.6, 0, 19));
  solid(spindle, '#7d8c93', rod(24, 24, 24, 30));
  const body = new THREE.BoxGeometry(80, 73, 190).translate(0, 0, 125);
  const motor = solid(spindle, '#7d8c93', body); motor.add(new THREE.LineSegments(new THREE.EdgesGeometry(body), ink));
  motor.material = new THREE.MeshStandardMaterial({ color: '#7d8c93', roughness: .65, transparent: true });

  const ray = opacity => {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 1, 12).rotateZ(Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ff4d4d', transparent: true, opacity }));
    m.position.set(0, BEAM_Y, BEAM); scene.add(m);
    return (a, b) => { m.visible = b > a; m.scale.x = Math.max(.01, b - a); m.position.x = (a + b) / 2; };
  };
  const beam = ray(1), shadow = ray(.15);

  // One tool change, in seconds. Same heights and same order as the macros, with shorter waits and slower rotations.
  // From CHECK on: the check of a spindle declared empty, above the hole in the head. It then joins the change at READY.
  const SAFE = 175, BACK = 130, SETTER = -1.33, HOLE = -.766, HOLE_Y = 24;   // SETTER, HOLE: positions on the head, counted in pockets
  const STOP1 = 4.45, FREE = 5.3, EMPTY = 7, READY = 7.6, CAUGHT = 10, STOP2 = 10.75, END = 17.4, CHECK = 20, LOOK = 22.4, DONE = 25.4;
  const Z = [[2.1, SAFE], [2.7, 112], [3, 112], [3.5, 85.5], [4.3, 85.5], [STOP1, 74.5], [FREE, 99], [5.6, 112], [6.1, 112], [6.6, SAFE],
    [8, SAFE], [8.7, 99], [CAUGHT, 87.5], [10.6, 87.5], [STOP2, 76.5], [11.3, 76.5], [11.8, 112], [12.2, 112], [12.4, 122], [12.7, 122], [13.1, SAFE],
    [14.4, SAFE], [15, 159], [15.3, 156], [15.6, 156], [15.8, 159], [16, 159], [16.3, 156], [16.6, 156], [17, SAFE], [21.8, SAFE], [LOOK, 112], [24, 112], [24.5, SAFE]];
  const Y = [[1.6, BACK], [2.1, 0], [6.6, 0], [EMPTY, BACK], [7.6, BACK], [8, 0], [13.1, 0], [13.5, BACK], [14, BACK], [14.4, 0], [17, 0], [END, BACK], [21.3, BACK], [21.8, HOLE_Y], [24.5, HOLE_Y], [24.9, BACK]];
  const TURN = [[3.4, 0], [STOP1, 720], [FREE, 1480], [8.6, 1480], [CAUGHT, 400], [STOP2, -320], [10.85, -360], [END, -360], [CHECK, 1480]];
  const smooth = (a, b, t) => { t = Math.min(1, Math.max(0, (t - a) / (b - a))); return t * t * (3 - 2 * t); };
  const track = (keys, t, ease = true) => {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) {
      const [t0, a] = keys[i - 1], [t1, b] = keys[i];
      return a + (b - a) * (ease ? smooth(t0, t1, t) : (t - t0) / (t1 - t0));
    }
    return keys[keys.length - 1][1];
  };
  let from = 0, to = 0, time = LOOK;                         // tool being put away, tool being taken; starts with the check
  let changes = 1, unload = false;                           // changes left before the tool is put away and the spindle checked again
  const change = t => ({
    u: t >= CHECK ? track([[20.8, from], [21.3, HOLE], [24.9, HOLE], [DONE, to]], t) : track([[.6, SETTER], [1.6, from], [EMPTY, from], [7.6, to], [13.5, to], [14, SETTER]], t),
    y: track(Y, t), z: track(Z, t), turn: track(TURN, t, false)
  });
  const held = () => time < STOP1 ? from : time >= CAUGHT && time < CHECK ? to : -1;

  // shown = position between two numbers of pockets: 2.4 is "adding the third, 40 % done"
  let shown = wanted, yaw = -.5, frame = 0, last = 0;
  let pose = change(time), phase = 'run', step = 0, base = pose, playing = true, seen = true;
  const draw = () => {
    const n = Math.floor(shown + 1e-6), t = Math.max(0, shown - n), wide = n + smooth(.1, .5, t);
    const x0 = 37 - (wide - 1) * PITCH / 2;
    head.position.x = x0 - PITCH / 2;
    // The end cap comes off, the new pocket slides down its dovetails, the end cap goes back on
    cap.position.set(x0 + (wide - .5) * PITCH, 0, 70 * (smooth(0, .25, t) - smooth(.75, 1, t)));
    const { u, y, z, turn } = pose, x = x0 + u * PITCH, holding = held(), rad = Math.PI / 180;
    spindle.position.set(x, y, z); shaft.rotation.z = turn * rad;
    // The motor turns see-through when it comes down, so that it does not hide the nut and the pocket
    motor.material.opacity = 1 - .72 * smooth(-125, -100, -z); motor.material.depthWrite = z > 124;
    pockets.forEach((p, i) => {
      const there = i < n || (i === n && t > .3), tool = tools[i], mine = i === holding;
      p.visible = there; tool.visible = there || mine;
      p.position.set(x0 + i * PITCH, 0, i === n ? 70 * (1 - smooth(.35, .75, t)) : 0);
      // Height of the nut: carried by the spindle, on its thread, or resting in the pocket
      let low = 77, a = 0;
      if (mine) { low = z - 12; a = i === from && time < STOP1 ? turn : Math.max(-720, turn - 400); }
      else if (i === from && time < EMPTY && time >= STOP1) low = Math.min(77, z - track([[STOP1, 12], [FREE, 22]], time));
      else if (i === to && time >= EMPTY) low = Math.min(77, z - 22 + 10 * Math.min(1, Math.max(0, (99 - z) / 11.5)));
      const down = Math.min(26, Math.max(0, 77 - low)), sink = Math.max(0, (down - 3) / 2);
      if (mine) tool.position.set(x, y, low); else tool.position.set(p.position.x, 0, low + p.position.z);
      tool.rotation.z = a * rad;
      const inside = mine && low < 77 && y === 0 ? a * rad : 0;
      p.porte.position.z = -down; p.corpsHaut.position.z = p.capotHaut.position.z = -sink;
      p.porte.rotation.z = p.corpsHaut.rotation.z = p.capotHaut.rotation.z = inside;
    });
    const left = head.position.x - 50, right = cap.position.x + 9;
    const cut = phase === 'run' && y === 0 && u > -.5 && (holding < 0 ? z < 107 : z < 120.5), whole = t < .02 || t > .98;
    beam(cut ? x + 6 : left, whole ? right : left); shadow(left, cut ? x - 6 : left);
    const press = phase === 'run' && u === SETTER && y === 0 ? Math.min(0, z - 158) : 0;
    head.bouton.position.z = press;
    [true, (time > .6 && time < 17) || time > 20.8, press < -.4].forEach((on, i) => { leds[i].material.color.set(on ? LIT[i] : DARK[i]); leds[i].glow.visible = on; });
    const text = phase !== 'run' ? '' : time >= CHECK ? (FR
      ? "La broche est-elle vide ? Le faisceau le vérifie au-dessus du trou, où une fraise oubliée ne toucherait rien."
      : 'Is the spindle really empty? The beam checks it above the hole, where a forgotten cutter can go down without hitting anything.')
      : time < EMPTY ? (FR ? `L'outil ${from + 1} retourne dans son poste.` : `Tool ${from + 1} goes back to its pocket.`)
        : time < 13.1 ? (FR ? `La broche prend l'outil ${to + 1}.` : `The spindle picks up tool ${to + 1}.`)
          : FR ? 'Le palpeur mesure la longueur de la fraise.' : 'The tool setter measures the length of the cutter.';
    if (caption.textContent !== text) caption.textContent = text;
    // Closest distance at which every corner of the row and the nose of the raised spindle stay in the picture
    const x1 = left - 90, x2 = right + 45, mid = (x1 + x2) / 2, half = (x2 - x1) / 2, ZC = 90;
    const dir = new THREE.Vector3(Math.sin(yaw) * .9, -Math.cos(yaw) * .9, .43).normalize();
    const side = new THREE.Vector3(0, 0, 1).cross(dir).normalize(), up = dir.clone().cross(side);
    const tan = Math.tan(cam.fov * Math.PI / 360) * .95;
    let d = 0;
    for (const x of [-half, half]) for (const y of [-52, 52]) for (const z of [-ZC, 186 - ZC]) {
      const p = new THREE.Vector3(x, y, z);
      d = Math.max(d, p.dot(dir) + Math.max(Math.abs(p.dot(side)) / cam.aspect, Math.abs(p.dot(up))) / tan);
    }
    cam.position.set(mid, 0, ZC).addScaledVector(dir, d);
    cam.lookAt(mid, 0, ZC);
    gl.render(scene, cam);
  };

  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const mix = (a, b, k) => a + (b - a) * k;
  const enter = p => { phase = p; step = 0; base = pose; };
  // Number of pockets changed: the spindle steps back, the row changes, then the change goes on with what the spindle holds
  const advance = dt => {
    if (shown !== wanted && phase !== 'clear' && phase !== 'leave') enter('leave');
    if (phase === 'leave') {
      step = Math.min(1, step + dt / .7);
      // A tool whose pocket goes away leaves the picture with the spindle
      const top = held() >= wanted ? SAFE + 260 : SAFE;
      pose = { ...base, z: mix(base.z, Math.max(top, base.z), smooth(0, .6, step)), y: mix(base.y, BACK, smooth(.5, 1, step)) };
      if (step === 1) phase = 'clear';
    } else if (phase === 'clear') {
      const gap = wanted - shown;
      shown = Math.abs(gap) < dt / 1.3 ? wanted : shown + Math.sign(gap) * dt / 1.3;
      if (shown === wanted) {
        const tool = held();
        if (tool >= 0 && tool < wanted) { from = tool; to = (tool + 1) % wanted; time = 0; }
        else { to = to < wanted ? to : 0; from = to; time = time >= CHECK ? CHECK : EMPTY; }
        enter('return');
      }
    } else if (phase === 'return') {
      step = Math.min(1, step + dt / .6);
      const goal = change(time), k = smooth(0, 1, step), a = base.turn % 360;
      pose = { u: mix(base.u, goal.u, k), y: goal.y, z: mix(base.z, goal.z, k), turn: mix(a, goal.turn % 360, k) };
      if (step === 1) phase = 'run';
    } else {
      if (playing) time += dt;
      if (time >= DONE) { time = READY; changes = 1; }
      else if (time >= END && time < CHECK) { time -= END; from = to; to = (to + 1) % wanted; unload = changes-- < 1; }
      else if (unload && time >= EMPTY && time < CHECK) { time = CHECK; unload = false; }
      pose = change(time);
    }
  };
  const tick = now => {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (still.matches && (shown !== wanted || phase !== 'run')) for (let i = 0; i < 400 && (shown !== wanted || phase !== 'run'); i++) advance(.05);
    else advance(dt);
    draw();
    frame = seen && (playing || shown !== wanted || phase !== 'run') ? requestAnimationFrame(tick) : 0;
  };
  go = () => { if (!frame) { last = performance.now(); frame = requestAnimationFrame(tick); } };
  const button = () => {
    pause.setAttribute('aria-label', FR ? (playing ? "Mettre l'animation en pause" : "Lancer l'animation") : playing ? 'Pause the animation' : 'Play the animation');
    pause.querySelector('path').setAttribute('d', playing ? 'M5 3h3.5v14H5zM11.5 3H15v14h-3.5z' : 'M5 3l12 7-12 7z');
  };
  // Visitors who asked for less motion get a still view of the first moment, the same as hero.jpg
  if (still.matches) playing = false;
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
  pause.hidden = false;
  pause.addEventListener('click', () => { playing = !playing; button(); go(); });
  still.addEventListener('change', () => { playing = !still.matches; button(); go(); });
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; go(); }).observe(stage);
  button();
};
// Without WebGL or without the meshes, the still picture stays in place
if (window.THREE) fetch(MESHES).then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).then(start).catch(e => console.warn('3D model not shown:', e));
}
