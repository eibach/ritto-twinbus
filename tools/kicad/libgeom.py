"""Pin and body geometry of the symbols embedded in a .kicad_sch lib_symbols block (lib units, y up)."""
from sexpr import parse, find, first

def lib_block(sch_text):
    i = sch_text.index("\t(lib_symbols")
    depth = 0
    for j in range(i, len(sch_text)):
        if sch_text[j] == "(": depth += 1
        elif sch_text[j] == ")":
            depth -= 1
            if depth == 0:
                return sch_text[i:j + 1]

def geometry(lib_text):
    tree = parse(lib_text)
    out = {}
    for sym in find(tree, "symbol"):
        name = sym[1]
        pins, pts = [], []
        def walk(n):
            for c in n:
                if not isinstance(c, list) or not c: continue
                if c[0] == "pin":
                    at = first(c, "at"); ln = first(c, "length")
                    num = first(c, "number")[1]; nm = first(c, "name")[1]
                    x, y, a = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0
                    L = float(ln[1]) if ln else 2.54
                    hidden = any(isinstance(h, list) and h and h[0] == "hide" for h in c) or "hide" in c
                    pins.append({"num": str(num), "name": str(nm), "x": x, "y": y, "angle": a, "len": L,
                                 "type": c[1]})
                elif c[0] in ("rectangle",):
                    s, e = first(c, "start"), first(c, "end")
                    pts.extend([(float(s[1]), float(s[2])), (float(e[1]), float(e[2]))])
                elif c[0] in ("polyline", "bezier"):
                    for xy in find(first(c, "pts"), "xy"):
                        pts.append((float(xy[1]), float(xy[2])))
                elif c[0] == "circle":
                    ce, r = first(c, "center"), float(first(c, "radius")[1])
                    pts.extend([(float(ce[1]) - r, float(ce[2]) - r), (float(ce[1]) + r, float(ce[2]) + r)])
                elif c[0] == "arc":
                    for k in ("start", "mid", "end"):
                        q = first(c, k); pts.append((float(q[1]), float(q[2])))
                elif c[0] == "symbol":
                    walk(c)
        walk(sym)
        if pts:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            body = (min(xs), min(ys), max(xs), max(ys))
        else:
            body = (0, 0, 0, 0)
        out[str(name)] = {"pins": pins, "body": body}
    return out
