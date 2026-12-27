# OpenATC modular

The same guide, with pictures, is on the website: [home page](https://gwenoler.github.io/OpenATC/), [get started](https://gwenoler.github.io/OpenATC/build.html), [illustrated assembly manual](https://gwenoler.github.io/OpenATC/manual.html), [setup guide](https://gwenoler.github.io/OpenATC/setup.html), also [in French](https://gwenoler.github.io/OpenATC/fr/).

One block made of a head, one base per pocket and an end cap. Length: 100 mm per pocket + 150 mm, so 35 cm for two pockets.

![Front view](../media/renders/openatc-modular-front.png)

## Status

**Nothing here has been printed, wired or run on a machine yet.**

| Checked | How |
|---|---|
| Fit of the parts, no collision between them | in CAD, on 1, 2 and 4 pockets |
| Macros, including sensor and tool setter faults | about 7,000 changes on a simulator written for this project, then about 20 cases on each real firmware (FluidNC 4.1.1, LinuxCNC 2.9.10) running on a computer with a virtual machine |

| Not checked yet |
|---|
| Dovetail fit: print the test coupon first (0.2 mm clearance) |
| Strength of the bases under the tightening shocks |
| Tightening torque and speeds: the values are those of OpenATC |
| Range of the infrared sensor on a long row, and dust on its windows |
| Repeatability of the tool setter |

Feedback from a real build is very welcome, good or bad.

## What is new compared with OpenATC

- **Bases that slide into each other** with dovetails. To add a pocket: take the end cap off, slide a base in, put the end cap back, then
  change the number of pockets in the macro and measure the position of the new last pocket.
- **One infrared beam for the whole row.** It sees the nut on the spindle, so the macro knows whether a tool was really dropped or picked up,
  and whether the nut is fully screwed on. It does not see the cutter.
- **A tool setter in the head:** one 16 mm stainless push button. It also finds a missing cutter.
- **A funnel in the head** where the macro can check, without hitting anything, that the spindle is really empty.
- **Closed on all sides:** the head and the end cap are one piece each, with the sensor, the button, the LEDs and their wires inside. A cover clips over each base. The mouth of the pockets stays open.
- **Three status LEDs:** power, change in progress (blinks when the macro stops on an error), button pressed.

The mechanism of the pockets is the original one, but its covers are held by M3 screws in heat-set inserts instead of self-tapping screws.
Only the screw holes of the base and of the top main body change. Print the other parts from the [original STEP files](../hardware/step) and buy the rest from
the [original parts list](../hardware/bom/openatc_bom.md). What to buy for the row itself is in the [modular parts list](../hardware/bom/openatc_modular_bom.md).

## Limits

- Up to 4 pockets with the 5 mm beam pair used here (about 50 cm of range). Beyond, use a stronger through-beam sensor.
- The spindle must be able to turn in both directions.
- The longest cutter must clear 115 mm above the table. The pockets themselves are 93 mm high. The spindle nose must rise to 115 mm plus the length
  of your longest tool below the nose, about 165 to 180 mm, with 120 mm of Z travel or more. If that is too much, screw the row lower than the table top.
- Cutters up to 16 mm across and 77 mm below the nut. The nut must be an ER20-A, with a 30 mm hexagon.
- More than 50 mm away from the spindle axis, nothing may come lower than 45 mm above the spindle nose (Z carriage, dust shoe). A dust shoe fixed to the spindle must come off before each change.
- The whole list, to go through before you print: [Check your machine first](https://gwenoler.github.io/OpenATC/build.html#machine).

## Printing

The new parts are in PETG. Files: [STL](../hardware/stl/modular) and [STEP](../hardware/step/modular).
Masses are for solid plastic, so yours will be lower.

| Part | Quantity | Mass |
|---|---|---|
| `OpenATC-Dovetail-test-coupon` | 1, print it first, with the settings of the base | 7 g |
| `OpenATC-Head-dovetail-test-coupon` | 1, print it first too, with the settings of the head | 7 g |
| `OpenATC-Modular-Base-holder` | one per pocket, replaces `OpenATC-Base-holder` | 70 g |
| `OpenATC-Modular-Top-main-body` | one per pocket, replaces `OpenATC-Top-main-body` | 190 g |
| `OpenATC-Head-left` | 1 | 280 g |
| `OpenATC-End-cap-right` | 1 | 151 g |
| `OpenATC-Cover-pocket` | one per pocket | 67 g |
| `OpenATC-Sensor-prop` | 2, one under each sensor | 7 g |
| `OpenATC-Screw-plug` | 5, one per screw of the head and of the end cap | 1 g |
| `OpenATC-Button-wrench` | 1, a tool for the nut of the button (19 mm across flats, set `NUT_AF` to yours) | 39 g |

### Settings to start from

**Not tested yet:** nobody has printed these parts. Common base: PETG, 0.4 mm nozzle, 0.2 mm layers, about 240 °C and a bed at 80 °C, or the values of your spool.

The STL files are already turned the right way for printing: open them in your slicer and **do not rotate them**. The table says which face is on the bed. The STEP files keep the position of each part in the assembly.
The filament column comes from a slicer (5 walls and 40 % for the mechanism). The second mass is the support.

| Part | Walls | Infill, gyroid | On the bed | Support | Filament |
|---|---|---|---|---|---|
| Modular base | 5 to 6 | 40 to 50 % | Its underside | No | 57 g |
| Top main body | 5 to 6 | 40 to 50 % | The wide opening | **Yes**, inside the opening | 127 g + 10 g |
| Bottom main body | 5 to 6 | 40 to 50 % | The four lugs | **Yes**, in the central hole | 44 g + 4 g |
| Nut holder | 5 to 6 | 40 to 50 % | The flat side, hexagon up | No | 14 g |
| Base bottom cover | 5 to 6 | 40 to 50 % | The flange | No | 71 g |
| Body top cover | 5 to 6 | 40 to 50 % | Its top | No | 32 g |
| Head | 4 | 25 % | Its top | No | 280 g at most |
| End cap | 4 | 25 % | Its top | No | 151 g at most |
| Pocket cover | 3 | 15 % | Its top | No | 66 g |
| Props, plugs, tube wrench | 4 | 25 % | Prop on its back, plug on its wide end, wrench with the hexagon up | No | 58 g in all |
| 8 shock absorbers in TPU 95A, only if you do not use the belt | 4 | 100 % | Flat | No | 4 g for 8 |

- Add walls rather than infill to the parts of the mechanism. They take the shocks and hold the inserts. Keep the fan low.
- Turn on elephant foot compensation, about 0.15 mm. Print the coupon with the same settings as the bases: it checks their 0.2 mm clearance.
- No need to print TPU: 8 pieces of round polyurethane belt, 7 mm across and 9.3 mm long, fit in place of the shock absorbers. See the [modular parts list](../hardware/bom/openatc_modular_bom.md). If you print them, the original project only says TPU, and 95A is our suggestion.
- The 2.4 mm walls of the head and of the end cap are 6 lines of 0.4 mm, so they come out solid. Their masses are worked out from the volume, not sliced. The bed must take 120 x 100 mm, 114 mm high.
- 2 pockets take about 1.3 kg of filament, and 95 to 100 hours at 40 to 80 mm/s. A fast printer takes less.

## Assembly

The [illustrated manual](https://gwenoler.github.io/OpenATC/manual.html) shows every step with a drawing. In short:

1. Print the two coupons and check that their halves slide together by hand without play. If not, change `GAP` in [openatc_modular.py](../hardware/cad/modular/openatc_modular.py).
2. Set the 7 heat-set inserts of each pocket: 4 in the base, 3 in the top main body. Then build the pocket. Fit the circlip from below **before** the bottom body goes on the base: it is out of reach afterwards.
3. Pierce the thin skin at the bottom of the screw ways of the head and of the end cap. Fit the button from above and tighten its nut from below with the printed tube wrench.
4. Turn the head and the end cap upside down. Slide the infrared receiver into the post of the head and the emitter into the post of the end cap,
   each one followed by its prop. Push the LEDs in from below. Close the windows of the posts with clear tape. Extend the emitter cable first: 2 pockets need at least 45 cm, and 10 cm more per extra pocket.
   All cables leave at the back left of the head. Do the wiring and test it before the next step: see the [macro guide](../cnc-config/README.md).
5. Lay the emitter cable on the table along the back, slide the head, the bases and the end cap together over it, then screw everything to the table from the top.
   The hex key (5 mm) must be at least 12 cm long. Tighten to 1 to 1.5 Nm only and check again the next day: the plastic under the heads is thin.
6. Clip the pocket covers on and push a plug into each screw way.
7. Calibrate, then follow the [first tests](https://gwenoler.github.io/OpenATC/setup.html#test) step by step, **hand on the emergency stop**: speeds, 20 changes with a blunt pin, torque, wear, slip.

To repair something in the head, remove the cover of pocket 1, the 3 plugs and the 3 screws, then lift the head. The end cap lifts on its own, with 2 screws.

## 3D view

[Open the 3D view](https://gwenoler.github.io/OpenATC/viewer/): number of pockets, exploded view, section. To run it on your computer, serve the `docs` folder over HTTP, for example with
`python -m http.server` in that folder, then open `http://localhost:8000/viewer/`. The whole website is in the same folder.

## Changing the design

- [openatc_modular.py](../hardware/cad/modular/openatc_modular.py): all new parts in Python with [CadQuery](https://github.com/CadQuery/cadquery). From the root of the repository:
  `python hardware/cad/modular/openatc_modular.py hardware/step <output folder>`. This is what the STEP and STL files come from.
- [OpenATC-Modular.sc](../hardware/cad/modular/OpenATC-Modular.sc): the same block, native and parametric, for SolidCraft. [openatc_modular.solidcraft.ts](../hardware/cad/modular/openatc_modular.solidcraft.ts) is the script that builds the new parts there.

## License

[MIT](../LICENSE), like OpenATC. Original design by [sn3ro](https://github.com/sn3ro/OpenATC).
