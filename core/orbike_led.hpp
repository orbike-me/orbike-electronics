// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
// Orbike: LED image on a fixed sphere that imitates a rolling, steered and leaning wheel.
// No hardware dependencies: the same file builds on a PC (tests) and on the ESP32-S3.
//
// Chassis frame: x forward, y left, z up (right-handed), SI units, angles in radians.
//   delta > 0  steering left (actual wheel angle, always 0 for the rear sphere)
//   phi   > 0  rider leans right, measured relative to the chassis
//   alpha > 0  rolling forward
// Image orientation: O = Rz(delta) * Rx(phi) * Ry(alpha). LED p shows the image at O^T * p.
#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace orbike {

constexpr float kPi = 3.14159265358979f;

struct Vec3 { float x, y, z; };
struct Rgb { uint8_t r, g, b; };

struct Mat3 {
  float m[3][3];
  Vec3 mul(Vec3 p) const {
    return {m[0][0]*p.x + m[0][1]*p.y + m[0][2]*p.z,
            m[1][0]*p.x + m[1][1]*p.y + m[1][2]*p.z,
            m[2][0]*p.x + m[2][1]*p.y + m[2][2]*p.z};
  }
  // Multiply by the transpose, i.e. the inverse rotation.
  Vec3 mulT(Vec3 p) const {
    return {m[0][0]*p.x + m[1][0]*p.y + m[2][0]*p.z,
            m[0][1]*p.x + m[1][1]*p.y + m[2][1]*p.z,
            m[0][2]*p.x + m[1][2]*p.y + m[2][2]*p.z};
  }
};

inline Mat3 orientation(float delta, float phi, float alpha) {
  const float cd = std::cos(delta), sd = std::sin(delta);
  const float cp = std::cos(phi),   sp = std::sin(phi);
  const float ca = std::cos(alpha), sa = std::sin(alpha);
  return {{{cd*ca - sd*sp*sa, -sd*cp, cd*sa + sd*sp*ca},
           {sd*ca + cd*sp*sa,  cd*cp, sd*sa - cd*sp*ca},
           {-cp*sa,            sp,    cp*ca}}};
}

// Angular speed of the image. Dividing by cos(phi) removes slip at the contact point when leaning;
// dividing by cos(delta) accounts for the longer arc of the front axle.
inline float rollRate(float v, float radius, float delta, float phi) {
  return v / (radius * std::cos(phi) * std::cos(delta));
}

// Integrates the rolling angle and leads it by the latency of the LED path.
class Roller {
 public:
  explicit Roller(float radius) : radius_(radius) {}
  void step(float v, float delta, float phi, float dt) {
    rate_ = rollRate(v, radius_, delta, phi);
    alpha_ = std::fmod(alpha_ + double(rate_) * dt, 2.0 * 3.14159265358979323846);
  }
  float alpha(float latency = 0.f) const { return float(alpha_ + double(rate_) * latency); }

 private:
  float radius_;
  float rate_ = 0.f;
  double alpha_ = 0.0;
};

// Full-sphere image in octahedral mapping: no trigonometry per LED and no poles.
// 128 x 128 cells are about 11 mm each on a 0.8 m sphere.
class SphereImage {
 public:
  static constexpr int kSize = 128;
  SphereImage() : px_(kSize * kSize, Rgb{0, 0, 0}) {}

  template <class F> void paint(F colorAt) {
    for (int j = 0; j < kSize; ++j)
      for (int i = 0; i < kSize; ++i) px_[j * kSize + i] = colorAt(direction(i, j));
  }

  Rgb sample(Vec3 q) const {
    const float inv = 1.f / (std::fabs(q.x) + std::fabs(q.y) + std::fabs(q.z));
    float u = q.x * inv, v = q.y * inv;
    if (q.z < 0.f) {
      const float fu = (1.f - std::fabs(v)) * (u < 0.f ? -1.f : 1.f);
      v = (1.f - std::fabs(u)) * (v < 0.f ? -1.f : 1.f);
      u = fu;
    }
    return px_[index(v) * kSize + index(u)];
  }

