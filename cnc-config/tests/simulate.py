"""Offline simulation of the OpenATC macros. It models the subset of G-code they use plus a simple
machine (spindle, nuts, beam). It is NOT the FluidNC or LinuxCNC firmware."""
import re, sys, math, itertools, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
class Stop(Exception): pass
class Bad(Exception): pass

RAMP = 24000/7.0    # rpm per second: 7 s from full speed to 0
NUT, NUT_R, NOSE_R = 12, 14.9, 12.5    # nut below the nose, smallest half width of the nut, radius of the bare nose
BEAM_Y, BEAM_H, POST_L, POST_R = 13.5, 2.5, 100, 58.5  # beam beside the row axis, its half height, pocket axis to posts
WELL = (-76.6, 24)                     # from pocket 1, along the row and beside it
TABLE, ROD = 106, 115                  # height of the beam and of the tool setter above the table
FLOOR = 10                             # bottom of the well
OFFSET = -30                           # length offset of a tool measured earlier
STICKOUT, PARKED = 30, 16   # shortest cutter below the nose, parked collet above the pocket top
class Sim:
    def __init__(s, path, sets, held=0, target=1, lnc=False, fault=None, start=(200,400), metric=1, absolute=1, g=None, actual=None, coast=0, careless=False,
                 tlo=None, wcs=7, g92=0):
        s.lnc, s.fault, s.careless = lnc, fault, careless
        txt = path.read_text()
        for k, v in sets.items():
            txt, n = re.subn(rf'(?m)^#<{k}> = [^ \n]+', f'#<{k}> = {v}', txt); assert n == 1, k
        s.lines = txt.split('\n'); s.L = {}; s.G = g if g is not None else {}
        s.c = dict(sets); s.pos = [*start, -5.0]; s.sp = (0, 0); s.metric, s.abs = metric, absolute
        s.speed = 18000; s.cur, s.sel, s.feed, s.n5399, s.n5063, s.n5070 = held, target, 500, 0, 0, 0
        s.nut = (held if actual is None else actual)      # tool really on the spindle, 0 = none
        s.beams = 0; s.log = []; s.wcs, s.g92 = wcs, g92; s.tlo = (OFFSET if held > 0 else 0) if tlo is None else tlo; s.moves = []; s.unl = 0; s.torque = 0; s.stopped = None; s.pauses = 0
        s.cfg = {}; s.rpm = coast      # rpm = real speed, it ramps at RAMP; moves are taken as instant
        for m in re.finditer(r'(?m)^#<(\w+)> = (-?[\d.]+)', txt): s.cfg.setdefault(m[1], float(m[2]))
        n = int(s.cfg['pockets']); s.park = {i: i != s.nut for i in range(1, n+1)}
        s.duty = {};
        s.tool_len = {i: 18+3*i for i in range(0, 99)}
    # ---- expressions
    def get(s, k):
        k = k.lower(); u = 1 if s.metric else 1/25.4
        sysv = dict(_selected_tool=s.sel, _current_tool=s.cur, _metric=s.metric, _absolute=s.abs, _metric_machine=1, _feed=s.feed*u, _rpm=s.speed,
                    _task=1, _abs_z=s.pos[2]*u, _z=(s.pos[2]-s.tlo-s.wcs-s.g92)*u)
        if k in sysv: return sysv[k]
        d = s.G if k[0] == '_' else s.L
        if k not in d: raise Bad('undefined '+k)
        return d[k]
    def num(s, t, i):
        """value at t[i:] -> (value, next)"""
        if t[i] == '#':
            if t[i+1] == '<':
                j = t.index('>', i); return s.get(t[i+2:j]), j+1
            if t[i+1] == '[': n, e = s.expr(t, i+1); n = int(n)
            else: m = re.match(r'\d+', t[i+1:]); n, e = int(m[0]), i+1+len(m[0])
            if n == 5210 and not s.lnc: raise Bad('no #5210 in FluidNC')
            u = 1 if s.metric else 1/25.4; v = 1 if s.lnc else u      # LinuxCNC keeps the zeros in machine units
            return {5399: s.n5399, 5063: s.n5063, 5070: s.n5070, 5220: 1, 5223: s.wcs*v, 5210: float(s.g92 != 0), 5213: s.g92*v}[n], e
        if t[i] == '[': return s.expr(t, i)
        if t.startswith('EXISTS[#<', i):
            j = t.index('>]', i); return float(t[i+9:j].lower() in s.G), j+2
        m = re.match(r'[-+]?(\d+\.?\d*|\.\d+)', t[i:])
        if not m: raise Bad('number: '+t[i:])
        return float(m[0]), i+len(m[0])
    def expr(s, t, i):
        i += 1; out = []
        while True:
            v, i = s.num(t, i); out.append(repr(float(v)))
            if t[i] == ']': i += 1; break
            m = re.match(r'(EQ|NE|GE|GT|LE|LT|AND|OR|\+|-|\*|/)', t[i:])
            if not m: raise Bad('operator: '+t[i:])
            out.append(m[0]); i += len(m[0])
        P = {'*':4,'/':4,'+':3,'-':3,'EQ':2,'NE':2,'GT':2,'GE':2,'LT':2,'LE':2,'AND':1,'OR':1}
        F = {'*':lambda a,b:a*b,'/':lambda a,b:a/b,'+':lambda a,b:a+b,'-':lambda a,b:a-b,'EQ':lambda a,b:float(abs(a-b)<1e-4),
             'NE':lambda a,b:float(abs(a-b)>=1e-4),'GT':lambda a,b:float(a>b),'GE':lambda a,b:float(a>=b),'LT':lambda a,b:float(a<b),
             'LE':lambda a,b:float(a<=b),'AND':lambda a,b:float(bool(a) and bool(b)),'OR':lambda a,b:float(bool(a) or bool(b))}
        for p in (4,3,2,1):
            k = 1
            while k < len(out):
                if P[out[k]] == p: out[k-1:k+2] = [repr(F[out[k]](float(out[k-1]), float(out[k+1])))]
                else: k += 2
        return float(out[0]), i
    # ---- machine
    def top(s): return s.cfg['z_touch']
    def centre(s, i):
        c = s.cfg; k = (i-1)/max(1, c['pockets']-1)
        return c['p1_x']+k*(c['pn_x']-c['p1_x']), c['p1_y']+k*(c['pn_y']-c['p1_y'])
    def row(s, x, y):
        """position in the frame of the printed block: along the row from pocket 1, beside the axis"""
        c = s.cfg; p = s.centre(1); q = s.centre(int(c['pockets']))
        if c['pockets'] > 1: L = math.dist(p, q); u = ((q[0]-p[0])/L, (q[1]-p[1])/L)
        else: L = 0; u = (-c['well_x']/76.6, 0) if abs(c['well_x']) == 76.6 else (0, -c['well_y']/76.6)
        v = (-u[1], u[0])
        if c['well_x']*v[0]+c['well_y']*v[1] < 0: v = (-v[0], -v[1])
        d = (x-p[0], y-p[1]); return d[0]*u[0]+d[1]*u[1], d[0]*v[0]+d[1]*v[1], L
    def at_well(s): t, r, L = s.row(*s.pos[:2]); return math.dist((t, r), WELL) < 5
    def at_setter(s): return math.dist(s.pos[:2], (s.cfg['setter_x'], s.cfg['setter_y'])) < .01
    def pocket(s):
        c = s.cfg
        for i in range(1, int(c['pockets'])+1):
            p = s.centre(i)
            if math.dist(p, s.pos[:2]) < .01: return i
        return 0
    def move(s, n):
        c, z = s.cfg, s.pos[2]
        if (abs(n[0]-s.pos[0])+abs(n[1]-s.pos[1])) > 1e-6:
            if z < c['z_safe']-1e-6 and any(e[0] != 'init' for e in s.log): raise Bad(f'XY move at Z{z}')
            if min(z, n[2]) < c['z_safe']-1e-6: raise Bad('XY move below z_safe')
            s.path_ok(s.pos, n)
        s.pos = list(n); s.log.append(('mv', *[round(v, 3) for v in n]))
        z, p = s.pos[2], s.pocket()
        if z < c['z_safe']-1e-6 and not p:
            tip = z - s.len_now() - c['z_beam'] + TABLE            # above the table
            if s.at_setter():
                if tip < ROD: raise Bad('cutter pushed into the tool setter')
            elif not s.at_well(): raise Bad('plunge outside a pocket')
            elif tip < FLOOR+2 or z < c['z_beam']: raise Bad('cutter or spindle hits the block')
        if not p: return
        depth = z - s.top()
        if depth < -18.5-1e-6: raise Bad('too deep')
        if abs(s.rpm) > 1000: raise Bad(f'over a pocket with the spindle at {s.rpm:.0f} rpm')
        if depth <= 5 and s.nut == 0 and not s.park[p]: raise Bad('plunge on an empty pocket')
        if depth <= STICKOUT+PARKED and s.nut and s.park[p]: raise Bad('CRASH: tool pushed into a full pocket')
        if depth <= -18.4 and s.sp[0] == -1 and s.sp[1] >= 700 and s.nut:
            s.unl += 1
            if s.fault != 'no_release' and not (s.fault == 'release_2nd' and s.unl < 2): s.park[p] = True; s.nut = 0
        if -17 < depth < -16 and s.sp[0] == 1 and s.sp[1] >= 600 and s.park[p]:
            s.torque += 1
            if s.torque == int(c['tighten_cycles']) and s.fault != 'no_pickup': s.pend = p
        if depth > 0 and getattr(s, 'pend', 0): s.nut = s.pend; s.park[s.pend] = False; s.pend = 0
    def len_now(s): return 0 if not s.nut else NUT if s.fault == 'no_cutter' else s.tool_len[s.nut]
    def wait(s, sec):
        aim = s.sp[0]*s.sp[1]; k = RAMP*sec
        s.rpm = aim if abs(aim-s.rpm) <= k else s.rpm + math.copysign(k, aim-s.rpm)
    def path_ok(s, a, b):
        """with a tool on, never travel along the row over the pockets / brackets"""
        c = s.cfg; p, q = s.centre(1), s.centre(int(c['pockets'])); ax = 0 if abs(q[0]-p[0]) >= abs(q[1]-p[1]) else 1
        al, ac = (0, 1) if ax == 0 else (1, 0)
        if s.nut and abs(a[al]-b[al]) > .01 and min(abs(a[ac]-p[ac]), abs(b[ac]-p[ac]), abs(b[ac]-q[ac])) < 60:
            lo, hi = sorted((a[al], b[al])); r0, r1 = min(p[al], q[al])-50, max(p[al], q[al])+50
            if hi > r0 and lo < r1: raise Bad(f'tool travels along the row {a}->{b}')
    def output(s, e, q):
        c = s.cfg; s.duty[e] = q
    def beam(s):
        c = s.cfg; s.beams += 1
        t, r, L = s.row(*s.pos[:2])
        t, r, L = s.row(*s.pos[:2]); off = abs(r-BEAM_Y)
        if not -POST_L < t < L+POST_R or s.sp[0] or abs(s.rpm) > 100: raise Bad('sensor read in a wrong place or spindle on')
        d = s.pos[2]-c['z_beam']; low = NUT + 3*(s.fault == 'cross_thread')
        cut = (d < BEAM_H and off < NOSE_R) or bool(s.nut and d-low < BEAM_H and off < NUT_R-1)
        if s.nut and off < 7 and d-s.len_now() < BEAM_H: raise Bad('the cutter is in the beam')
        if s.fault == 'always_cut': cut = True
        if s.fault == 'never_cut': cut = False
        return c['beam_cut'] if cut else 1-c['beam_cut']
    # ---- interpreter
    def run(s):
        s.log.append(('init',)); s.log.clear()
        pc, st, steps = 0, [], 0
        while pc < len(s.lines):
            steps += 1
            if steps > 5000: raise Bad('endless loop')
            raw = s.lines[pc].split(';')[0]; pc += 1
            skip = bool(st) and st[-1]['skip']
            for c in re.findall(r'\(([^)]*)\)', raw):
                if not skip:
                    msg = re.sub(r'#<(\w+)>', lambda m: f"{s.get(m[1]):g}", c.split(',', 1)[1].replace('%d', '')); s.log.append(('msg', msg))
                    if c.upper().startswith('ABORT'): s.stopped = msg; return s
            t = re.sub(r'\s', '', re.sub(r'\([^)]*\)', '', raw).split(';')[0]).upper()
            if not t: continue
            m = re.match(r'O(\d+)([A-Z]+?)(?=\[|$)', t)
            if m:
                lab, op, rest = m[1], m[2], t[m.end():]
                topm = st[-1] if st else None
                if op == 'IF':
                    if not skip: v = s.expr(rest, 0)[0]; st.append(dict(l=lab, op=op, skip=not v, done=bool(v)))
                elif op in ('ELSEIF', 'ELSE'):
                    if topm and topm['l'] == lab:
                        if topm['done']: topm['skip'] = True
                        else: v = 1 if op == 'ELSE' else s.expr(rest, 0)[0]; topm['skip'] = not v; topm['done'] = bool(v)
                    elif not skip: raise Bad('else without if '+lab)
                elif op in ('ENDIF',):
                    if topm and topm['l'] == lab: st.pop()
                    elif not skip: raise Bad('endif '+lab)
                elif op == 'WHILE':
                    if not skip: v = s.expr(rest, 0)[0]; st.append(dict(l=lab, op=op, skip=not v, pc=pc, e=rest))
                elif op == 'ENDWHILE':
                    if topm and topm['l'] == lab:
                        if not topm['skip'] and s.expr(topm['e'], 0)[0]: pc = topm['pc']
                        else: st.pop()
                    elif not skip: raise Bad('endwhile')
                elif op == 'REPEAT':
                    if not skip: v = s.expr(rest, 0)[0]; st.append(dict(l=lab, op=op, skip=not v, pc=pc, n=int(v)))
                elif op == 'ENDREPEAT':
                    if topm and topm['l'] == lab:
                        topm['n'] -= 1
                        if topm['n'] > 0: pc = topm['pc']
                        else: st.pop()
                    elif not skip: raise Bad('endrepeat')
                elif op == 'ALARM':
                    if s.lnc: raise Bad('alarm in LinuxCNC')
                    if not skip: s.stopped = s.log[-1][1]; return s
                else: raise Bad('o-word '+op)
                continue
            if t.startswith('O<'):
                if not s.lnc: raise Bad('named sub in FluidNC')
                continue
            if t.startswith('#'):
                if skip: continue
                j = t.index('>'); name = t[2:j].lower(); v, e = s.num(t, j+2)
                if e != len(t): raise Bad('trailing '+t)
                (s.G if name[0] == '_' else s.L)[name] = v; continue
            w, i = [], 0
            while i < len(t):                     # FluidNC evaluates numbers even in skipped lines
                if not t[i].isalpha(): raise Bad('syntax '+t)
                v, e = s.num(t, i+1); w.append((t[i], v)); i = e
            if not skip: s.block(w)
            if s.stopped: return s
        if st: raise Bad('unclosed '+str(st))
        return s
    def block(s, w):
        g = [v for a, v in w if a == 'G']; m = [v for a, v in w if a == 'M']; d = {a: v for a, v in w if a not in 'GM'}
        if 21 in g: s.metric = 1
        if 20 in g: s.metric = 0
        if 90 in g: s.abs = 1
        if 91 in g: s.abs = 0
        if 'F' in d: s.feed = d['F']*(1 if s.metric else 25.4)
        if 'S' in d: s.speed = d['S']
        if 49 in g: s.tlo = 0
        if 43.1 in g: s.tlo = d['Z']*(1 if s.metric else 25.4); return
        if 4 in g: s.wait(d['P']); return
        for c in m:
            if c == 3: s.sp = (1, d['S'])
            elif c == 4: s.sp = (-1, d['S'])
            elif c == 5: s.sp = (0, 0)
            elif c == 61:
                s.cur = int(d['Q'])
                if not s.lnc: s.sel = s.cur
            elif c == 66: s.n5399 = 0 if 'E' in d else s.beam()       # M66 E only waits for the end of the moves
            elif c == 68: s.output(int(d['E']), d['Q'])
            elif c == 0:
                s.pauses += 1; cc = s.cfg
                if 'check that the spindle holds' in s.log[-1][1]:   # the operator looks at the spindle
                    if s.nut != s.cur and not s.careless: s.stopped = 'operator: wrong tool number'
                elif math.dist(s.pos[:2], (cc['manual_x'], cc['manual_y'])) < .01:
                    if 'remove' in s.log[-1][1]: s.nut = s.nut if s.fault == 'forgot_manual' else 0
                    else:
                        if s.nut: raise Bad('mount on a busy spindle')
                        s.nut = s.L['target']
                        s.nut = int(s.nut)
            elif c in (9, 70, 72): pass
            elif c == 2: pass
            else: raise Bad(f'M{c}')
        if any(k in d for k in 'XYZ'):
            if not s.metric: raise Bad('move in inches')
            if 38.3 in g and d['Z'] == -0.5:
                s.n5070 = float(s.fault == 'setter_open'); s.pos[2] += 0 if s.n5070 else d['Z']
                if s.n5070 and not s.lnc: s.stopped = 'alarm: tool setter open'     # FluidNC refuses to start
                return
            if 38.2 in g or 38.3 in g:
                if not s.nut: raise Bad('probe without tool')
                z = s.cfg['z_beam'] - TABLE + ROD + s.len_now()
                if s.pos[2]+d['Z'] > z:
                    if 38.2 in g: s.stopped = 'alarm: no contact'
                    s.pos[2] += d['Z']; s.n5070 = 0; return
                s.n5070 = 1
                s.probes = getattr(s, 'probes', 0)+1
                z += .2*(s.fault == 'bad_button' and s.probes == 3)
                s.pos[2] = z; s.n5063 = z if not s.lnc else z-s.tlo-s.wcs-s.g92; return
            if 53 in g:
                if not s.abs: raise Bad('G53 in G91')
                s.move([d.get(a, s.pos[k]) for k, a in enumerate('XYZ')])
            else:
                if s.abs: raise Bad('work coordinate move')
                s.move([s.pos[k]+d.get(a, 0) for k, a in enumerate('XYZ')])

