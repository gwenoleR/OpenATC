#!/bin/bash
# Screen, window manager and web page, then LinuxCNC, started again each time it is closed
export DISPLAY=:1 LIBGL_ALWAYS_SOFTWARE=1 VIEW_GEOMETRY=1180x1000+0+24
rm -f /tmp/.X1-lock /tmp/linuxcnc.lock
Xvnc :1 -geometry 1920x1080 -depth 24 -SecurityTypes None -localhost -AlwaysShared >/tmp/xvnc.log 2>&1 &
sleep 2
openbox 2>/dev/null &
websockify --web /usr/share/novnc 6080 localhost:5901 >/tmp/novnc.log 2>&1 &
echo 'root_window.tk.call("wm","geometry",".","735x1000+1182+24")' > ~/.axisrc
echo "Open http://localhost:6080/vnc.html?autoconnect=true&resize=scale"
while true; do ./run.sh; rm -f /tmp/linuxcnc.lock; sleep 2; done
