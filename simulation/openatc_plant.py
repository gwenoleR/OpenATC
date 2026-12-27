#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later (it uses the Python modules of LinuxCNC, which are under the GPL)
"""HAL component "plant": the simulated spindle, nuts, beam and button. It sees positions and spindle speed, never the macro."""
import os, sys, time, threading
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import hal, linuxcnc
from plant import *
FAULTS = ['', 'no_release', 'no_pickup', 'no_cutter', 'cross_thread', 'never_cut', 'setter_open']
h = hal.component('plant')
F, B, S, I, O = hal.HAL_FLOAT, hal.HAL_BIT, hal.HAL_S32, hal.HAL_IN, hal.HAL_OUT
for n, t, d in [('x', F, I), ('y', F, I), ('z', F, I), ('rpm', F, I), ('fault', S, I), ('reset', B, I),
                ('beam', B, O), ('open', B, O), ('nut', S, O), ('threaded', S, O), ('rpm-now', F, O), ('tip', F, O), ('violations', S, O)]: h.newpin(n, t, d)
h['beam'] = 1; h.ready()

def start():
    """Power on and home, as F1, F2 and Home All would do"""
    while True:                                            # the task starts after this file
        time.sleep(2)
        try: s, c = linuxcnc.stat(), linuxcnc.command(); s.poll(); break
        except (linuxcnc.error, SystemError): pass
    time.sleep(3)
    c.state(linuxcnc.STATE_ESTOP_RESET); c.wait_complete(); c.state(linuxcnc.STATE_ON); c.wait_complete()
    c.mode(linuxcnc.MODE_MANUAL); c.wait_complete(); c.teleop_enable(0); c.wait_complete(); c.home(-1)
if '--auto' in sys.argv: threading.Thread(target=start, daemon=True).start()

p = Plant(); bad = 0
try:
    while True:
        if h['reset']: p = Plant()
        p.fault = FAULTS[h['fault']] if 0 <= h['fault'] < len(FAULTS) else ''
        cut, opened = p.step(h['x'], h['y'], h['z'], h['rpm'])
        h['beam'] = not cut; h['open'] = opened; h['nut'] = p.nut; h['rpm-now'] = p.rpm; h['tip'] = p.tip()
        # Screwed on but still in its pocket: the nut only leaves with the spindle a moment later
        over = next((i for i in range(1, p.n+1) if math.dist((P1[0]+PITCH*(i-1), P1[1]), p.pos[:2]) < 3), 0)
        h['threaded'] = p.nut or (over if p.seats >= p.cycles and p.fault != 'no_pickup' else 0)
        if len(p.bad) != bad: bad = len(p.bad); h['violations'] = bad; print('PLANT:', p.bad, file=sys.stderr, flush=True)
        time.sleep(.0005)
except KeyboardInterrupt: pass