FILES = [(R/'fluidnc/openatc_change.nc', False), (R/'linuxcnc/openatc_change.ngc', True)]
n = 0; errors = []
def case(name, expect, **k):
    """expect: ('ok', tool) or ('stop', words)"""
    global n
    sets = dict(configured=1); sets.update(k.pop('sets', {}))
    for f, l in FILES:
        n += 1
        try:
            s = Sim(f, sets, lnc=l, **k).run()
            if expect[0] == 'ok':
                assert s.stopped is None, s.stopped
                assert s.nut == expect[1] == s.cur, (s.nut, s.cur)
                assert s.sp == (0, 0) and abs(s.feed-500) < 1e-6 and s.speed == 18000, 'state'
                assert (s.metric, s.abs) == (k.get('metric', 1), k.get('absolute', 1)), 'modes'
                assert s.pos[2] == s.cfg['z_safe'] or k.get('held') == expect[1]
                assert s.duty.get(int(s.cfg['lamp']), 0) == 0, 'lamp left on'
                assert s.beams or not s.cfg['sensor'] or k.get('held') == expect[1], 'no check at the beam'
            else:
                assert s.stopped and expect[1] in s.stopped, s.stopped
                if s.cfg['lamp'] >= 0 and s.stopped.startswith('OpenATC STOP'): assert s.duty.get(int(s.cfg['lamp'])) == 50, 'no blinking'
                if len(expect) > 2: assert s.cur == expect[2], f'tool number {s.cur}'
        except (Bad, AssertionError, KeyError) as e: errors.append((name, f.name, repr(e)))
