// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
#include <algorithm>
#include <cstdio>
#include <random>
#include "../core/orbike_access.hpp"
#include "../core/orbike_layout.hpp"
#include "../core/orbike_led.hpp"
using namespace orbike;

static int failed = 0;
#define CHECK(c, ...) do { if (!(c)) { ++failed; std::printf("FAIL %s:%d  ", __FILE__, __LINE__); std::printf(__VA_ARGS__); std::puts(""); } } while (0)
static const float D = kPi / 180.f;

static Vec3 imageVelocityAtBottom(float R, float v, float delta, float phi, bool withLean) {
  // Speed of the image point currently at the bottom of the sphere, by finite difference.
  const float rate = withLean ? rollRate(v, R, delta, phi) : v / (R * std::cos(delta));
  const float h = 1e-3f, a0 = 0.7f;
  const Vec3 q = orientation(delta, phi, a0).mulT({0, 0, -1});
  const Vec3 p = orientation(delta, phi, a0 + rate * h).mul(q), m = orientation(delta, phi, a0 - rate * h).mul(q);
  return {(p.x - m.x) * R / (2*h), (p.y - m.y) * R / (2*h), (p.z - m.z) * R / (2*h)};
}

static void testNoSlip(float R) {
  const float v = 25.f / 3.6f;
  float worst = 0, worstOld = 0;
  for (int d = -22; d <= 22; d += 2) for (int f = -35; f <= 35; f += 5) {
    const float de = d * D, ph = f * D, vf = v / std::cos(de);
    const Vec3 road{-vf * std::cos(de), -vf * std::sin(de), 0};
    auto err = [&](Vec3 s) { return std::hypot(s.x - road.x, s.y - road.y) / vf; };
    worst = std::max(worst, err(imageVelocityAtBottom(R, v, de, ph, true)));
    worstOld = std::max(worstOld, err(imageVelocityAtBottom(R, v, de, ph, false)));
  }
  std::printf("image slip on the road, R %.2f m: %.3f%%  (without lean correction: %.1f%%)\n", R, worst*100, worstOld*100);
  CHECK(worst < 0.005f, "slip %.4f", worst);
}

static void testAxis() {
  float worst = 0;
  for (int d = -22; d <= 22; ++d) for (int f = -35; f <= 35; ++f) for (int a = 0; a < 360; a += 30) {
    const Vec3 got = orientation(d*D, f*D, a*D).mul({0, 1, 0});
    const Vec3 want{-std::sin(d*D)*std::cos(f*D), std::cos(d*D)*std::cos(f*D), std::sin(f*D)};
    worst = std::max(worst, std::hypot(std::hypot(got.x-want.x, got.y-want.y), got.z-want.z));
  }
  CHECK(worst < 1e-4f, "image axis %.5f", worst);
  const Vec3 top = orientation(0, 0, 0.1f).mul({0, 0, 1});
  CHECK(top.x > 0, "rolling the wrong way");
  const Vec3 lean = orientation(0, 0.3f, 0).mul({0, 0, 1});
  CHECK(lean.y < 0, "leaning the wrong way");
}

static void testParkedSteering(const std::vector<Vec3>& leds, const SphereImage& img) {
  // Parked: wheels still, steering alone must change the front sphere image.
  Look look; std::vector<Rgb> a(leds.size()), b(leds.size());
  render(orientation(0, 0, 0.5f), img, look, leds.data(), leds.size(), a.data());
  render(orientation(20*D, 0, 0.5f), img, look, leds.data(), leds.size(), b.data());
  size_t changed = 0;
  for (size_t i = 0; i < a.size(); ++i) changed += std::abs(a[i].g - b[i].g) > 8;
  std::printf("parked, 20 deg steering: %zu%% of LEDs change\n", changed * 100 / a.size());
  CHECK(changed > a.size() / 10, "image ignores steering");
}

