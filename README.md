<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/orbike-horizontal-on-dark.svg">
    <img src="assets/orbike-horizontal-on-light.svg" alt="Orbike" width="360">
  </picture>
</p>

<h3 align="center">Electronics and software for a tilting four-wheel e-bike</h3>

<p align="center">
  <a href="https://github.com/orbike-me/orbike-electronics/actions/workflows/ci.yml"><img src="https://github.com/orbike-me/orbike-electronics/actions/workflows/ci.yml/badge.svg" alt="Checks"></a>
  <img src="https://img.shields.io/badge/version-0.5.0-b5efff" alt="Version 0.5.0">
  <img src="https://img.shields.io/badge/status-design%2C%20not%20built-ee7a14" alt="Status: design, not built">
  <a href="LICENSING.md"><img src="https://img.shields.io/badge/licence-GPL%20%7C%20CERN--OHL--S%20%7C%20CC%20BY--SA-555" alt="Licences"></a>
</p>

[Orbike](https://orbike.me) is a one-person pedal vehicle with electric assist. You lean into corners like on a bicycle, while four small wheels stay flat on the road under two spheres. About 3,900 LEDs on the spheres show an image that rolls, steers and leans with the vehicle.

This repository holds the electronics behind that: LED controllers, sensors, phone access and the bus that connects them.

![Prototype of the phone app next to the simulated vehicle](docs/app-prototype.png)

**[Try the app prototype in your browser](https://orbike.me/demo/app/)**

## Where the project is

> **Nothing here has been built or measured.** Everything below was checked on a computer only. Please do not order parts or connect a motor based on these files yet.

| Part | State |
| --- | --- |
| LED image, power limit, wiring of the LEDs | Written in C++, passes tests on a computer. Speed on a real chip is unknown |
| Ride permission logic | Written, 5 million random steps with no illegal change |
| CAN bus protocol | Written, 8,000 frames match the DBC file |
| Schematics (KiCad 10) | First version, 0 rule-check errors. No circuit boards designed |
| Phone app | Clickable prototype with a vehicle simulator. No real app |
| Programs for the ESP32 and STM32 boards | **Do not exist yet** |

## How it fits together

![System overview](docs/diagrams/1-system.png)

- **Two sphere controllers** (ESP32-S3) draw the image on 16 lines of LEDs each, about 250 times a second.
- **The main unit** (ESP32-S3) measures lean, steering and speed, and talks to the phone.
- **The guard** (STM32G431) is a small separate controller. It only decides whether motor assist may be switched on, and only while the vehicle is parked.
- **The drive and brakes are independent.** No wire in this design can command motion, steering or braking. If the electronics fail while riding, the ride permission does not change.

Read more: [architecture](docs/architecture.md) · [LED spheres](docs/led-spheres.md) · [phone access and safety](docs/access.md) · [CAN bus](protocol/README.md) · [schematics](hardware/README.md) · [phone app](app/README.md)

## Try it

You need CMake and a C++17 compiler. The bus test also needs Python with `cantools`.

```sh
pip install cantools
cmake -B build && cmake --build build && ctest --test-dir build --output-on-failure
```

Open `app/index.html` in a browser to run the app prototype. Open `hardware/kicad/orbike-electronics.kicad_pro` in KiCad 10, or read the [schematics as PDF](hardware/export/orbike-electronics.pdf).

## What is in here

| Folder | Contents |
| --- | --- |
| [`core/`](core) | C++ headers shared by the tests and the future firmware, no hardware dependencies |
| [`protocol/`](protocol) | CAN messages as a DBC file and a description |
| [`hardware/`](hardware) | KiCad schematics, the script that generates them, parts list, netlist check |
| [`app/`](app) | Prototype of the phone app with a vehicle simulator |
| [`data/`](data) | LED positions and wiring lines |
| [`test/`](test), [`tools/`](tools) | Tests and helper programs |
| [`docs/`](docs) | Design documents and diagrams |

## Help us

The design is still cheap to change, so critical eyes are the most useful help. You do not need to know the whole project.

- **Electronics:** review one [schematic page](hardware/export/orbike-electronics.pdf) and open a design review issue.
- **Embedded:** measure how fast an ESP32-S3 renders 1,965 LEDs. It is the biggest open question and part of our [first bench test](docs/bench-test.md).
- **Mobile:** tell us which Bluetooth library you would trust today.
- **Anyone:** pick one of our [open questions](docs/open-questions.md). "We tried this and it failed" is a great answer.

**No technical skills?** [Put yourself on an Orbike](https://orbike.me/make-a-film/): make a short AI film with your own photo, our pictures and your own scene, then [send us the link](https://github.com/orbike-me/orbike-web/issues/new?template=community-film.yml). See our films on [Higgsfield](https://higgsfield.ai/@prcznsk/projects/orbike).

Small tasks have the label [good first issue](https://github.com/orbike-me/orbike-electronics/labels/good%20first%20issue). See the [roadmap](docs/roadmap.md) and the [contributing guide](https://github.com/orbike-me/.github/blob/main/CONTRIBUTING.md). We follow a [code of conduct](https://github.com/orbike-me/.github/blob/main/CODE_OF_CONDUCT.md). Talk to us on [Discord](https://discord.gg/kVjJN4uqZz), channel `#electronics-controllers`.

## Made with AI

Orbike is a project by [Visaroy](https://visaroy.com). Much of the code, schematics and text here was generated with AI tools and directed by a human. Treat it like work from a new colleague: review it before you rely on it.

## Licences

Copyright (C) 2026 [Visaroy](https://visaroy.com). See [NOTICE.md](NOTICE.md) for the owner and the terms of each part.

Code is under GPL-3.0, hardware under CERN-OHL-S-2.0, documents under CC BY-SA 4.0. In short: use it, change it, sell it, and share your changes under the same terms. Details are in [LICENSING.md](LICENSING.md). The Orbike name and logo are not covered by these licences.
