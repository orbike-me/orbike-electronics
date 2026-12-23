# Phone access and safety

![Unlocking step by step](diagrams/5-unlocking.png)

## Unlocking

1. The vehicle is parked with the lever in P. The handlebar moves and the lights react.
2. The rider sits down. Two seat contacts must agree.
3. The rider puts the phone in the cradle. The phone reads a one-time code from an NFC tag (ST25DV04KC).
4. The app signs the code with a key kept in the secure hardware of the phone and sends the signature over Bluetooth. No internet is needed.
5. The guard checks that the vehicle stands still, the lever, the rider, the phone and the signature. Only then does it grant permission.
6. The rider releases the lever by hand and pedals away.

The tag is in the vehicle and the phone reads it. The other way round, with the phone acting as a card, would need [Apple's approval](https://developer.apple.com/support/hce-transactions-in-apps) on an iPhone.

## When something fails

| Event | While riding | After stopping |
| --- | --- | --- |
| Phone falls off or runs flat | Nothing changes, the cockpit shows a warning | Locks 5 s after the lever goes to P. At a red light, without P, you can ride on |
| Bluetooth drops | Nothing changes, only the data on the phone disappears | Reconnects by itself |
| Electronics lose power | The spheres go dark. Brakes, steering and lean work. The permission relay keeps its state | Permission stays, so the vehicle can be put away |
| Main unit or sphere hangs | The sphere freezes the last image and fades it out | Restart |
| Speed sensor of the guard fails | Permission stays, because standing still cannot be confirmed | Cannot be locked electronically until repaired |

A red emergency stop near the handlebar belongs to the drive and does not pass through these electronics.

## How the hardware helps

- Permission is held by a latching relay, so a power loss does not change it.
- Granting needs two transistors in series, driven by two pins. One stuck pin cannot grant permission.
- The main unit has no wire to the relay. No bus message can grant permission.
- The relay contact is read back, and the guard has its own wheel sensor.

The logic is in [`core/orbike_access.hpp`](../core/orbike_access.hpp). A test runs 5 million random steps and checks that permission changes only when stopped in P.

## Not done yet

There is no guard firmware, key exchange or formal hazard analysis. The security of the unlock has not been reviewed by an expert. Please report weaknesses as described in the [security policy](https://github.com/orbike-me/.github/blob/main/SECURITY.md).
