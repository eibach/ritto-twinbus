"""Generate the hierarchical, wired schematic of the 7630 board from board_data / nets_resolved.json.

    python3 gen_sch.py            # writes kicad/ritto7630.kicad_sch (root) + kicad/sheets/*.kicad_sch

- one sub-sheet per function block (SHEETS below: hand placement in 2.54 mm grid units)
- wires are drawn by a small grid router (1.27 mm), which never lets a wire touch another
  net's pin, wire corner or label; crossings are plain crossings (no junction)
- GND / VDD / LINE+ are power symbols (global); signals that leave a sheet get a hierarchical
  label and a sheet pin, and the sheet pins are wired together on the root sheet
- every routed net also gets a small net label, so net names survive into the netlist
Symbol definitions are taken from the lib_symbols block of the previous schematic (KiCad's own
libraries) plus the power library.  Check the result with check_sch.py.
"""
import heapq, json, os, re, sys, uuid
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KDIR = os.path.join(ROOT, "kicad")
sys.path.insert(0, HERE)
import board_data as B
import libgeom

PROJECT = "ritto7630"
ROOT_UUID = "eb759033-2f67-4e07-a27e-b86d4a349bb0"
G = 2.54          # placement grid
C = 1.27          # routing grid
POWER = {"GND": "power:GND", "VDD": "power:VDD", "LINE+": "power:VCC"}

