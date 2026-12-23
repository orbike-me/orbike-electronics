# SPDX-FileCopyrightText: 2026 Visaroy
# SPDX-License-Identifier: GPL-3.0-only
"""Generates the Orbike KiCad 10 schematics (kicad/orbike-electronics.kicad_*).

Usage: python3 generate.py <KiCad symbols folder>

Every part is placed with short wire stubs and net labels, so the nets are defined by the names
below. Check the result with: kicad-cli sch erc kicad/orbike-electronics.kicad_sch
"""
import json
import re
import sys
import uuid
from pathlib import Path

LIBS = Path(sys.argv[1])
OUT = Path(__file__).parent / "kicad"
PROJECT = "orbike-electronics"
NS = uuid.UUID("5b1c0f0e-0000-4000-8000-0b1ce0b1ce00")
G = 2.54


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


# ---------------------------------------------------------------- s-expressions
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+')


def parse(text):
    stack = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(tok)
    return stack[0][0]


def dump(node, depth=0):
    if isinstance(node, str):
        return node
    flat = "(" + " ".join(dump(n) for n in node) + ")"
    if len(flat) < 110:
        return flat
    pad = "\n" + "\t" * (depth + 1)
    return "(" + dump(node[0]) + "".join(
        (pad if isinstance(n, list) else " ") + dump(n, depth + 1) for n in node[1:]) + ")"


def q(text):
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"') + '"'


def kids(node, name):
    return [n for n in node if isinstance(n, list) and n and n[0] == name]


# ---------------------------------------------------------------- symbol library
_libs = {}


def library(name):
    if name not in _libs:
        _libs[name] = {s[1].strip('"'): s for s in kids(parse((LIBS / f"{name}.kicad_sym").read_text()), "symbol")}
    return _libs[name]


def lib_symbol(lib_id):
    if lib_id in CUSTOM:
        return CUSTOM[lib_id]
    lib, name = lib_id.split(":")
    sym = json.loads(json.dumps(library(lib)[name]))
    ext = kids(sym, "extends")
    if ext:
        base_name = ext[0][1].strip('"')
        base = json.loads(json.dumps(library(lib)[base_name]))
        own = {p[1]: p for p in kids(sym, "property")}
        base = [own.pop(n[1], n) if isinstance(n, list) and n[0] == "property" else n for n in base]
        base += list(own.values())
        for unit in kids(base, "symbol"):
            unit[1] = unit[1].replace(base_name, name, 1)
        sym = base
    sym[1] = q(lib_id)
    return sym


def box_symbol(lib_id, ref, left, right, width=30.48, note=""):
    """Rectangular module symbol. Pins are (number, name, type)."""
    name = lib_id.split(":")[1]
    rows = max(len(left), len(right))
    top = round((rows - 1) / 2) * G
    hide = ["effects", ["font", ["size", "1.27", "1.27"]], ["hide", "yes"]]
    show = ["effects", ["font", ["size", "1.27", "1.27"]]]
    half = width / 2
    body = ["symbol", q(name + "_0_1"), ["rectangle", ["start", f"{-half:g}", f"{top + G:g}"],
            ["end", f"{half:g}", f"{top - rows * G:g}"], ["stroke", ["width", "0.254"], ["type", "default"]],
            ["fill", ["type", "background"]]]]
    pins = ["symbol", q(name + "_1_1")]
    for side, items in ((-1, left), (1, right)):
        for i, item in enumerate(items):
            if item is None:
                continue
            num, pname, kind = item
            pins.append(["pin", kind, "line", ["at", f"{side * (half + 2 * G):g}", f"{top - i * G:g}", "0" if side < 0 else "180"],
                         ["length", "5.08"], ["name", q(pname), show], ["number", q(num), show]])
    return ["symbol", q(lib_id), ["pin_names", ["offset", "1.016"]], ["exclude_from_sim", "no"], ["in_bom", "yes"],
            ["on_board", "yes"], ["property", '"Reference"', q(ref), ["at", "0", "0", "0"], show],
            ["property", '"Value"', q(name), ["at", "0", "0", "0"], show],
            ["property", '"Footprint"', '""', ["at", "0", "0", "0"], hide],
            ["property", '"Datasheet"', '""', ["at", "0", "0", "0"], hide],
            ["property", '"Description"', q(note), ["at", "0", "0", "0"], hide], body, pins]


def pin_list(names, first=1):
    out = []
    for i, n in enumerate(names.split()):
        kind = "bidirectional"
        if n == "GND":
            kind = "power_in"
        elif n == "3V3":
            kind = "power_out" if i == 0 else "passive"
        elif n in ("5V", "VIN", "AVDD"):
            kind = "power_in" if n == "5V" else "passive"
        elif n in ("RST", "T_NRST"):
            kind = "input"
        out.append((str(first + i), n, kind))
    return out


def renumber(pins, prefix):
    return [(prefix + n, name, kind) for n, name, kind in pins]


