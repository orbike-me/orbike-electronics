# CAN bus protocol

Classic CAN, 500 kbit/s, 11-bit identifiers. The file [`orbike.dbc`](orbike.dbc) is the reference, and [`core/orbike_can.hpp`](../core/orbike_can.hpp) packs and unpacks the same frames.

| Identifier | Message | From | How often | Contents |
| --- | --- | --- | --- | --- |
| `0x010` | Motion | Main unit | 200 per second | Speed, lean, steering, brake, valid flags, counter |
| `0x020` | Permission | Guard | 10 per second | Decision and its reason, seat, lever, phone, key, relay fault |
| `0x030` | EndRide | Main unit | On request | The rider asks to end the ride |
| `0x040` | Look | Main unit | On change and every second | Pattern, colour, brightness |
| `0x050`, `0x051` | HealthFront, HealthRear | Spheres | Every second | Temperature, frame rate, current, voltage, faults |
| `0x601`, `0x602` | ToGuard, FromGuard | Main unit, guard | While unlocking | Phone signature, key list, answers (ISO-TP) |
| `0x611` | Image | Main unit | On request | Picture for the spheres, lowest priority (ISO-TP) |

Conventions: lean is positive to the right, steering is measured at the wheels and is positive to the left.

**No message on this bus can grant ride permission.** `Permission` only reports what the guard decided.

Calculated load while riding is 5.7%. One motion frame takes 0.27 ms. A 128 × 128 picture takes about 6 s in the background, using 30% of the bus. The ISO-TP transport itself is not written yet.
