# OpenATC modular

The same guide, with pictures, is on the website: [home page](https://gwenoler.github.io/OpenATC/), [get started](https://gwenoler.github.io/OpenATC/build.html), [illustrated assembly manual](https://gwenoler.github.io/OpenATC/manual.html), [setup guide](https://gwenoler.github.io/OpenATC/setup.html), also [in French](https://gwenoler.github.io/OpenATC/fr/).

One block made of a head, one base per pocket and an end cap. Length: 100 mm per pocket + 150 mm, so 35 cm for two pockets.

![Front view](../media/renders/openatc-modular-front.png)

## Status

**Nothing here has been printed, wired or run on a machine yet.**

| Checked | How |
|---|---|
| Fit of the parts, no collision between them | in CAD, on 1, 2 and 4 pockets |
| Macros, including sensor and tool setter faults | about 7,000 changes on a simulator written for this project, not on the real firmwares |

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
- **Dust covers** clipped over the bases, cables hidden inside. The mouth of the pockets stays open.
- **Three status LEDs:** power, change in progress (blinks when the macro stops on an error), button pressed.

The mechanism of the pockets is the original one, but its covers are held by M3 screws in heat-set inserts instead of self-tapping screws.
Only the screw holes of the base and of the top main body change. Print the other parts from the [original STEP files](../hardware/step) and buy the rest from
the [original parts list](../hardware/bom/openatc_bom.md). What to buy for the row itself is in the [modular parts list](../hardware/bom/openatc_modular_bom.md).

## Limits

- Up to 4 pockets with the 5 mm beam pair used here (about 50 cm of range). Beyond, use a stronger through-beam sensor.
- The spindle must be able to turn in both directions.
- The longest cutter must clear 115 mm above the table. The pockets themselves are 93 mm high.
- More than 50 mm away from the spindle axis, nothing may come lower than 45 mm above the spindle nose (Z carriage, dust shoe).

## Printing

The new parts are in PETG. Files: [STL](../hardware/stl/modular) and [STEP](../hardware/step/modular).
Masses are for solid plastic, so yours will be lower.

| Part | Quantity | Mass |
|---|---|---|
| `OpenATC-Dovetail-test-coupon` | 1, print it first, with the settings of the base | 7 g |
| `OpenATC-Modular-Base-holder` | one per pocket, replaces `OpenATC-Base-holder` | 70 g |
| `OpenATC-Modular-Top-main-body` | one per pocket, replaces `OpenATC-Top-main-body` | 190 g |
| `OpenATC-Head-left` | 1 | 206 g |
| `OpenATC-End-cap-right` | 1 | 69 g |
| `OpenATC-Cover-pocket` | one per pocket | 67 g |
| `OpenATC-Cover-head` | 1 | 116 g |
| `OpenATC-Cover-end-cap` | 1 | 57 g |

### Settings to start from

**Not tested yet:** nobody has printed these parts. Common base: PETG, 0.4 mm nozzle, 0.2 mm layers, about 240 °C and a bed at 80 °C, or the values of your spool.
The filament column comes from a slicer (5 walls and 40 % for the mechanism). The second mass is the support.

| Part | Walls | Infill, gyroid | On the bed | Support | Filament |
|---|---|---|---|---|---|
| Modular base | 5 to 6 | 40 to 50 % | As drawn | No | 57 g |
| Top main body | 5 to 6 | 40 to 50 % | Upside down, the wide opening on the bed | **Yes**, inside the opening | 127 g + 10 g |
| Bottom main body | 5 to 6 | 40 to 50 % | As drawn, the four lugs on the bed | **Yes**, in the central hole | 44 g + 4 g |
| Nut holder | 5 to 6 | 40 to 50 % | As drawn, the hexagon up | No | 14 g |
| Base bottom cover | 5 to 6 | 40 to 50 % | As drawn, the flange on the bed | No | 71 g |
| Body top cover | 5 to 6 | 40 to 50 % | Upside down | No | 32 g |
| Head | 4 | 25 % | As drawn | No | 128 g |
| End cap | 4 | 25 % | As drawn | No | 44 g |
| Clip-on covers | 3 | 15 % | Upside down | No | pocket 66 g, head 113 g, end cap 55 g |
| 8 shock absorbers, TPU 95A | 4 | 100 % | Flat | No | 4 g for 8 |

- Add walls rather than infill to the parts of the mechanism. They take the shocks and hold the inserts. Keep the fan low.
- Turn on elephant foot compensation, about 0.15 mm. Print the coupon with the same settings as the bases: it checks their 0.2 mm clearance.
- The original project only says TPU for the shock absorbers. 95A is our suggestion.
- 2 pockets take about 1.2 kg of filament, and 85 to 90 hours at 40 to 80 mm/s. A fast printer takes less.

## Assembly

The [illustrated manual](https://gwenoler.github.io/OpenATC/manual.html) shows every step with a drawing. In short:

1. Print the coupon and check that its two halves slide together by hand without play. If not, change `GAP` in [openatc_modular.py](../hardware/cad/modular/openatc_modular.py).
2. Set the 7 heat-set inserts of each pocket: 4 in the base, 3 in the top main body. Then build the pocket. Fit the circlip from below **before** the bottom body goes on the base: it is out of reach afterwards.
3. Cut out the thin skin left in the button hole of the head, then fit the button with its nut.
4. Drop the infrared receiver into the post of the head and the emitter into the post of the end cap. Bring their cables down inside the
   posts, then under the back edge of the bases to the head. Extend the emitter cable first: 2 pockets need at least 45 cm, and 10 cm more per extra pocket.
   The wires of the button and the LEDs run over the foot of the head. All cables leave at its back left, through the notch of the cover.
5. Slide the head, the bases and the end cap together from above, then screw everything to the table.
6. Close the windows of the posts with clear tape. Drop the LEDs into their holder. Wiring: see the [macro guide](../cnc-config/README.md).
7. Clip the covers on.
8. Calibrate, then make the first tests **without a cutter, hand on the emergency stop**.

## 3D view

[Open the 3D view](https://gwenoler.github.io/OpenATC/viewer/): number of pockets, exploded view, section. To run it on your computer, serve the `docs` folder over HTTP, for example with
`python -m http.server` in that folder, then open `http://localhost:8000/viewer/`. The whole website is in the same folder.

## Changing the design

- [openatc_modular.py](../hardware/cad/modular/openatc_modular.py): all new parts in Python with [CadQuery](https://github.com/CadQuery/cadquery). From the root of the repository:
  `python hardware/cad/modular/openatc_modular.py hardware/step <output folder>`. This is what the STEP and STL files come from.
- [OpenATC-Modular.sc](../hardware/cad/modular/OpenATC-Modular.sc): the same block, native and parametric, for SolidCraft. [openatc_modular.solidcraft.ts](../hardware/cad/modular/openatc_modular.solidcraft.ts) is the script that builds the new parts there.

## License

[MIT](../LICENSE), like OpenATC. Original design by [sn3ro](https://github.com/sn3ro/OpenATC).
