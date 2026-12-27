"""OpenATC modular - printed parts added to OpenATC (https://github.com/sn3ro/OpenATC), MIT License.
Usage: python openatc_modular.py <folder of the original STEP files> <output folder>    (needs cadquery)
The STEP files keep the position of each part in the assembly. The STL files are turned the way they print, standing on z = 0:
slice them as they are. It also writes the STL files of the original parts that are still used: they go to hardware/stl, the others
to hardware/stl/modular. Then run docs/make_package.py."""
import sys
from math import cos, pi, sin, sqrt
import cadquery as cq
from cadquery import exporters, importers
SRC, OUT = (sys.argv[1:] + ['.', '.'])[:2]

PITCH, H = 100, 10                     # pocket pitch, foot thickness
TAIL_Y, TAIL_L, TAIL_ROOT, TAIL_TIP = 23, 7.5, 9, 14
GAP, LEAD = 0.2, 0.4                   # dovetail clearance, lead-in chamfer (absorbs the squashed first layer)
# sensor: one infrared break-beam along the whole row, 5 mm pair in 20 x 10 x 8 mm housings (Adafruit 2168 or similar)
# The beam is BESIDE the axis: it misses the parked collets (radius 10.5) and shanks, any nut on the spindle cuts it
BEAM_Y, BEAM_Z, SLIT = 13.5, 106, 2    # parked nuts end at 98.9
POST_L, POST_R = 100, 58.5              # inner face of each post to the axis of the nearest pocket
ARM_T, ARM_W = 14, 16                  # section of a post, hollow: the sensor slides up from below
CAP_L, HEAD_L = 36, 110                # length of the end cap and of the head, beyond the last joint
CABLE = 3.3                            # cable step under the back edge, from the end cap to the head
WELL = (-26.6, 24)                     # funnel of the head where a tool goes down to be checked, from the joint
# covers of the pockets: thin boxes printed upside down, they clip on the bases (bead in a groove) and hide the cables
C_WALL, C_SIDE, C_GAP = 1.6, 1.2, .8
C_EDGE, C_IN = 4, 2.5                   # 45 degree chamfer of the top edges, outside and inside: prints upside down without supports
C_END, C_POCKET = 114, 90              # top of the covers: head and cap at one height, pockets lower (their nose sticks out 3 mm)
# tool setter: one 16 mm stainless push button (M16 x 1, momentary, NO + NC snap contacts), the cutter presses its flat head
S_X = 83                               # button axis, from the joint with the first base
S_WALL = 5                             # thickness of the top held by the nut of the button

# three 5 mm status LEDs in front of the button, their domes stick out of the cover
LED_Y, LED_P = -20.5, 10               # distance to the row axis, spacing

# head and end cap: one piece each, a box open below. Everything goes in from below before it is screwed to the table
WALL, Y_IN = 2.4, 47.5                 # walls and top (6 lines of 0.4 mm), inner face of the front and back walls
Y_OUT = Y_IN+WALL
SHAFT, SEAT = 5.75, 6                  # way of the M6 cap screws and of their key, height of their seat
HEAD_SCREWS = [(-100, -37.5), (-10, -37.5), (-60, 37.5)]
CAP_SCREWS = [(28, -37.5), (28, 37.5)]
NUT_AF = 19                            # nut of the button, across flats: measure yours, it is only used by the wrench

# M3 x 5.7 mm brass heat-set inserts (4.6 mm across, 1.6 mm wall at least), they replace the self-tapping screws of OpenATC
INS_R, INS_D = 2, 6.7                  # radius and depth of the hole: 1 mm deeper than the insert, for the molten plastic
BASE_INS, BODY_INS = 42.5, 28          # screw circles of the bottom cover (4) and of the top cover (3)

def leds(r, z0, z1):
    return cyl(r, z0, z1, -S_X-LED_P, LED_Y).union(cyl(r, z0, z1, -S_X, LED_Y)).union(cyl(r, z0, z1, -S_X+LED_P, LED_Y))

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, y0, z0))

