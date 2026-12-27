// OpenATC modular row, native parametric model for SolidCraft (run_script). Lengths in mm.
const P = (name: string, expression: string, unit?: string) => parameters.add(unit === undefined ? { name, expression } : { name, expression, unit });
P("pockets", "2", "");
P("pitch", "100 mm");
P("depth", "95 mm");
P("base_h", "10 mm");
P("clearance", "0.2 mm");
P("tail_y", "23 mm");
P("tail_l", "7.5 mm");
P("tail_root", "9 mm");
P("tail_tip", "14 mm");
P("beam_z", "106 mm");
P("lead_in", "0.4 mm");
P("beam_y", "13.5 mm");         // the beam runs beside the pocket axis
P("post_l", "100 mm"); P("post_r", "58.5 mm");   // axis of the nearest pocket to the inner face of a post
P("post_arm", "14 mm"); P("slit", "2 mm");
P("cap_l", "36 mm"); P("head_l", "110 mm"); P("setter_off", "83 mm");
P("end_top", "114 mm"); P("pocket_top", "90 mm");   // head and end cap at one height, pockets lower
P("edge", "4 mm"); P("edge_in", "2.5 mm");           // 45 degree chamfer of the top edges, outside and inside
P("cable", "3.3 mm"); P("print_skin", "0.3 mm");
P("wall", "2.4 mm");                                 // walls and top of the head and of the end cap
const K = "((tail_tip-tail_root)/(2*tail_l))";

// two dovetails drawn from the contact plane x0; dir = +1/-1 is the side they point to
function tails(name: string, x0: string, dir: 1 | -1, socket: boolean, body: string, h = "base_h") {
  const s = dir > 0 ? "+" : "-", b = dir > 0 ? "-" : "+";
  const g = socket ? `clearance*sqrt(1+${K}^2)` : "0 mm";
  const L = socket ? "(tail_l+clearance)" : "tail_l";
  const near = `(tail_root/2 - ${K}*1 mm + ${g})`, far = `(tail_root/2 + ${K}*${L} + ${g})`;
  sketch.create({ plane: "XY", name: name + " sketch" });
  for (const c of ["-", ""]) {
    const y = `${c}tail_y`;
    sketch.line({ closed: true, points: [
      [`${x0} ${b} 1 mm`, `${y} - ${near}`], [`${x0} ${s} ${L}`, `${y} - ${far}`],
      [`${x0} ${s} ${L}`, `${y} + ${far}`], [`${x0} ${b} 1 mm`, `${y} + ${near}`]] });
  }
  sketch.finish({});
  solid.extrude({ distance: h, operation: socket ? "cut" : "join", targets: [body], name });
}

// ---- base ----
solid.box({ length: "pitch", width: "depth", height: "base_h", corner: ["-pitch/2", "-depth/2", 0], name: "Base plate", body_name: "Base 1" });
const T = ["Base 1"];
// recess: original outline, 4 arcs R42.5 and 4 arcs R35.25, floor at 3 mm
sketch.create({ plane: { origin: [0, 0, 3], x_dir: [1, 0, 0], y_dir: [0, 1, 0] }, name: "Recess sketch" });
const a = Math.asin(11 / 42.5), b = Math.asin(9.1233 / 35.25), H = Math.PI / 2;
const at = (r: number, t: number): [number, number] => [r * Math.cos(t), r * Math.sin(t)];
for (let i = 0; i < 4; i++) {
  const q = i * H;
  sketch.arc.three_point({ start: at(35.25, q - b), end: at(35.25, q + b), through: at(35.25, q) } as any);
  sketch.line({ points: [at(35.25, q + b), at(42.5, q + a)] });
  sketch.arc.three_point({ start: at(42.5, q + a), end: at(42.5, q + H - a), through: at(42.5, q + H / 2) } as any);
  sketch.line({ points: [at(42.5, q + H - a), at(35.25, q + H - b)] });
}
sketch.finish({});
solid.extrude({ distance: "base_h", operation: "cut", targets: T, name: "Recess" });
solid.cylinder({ diameter: 39.6, height: 6, base: [0, 0, 2], operation: "join", targets: T, name: "Centre ring" });
solid.cylinder({ diameter: 29.6, height: 30, base: [0, 0, -5], operation: "cut", targets: T, name: "Centre bore" });
for (const [i, x, y] of [[1, 1, 1], [2, -1, 1], [3, -1, -1], [4, 1, -1]]) {
  solid.cylinder({ diameter: 6.6, height: 12, base: [37.5 * x, 37.5 * y, -1], operation: "cut", targets: T, name: `Table screw ${i}` });
  solid.cylinder({ diameter: 11, height: 12, base: [37.5 * x, 37.5 * y, 4], operation: "cut", targets: T, name: `Screw head ${i}` });
}
for (const [i, x, y] of [[1, 1, 0], [2, 0, 1], [3, -1, 0], [4, 0, -1]]) {
  solid.cylinder({ diameter: 3.332, height: 12, base: [42.5 * x, 42.5 * y, -1], operation: "cut", targets: T, name: `Body screw ${i}` });
}
tails("Base sockets", "-pitch/2", 1, true, "Base 1");
tails("Base dovetails", "pitch/2", 1, false, "Base 1");
expect({ bodies: 1, volume_mm3: 56765.4, bbox: { min: [-50, -47.5, 0], max: [57.5, 47.5, 10] } });

