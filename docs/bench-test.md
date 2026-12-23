# Stage 1: bench test

One board, 128 LEDs and two sensors on a table. It is the first time any of this meets real hardware, and it answers the biggest open question: is an ESP32-S3 fast enough?

**Status: planned.** No parts have been bought and the test program does not exist yet. Want to do it with your own parts? Please do, and tell us what you find.

## What it must show

| Question | How we measure | Good enough |
| --- | --- | --- |
| Can the chip draw a full sphere? | Time `render()` for all 1,965 LEDs of the front sphere, although only 128 are connected | Under 3 ms per frame. The limit is 4 ms |
| Do 16 lines run without glitches? | Output on all 16 pins for one hour with Bluetooth off, watching the connected line | No wrong colours, no missed frames |
| Is the power estimate right? | Current of 128 LEDs: off, wheel pattern at 30%, full white | Close to 0.18 W per LED at full white, or we correct the 40 W limit |
| Does it flicker on film? | Film with a phone at 24, 30, 60 and 240 frames a second | No visible bands at 30% brightness |
| Does the light follow the hand? | Turn the encoder by hand, film it at 240 frames a second and count frames | Under 20 ms from turning to light |
| Does the gyroscope agree with the encoder? | Tilt both together and compare | Within 2° when moved slowly |

A test that fails is a useful result. It goes into the documentation the same way.

## Parts

| Part | Quantity | Note |
| --- | --- | --- |
| ESP32-S3-DevKitC-1 **v1.1** | 1 | On v1.0 the RGB LED uses GPIO48 |
| 12 V addressable LEDs, WS2811 or WS2815 type, "seed" or "pebble" string, 2 inch spacing | 128 | Film a short sample before buying more |
| 74AHCT245 | 1 | Raises the 3.3 V data signal to 5 V |
| AS5048A encoder board with its magnet | 1 | SPI version, powered from 3.3 V |
| ICM-42688-P board | 1 | Check the pin order of your board |
| 12 V power supply, 3 A | 1 | 128 LEDs at full white need about 2 A by our estimate |
| 12 V to 5 V converter, 1 A | 1 | Or power the board over USB |
| Fuse 3 A with holder, 33 Ω resistor, 1,000 µF 25 V and 100 nF capacitors | 1 each | |
| Multimeter that measures 3 A | 1 | |
| Breadboard, wires, connectors | | |

Rough cost: 300 to 400 PLN without tools. This is an estimate, not a quote.

## Wiring

The LED pins are the same as on the [sphere controller](../hardware/export/orbike-electronics.pdf), so the test program can grow into the real one. The sensors use pins that stay free on this board while CAN and the current sensor are not connected.

| Signal | ESP32-S3 pin | Goes to |
| --- | --- | --- |
| LED line 0 | GPIO4 | 74AHCT245 input, then 33 Ω, then the LED data wire |
| LED lines 1 to 15 | GPIO5, 6, 7, 15, 16, 17, 18, 8, 9, 10, 11, 12, 13, 14, 21 | Not connected |
| SPI clock, MISO, MOSI | GPIO39, 40, 41 | Encoder and gyroscope |
| Chip select, encoder | GPIO42 | Encoder |
| Chip select, gyroscope | GPIO2 | Gyroscope |

- Power the 74AHCT245 from 5 V. Connect its direction pin to 5 V and its enable pin to ground.
- Put the fuse in the 12 V wire to the LEDs and the large capacitor across the start of the string.
- Connect all grounds together.

## Steps

1. Power only the LED string with the fuse, and measure the current with the LEDs off.
2. Run one line with a plain colour at low brightness. Raise it slowly and note the current.
3. Time the calculation for the full front sphere, using `data/v6/front_lines.csv`.
4. Turn on all 16 outputs and run for one hour.
5. Add the encoder and let it steer the image.
6. Add the gyroscope and compare it with the encoder.
7. Film everything, also the failures.

## Safety

- Always use the fuse. Do not leave the LEDs at full white without watching them.
- Nothing in this test connects to a motor or to a vehicle battery.

## Share the result

Open an [issue](https://github.com/orbike-me/orbike-electronics/issues/new/choose) with your numbers, a photo or a film, and the program you used. We add the names or nicknames of everyone who helped to the changelog.
