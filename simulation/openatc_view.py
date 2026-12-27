#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later (it uses the Python modules of LinuxCNC, which are under the GPL)
"""3D machine (Vismach) with the OpenATC block. Every moving part follows a HAL pin: no animation is stored here.
The parts are the ones of the 3D view of the website. OPENATC_LANG=fr for a window in French."""
import base64, json, math, os, signal, sys, time, tkinter
D = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, D)
import hal, vismach
from vismach import *
from plant import P1, PITCH, Z_TOUCH, PLANK, SETTER, BEAM_Y, LEN, NUT, TABLE, Z_BEAM
FLOOR = Z_BEAM-TABLE                      # machine Z of the top of the table
FR = os.environ.get('OPENATC_LANG', 'en') == 'fr'
F, B, S, I, O_ = hal.HAL_FLOAT, hal.HAL_BIT, hal.HAL_S32, hal.HAL_IN, hal.HAL_OUT
h = hal.component('view')
for n, t, d in [('x', F, I), ('y', F, I), ('z', F, I), ('rpm', F, I), ('tip', F, I), ('nut', S, I), ('threaded', S, I), ('beam', B, I), ('open', B, I),
                ('lamp', F, I), ('fault', S, hal.HAL_IO), ('reset', B, O_), ('camera', S, hal.HAL_IO)]: h.newpin(n, t, d)