// lead-in chamfer on the dovetails, top and bottom
const e: number[][] = [];
for (const z of [0, 10]) for (const c of [-23, 23]) {
  e.push([57.5, c, z], [53.75, c + 5.75, z], [53.75, c - 5.75, z]);
  e.push([-42.3, c, z], [-46.15, c + 5.994, z], [-46.15, c - 5.994, z]);
}
solid.chamfer({ body: "Base 1", edges: e, distance: "lead_in", name: "Dovetail lead-in" });
expect({ bodies: 1, volume_mm3: 56746.04, tol: 0.00002 });

// cable step under the back edge
const cut = (n: string, T: string[], corner: any[], l: any, w: any, h: any) => solid.box({ length: l, width: w, height: h, corner, name: n, operation: "cut", targets: T } as any);
const join = (n: string, T: string[], corner: any[], l: any, w: any, h: any) => solid.box({ length: l, width: w, height: h, corner, name: n, operation: "join", targets: T } as any);
const make = (n: string, body: string, corner: any[], l: any, w: any, h: any) => solid.box({ length: l, width: w, height: h, corner, name: n, operation: "new", body_name: body } as any);
const hole = (n: string, T: string[], d: any, base: any[], h: any) => solid.cylinder({ diameter: d, height: h, base, operation: "cut", targets: T, name: n } as any);
cut("Cable step", T, ["-pitch/2 - 1 mm", "depth/2 - cable", -1], "pitch + 2 mm", "cable + 1 mm", 5);
// mouths of the 4 cover screws widened for M3 x 5.7 mm heat-set inserts, and a rib between the back one and the cable
solid.box({ length: "8 mm", width: "1.2 mm", height: "4 mm", corner: ["-4 mm", "depth/2 - cable", 0], operation: "join", targets: T, name: "Cable step rib" } as any);
for (const [i, x, y] of [[1, 1, 0], [2, 0, 1], [3, -1, 0], [4, 0, -1]]) solid.cylinder({ diameter: 4, height: 7, base: [42.5 * x, 42.5 * y, "base_h - 6.7 mm"], operation: "cut", targets: T, name: `Insert hole ${i}` } as any);

// bead of a cover (d = 2.8) or its groove in a foot (d = 3.6)
const bar = (n: string, T: string[], operation: string, d: number, x: string, l: number) => {
  for (const [w, y] of [["front", "-depth/2 - 0.8 mm"], ["back", "depth/2 + 0.8 mm"]])
    solid.cylinder({ diameter: d, height: l, base: [x, y, 7], axis: [1, 0, 0], operation, targets: T, name: `${n} ${w}` } as any);
};
bar("Clip groove", T, "cut", 3.6, "-21 mm", 42);

// ---- head and end cap: one piece each, a box open below. Everything goes in from below, before it is screwed to the table ----
type At = [number, number, number];
// 45 degree chamfer of the four top edges of a box: at = its left, right and top with the default parameters (used to pick the edges)
const soften = (B: string, n: string, [a, b, z]: At, y: number, d: string) =>
  solid.chamfer({ body: B, edges: [[(a + b)/2, -y, z], [(a + b)/2, y, z], [a, 0, z], [b, 0, z]], distance: d, name: `${B} ${n}` });