J1 = "3V3 3V3 RST GPIO4 GPIO5 GPIO6 GPIO7 GPIO15 GPIO16 GPIO17 GPIO18 GPIO8 GPIO3 GPIO46 GPIO9 GPIO10 GPIO11 GPIO12 GPIO13 GPIO14 5V GND"
J3 = "GND TX RX GPIO1 GPIO2 GPIO42 GPIO41 GPIO40 GPIO39 GPIO38 GPIO37 GPIO36 GPIO35 GPIO0 GPIO45 GPIO48 GPIO47 GPIO21 GPIO20 GPIO19 GND GND"
CN3 = "VIN GND T_NRST 5V PA2 PA7 PA6 PA5 PA4 PA3 PA1 PA0 AVDD 3V3 PB3"
CN4 = "PA9 PA10 T_NRST GND PA12 PB0 PB7 PA15 PB6 PF0 PF1 PA8 PA11 PB5 PB4"
nucleo3 = [(n, m, "power_out" if m == "3V3" else k) for n, m, k in renumber(pin_list(CN3), "3.")]
CUSTOM = {
    "Orbike:ESP32-S3-DevKitC-1": box_symbol("Orbike:ESP32-S3-DevKitC-1", "U", renumber(pin_list(J1), "1."),
                                            renumber(pin_list(J3), "3."), note="ESP32-S3-DevKitC-1 v1.1 module, headers J1 and J3"),
    "Orbike:NUCLEO-G431KB": box_symbol("Orbike:NUCLEO-G431KB", "U", nucleo3, renumber(pin_list(CN4), "4."),
                                       note="STM32G431KB Nucleo-32 module, headers CN3 and CN4"),
    "Orbike:ICM-42688-P_module": box_symbol("Orbike:ICM-42688-P_module", "U", [("1", "VDD", "power_in"), ("2", "GND", "power_in"),
        ("3", "SCK", "input"), ("4", "MOSI", "input"), ("5", "MISO", "tri_state"), ("6", "CS", "input"), ("7", "INT1", "output")],
        [], 20.32, "6-axis gyroscope and accelerometer breakout. Check the pin order of the board you buy"),
    "Orbike:ST25DV04KC-IE6S3": box_symbol("Orbike:ST25DV04KC-IE6S3", "U", [("8", "VCC", "power_in"), ("5", "SDA", "bidirectional"),
        ("6", "SCL", "input"), ("7", "GPO", "open_collector"), ("4", "VSS", "power_in")],
        [("2", "AC0", "passive"), ("3", "AC1", "passive"), None, ("1", "V_EH", "passive")], 20.32, "Dynamic NFC tag, ISO 15693, SO8"),
    "Orbike:DCDC_48V_12V_150W": box_symbol("Orbike:DCDC_48V_12V_150W", "PS", [("1", "IN+", "passive"), ("2", "IN-", "passive")],
        [("3", "OUT+", "passive"), ("4", "OUT-", "passive")], 25.4, "Isolated 48 V to 12 V converter, 150 W"),
}


def pins_of(lib_id):
    out = []
    for unit in kids(lib_symbol(lib_id), "symbol"):
        if unit[1].strip('"').rsplit("_", 1)[1] not in ("0", "1"):
            continue
        for p in kids(unit, "pin"):
            at = [float(v) for v in kids(p, "at")[0][1:]]
            out.append((kids(p, "number")[0][1].strip('"'), kids(p, "name")[0][1].strip('"'), p[1], *at))
    return out


