"""OpenATC modular - printed parts added to OpenATC (https://github.com/sn3ro/OpenATC), MIT License.
Usage: python openatc_modular.py <folder of the original STEP files> <output folder>    (needs cadquery)
Feet print as drawn, covers upside down, all without supports."""
import sys
from math import cos, pi, sin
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
ARM_T, ARM_W = 14, 20                  # section of a post, hollow: the sensor drops in from the top
CAP_L, HEAD_L = 36, 110                # length of the end cap and of the head, beyond the last joint
CABLE = 3.3                            # cable step under the back edge, from the end cap to the head
WELL = (-26.6, 24)                     # funnel of the head where a tool goes down to be checked, from the joint
# covers: thin boxes printed upside down, they clip on the feet (bead in a groove) and hide the cables
C_WALL, C_SIDE, C_GAP = 1.6, 1.2, .8
C_EDGE, C_IN = 4, 2.5                   # 45 degree chamfer of the top edges, outside and inside: prints upside down without supports
C_END, C_POCKET = 114, 90              # top of the covers: head and cap at one height, pockets lower (their nose sticks out 3 mm)
# tool setter: one 16 mm stainless push button (M16 x 1, momentary, NO + NC snap contacts), the cutter presses its flat head
S_X = 83                               # button axis, from the joint with the first base
S_TOP, S_WALL = 112, 5                 # top of the turret, thickness held by the nut of the button

# three 5 mm status LEDs in front of the button, their domes stick out of the cover
LED_Y, LED_P = -20.5, 10               # distance to the row axis, spacing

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

def lead_in(part, x):
    """chamfers the dovetail edges, top and bottom, found just after the plane x"""
    def pick(e):
        c = e.Center()
        return x+.05 < c.x < x+TAIL_L+GAP+.05 and abs(abs(c.y)-TAIL_Y) < 8 and min(abs(c.z), abs(c.z-H)) < 1e-6
    edges = [e for e in part.edges().vals() if pick(e)]
    assert len(edges) == 12, len(edges)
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

def screws(b, pts):
    for x, y in pts:
        b = b.cut(cq.Workplane('XY').center(x, y).circle(3.3).extrude(H))
        b = b.cut(cq.Workplane('XY', origin=(0, 0, 4)).center(x, y).circle(5.5).extrude(H))
    return b

def post(b, x, s):
    """hollow sensor post. x = its inner face, s = direction of its outer face (-1 left, 1 right)"""
    f = lambda a, c, *r: box(*sorted((x+s*a, x+s*c)), *r)
    y = BEAM_Y
    b = b.union(f(0, ARM_T, y-ARM_W/2, y+ARM_W/2, 0, BEAM_Z+6))
    b = b.cut(f(3, 11.6, y-5.3, y+5.3, BEAM_Z-15, BEAM_Z+7))                   # sensor housing, in from the top, closed by the cover
    b = b.cut(f(-1, 4, y-SLIT/2, y+SLIT/2, BEAM_Z-10, BEAM_Z+4))               # window
    return b.cut(f(7.6, 11.6, y-2.5, y+2.5, -1, BEAM_Z-14)).cut(f(7.6, 11.6, y-2.5, 48, -1, 4))   # cable: down the post, then under the foot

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

def head_cover():
    c = cover(-HEAD_L-C_GAP-C_SIDE, -.2, C_END, (.5, 10.3)).cut(cyl(9.4, C_END-5, C_END+1, -S_X))    # flush with the rim of the button
    # funnel: room for a nut down to the beam, then for a cutter. It keeps the chips away from the rest
    c = c.union(duct(PITCH/2-POST_L+.5, -.2)).union(funnel(1.2, C_END)).intersect(outer(-HEAD_L-C_GAP-C_SIDE, -.2, C_END)).cut(funnel(0, C_END+1))
    c = c.cut(slit(PITCH/2-POST_L, 0)).cut(leds(2.9, C_END-5, C_END+1))
    # way out of the cables, open at the bottom: sensor wires under the foot, button and LED wires over it (14 x 8 mm)
    return c.cut(box(-HEAD_L-5, -HEAD_L+1, 34, 47.5+C_GAP, 0, H+8))

def funnel(t, top):
    p = [(0, 10.5 if t else 0), (11.5+t, 10.5 if t else 0), (11.5+t, 88.5), (21+t, 98), (21+t, top), (0, top)]
    return cq.Workplane('XZ').polyline(p).close().revolve(360, (0, 0), (0, 1)).translate((*WELL, 0))