const HD = "Head (sensor + tool setter)", HT = [HD], J = "(-pitch/2)", X = "(-pitch/2 - setter_off)";
const CP = "End cap", CT = [CP], E = "((pockets - 0.5)*pitch)";
const tube = (n: string, T: string[], operation: string, d: any, base: any[], h: any) => solid.cylinder({ diameter: d, height: h, base, operation, targets: T, name: n } as any);
const upright = (y: number) => ({ origin: [0, y, 0], x_dir: [1, 0, 0], y_dir: [0, 0, 1] });
const prism = (n: string, T: string[], operation: string, y: number, l: number, points: any[]) => {
  sketch.create({ plane: upright(y), name: n + " sketch" } as any); sketch.line({ closed: true, points }); sketch.finish({});
  solid.extrude({ distance: l, operation, targets: T, name: n } as any);
};
// five walls, open on the joint below the top of the bases, and the foot of the joint, sloped at 45 degrees above: printed upside down, it grows out of the wall
function shell(p: string, B: string, x0: string, l: string, j: string, s: 1 | -1, at: At) {
  const T = [B], q = s > 0 ? "+" : "-";
  make(p + " box", B, [x0, "-depth/2 - wall", 0], l, "depth + 2*wall", "end_top");
  cut(p + " inside", T, [`${x0} + wall`, "-depth/2", -1], `${l} - 2*wall`, "depth", "end_top - wall + 1 mm");
  soften(B, "inner edges", [at[0] + 2.4, at[1] - 2.4, at[2] - 2.4], 47.5, "edge_in");
  cut(p + " joint opening", T, [s > 0 ? `${j} - 1 mm` : `${j} - 4 mm`, "-depth/2", -1], s > 0 ? 4 : 5, "depth", "base_h + 1.3 mm");
  prism(p + " foot", T, "join", 35, 70, ([["0 mm", "0 mm"], ["12 mm", "0 mm"], ["12 mm", "base_h"], ["wall", "base_h + 12 mm - wall"], ["0.2 mm", "base_h + 12 mm - wall"], ["0.2 mm", "base_h + 0.3 mm"], ["0 mm", "base_h + 0.3 mm"]] as any[])
    .map(([x, z]) => [`${j} ${q} (${x})`, z]));
}
// hollow sensor post. A = its inner face, s = direction of its outer face
function post(p: string, B: string, A: string, s: 1 | -1) {
  const put = (f: any, n: string, from: string, len: string, y: any, w: any, z: any, h: any) =>
    f(`${p} ${n}`, [B], [s > 0 ? `${A} + ${from}` : `${A} - (${from}) - (${len})`, y, z], len, w, h);
  put(join, "post", "0 mm", "post_arm", "beam_y - 8 mm", 16, 0, "end_top - 1 mm");
  put(cut, "sensor housing", "3 mm", "8.6 mm", "beam_y - 5.3 mm", 10.6, -1, "end_top - wall + 1 mm");
  put(cut, "beam window", "-1 mm", "5 mm", "beam_y - slit/2", "slit", "beam_z - 10 mm", 14);
  put(cut, "sensor cable", "3 mm", "8.6 mm", "beam_y", "depth/2 - beam_y", -1, 9);
}
// ways of the M6 table screws and of their key, from the top. A 0.3 mm skin over each hole makes it printable: cut it out
type Way = [string, 1 | -1];
const bosses = (p: string, T: string[], ways: Way[]) => ways.forEach(([x, s], i) => {
  tube(`${p} screw way ${i + 1}`, T, "join", 15.1, [x, 37.5*s, 0], "end_top - 1 mm");
  join(`${p} screw way ${i + 1} web`, T, [`${x} - 1.2 mm`, s > 0 ? "37.5 mm" : "-depth/2 - 1 mm", 8], 2.4, "depth/2 - 36.5 mm", "end_top - 9 mm");
});
const bores = (p: string, T: string[], ways: Way[]) => ways.forEach(([x, s], i) => {
  hole(`${p} screw ${i + 1}`, T, 6.6, [x, 37.5*s, -1], "7 mm - print_skin");
  hole(`${p} screw ${i + 1} head`, T, 11.5, [x, 37.5*s, 6], "end_top");
  hole(`${p} screw ${i + 1} plug seat`, T, 13.6, [x, 37.5*s, "end_top - 1.2 mm"], 3);
});
const duct = (p: string, T: string[], x: string, l: string) => join(p + " beam duct", T, [x, "beam_y - 5 mm", "beam_z - 10 mm"], l, 10, "end_top - beam_z + 9 mm");
const slot = (p: string, T: string[], x: string, l: string) => cut(p + " beam slot", T, [x, "beam_y - 1.5 mm", "beam_z - 6 mm"], l, 3, 9.5);

