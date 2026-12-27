# Tool change macros for OpenATC modular

One sequence for FluidNC and LinuxCNC. The number of pockets is a single setting (`pockets`).

**Status: no real machine yet.** [tests/simulate.py](tests/simulate.py) replays the macros on a simple machine model written for this
project. They also ran on the real code of FluidNC 4.1.1 and LinuxCNC 2.9.10, on a computer, with a virtual spindle, beam and button.
That covers the reading of the file, the moves, the stops and the length offset. It says nothing about the mechanics, the tightening,
the electrical noise or the speed of an ESP32. Start without a cutter, hand on the emergency stop.

To watch the macro run in the real LinuxCNC on a 3D machine, faults included: [simulation](../simulation).

New here? The [setup guide](https://gwenoler.github.io/OpenATC/setup.html) on the website is shorter. This page is the full reference. For the parts and the assembly, see the
[modular version guide](../docs/modular.md).

- [fluidnc/openatc_change.nc](fluidnc/openatc_change.nc): the source. Fill in the settings, then set `configured` to 1.
- [linuxcnc/openatc_change.ngc](linuxcnc/openatc_change.ngc): generated from the FluidNC file by [tests/derive_linuxcnc.py](tests/derive_linuxcnc.py).

The other files in `linuxcnc/` are the original OpenATC macros. The new one replaces them: do not mix them.

## What it does

1. Stops the spindle and waits `spindle_stop` seconds before going near anything. Measure this time on your spindle, from full speed.
2. Checks that the beam is clear, then that the spindle is empty or loaded, as the tool number says. A tool of the row is checked
   above its own pocket, on the way. A spindle declared empty is checked above the funnel of the head: a forgotten tool hits nothing there.
3. Puts the tool away, rises 6 mm above the beam and checks that the nut is gone (one retry). No sideways move.
4. Takes the new tool, rises to the same height and checks that the nut is there, then 10 mm higher that the beam is clear again:
   a nut caught on a thread hangs lower and still cuts it.
5. Checks that the tool setter contact is closed, then measures the tool length (see [Z zero](#z-zero)).
   No cutter in the nut: the setter is never reached and the machine stops.

**Which tool is in the spindle?** Controllers forget it at power-up. FluidNC then reports an unknown tool: the macro stops
before any move and asks for `M61 Qn` (n = tool number, 0 = empty spindle). LinuxCNC reports 0. So on both, the first change after
power-up, and the change after an interrupted one, pause until you confirm the tool shown. The beam catches a tool left in a
spindle declared empty, and the reverse, before any pocket is approached. It cannot tell tool 1 from tool 2: look at the number.
In FluidNC, clear the alarm first, then send `M61`: a reset erases it. Never put `M61` in a startup macro.

Any failed check stops the machine at safe height, spindle off. If the tool setter contact is open, FluidNC stops by itself with alarm 4, before
the message of the macro. Tools numbered above `pockets` are changed by hand.
`T0` puts the tool away. With `sensor` at 0, the operator confirms each step.

## Z zero

Short version with a drawing: [Set the Z zero](https://gwenoler.github.io/OpenATC/zero.html).

Take a tool with `Tn M6`, set the Z zero with it, start the program. The offset applied by the macro (`G43.1`) is counted from a fixed
height, `z_safe` + 20 mm, not from the first tool. So any measured tool can set the zero, and a zero stored by the controller stays right
after a reset or a power-up, once the machine is homed. Set it again after a change of `z_safe` or of the tool setter.

A measured tool always has an offset of about -20 mm or lower. An offset of 0 therefore means "not measured, or forgotten":

- **A program that runs without its offset stays too high**, by 20 mm or more, instead of cutting too deep.
- **A zero set without an offset is wrong for every measured tool**, and those would go too deep. The macro compares the active zero with the one
  it saw at the end of the last change. If it is new, or after a power-up, it stops before leaving an unmeasured tool, or measures the new
  tool and asks before the program goes on.
- It cannot see that a measured tool was swapped by hand (send `G49`, then measure again), nor a zero written in machine coordinates
  (`G10 L2`). Use `G10 L20`.
- **Turn off the tool length offset (`G43 H`) in your post-processor.** LinuxCNC would replace the measured length with the one of its tool
  table. FluidNC refuses `G43` and stops the program.

To measure the tool already in the spindle: `M61 Qn`, then `$SD/Run=openatc_change.nc` in FluidNC, which skips `Tn M6` when tool n is already
there, or `Tn M6` in LinuxCNC. FluidNC forgets the tool number and the offset at each reset, and stopping a program is a reset.
With `measure` at 0, none of this applies: set the zero after each change.

## Calibration

- **Pockets:** with the bare spindle nose, find the centre of the first and of the last pocket (`p1_x/y`, `pn_x/y`). The others are
  placed between them, so dovetail play, plastic shrinkage and a slightly skewed row are taken up. After adding a pocket, measure the
  new last one: the macro stops if the two points do not fit the number of pockets (2 mm allowed per joint).
- **Funnel:** `well_x/y` go from pocket 1 to the funnel of the head. The values given are for a row along +X with the head
  on the left; turn both with the row. Check by hand that a tool goes down there without touching anything (cutters up to 20 mm).
- **Beam:** put the bare nose over the beam (above a pocket, 13.5 mm beside the row axis), lower it slowly until the
  input changes: this Z is `z_beam`.
- **Spindle shape:** the head and the end cap are 24 mm higher than the pockets, 50 mm from the axis of the nearest one. Within that
  radius anything goes. Beyond it (Z carriage, dust shoe), stay at least 45 mm above the spindle nose.
- **Tool setter:** its button is 115 mm above the table. `setter_travel` must stop above the point where a nut without cutter would touch the button.

## Presence sensor

One infrared break-beam pair along the whole row, 5 mm type in 20 x 10 x 8 mm housings, for example Adafruit 2168: 3.3 V receiver with
open-collector output, so it connects directly to a 3.3 V input. GPIO 34-39 need an external 10 kOhm pull-up to 3.3 V. Feed the emitter
with 5 V: the range is given as about 50 cm, which covers 4 pockets on paper (465 mm). Use a stronger through-beam sensor beyond.

The beam runs 13.5 mm beside the pocket axis and 7 mm above the parked nuts. Parked collets (radius 10.5 mm) and shanks do not reach
it, a nut on the spindle does. So **it does not see the cutter**: a missing cutter is found by the tool setter, a broken tip only shows as
a length change. Dust on a window or a sensor without power reads as "cut" or "clear" for ever: both stop the machine.
The sensors slide into the hollow posts from below, each one held up by a printed prop. Their cables go down beside the prop, then under the back edge to the left end.
The head and the end cap are 114 mm high: `z_safe` must bring the longest cutter above them and above the button (115 mm).

## Covers

The head and the end cap are closed boxes: the button, the LEDs, the sensors and their wires are inside, and a plug closes each screw way.
One cover per pocket clips by hand on its base and hides the table screws and the cable. Adding a pocket adds one cover. Pull it straight
up, with no tool in the spindle. Close the windows of the posts with clear tape. Print everything without supports, as the STL files are turned: upside down. The mouth of the pockets stays open: chips can fall into the parked nuts. Clean them before each job.

## Tool setter

One stainless push button, 16 mm, flat head, momentary, with NO and NC snap contacts (about 3 mm of travel, 4 to 7 N). The cutter presses
its head. No other part: it is held by its own M16 nut under the top of the head, tightened from below with the printed tube wrench.

- Wire the **NC** contact (C and NC) to GND. A cut wire then reads as "touched" and stops the machine before the descent.
  Shielded cable, away from the spindle cable. Use a 1 kOhm pull-up to 3.3 V: these contacts do not like very small currents.
- Only 1 to 2 mm remain after the contact opens. Keep the approach at 150 mm/min or less. If the contact stays stuck closed, the
  cutter is pushed into the button until `setter_travel`: press the button by hand once at power-up and look at the input.
- The macro takes two slow readings and stops if they differ by more than `setter_tol` (0.1 mm).
- The repeatability has not been measured. Before trusting it: 20 measurements of the same cutter, turning the spindle by hand between them.
  If they spread by more than 0.05 mm, the part to improve is the guiding of the head.

## Status LEDs

Three 5 mm LEDs in front of the button. They go into the head from below, their domes stick out of the top. Each one closes
its own hole, so no dust gets in; a drop of glue on the legs holds it.

| LED | Meaning | Wiring |
|---|---|---|
| Green | the block has power | 5 V, 1 kOhm, LED, GND |
| Blue | the button of the tool setter is pressed | 5 V, 1 kOhm, LED, **NO** contact of the button (C stays on GND) |
| Amber | off: nothing. Steady: tool change in progress. Blinking: the macro has stopped on an error | one output of the board, 330 Ohm, LED, GND |

The blinking is made by the PWM of the ESP32 itself (2 Hz, 50 %), so it goes on after the macro has stopped. Reset the controller, or start a new
change, to end it. It covers the errors found by this macro, not the other alarms (limit switches...). Set `lamp` to -1 if there is no output left.

## FluidNC

Copy the file to the SD card. FluidNC refuses lines longer than 127 characters, comments included: keep yours short. Example, to be adapted to your pins and spindle:

```yaml
probe:
  toolsetter_pin: gpio.36:high     # example. Contact to GND, 1 kOhm pull-up to 3.3 V: high = open = touched.
                                   # A clip-on Z probe can stay on `pin`: either one triggers.
user_inputs:
  digital0_pin: gpio.35      # GPIO 34-39 have no internal pull-up
user_outputs:                # only for the amber LED, see `lamp`
  analog0_pin: gpio.21
  analog0_hz: 2              # Q50 = blinking twice a second, Q100 = steady

10V:
  output_pin: gpio.2
  forward_pin: gpio.17
  reverse_pin: gpio.22
  speed_map: 0=0.000% 24000=100.000%   # required: the default never goes below 30 %
  spinup_ms: 5000            # time from 0 to full speed: put yours
  spindown_ms: 8000          # time from full speed to 0: put yours
  off_on_alarm: true
  m6_macro: $SD/Run=openatc_change.nc
```

Keep both delays: without them a job starts cutting before the spindle is up to speed. FluidNC scales them with the speed change,
so they add only about 0.1 to 0.3 s to each step at the low speeds of a tool change.

## Spindle drive

The change runs the spindle at 200 to 750 rpm, forward and reverse. On a 24,000 rpm, 400 Hz spindle with a 0-10 V input, 650 rpm is 10.8 Hz and
0.27 V, and 200 rpm is 3.3 Hz and 0.08 V (calculated, not measured). So, in the drive: minimum frequency down to 3 Hz, reverse allowed, forward and
reverse wired through relays or optocouplers. Measure the real speeds with a tachometer and correct them with points in `speed_map`: the tightening
energy grows with the square of the speed. The drive is still powered for about 0.1 s after the dogs lock: if it trips, the controller does not
know, so look at its display or wire its fault relay to an input. Details: [Spindle drive](https://gwenoler.github.io/OpenATC/setup.html#drive).

## First tests

Follow the seven steps of the [setup guide](https://gwenoler.github.io/OpenATC/setup.html#test): inputs, speeds, 20 changes with a blunt pin in the collet
(never an empty collet), loosening torque with a torque wrench, wear after 50 changes, slip of a 6 mm cutter (less than 0.05 mm after a pass), then repeatability of the tool setter.

## LinuxCNC

Option: `lamp` is a `motion.analog-out-NN`; connect it to a `pwmgen` in HAL (2 Hz).

Put the file in a folder of `SUBROUTINE_PATH`, wire the sensor to `motion.digital-in-00`, the tool setter to `motion.probe-input` (true when open), add the tools to the tool table, then:

```ini
[RS274NGC]
REMAP=M6 modalgroup=6 ngc=openatc_change
```

The macro runs in exact path mode (`G61`): with the default `G64`, LinuxCNC rounds the corners and moves sideways before the Z is up. Your own
path mode comes back at the end. After a stop, `G61` stays active: a program that starts with its own `G64` sets it again.

## License

[MIT](../LICENSE), like OpenATC. Sequence and default values come from the original LinuxCNC macros by [sn3ro](https://github.com/sn3ro/OpenATC).