# ------------------------------------------------------------------ sheet contents and placement
# ref: (gx, gy, rotation, mirror)   position in 2.54 mm units; mirror 'x' flips vertically, 'y' horizontally
SHEETS = [
    ("bus_supply", "Bus entry, bridge, VDD regulator", "A4", {
        "J1": (16, 36, 0, "y"), "BR1": (30, 30, 0, None), "TP1": (22, 52, 0, None),
        "R23": (44, 26, 180, None), "D1": (44, 38, 270, None), "Q4": (50, 32, 0, "x"),
        "C2": (60, 30, 0, None), "C13": (66, 30, 0, None), "R24": (51, 42, 0, None),
    }, [["Q4.2", "C2.1", "C13.1"], ["J1.4", "J1.5"]], [
        (14, 14, "Bus a/b arrive on J1 (top edge fingers). LINE+ = rectified bus (bridge +).\n"
                 "Q4 is an emitter follower: R23 47k from LINE+ and zener D1 set the base,\n"
                 "the emitter is VDD for the PIC (C2 10uF, C13). Read off the photos, not measured."),
    ]),
    ("ed_input", "ED input (opto-isolated)", "A4", {
        "R1": (22, 34, 90, None), "C4": (32, 30, 0, None), "C5": (37, 30, 0, None),
        "R10": (42, 30, 0, None), "U2": (54, 32, 0, None),
    }, [], [
        (14, 14, "Contact input: LINE+ -> opto LED (anode, beeped) -> R1 2.2k -> ED1. A contact ED1-ED2 (GND)\n"
                 "lights the LED (~10 mA). R10 2.2k + C4/C5 across the LED. Opto output -> RB4 (also finger F1)."),
    ]),
    ("tx", "Data TX (current pulses on LINE+)", "A4", {
        "R21": (24, 30, 90, None), "R19": (30, 36, 180, None), "Q1": (52, 30, 0, None),
        "R18": (53, 22, 0, None), "R20": (46, 36, 180, None),
    }, [], [
        (14, 14, "PIC RA0 -> 100k -> node TX_R (also PIC RA1, 100k to GND).\n"
                 "The same node drives the Q1 base (R20 270k to GND). Q1 Darlington sinks ~60 mA via 390R.\n"
                 "Finger P2 -> R17 100R -> TX_R; D2 from TX_R to GND (board editor, 2026-12-13)."),
    ]),
    ("audio", "Microphone feed, quiet rail, earpiece", "A4", {
        "D4": (14, 18, 90, None), "R14": (22, 22, 0, None), "Q2": (30, 24, 0, "x"),
        "R16": (22, 30, 0, None), "Q5": (26, 36, 0, None), "R15": (18, 36, 270, None),
        "J2": (46, 30, 0, None),
        "R4": (14, 50, 0, None), "D5": (14, 58, 270, None), "Q6": (22, 54, 0, None),
        "C1": (30, 60, 0, None),
        "Q3": (54, 50, 0, None), "R12": (44, 50, 90, None),
    }, [], [
        (14, 10, "Mic: LINE+ -> D4 -> Q2 (PNP) -> handset mic. Q5 (from PIC RA3) pulls the R14/R16 node low\n"
                 "and turns Q2 on through R16; R14 47k holds it off.\n"
                 "Quiet rail: Q6 follower with zener D5 -> C100 = earpiece AC reference.\n"
                 "Earpiece: BCP54 Q3 sinks the earpiece current; base fed through R11 1k (beeped), R12 2.2k pull-down.\n"
                 "R11 left pad (TP5) <- C7 || C8 <- PIC RB1 (+ R13): PIC tones into the earpiece (board editor)."),
    ]),
    ("mcu", "PIC16F628A, programming fingers, hook switch", "A4", {
        "U1": (60, 40, 0, None), "C12": (68, 30, 0, None), "C9": (80, 46, 0, None),
        "TP10": (85, 46, 0, None), "R22": (90, 40, 180, None), "C11": (96, 46, 0, None),
        "TP12": (85, 38, 0, None),
        "J3": (24, 44, 0, "y"), "JP1": (34, 56, 0, "y"), "SW4": (36, 26, 0, None),
        "R13": (36, 37, 90, None), "TP13": (42, 34, 0, None),
    }, [["U1.14", "C12.1"], ["J3.4", "JP1.2"]], [
        (14, 14, "Clock: RC oscillator (R22 15k to VDD, C11) on RA7/OSC1; CLKOUT on RA6 -> TP12.\n"
                 "MCLR: C9 to GND, test pad TP10. Programming: F2=PGC, F3=PGD, F4=GND, MCLR clip.\n"
                 "X1/X2 jumper ties PGD to GND."),
    ]),
    ("ui", "LED1 driver, LED2, buttons", "A4", {
        "Q10": (50, 22, 0, "x"), "LED1": (58, 22, 90, None), "TP19": (62, 30, 0, None),
        "R26": (40, 22, 90, None), "Q9": (36, 30, 0, None), "TP22": (32, 24, 0, None),
        "R25": (28, 30, 90, None), "R27": (45, 30, 180, None), "R28": (50, 30, 180, None),
        "R29": (50, 38, 180, None), "D3": (50, 46, 270, None), "R30": (62, 46, 0, None),
        "LED2": (72, 46, 90, None), "TP24": (78, 42, 0, None),
        "SW1": (20, 58, 0, None), "SW2": (32, 58, 0, None), "SW3": (44, 58, 0, None),
    }, [], [
        (14, 12, "LED1 sits across Q10 (PNP) between P1 (= LINE+, beeped) and the R24/Q4 node.\n"
                 "Q9 (base via R25 270k from PIC RA2, pin 1, beeped) drives Q10 via R26.\n"
                 "SW1 (Einstellen): pulls RB3 (pin 9, also TP3) to GND (board editor).\n"
                 "SW2 (Lautst.): RB6/PGC to GND; SW3 (TUE): RB7/PGD (+TP21) to GND (board editor).\n"
                 "LED2: connections not traced yet."),
    ]),
    ("misc", "Parts whose function is not known yet", "A3", {
        "R7": (20, 20, 90, None), "Q8": (26, 20, 0, None), "R8": (40, 20, 0, None),
        "R9": (46, 24, 90, None), "Q7": (12, 30, 0, None), "NP2": (18, 40, 0, None),
        "R11": (80, 20, 90, None), "R17": (92, 20, 90, None), "D6": (26, 34, 0, None),
        "R3": (34, 28, 90, None),
    }, [], [
        (14, 12, "Q8 pulls RB0 low (emitter on the left GND trunk). Its base is driven from the Q7 collector\n"
                 "through R7 100k (R8 27k also on that node). R3 100k (to the Q7 base) and R5 also sit on RB0 (beeped).\n"
                 "Pull-ups to VDD: R5 27k on RB0, R9 10k on RB4, R13 15k on RB1, R8 27k on the Q7 collector (board editor).\n"
                 "Q7 emitter on GND; empty NP2 across Q7 B-E; Q7 base = R3/R6 node (beeped). R6 10k and D6 cathode on the NP1/v60 node.\n"
                 "RECEIVE: LINE+ -> C3 -> RX_AC (D6 clamp to GND) -> R6 10k -> Q7 -> R7 -> Q8 -> RB0/INT (R5 27k pull-up, R3 100k feedback to Q7 base) (beeped C3).\n"
                 "Everything below: placed on the board, connections still unknown."),
    ]),
]
SHEET_FILES = {s[0]: f"sheets/{s[0]}.kicad_sch" for s in SHEETS}

# parts not placed explicitly go onto the misc sheet in a grid
placed = {r for s in SHEETS for r in s[3]}
rest = sorted((r for r in B.PARTS if r not in placed),
              key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0)))
