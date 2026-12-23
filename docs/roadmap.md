# Roadmap

Each step answers a question before we spend more money. No dates are promised.

1. **[Bench test](bench-test.md), next.** One ESP32-S3, 128 LEDs, an encoder and a gyroscope. *Is it fast enough, how much current does it draw, does it flicker on film?*
2. **One sphere.** The full LED grid on 16 lines. *Does the image look like a rolling wheel?*
3. **Access on the bench.** Guard, NFC, relay and simulated failures, without a vehicle. *Can we make it fail in an unsafe way?*
4. **Android app** connected to a real main unit, then iOS.
5. **Circuit boards**, once the modules have proved the design.
6. **Vehicle**, tested on closed ground.

## Good places to start

Tasks for newcomers have the label [good first issue](https://github.com/orbike-me/orbike-electronics/labels/good%20first%20issue).

## To check before buying parts

- G6SK-2 relay: coil polarity and shortest pulse.
- NUCLEO-G431KB: solder bridges SB2 and SB3, and the use of PA9 and PA10.
- ICM-42688-P module: pin order differs between makers.
- ESP32-S3-DevKitC-1: version 1.1. On version 1.0 the RGB LED uses GPIO48.
- LEDs: film a sample with a phone.

Rough cost of all parts for a prototype: about 2,850 PLN (an estimate, not a quote), of which about 1,700 PLN is LEDs.