def tails(x, gap=0, h=H):
    """pair of dovetails whose root is on the plane x, pointing to +x"""
    r = cq.Workplane('XY')
    for y in (-TAIL_Y, TAIL_Y):
        w = cq.Workplane('XY').polyline([(x-1, y-TAIL_ROOT/2+1/3), (x+TAIL_L, y-TAIL_TIP/2),
                                         (x+TAIL_L, y+TAIL_TIP/2), (x-1, y+TAIL_ROOT/2-1/3)]).close()
        if gap: w = w.offset2D(gap, 'intersection')
        r = r.union(w.extrude(h))
    return r

def lead_in(part, x, bottom=False):
    """chamfers the dovetail edges, top and bottom (or only bottom), found just after the plane x"""
    def pick(e):
        c = e.Center()
        return x+.05 < c.x < x+TAIL_L+GAP+.05 and abs(abs(c.y)-TAIL_Y) < 8 and min(abs(c.z), 9 if bottom else abs(c.z-H)) < 1e-6
    edges = [e for e in part.edges().vals() if pick(e)]
    assert len(edges) == (6 if bottom else 12), len(edges)
    return part.newObject(edges).chamfer(LEAD)

def cable_step(b, x0, x1):
    return b.cut(box(x0-1, x1+1, 47.5-CABLE, 48, -1, 4))

def bar(r, x, l):
    """pair of round bars along X on the front and back faces: bead of a cover, or its groove in a foot"""
    c = cq.Workplane('YZ', origin=(x-l/2, 47.5+C_GAP, 7)).circle(r).extrude(l)
    return c.union(c.mirror('XZ'))

def grooves(b, x, l):
    return b.cut(bar(1.8, x, l))

def base():
    b = importers.importStep(SRC+'/OpenATC-Base-holder.step')
    for s in (-1, 1):                # 95 -> 100 mm: neighbours touch at the pitch
        b = b.union(cq.Workplane('XY').box(4, 95, H, centered=(True, True, False)).translate((s*48, 0, 0)))
    b = cable_step(b, -PITCH/2, PITCH/2).union(box(-4, 4, 44.19, 45.4, 0, 4))    # rib: wall between the back screw and the cable
    b = inserts(grooves(b, 0, 42), BASE_INS, 4, H)
    return lead_in(lead_in(b.cut(tails(-PITCH/2, GAP)), -PITCH/2).union(tails(PITCH/2)), PITCH/2)

def inserts(b, r, n, top):
    """widens the mouth of the n screw holes of OpenATC, on the circle r, for the inserts"""
    at = lambda q, l: cq.Workplane(obj=cq.Compound.makeCompound([
        cq.Solid.makeCylinder(q, l, cq.Vector(r*cos(2*pi*i/n), r*sin(2*pi*i/n), top-INS_D)) for i in range(n)]))
    full = b.union(at(INS_R+.6, INS_D))      # closes the old mouth and its chamfer first
    new = full.cut(at(INS_R, INS_D+1))
    assert abs(full.val().Volume()-new.val().Volume()-n*pi*INS_R**2*INS_D) < .5*n
    return new

def top_body():
    """top main body of OpenATC, only its 3 screw holes change. The original file also holds the nut holder"""
    b = max(importers.importStep(SRC+'/OpenATC-Top-main-body.step').solids().vals(), key=lambda s: s.Volume())
    return inserts(cq.Workplane(obj=b), BODY_INS, 3, 68)

def shell(x0, x1):
    """five walls. Returns the full outline, then the empty box"""
    o = box(x0, x1, -Y_OUT, Y_OUT, 0, C_END).faces('>Z').edges().chamfer(C_EDGE)
    return o, o.cut(box(x0+WALL, x1-WALL, -Y_IN, Y_IN, -1, C_END-WALL).faces('>Z').edges().chamfer(C_IN))

