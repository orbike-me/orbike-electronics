# Hardware

> First version of the schematics, not built or measured. The checks below prove that the connections match the plan. They do not prove that the circuit works.

- [Schematics as PDF](export/orbike-electronics.pdf), 6 pages
- [Parts list](export/parts-list.csv)
- KiCad 10 project: `kicad/orbike-electronics.kicad_pro`

The prototype uses ready-made modules (ESP32-S3-DevKitC-1 v1.1, NUCLEO-G431KB), so there is no circuit board layout yet.

| Page | Main ideas |
| --- | --- |
| Power | One source at a time, one fuse per board |
| Sphere controller | 16 lines through 74AHCT245 level shifters. An INA226 cuts the LED supply when the current is too high, even if the software hangs |
| Main unit | Lean encoder over SPI, steering encoder over buffered PWM, isolated one-way input for drive data |
| Guard | Latching relay with two transistors in series, contact read back, NFC tag, parking lever latch |

## Rebuild and check

`generate.py` creates the KiCad files, so change the script and not the drawings. With KiCad 10 installed:

```sh
sh hardware/build.sh /usr/share/kicad/symbols
```

This regenerates the schematics, runs the electrical rules check, exports the PDF, netlist and parts list, and runs `check_netlist.py`. That last script checks the rules that matter most, for example that the main unit cannot reach the relay and that the isolator is not bypassed.

Two warnings are expected:

- The MISO outputs of an encoder and the gyroscope share a wire. The real encoder releases it when it is not selected.
- `GND` is used both as a label and as a power symbol.