// head: tool setter, status LEDs, funnel, left sensor post
const AH: At = [-162, -50.2, 114], HW: Way[] = [[`${J} - 100 mm`, -1], [`${J} - 10 mm`, -1], [`${J} - 60 mm`, 1]];
shell("Head", HD, `${J} - head_l - 2 mm`, "(head_l + 1.8 mm)", J, -1, AH);
join("Button plate", HT, [`${X} - 13 mm`, -16, "end_top - 5 mm"], 26, 32, 4);
join("LED plate", HT, [`${X} - 15 mm`, -26, "end_top - 9 mm"], 30, 11, 8);
join("Push wall front", HT, [`${J} - head_l - 1 mm`, -16.6, 0], "head_l - post_arm - post_l + pitch/2 + 2 mm", 1.6, "end_top - 1 mm");   // the push on the button goes down to the table
join("Push wall back", HT, [`${J} - head_l - 1 mm`, 15, 0], "head_l - post_arm - post_l + pitch/2 + 2 mm", "wall", "end_top - 1 mm");
// funnel: room for a nut down to the beam, then for a cutter
const funnel = (n: string, operation: string, t: number, z0: number, z1: string) => {
  const o = { operation, targets: HT }, W = `(${J} - 26.6 mm)`;
  solid.cylinder({ ...o, diameter: 23 + 2*t, height: 88.5 - z0, base: [W, 24, z0], name: n + " tube" } as any);
  solid.cone({ ...o, diameter: 23 + 2*t, top_diameter: 42 + 2*t, height: 9.5, base: [W, 24, 88.5], name: n + " cone" } as any);
  solid.cylinder({ ...o, diameter: 42 + 2*t, height: `${z1} - 98 mm`, base: [W, 24, 98], name: n + " mouth" } as any);
};
duct("Head", HT, "-post_l - 1 mm", "post_l - pitch/2");
funnel("Funnel", "join", 1.6, 0, "end_top");
post("Head", HD, "-post_l", -1); bosses("Head", HT, HW); soften(HD, "edges", AH, 49.9, "edge");
bores("Head", HT, HW); funnel("Funnel inside", "cut", 0, -1, "(end_top + 1 mm)"); slot("Head", HT, "-post_l - 1 mm", "post_l - pitch/2 + 2 mm");
hole("Button hole", HT, 16.2, [X, 0, "end_top - 9 mm"], 10); hole("Button rim", HT, 18.8, [X, 0, "end_top - 2 mm"], 3);
const leds = (n: string, T: string[], d: number, z: string, h: any) => { for (const [i, o] of [[1, "- 10 mm"], [2, ""], [3, "+ 10 mm"]]) hole(`${n} ${i}`, T, d, [`${X} ${o}`, -20.5, z], h); };
leds("LED dome", HT, 5.2, "end_top - 10 mm", 11); leds("LED flange", HT, 6.1, "end_top - 10 mm", 3.6);
cut("Wires front", HT, [`${J} - head_l + 2 mm`, -18, -1], "head_l - post_arm - post_l + pitch/2 - 4 mm", 4, 9);
cut("Wires back", HT, [`${J} - head_l + 2 mm`, 14, -1], "head_l - post_arm - post_l + pitch/2 - 4 mm", 4, 9);
cut("Head cable step", HT, [`${J} - 70 mm`, "depth/2 - cable", -1], 20, "cable", 5);   // cable of the emitter, behind the back screw
cut("Cable exit", HT, [`${J} - head_l - 5 mm`, 34, -1], 6, "depth/2 - 34 mm", "base_h + 9 mm");
tails("Head dovetails", J, 1, false, HD);
prism("Head dovetails slope", HT, "cut", 60, 120, [[`${J}`, "base_h"], [`${J} + tail_l + 1 mm`, "base_h - tail_l - 1 mm"], [`${J} + tail_l + 1 mm`, "base_h + 0.2 mm"], [`${J}`, "base_h + 0.2 mm"]]);   // grows at 45 degrees when printed upside down
const lead = (body: string, x: number, socket: boolean) => solid.chamfer({ body, distance: "lead_in", name: body + " lead-in", edges: [-23, 23].flatMap(c => socket
  ? [[x + 7.7, c, 0], [x + 3.85, c + 5.994, 0], [x + 3.85, c - 5.994, 0]] : [[x + 7.5, c, 0], [x + 3.75, c + 5.75, 0], [x + 3.75, c - 5.75, 0]]) });
