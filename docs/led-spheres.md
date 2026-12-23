# LED spheres

The spheres do not turn. The LEDs show a virtual wheel that rolls, steers and leans, so its axle always points where the real wheel axle would.

## LED grid

| Grid on a full sphere, 0.77 m | LEDs | Spacing | Result |
| --- | --- | --- | --- |
| Geodesic (triangles) | 2,252 | 24 to 34 mm | Chosen. It has no poles, so it does not hint at a fixed axis |
| Globe (every 5° and 6°) | 2,088 | 4 to 34 mm | LEDs crowd at the poles and reveal an axis that never moves |

The v6 vehicle has 1,965 LEDs in front and 1,959 at the rear, 20 to 38 mm apart. The spheres are slightly flattened at the sides.

## How the image is computed

1. The controller keeps an image of the whole sphere, 128 × 128 points in octahedral mapping. It can be a wheel, a logo or a picture from the phone.
2. The image is rotated: `O = Rz(steering) · Rx(lean) · Ry(roll)`.
3. Each LED knows its place on the sphere and takes the colour that is passing under it.
4. The roll speed is `v / (R · cos(lean) · cos(steering))`. Without the lean term the image would slip on the road by up to 18%.
5. The rear sphere does not steer. It turns red when braking.

While parked the image does not roll, but it still follows the handlebar.

The code is in [`core/orbike_led.hpp`](../core/orbike_led.hpp). Axes: x forward, y left, z up.

## One sphere

- **LEDs:** ready-made 12 V waterproof "seed pixel" strings pushed through holes in the shell.
- **Lines:** 16 lines of at most 128 LEDs. The longest has 123, so sending one frame takes about 4 ms, or about 250 frames a second. At 25 km/h the image moves about 28 mm per frame, roughly one LED.
- **Power:** the wheel pattern at 30% brightness needs about 35 W per sphere, and full white about 354 W. Software limits it to 40 W, and each sphere has a 5 A fuse. This assumes 0.18 W per LED, which has not been measured.
- **Time:** at 250 frames a second there are about 490 processor cycles per LED. Whether an ESP32-S3 can do it is the first thing to measure.
- **Filming:** LEDs with slow dimming flicker on camera. A sample must be filmed before buying. A pattern may repeat at most 4 times around the wheel, or it seems to roll backwards at 24 frames a second.

## Test results

| Test | Result |
| --- | --- |
| Image slip on the road, steering to 22°, lean to 35° | 0.01% |
| Image axis, every degree | Matches the steered and leaned axle |
| Parked, steering turned by 20° | 57% of the front LEDs change |
| Power of the wheel pattern over a full turn | 36.4 W at most, so the limiter stays off |
| Full white with the limiter | Stays under 40 W |