# ---------------------------------------------------------------- sheets
class Sheet:
    def __init__(self, file, title, paper="A3"):
        self.file, self.title, self.paper = file, title, paper
        self.items, self.used, self.parts, self.hier = [], {}, [], []
        self.uuid = uid(file)
        self.n = 0
        self.marks = Sheet.count = getattr(Sheet, "count", 0) + 1000  # power symbols get their own number range

    def add(self, *nodes):
        self.items.extend(nodes)

    def _u(self, what="item"):
        self.n += 1
        return ["uuid", q(uid(self.file, what, self.n))]

    def wire(self, a, b):
        self.add(["wire", ["pts", ["xy", f"{a[0]:.2f}", f"{a[1]:.2f}"], ["xy", f"{b[0]:.2f}", f"{b[1]:.2f}"]],
                  ["stroke", ["width", "0"], ["type", "default"]], self._u()])

    def label(self, net, x, y, angle):
        just = "right" if angle in (180, 270) else "left"
        rot = {0: 0, 180: 180, 90: 90, 270: 270}[angle]
        fx = ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just] + ([] if net.startswith(">") else ["bottom"])]
        if net.startswith(">"):
            name = net[1:]
            if name not in self.hier:
                self.hier.append(name)
            self.add(["hierarchical_label", q(name), ["shape", "bidirectional"], ["at", f"{x:.2f}", f"{y:.2f}", str(rot)], fx, self._u()])
        else:
            self.add(["label", q(net), ["at", f"{x:.2f}", f"{y:.2f}", str(rot)], fx, self._u()])

    def text(self, s, x, y, size=1.8, bold=False):
        font = ["font", ["size", str(size), str(size)]] + ([["bold", "yes"]] if bold else [])
        self.add(["text", q(s.replace("\n", "\\n")).replace("\\\\n", "\\n"), ["exclude_from_sim", "no"], ["at", f"{x:.2f}", f"{y:.2f}", "0"],
                  ["effects", font, ["justify", "left", "top"]], self._u()])

    def block(self, title, x1, y1, x2, y2):
        self.add(["rectangle", ["start", str(x1), str(y1)], ["end", str(x2), str(y2)],
                  ["stroke", ["width", "0.2"], ["type", "dash"], ["color", "90", "110", "130", "1"]], ["fill", ["type", "none"]], self._u()])
        self.text(title, x1 + 2, y1 + 2, 2.2, True)

    def part(self, lib_id, ref, value, x, y, nets, rot=0, bom=True, dnp=False, note="", ref_at=None, val_at=None):
        """nets: pin number -> net name. 'GND' gets a ground symbol, None gets a no-connect flag."""
        x, y = round(x / 1.27) * 1.27, round(y / 1.27) * 1.27
        if lib_id not in self.used:
            self.used[lib_id] = lib_symbol(lib_id)
        turn = {0: lambda a, b: (a, b), 90: lambda a, b: (-b, a), 180: lambda a, b: (-a, -b), 270: lambda a, b: (b, -a)}[rot]
        ends, seen = [], {}
        for num, name, kind, px, py, pa in pins_of(lib_id):
            ex, ey = turn(px, py)
            ends.append((ex, ey))
            sx, sy = x + ex, y - ey
            out = (int(pa) + rot + 180) % 360  # direction away from the body, y up
            net = None if kind == "no_connect" else nets.get(num, nets.get(name, "?"))
            if (sx, sy) in seen:
                continue
            seen[(sx, sy)] = 1
            if net == "?":
                raise SystemExit(f"{self.file}: {ref} pin {num} ({name}) has no net")
            if net is None:
                if kind != "no_connect":
                    self.add(["no_connect", ["at", f"{sx:.2f}", f"{sy:.2f}"], self._u()])
                continue
            dx, dy = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}[out]
            length = G
            tx, ty = sx + dx * length, sy + dy * length
            self.wire((sx, sy), (tx, ty))
            if net == "GND" and not (out in (0, 180) and len(nets) > 2):
                self.ground(tx, ty, {270: 0, 0: 90, 90: 180, 180: 270}[out])
            else:
                self.label(net, tx, ty, out)
        xs, ys = [e[0] for e in ends], [e[1] for e in ends]
        small = max(xs) - min(xs) < 12 and max(ys) - min(ys) < 12
        flat = rot in (90, 270) or not small or len(set(ys)) == 1
        gap = 3.3 if small else 4
        rx, ry = ref_at or ((0, -max(ys) - gap) if flat else (2.6, -1.3))
        vx, vy = val_at or ((0, -min(ys) + gap) if flat else (2.6, 1.3))
        centred = flat
        self._instance(lib_id, ref, value, x, y, rot, (x + rx, y + ry), (x + vx, y + vy), bom, dnp, note, centred)

    def ground(self, x, y, rot=0):
        self.used.setdefault("power:GND", lib_symbol("power:GND"))
        self.marks += 1
        self._instance("power:GND", f"#PWR{self.marks}", "GND", x, y, rot, (x, y), (x, y), False, False, "", True, hide=True)

    def flag(self, net, x, y):
        x, y = round(x / 1.27) * 1.27, round(y / 1.27) * 1.27
        self.used.setdefault("power:PWR_FLAG", lib_symbol("power:PWR_FLAG"))
        self.marks += 1
        self._instance("power:PWR_FLAG", f"#FLG{self.marks}", "PWR_FLAG", x, y, 0, (x, y), (x, y - 4), False, False, "", True, hide=True)
        self.wire((x, y), (x, y + G))
        if net == "GND":
            self.ground(x, y + G)
        else:
            self.label(net, x, y + G, 270)

    def _instance(self, lib_id, ref, value, x, y, rot, rat, vat, bom, dnp, note, centred, hide=False):
        just = [] if centred else [["justify", "left"]]
        angle = "90" if rot in (90, 270) else "0"  # text stays horizontal

        def prop(name, val, at, hidden=False):
            fx = ["effects", ["font", ["size", "1.27", "1.27"]]] + just + ([["hide", "yes"]] if hidden else [])
            return ["property", q(name), q(val), ["at", f"{at[0]:.2f}", f"{at[1]:.2f}", angle], fx]
        u = uid(self.file, ref)
        node = ["symbol", ["lib_id", q(lib_id)], ["at", f"{x:.2f}", f"{y:.2f}", str(rot)], ["unit", "1"], ["exclude_from_sim", "no"],
                ["in_bom", "yes" if bom else "no"], ["on_board", "yes"], ["dnp", "yes" if dnp else "no"], ["uuid", q(u)],
                prop("Reference", ref, rat, hide), prop("Value", value, vat, hide and value == "GND"),
                prop("Footprint", "", (x, y), True), prop("Datasheet", "", (x, y), True), prop("Description", note, (x, y), True)]
        self.parts.append((node, ref))
        self.items.append(node)

    def write(self, instances, sheets=()):
        """instances: list of (path, reference offset)."""
        for node, ref in self.parts:
            m = re.match(r"(#?[A-Z]+)(\d+)$", ref)
            node.append(["instances", ["project", q(PROJECT)] + [
                ["path", q(path), ["reference", q(m[1] + str(int(m[2]) + (off * 5 if ref.startswith("#") else off)))], ["unit", "1"]] for path, off in instances]])
        root = ["kicad_sch", ["version", "20260306"], ["generator", q("orbike_generate")], ["generator_version", q("10.0")],
                ["uuid", q(self.uuid)], ["paper", q(self.paper)] if isinstance(self.paper, str) else ["paper", q("User"), "594", str(self.paper)],
                ["title_block", ["title", q(self.title)], ["date", q("2026-12-22")], ["rev", q("0.5")], ["company", q("Orbike")],
                 ["comment", "1", q("Proposal for the bench prototype. Not built or measured yet.")],
                 ["comment", "2", q("Copyright (C) 2026 Visaroy, CERN-OHL-S-2.0")],
                 ["comment", "3", q("https://github.com/orbike-me/orbike-electronics")]],
                ["lib_symbols"] + list(self.used.values())] + self.items + list(sheets) + [["embedded_fonts", "no"]]
        (OUT / self.file).write_text(dump(root) + "\n", encoding="utf-8")


R, C, CP = "Device:R", "Device:C", "Device:C_Polarized"


def res(s, ref, value, x, y, a, b, **k):
    s.part(R, ref, value, x, y, {"1": a, "2": b}, rot=90, **k)


def cap(s, ref, value, x, y, a, b="GND", polar=False):
    s.part(CP if polar else C, ref, value, x, y, {"1": a, "2": b})


def conn(s, ref, value, x, y, nets, **k):
    s.part(f"Connector_Generic:Conn_01x{len(nets):02d}", ref, value, x, y, {str(i + 1): n for i, n in enumerate(nets)},
           ref_at=(3.0, -1.3), val_at=(3.0, 1.3), **k)


