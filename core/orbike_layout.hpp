// SPDX-FileCopyrightText: 2026 Visaroy
// SPDX-License-Identifier: GPL-3.0-only
// Orbike: LED positions from the model (CSV: id,x,y,z in metres from the sphere centre) and a
// geodesic grid. The v5 and v6 housings are flattened at the sides, so the image uses the direction p/|p|
// and the rolling speed uses the constant sphere radius R.
#pragma once
#include <cmath>
#include <cstdio>
#include <vector>
#include "orbike_led.hpp"

namespace orbike {

constexpr float kFrontRadius = 0.41f;  // v5 and v6
constexpr float kRearRadius = 0.42f;   // v5 and v6
constexpr int kLines = 16;
constexpr int kMaxPerLine = 128;

inline Vec3 unit(Vec3 p) {
  const float n = 1.f / std::sqrt(p.x*p.x + p.y*p.y + p.z*p.z);
  return {p.x*n, p.y*n, p.z*n};
}

inline std::vector<Vec3> loadCsv(const char* path) {
  std::vector<Vec3> out;
  FILE* f = std::fopen(path, "r");
  if (!f) return out;
  char line[128];
  int id; Vec3 p;
  while (std::fgets(line, sizeof line, f))
    if (std::sscanf(line, "%d,%f,%f,%f", &id, &p.x, &p.y, &p.z) == 4) out.push_back(p);
  std::fclose(f);
  return out;
}

inline std::vector<Vec3> geodesic(int nu) {
  const float t = (1.f + std::sqrt(5.f)) / 2.f;
  const Vec3 v[12] = {{-1,t,0},{1,t,0},{-1,-t,0},{1,-t,0},{0,-1,t},{0,1,t},
                      {0,-1,-t},{0,1,-t},{t,0,-1},{t,0,1},{-t,0,-1},{-t,0,1}};
  const int f[20][3] = {{0,11,5},{0,5,1},{0,1,7},{0,7,10},{0,10,11},{1,5,9},{5,11,4},{11,10,2},
                        {10,7,6},{7,1,8},{3,9,4},{3,4,2},{3,2,6},{3,6,8},{3,8,9},{4,9,5},
                        {2,4,11},{6,2,10},{8,6,7},{9,8,1}};
  std::vector<Vec3> out;
  for (const auto& tri : f)
    for (int i = 0; i <= nu; ++i)
      for (int j = 0; j <= nu - i; ++j) {
        const float a = float(i) / nu, b = float(j) / nu, c = 1.f - a - b;
        Vec3 p{a*v[tri[0]].x + b*v[tri[1]].x + c*v[tri[2]].x,
               a*v[tri[0]].y + b*v[tri[1]].y + c*v[tri[2]].y,
               a*v[tri[0]].z + b*v[tri[1]].z + c*v[tri[2]].z};
        const float n = 1.f / std::sqrt(p.x*p.x + p.y*p.y + p.z*p.z);
        p = {p.x*n, p.y*n, p.z*n};
        bool dup = false;
        for (const Vec3& q : out)
          if (std::fabs(q.x-p.x) + std::fabs(q.y-p.y) + std::fabs(q.z-p.z) < 1e-4f) { dup = true; break; }
        if (!dup) out.push_back(p);
      }
  return out;
}

}  // namespace orbike
