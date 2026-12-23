// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
// Prints encoded frames as "message;field=value,...;hex" for test/test_can.py.
#include <cstdio>
#include "../core/orbike_can.hpp"
using namespace orbike;

static void print(const char* name, const char* fields, const CanFrame& f) {
  std::printf("%s;%s;%d;", name, fields, f.id);
  for (int i = 0; i < f.len; ++i) std::printf("%02x", f.data[i]);
  std::printf("\n");
}

int main() {
  char b[256];
  int bad = 0;
  for (int k = 0; k < 2000; ++k) {
    Motion m;
    m.speed = (k * 7) % 12000 * 0.001f; m.lean = ((k * 37) % 7001 - 3500) * 0.01f; m.steer = ((k * 23) % 4401 - 2200) * 0.01f;
    m.brake = k & 1; m.speedValid = k & 2; m.leanValid = k & 4; m.steerValid = k & 8; m.counter = uint8_t(k);
    std::snprintf(b, sizeof b, "Speed=%.3f,Lean=%.2f,Steer=%.2f,Brake=%d,SpeedValid=%d,LeanValid=%d,SteerValid=%d,Counter=%d", m.speed,
                  m.lean, m.steer, m.brake, m.speedValid, m.leanValid, m.steerValid, m.counter);
    print("Motion", b, m.pack());
    Motion n;
    bad += !Motion::unpack(m.pack(), n) || std::abs(n.speed - m.speed) > 6e-4f || std::abs(n.lean - m.lean) > 6e-3f ||
           std::abs(n.steer - m.steer) > 6e-3f || n.brake != m.brake || n.steerValid != m.steerValid || n.counter != m.counter;

    Permission p;
    p.allowed = k & 1; p.note = k % 6; p.seated = k & 2; p.leverPark = k & 4; p.phoneDocked = k & 8; p.keyAccepted = k & 16; p.relayFault = k & 32;
    p.counter = uint8_t(k);
    std::snprintf(b, sizeof b, "Allowed=%d,Note=%d,Seated=%d,LeverPark=%d,PhoneDocked=%d,KeyAccepted=%d,RelayFault=%d,Counter=%d", p.allowed, p.note,
                  p.seated, p.leverPark, p.phoneDocked, p.keyAccepted, p.relayFault, p.counter);
    print("Permission", b, p.pack());
    Permission r;
    bad += !Permission::unpack(p.pack(), r) || r.allowed != p.allowed || r.note != p.note || r.relayFault != p.relayFault || r.seated != p.seated;

    LookCommand c{uint8_t(k % 4), uint8_t(k), uint8_t(k * 3), uint8_t(k * 5), uint8_t(k % 101)};
    std::snprintf(b, sizeof b, "Pattern=%d,Red=%d,Green=%d,Blue=%d,Brightness=%d", c.pattern, c.red, c.green, c.blue, c.brightness);
    print("Look", b, c.pack());

    SphereHealth h;
    h.rear = k & 1; h.temperature = int8_t(k % 140 - 40); h.framesPerSecond = uint8_t(k); h.current = uint16_t(k * 5); h.voltage = uint16_t(9000 + k * 3);
    h.overcurrent = k & 2; h.tooHot = k & 4; h.motionLost = k & 8; h.lostFrames = uint8_t(k * 7);
    std::snprintf(b, sizeof b, "Temperature=%d,FramesPerSecond=%d,Current=%.3f,Voltage=%.3f,Overcurrent=%d,TooHot=%d,MotionLost=%d,LostFrames=%d",
                  h.temperature, h.framesPerSecond, h.current / 1000., h.voltage / 1000., h.overcurrent, h.tooHot, h.motionLost, h.lostFrames);
    print(h.rear ? "HealthRear" : "HealthFront", b, h.pack());
    SphereHealth g;
    bad += !SphereHealth::unpack(h.pack(), g) || g.temperature != h.temperature || g.voltage != h.voltage || g.lostFrames != h.lostFrames;
  }
  // wrong length and out-of-range brightness must be rejected
  Motion m; Permission p; LookCommand c;
  CanFrame f = m.pack(); f.len = 7; bad += Motion::unpack(f, m);
  bad += Permission::unpack(m.pack(), p);
  f = LookCommand{}.pack(); f.data[4] = 101; bad += LookCommand::unpack(f, c);
  std::fprintf(stderr, "%d round-trip errors\n", bad);
  return bad != 0;
}
