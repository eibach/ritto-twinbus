#!/usr/bin/env python3
"""Offline FM0 decoder for twinbus_rx logs (needs RAW lines, i.e. logger run with --raw).

Repairs two defects of weak / DC-shifted signals before decoding:
  1. glitch pairs: a level shorter than GLITCH_US is merged with its neighbours (prev + glitch + next);
  2. slicing offset: when the comparator threshold is off-centre, every high level is longer and every
     low level shorter by the same amount (or vice versa). The offset is estimated per segment from
     consecutive pairs and removed, so that each level keeps its own length but the pair sum stays.
Then H is measured from the preamble (preamble_h(), same rule as the firmware; stations differ by >10 %)
and levels are classified in half-cells H (nominal 31.25 us): 1 -> '1', 2 -> '2', 3 -> '3', ~7 -> 'G' (group
separator, 213 us), other -> 'x'. FM0 bits: '2' -> 0, '11' -> 1, '3' -> '|', 'G' -> '#'.
Words of 11 bits between separators are named A = 11111111000, B = 11110000000.

usage: decode_esp_log.py LOG [--pkt N ...] [--units]
"""
import argparse, re

H = 31.25
GLITCH_US = 12
NAMES = {"11111111000": "A", "11110000000": "B"}


def parse(path):
    pk, cur = [], None
    for line in open(path, errors="replace"):
        m = re.search(r"\b(PKT|NOISE) (\d+) t=([\d.]+) ms", line)
        if m:
            cur = {"kind": m.group(1), "n": int(m.group(2)), "t": float(m.group(3)) / 1000, "first": None, "raw": []}
            pk.append(cur)
            continue
        if cur is None:
            continue
        m = re.search(r"RAW first=(-?\d+)", line)
        if m:
            cur["first"] = int(m.group(1))
        m = re.search(r"RAW (?:first=-?\d+)?\s*([\d,]+)\s*$", line)
        if m:
            cur["raw"] += [int(x) for x in m.group(1).split(",") if x]
    return pk


def deglitch(raw, first):
    lv = [(d, (first + i) % 2) for i, d in enumerate(raw)]
    out = []
    i = 0
    while i < len(lv):
        d, l = lv[i]
        if d < GLITCH_US and out and i + 1 < len(lv):
            pd, pl = out.pop()
            out.append((pd + d + lv[i + 1][0], pl))      # glitch + following level belong to the previous level
            i += 2
            continue
        out.append((d, l))
        i += 1
    return out


def unskew(lv, win=16):
    """remove the slicing offset: high levels are d - s, low levels d + s, s estimated in a sliding window"""
    res = []
    for i, (d, l) in enumerate(lv):
        a, b = max(0, i - win), min(len(lv), i + win)
        hi = [x for x, y in lv[a:b] if y == 1 and x < 4.5 * H]
        lo = [x for x, y in lv[a:b] if y == 0 and x < 4.5 * H]
        s = 0.0
        if hi and lo:
            # in FM0 both polarities carry the same mix of 1H/2H/3H on average; the difference is the skew
            s = (sum(hi) / len(hi) - sum(lo) / len(lo)) / 2
        res.append((d - s if l == 1 else d + s, l))
    return res


def preamble_h(lv, min_run=16):
    """mean of the first run of >= min_run levels of 40..100 us (each within 25 % of the level two before) / 2"""
    d = [x for x, _ in lv]
    start = n = 0
    for i, x in enumerate(d):
        ok = 40 <= x <= 100 and (n < 2 or 0.75 <= x / d[i - 2] <= 4 / 3)
        if ok:
            if n == 0:
                start = i
            n += 1
        elif n >= min_run:
            break
        else:
            n = 0
    if n < min_run:
        return H
    m = min(n - 2, 64) & ~1
    h = sum(d[start + 2:start + 2 + m]) / (2 * m)
    return h if 26 <= h <= 42 else H


def units(lv, h=H):
    u = []
    for d, _ in lv:
        x = d / h
        u.append("1" if 0.6 <= x < 1.5 else "2" if x < 2.3 and x >= 1.5 else "3" if 2.3 <= x < 3.6
                 else "G" if 5.5 <= x < 8 else "x")
    return "".join(u)


def fm0(u):
    b, i = [], 0
    while i < len(u):
        c = u[i]
        if c == "2": b.append("0")
        elif c == "3": b.append("|")
        elif c == "G": b.append("#")
        elif c == "1" and i + 1 < len(u) and u[i + 1] == "1": b.append("1"); i += 1
        else: b.append("?")
        i += 1
    return "".join(b)


def words(bits):
    parts = re.split(r"[|#]", bits)
    pre, ws = parts[0], parts[1:]
    return pre, ["".join(NAMES.get(w, "?")) if len(w) == 11 else f"{{{w}}}" for w in ws]


def code(seq):
    """4 groups of 9 words -> 0xG1G2G3G4 (B = 1, LSB first, 9th word = even parity); '' if not 36 A/B words"""
    if len(seq) < 36 or "?" in seq[:36]:
        return ""
    c, bad = 0, ""
    for g in range(4):
        grp = seq[9 * g:9 * g + 9]
        c = (c << 8) | sum(1 << b for b in range(8) if grp[b] == "B")
        if grp.count("B") % 2:
            bad += str(g + 1)
    return f" 0x{c:08X}" + (f" PARITY!{bad}" if bad else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--pkt", type=int, nargs="*")
    ap.add_argument("--units", action="store_true", help="print the unit string too")
    a = ap.parse_args()
    prev = None
    for p in parse(a.log):
        if a.pkt and p["n"] not in a.pkt:
            continue
        if not p["raw"] or p["first"] is None:
            continue
        lv = unskew(deglitch(p["raw"], p["first"]))
        h = preamble_h(lv)
        u = units(lv, h)
        bits = fm0(u)
        pre, ws = words(bits)
        dt = "" if prev is None else f"+{p['t'] - prev:.2f}"
        prev = p["t"]
        good = sum(1 for w in ws if w in ("A", "B"))
        seq = "".join(w if w in ("A", "B") else "?" for w in ws)
        print(f"{p['kind']} {p['n']:3d} {p['t']:8.2f}s {dt:>8s} H {h:4.1f} levels {len(lv):4d} bad {u.count('x'):3d} "
              f"pre {len(pre):3d} words {len(ws):2d} ok {good:2d} | " + " ".join(seq[i:i + 9] for i in range(0, len(seq), 9))
              + code(seq))
        if a.units:
            print("   units", u)
            print("   bits ", bits)


if __name__ == "__main__":
    main()
