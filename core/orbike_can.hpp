// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
// Orbike: messages on the CAN bus, 500 kbit/s, 11-bit identifiers, little-endian.
// The same layout is described for other tools in protocol/orbike.dbc; the test compares both.
// A lower identifier wins the bus, so ride data always goes ahead of settings and images.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace orbike {

struct CanFrame {
  uint16_t id = 0;
  uint8_t len = 0;
  std::array<uint8_t, 8> data{};
};

enum CanId : uint16_t {
  kCanMotion = 0x010,       // main unit, 200 Hz
  kCanPermission = 0x020,   // guard, 10 Hz
  kCanEndRide = 0x030,      // main unit, on request
  kCanLook = 0x040,         // main unit, on change and every second
  kCanHealthFront = 0x050,  // front sphere, every second
  kCanHealthRear = 0x051,   // rear sphere, every second
  kCanToGuard = 0x601,      // phone signature and key list, ISO-TP
  kCanFromGuard = 0x602,    // answers of the guard, ISO-TP
  kCanImage = 0x611,        // user image for the spheres, ISO-TP, lowest priority
};

namespace detail {
inline void put16(CanFrame& f, int i, uint16_t v) { f.data[i] = v & 0xff; f.data[i + 1] = v >> 8; }
inline uint16_t get16(const CanFrame& f, int i) { return f.data[i] | f.data[i + 1] << 8; }
inline uint16_t toU16(float v, float unit) { return uint16_t(std::clamp(std::lround(v / unit), 0l, 65535l)); }
inline int16_t toI16(float v, float unit) { return int16_t(std::clamp(std::lround(v / unit), -32768l, 32767l)); }
}  // namespace detail

struct Motion {
  float speed = 0;  // m/s
  float lean = 0;   // degrees, positive to the right
  float steer = 0;  // degrees at the wheels, positive to the left
  bool brake = false;
  bool speedValid = false, leanValid = false, steerValid = false;
  uint8_t counter = 0;  // grows by one in every frame, shows lost frames

  CanFrame pack() const {
    CanFrame f{kCanMotion, 8, {}};
    detail::put16(f, 0, detail::toU16(speed, 0.001f));
    detail::put16(f, 2, uint16_t(detail::toI16(lean, 0.01f)));
    detail::put16(f, 4, uint16_t(detail::toI16(steer, 0.01f)));
    f.data[6] = uint8_t(brake | speedValid << 1 | leanValid << 2 | steerValid << 3);
    f.data[7] = counter;
    return f;
  }
  static bool unpack(const CanFrame& f, Motion& m) {
    if (f.id != kCanMotion || f.len != 8) return false;
    m.speed = detail::get16(f, 0) * 0.001f;
    m.lean = int16_t(detail::get16(f, 2)) * 0.01f;
    m.steer = int16_t(detail::get16(f, 4)) * 0.01f;
    m.brake = f.data[6] & 1;
    m.speedValid = f.data[6] & 2;
    m.leanValid = f.data[6] & 4;
    m.steerValid = f.data[6] & 8;
    m.counter = f.data[7];
    return true;
  }
};

struct Permission {
  bool allowed = false;
  uint8_t note = 0;  // AccessNote
  bool seated = false, leverPark = false, phoneDocked = false, keyAccepted = false, relayFault = false;
  uint8_t counter = 0;

  CanFrame pack() const {
    CanFrame f{kCanPermission, 4, {}};
    f.data[0] = allowed;
    f.data[1] = note;
    f.data[2] = uint8_t(seated | leverPark << 1 | phoneDocked << 2 | keyAccepted << 3 | relayFault << 4);
    f.data[3] = counter;
    return f;
  }
  static bool unpack(const CanFrame& f, Permission& p) {
    if (f.id != kCanPermission || f.len != 4) return false;
    p.allowed = f.data[0] & 1;
    p.note = f.data[1];
    p.seated = f.data[2] & 1;
    p.leverPark = f.data[2] & 2;
    p.phoneDocked = f.data[2] & 4;
    p.keyAccepted = f.data[2] & 8;
    p.relayFault = f.data[2] & 16;
    p.counter = f.data[3];
    return true;
  }
};

struct LookCommand {
  uint8_t pattern = 0;  // 0 wheel, 1 ball, 2 earth grid, 3 user image
  uint8_t red = 60, green = 170, blue = 255;
  uint8_t brightness = 30;  // percent; the sphere still applies its own power limit

  CanFrame pack() const { return {kCanLook, 5, {pattern, red, green, blue, brightness}}; }
  static bool unpack(const CanFrame& f, LookCommand& c) {
    if (f.id != kCanLook || f.len != 5 || f.data[4] > 100) return false;
    c = {f.data[0], f.data[1], f.data[2], f.data[3], f.data[4]};
    return true;
  }
};

struct SphereHealth {
  bool rear = false;
  int8_t temperature = 0;  // degrees Celsius
  uint8_t framesPerSecond = 0;
  uint16_t current = 0;  // mA
  uint16_t voltage = 0;  // mV
  bool overcurrent = false, tooHot = false, motionLost = false;
  uint8_t lostFrames = 0;  // since the last report

  CanFrame pack() const {
    CanFrame f{rear ? kCanHealthRear : kCanHealthFront, 8, {}};
    f.data[0] = uint8_t(temperature);
    f.data[1] = framesPerSecond;
    detail::put16(f, 2, current);
    detail::put16(f, 4, voltage);
    f.data[6] = uint8_t(overcurrent | tooHot << 1 | motionLost << 2);
    f.data[7] = lostFrames;
    return f;
  }
  static bool unpack(const CanFrame& f, SphereHealth& h) {
    if ((f.id != kCanHealthFront && f.id != kCanHealthRear) || f.len != 8) return false;
    h.rear = f.id == kCanHealthRear;
    h.temperature = int8_t(f.data[0]);
    h.framesPerSecond = f.data[1];
    h.current = detail::get16(f, 2);
    h.voltage = detail::get16(f, 4);
    h.overcurrent = f.data[6] & 1;
    h.tooHot = f.data[6] & 2;
    h.motionLost = f.data[6] & 4;
    h.lostFrames = f.data[7];
    return true;
  }
};

}  // namespace orbike
