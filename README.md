# OpenATC

**Open-source modular automatic tool changer (ATC) for hobby CNC routers, using spindle inertia for reliable collet tightening.**

🌐 **Website: [gwenoler.github.io/OpenATC](https://gwenoler.github.io/OpenATC/)** (also [in French](https://gwenoler.github.io/OpenATC/fr/))

![OpenATC modular, two pockets](media/renders/openatc-modular.png)

This repository is a fork of [sn3ro/OpenATC](https://github.com/sn3ro/OpenATC). It holds two versions:

- **The original OpenATC**, by sn3ro: one independent pocket that tightens an ER20 nut with the inertia of the spindle.
- **OpenATC modular**, added by this fork: the same pocket mechanism in one block, with pockets that slide together, a tool sensor and a tool setter.

> ⚠️ **The modular version is CAD and simulation only.** None of it has been printed, wired or run on a machine yet.

## Start here

| You want to | Website | In this repository |
|---|---|---|
| See what it is | [Home page](https://gwenoler.github.io/OpenATC/) | [Modular version guide](docs/modular.md) |
| Turn the model around, take it apart | [3D view](https://gwenoler.github.io/OpenATC/viewer/) | [SolidCraft and CadQuery sources](hardware/cad/modular) |
| Watch a tool change | [Video](https://gwenoler.github.io/OpenATC/#video) | [MP4 file](media/animations/openatc-modular-tool-change.mp4) |
| Download everything at once | [ZIP in English](https://gwenoler.github.io/OpenATC/downloads/openatc-modular-en.zip), [in French](https://gwenoler.github.io/OpenATC/downloads/openatc-modular-fr.zip) | [docs/downloads](docs/downloads) |
| Print, buy, assemble | [Get started](https://gwenoler.github.io/OpenATC/build.html), [illustrated manual](https://gwenoler.github.io/OpenATC/manual.html) | [STL](hardware/stl/modular), [STEP](hardware/step/modular), [parts list](hardware/bom/openatc_modular_bom.md) |
| Wire, configure, calibrate | [Setup guide](https://gwenoler.github.io/OpenATC/setup.html) | [Macro reference](cnc-config/README.md) |

## How it works

The pocket stops the turning nut dead, and the rotational inertia of the spindle does the tightening. There is no wrench, motor or air line in
the pocket. The original project gives about **8 Nm** at around 700 rpm with a 2.2 kW ER20 spindle. This has not been measured on the modular version.

## What the modular version adds

- **Pockets that slide together** with printed dovetails. One more pocket is one more base and one more cover.
- **One infrared beam for the whole row.** It checks that a tool was really dropped or picked up, and that the nut is fully screwed on.
- **A tool setter in the head**, made of one 16 mm push button. It measures the tool length and finds a missing cutter.
- **A funnel in the head**, where the macro checks that the spindle is really empty without hitting anything.
- **Closed against dust:** the head and the end cap are one piece each and hold all the electronics, a cover clips on each pocket. The mouths of the pockets stay open.
- **Three status LEDs:** power, change in progress (blinks after an error), button pressed.
- **One macro for FluidNC and LinuxCNC**, with the number of pockets as a setting.

The mechanism inside each pocket is the original one, unchanged.

### Limits

- The spindle must be able to turn in both directions, with its speed set by the controller.
- The longest cutter must clear 115 mm above the table: the spindle nose rises to about 165 to 180 mm, with 120 mm of Z travel or more.
- A dust shoe fixed to the spindle does not pass. Cutters up to 16 mm across.
- Check the whole list before you print: [Check your machine first](https://gwenoler.github.io/OpenATC/build.html#machine).
- Up to 4 pockets with the 5 mm beam sensor. Longer rows need a stronger one.
- Plain GRBL cannot run the macros.

### What has been checked

- **In CAD:** the parts fit together without collision, with 1, 2 and 4 pockets.
- **In simulation:** about 7,000 tool changes, faults included, on a [simulator written for this project](cnc-config/tests/simulate.py).
- **On the real firmware code, without a machine:** FluidNC 4.1.1 and LinuxCNC 2.9.10 ran the macros on a computer, with a virtual spindle, beam and button: about 20 cases on each, most of them faults or refusals. You can watch it: [3D simulation in LinuxCNC](simulation).
- **Not yet:** the fit of the printed dovetails, strength, tightening torque, sensor range, and repeatability of the tool setter.

## Build it

1. Print the [dovetail test coupon](hardware/stl/modular/OpenATC-Dovetail-test-coupon.stl) (7 g) and check that its halves slide together.
2. Follow [Get started](https://gwenoler.github.io/OpenATC/build.html), then the [illustrated manual](https://gwenoler.github.io/OpenATC/manual.html). Each pocket needs the original parts too: [STL](hardware/stl), [STEP](hardware/step), [parts list](hardware/bom/openatc_bom.md).
3. Follow the [setup guide](https://gwenoler.github.io/OpenATC/setup.html), then test without a cutter.

## The original OpenATC

The files of sn3ro are kept as they were. The STL files were made from his STEP files for this fork:

- [Fusion 360 files](hardware/cad) and [STEP files](hardware/step)
- [Parts list](hardware/bom/openatc_bom.md)
- LinuxCNC macros: [loading](cnc-config/linuxcnc/atc_loading.ngc), [unloading](cnc-config/linuxcnc/atc_unloading.ngc), [manual change](cnc-config/linuxcnc/psng_manual_change.ngc)

Do not mix these macros with the modular one, [openatc_change.ngc](cnc-config/linuxcnc/openatc_change.ngc), which replaces them.

## Repository structure

```text
OpenATC/
├─ hardware/
│  ├─ cad/           original Fusion 360 files
│  │  └─ modular/    modular version: CadQuery and SolidCraft sources
│  ├─ step/          original parts
│  │  └─ modular/    modular parts
│  ├─ stl/           original parts still used by the modular version
│  │  └─ modular/    modular parts, turned the right way, ready to slice
│  └─ bom/           parts lists, original and modular
├─ cnc-config/
│  ├─ fluidnc/       modular macro (the source)
│  ├─ linuxcnc/      modular macro (generated) and original macros
│  └─ tests/         simulator, and script that generates the LinuxCNC macro
├─ simulation/       3D machine in the real LinuxCNC, to watch the macro and test its stops
├─ docs/             modular guide, and the website served by GitHub Pages
└─ media/            renders and animation
```

## 🔒 Safety

OpenATC tightens the nut by **stopping a turning spindle abruptly**. Before operating:

- Always test without a cutter first, with a hand on the emergency stop
- Verify the braking and acceleration settings of the spindle
- Keep guards in place during tests and wear eye protection
- Check that all the printed parts are sound

You build and use this system **at your own risk**.

## Contributing

The most useful help right now is a real test. Print the coupon or a full pocket, then [open an issue](https://github.com/gwenoleR/OpenATC/issues) to say what
happened, good or bad. Fixes to the CAD, the macros and the documentation are welcome too.

After a change to a part, a macro or a page of the website, run `python docs/make_package.py`: it rebuilds the ZIP files of the website.
`python docs/make_package.py --check` says whether they are up to date.

## License

[MIT](LICENSE), except four files of [simulation](simulation/README.md#license) that rely on LinuxCNC and are under the GPL. Original design copyright 2025 [sn3ro](https://github.com/sn3ro/OpenATC). You are free to use, modify and redistribute it, including commercially.
