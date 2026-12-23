# Phone app

`index.html` is a clickable prototype with a vehicle simulator. Open it in a browser, or use the [online version](https://orbike.me/demo/app/). It does not connect to anything.

## Plan for the real app

![Phone app](../docs/diagrams/6-phone-app.png)

| Screen | What it does |
| --- | --- |
| Ride | Live vehicle, speed, lean, steering, battery. While parked it lists the unlock steps |
| Lights | Pattern, colour, brightness, later your own picture. Red is reserved for braking |
| Keys | Owner and guests with an expiry date |
| Vehicle | Sensors, spheres, battery, end of ride, updates only in P |

The app can ask for a new look or for the end of a ride. It has no command for motion.

| Option | For | Against | Decision |
| --- | --- | --- | --- |
| React Native with Expo | One code base, same language as the prototype | Bluetooth libraries need checking first | Recommended |
| Flutter | One code base, fast | Prototype must be rewritten | Reserve |
| Two native apps | Full access to NFC and keys | Twice the work | If the libraries fail |
| Web app | Nothing to install | [No Bluetooth in Safari on iPhone](https://caniuse.com/web-bluetooth) | No |

Trips are stored on the phone only.

After changing LED positions, run `python3 tools/embed_app.py data/v6` in the root folder to update the simulator.
