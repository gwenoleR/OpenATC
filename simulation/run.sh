#!/bin/bash
# run.sh        LinuxCNC with the 3D window
# run.sh test   the same machine without any window: every fault of the list, exit code 1 if one check fails
cd "$(dirname "$(readlink -f "$0")")" || exit 1
python3 make_macro.py || exit 1
# Work offset G54: the zero is on the top of the stock
printf '5220\t1\n5221\t60\n5222\t170\n5223\t-53\n' > openatc.var
[ "$1" = test ] || exec linuxcnc "$PWD/openatc.ini"
rm -f test.result
sed -e "s|^DISPLAY = axis|DISPLAY = $PWD/test_faults.py|" -e '/openatc_view.hal/d' openatc.ini > test.ini
DISPLAY= linuxcnc "$PWD/test.ini" > test.log 2>&1
cat test.result 2>/dev/null || { tail -30 test.log; exit 1; }
grep -q '^ALL GOOD' test.result