def supply(s, base, x, y):
    """12 V input, protection and 5 V converter shared by all boards."""
    s.block("Supply", x, y, x + 122, y + 50)
    conn(s, f"J{base+1}", "12 V in", x + 24, y + 20, [">12V", "GND"])
    s.part("Diode:SMAJ15A", f"D{base+1}", "SMAJ15A", x + 14, y + 37, {"1": ">12V", "2": "GND"})
    s.part("Converter_DCDC:R-78E5.0-1.0", f"PS{base+1}", "R-78E5.0-1.0", x + 68, y + 20, {"IN": ">12V", "GND": "GND", "OUT": "5V"},
           ref_at=(0, -7), val_at=(13, 7))
    cap(s, f"C{base+1}", "470u 25V", x + 44, y + 38, ">12V", polar=True)
    cap(s, f"C{base+2}", "10u", x + 88, y + 38, "5V")
    cap(s, f"C{base+3}", "10u", x + 104, y + 38, "3V3")


def can(s, base, x, y, tx, rx, end):
    s.block("CAN bus, 500 kbit/s", x, y, x + 122, y + 58)
    s.part("Interface_CAN_LIN:TCAN332", f"U{base+2}", "TCAN332", x + 34, y + 27,
           {"TXD": tx, "RXD": rx, "VCC": "3V3", "GND": "GND", "CANH": ">CANH", "CANL": ">CANL"}, ref_at=(9, -9), val_at=(9, 9))
    cap(s, f"C{base+4}", "100n", x + 12, y + 47, "3V3")
    s.part("Power_Protection:NUP2105L", f"D{base+2}", "NUP2105L", x + 62, y + 30, {"1": ">CANH", "2": ">CANL", "3": "GND"},
           ref_at=(10, -1.3), val_at=(10, 1.3))
    conn(s, f"J{base+2}", "CAN in", x + 98, y + 14, ["GND", ">CANH", ">CANL"])
    conn(s, f"J{base+3}", "CAN out", x + 98, y + 30, ["GND", ">CANH", ">CANL"])
    s.part("Jumper:SolderJumper_2_Open", f"JP{base+1}", "close at bus ends" if not end else "closed: bus end",
           x + 102, y + 50, {"1": "TERM", "2": ">CANL"}, bom=False, ref_at=(0, -3), val_at=(0, 3))
    res(s, f"R{base+1}", "120", x + 72, y + 52, ">CANH", "TERM")


