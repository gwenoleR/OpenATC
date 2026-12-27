#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later (it uses the Python modules of LinuxCNC, which are under the GPL)
"""Runs demo.ngc, then one tool change per fault, on the real LinuxCNC. Started by "run.sh test" in place of the LinuxCNC window."""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import linuxcnc
from plant import PLANK, Z_SAFE
# Fault number (see openatc_plant.py), tool asked for, message expected. The first one starts with tool 2 in the spindle, left by demo.ngc
CASES = [('nut stays on the spindle', 1, 'T1 M6', 'tool 2: not released'),
         ('nut not picked up', 2, 'T1 M6', 'tool 1: not picked up'),
         ('no cutter', 3, 'T1 M6', 'no contact on the tool setter'),
         ('nut not fully screwed on', 4, 'T2 M6', 'nut 2: not fully screwed on'),
         ('dead sensor', 5, 'T1 M6', 'tool 1: not picked up'),
         ('setter unplugged', 6, 'T1 M6', 'tool setter open')]
hal = lambda *a: subprocess.run(['halcmd', *a], capture_output=True, text=True, check=True).stdout.strip()
pin = lambda name: float(hal('getp', name))
out = open('test.result', 'w', buffering=1); failed = 0
while True:                                                # openatc_plant.py turns the machine on and homes it
    try:
        s, c, e = linuxcnc.stat(), linuxcnc.command(), linuxcnc.error_channel(); s.poll()
        if all(s.homed[:3]): break
    except (linuxcnc.error, SystemError): pass
    time.sleep(1)
time.sleep(2)
def wait(limit=240):
    """Until idle, answering "resume" to each question. -> messages, lowest point of the cutter while cutting"""
    messages, low, quiet, end = [], 0, 0, time.time()+limit
    while quiet < 10:
        if time.time() > end: c.abort(); messages.append('TIMEOUT'); break
        s.poll(); m = e.poll()
        while m: messages.append(m[1].strip()); m = e.poll()
        if s.actual_position[1] > 160: low = min(low, pin('plant.tip'))
        if s.task_paused or s.interp_state == linuxcnc.INTERP_PAUSED:
            c.auto(linuxcnc.AUTO_RESUME); time.sleep(.5)
        quiet = quiet+1 if s.interp_state == linuxcnc.INTERP_IDLE and s.inpos and s.queue == 0 else 0
        time.sleep(.1)
    return messages, low
def mdi(line): c.mode(linuxcnc.MODE_MDI); c.wait_complete(); c.mdi(line); time.sleep(.3); return wait()
def check(name, *tests):
    global failed
    wrong = [text for text, good in tests if not good]; failed += bool(wrong)
    print(f'{"FAIL" if wrong else "ok  "} {name}', *wrong, sep=' | ' if wrong else '', file=out)
try:
    c.mode(linuxcnc.MODE_AUTO); c.wait_complete(); c.program_open(os.path.abspath('demo.ngc')); c.wait_complete()
    c.auto(linuxcnc.AUTO_RUN, 0); time.sleep(.5); messages, low = wait(400)
    check('demo.ngc, T1 then T2', (f'tool in the spindle: {s.tool_in_spindle}', s.tool_in_spindle == 2 == pin('plant.nut')),
          (f'depth of cut {PLANK-low:.3f} mm instead of 2', abs(PLANK-low-2) < .02), (f'stopped: {messages}', not any('STOP' in m or 'TIMEOUT' in m for m in messages)),
          ('forbidden movement', pin('plant.violations') == 0))
    for name, fault, command, expected in CASES:
        if fault != 1:
            hal('setp', 'plant.reset', '1'); time.sleep(.3); hal('setp', 'plant.reset', '0'); mdi('M61 Q0')
        hal('setp', 'plant.fault', str(fault)); messages, _ = mdi(command); s.poll()
        z = s.actual_position[2]; hal('setp', 'plant.fault', '0')
        check(name, (f'expected "{expected}", got {messages[-1:]}', any('STOP' in m and expected in m for m in messages)),
              (f'spindle left at Z{z:.2f}', abs(z-Z_SAFE) < .05), ('spindle still turning', pin('plant.rpm') == 0), ('forbidden movement', pin('plant.violations') == 0))
    print(f'{failed} FAILED' if failed else 'ALL GOOD', file=out)
except Exception as x: print('FAIL', repr(x), file=out); raise
