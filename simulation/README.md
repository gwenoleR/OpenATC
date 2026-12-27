# 3D simulation of the tool changer in LinuxCNC

Watch the OpenATC macro change tools before you own the hardware. The real LinuxCNC runs the real macro of this repository, on a
machine that only exists on the screen: a small gantry router, a two pocket block, its beam and its tool setter.

![LinuxCNC next to the simulated machine](../docs/assets/linuxcnc-3d.jpg)

## Start it with Docker

You need Docker or OrbStack, and about 3 GB of disk. It has run on Linux and on a Mac with Apple Silicon, not on Windows yet.

```bash
git clone https://github.com/gwenoleR/OpenATC
cd OpenATC/simulation
docker compose up --build
```

The first start takes several minutes. Then open <http://localhost:6080/vnc.html?autoconnect=true&resize=scale>.

For the 3D window in French, start it with `OPENATC_LANG=fr docker compose up --build`.
`Ctrl+C` stops everything, and `docker compose down --rmi all` removes it from your disk.

## Or on Debian 13 or Ubuntu 26.04

```bash
sudo apt install linuxcnc-uspace python3-opengl
./run.sh
```

This way has not been tested outside the container.

## Use it

- The machine turns itself on and homes. Click in the LinuxCNC window and press **R**: `demo.ngc` cuts a square with tool 1, then a circle with tool 2.
- The macro asks two questions at the first change: which tool is in the spindle, and whether the Z zero can be trusted. Press **S** to resume.
- To ask for a change yourself, open the **MDI** tab (F5) and type `T1 M6` or `T2 M6`. There, resume with the Pause button, because the S key would type an "s".
- Drag to move the view, Shift + drag to turn it, use the wheel to zoom.
- The spindle is drawn turning ten times slower than it does.

## Break something

Choose a fault in the list under the 3D view, then ask for the tool that is not in the spindle.

| Fault | The macro stops with |
|---|---|
| Nut stays on the spindle | `tool 2: not released`, after two tries |
| Nut not picked up | `tool 1: not picked up` |
| No cutter | `no contact on the tool setter` |
| Nut not fully screwed on | `nut 1: not fully screwed on` |
| Dead sensor | `tool 1: not picked up` |
| Setter unplugged | `tool setter open` |

To start again, click *Tools parked, spindle empty*, then send `M61 Q0` in the MDI tab.

## Test a change of the macro

```bash
docker compose build
docker compose run --rm openatc-sim ./run.sh test
```

It runs the demonstration and the six faults without a window, in about 7 minutes. Each case checks the message, that the spindle is up
and stopped, and that no movement would have hit anything. This completes [simulate.py](../cnc-config/tests/simulate.py), which covers thousands of
cases on a simplified interpreter. FluidNC is not covered here.

## How it works

- `make_macro.py` takes [openatc_change.ngc](../cnc-config/linuxcnc/openatc_change.ngc) and only fills in the settings of this machine.
- `plant.py` is the block. It sees the position and the speed of the spindle, never the macro, and answers with a beam and a button.
- `openatc_view.py` draws the machine with Vismach, the 3D tool that comes with LinuxCNC, and the parts of the [3D viewer](../docs/viewer).

## What it does not prove

It checks the sequence, the heights and the stops. It says nothing about the tightening torque, the fit of the parts, the springs, electrical noise
or real time. The first tests on your machine are still made without a cutter: see the [setup guide](https://gwenoler.github.io/OpenATC/setup.html#test).

## License

MIT like the rest of the repository, except the files that use the Python modules or a sample configuration of LinuxCNC:
`openatc_view.py`, `openatc_plant.py`, `test_faults.py` and `openatc.ini` are under the [GPL, version 2](LICENSE-GPL-2.0.txt) or later.
LinuxCNC itself is not in this repository: Docker installs it from the Ubuntu packages.
