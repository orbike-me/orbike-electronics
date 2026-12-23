# Open questions

The same questions are on [Discord](https://discord.gg/kVjJN4uqZz) in `#electronics-controllers`. Answer there, or open an issue.

## 1. Can one ESP32-S3 render 1,965 LEDs at 250 fps?

For every LED and every frame we rotate a point in 3D, look up a colour in a 128 x 128 image and scale brightness. Output is 16 parallel lines, the longest has 123 LEDs, so one frame takes about 4 ms on the wire. That leaves about 490 CPU cycles per LED on one core at 240 MHz.

Plan: render on core 1, CAN and health on core 0, LED output by DMA through the LCD peripheral.

1. Is 490 cycles per LED realistic with float maths on the S3, or would you go straight to fixed point or the vector instructions?
2. Does the image table have to stay in internal RAM, or is PSRAM with cache good enough?
3. What would you measure first?

## 2. FastLED, or our own ESP-IDF driver?

We need 16 parallel lines of WS2811/WS2812-type LEDs from an ESP32-S3, without flicker while Bluetooth or CAN is busy.

Options: FastLED with its LCD driver, or a small driver of our own on the ESP-IDF LCD (I80) peripheral.

1. Has anyone run 16 lanes on the S3 for hours without glitches? Which library and core version?
2. Did Wi-Fi or Bluetooth on the same chip disturb the output? In our design the sphere boards keep the radio off.
3. Is there a better option that we missed?

## 3. 12 V LEDs that look good on camera

We need about 3,900 LED pixels, spaced 20 to 38 mm apart, pushed through holes in a black shell. They will be filmed often, and the image moves at up to 25 km/h.

We are looking at 12 V WS2811-type "seed" or "pebble" strings, 16 lines of up to 128 LEDs.

1. Which 12 V pixels have a high enough PWM frequency to avoid banding on a phone camera?
2. How low can global brightness go before colours fall apart at 8 bits? We expect to run at about 30%.
3. How far can a 12 V line of 128 pixels go before you inject power at the far end?

## 4. Own battery first, drive battery later

Prototype: a separate LiFePO4 pack, 12.8 V and 12 Ah, for all lights and electronics. Expected load is about 75 W, so about 2 hours. Later: an isolated converter from the 48 V drive battery (up to 54.6 V when full) to 12 V, 150 W.

Each board has its own fuse, surge diode and 5 V converter. Each sphere measures its current, and an overcurrent alert cuts the LED supply in hardware even if the software hangs.

1. Would you isolate the 48 V to 12 V converter, or is a common ground fine if the wiring is done well?
2. Which automotive-grade converters around 150 W have you used and trust?
3. What is missing against load dump, reverse polarity and inrush into about 1,000 uF per sphere?

## 5. CAN at 500 kbit/s between four boards: overkill or right?

Four nodes, about 3 m of cable, one 200 Hz motion message plus status messages. Calculated load is 5.7%. We chose classic CAN because the ESP32-S3 controller does not support CAN FD.

We also considered RS-485 (cheaper, but we would write our own arbitration and error handling) and ESP-NOW radio (no cable, but harder to trust).

1. Would you choose the same?
2. Sending user images over the same bus takes about 6 seconds in the background with ISO-TP. Fine, or would you separate it?
3. What do you use for connectors on a vibrating, wet vehicle?

## 6. A cable that bends 35 degrees each way, thousands of times

The rider's cradle leans up to 35 degrees each way. Power, CAN and a few sensor wires cross that joint. Now it is about 20 wires. If the wheel and steering sensors plug into the nearest board and use CAN, it drops to about 11.

1. Loose loop, spiral cable or drag-chain cable: what survives best?
2. Which cable type and minimum bend radius would you specify?
3. Would you run CAN and the LED supply in one jacket?

## 7. A small safety controller that can only say yes or no

A separate STM32G431 decides on ride permission. It reads two seat contacts, the parking lever, a phone cradle contact and its own wheel sensor. Its output is one latching relay contact in the key circuit of the motor controller. Granting needs two transistors in series, driven by two separate pins. Permission can change only when the vehicle stands still. A power loss while riding changes nothing.

The firmware is planned as one simple loop with a watchdog and no operating system. The logic passed 5 million random steps on a computer with no illegal change.

1. What failure have we not thought of? Welded contact, stuck wheel sensor, vibration on the relay?
2. Is a latching relay the right choice, or would you use a solid-state switch at 48 V?
3. Which checks would you add at start-up?

## 8. Unlocking offline with NFC, Bluetooth and a signature

The guard writes a one-time code to an NFC tag (ST25DV04KC) in the phone cradle. The phone reads it, signs it with a P-256 key kept in its secure hardware, and sends the signature over Bluetooth. The guard checks it. No internet and no cloud.

1. Do you see a relay attack that still works when the phone must also press a cradle contact and the rider must sit on two seat contacts?
2. How would you add and revoke guest keys without a server?
3. ISO 15693 tags and phones: how reliable is reading through a case, near metal and near a motor?

## 9. React Native with Bluetooth and NFC in 2026

One app for Android and iOS: telemetry 10 times a second, light settings, image upload, keys. We plan React Native with Expo and TypeScript, plus a vehicle simulator so the app can be developed without hardware.

The doubt is Bluetooth: react-native-ble-plx is popular, but we are not sure how actively it is maintained.

1. Which Bluetooth library would you start with today?
2. Would you choose Flutter or two native apps instead, given NFC and secure-hardware keys?
3. How do you test Bluetooth reconnects automatically?

## 10. Measuring lean and steering without drift

Lean and steering are measured by magnetic encoders (AS5048A) placed directly on the joints. Wheel speed comes from Hall sensors on a ring with 48 teeth. A gyroscope (ICM-42688-P) only cross-checks, because in a balanced turn an accelerometer barely sees the lean.

The steering encoder is about 1.2 m from the board, so we send its PWM output through a buffer. The other way is to read it on the nearest sphere board and send it over CAN.

1. PWM over 1.2 m next to LED power cables: acceptable, or asking for trouble?
2. How do you mount and seal magnets and encoders against water and dirt?
3. Hall sensor and toothed ring, or the encoder signal of the motor?
