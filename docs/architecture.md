# Architecture

Status: proposal, checked on a computer only.

## Rules that do not change

1. The drive, brakes, steering and lean work without these electronics.
2. The electronics give one signal: ride permission. It switches motor assist on and releases a small latch on the parking lever. The rider still moves the lever by hand.
3. Permission changes only when the vehicle stands still with the lever in P. Losing the phone, the connection or the power while riding does not withdraw it.
4. The electronics never lock the lean. A locked lean in a corner could tip the vehicle over.
5. Data from the drive flows one way, into the main unit.

## Boards

| Board | Chip | Job |
| --- | --- | --- |
| Front sphere, rear sphere | ESP32-S3 | Same board twice. Draws the image, measures LED current and temperature |
| Main unit | ESP32-S3 | Reads the sensors, computes motion 200 times a second, talks to the phone |
| Guard | STM32G431 | Checks rider, lever, phone and key, and switches one latching relay |

### Why these chips

| Option | For | Against | Decision |
| --- | --- | --- | --- |
| ESP32-S3 | Bluetooth inside, 16 parallel LED lines with [FastLED](https://github.com/FastLED/FastLED), easy to buy | Not meant for safety functions | Spheres and main unit |
| Arduino Uno | Simple, cheap | 2 KB of memory; the colours of one sphere need 6 KB | No |
| Teensy 4.1 | Very fast | No radio | Reserve, if we need many more LEDs |
| STM32G4 | Predictable, also used in [drone flight controllers](https://betaflight.com/docs/development/manufacturer/hardware-policy) | No radio, harder to program | Guard |

The guard was first planned with an STM32G0. Checking a P-256 signature takes about 2 s on a 48 MHz Cortex-M0 and about 0.3 s on a 100 MHz Cortex-M4, according to the [author of p256-m](https://github.com/mpg/p256-m).

## Sensors

| What | How | Where |
| --- | --- | --- |
| Lean | Magnetic encoder AS5048A | At the lean pivot |
| Steering | The same encoder | At the steering knuckles, not on the handlebar |
| Speed | Hall sensors, ring with 48 teeth | One wheel in front, one at the rear, one more for the guard |
| Vibration, check of lean | Gyroscope and accelerometer ICM-42688-P | On the leaning part |
| Braking | One contact per lever | Handlebar |
| Rider | Two independent contacts | Seat |
| Phone | NFC tag and a contact | Cockpit |

An accelerometer alone cannot measure lean here. In a balanced corner, gravity and centrifugal force add up almost along the rider's body, so at 27.5° of lean it would show only about 4°.

## Power

![Power](diagrams/2-power.png)

| Option | For | Against | Decision |
| --- | --- | --- | --- |
| Own LiFePO4 battery, 12.8 V, 12 Ah | Independent of the drive, safe voltage | A second battery to charge | Prototype |
| Converter from the drive battery | One battery to charge | Up to 54.6 V, isolated 150 W converter | Later |
| USB power bank | Cheap | Switches off at low load | Bench only |

Position lights are separate bicycle lights with their own battery.

## Bus and wiring

![Bus and wiring](diagrams/3-bus-and-wiring.png)

| Option | For | Against | Decision |
| --- | --- | --- | --- |
| CAN, 500 kbit/s | Finds errors and handles priority by itself | One transceiver per board | Yes |
| RS-485 | Cheaper | We would write priority and error handling | Reserve |
| ESP-NOW radio | No data cable | Interference, and power needs a cable anyway | No |

The ESP32-S3 supports classic CAN but [not CAN FD](https://docs.espressif.com/projects/esp-idf/en/v5.5.5/esp32s3/api-reference/peripherals/twai.html). The current schematics use variant A from the diagram. Variant B needs sensor inputs on the sphere boards. Messages are listed in [protocol/README.md](../protocol/README.md).

## Controller software

![Controller software](diagrams/4-controller-software.png)

| Part | Plan |
| --- | --- |
| Spheres and main unit | Arduino with FastLED for the first bench test, then ESP-IDF |
| Guard | One simple loop with a watchdog and no operating system |
| Shared code | [`core/`](../core), the same headers on the computer and on the chips |

[WLED](https://github.com/wled/WLED) was considered. It does not rotate an image in three axes, so it would need large changes.