PLANK = -80     # machine Z at which a tool of length 0 would touch the work
class Session:
    """One machine over several changes: what the controller keeps, the tool in the spindle and the Z zero"""
    def __init__(s, f, lnc, sets): s.f, s.lnc, s.sets = f, lnc, dict(sets, configured=1, measure=1); s.g = {}; s.wcs = 7; s.power_up()
    def power_up(s): s.g.clear(); s.reset(); s.cur = 0 if s.lnc else -1; return s
    def reset(s):                       # stop button: FluidNC forgets the tool and the offset, not the _named values
        s.tlo = 0; s.cur = -1; s.nut = getattr(s, 'nut', 0); return s
    def m61(s, q): s.cur = q; return s
    def by_hand(s, q): s.nut = q; return s
    def change(s, tool, **k):
        try: r = Sim(s.f, s.sets, lnc=s.lnc, held=s.cur, target=tool, g=s.g, actual=s.nut, tlo=s.tlo, wcs=s.wcs, **k).run()
        except Bad as e: s.stop, s.asked = f'crash: {e}', False; return s
        s.nut, s.cur, s.tlo, s.last = r.nut, r.cur, r.tlo, r
        s.stop = r.stopped or ''; s.asked = any(e[0] == 'msg' and 'Was the Z zero' in e[1] for e in r.log); return s
    def zero(s): s.wcs = PLANK + s.length() - s.tlo; return s       # G10 L20 Z0 with the tool on the work
    def length(s): return 18+3*s.nut
    def error(s): return round(s.wcs + s.tlo - s.length() - PLANK, 3)    # tip at Z0: above the work if > 0, too deep if < 0
