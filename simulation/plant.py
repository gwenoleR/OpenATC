# SPDX-License-Identifier: MIT
"""Physical model of the changer: nuts, a beam, a button.
It only sees what a real block would see: nose position (machine mm) and commanded spindle speed. It never reads the macro.
BAD events are movements that would break something: they must never happen, whatever the fault."""
import math, time
RAMP = 24000/7
NUT, NUT_R, NOSE_R, BEAM_Y, BEAM_H = 12, 14.9, 12.5, 13.5, 2.5
WELL, TABLE, ROD, FLOOR, PLANK = (-76.6, 24), 106, 115, 10, -150
P1, PITCH, Z_TOUCH, Z_BEAM, SETTER, Z_SAFE = (200, 50), 100, -100, -87, (67, 50), -1
LEN = lambda i: 31+6*i          # cutter tip below the spindle nose
class Plant:
    def __init__(s, pockets=2, nut=0, fault='', cycles=2):
        s.n, s.nut, s.fault, s.cycles = pockets, nut, fault, cycles
        s.park = {i: i != nut for i in range(1, pockets+1)}
        s.rpm = 0; s.t = None; s.last = None; s.seats = 0; s.seated = False; s.engaged = 0; s.unl = 0; s.below = False
        s.contacts = 0; s.contact = False; s.bad = {}; s.events = []; s.worst = 0; s.pos = (0, 0, 0); s.started = False
    def ev(s, m): s.events.append((round(time.time(), 2), m, tuple(round(v, 2) for v in s.pos)))
    def err(s, k, amount=0):
        if k not in s.bad: s.ev('BAD '+k)
        s.bad[k] = max(s.bad.get(k, 0), round(amount, 3))
    def tip(s): return s.pos[2]-(0 if not s.nut else NUT if s.fault == 'no_cutter' else LEN(s.nut))
    def step(s, x, y, z, cmd):
        """-> (beam cut, setter contact open)"""
        now = time.time(); dt = 0 if s.t is None else now-s.t; s.t = now
        s.rpm += max(-RAMP*dt, min(RAMP*dt, cmd-s.rpm))
        lp = s.last or (x, y, z); s.last = s.pos = (x, y, z)
        moved = math.dist((x, y), lp[:2])
        p = next((i for i in range(1, s.n+1) if math.dist((P1[0]+PITCH*(i-1), P1[1]), (x, y)) < 3), 0)
        inblock = -110 < x-P1[0] < PITCH*(s.n-1)+75 and abs(y-P1[1]) < 60 or math.dist((x, y), SETTER) < 40
        if inblock and z < Z_SAFE-.05 and moved > 1e-4: s.err('XY move below the safe height, mm below', Z_SAFE-z)
        depth = z-Z_TOUCH; well = math.dist((x-P1[0], y-P1[1]), WELL) < 5; setter = math.dist((x, y), SETTER) < 1
        if p and depth < 20:
            off = math.dist((P1[0]+PITCH*(p-1), P1[1]), (x, y))
            if off > .05: s.err('off the pocket axis near the nut, mm', off)
            if abs(s.rpm) > 1000: s.err('fast spindle over a pocket', abs(s.rpm))
        if inblock and z < Z_SAFE-.6 and not (p or well or setter): s.err('plunge outside a pocket', Z_SAFE-z)
        if p:
            if depth < -18.6: s.err('too deep', -depth)
            if depth <= 5 and not s.nut and not s.park[p] and not s.unl: s.err('plunge on an empty pocket')
            if depth <= 46 and s.nut and s.park[p] : s.err('CRASH tool pushed into a full pocket')
            if depth <= -18.4 and cmd <= -700 and s.nut and not s.below:
                s.below = True; s.unl += 1
                if s.fault != 'no_release' and not (s.fault == 'release_2nd' and s.unl < 2): s.park[p] = True; s.ev(f'released {s.nut}'); s.nut = 0
            if depth > -10: s.below = False
            seat = -17 < depth < -16 and cmd >= 600
            if seat and not s.seated and s.park[p] and not s.nut: s.seats += 1
            s.seated = seat
            if depth > 0:
                if s.seats >= s.cycles and s.fault != 'no_pickup': s.nut = p; s.park[p] = False; s.ev(f'took {p}')
                s.seats = 0
                if not s.nut and s.park[p]: s.unl = 0
        t, r = x-P1[0], y-P1[1]; off = abs(r-BEAM_Y); d = z-Z_BEAM; low = NUT+3*(s.fault == 'cross_thread')
        cut = -100 < t < PITCH*(s.n-1)+58.5 and ((d < BEAM_H and off < NOSE_R) or bool(s.nut and d-low < BEAM_H and off < NUT_R-1))
        if s.fault == 'always_cut': cut = True
        if s.fault == 'never_cut': cut = False
        h = s.tip()-Z_BEAM+TABLE; c = setter and h <= ROD+.2*(s.fault == 'bad_button' and s.contacts >= 2)
        if c and not s.contact: s.contacts += 1; s.ev(f'button pressed ({s.contacts})')
        s.contact = c
        if setter and h < ROD-1.5: s.err('cutter pushed into the setter, mm', ROD-h)
        if well and h < FLOOR+2: s.err('cutter hits the bottom of the well')
        if math.dist((x, y), (195, 250)) < 150 and s.tip() < PLANK-6: s.err('cutter too deep in the work, mm', PLANK-s.tip())
        return cut, c or s.fault == 'setter_open'