def shelf(s):
    """foot on the joint, sloped at 45 degrees above: printed upside down, it grows out of the wall. s = side of the part, -1 head, 1 end cap"""
    p = [(0, 0), (12, 0), (12, H), (WALL, H+12-WALL), (.2, H+12-WALL), (.2, H+.3), (0, H+.3)]
    return cq.Workplane('XZ', origin=(0, 35, 0)).polyline([(s*x, z) for x, z in p]).close().extrude(70)

def post(b, x, s, o):
    """hollow sensor post. x = its inner face, s = direction of its outer face (-1 left, 1 right)"""
    f = lambda a, c, *r: box(*sorted((x+s*a, x+s*c)), *r)
    y = BEAM_Y
    b = b.union(f(0, ARM_T, y-ARM_W/2, y+ARM_W/2, 0, C_END-1).intersect(o))
    b = b.cut(f(3, 11.6, y-5.3, y+5.3, -1, C_END-WALL))                        # sensor, then the prop that holds it up
    b = b.cut(f(-1, 4, y-SLIT/2, y+SLIT/2, BEAM_Z-10, BEAM_Z+4))               # window
    return b.cut(f(3, 11.6, y, Y_IN, -1, 8))                                   # cable, towards the back

def shafts(b, pts, o):
    """ways of the table screws, from the top. A 0.3 mm skin over each hole makes it printable: cut it out"""
    for x, y in pts:
        s = 1 if y > 0 else -1
        b = b.union(cyl(SHAFT+1.8, 0, C_END-1, x, y).union(box(x-1.2, x+1.2, *sorted((y, s*(Y_IN+1))), 8, C_END-1)).intersect(o))
    for x, y in pts:
        b = b.cut(cyl(3.3, -1, SEAT-.3, x, y)).cut(cyl(SHAFT, SEAT, C_END+1, x, y)).cut(cyl(6.8, C_END-1.2, C_END+1, x, y))
    return b

def plug():
    """closes the way of a table screw, flush. The small hole takes a hook or a screw to pull it out"""
    return cyl(6.65, 0, 1.2).union(cyl(SHAFT-.1, 0, 8)).cut(cyl(1.25, -1, 6))

def prop():
    """stands on the table under a sensor and keeps it up, with a groove for the cable. Prints lying on its back"""
    l = BEAM_Z-14.5-.3
    p = box(0, 8.2, -5.1, 5.1, 0, l).cut(box(3.4, 9, -2.4, 2.4, -1, l+1))
    return p.cut(box(3.4, 9, -6, 6, -1, 9))

def wrench():
    """tube that reaches the nut of the button from below, wires inside. Turn it by hand or with a rod in the holes"""
    w = cyl(12.9, 0, 130).cut(cq.Workplane('XY').polygon(6, (NUT_AF+.4)*2/sqrt(3)).extrude(12)).cut(cyl(9.5, -1, 131))
    return w.cut(cq.Workplane('XZ', origin=(0, 20, 122)).circle(3).extrude(40))

def cover(x0, x1, top, walls):
    """box open at the bottom. walls = lower edge of its left and right walls: above the dovetails, or down to the table"""
    y = 47.5+C_GAP
    c = outer(x0, x1, top).cut(box(x0+C_SIDE, x1-C_SIDE, -y, y, 0, top-1.8).faces('>Z').edges().chamfer(C_IN))
    for x, z in zip((x0, x1-C_SIDE), walls): c = c.cut(box(x-.01, x+C_SIDE+.01, -y, y, 0, z))
    l = 40 if x1-x0 > 60 else 16
    return c.union(bar(1.4, (x0+x1)/2, l))

def outer(x0, x1, top):
    y = 47.5+C_GAP+C_WALL
    return box(x0, x1, -y, y, .5, top).faces('>Z').edges().chamfer(C_EDGE)