misc = [s for s in SHEETS if s[0] == "misc"][0][3]
for i, r in enumerate(rest):
    misc[r] = (14 + (i % 12) * 9, 40 + (i // 12) * 12, 0, None)

# where reference/value text goes when the default (right of body) collides with pins or wires
TEXTPOS = {"BR1": (-4.5, -4.5, "right"), "D1": "left", "J1": "left", "J3": "left", "JP1": "left", "Q4": "right", "U2": "above"}

def field_attrs(rot, mirror, just):
    """stored field angle and justification so that the text shows horizontal with the wanted
    justification: KiCad applies the symbol transform to fields and then makes them readable"""
    ang = 90 if rot in (90, 270) else 0
    flip = rot in (90, 180)
    if mirror == "y" and rot in (0, 180): flip = not flip
    if mirror == "x" and rot in (90, 270): flip = not flip
    if just in ("left", "right") and flip:
        just = "right" if just == "left" else "left"
    return ang, just

# PWR_FLAG (ERC: these nets are driven from outside the drawing) at these pin ends: pin -> rotation
PWR_FLAGS = {"BR1.3": 0, "BR1.4": 0, "Q4.2": 90}

# pins to mark no-connect in the schematic (Q3 tab = pin 4 is on EAR now: SOT-223 footprint has pad 4)
NO_CONNECT = {("U1", "3"), ("U1", "8"), ("TP6", "1"), ("TP7", "1")}   # beeped: no connection, 2026-12-13

def U():
    return str(uuid.uuid4())

# ------------------------------------------------------------------ geometry
def xform(px, py, x0, y0, rot, mirror):
    """lib point (y up) -> sheet point (y down)"""
    sx, sy = px, -py
    if rot == 90: sx, sy = sy, -sx
    elif rot == 180: sx, sy = -sx, -sy
    elif rot == 270: sx, sy = -sy, sx
    if mirror == "y": sx = -sx
    if mirror == "x": sy = -sy
    return x0 + sx, y0 + sy

def outward(angle, rot, mirror):
    """unit vector (sheet coords) pointing away from the body at a pin"""
    import math
    a = math.radians(angle)
    dx, dy = -round(math.cos(a)), round(math.sin(a))      # lib: pin points toward body; flip, y down
    ex, ey = xform(dx, -dy, 0, 0, rot, mirror)           # pass as lib vector (y up)
    return int(round(ex)), int(round(ey))

def snap(v):
    return round(v / C)

# ------------------------------------------------------------------ router
class Grid:
    def __init__(self, w_mm, h_mm):
        self.W, self.H = int(w_mm / C) + 1, int(h_mm / C) + 1
        self.block = set()          # cells nobody may enter
        self.owner = {}             # cell -> net (pins, labels, wire cells)
        self.wdir = defaultdict(set)  # cell -> {'h','v'} for wire cells
        self.node = {}              # cell -> net: wire corners / ends / pins (no crossing there)
        self.cross = set()          # cells where two nets cross

    def free_for(self, cell, net, d, prev_dir):
        if cell in self.block: return None
        i, j = cell
        if not (0 < i < self.W and 0 < j < self.H): return None
        o = self.owner.get(cell)
        if o is None:
            # keep a little distance to other nets' wires
            near = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if self.owner.get((i + dx, j + dy)) not in (None, net))
            return 2 * near
        if o == net: return 0
        # other net: only a straight perpendicular crossing over a plain wire cell
        if cell in self.node: return None
        dirs = self.wdir.get(cell, set())
        if not dirs or len(dirs) > 1: return None
        mine = "h" if d[1] == 0 else "v"
        if mine in dirs: return None
        if prev_dir is not None and prev_dir != d: return None
        return 6

    def route(self, start, targets, net):
        """A* from start cell to any target cell; returns list of cells"""
        if start in targets: return [start]
        tl = list(targets)
        def h(c):
            return min(abs(c[0] - t[0]) + abs(c[1] - t[1]) for t in tl[:200])
        openq = [(h(start), 0, start, None)]
        came, cost = {(start, None): None}, {(start, None): 0}
        DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        n = 0
        while openq:
            f, g, cell, d = heapq.heappop(openq)
            n += 1
            if n > 400000: break
            if cell in targets and cell != start:
                path = [cell]; key = (cell, d)
                while came[key] is not None:
                    key = came[key]; path.append(key[0])
                return path[::-1]
            if cost.get((cell, d), 1e9) < g: continue
            for nd in DIRS:
                if d is not None and nd == (-d[0], -d[1]): continue
                nc = (cell[0] + nd[0], cell[1] + nd[1])
                # a crossing must continue straight: entering a foreign wire cell then turning is barred
                extra = self.free_for(nc, net, nd, None)
                if extra is None and (nc not in targets or nc in self.block): continue
                if self.owner.get(cell) not in (None, net) and d is not None and nd != d: continue
                ng = g + 1 + (3 if (d is not None and nd != d) else 0) + (extra or 0)
                key = (nc, nd)
                if ng < cost.get(key, 1e9):
                    cost[key] = ng; came[key] = (cell, d)
                    heapq.heappush(openq, (ng + h(nc), ng, nc, nd))
        return None

    def commit(self, path, net):
        for k, c in enumerate(path):
            if self.owner.get(c) not in (None, net):
                self.block.add(c)          # a crossing: nobody may use this cell again
                self.cross.add(c)
            else:
                self.owner[c] = net
            if k > 0:
                a = path[k - 1]
                o = "h" if a[1] == c[1] else "v"
                self.wdir[c].add(o); self.wdir[a].add(o)
        # corners and ends are nodes
        segs = to_segments(path)
        for s, e in segs:
            self.node[s] = net; self.node[e] = net

def to_segments(path):
    if len(path) < 2: return []
    segs, s = [], path[0]
    for k in range(1, len(path) - 1):
        a, b, c = path[k - 1], path[k], path[k + 1]
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            segs.append((s, b)); s = b
    segs.append((s, path[-1]))
    return segs

def junctions(wires, pinpts):
    """points where three or more connections meet: wire ends, wires passing through an end, pins"""
    deg = defaultdict(int)
    for s, e in wires:
        if s != e:
            deg[s] += 1; deg[e] += 1
    ends = set(deg)
    for s, e in wires:
        if s == e: continue
        rng = ([(s[0], j) for j in range(min(s[1], e[1]) + 1, max(s[1], e[1]))] if s[0] == e[0]
               else [(i, s[1]) for i in range(min(s[0], e[0]) + 1, max(s[0], e[0]))])
        for c in rng:
            if c in ends: deg[c] += 2
    for c in pinpts:
        if c in ends: deg[c] += 1
    return [c for c, d in deg.items() if d >= 3]

# ------------------------------------------------------------------ s-expression writers
def fnt(size=1.27, justify=None, hide=False):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return f"(effects (font (size {size} {size})){j}{h})"

def prop(name, val, x, y, rot=0, justify=None, hide=False, size=1.27):
    return f'\t\t(property "{name}" "{val}" (at {x:.2f} {y:.2f} {rot}) {fnt(size, justify, hide)})\n'

def sym_text(lib_id, ref, value, fp, x, y, rot, mirror, path, refpos, valpos, power=False, extra=""):
    m = f"\n\t\t(mirror {mirror})" if mirror else ""
    s = (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {x:.2f} {y:.2f} {rot}){m}\n\t\t(unit 1)\n'
         f'\t\t(exclude_from_sim no)\n\t\t(in_bom {"no" if power or lib_id == "Connector:TestPoint" else "yes"})\n\t\t(on_board {"no" if power else "yes"})\n'
         f'\t\t(dnp no)\n\t\t(uuid "{U()}")\n')
    s += prop("Reference", ref, *refpos, hide=power)
    s += prop("Value", value, *valpos, hide=(not power) and value == ref)
    s += prop("Footprint", fp, x, y, hide=True)
    s += prop("Datasheet", "", x, y, hide=True)
    s += extra
    s += (f'\t\t(instances\n\t\t\t(project "{PROJECT}"\n\t\t\t\t(path "{path}"\n'
          f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return s

def wire_text(a, b):
    return (f'\t(wire (pts (xy {a[0]*C:.2f} {a[1]*C:.2f}) (xy {b[0]*C:.2f} {b[1]*C:.2f}))'
            f' (stroke (width 0) (type default)) (uuid "{U()}"))\n')

def junction_text(c):
    return f'\t(junction (at {c[0]*C:.2f} {c[1]*C:.2f}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))\n'

def label_text(kind, name, c, d, shape="bidirectional"):
    """d = direction the label text runs away from the connection point"""
    rot = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[d]
    just = "left" if d in ((1, 0), (0, -1)) else "right"
    if kind == "label":
        return (f'\t(label "{name}" (at {c[0]*C:.2f} {c[1]*C:.2f} {rot}) '
                f'{fnt(1.27, just + " bottom")} (uuid "{U()}"))\n')
    return (f'\t({kind} "{name}" (shape {shape}) (at {c[0]*C:.2f} {c[1]*C:.2f} {rot}) '
            f'{fnt(1.27, just)} (uuid "{U()}"))\n')

def text_text(t, x, y, size=1.5):
    t = t.replace('"', "'").replace("\n", "\\n")
    return f'\t(text "{t}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) {fnt(size, "left top")} (uuid "{U()}"))\n'

PAPER = {"A4": (297, 210), "A3": (420, 297)}

# ------------------------------------------------------------------ build one sheet
def build_sheet(name, title, paper, place, power_groups, notes, nets_of_pin, hier_nets, geo, path):
    W, H = PAPER[paper]
    grid = Grid(W, H)
    body = []                 # s-expression chunks
    pins = {}                 # "REF.N" -> (cell, outward)
    # ---- symbols
    for ref, (gx, gy, rot, mir) in place.items():
        lib_id, value, fp, _p, note = B.PARTS[ref]
        g = geo[lib_id]
        x0, y0 = gx * G, gy * G
        for p in g["pins"]:
            ex, ey = xform(p["x"], p["y"], x0, y0, rot, mir)
            ox, oy = outward(p["angle"], rot, mir)
            cell = (snap(ex), snap(ey))
            pins[f"{ref}.{p['num']}"] = (cell, (ox, oy))
            # pin line cells (from endpoint toward body) are blocked
            L = int(round(p["len"] / C))
            for k in range(1, L + 1):
                grid.block.add((cell[0] - ox * k, cell[1] - oy * k))
        bx0, by0, bx1, by1 = g["body"]
        for p in g["pins"]:
            a = int(p["angle"]) % 360
            if a == 0: bx0 = max(bx0, p["x"] + C)
            elif a == 180: bx1 = min(bx1, p["x"] - C)
            elif a == 90: by0 = max(by0, p["y"] + C)
            elif a == 270: by1 = min(by1, p["y"] - C)
        corners = [xform(bx0, by0, x0, y0, rot, mir), xform(bx1, by1, x0, y0, rot, mir)]
        xa, xb = sorted(c[0] for c in corners); ya, yb = sorted(c[1] for c in corners)
        for i in range(snap(xa), snap(xb) + 1):
            for j in range(snap(ya), snap(yb) + 1):
                grid.block.add((i, j))
        # reference / value text: right of the body (default), above/below for horizontal 2-pin parts
        horiz = all(pins[f"{ref}.{p['num']}"][1][1] == 0 for p in g["pins"]) and len(g["pins"]) == 2
        mode = TEXTPOS.get(ref) or ("mcu" if lib_id.startswith("MCU") else "above" if horiz else "right")
        cy = (ya + yb) / 2
        if isinstance(mode, tuple):
            dx, dy, jm = mode
            refpos, valpos = (x0 + dx, y0 + dy - 1.8, jm), (x0 + dx, y0 + dy, jm)
        elif mode == "mcu":
            refpos, valpos = (xa, ya - 1.5, "left"), (xa, yb + 2.5, "left")
        elif mode == "above":
            refpos, valpos = ((xa + xb) / 2, ya - 2.8, None), ((xa + xb) / 2, ya - 1.0, None)
        elif mode == "below":
            refpos, valpos = ((xa + xb) / 2, yb + 2.2, None), ((xa + xb) / 2, yb + 4.0, None)
        elif mode == "left":
            refpos, valpos = (xa - 1.0, cy - 0.8, "right"), (xa - 1.0, cy + 1.0, "right")
        else:
            refpos, valpos = (xb + 1.0, cy - 0.8, "left"), (xb + 1.0, cy + 1.0, "left")
        for (tx, ty, j), txt in ((refpos, ref), (valpos, value)):
            wlen = len(txt) * 1.05
            x1 = tx if j == "left" else tx - wlen if j == "right" else tx - wlen / 2
            for i in range(snap(x1), snap(x1 + wlen) + 1):
                for jj in range(snap(ty - 1.3), snap(ty) + 1):
                    grid.block.add((i, jj))
        s = sym_text(lib_id, ref, value, fp, x0, y0, rot, mir, path, refpos[:2], valpos[:2])
        for key, txt, (tx, ty, j) in (("Reference", ref, refpos), ("Value", value, valpos)):
            ang, jj = field_attrs(rot, mir, j)
            s = s.replace(f'(property "{key}" "{txt}" (at {tx:.2f} {ty:.2f} 0) {fnt()})',
                          f'(property "{key}" "{txt}" (at {tx:.2f} {ty:.2f} {ang}) {fnt(1.27, jj)})')
        body.append(s)
    # two pin ends on one cell are connected by KiCad: report it (move the part in SHEETS)
    seen = {}
    for pn, (cell, _o) in pins.items():
        if cell in seen and nets_of_pin.get(pn) != nets_of_pin.get(seen[cell]):
            print(f"  !! {name}: pins {seen[cell]} and {pn} touch at the same point: move one part")
        seen.setdefault(cell, pn)
    # pin endpoints belong to their net (or to a unique dummy net when unknown)
    for pn, (cell, _o) in pins.items():
        net = nets_of_pin.get(pn) or ("?" + pn)
        grid.owner[cell] = net; grid.node[cell] = net
        grid.block.discard(cell)
    # notes
    for gx, gy, t in notes:
        body.append(text_text(t, gx * G, gy * G))
        for i in range(snap(gx * G), snap(gx * G + 0.95 * max(len(l) for l in t.split("\n")))):
            for j in range(snap(gy * G) - 1, snap(gy * G + 2.2 * (t.count("\n") + 1)) + 1):
                grid.block.add((i, j))
    # ---- group pins by net
    by_net = defaultdict(list)
    for pn in pins:
        n = nets_of_pin.get(pn)
        if n: by_net[n].append(pn)
    wired_power = {}
    for grp in power_groups:
        for pn in grp: wired_power[pn] = grp[0]
    wires, labels, extra_syms, unrouted = [], [], [], []
    stubcells = {}
    pwr_count = [0]

    def stub(pn, length, net):
        """claim a straight stub out of a pin; returns its end cell or None"""
        (c0, o) = pins[pn]
        cells = [(c0[0] + o[0] * k, c0[1] + o[1] * k) for k in range(0, length + 1)]
        for c in cells[1:]:
            if c in grid.block or grid.owner.get(c) is not None:
                return None
        grid.commit(cells, net)
        wires.append((cells[0], cells[-1]))
        stubcells.setdefault(pn, set()).update(cells)
        return cells[-1]

    def power_symbol(net, pn):
        (c0, o) = pins[pn]
        end = stub(pn, 2, net)
        if end is None:
            for L in (1, 3, 4):
                end = stub(pn, L, net)
                if end: break
        if end is None:
            unrouted.append((net, pn)); return
        lib = POWER[net]
        if net == "GND":
            rot = {(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): 270}[o]
        else:
            rot = {(0, -1): 0, (0, 1): 180, (1, 0): 270, (-1, 0): 90}[o]
        pwr_count[0] += 1
        x, y = end[0] * C, end[1] * C
        vy = y + (3.2 if (net == "GND" and o == (0, 1)) else -3.2 if o == (0, -1) else 0)
        vx = x + (3.5 if o == (1, 0) else -3.5 if o == (-1, 0) else 0)
        extra_syms.append(sym_text(lib, f"#PWR{name[:3].upper()}{pwr_count[0]:03d}", net, "", x, y, rot, None,
                                   path, (x, y), (vx, vy), power=True))
        for k in range(1, 4):
            grid.block.add((end[0] + o[0] * k, end[1] + o[1] * k))
            grid.block.add((end[0] + o[0] * k + o[1], end[1] + o[1] * k + o[0]))
            grid.block.add((end[0] + o[0] * k - o[1], end[1] + o[1] * k - o[0]))

    def label_at(kind, net, pn, length=2):
        for L in (length, length + 1, length + 2, 1):
            end = stub(pn, L, net)
            if end is not None:
                o = pins[pn][1]
                labels.append(label_text(kind, net, end, o))
                # keep the text area clear
                for k in range(1, len(net) + 3):
                    grid.block.add((end[0] + o[0] * k, end[1] + o[1] * k))
                return True
        unrouted.append((net, pn)); return False

    # power nets: one symbol per pin, except wired power groups (one symbol for the group)
    for net in POWER:
        for pn in sorted(by_net.get(net, [])):
            if pn in wired_power and wired_power[pn] != pn: continue
            power_symbol(net, pn)
    # hierarchical labels first (they need a free stub), then route
    route_nets = []
    for net, pl in by_net.items():
        if net in POWER: continue
        if net in hier_nets:
            # label on the pin that points most to the sheet edge
            pn = sorted(pl, key=lambda p: -abs(pins[p][1][0]))[0]
            label_at("hierarchical_label", net, pn, 3)
        if len(pl) > 1:
            route_nets.append(net)
        elif net not in hier_nets:
            label_at("label", net, pl[0], 2)
    for grp in power_groups:
        route_nets.append(("PWR", tuple(grp)))
    def span(n):
        pl = by_net[n] if not isinstance(n, tuple) else list(n[1])
        xs = [pins[p][0][0] for p in pl]; ys = [pins[p][0][1] for p in pl]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))
    route_nets.sort(key=span)
    for n in route_nets:
        if isinstance(n, tuple):
            pl = list(n[1]); net = nets_of_pin[pl[0]]
        else:
            pl = by_net[n]; net = n
        tree = {pins[pl[0]][0]} | stubcells.get(pl[0], set())
        todo = pl[1:]
        todo = sorted(todo, key=lambda p: min(abs(pins[p][0][0] - t[0]) + abs(pins[p][0][1] - t[1]) for t in tree))
        ok = True
        for pn in todo:
            st = pins[pn][0]
            if st in tree: continue
            path_ = grid.route(st, tree, net)
            if path_ is None:
                unrouted.append((net, pn)); ok = False
                label_at("label", net, pn, 2)
                continue
            grid.commit(path_, net)
            for s, e in to_segments(path_):
                wires.append((s, e))
            tree |= set(path_) | stubcells.get(pn, set())
        if ok and not isinstance(n, tuple) and net not in hier_nets:
            # name tag on the longest horizontal wire of the net
            best = None
            for s, e in wires:
                if grid.owner.get(s) == net and grid.owner.get(e) == net and s != e:
                    ln = abs(e[0] - s[0]) + abs(e[1] - s[1]) + (2 if s[1] == e[1] else 0)
                    if ln >= 2 and (best is None or ln > best[0]): best = (ln, s, e)
            if best:
                _l, a, b = best
                horiz = a[1] == b[1]
                if horiz:
                    a, b = min(a, b), max(a, b); d = (1, 0)
                    cand = [(i, a[1]) for i in range(a[0] + 1, b[0])]
                    cand.sort(key=lambda c: abs(c[0] - (a[0] + min(4, (b[0] - a[0]) // 2))))
                else:
                    a, b = max(a, b, key=lambda c: c[1]), min(a, b, key=lambda c: c[1]); d = (0, -1)
                    cand = [(a[0], j) for j in range(a[1] - 1, b[1], -1)]
                cand = [c for c in cand if c not in grid.cross and c not in grid.node]
                if cand:
                    labels.append(label_text("label", net, cand[0], d))
                else:
                    label_at("label", net, pl[0], 2)
            else:
                if not any(net in l for l in labels):
                    label_at("label", net, pl[0], 2)
    for k, (pn, frot) in enumerate(PWR_FLAGS.items()):
        if pn in pins:
            c = pins[pn][0]
            extra_syms.append(sym_text("power:PWR_FLAG", f"#FLG{k + 1:02d}", "PWR_FLAG", "", c[0] * C, c[1] * C, frot,
                                       None, path, (c[0] * C, c[1] * C), (c[0] * C, c[1] * C - 4), power=True)
                              .replace('(property "Value" "PWR_FLAG" (at', '(property "Value" "PWR_FLAG" (hide yes) (at', 1))
    # no-connect flags
    for ref, pn_ in NO_CONNECT:
        k = f"{ref}.{pn_}"
        if k in pins:
            c = pins[k][0]
            body.append(f'\t(no_connect (at {c[0]*C:.2f} {c[1]*C:.2f}) (uuid "{U()}"))\n')
    # junctions: points where 3 or more wire ends / pass-throughs / pins meet
    junc = junctions(wires, {c for c, o in pins.values()})
    text = "".join(body) + "".join(extra_syms)
    text += "".join(wire_text(s, e) for s, e in wires if s != e)
    text += "".join(junction_text(c) for c in junc)
    text += "".join(labels)
    if os.environ.get("GEN_SCH_DUMP"):          # debugging: pins and wires of every sheet
        json.dump({"pins": {k: list(v[0]) for k, v in pins.items()}, "wires": [list(a) + list(b) for a, b in wires],
                   "labels": [[n, list(c)] for n, c in getattr(build_sheet, "_labels", [])]},
                  open(os.path.join(HERE, f".dump_{name}.json"), "w"))
    return text, unrouted

# ------------------------------------------------------------------ main
def main():
    old = open(os.path.join(KDIR, "ritto7630.kicad_sch")).read()
    cache = os.path.join(HERE, "lib_symbols.cache")
    if "(lib_symbols" in old and "(sheet\n" not in old and "(sheet " not in old:
        open(cache, "w").write(libgeom.lib_block(old))
    lib = open(cache).read()
    # power symbols from the KiCad library
    pw = open("/usr/share/kicad/symbols/power.kicad_sym").read()
    pblocks = ""
    for n in ("GND", "VDD", "VCC", "PWR_FLAG"):
        i = pw.index(f'\t(symbol "{n}"')
        depth = 0
        for j in range(i, len(pw)):
            if pw[j] == "(": depth += 1
            elif pw[j] == ")":
                depth -= 1
                if depth == 0: break
        blk = pw[i:j + 1].replace(f'(symbol "{n}"', f'(symbol "power:{n}"', 1)
        pblocks += "\t" + blk.replace("\n", "\n\t") + "\n"
    lib_full = lib.rstrip()[:-1] + pblocks + "\t)\n"
    geo = libgeom.geometry(lib_full)

    nets = json.load(open(os.path.join(HERE, "nets_resolved.json")))
    nets_of_pin = {}
    for n, d in nets.items():
        for p in d["pins"]:
            if "?" not in p: nets_of_pin[p] = n
    sheet_of = {}
    for s in SHEETS:
        for r in s[3]: sheet_of[r] = s[0]
    hier = defaultdict(set)    # sheet -> nets needing hierarchical labels
    net_sheets = defaultdict(set)
    for pn, n in nets_of_pin.items():
        if n in POWER: continue
        net_sheets[n].add(sheet_of[pn.split(".")[0]])
    for n, ss in net_sheets.items():
        if len(ss) > 1:
            for s in ss: hier[s].add(n)

    os.makedirs(os.path.join(KDIR, "sheets"), exist_ok=True)
    report = []
    sheet_uuids = {s[0]: U() for s in SHEETS}
    for k, (name, title, paper, place, pgroups, notes) in enumerate(SHEETS):
        path = f"/{ROOT_UUID}/{sheet_uuids[name]}"
        body, unrouted = build_sheet(name, title, paper, place, pgroups, notes, nets_of_pin, hier[name], geo, path)
        su = U()
        txt = (f'(kicad_sch\n\t(version 20250610)\n\t(generator "gen_sch.py")\n\t(generator_version "10.0")\n'
               f'\t(uuid "{su}")\n\t(paper "{paper}")\n'
               f'\t(title_block\n\t\t(title "{title}")\n\t\t(company "Ritto Wohntelefon 7630, board 7630.0.006.16 (reverse engineered)")\n'
               f'\t\t(comment 1 "generated by tools/kicad/gen_sch.py from board_data.py - edit the data, not this file")\n\t)\n'
               + lib_full + body + "\t(embedded_fonts no)\n)\n")
        open(os.path.join(KDIR, SHEET_FILES[name]), "w").write(txt)
        report.append((name, unrouted))
    # ---- root
    root_layout = {"bus_supply": (25, 30, 55, 40), "ed_input": (25, 110, 55, 28), "mcu": (130, 70, 60, 55),
                   "tx": (230, 25, 55, 30), "audio": (230, 75, 55, 35), "ui": (230, 130, 55, 30),
                   "misc": (130, 150, 60, 25)}
    root_layout = {k: tuple(round(v / G) * G for v in t) for k, t in root_layout.items()}
    centers = {s: (x + w / 2, y + h / 2) for s, (x, y, w, h) in root_layout.items()}
    grid = Grid(420, 297)
    sheet_pins = defaultdict(list)   # sheet -> [(net, side)]
    for n, ss in net_sheets.items():
        if len(ss) < 2: continue
        for s in ss:
            others = [centers[o] for o in ss if o != s]
            ox = sum(c[0] for c in others) / len(others)
            side = "right" if ox > centers[s][0] else "left"
            sheet_pins[s].append((n, side))
    # a sheet pin outside its box is pulled onto the box edge by KiCad and shorts to its neighbour:
    # grow each box to fit its longest pin column (plus room for the title text)
    for s, (x, y, w, h) in list(root_layout.items()):
        n = max([sum(1 for _n, sd in sheet_pins[s] if sd == side) for side in ("left", "right")])
        need = round((5.08 + n * 2.54 + 7.62) / G) * G
        if need > h:
            root_layout[s] = (x, y, w, need)
    for s, (x, y, w, h) in root_layout.items():
        for i in range(snap(x), snap(x + w) + 1):
            for j in range(snap(y) - 2, snap(y + h) + 2):
                grid.block.add((i, j))
    root_body, pinpos = "", defaultdict(list)
    titles = ""
    for k, (name, title, paper, *_r) in enumerate(SHEETS):
        x, y, w, h = root_layout[name]
        pins_txt = ""
        sides = {"left": [], "right": []}
        for n, side in sorted(sheet_pins[name]): sides[side].append(n)
        for side, lst in sides.items():
            for i, n in enumerate(lst):
                py = y + 5.08 + i * 2.54
                px = x if side == "left" else x + w
                ang = 180 if side == "left" else 0
                just = "left" if side == "left" else "right"
                pins_txt += (f'\t\t(pin "{n}" bidirectional (at {px:.2f} {py:.2f} {ang}) (uuid "{U()}") '
                             f'{fnt(1.27, just)})\n')
                cell = (snap(px), snap(py))
                o = (-1, 0) if side == "left" else (1, 0)
                pinpos[n].append((cell, o))
                grid.owner[cell] = n; grid.node[cell] = n; grid.block.discard(cell)
        titles += text_text(title, x + 2, y + h - 5, 1.27)
        root_body += (f'\t(sheet\n\t\t(at {x:.2f} {y:.2f})\n\t\t(size {w:.2f} {h:.2f})\n\t\t(exclude_from_sim no)\n'
                      f'\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(fields_autoplaced yes)\n'
                      f'\t\t(stroke (width 0.1524) (type solid))\n\t\t(fill (color 0 0 0 0.0000))\n'
                      f'\t\t(uuid "{sheet_uuids[name]}")\n'
                      f'\t\t(property "Sheetname" "{name}" (at {x:.2f} {y - 0.71:.2f} 0) {fnt(1.5, "left bottom")})\n'
                      f'\t\t(property "Sheetfile" "{SHEET_FILES[name]}" (at {x:.2f} {y + h + 0.59:.2f} 0) {fnt(1.27, "left top")})\n'
                      + pins_txt +
                      f'\t\t(instances\n\t\t\t(project "{PROJECT}"\n\t\t\t\t(path "/{ROOT_UUID}" (page "{k + 2}"))\n\t\t\t)\n\t\t)\n\t)\n')
    # root wiring: stub out of every sheet pin, then route the stubs together
    wires, labels, unr_root = [], [], []
    for n, lst in pinpos.items():
        for cell, o in lst:
            cells = [(cell[0] + o[0] * k, cell[1] + o[1] * k) for k in range(0, 3)]
            grid.commit(cells, n); wires.append((cells[0], cells[-1]))
            grid.block.add(cells[1])
    for n in sorted(pinpos, key=lambda n: len(pinpos[n])):
        lst = pinpos[n]
        tree = {(lst[0][0][0] + lst[0][1][0] * 2, lst[0][0][1] + lst[0][1][1] * 2)}
        for cell, o in lst[1:]:
            st = (cell[0] + o[0] * 2, cell[1] + o[1] * 2)
            if st in tree: continue
            p = grid.route(st, tree, n)
            if p is None:
                unr_root.append(n); labels.append(label_text("label", n, st, o)); continue
            grid.commit(p, n); wires += to_segments(p); tree |= set(p)

        a = (lst[0][0][0] + lst[0][1][0] * 2, lst[0][0][1])
        labels.append(label_text("label", n, a, lst[0][1]) if False else "")
    junc = junctions(wires, set())
    note = ("Ritto Wohntelefon 7630/x0, board 7630.0.006.16 (HW:16), reverse engineered.\n"
            "Generated by tools/kicad/gen_sch.py from tools/kicad/board_data.py: edit the data, then regenerate.\n"
            "Connections are from bench measurements (docs/measurements.md) or from the photos;\n"
            "see docs/kicad_re_status.md for which is which. Unconnected pins = not traced yet.\n"
            "GND, VDD and LINE+ (rectified bus) are global power nets.")
    root = (f'(kicad_sch\n\t(version 20250610)\n\t(generator "gen_sch.py")\n\t(generator_version "10.0")\n'
            f'\t(uuid "{ROOT_UUID}")\n\t(paper "A3")\n'
            f'\t(title_block\n\t\t(title "Ritto TwinBus Wohntelefon 7630 - overview")\n'
            f'\t\t(comment 1 "generated by tools/kicad/gen_sch.py")\n\t)\n'
            f'\t(lib_symbols\n\t)\n' + root_body
            + "".join(wire_text(s, e) for s, e in wires if s != e)
            + "".join(junction_text(c) for c in junc) + "".join(labels)
            + titles + text_text(note, 25, 200, 2.0)
            + f'\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)\n\t(embedded_fonts no)\n)\n')
    open(os.path.join(KDIR, "ritto7630.kicad_sch"), "w").write(root)
    for name, unr in report:
        print(f"{name:11s} unrouted: {unr if unr else 'none'}")
    print("root        unrouted:", unr_root or "none")

if __name__ == "__main__":
    main()
