# SPDX-FileCopyrightText: 2026 Visaroy
# SPDX-License-Identifier: GPL-3.0-only
"""Checks the exported netlist against what the firmware and the safety rules expect.

Usage: kicad-cli sch export netlist --format kicadxml -o netlist.xml kicad/orbike-electronics.kicad_sch
       python3 check_netlist.py netlist.xml
"""
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
nets = {n.get("name"): {(p.get("ref"), p.get("pin")) for p in n.findall("node")} for n in root.iter("net")}
where = {node: name for name, nodes in nets.items() for node in nodes}
errors = 0


def check(ok, message):
    global errors
    if not ok:
        errors += 1
        print("FAIL:", message)


def same(a, b, what):
    check(a in where and where.get(a) == where.get(b), f"{what}: {a} and {b} are not connected")


def refs(name):
    return {r for r, _ in nets[name]}


# ESP32-S3-DevKitC-1 v1.1 headers: GPIO -> pin
J1 = "3V3 3V3 RST 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V G".split()
J3 = "G TX RX 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 G G".split()
gpio = {n: f"{h}.{i+1}" for h, row in ((1, J1), (3, J3)) for i, n in enumerate(row) if n.isdigit()}
LED_GPIO = [4, 5, 6, 7, 15, 16, 17, 18, 8, 9, 10, 11, 12, 13, 14, 21]

for base, side in ((100, "front"), (200, "rear")):
    esp = f"U{base+1}"
    for i, g in enumerate(LED_GPIO):
        buf, bit, pack = f"U{base+3+i//8}", i % 8, f"RN{base+1+i//8}"
        same((esp, gpio[str(g)]), (buf, str(2 + bit)), f"{side} line {i}, GPIO to buffer")
        same((buf, str(18 - bit)), (pack, str(1 + bit)), f"{side} line {i}, buffer to resistor")
        same((pack, str(16 - bit)), (f"J{base+4+i}", "2"), f"{side} line {i}, resistor to connector")
        same((f"J{base+4+i}", "1"), (f"Q{base+1}", "2"), f"{side} line {i}, supply behind the cut-off")
        same((f"J{base+4+i}", "3"), (esp, "1.22"), f"{side} line {i}, ground")
    same((f"U{base+5}", "3"), (f"Q{base+2}", "1"), f"{side} overcurrent alert to the cut-off transistor")

# one CAN bus with four transceivers, terminated at the two spheres
for pin, name in (("7", "CANH"), ("6", "CANL")):
    for u in ("U202", "U302", "U402"):
        same(("U102", pin), (u, pin), name)
check(where[("U102", "7")] != where[("U102", "6")], "CANH and CANL are shorted")
for (u, tx, rx, t) in (("U101", "41", "42", "U102"), ("U201", "41", "42", "U202"), ("U301", "41", "42", "U302")):
    same((u, gpio[tx]), (t, "1"), "CAN TXD")
    same((u, gpio[rx]), (t, "4"), "CAN RXD")
same(("U401", "4.5"), ("U402", "1"), "guard CAN TXD, PA12")
same(("U401", "4.13"), ("U402", "4"), "guard CAN RXD, PA11")

# safety: the enable circuit touches only the relay contact, its fuse and its connector
enable = set().union(*(refs(where[p]) for p in (("J404", "1"), ("J404", "2"), ("K401", "4"))))
check(enable == {"K401", "F401", "J404"}, f"enable circuit reaches other parts: {enable}")
# safety: granting needs two transistors in series
same(("K401", "12"), ("Q401", "3"), "SET coil")
same(("Q401", "2"), ("Q402", "3"), "SET and ARM in series")
check(len(refs(where[("Q401", "2")])) == 2, "the SET and ARM midpoint has other connections")
# safety: the drive side of the isolator is separate from the Orbike side
drive = {where[("U307", p)] for p in "1234"}
orbike = {where[("U307", p)] for p in "5678"}
check(not drive & orbike, "isolator bypassed")
check(set().union(*map(refs, drive)) == {"U307", "J309", "C314"}, "drive side of the isolator reaches other parts")
# safety: no part of the main unit is connected to the relay
relay = set().union(*(refs(where[("K401", p)]) for p in ("12", "7", "4", "5")))
check(not any(r[1:].startswith("3") and len(r) == 4 for r in relay), "main unit reaches the relay")
# spheres stay on separate supplies
check(where[("J104", "1")] != where[("J204", "1")], "LED supplies of the spheres are shorted")

single = [n for n, nodes in nets.items() if len(nodes) == 1 and not n.startswith("unconnected-")]
check(not single, f"nets with one pin only: {single}")
parts = len({r for nodes in nets.values() for r, _ in nodes})
print(f"{parts} parts, {len([n for n in nets if not n.startswith('unconnected-')])} nets:", "all checks passed" if not errors else f"{errors} errors")
sys.exit(bool(errors))
