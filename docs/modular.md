# OpenATC modular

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

The mechanism of the pockets is the original one. Print it and buy its parts as described for OpenATC.

## Limits

- Up to 4 pockets with the 5 mm beam pair used here (about 50 cm of range). Beyond, use a stronger through-beam sensor.
- The spindle must be able to turn in both directions.
- The longest cutter must clear 115 mm above the table. The pockets themselves are 93 mm high.
- More than 50 mm away from the spindle axis, nothing may come lower than 45 mm above the spindle nose (Z carriage, dust shoe).

## Printing

PETG, no supports. Feet as drawn, covers upside down. Files: `hardware/stl/modular` and `hardware/step/modular`.
Masses are for solid plastic, so yours will be lower.

| Part | Quantity | Mass |
|---|---|---|
| `OpenATC-Dovetail-test-coupon` | 1, print it first | 7 g |
| `OpenATC-Modular-Base-holder` | one per pocket, replaces `OpenATC-Base-holder` | 70 g |
| `OpenATC-Head-left` | 1 | 206 g |
| `OpenATC-End-cap-right` | 1 | 69 g |
| `OpenATC-Cover-pocket` | one per pocket | 67 g |
| `OpenATC-Cover-head` | 1 | 116 g |
| `OpenATC-Cover-end-cap` | 1 | 57 g |

## Assembly

1. Print the coupon and check that its two halves slide together by hand without play. If not, change `GAP` in `openatc_modular.py`.
2. Build each pocket as for OpenATC, on a modular base.
3. Cut out the thin skin left in the button hole of the head, then fit the button with its nut.
4. Drop the infrared receiver into the post of the head and the emitter into the post of the end cap. Bring their cables down inside the
   posts, then under the back edge of the bases to the head.
5. Slide the head, the bases and the end cap together from above, then screw everything to the table.
6. Close the windows of the posts with clear tape. Drop the LEDs into their holder. Wiring: see the [macro guide](../cnc-config/README.md).
7. Clip the covers on.
8. Calibrate, then make the first tests **without a cutter, hand on the emergency stop**.

## 3D view

`docs/viewer` is a small interactive view: number of pockets, exploded view, section. Serve it over HTTP, for example with
`python -m http.server` in that folder, then open `http://localhost:8000`.

## Changing the design

- `hardware/cad/modular/openatc_modular.py`: all new parts in Python with [CadQuery](https://github.com/CadQuery/cadquery). From the root of the repository:
  `python hardware/cad/modular/openatc_modular.py hardware/step <output folder>`. This is what the STEP and STL files come from.
- `hardware/cad/modular/OpenATC-Modular.sc`: the same block, native and parametric, for SolidCraft. `openatc_modular.solidcraft.ts` is the script that builds the new parts there.

## License

MIT, like OpenATC. Original design by sn3ro.