lead(HD, -50, false);

// end cap: right sensor post, follows the number of pockets
const AC: At = [150.2, 188, 114], CW: Way[] = [[`${E} + 28 mm`, -1], [`${E} + 28 mm`, 1]];
shell("Cap", CP, `${E} + 0.2 mm`, "(cap_l + 1.8 mm)", E, 1, AC);
duct("Cap", CT, `${E} + 1 mm`, "post_r - pitch/2");
post("Cap", CP, `${E} + post_r - pitch/2`, 1); bosses("Cap", CT, CW); soften(CP, "edges", AC, 49.9, "edge");
bores("Cap", CT, CW); slot("Cap", CT, `${E} - 1 mm`, "post_r - pitch/2 + 2 mm");
tails("Cap sockets", E, 1, true, CP, "base_h + 0.3 mm");
lead(CP, 150, true);

// small printed parts: a prop keeps each sensor up, a plug closes each screw way
const props: string[] = [], plugs: string[] = [];
for (const [n, x, g] of [["left", "-post_l - 11.4 mm", "-post_l - 11.5 mm"], ["right", `${E} + post_r - pitch/2 + 3.2 mm`, `${E} + post_r - pitch/2 + 6.6 mm`]]) {
  const B = "Sensor prop " + n; props.push(B);
  make(B, B, [x, "beam_y - 5.1 mm", 0], 8.2, 10.2, "beam_z - 14.8 mm");
  cut(B + " groove", [B], [g, "beam_y - 2.4 mm", -1], 4.9, 4.8, "beam_z"); cut(B + " cable", [B], [g, "beam_y - 6 mm", -1], 4.9, 12, 10);
}
for (const [p, ways] of [["head", HW], ["end cap", CW]] as [string, Way[]][]) ways.forEach(([x, s], i) => {
  const B = `Screw plug ${p} ${i + 1}`; plugs.push(B);
  solid.cylinder({ diameter: 11.3, height: 8, base: [x, 37.5*s, "end_top - 8 mm"], operation: "new", body_name: B, name: B } as any);
  tube(B + " rim", [B], "join", 13.3, [x, 37.5*s, "end_top - 1.2 mm"], 1.2); hole(B + " pull hole", [B], 2.5, [x, 37.5*s, "end_top - 5 mm"], 6);
});

// ---- pocket cover: a thin box that clips on the base ----
function cover(B: string, x0: string, l: string, top: string, low: [number, number], clip: number, at: At) {
  const C = [B];
  make(B, B, [x0, "-depth/2 - 2.4 mm", 0.5], l, "depth + 4.8 mm", `${top} - 0.5 mm`);
  cut(B + " inside", C, [`${x0} + 1.2 mm`, "-depth/2 - 0.8 mm", -1], `${l} - 2.4 mm`, "depth + 1.6 mm", `${top} - 0.8 mm`);
  soften(B, "inner edges", [at[0] + 1.2, at[1] - 1.2, at[2] - 1.8], 48.3, "edge_in");
  if (low[0] > 1) cut(B + " left opening", C, [`${x0} - 1 mm`, "-depth/2 - 0.8 mm", -1], 3, "depth + 1.6 mm", low[0] + 1);
  if (low[1] > 1) cut(B + " right opening", C, [`${x0} + ${l} - 2 mm`, "-depth/2 - 0.8 mm", -1], 3, "depth + 1.6 mm", low[1] + 1);
  bar(B + " clip", C, "join", 2.8, `${x0} + (${l})/2 - ${clip / 2} mm`, clip);
}
const C1 = "Cover pocket 1", A1: At = [-49.8, 49.8, 90];
cover(C1, "(-pitch/2 + 0.2 mm)", "(pitch - 0.4 mm)", "pocket_top", [10.3, 10.3], 40, A1);
hole(C1 + " opening", [C1], 80.8, [0, 0, "pocket_top - 5 mm"], 8);
soften(C1, "edges", A1, 49.9, "edge");

