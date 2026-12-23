# SPDX-FileCopyrightText: 2026 Visaroy
# SPDX-License-Identifier: GPL-3.0-only
"""Writes the LED positions and wiring lines of one model into app/index.html.

Usage, from the project root: python3 tools/embed_app.py data/v6
"""
import csv
import re
import sys
from pathlib import Path

app = Path("app/index.html")
html = app.read_text(encoding="utf-8")
strings = []
for name in ("front_lines.csv", "rear_lines.csv"):
    with open(Path(sys.argv[1]) / name, newline="") as f:
        rows = list(csv.DictReader(f))
    strings.append(",".join(
        f"{round(float(r['x'])*1000)},{round(float(r['y'])*1000)},{round(float(r['z'])*1000)},{r['line']}"
        for r in rows))
    print(name, len(rows), "LEDs")

parts = iter(strings)
html, count = re.subn(r"d:'[-\d,]+'", lambda _: f"d:'{next(parts)}'", html)
if count != 2:
    sys.exit(f"expected 2 data strings in {app}, found {count}")
app.write_text(html, encoding="utf-8")