def cap_cover():
    x = POST_R-PITCH/2
    return cover(.2, CAP_L+C_GAP+C_SIDE, C_END, (10.3, .5)).union(duct(.2, x-.5).intersect(outer(.2, CAP_L+C_GAP+C_SIDE, C_END))).cut(slit(0, x))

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
    b = screws(box(0, CAP_L, -47.5, 47.5, 0, H), ((28, -37.5), (28, 37.5)))
    b = post(grooves(cable_step(b, 0, CAP_L), (CAP_L+2)/2, 18), POST_R-PITCH/2, 1)
    return lead_in(b.cut(tails(0, GAP)), 0)

def head():
    """left end, x = 0 on the joint: sensor post and tool setter"""
    b = screws(box(-HEAD_L, 0, -47.5, 47.5, 0, H), [(x, y) for x in (-HEAD_L+10, -10) for y in (-37.5, 37.5)])
    b = post(grooves(cable_step(b, -HEAD_L, 0), -(HEAD_L+2)/2, 42), PITCH/2-POST_L, -1)
    b = setter(b, -S_X)
    return lead_in(b.union(tails(0)), 0)

def setter(b, x):
    """turret of the push button, open on the left to reach its nut and its terminals (closed by the cover)"""
    f = lambda x0, x1, *r: box(x+x0, x+x1, *r)
    b = b.union(f(-15, 15, -15, 15, 0, S_TOP)).cut(f(-16, 11.5, -11.5, 11.5, H, S_TOP-S_WALL))
    b = b.cut(cq.Workplane('XY', origin=(x, 0, S_TOP-S_WALL+.3)).circle(8.1).extrude(S_WALL))   # 0.3 mm skin left for printing: cut it out
    # holder of the LEDs, grown out of the turret at 45 degrees: 6 mm holes for the bodies, 4 mm for the legs: each LED closes its own hole
    k = cq.Workplane('YZ', origin=(x-15, 0, 0)).polyline([(-15, S_TOP-24.5), (-15.5, S_TOP-24.5), (-25.5, S_TOP-14.5), (-25.5, S_TOP), (-15, S_TOP)]).close().extrude(30)
    b = b.union(k).cut(leds(3.05, S_TOP-5.4, S_TOP+1)).cut(leds(2, S_TOP-30, S_TOP))
    b = b.cut(cq.Workplane('XY', origin=(x, 0, -1)).circle(3).extrude(H+2))
    return b.cut(f(-2, 2, -3, 48, -1, 4))

def coupon():
    """two small blocks to check the fit before printing a base"""
    cut = cq.Workplane('XY').box(14, 20, H, centered=(False, True, False)).translate((0, TAIL_Y, 0))
    b = lead_in(cut.union(cut.mirror('XZ')).cut(tails(0, GAP)), 0).intersect(cut)
    m = cut.translate((-14, 0, 0))
    m = lead_in(m.union(m.mirror('XZ')).union(tails(0)), 0).intersect(box(-20, 20, 0, 50, 0, H))
    return m.translate((-6, -TAIL_Y, 0)).add(b.translate((6, -TAIL_Y, 0)).val()).combine()

if __name__ == '__main__':
    for n, p, k in (('OpenATC-Modular-Base-holder', base(), 1), ('OpenATC-Modular-Top-main-body', top_body(), 1), ('OpenATC-Head-left', head(), 1), ('OpenATC-End-cap-right', end_cap(), 1),
                    ('OpenATC-Cover-pocket', pocket_cover(), 1), ('OpenATC-Cover-head', head_cover(), 1), ('OpenATC-Cover-end-cap', cap_cover(), 1),
                    ('OpenATC-Dovetail-test-coupon', coupon(), 2)):
        assert p.solids().size() == k and all(v.isValid() for v in p.vals()), (n, p.solids().size())
        exporters.export(p, f'{OUT}/{n}.step'); exporters.export(p, f'{OUT}/{n}.stl', tolerance=.05, angularTolerance=.2)
        bb = p.combine().val().BoundingBox(1e-3)
        v = sum(s.Volume() for s in p.solids().vals())/1000
        print(f'{n}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, {v:.2f} cm3, {v*1.27:.0f} g solid PETG')
