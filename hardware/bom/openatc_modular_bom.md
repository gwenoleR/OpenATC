# OpenATC modular: parts list

**Nothing has been built with this list yet.** Check the sizes of what you buy against the CAD files.
How the parts go together: [illustrated assembly manual](https://gwenoler.github.io/OpenATC/manual.html), [modular version guide](../../docs/modular.md).

## Each pocket

Everything in [openatc_bom.md](openatc_bom.md), except that `OpenATC-Modular-Base-holder` replaces `OpenATC-Base-holder`,
`OpenATC-Modular-Top-main-body` replaces `OpenATC-Top-main-body` (the nut holder in the same file does not change),
the 7 self-tapping screws are **not** needed, and the 8 TPU shock absorbers can be replaced by pieces of belt. Plus:

- 7 x brass heat-set inserts, M3, 5.7 mm long, 4.6 mm across, for a 4.0 mm hole (ruthex RX-M3x5.7 or similar)
- 7 x M3 x 12 mm socket head screws, 7 x M3 washers (7 mm across)
- 80 mm of round polyurethane drive belt, 7 mm across, about 90 Shore A, solid (not reinforced), cut into 8 pieces of 9.3 mm. They replace the 8 `OpenATC-Shock-absorber` in TPU,
  which still fit if you prefer to print them. Checked in CAD for a belt of 7.0 mm. These belts are usually within 0.2 mm: one of 7.2 mm is slightly pinched under the bottom cover
- 1 x shim washer, 25 x 35 x 1 mm, DIN 988. The original CAD files show 25 x 36 mm, which is not a standard size, and the original parts list leaves it out
- The 2 springs of the original list (30 mm outside, 1.6 mm wire, 25 mm free length) must have **5 coils at most in all**: solid height under 8 mm, about 1 to 1.4 N/mm in steel.
  Worked out from the CAD files, not tested: the bottom spring is squeezed down to about 8 mm when the dogs engage, and a spring with more coils goes solid before that
- 1 x ER20 nut with a 30 mm hexagon (type A, sold as ER20-A) and 1 collet per tool. Slotted, mini and smooth balanced nuts do not fit the nut holder
- A little PTFE or silicone grease for the centre tube
- 1 x OpenATC-Cover-pocket (PETG)
- 4 x M6 socket head screws to the table, length to suit it. Tighten them to 1 to 1.5 Nm only: 4 mm of plastic under the head

## Once per row, printed (PETG)

- 1 x OpenATC-Head-left
- 1 x OpenATC-End-cap-right
- 2 x OpenATC-Sensor-prop
- 5 x OpenATC-Screw-plug
- 1 x OpenATC-Button-wrench, a tool for the nut of the button. Drawn for a nut 19 mm across flats: measure yours first
- 1 x OpenATC-Dovetail-test-coupon and 1 x OpenATC-Head-dovetail-test-coupon, to print first

## Once per row, bought

- 5 x M6 socket head screws to the table (3 for the head, 2 for the end cap). Their heads sit at the bottom of a deep way: 5 mm hex key, at least 12 cm long
- 1 x 5 mm infrared break-beam pair in 20 x 10 x 8 mm housings, 3.3 V open-collector receiver, for example Adafruit 2168
- 1 x 16 mm stainless push button, M16 x 1, flat head, momentary, NO and NC snap contacts, with its nut
- 3 x 5 mm LED: green, amber, blue
- 2 x 1 kOhm and 1 x 330 Ohm resistors for the LEDs
- 1 x 1 kOhm and 1 x 10 kOhm resistors, pull-ups to 3.3 V for the button and the sensor (needed on ESP32 pins 34 to 39)
- Shielded 2-wire cable for the button (5 mm across at most), thin 3-wire cable for the sensor
- Thin 2-wire cable to extend the infrared emitter: the Adafruit one is 25 cm long, 2 pockets need at least 45 cm
- Glue for the LEDs, clear tape for the sensor windows