// ---- bought parts ----
const BT = "Bought: 16 mm push button", N = "Bought: M16 nut";
solid.cylinder({ diameter: 15.8, height: 32.5, base: [X, 0, "end_top - 34.5 mm"], operation: "new", body_name: BT, name: BT } as any);
solid.cylinder({ diameter: 18, height: 2, base: [X, 0, "end_top - 2 mm"], operation: "join", targets: [BT], name: "Button bezel" } as any);
solid.cylinder({ diameter: 11.5, height: 1, base: [X, 0, "end_top"], operation: "join", targets: [BT], name: "Button head" } as any);
solid.cylinder({ diameter: 21.5, height: 3, base: [X, 0, "end_top - 10 mm"], operation: "new", body_name: N, name: N } as any);
hole("Nut bore", [N], 15.8, [X, 0, "end_top - 11 mm"], 5);
make("Bought: IR receiver", "Bought: IR receiver", ["-post_l - 11.4 mm", "beam_y - 5 mm", "beam_z - 14.5 mm"], 8, 10, 20);
make("Bought: IR emitter", "Bought: IR emitter", ["(pockets - 1)*pitch + post_r + 3.4 mm", "beam_y - 5 mm", "beam_z - 14.5 mm"], 8, 10, 20);
const colour = (bodies: string[], color: string) => cmd("appearance.assign", { bodies, color, opacity: 1 });
colour([HD, CP], "#e07a2f"); colour([C1, ...props, ...plugs], "#f0b27a"); colour([BT, N], "#aeb6bd");
colour(["Bought: IR receiver", "Bought: IR emitter"], "#c03a3a");
for (const [c, o, col] of [["green", "- 10 mm", "#2fbf5b"], ["amber", "", "#ffb000"], ["blue", "+ 10 mm", "#3b82f6"]]) {
  const n = "Bought: 5 mm LED " + c;
  solid.cylinder({ diameter: 5.8, height: 1, base: [`${X} ${o}`, -20.5, "end_top - 7.4 mm"], operation: "new", body_name: n, name: n } as any);
  solid.cylinder({ diameter: 5, height: 7.6, base: [`${X} ${o}`, -20.5, "end_top - 6.4 mm"], operation: "join", targets: [n], name: n + " dome" } as any);
  colour([n], col);
}

// ---- row: one base per pocket ----
solid.pattern.rectangular({ bodies: ["Base 1"], dir1: [1, 0, 0], count1: "pockets", spacing1: "pitch", name: "Row of bases" } as any);
solid.pattern.rectangular({ bodies: [C1], dir1: [1, 0, 0], count1: "pockets", spacing1: "pitch", name: "Row of covers" } as any);
// Then insert the assembly of the original OpenATC parts (one pocket) and repeat its bodies with the same pattern. OpenATC-Modular.sc already holds all of it. Before repeating them,
// change the "Top body" of that assembly (OpenATC-Modular-Top-main-body): fill the mouths of its 3 screw holes and drill them for the inserts:
// for (const [i, a] of [[1, 15], [2, 135], [3, 255]]) {
//   const p = [28 * Math.cos(a * Math.PI / 180), 28 * Math.sin(a * Math.PI / 180), 81.3], B = ["Top body"];
//   solid.cylinder({ diameter: 5.2, height: 6.7, base: p, operation: "join", targets: B, name: `Top body screw ${i} filled` } as any);
//   solid.cylinder({ diameter: 4, height: 7.7, base: p, operation: "cut", targets: B, name: `Top body insert hole ${i}` } as any);
// }