def rgb(c, a=1): return [int(c[i:i+2], 16)/255 for i in (1, 3, 5)]+[a]
class Mesh:
    """Part of the CAD model, with its edges"""
    data = {p['id']: p for p in json.load(open(D+'/../docs/viewer/parts.json'))}
    def __init__(s, name): s.name, s.list = name, None
    def draw(s):
        if s.list is None:
            p = {k: base64.b64decode(s.data[s.name][k]) for k in 'vnfl'}
            s.list = glGenLists(1); glNewList(s.list, GL_COMPILE); glPushMatrix(); glScalef(.01, .01, .01)
            glEnableClientState(GL_VERTEX_ARRAY); glEnableClientState(GL_NORMAL_ARRAY)
            glVertexPointer(3, GL_SHORT, 0, p['v']); glNormalPointer(GL_BYTE, 0, p['n'])
            glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(1, 1)
            glDrawElements(GL_TRIANGLES, len(p['f'])//2, GL_UNSIGNED_SHORT, p['f'])
            glDisable(GL_POLYGON_OFFSET_FILL); glDisableClientState(GL_NORMAL_ARRAY)
            if p['l']:
                glDisable(GL_LIGHTING); glColor4f(.09, .2, .23, .55); glVertexPointer(3, GL_SHORT, 0, p['l']); glDrawArrays(GL_LINES, 0, len(p['l'])//6); glEnable(GL_LIGHTING)
            glDisableClientState(GL_VERTEX_ARRAY); glPopMatrix(); glEndList()
        glCallList(s.list)
class Paint(Color):
    """Colour that may be a function, for the lamps"""
    def __init__(s, color, parts): Color.__init__(s, None, parts); s.get = color if callable(color) else lambda: color
    def apply(s): s.color = s.get(); Color.apply(s)
class Glow(Paint):
    def apply(s): Paint.apply(s); glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, s.color)
class Place(Collection):
    """Position and rotation about Z computed from the HAL pins. None = not drawn"""
    def __init__(s, parts, where): Collection.__init__(s, parts); s.where = where
    def traverse(s):
        w = s.where()
        if w is None: return
        glPushMatrix(); glTranslatef(*w[:3])
        if len(w) > 3: glRotatef(w[3], 0, 0, 1)
        Collection.traverse(s); glPopMatrix()
def box(c, x, y, z, sx, sy, sz): return Color(rgb(c), [Box(x, y, z, x+sx, y+sy, z+sz)])
def rod(c, z0, r0, z1, r1): return Color(rgb(c), [CylinderZ(z0, r0, z1, r1)])

# ---------- State of the moving parts, from the pins ----------
class St: turn = 0; park = [0, 0, 0]; held = 0; stamp = time.time()
st = St()
nose = lambda: h['z']-FLOOR                                  # spindle nose above the table
def over(i): return math.dist((P1[0]+PITCH*(i-1), P1[1]), (h['x'], h['y'])) < 3
def nut_low(i):
    """Underside of nut i above the table: carried by the spindle, on its thread, or resting in the pocket"""
    if h['threaded'] == i: return nose()-NUT-3*(h['fault'] == 4)
    if h['nut'] == i or not over(i): return 77
    return min(77, nose()-22+10*min(1, max(0, (99-nose())/11.5)))
def down(i): return min(26, max(0, 77-nut_low(i))) if over(i) else 0
def tool_at(i):
    if h['threaded'] == i: return h['x'], h['y'], nut_low(i), st.park[i]
    return P1[0]+PITCH*(i-1), P1[1], nut_low(i), st.park[i]
def tick():
    now = time.time(); step = h['rpm']*6*(now-st.stamp)/10; st.stamp = now       # drawn 10 times slower than it turns
    st.turn = (st.turn-step) % 360
    if h['threaded']: st.park[h['threaded']] = (st.park[h['threaded']]-step) % 360

# ---------- Tools: z = 0 under the nut ----------
def tool(i):
    r, tip = (2, 3)[i-1], LEN(i)-NUT; col = ('#c9ced0', '#e0b84a')[i-1]
    cutter = Place([rod(col, -tip+17, r, 0, r), rod(col, -tip, r*.55, -tip+18, r*.55), Color(rgb(col), [Flute(r, -tip, 18)])],
                   lambda: None if h['fault'] == 3 and h['threaded'] == i else (0, 0, 0))
    return Place([Translate([Color(rgb('#2f6fa8'), [Mesh('ecrou')])], 0, 0, -76.9), rod('#d9c9a0', 0, 7.6, 24, 10.3), box('#f2d24a', 15.4, -1.5, 6, 2, 3, 12), cutter], lambda: tool_at(i))
class Flute:
    def __init__(s, r, z, n): s.r, s.z, s.n = r, z, n
    def draw(s):
        for a0 in (0, math.pi):
            glBegin(GL_TRIANGLE_STRIP)
            for k in range(41):
                z = s.n*k/40; a = a0+z*.35; glNormal3f(-math.sin(a), math.cos(a), 0)
                glVertex3f(0, 0, s.z+z); glVertex3f(s.r*math.cos(a), s.r*math.sin(a), s.z+z)
            glEnd()

# ---------- OpenATC block, z = 0 on the table ----------
COVER, FOOT = '#ffb878', '#ff9540'
def part(name, colour, x=0, y=0, z=0): return Translate([Color(rgb(colour), [Mesh(name)])], x, y, z)
def pocket(i):
    sink = lambda: (0, 0, -max(0, (down(i)-3)/2))
    return Translate([part('embase', FOOT), part('cPoste', COVER), part('corpsBas', '#8fa3ad'), part('capotBas', '#d5dbdc'),
        Place([part('corpsHaut', '#a9bac0'), part('capotHaut', '#e9eded')], sink), Place([part('porte', '#6fb7d6')], lambda: (0, 0, -down(i)))], P1[0]+PITCH*(i-1), P1[1], 0)
def blink(): return h['lamp'] >= 99 or (h['lamp'] > 1 and time.time() % .5 < .25)
def lamp(on, off, state): return Glow(lambda: rgb(on) if state() else rgb(off), [Sphere(0, 0, 0, 2.6)])
pressed = lambda: math.dist((h['x'], h['y']), SETTER) < 1 and h['tip']-FLOOR <= 115
press = lambda: (0, 0, max(-1.5, min(0, h['tip']-FLOOR-115)) if pressed() else 0)
J = P1[0]-PITCH/2; END = P1[0]+1.5*PITCH
head = Translate([part('tete', COVER), part('bouchon', COVER, -100, -37.5), part('bouchon', COVER, -10, -37.5), part('bouchon', COVER, -60, 37.5), part('ecrouM16', '#dfe6ea', -83),
    Place([part('bouton', '#dfe6ea', -83)], press), Translate([lamp('#2fe06a', '#1d5b34', lambda: True)], -93, -20.5, 112.7),
    Translate([lamp('#ffb000', '#5a4520', blink)], -83, -20.5, 112.7), Translate([lamp('#4aa0ff', '#24466b', pressed)], -73, -20.5, 112.7)], J, P1[1], 0)
cap = Translate([part('embout', COVER), part('bouchon', COVER, 28, -37.5), part('bouchon', COVER, 28, 37.5)], END, P1[1], 0)
class Beam:
    """Red up to what interrupts it"""
    def draw(s):
        x0, x1 = J-50, END+9; stop = x1 if h['beam'] else min(x1, max(x0, h['x']-8))
        glDisable(GL_LIGHTING); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        for a, b, w, al in ((x0, x1, 2, .25), (x0, stop, 5, 1)):
            glLineWidth(w); glColor4f(1, .2, .2, al); glBegin(GL_LINES); glVertex3f(a, P1[1]+BEAM_Y, TABLE); glVertex3f(b, P1[1]+BEAM_Y, TABLE); glEnd()
        glLineWidth(1); glDisable(GL_BLEND); glEnable(GL_LIGHTING)

# ---------- Machine: fixed table, moving gantry ----------
STEEL, DARK = '#9fb0b6', '#5d6d74'
top = PLANK-FLOOR
table = Collection([box('#c8b48c', -110, -60, -18, 640, 520, 18), box(DARK, -140, -60, -40, 20, 520, 60), box(DARK, 540, -60, -40, 20, 520, 60),
                    box('#8d7a58', 50, 160, 0, 290, 180, top-18), box('#e3cd9f', 60, 170, top-18, 270, 160, 18)])
T0 = -FLOOR                                                 # height of the nose at machine Z = 0
gantry = [box(STEEL, -140, 95, 20, 20, 90, T0+200), box(STEEL, 540, 95, 20, 20, 90, T0+200), box(STEEL, -140, 125, T0+75, 700, 45, 75), box(DARK, -140, 121, T0+88, 700, 4, 10), box(DARK, -140, 121, T0+127, 700, 4, 10)]
saddle = [box(DARK, -55, 100, T0+60, 110, 21, 110)]
class Motor:
    """The motor turns see-through when it comes down over the block"""
    box = Box(-40, -36, 30, 40, 37, 200)
    def draw(s):
        a = 1 if h['y'] > P1[1]+70 else max(.22, min(1, .22+(nose()-125)/40))
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glPushAttrib(GL_LIGHTING_BIT)
        glEnable(GL_CULL_FACE); glMaterialfv(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE, rgb('#7d8c93', a)); s.box.draw(); glPopAttrib(); glDisable(GL_CULL_FACE); glDisable(GL_BLEND)
shaft = Place([rod('#c9ced0', .2, 11.6, 20, 11.6), box('#c9ced0', -14, -11, 14, 28, 22, 10), box('#f2d24a', 13.6, -1.5, 15, 2, 3, 8)], lambda: (0, 0, 0, st.turn))
spindle = [shaft, rod('#7d8c93', 24, 24, 30, 24), box(DARK, -35, 37, 60, 70, 13, 210)]
def axes(parts, use):
    for a, v in (('z', (0, 0, 1)), ('x', (1, 0, 0)), ('y', (0, 1, 0))):
        if a in use: parts = [HalTranslate(parts, h, a, *v)]
    return parts[0]
model = Collection([table, head, cap, pocket(1), pocket(2), axes(gantry, 'y'), axes(saddle, 'xy'), axes([Translate(spindle, 0, 0, T0)], 'xyz'), tool(1), tool(2), Beam(),
                    axes([Translate([Motor()], 0, 0, T0)], 'xyz')])

# ---------- Window ----------
class View(vismach.O):
    trace = []; centre = 0, 0, 0                          # point of the machine in the middle of the picture
    def basic_lighting(s):
        vismach.O.basic_lighting(s); s.r_back, s.g_back, s.b_back = rgb('#123c44')[:3]
        glEnable(GL_NORMALIZE); glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, 1); glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (.42, .44, .46, 1))
        glLightfv(GL_LIGHT0, GL_POSITION, (-.5, .7, 1, 0)); glLightfv(GL_LIGHT0, GL_AMBIENT, (0, 0, 0, 1)); glLightfv(GL_LIGHT0, GL_DIFFUSE, (.62, .61, .58, 1))
        glLightfv(GL_LIGHT1, GL_POSITION, (.9, .1, .5, 0)); glLightfv(GL_LIGHT1, GL_DIFFUSE, (.16, .18, .2, 1))
    def redraw(s, *a):
        if s.winfo_width() == 1: return
        glTranslatef(*[-c for c in s.centre]); tick(); s.model.traverse()
        x, y, z = h['x'], h['y'], h['tip']                 # what the cutter really traced in the stock
        cut = z < PLANK-.05 and 60 < x < 330 and 170 < y < 330 and h['nut']
        if cut and (not s.trace or s.trace[-1] is None or math.dist(s.trace[-1][:2], (x, y)) > .3): s.trace.append((x, y, h['nut']))
        elif not cut and s.trace and s.trace[-1]: s.trace.append(None)
        glDisable(GL_LIGHTING); glColor3f(.36, .22, .1); last = None
        for p in s.trace:
            if p and last:
                glLineWidth(4 if p[2] == 1 else 6); glBegin(GL_LINES); glVertex3f(last[0], last[1], top+.4); glVertex3f(p[0], p[1], top+.4); glEnd()
            last = p
        glLineWidth(1); glEnable(GL_LIGHTING)