def z_cases():
    global n
    for f, l in FILES:
        for sets in (dict(pockets=2), dict(pockets=2, sensor=0)):
            S = lambda: Session(f, l, sets)
            def check(name, ok, s):
                global n
                n += 1
                if not ok: errors.append(('Z: '+name, f.name, s.stop, s.asked, s.error()))
            first = lambda: S().m61(0).change(1).zero()
            s = first(); check('first tool', s.error() == 0 and s.asked, s)
            for t in (2, 1, 3, 2): s.change(t); check(f'then T{t}', s.error() == 0 and not s.asked and not s.stop, s)
            s = first().change(0).change(2); check('T0 then T2', s.error() == 0 and not s.asked, s)
            s = first().power_up().m61(1); check('power-up, tool left in: offset lost, stays high', s.error() > 15, s)
            s.change(1); check('measured again, zero kept', s.error() == 0 and s.asked and s.nut == 1, s)
            s = first().change(0).power_up().m61(0).change(2); check('power-up, zero kept, other tool first', s.error() == 0 and s.asked, s)
            for h in (1, 2):
                s = first().change(2).change(h).reset().m61(h); check(f'reset with T{h}: stays high', s.error() > 15, s)
                k = s.cur; s.change(3-h); check(f'reset with T{h}, zero not touched since the last change, other tool', s.error() == 0 and not s.stop, s)
            s = first().reset().m61(1).change(1); check('reset, measure', s.error() == 0 and not s.stop, s)
            check('nothing taken or put away', not any(e[0] == 'mv' and e[3] < -50 for e in s.last.log) and s.nut == 1, s)
            s = first().reset().m61(1).zero().change(2); check('zero set without offset, then another tool', 'not measured' in s.stop and s.nut == 1, s)
            s.m61(1).change(1); check('... then measured: asks', s.asked and s.error() < 0, s)
            s.zero().change(2); check('... zero set again', s.error() == 0 and not s.stop and not s.asked, s)
            s = S().by_hand(1).m61(1).zero().change(2); check('tool mounted by hand at power-up', 'not measured' in s.stop, s)
            s = S().by_hand(1).m61(1).zero().change(0).change(2); check('... put away first: asks before cutting', s.asked and s.error() < 0, s)
            s = S().by_hand(1).m61(1).zero().by_hand(0).m61(0).change(1); check('... taken off by hand: asks before cutting', s.asked and s.error() < 0, s)
            s = first().change(0); s.by_hand(2).m61(2).zero().by_hand(0).m61(0).change(1); check('zero set later without offset', s.asked, s)
            s = first(); s.sets['measure'] = 0; s.tlo = 0; s.change(2); check('no tool setter: never asks', not s.stop and not s.asked, s)
            s = first(); s.change(2, metric=0); check('inches', s.error() == 0 and not s.asked and not s.stop, s)
            s = first().change(0).change(2, metric=0); check('inches, after T0', s.error() == 0 and not s.asked and not s.stop, s)
            s = first().change(0); s.wcs -= 3; s.change(2, g92=3); check('G92', not s.stop and not s.asked, s)