static void testPower(const std::vector<Vec3>& leds, const SphereImage& img) {
  std::vector<Rgb> out(leds.size()); Look look; look.maxWatts = 1e9f;
  float w = 0, peak = 0;
  for (int k = 0; k < 120; ++k) {
    const float now = render(orientation(0, 0, k*3*D), img, look, leds.data(), leds.size(), out.data());
    w += now / 120; peak = std::max(peak, now);
  }
  std::printf("power: wheel pattern %.0f W per sphere, peak %.1f W (30%% brightness), unlimited full white %.0f W\n", w, peak, leds.size()*look.wattsPerLed);
  // If the normal pattern reached the limit, brightness would pump while rolling.
  CHECK(peak < Look{}.maxWatts, "wheel pattern hits the power limit: %.1f W", peak);
  SphereImage white; white.paint([](Vec3) { return Rgb{255,255,255}; });
  look = Look{}; look.brightness = 1.f;
  render(orientation(0,0,0), white, look, leds.data(), leds.size(), out.data());
  uint32_t s = 0; for (Rgb c : out) s += c.r + c.g + c.b;
  const float real = s / 765.f * look.wattsPerLed;
  CHECK(real <= look.maxWatts, "power limit exceeded: %.1f W", real);
}

static float angle(Vec3 a, Vec3 b) {
  const float c = a.x*b.x + a.y*b.y + a.z*b.z;
  return std::acos(std::min(1.f, std::max(-1.f, c))) / D;
}

// The hub must follow the axle: its centre, from lit LEDs, is compared with the true axle.
static void testHubFollowsAxle(const char* name, const std::vector<Vec3>& leds, bool steers) {
  auto lit = [&](const Mat3& o, float side) {
    std::vector<char> on(leds.size());
    for (size_t i = 0; i < leds.size(); ++i) on[i] = o.mulT(leds[i]).y * side > 0.95f;
    return on; };
  float worst = 0; size_t fewest = 9999;
  const int dm = steers ? 22 : 0;
  for (int d = -dm; d <= dm; d += 2) for (int f = -35; f <= 35; f += 5) for (float side : {1.f, -1.f}) {
    const Mat3 o = orientation(d*D, f*D, 1.f);
    const auto on = lit(o, side);
    Vec3 c{0, 0, 0}; size_t n = 0;
    for (size_t i = 0; i < on.size(); ++i) if (on[i]) { c = {c.x+leds[i].x, c.y+leds[i].y, c.z+leds[i].z}; ++n; }
    fewest = std::min(fewest, n);
    if (n) worst = std::max(worst, angle(unit(c), o.mul({0, side, 0})));
  }
  const auto base = lit(orientation(0, 0, 1.f), 1.f), lean = lit(orientation(0, 20*D, 1.f), 1.f);
  size_t was = 0, stay = 0;
  for (size_t i = 0; i < base.size(); ++i) { was += base[i]; stay += base[i] && lean[i]; }
  std::printf("%s, hub: centre error up to %.1f deg, at least %zu LEDs; at 20 deg lean %zu%% of the old LEDs go dark\n",
              name, worst, fewest, 100 - stay * 100 / was);
  CHECK(worst < 4.f, "hub is off the axle by %.1f deg", worst);
  CHECK(fewest >= 30, "hub disappears, %zu LEDs left", fewest);
}

static void testLines(const char* name, const char* path, const std::vector<Vec3>& leds) {
  FILE* f = std::fopen(path, "r"); CHECK(f, "missing file %s", path); if (!f) return;
  char row[160]; int line, pos, id, prevLine = -1, prevPos = 0, longest = 0; Vec3 p, prev{0,0,0}; float hop = 0;
  std::vector<char> seen(leds.size()); size_t n = 0; bool order = true;
  while (std::fgets(row, sizeof row, f)) {
    if (std::sscanf(row, "%d,%d,%d,%f,%f,%f", &line, &pos, &id, &p.x, &p.y, &p.z) != 6) continue;
    if (id < 0 || size_t(id) >= leds.size() || seen[id]) { order = false; continue; }
    seen[id] = 1; ++n;
    if (line == prevLine) { order &= pos == prevPos + 1; hop = std::max(hop, std::hypot(std::hypot(p.x-prev.x, p.y-prev.y), p.z-prev.z)); }
    else order &= line == prevLine + 1 && pos == 0;
    prevLine = line; prevPos = pos; prev = p; longest = std::max(longest, pos + 1);
  }
  std::fclose(f);
  std::printf("%s: %d lines, longest %d LEDs (%.2f ms per frame), longest hop %.0f mm\n",
              name, prevLine + 1, longest, longest * 0.03f + 0.3f, hop * 1000);
  CHECK(order && n == leds.size(), "lines do not cover every LED exactly once");
  CHECK(prevLine + 1 == kLines && longest <= kMaxPerLine && hop <= 0.050f, "lines exceed the limits");
}