L = lambda fr, en: fr if FR else en
app = tkinter.Tk(); app.title(L('OpenATC : machine simulée', 'OpenATC: simulated machine')); app.configure(bg='#0d2c32')
app.geometry(os.environ.get('VIEW_GEOMETRY', '1000x820+0+0'))
font = ('DejaVu Sans', 12); bar = tkinter.Frame(app, bg='#0d2c32'); bar.pack(side='bottom', fill='x', padx=10, pady=6)
info = [tkinter.Label(bar, font=font, bg='#0d2c32', fg='#e9eded', anchor='w', width=w) for w in (20, 20, 19, 19)]
for i, l in enumerate(info): l.grid(row=0, column=i, sticky='w', padx=4)
ctl = tkinter.Frame(bar, bg='#0d2c32'); ctl.grid(row=1, column=0, columnspan=4, sticky='w', pady=(4, 0))
FAULTS = L(['aucune panne', 'écrou resté sur la broche', 'écrou pas pris', 'fraise absente', 'écrou mal vissé', 'capteur mort', 'palpeur débranché'],
           ['no fault', 'nut stays on the spindle', 'nut not picked up', 'no cutter', 'nut not fully screwed on', 'dead sensor', 'setter unplugged'])
choice = tkinter.StringVar(value=FAULTS[0]); menu = tkinter.OptionMenu(ctl, choice, *FAULTS, command=lambda v: h.__setitem__('fault', FAULTS.index(v)))
menu.configure(font=font, width=24, highlightthickness=0)
CAMERAS = [(L('Bloc', 'Block'), -64, 28, 850, (205, 60, 120)), (L('Machine', 'Machine'), -60, 32, 1750, (205, 130, 130)), (L('Broche', 'Spindle'), -76, 18, 520, (250, 50, 125))]
def look(k):
    _, lat, lon, dist, centre = CAMERAS[k]; h['camera'] = look.now = k
    t.centre = centre; t.distance = dist; t.activate(); glMatrixMode(GL_MODELVIEW); glLoadIdentity()
    t.lat = t.lon = 0; t.set_viewangle(lat, lon, forcerotate=1); t.tkRedraw()