if __name__ == '__main__':
    for i, l in enumerate(FILES[0][0].read_text().split('\n'), 1):      # char line[128] in GCode.cpp
        if len(l.encode()) > 127: errors.append((f'line {i} too long for FluidNC', len(l)))
    def row(N, ax, d, skew=0, step=100):
        dx, dy = (d*step*(N-1), skew) if ax == 0 else (skew, d*step*(N-1))
        a, b = -76.6*d, 24; g = 600-133*d           # head at the start of the row, beam on the + side
        return dict(pockets=N, p1_x=600, p1_y=600, pn_x=600+dx, pn_y=600+dy, setter_x=g if ax == 0 else 600, setter_y=600 if ax == 0 else g,
                    well_x=a if ax == 0 else b, well_y=b if ax == 0 else a)
    for N, ax, d, meas, skew in itertools.product((1, 2, 3, 5), (0, 1), (1, -1), (0, 1), (0, 2.5)):
        base = dict(row(N, ax, d, skew, 100.6), measure=meas, manual_x=50, manual_y=300)
        for h, t in itertools.product(range(0, N+2), repeat=2):
            for sens in (0, 1):
                case(f'N{N} ax{ax} d{d} skew{skew} T{h}->T{t} sensor{sens}', ('ok', t), sets=dict(base, sensor=sens), held=h, target=t)
    # amber lamp on an output
    for N, ax, d, meas in itertools.product((2, 3), (0, 1), (1, -1), (0, 1)):
        b = dict(row(N, ax, d), measure=meas, manual_x=50, manual_y=300, lamp=1)
        for h, t in itertools.product(range(0, N+2), repeat=2): case(f'lamp N{N} ax{ax} d{d} T{h}->T{t}', ('ok', t), sets=b, held=h, target=t)
    B = dict(row(2, 0, 1), measure=0)
    case('lamp, tool not picked up', ('stop', 'not picked up'), sets=dict(B, lamp=1), held=1, target=2, fault='no_pickup')
    case('not configured', ('stop', 'settings'), sets=dict(B, configured=0))
    case('beam above safe', ('stop', 'too high'), sets=dict(B, z_beam=-16))
    case('pocket added, last one not measured', ('stop', 'do not fit'), sets=dict(B, pockets=3))
    case('pocket removed, last one not measured', ('stop', 'do not fit'), sets=dict(row(3, 1, -1), pockets=2))
    case('nut without cutter', ('stop', 'no contact'), sets=dict(B, measure=1), held=1, target=2, fault='no_cutter')
    for h in (0, 1): case('tool setter unplugged', ('stop', 'setter open'), sets=dict(B, measure=1), held=h, target=2, fault='setter_open')
    case('unreliable button', ('stop', 'readings differ'), sets=dict(B, measure=1), held=1, target=2, fault='bad_button')
    case('nut badly screwed on', ('stop', 'not fully'), sets=B, held=0, target=2, fault='cross_thread')
    case('manual tool not removed', ('stop', 'still a tool'), sets=B, held=3, target=2, fault='forgot_manual')
    case('inches G91', ('ok', 2), sets=B, held=1, target=2, metric=0, absolute=0)
    case('sensor polarity', ('ok', 2), sets=dict(B, beam_cut=1), held=1, target=2)
    case('release at 2nd try', ('ok', 2), sets=B, held=1, target=2, fault='release_2nd')
    case('never released', ('stop', 'not released'), sets=B, held=1, target=2, fault='no_release')
    case('not picked up', ('stop', 'not picked up'), sets=B, held=0, target=2, fault='no_pickup')
    case('released, then not picked up', ('stop', 'not picked up', 0), sets=B, held=1, target=2, fault='no_pickup')
    case('beam always cut, load', ('stop', 'beam blocked'), sets=B, held=0, target=1, fault='always_cut')
    case('beam always cut, change', ('stop', 'beam blocked'), sets=B, held=1, target=2, fault='always_cut')
    case('beam never cut, change', ('stop', 'do not match'), sets=B, held=1, target=2, fault='never_cut')
    case('beam never cut, load', ('stop', 'not picked up'), sets=B, held=0, target=2, fault='never_cut')
    for tgt in (0, 1, 2, 3):
        case(f'unknown tool after reset T{tgt}', ('stop', 'unknown tool'), sets=B, held=-1, target=tgt, actual=2)
    case('wrong tool number after power-up', ('stop', 'operator'), sets=B, held=0, target=1, actual=2)
    case('wrong tool number after power-up, no sensor', ('stop', 'operator'), sets=dict(B, sensor=0), held=0, target=1, actual=2)
    for h, tgt, sens in itertools.product((0, 1, 3), (0, 1, 2, 3), (0, 1)):
        for rpm in (24000, -24000):
            case(f'spindle still turning T{h}->T{tgt}', ('ok', tgt), sets=dict(B, sensor=sens), held=h, target=tgt, coast=0 if h == tgt else rpm)
    for tgt in (0, 1, 2, 3):          # the operator confirms without looking: the beam sees it before any pocket
        if tgt: case(f'careless, tool left in the spindle T{tgt}', ('stop', 'do not match'), sets=B, held=0, target=tgt, actual=2, careless=True)
        if tgt != 1: case(f'careless, empty spindle T{tgt}', ('stop', 'do not match'), sets=B, held=1, target=tgt, actual=0, careless=True)
    # confirmation: asked on the first change, not on the next one, asked again after an interrupted change
    for f, l in FILES:
        g = {}; c = dict(B, configured=1); ask = lambda s: any('spindle holds' in str(e) for e in s.log); r = []
        r.append(ask(Sim(f, c, lnc=l, target=1, g=g).run())); r.append(ask(Sim(f, c, lnc=l, held=1, target=2, g=g).run()))
        Sim(f, c, lnc=l, held=2, target=1, g=g, fault='no_pickup').run(); r.append(ask(Sim(f, c, lnc=l, held=0, target=1, g=g).run())); n += 4
        if r != [True, False, True]: errors.append(('confirmation', f.name, r))
    z_cases()
    print(f'{n} simulated changes, {len(errors)} failures')
    for e in errors[:25]: print(e)
    sys.exit(bool(errors))
