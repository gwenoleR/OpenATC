# SPDX-License-Identifier: MIT
"""Copies the LinuxCNC macro of this repository into subs/ with the settings of the simulated machine. Nothing else is changed."""
import pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
SETTINGS = dict(configured=1, z_touch=-100, z_beam=-87, setter_travel=50, spindle_stop=2, lamp=1)
text = (HERE.parent/'cnc-config/linuxcnc/openatc_change.ngc').read_text()
for name, value in SETTINGS.items():
    text, n = re.subn(rf'(?m)^#<{name}> = [^ \n]+', f'#<{name}> = {value}', text)
    assert n == 1, f'setting {name} not found once in the macro'
(HERE/'subs').mkdir(exist_ok=True)
(HERE/'subs/openatc_change.ngc').write_text(text)