def pocket_cover():
    return cover(-PITCH/2+.2, PITCH/2-.2, C_POCKET, (10.3, 10.3)).cut(cyl(40.4, C_POCKET-5, C_POCKET+1))

def funnel(t, top):
    """room for a nut down to the beam, then for a cutter down to the table. Its wall keeps the chips away from the rest"""
    p = [(0, 0), (11.5+t, 0), (11.5+t, 88.5), (21+t, 98), (21+t, top), (0, top)]
    return cq.Workplane('XZ').polyline(p).close().revolve(360, (0, 0), (0, 1)).translate((*WELL, 0))

def duct(x0, x1):
    """block around the beam, between a wall and a post"""
    return box(x0, x1, BEAM_Y-5, BEAM_Y+5, BEAM_Z-10, C_END-1)

def slit(x0, x1):
    """way of the beam through the covers"""
    return box(x0, x1, BEAM_Y-1.5, BEAM_Y+1.5, BEAM_Z-6, BEAM_Z+3.5)

def cyl(r, z0, z1, x=0, y=0):
    return cq.Workplane('XY', origin=(x, y, z0)).circle(r).extrude(z1-z0)

def end_cap():
    """right end, x = 0 on the joint"""
    o, b = shell(.2, CAP_L+2)
    b = b.cut(box(-1, 3, -Y_IN, Y_IN, -1, H+.3)).union(shelf(1))
    x = POST_R-PITCH/2
    b = shafts(post(b.union(duct(1, x+1).intersect(o)), x, 1, o), CAP_SCREWS, o)
    return lead_in(b.cut(slit(-1, x+1)).cut(tails(0, GAP, H+.3)), 0, bottom=True)

def head_tails():
    """same dovetails, cut at 45 degrees above: printed upside down, they grow out of the foot"""
    k = cq.Workplane('XZ', origin=(0, 60, 0)).polyline([(-2, 0), (TAIL_L+1, 0), (TAIL_L+1, H-TAIL_L-1), (0, H), (-2, H)]).close().extrude(120)
    return tails(0).intersect(k)

def head():
    """left end, x = 0 on the joint: sensor post, tool setter, status LEDs and funnel"""
    o, b = shell(-HEAD_L-2, -.2)
    b = b.cut(box(-4, 1, -Y_IN, Y_IN, -1, H+.3)).union(shelf(-1))
    x, z = -S_X, C_END
    b = b.union(box(x-13, x+13, -16, 16, z-S_WALL, z-1)).union(box(x-LED_P-5, x+LED_P+5, -26, -15, z-9, z-1))    # thicker top: button, LEDs
    for y in (-16.6, 15): b = b.union(box(-HEAD_L-1, PITCH/2-POST_L-ARM_T+1, y, y+WALL*(1 if y > 0 else 2/3), 0, z-1).intersect(o))    # the push on the button goes down to the table
    b = b.union(funnel(1.6, z).union(duct(PITCH/2-POST_L-1, -1)).intersect(o))
    b = shafts(post(b, PITCH/2-POST_L, -1, o), HEAD_SCREWS, o)
    b = b.cut(funnel(0, z+1)).cut(slit(PITCH/2-POST_L-1, 1))
    b = b.cut(cyl(8.1, z-9, z+1, x)).cut(cyl(9.4, z-2, z+1, x))                 # button, its rim flush with the top
    b = b.cut(leds(2.6, z-10, z+1)).cut(leds(3.05, z-10, z-6.4))                # LEDs pushed in from below: their flange stops them
    for y in (-18, 14): b = b.cut(box(-HEAD_L+2, PITCH/2-POST_L-ARM_T-2, y, y+4, -1, 8))    # wires of the button and of the LEDs
    b = b.cut(box(-70, -50, Y_IN-CABLE, Y_IN, -1, 4))                           # cable of the emitter, behind the back screw
    b = b.cut(box(-HEAD_L-5, -HEAD_L+1, 34, Y_IN, -1, H+8))                     # way out of the cables (13.5 x 18 mm)
    return lead_in(b.union(head_tails()), 0, bottom=True)

