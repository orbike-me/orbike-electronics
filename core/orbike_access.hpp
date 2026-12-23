// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
// Orbike: ride permission. The only output is one permission bit, held in a latching relay.
// Permission drives the assist "enable" input and releases the parking lever latch.
// This module knows nothing about brakes, steering or motor power and cannot affect them.
#pragma once
#include <cstdint>

namespace orbike {

struct AccessInput {
  float speed = 0.f;       // m/s, from its own wheel sensor
  bool speedValid = true;  // false when the sensor does not respond
  bool seated = false;     // rider on the seat
  bool leverPark = true;   // parking lever in P
  bool phoneDocked = false;
  bool keyAccepted = false;  // valid phone signature or backup key
  bool endRequested = false; // "End ride" in the app or on the cockpit
};

enum class AccessState : uint8_t { Parked, Allowed };
enum class AccessNote : uint8_t { None, SitDown, PlacePhone, Verifying, PhoneGone, SpeedSensorFault };

class Access {
 public:
  // latched: relay state read at start-up, also after a power loss while riding.
  explicit Access(bool latched) : state_(latched ? AccessState::Allowed : AccessState::Parked) {}

  AccessState step(const AccessInput& in, float dt) {
    const bool still = in.speedValid && in.speed < 0.3f;
    const bool parked = still && in.leverPark;
    parkedFor_ = parked ? parkedFor_ + dt : 0.f;
    note_ = !in.speedValid ? AccessNote::SpeedSensorFault : AccessNote::None;

    if (state_ == AccessState::Parked) {
      if (!in.seated) note_ = AccessNote::SitDown;
      else if (!in.phoneDocked) note_ = AccessNote::PlacePhone;
      else if (!in.keyAccepted) note_ = AccessNote::Verifying;
      else if (parkedFor_ >= kSettle && !in.endRequested) state_ = AccessState::Allowed;
    } else {
      if (!in.phoneDocked && note_ == AccessNote::None) note_ = AccessNote::PhoneGone;
      const bool leaving = in.endRequested || !in.seated || !in.phoneDocked;
      leavingFor_ = (parked && leaving) ? leavingFor_ + dt : 0.f;
      if (leavingFor_ >= (in.endRequested ? kSettle : kLeave)) {
        state_ = AccessState::Parked;
        leavingFor_ = 0.f;
        parkedFor_ = 0.f;
      }
    }
    return state_;
  }
  AccessState state() const { return state_; }
  AccessNote note() const { return note_; }

  static constexpr float kSettle = 0.5f;  // s
  static constexpr float kLeave = 5.0f;   // s

 private:
  AccessState state_;
  AccessNote note_ = AccessNote::None;
  float parkedFor_ = 0.f;
  float leavingFor_ = 0.f;
};

}  // namespace orbike