def reset():
    h['reset'] = 1; choice.set(FAULTS[0]); h['fault'] = 0; t.trace.clear(); app.after(200, lambda: h.__setitem__('reset', 0))
tkinter.Label(ctl, text=L('Panne :', 'Fault:'), font=font, bg='#0d2c32', fg='#ffb878').pack(side='left', padx=4); menu.pack(side='left')
tkinter.Button(ctl, text=L('Outils rangés, broche vide', 'Tools parked, spindle empty'), font=font, command=reset).pack(side='left', padx=8)
for k, c in enumerate(CAMERAS): tkinter.Button(ctl, text=c[0], font=font, command=lambda k=k: look(k)).pack(side='left', padx=2)
t = View(app, double=1, depth=1); t.pack(fill='both', expand=1); t.set_latitudelimits(-180, 180); t.near, t.far = 20, 6000
t.model = model; t.hud = Hud(); h.ready()
FPS = float(os.environ.get('VIEW_FPS', 25))
def update():
    t0 = time.time(); t.tkRedraw()
    if h['camera'] != look.now and 0 <= h['camera'] < len(CAMERAS): look(h['camera'])
    if 0 <= h['fault'] < len(FAULTS) and choice.get() != FAULTS[h['fault']]: choice.set(FAULTS[h['fault']])
    n = h['nut']
    info[0]['text'] = L('Broche : ', 'Spindle: ')+(L('vide', 'empty') if not n else L('outil ', 'tool ')+str(n))
    info[1]['text'] = L('Faisceau : ', 'Beam: ')+(L('libre', 'clear') if h['beam'] else L('coupé', 'cut'))
    info[1]['fg'] = '#e9eded' if h['beam'] else '#ff7a7a'
    info[2]['text'] = L('Palpeur : ', 'Setter: ')+(L('appuyé', 'pressed') if h['open'] else L('libre', 'free')); info[2]['fg'] = '#6fb7ff' if h['open'] else '#e9eded'
    info[3]['text'] = f"{abs(h['rpm']):.0f} {L('tr/min', 'rpm')} {'' if abs(h['rpm']) < 1 else '↻' if h['rpm'] > 0 else '↺'}"
    app.after(max(1, int(1000/FPS-(time.time()-t0)*1000)), update)
app.after(200, lambda: (look(int(os.environ.get('VIEW_CAMERA', 0))), update()))
def quit(*a): raise SystemExit
signal.signal(signal.SIGTERM, quit); signal.signal(signal.SIGINT, quit)
app.mainloop()