def coupon():
    """two small blocks to check the fit before printing a base"""
    cut = cq.Workplane('XY').box(14, 20, H, centered=(False, True, False)).translate((0, TAIL_Y, 0))
    b = lead_in(cut.union(cut.mirror('XZ')).cut(tails(0, GAP)), 0).intersect(cut)
    m = cut.translate((-14, 0, 0))
    m = lead_in(m.union(m.mirror('XZ')).union(tails(0)), 0).intersect(box(-20, 20, 0, 50, 0, H))
    return m.translate((-6, -TAIL_Y, 0)).add(b.translate((6, -TAIL_Y, 0)).val()).combine()

def head_coupon():
    """slice of the head with one dovetail, printed upside down like it. It goes into the other half of the first coupon"""
    b = box(-12, -.2, -33, -13, H+.3, 40).cut(box(-13, -WALL, -34, -12, 0, 41)).union(box(-12, 0, -33, -13, 37, 40)).union(shelf(-1)).union(head_tails())
    return lead_in(b, 0, bottom=True).intersect(box(-20, 10, -33, -13, 0, 40))

# how each part goes on the bed: axis and angle to turn it from its place in the assembly. The others print as they stand
FLIP = ((1, 0, 0), 180)
TURN = {'OpenATC-Modular-Top-main-body': FLIP, 'OpenATC-Head-left': FLIP, 'OpenATC-End-cap-right': FLIP, 'OpenATC-Cover-pocket': FLIP,
        'OpenATC-Head-dovetail-test-coupon': FLIP, 'OpenATC-Button-wrench': FLIP, 'OpenATC-Body-top-cover': FLIP,
        'OpenATC-Sensor-prop': ((0, 1, 0), -90)}
ORIGINAL = ('OpenATC-Bottom-main-body', 'OpenATC-ER20-A-Nut-holder', 'OpenATC-Base-bottom-cover', 'OpenATC-Body-top-cover', 'OpenATC-Shock-absorber')

def export_stl(n, p):
    """turned the way it prints, centred, on z = 0"""
    if n in TURN:
        p = p.rotate((0, 0, 0), *TURN[n])
    b = cq.Compound.makeCompound(p.vals()).BoundingBox(1e-3)
    exporters.export(p.translate((-b.center.x, -b.center.y, -b.zmin)), f'{OUT}/{n}.stl', tolerance=.05, angularTolerance=.2)

if __name__ == '__main__':
    for n in ORIGINAL:
        export_stl(n, importers.importStep(f'{SRC}/{n}.step'))
    for n, p, k in (('OpenATC-Modular-Base-holder', base(), 1), ('OpenATC-Modular-Top-main-body', top_body(), 1), ('OpenATC-Head-left', head(), 1), ('OpenATC-End-cap-right', end_cap(), 1),
                    ('OpenATC-Cover-pocket', pocket_cover(), 1), ('OpenATC-Screw-plug', plug(), 1), ('OpenATC-Sensor-prop', prop(), 1), ('OpenATC-Button-wrench', wrench(), 1),
                    ('OpenATC-Dovetail-test-coupon', coupon(), 2), ('OpenATC-Head-dovetail-test-coupon', head_coupon(), 1)):
        assert p.solids().size() == k and all(v.isValid() for v in p.vals()), (n, p.solids().size())
        exporters.export(p, f'{OUT}/{n}.step'); export_stl(n, p)
        bb = p.combine().val().BoundingBox(1e-3)
        v = sum(s.Volume() for s in p.solids().vals())/1000
        print(f'{n}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, {v:.2f} cm3, {v*1.27:.0f} g solid PETG')