 private:
  static int index(float t) {
    const int i = int((t * 0.5f + 0.5f) * kSize);
    return i < 0 ? 0 : (i >= kSize ? kSize - 1 : i);
  }
  static Vec3 direction(int i, int j) {
    float u = (i + 0.5f) / kSize * 2.f - 1.f, v = (j + 0.5f) / kSize * 2.f - 1.f;
    const float z = 1.f - std::fabs(u) - std::fabs(v);
    if (z < 0.f) {
      const float fu = (1.f - std::fabs(v)) * (u < 0.f ? -1.f : 1.f);
      v = (1.f - std::fabs(u)) * (v < 0.f ? -1.f : 1.f);
      u = fu;
    }
    const float n = 1.f / std::sqrt(u*u + v*v + z*z);
    return {u * n, v * n, z * n};
  }
  std::vector<Rgb> px_;
};

inline float smooth(float lo, float hi, float x) {
  float t = (x - lo) / (hi - lo);
  t = t < 0.f ? 0.f : (t > 1.f ? 1.f : t);
  return t * t * (3.f - 2.f * t);
}

// Wheel pattern: tread with three tails, a glowing rim and three curved spokes. The axle is y.
inline float wheelIntensity(Vec3 q) {
  const float lat = std::fabs(q.y);                      // 0 on the tread, 1 on the axle
  const float ang = std::atan2(q.x, q.z);
  const float third = 2.f * kPi / 3.f;
  auto sector = [&](float a) { a = std::fmod(a, third); return a < 0.f ? a + third : a; };
  const float tail = sector(ang) / third;                // tail fades backwards
  const float tread = (1.f - smooth(0.30f, 0.40f, lat)) * tail * tail;
  const float rim = smooth(0.46f, 0.52f, lat) * (1.f - smooth(0.60f, 0.66f, lat));
  const float spokeAt = std::fabs(sector(ang + 1.2f * lat) - third / 2.f) * std::sqrt(1.f - lat*lat);
  const float spoke = smooth(0.60f, 0.66f, lat) * (1.f - smooth(0.10f, 0.18f, spokeAt));
  const float s = tread + rim + spoke;
  return s > 1.f ? 1.f : s;
}

// Wheel from the v5 and v6 models: white hub and rim, blue tails and spokes. The hub is part of the
// image, so it moves with the axle.
inline Rgb wheelColor(Vec3 q, Rgb accent) {
  const float lat = std::fabs(q.y);
  const float hub = smooth(0.935f, 0.955f, lat);
  const float rim = smooth(0.46f, 0.52f, lat) * (1.f - smooth(0.60f, 0.66f, lat));
  const float white = hub > rim ? hub : rim;
  const float blue = wheelIntensity(q) * (1.f - white);
  auto mix = [&](uint8_t c) { return uint8_t(255.f * white + float(c) * blue); };
  return {mix(accent.r), mix(accent.g), mix(accent.b)};
}

struct Look {
  float brightness = 0.3f;   // 0..1
  float brake = 0.f;         // 0..1, fade to red (rear sphere only)
  float maxWatts = 40.f;     // hard power limit per sphere
  float wattsPerLed = 0.18f; // full white, to be measured on purchased LEDs
};

// Computes all LED colours. Returns the power draw after limiting.
inline float render(const Mat3& o, const SphereImage& img, const Look& look,
                    const Vec3* dir, size_t n, Rgb* out) {
  uint32_t sum = 0;
  const uint32_t gain = uint32_t(look.brightness * 256.f);
  const uint32_t brake = uint32_t(look.brake * 256.f);
  for (size_t i = 0; i < n; ++i) {
    const Rgb c = img.sample(o.mulT(dir[i]));
    uint32_t r = c.r, g = c.g, b = c.b;
    const uint32_t top = r > g ? (r > b ? r : b) : (g > b ? g : b);
    r = (r * (256 - brake) + top * brake) >> 8;
    g = (g * (256 - brake)) >> 8;
    b = (b * (256 - brake)) >> 8;
    out[i] = {uint8_t(r * gain >> 8), uint8_t(g * gain >> 8), uint8_t(b * gain >> 8)};
    sum += out[i].r + out[i].g + out[i].b;
  }
  float watts = float(sum) / (3.f * 255.f) * look.wattsPerLed;
  if (watts > look.maxWatts) {
    const uint32_t k = uint32_t(look.maxWatts / watts * 256.f);
    for (size_t i = 0; i < n; ++i)
      out[i] = {uint8_t(out[i].r * k >> 8), uint8_t(out[i].g * k >> 8), uint8_t(out[i].b * k >> 8)};
    watts = look.maxWatts;
  }
  return watts;
}

}  // namespace orbike
