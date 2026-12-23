# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Vehicle versions (v5, v6) and versions of this repository are counted separately.

## 0.5.0 - 2026-12-23

First public version.

### Added
- KiCad schematics: power, sphere controller, main unit, guard.
- CAN protocol as a DBC file, with a test against the C++ code.
- Architecture diagrams and English documentation.

### Changed
- The guard is now an STM32G431 instead of an STM32G0, because it checks the phone signature much faster.

## Earlier versions, before this repository

- **0.4.0:** LED positions of the v6 vehicle: 1,965 front, 1,959 rear, still 16 lines per sphere.
- **0.3.0:** app prototype, code comments and test messages in English.
- **0.2.0:** LED positions of the v5 vehicle, wheel pattern with a white hub and rim, split into 16 lines.
- **0.1.0:** image rotated in three axes, power limit, ride permission logic.
