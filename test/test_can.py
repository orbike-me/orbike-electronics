# SPDX-FileCopyrightText: 2026 Visaroy
# SPDX-License-Identifier: GPL-3.0-only
"""Compares the C++ frames with protocol/orbike.dbc and estimates the bus load.

Usage, from the project root (needs: pip install cantools):
  ctest --test-dir build -R can, or: build/can_vectors | python3 test/test_can.py
"""
import math
import sys

import cantools

db = cantools.database.load_file("protocol/orbike.dbc")
count = 0
for line in sys.stdin:
    name, fields, frame_id, data = line.strip().split(";")
    message = db.get_message_by_name(name)
    assert message.frame_id == int(frame_id), line
    decoded = message.decode(bytes.fromhex(data))
    expected = dict(f.split("=") for f in fields.split(","))
    assert set(expected) == set(decoded), line
    for key, value in expected.items():
        assert math.isclose(decoded[key], float(value), abs_tol=6e-3), (key, decoded[key], value, line)
    count += 1
assert count == 8000, count
print(f"{count} frames match the DBC file")


def bits(length):
    """Longest classic CAN frame with an 11-bit identifier: worst-case stuffing and the gap after it."""
    return 47 + 8 * length + (34 + 8 * length - 1) // 4


BITRATE = 500_000
rates = {"Motion": 200, "Permission": 10, "Look": 1, "HealthFront": 1, "HealthRear": 1}
load = sum(bits(db.get_message_by_name(n).length) * r for n, r in rates.items()) / BITRATE
print(f"bus load while riding: {100 * load:.1f}%, one motion frame takes {1000 * bits(8) / BITRATE:.2f} ms")
image = 128 * 128 * 3
frames = math.ceil(image / 7)
print(f"user image 128x128: {frames} frames, {frames * bits(8) / BITRATE:.1f} s at full speed, {frames * bits(8) / (0.3 * BITRATE):.1f} s at 30% of the bus")
assert load < 0.1