static void testAccess() {
  const float dt = 0.01f; AccessInput in; Access a(false);
  auto run = [&](float s) { for (int i = 0; i < int(s/dt); ++i) a.step(in, dt); return a.state() == AccessState::Allowed; };
  CHECK(!run(2), "permission with nothing met");
  in.phoneDocked = in.keyAccepted = true; CHECK(!run(2), "permission without a rider");
  in.seated = true; in.keyAccepted = false; CHECK(!run(2), "permission without a key");
  in.keyAccepted = true; CHECK(run(1), "no permission although all conditions are met");
  in.leverPark = false; in.speed = 6; run(5);
  in.phoneDocked = in.keyAccepted = false; CHECK(run(600), "phone lost while riding, permission withdrawn");
  CHECK(a.note() == AccessNote::PhoneGone, "missing phone warning");
  in.speed = 0; CHECK(run(300), "red light, lever not in P: permission must stay");
  in.speed = 6; Access reboot(true); CHECK(reboot.step(in, dt) == AccessState::Allowed, "restart while riding withdrew permission");
  in.speedValid = false; in.speed = 0; in.leverPark = true; CHECK(run(60), "speed sensor failure withdrew permission");
  in.speedValid = true; CHECK(!run(6), "should lock once parked without the phone");

  // Random inputs: permission may change only when stopped with the lever in P.
  std::mt19937 g(1); std::uniform_real_distribution<float> u(0, 1);
  Access f(false); AccessInput r; long flips = 0, bad = 0;
  for (long i = 0; i < 5000000; ++i) {
    if (u(g) < .01f) r.speed = u(g) < .6f ? 0 : u(g) * 7; if (u(g) < .003f) r.speedValid = u(g) < .9f;
    if (u(g) < .01f) r.seated = u(g) < .7f; if (u(g) < .01f) r.leverPark = u(g) < .7f;
    if (u(g) < .01f) r.phoneDocked = u(g) < .7f; if (u(g) < .01f) r.keyAccepted = u(g) < .7f;
    if (u(g) < .003f) r.endRequested = u(g) < .2f;
    const auto before = f.state(); f.step(r, 0.05f);
    if (f.state() != before) { ++flips;
      const bool safe = r.speedValid && r.speed < 0.3f && r.leverPark;
      const bool ok = f.state() == AccessState::Parked || (r.seated && r.phoneDocked && r.keyAccepted);
      bad += !(safe && ok); } }
  std::printf("access: 5M random steps, %ld permission changes, %ld illegal\n", flips, bad);
  CHECK(bad == 0 && flips > 1000, "illegal changes: %ld of %ld", bad, flips);
}

int main() {
  SphereImage img;
  img.paint([](Vec3 q) { return wheelColor(q, {60, 170, 255}); });
  struct Dome { const char* name; const char* csv; const char* lines; float radius; bool steers; };
  const Dome domes[] = {{"v6 front", "data/v6/front.csv", "data/v6/front_lines.csv", kFrontRadius, true},
                        {"v6 rear", "data/v6/rear.csv", "data/v6/rear_lines.csv", kRearRadius, false},
                        {"v5 front", "data/v5/front.csv", "data/v5/front_lines.csv", kFrontRadius, true},
                        {"v5 rear", "data/v5/rear.csv", "data/v5/rear_lines.csv", kRearRadius, false}};
  testAxis();
  std::vector<Vec3> leds;
  for (const Dome& d : domes) {
    std::vector<Vec3> pos = loadCsv(d.csv);
    CHECK(!pos.empty() && pos.size() <= size_t(kLines * kMaxPerLine), "%s: %zu LEDs", d.csv, pos.size());
    if (pos.empty()) continue;
    std::printf("-- %s: %zu LEDs\n", d.name, pos.size());
    leds.clear(); for (Vec3 p : pos) leds.push_back(unit(p));
    testNoSlip(d.radius);
    if (d.steers) testParkedSteering(leds, img);
    testHubFollowsAxle(d.name, leds, d.steers);
    testPower(leds, img);
    testLines(d.name, d.lines, pos);
  }
  std::printf("-- access\n");
  testAccess();
  std::puts(failed ? "FAILURES" : "All tests passed");
  return failed != 0;
}