# ---------------------------------------------------------------- sphere controller
def sphere():
    s = Sheet("sphere-controller.kicad_sch", "Orbike sphere controller (front and rear identical)", 285)
    s.text("Orbike sphere controller: 16 LED lines, up to 128 LEDs each. Front and rear boards are identical.", 20, 14, 3.5, True)
    supply(s, 100, 20, 26)
    can(s, 100, 20, 82, "GPIO41", "GPIO42", True)
    s.block("Controller", 150, 26, 262, 140)
    nets = {n: None for n, *_ in pins_of("Orbike:ESP32-S3-DevKitC-1")}
    names = {name: num for num, name, *_ in pins_of("Orbike:ESP32-S3-DevKitC-1")}
    nets.update({"1.1": "3V3", "1.2": "3V3", "1.21": "5V", "1.22": "GND", "3.1": "GND", "3.21": "GND", "3.22": "GND"})
    data = [4, 5, 6, 7, 15, 16, 17, 18, 8, 9, 10, 11, 12, 13, 14, 21]
    for i, g in enumerate(data):
        nets[names[f"GPIO{g}"]] = f"DATA{i}"
    for g, net in {1: "TEMP", 2: "LED_ON", 41: "GPIO41", 42: "GPIO42", 40: "SCL", 39: "SDA", 48: "SIDE", 47: "LED_OE"}.items():
        nets[names[f"GPIO{g}"]] = net
    s.part("Orbike:ESP32-S3-DevKitC-1", "U101", "ESP32-S3-DevKitC-1 v1.1", 206, 76, nets)
    s.part("Jumper:SolderJumper_2_Open", "JP102", "open: front, closed: rear", 180, 124, {"1": "SIDE", "2": "GND"}, bom=False,
           ref_at=(0, -3), val_at=(0, 3.5))
    res(s, "R102", "10k", 232, 124, "3V3", "LED_OE", ref_at=(0, -2.5), val_at=(0, 3))
    s.block("Data level shift, 3.3 V to 5 V", 270, 26, 420, 186)
    for k in (0, 1):
        y = 66 + k * 78
        s.part("74xx:74HC245", f"U{103+k}", "74AHCT245", 310, y, {"1": "5V", "10": "GND", "19": "LED_OE", "20": "5V",
               **{str(2 + i): f"DATA{k*8+i}" for i in range(8)}, **{str(18 - i): f"BUF{k*8+i}" for i in range(8)}},
               ref_at=(10, -20), val_at=(10, 20))
        s.part("Device:R_Pack08", f"RN{101+k}", "8x 33R", 372, y - 2.54, {**{str(1 + i): f"BUF{k*8+i}" for i in range(8)},
               **{str(16 - i): f"LINE{k*8+i}" for i in range(8)}}, rot=270)
        cap(s, f"C{105+k}", "100n", 398, y + 26, "5V")
    s.block("16 LED lines: 12 V, data, ground", 428, 26, 574, 186)
    for i in range(16):
        conn(s, f"J{104+i}", f"line {i}", 462 + 70 * (i // 8), 42 + 18 * (i % 8), ["12V_LED", f"LINE{i}", "GND"])
    s.block("LED supply: measurement and hardware cut-off", 20, 148, 262, 232)
    s.part("Device:Fuse", "F101", "5 A", 44, 172, {"1": ">12V", "2": "12V_F"}, rot=90)
    s.part(R, "R103", "10 mOhm 1%", 84, 172, {"1": "12V_F", "2": "12V_SH"}, rot=90)
    s.part("Sensor_Energy:INA226", "U105", "INA226", 60, 204, {"A0": "GND", "A1": "GND", "3": "GATE_ON", "SDA": "SDA", "SCL": "SCL",
           "VS": "3V3", "GND": "GND", "Vbus": "12V_SH", "Vin-": "12V_SH", "Vin+": "12V_F"}, ref_at=(8, -11), val_at=(9, 12))
    s.part("Transistor_FET:SUD50P04-08", "Q101", "SUD50P04-08", 140, 172, 
           {"G": "GATE_P", "S": "12V_SH", "D": "12V_LED"}, ref_at=(7, -1.5), val_at=(7, 1.5))
    res(s, "R104", "10k", 190, 162, "12V_SH", "GATE_P")
    res(s, "R105", "1k", 190, 176, "GATE_P", "GATE_N")
    cap(s, "C107", "100n", 236, 168, "12V_SH", "GATE_P")
    s.part("Transistor_FET:AO3400A", "Q102", "AO3400A", 140, 206, {"G": "GATE_ON", "S": "GND", "D": "GATE_N"}, ref_at=(7, -1.5), val_at=(7, 1.5))
    res(s, "R106", "1k", 190, 194, "LED_ON", "GATE_ON")
    res(s, "R107", "100k", 190, 208, "GATE_ON", "GND")
    res(s, "R108", "4k7", 236, 194, "3V3", "SDA")
    res(s, "R109", "4k7", 236, 208, "3V3", "SCL")
    cap(s, "C108", "1000u 25V", 104, 218, "12V_LED", polar=True)
    s.text("The INA226 alert pulls GATE_ON low, so an overcurrent\nswitches the LEDs off even if the software hangs.", 158, 218, 1.8)
    s.block("Temperature inside the sphere", 270, 194, 420, 232)
    res(s, "R110", "10k 1%", 300, 212, "3V3", "TEMP")
    s.part("Device:Thermistor_NTC", "TH101", "10k NTC", 340, 212, {"1": "TEMP", "2": "GND"}, rot=90)
    cap(s, "C109", "100n", 380, 214, "TEMP")
    s.text("GPIO48 is free only on DevKitC-1 v1.1 (v1.0 has its RGB LED there).\nLines 0-15 use GPIO 4-18 and 21. GPIO 0, 3, 45 and 46 set the boot mode and stay free.",
           428, 196, 1.8)
    return s


# ---------------------------------------------------------------- main unit
def main_unit():
    s = Sheet("main-unit.kicad_sch", "Orbike main unit: sensors, Bluetooth, telemetry", 318)
    s.text("Orbike main unit: computes motion, talks to the phone. It cannot grant ride permission by itself.", 20, 14, 3.5, True)
    supply(s, 300, 20, 26)
    can(s, 300, 20, 82, "GPIO41", "GPIO42", False)
    s.block("Controller", 150, 26, 262, 140)
    nets = {n: None for n, *_ in pins_of("Orbike:ESP32-S3-DevKitC-1")}
    names = {name: num for num, name, *_ in pins_of("Orbike:ESP32-S3-DevKitC-1")}
    nets.update({"1.1": "3V3", "1.2": "3V3", "1.21": "5V", "1.22": "GND", "3.1": "GND", "3.21": "GND", "3.22": "GND"})
    for g, net in {4: "STEER_PWM", 5: "HALL_F", 6: "HALL_R", 7: "BRAKE_F", 15: "BRAKE_R", 16: "DRIVE_RX", 17: "DRIVE_PULSE", 9: "CS_IMU",
                   10: "CS_LEAN", 11: "MOSI", 12: "SCK", 13: "MISO", 14: "IMU_INT", 41: "GPIO41", 42: "GPIO42"}.items():
        nets[names[f"GPIO{g}"]] = net
    s.part("Orbike:ESP32-S3-DevKitC-1", "U301", "ESP32-S3-DevKitC-1 v1.1", 206, 76, nets)
    s.block("Lean: encoder at the front pivot of the cradle, cable under 0.3 m", 270, 26, 420, 92)
    s.part("Sensor_Magnetic:AS5048A", "U303", "AS5048A", 320, 58, {"1": "CS_LEAN", "2": "SCK", "3": "MISO", "4": "MOSI", "5": "GND",
           **{str(i): None for i in range(6, 11)}, "11": "3V3", "12": "3V3", "13": "GND", "14": None}, ref_at=(10, -11), val_at=(10, -8.5))
    cap(s, "C305", "100n", 372, 50, "3V3")
    cap(s, "C306", "10u", 396, 50, "3V3")
    s.block("Vibration and cross-check of lean", 270, 98, 420, 140)
    s.part("Orbike:ICM-42688-P_module", "U304", "ICM-42688-P module", 330, 120, {"1": "3V3", "2": "GND", "3": "SCK", "4": "MOSI", "5": "MISO",
           "6": "CS_IMU", "7": "IMU_INT"})
    cap(s, "C307", "100n", 390, 120, "3V3")
    s.block("Steering: encoder at the steering knuckles, about 1.2 m away", 428, 26, 574, 140)
    s.part("Sensor_Magnetic:AS5048A", "U305", "AS5048A", 470, 60, {"1": "3V3_S", "2": "GND_S", "3": None, "4": "GND_S", "5": "GND_S",
           **{str(i): None for i in range(6, 11)}, "11": "3V3_S", "12": "3V3_S", "13": "GND_S", "14": "PWM_RAW"}, ref_at=(10, -11), val_at=(10, -8.5))
    s.part("74xGxx:74LVC1G17", "U306", "74LVC1G17", 530, 60, {"2": "PWM_RAW", "3": "GND_S", "4": "PWM_BUF", "5": "3V3_S"}, ref_at=(6, -8), val_at=(8, 8))
    cap(s, "C308", "10u", 446, 96, "3V3_S", "GND_S")
    conn(s, "J310", "sensor end", 500, 96, ["3V3_S", "PWM_BUF", "GND_S"])
    conn(s, "J304", "board end", 500, 118, ["3V3", "PWM_IN", "GND"])
    res(s, "R302", "330", 546, 110, "PWM_IN", "STEER_PWM")
    cap(s, "C309", "1n", 560, 122, "STEER_PWM")
    s.text("The encoder PWM output drives at most 50 pF, so a buffer sits next to it.", 432, 132, 1.6)
    s.block("Wheel speed: one Hall sensor per axle, ring of 48 teeth", 20, 148, 262, 196)
    for i, (n, net) in enumerate((("front wheel", "HALL_F"), ("rear wheel", "HALL_R"))):
        x = 40 + i * 122
        conn(s, f"J{305+i}", n, x, 166, ["5V", net + "_IN", "GND"])
        res(s, f"R{303+2*i}", "1k", x + 36, 164, net + "_IN", net)
        res(s, f"R{304+2*i}", "4k7", x + 36, 176, "3V3", net)
        cap(s, f"C{310+i}", "1n", x + 66, 178, net)
    s.block("Brake contacts, separate from the cut-off contacts of the drive", 270, 148, 574, 196)
    for i, (n, net) in enumerate((("front lever", "BRAKE_F"), ("rear lever", "BRAKE_R"))):
        x = 290 + i * 146
        conn(s, f"J{307+i}", n, x, 168, [net + "_IN", "GND"])
        res(s, f"R{307+2*i}", "1k", x + 40, 164, net + "_IN", net)
        res(s, f"R{308+2*i}", "10k", x + 40, 176, "3V3", net)
        cap(s, f"C{312+i}", "100n", x + 72, 178, net)
    s.block("Telemetry from the drive: isolated and one way only", 20, 204, 262, 262)
    conn(s, "J309", "drive data port", 40, 228, ["5V_DRV", "DRV_TX", "DRV_PULSE", "GND_DRV"])
    s.part("Isolator:ISO7720D", "U307", "ISO7720D", 110, 230, {"VCC1": "5V_DRV", "INA": "DRV_TX", "INB": "DRV_PULSE", "GND1": "GND_DRV",
           "VCC2": "3V3", "OUTA": "DRIVE_RX", "OUTB": "DRIVE_PULSE", "GND2": "GND"})
    cap(s, "C314", "100n", 168, 228, "5V_DRV", "GND_DRV")
    cap(s, "C315", "100n", 200, 228, "3V3")
    s.flag("5V_DRV", 230, 222)
    s.flag("GND_DRV", 246, 222)
    s.text("Both channels point from the drive to Orbike. No wire can carry a command back.\nIf the drive answers only when asked, leave this block out and use own sensors instead.", 24, 248, 1.8)
    s.flag("3V3_S", 556, 84)
    s.flag("GND_S", 566, 84)
    return s


# ---------------------------------------------------------------- guard
def guard():
    s = Sheet("guard.kicad_sch", "Orbike guard: ride permission", 318)
    s.text("Orbike guard: the only board that can change the ride permission. Its output is one latching relay.", 20, 14, 3.5, True)
    supply(s, 400, 20, 26)
    can(s, 400, 20, 82, "PA12", "PA11", False)
    s.block("Controller", 150, 26, 262, 140)
    ids = [n for n, *_ in pins_of("Orbike:NUCLEO-G431KB")]
    names = {name: num for num, name, *_ in pins_of("Orbike:NUCLEO-G431KB")}
    nets = {n: None for n in ids}
    nets.update({"3.2": "GND", "3.4": "5V", "3.14": "3V3", "4.4": "GND"})
    for p, net in {"PA0": "SEAT_A", "PA1": "SEAT_B", "PA4": "LEVER_P", "PA7": "DOCK", "PB4": "KEY", "PB3": "HALL_G", "PA9": "NFC_GPO", "PA10": "RELAY_FB",
                   "PB0": "SET", "PB6": "ARM", "PA8": "RESET", "PB5": "LATCH", "PA15": "SCL", "PB7": "SDA", "PA11": "PA11", "PA12": "PA12"}.items():
        nets[names[p]] = net
    s.part("Orbike:NUCLEO-G431KB", "U401", "NUCLEO-G431KB", 206, 70, nets)
    s.text("Before wiring, check the solder bridges of the Nucleo board:\nPA9/PA10 (ST-LINK serial port), SB2 and SB3 (I2C pins).", 154, 112, 1.8)
    s.block("Ride permission relay, keeps its state without power", 270, 26, 574, 140)
    s.part("Relay:G6SK-2", "K401", "G6SK-2 5 V, two coils", 330, 64, {"1": "5V", "12": "COIL_SET", "6": "5V", "7": "COIL_RESET",
           "4": "EN_A", "3": None, "5": "EN_B", "9": "FB_COM", "8": None, "10": "FB_NO"}, ref_at=(26, -2), val_at=(33, 1))
    conn(s, "J404", "to drive: enable contact", 480, 50, ["EN_F", "EN_B"])
    s.part("Device:Fuse", "F401", "0.5 A, 63 V", 440, 50, {"1": "EN_A", "2": "EN_F"}, rot=90)
    s.text("Potential-free contact in series with the key input of the\ndrive. It must carry the battery voltage, up to 60 V DC.\nOpen contact: no assist.", 440, 60, 1.8)
    res(s, "R402", "10k", 420, 82, "3V3", "RELAY_FB")
    res(s, "R403", "1k", 420, 94, "FB_NO", "RELAY_FB")
    res(s, "R404", "0R", 460, 94, "FB_COM", "GND")
    s.part("Transistor_FET:AO3400A", "Q401", "AO3400A", 300, 104, {"G": "SET_G", "S": "SET_MID", "D": "COIL_SET"}, ref_at=(7, -1.5), val_at=(7, 1.5))
    s.part("Transistor_FET:AO3400A", "Q402", "AO3400A", 340, 122, {"G": "ARM_G", "S": "GND", "D": "SET_MID"}, ref_at=(7, -1.5), val_at=(7, 1.5))
    s.part("Transistor_FET:AO3400A", "Q403", "AO3400A", 380, 122, {"G": "RESET_G", "S": "GND", "D": "COIL_RESET"}, ref_at=(7, -1.5), val_at=(7, 1.5))
    s.part("Device:D", "D403", "1N4148", 340, 92, {"K": "5V", "A": "COIL_SET"}, ref_at=(0, -3), val_at=(0, 3))
    s.part("Device:D", "D404", "1N4148", 386, 92, {"K": "5V", "A": "COIL_RESET"}, ref_at=(0, -3), val_at=(0, 3))
    for i, n in enumerate(("SET", "ARM", "RESET")):
        res(s, f"R{405+2*i}", "100R", 440 + i * 42, 114, n, n + "_G")
        res(s, f"R{406+2*i}", "10k", 440 + i * 42, 128, n + "_G", "GND")
    s.text("Granting needs two outputs at once (SET and ARM),\nso one stuck pin cannot grant permission.", 508, 86, 1.6)
    s.block("Parking lever latch: spring locks, short pulse releases", 270, 148, 420, 226)
    conn(s, "J406", "latch solenoid 12 V", 300, 170, ["SOL", ">12V"])
    s.part("Device:D_Schottky", "D405", "SS14", 360, 168, {"K": ">12V", "A": "SOL"}, ref_at=(0, -3), val_at=(0, 3))
    s.part("Transistor_FET:AO3400A", "Q404", "AO3400A", 310, 200, {"G": "LATCH_G", "S": "GND", "D": "SOL"}, ref_at=(7, -1.5), val_at=(7, 1.5))
    res(s, "R411", "100R", 370, 192, "LATCH", "LATCH_G")
    res(s, "R412", "10k", 370, 206, "LATCH_G", "GND")
    s.text("The rider still moves the lever by hand.", 274, 218, 1.8)
    s.block("Cockpit: phone cradle, cable under 0.5 m", 428, 148, 574, 226)
    s.part("Orbike:ST25DV04KC-IE6S3", "U403", "ST25DV04KC-IE6S3", 480, 172, {"8": "3V3", "4": "GND", "5": "SDA", "6": "SCL", "7": "NFC_GPO",
           "2": "ANT_A", "3": "ANT_B", "1": None})
    conn(s, "J407", "13.56 MHz antenna coil", 530, 172, ["ANT_A", "ANT_B"])
    for i, n in enumerate(("SDA", "SCL", "NFC_GPO")):
        res(s, f"R{413+i}", ("4k7", "4k7", "10k")[i], 460 + i * 42, 200, "3V3", n)
    cap(s, "C405", "100n", 440, 212, "3V3")
    s.block("Inputs: closed contact pulls the line low", 20, 148, 262, 262)
    sig = [("SEAT_A", "seat contact A"), ("SEAT_B", "seat contact B"), ("LEVER_P", "parking lever in P"), ("DOCK", "phone in cradle"), ("KEY", "backup key")]
    for i, (net, name) in enumerate(sig):
        x, y = 40 + 122 * (i % 2), 166 + 32 * (i // 2)
        conn(s, f"J{408+i}", name, x, y, [net + "_IN", "GND"])
        res(s, f"R{420+2*i}", "1k", x + 40, y - 3, net + "_IN", net)
        res(s, f"R{421+2*i}", "4k7", x + 40, y + 9, "3V3", net)
        cap(s, f"C{410+i}", "100n", x + 72, y + 10, net)
    conn(s, "J413", "own wheel sensor", 162, 230, ["5V", "HALL_G_IN", "GND"])
    res(s, "R430", "1k", 202, 227, "HALL_G_IN", "HALL_G")
    res(s, "R431", "4k7", 202, 239, "3V3", "HALL_G")
    cap(s, "C415", "1n", 234, 240, "HALL_G")
    return s


# ---------------------------------------------------------------- power distribution
def power():
    s = Sheet("power.kicad_sch", "Orbike power distribution", "A3")
    s.text("Orbike power distribution, 12 V. Fit one source only: BT501 for the prototype, PS501 later.", 20, 14, 3, True)
    s.block("Source A, prototype: own battery, independent of the drive", 20, 26, 180, 100)
    s.part("Device:Battery", "BT501", "LiFePO4 12.8 V, 12 Ah, with BMS", 44, 60, {"1": "BAT+", "2": "GND"}, val_at=(4, 4), ref_at=(4, -2))
    s.part("Device:Fuse", "F501", "15 A", 100, 50, {"1": "BAT+", "2": "BAT_F"}, rot=90)
    s.part("Switch:SW_SPST", "SW501", "main switch", 144, 50, {"1": "BAT_F", "2": "12V_BUS"}, ref_at=(0, -4), val_at=(0, 4))
    s.block("Source B, later: from the drive battery (not fitted)", 190, 26, 400, 100)
    conn(s, "J501", "drive battery 48 V", 210, 54, ["VDRV", "GND_DRV"])
    s.part("Device:Fuse", "F502", "5 A, 60 V DC", 250, 52, {"1": "VDRV", "2": "VDRV_F"}, rot=90, dnp=True)
    s.part("Orbike:DCDC_48V_12V_150W", "PS501", "42-60 V to 12 V, 150 W, isolated", 312, 54, {"1": "VDRV_F", "2": "GND_DRV", "3": "PS_OUT", "4": "GND"}, dnp=True)
    s.part("Device:D_Schottky", "D502", "SBR 20 A", 372, 54, {"A": "PS_OUT", "K": "12V_BUS"}, dnp=True, ref_at=(0, -3), val_at=(0, 3), rot=180)
    s.text("A full 48 V pack (13 cells) reaches about 54.6 V, so every part here is rated for at least 60 V.\nThe drive controller and its connector are not chosen yet.", 194, 90, 1.8)
    s.block("Distribution: one fuse and one connector per board", 20, 110, 400, 190)
    for i, (net, name, amp) in enumerate((("12V_FRONT", "front sphere", "7.5 A"), ("12V_REAR", "rear sphere", "7.5 A"),
                                          ("12V_MAIN", "main unit", "2 A"), ("12V_GUARD", "guard", "2 A"))):
        x = 48 + i * 92
        s.part("Device:Fuse", f"F{503+i}", amp, x, 134, {"1": "12V_BUS", "2": ">" + net}, rot=90)
        conn(s, f"J{502+i}", name, x + 10, 160, [">" + net, "GND"])
        s.flag(">" + net, x + 42, 152)
    s.part("Diode:SMAJ15A", "D501", "SMAJ15A", 60, 208, {"1": "12V_BUS", "2": "GND"})
    cap(s, "C501", "1000u 25V", 110, 212, "12V_BUS", polar=True)
    s.flag("GND", 140, 206)
    s.text("Position lights stay separate: ready-made bicycle lights with their own battery, so they work without Orbike electronics.", 160, 206, 1.8)
    return s


# ---------------------------------------------------------------- root
def build():
    OUT.mkdir(exist_ok=True)
    root = Sheet("orbike-electronics.kicad_sch", "Orbike electronics: overview", "A3")
    root.text("Orbike electronics: how the boards connect", 20, 14, 4, True)
    root.text("One 12 V distribution box, one CAN bus, four boards. The drive keeps its own brakes, cut-off and controller.\n"
              "Links to the drive: one relay contact out (guard) and one isolated data input (main unit).", 20, 24, 2.2)
    boards = [("Power distribution", power(), 50, 60, "12 V source, one fuse per board.\nPrototype: own 12.8 V battery.\nLater: converter from the drive battery."),
              ("Front sphere controller", sphere(), 170, 60, "ESP32-S3, 1,965 LEDs on 16 lines.\nMeasures current and temperature,\ncuts the LED supply in hardware."),
              ("Main unit", main_unit(), 290, 60, "ESP32-S3: lean, steering, wheel speed,\nbrakes, Bluetooth to the phone.\nIsolated input for drive data."),
              ("Guard", guard(), 170, 150, "STM32G431: seat, P lever, phone cradle,\nNFC tag, key check. Output: latching relay\nin the key circuit of the drive."),
              ("Rear sphere controller", None, 290, 150, "Same board as the front one,\n1,959 LEDs on 16 lines.\nTurns red when braking.")]
    supply_net = {"Front sphere controller": "12V_FRONT", "Rear sphere controller": "12V_REAR", "Main unit": "12V_MAIN", "Guard": "12V_GUARD"}
    sph = boards[1][1]
    use, sheets, page = {}, [], 2
    for name, sheet, x, y, about in boards:
        sheet = sheet or sph
        x, y = round(x / G) * G, round(y / G) * G
        su = uid("sheet", name)
        w, h = 32 * G, 20 * G
        root.text(about, x + 8 * G, y + 3 * G, 1.8)
        pins = []
        for i, pin in enumerate(sheet.hier):
            py = y + (4 + 3 * i) * G
            pins.append(["pin", q(pin), "bidirectional", ["at", f"{x:.2f}", f"{py:.2f}", "180"], ["uuid", q(uid(name, pin))],
                         ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left"]]])
            root.wire((x, py), (x - G, py))
            root.label(supply_net[name] if pin == "12V" else pin, x - G, py, 180)
        prop = lambda n, v, py, j: ["property", q(n), q(v), ["at", f"{x:.2f}", f"{py:.2f}", "0"],
                                    ["effects", ["font", ["size", "2", "2"]], ["justify", "left", j]]]
        sheets.append(["sheet", ["at", f"{x:.2f}", f"{y:.2f}"], ["size", f"{w:.2f}", f"{h:.2f}"], ["exclude_from_sim", "no"], ["in_bom", "yes"],
                       ["on_board", "yes"], ["dnp", "no"], ["stroke", ["width", "0.2"], ["type", "solid"]], ["fill", ["color", "235", "245", "250", "1"]],
                       ["uuid", q(su)], prop("Sheetname", name, y - 0.8, "bottom"), prop("Sheetfile", sheet.file, y + h + 0.8, "top"), *pins,
                       ["instances", ["project", q(PROJECT), ["path", q("/" + root.uuid), ["page", q(page)]]]]])
        use.setdefault(sheet.file, (sheet, []))[1].append((f"/{root.uuid}/{su}", 100 if name.startswith("Rear") else 0))
        page += 1
    for sheet, instances in use.values():
        sheet.write(instances)
    sheets.append(["sheet_instances", ["path", q("/"), ["page", q("1")]]])
    root.write([(f"/{root.uuid}", 0)], sheets)
    (OUT / f"{PROJECT}.kicad_pro").write_text(json.dumps({"meta": {"filename": f"{PROJECT}.kicad_pro", "version": 3}, "schematic": {}, "sheets": []}, indent=2))
    lib = ["kicad_symbol_lib", ["version", "20251024"], ["generator", q("orbike_generate")], ["generator_version", q("10.0")]]
    for lib_id, sym in CUSTOM.items():
        lib.append([sym[0], q(lib_id.split(":")[1])] + sym[2:])
    (OUT / "Orbike.kicad_sym").write_text(dump(lib) + "\n", encoding="utf-8")
    (OUT / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "Orbike")(type "KiCad")'
                                       '(uri "${KIPRJMOD}/Orbike.kicad_sym")(options "")(descr "Orbike modules"))\n)\n')


build()
