// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
// Splits a sphere's LEDs into 16 strings: one route through all LEDs, with no hop longer than
// the wire between LEDs, cut into equal parts.
// Usage: lines input.csv output.csv [longest_hop_mm]
#include <algorithm>
#include <cstdlib>
#include <numeric>
#include <random>
#include "../core/orbike_layout.hpp"
using namespace orbike;

int main(int argc, char** argv) {
  if (argc < 3) return 2;
  const auto p = loadCsv(argv[1]);
  const float limit = (argc > 3 ? std::atof(argv[3]) : 45.f) / 1000.f;
  const int n = int(p.size());
  if (!n || n > kLines * kMaxPerLine) { std::fprintf(stderr, "bad LED count: %d\n", n); return 1; }
  auto dist = [&](int a, int b) { return std::hypot(std::hypot(p[a].x-p[b].x, p[a].y-p[b].y), p[a].z-p[b].z); };
  auto cost = [&](int a, int b) { const float d = dist(a, b); return d <= limit ? d : d + 20.f * (d - limit) + 0.5f; };

  // Start: bands around the axle, alternating forwards and backwards.
  std::vector<int> t(n); std::iota(t.begin(), t.end(), 0);
  auto band = [&](int i) { return int(std::floor((unit(p[i]).y + 1.f) * 12.f)); };
  std::sort(t.begin(), t.end(), [&](int a, int b) {
    const int A = band(a), B = band(b); if (A != B) return A < B;
    const float x = std::atan2(p[a].x, p[a].z), y = std::atan2(p[b].x, p[b].z); return A % 2 ? x > y : x < y; });

  std::vector<std::vector<int>> nb(n);
  for (int i = 0; i < n; ++i) {
    std::vector<int> o(n); std::iota(o.begin(), o.end(), 0);
    std::partial_sort(o.begin(), o.begin() + 11, o.end(), [&](int a, int b) { return dist(i, a) < dist(i, b); });
    nb[i].assign(o.begin() + 1, o.begin() + 11);
  }
  std::vector<int> at(n), best = t;
  auto total = [&](const std::vector<int>& r) { float s = 0; for (int i = 1; i < n; ++i) s += cost(r[i-1], r[i]); return s; };
  auto improve = [&] {
    for (bool go = true; go;) { go = false;
      for (int i = 0; i < n; ++i) at[t[i]] = i;
      for (int c = 0; c < n; ++c) for (int m : nb[c]) {
        // 2-opt: join c to m by reversing the segment between them.
        int i = at[c], j = at[m]; if (i > j) std::swap(i, j);
        if (j - i < 2) continue;
        const float d1 = cost(t[i], t[i+1]) + (j + 1 < n ? cost(t[j], t[j+1]) : 0) - cost(t[i], t[j]) - (j + 1 < n ? cost(t[i+1], t[j+1]) : 0);
        const float d2 = (i > 0 ? cost(t[i-1], t[i]) : 0) + cost(t[j-1], t[j]) - cost(t[i], t[j]) - (i > 0 ? cost(t[i-1], t[j-1]) : 0);
        if (std::max(d1, d2) < 1e-6f) continue;
        const int a = d1 >= d2 ? i + 1 : i, b = d1 >= d2 ? j : j - 1;
        std::reverse(t.begin() + a, t.begin() + b + 1);
        for (int k = a; k <= b; ++k) at[t[k]] = k;
        go = true;
      } } };
  improve(); best = t; float bestCost = total(t);
  std::mt19937 g(1);
  for (int k = 0; k < 400; ++k) {  // swap two adjacent segments and improve again
    t = best;
    const int a = 1 + int(g() % (n - 120)), b = a + 1 + int(g() % 50), c = b + 1 + int(g() % 50);
    std::rotate(t.begin() + a, t.begin() + b, t.begin() + c);
    improve();
    const float s = total(t); if (s < bestCost) { bestCost = s; best = t; }
  }

  FILE* f = std::fopen(argv[2], "w"); if (!f) return 1;
  std::fprintf(f, "line,position,id,x,y,z\n");
  float wire = 0, hop = 0;
  for (int l = 0; l < kLines; ++l) {
    const int from = l * n / kLines, to = (l + 1) * n / kLines;
    for (int i = from; i < to; ++i) {
      std::fprintf(f, "%d,%d,%d,%.5f,%.5f,%.5f\n", l, i - from, best[i], p[best[i]].x, p[best[i]].y, p[best[i]].z);
      if (i > from) { wire += dist(best[i-1], best[i]); hop = std::max(hop, dist(best[i-1], best[i])); }
    }
  }
  std::fclose(f);
  std::printf("%s: %d LEDs, route %.1f m, longest hop %.0f mm\n", argv[1], n, wire, hop * 1000);
  return 0;
}
