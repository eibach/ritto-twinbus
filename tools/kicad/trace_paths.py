"""Follow copper on the photos between known endpoints and write polylines (photo px).

Needs opencv, numpy, scikit-image.  Output: traces_px.json
  [{"layer": "B.Cu"|"F.Cu", "net": name, "pts": [[x,y],...], "fit": "copper"|"straight"}]
Back copper: back_warped_into_front_coords.png (already in front-photo coordinates).
Front copper: front_clahe.png.  Copper under the solder mask is lighter green than the bare
laminate, so a local-contrast mask of the green channel finds most traces.
"""
import json, os, sys
import cv2, numpy as np
from skimage.graph import route_through_array

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import board_data as B
from resolve import resolve

MANUAL = getattr(B, "MANUAL_TRACKS", [])     # drawn in the board editor (import_pcb_edits.py)
VIAS = json.load(open(os.path.join(ROOT, "derived/registration/vias_all.json")))

def copper_mask(path, sigma=15, thr=5):
    im = cv2.imread(path)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    g = im[..., 1].astype(np.float32)
    bg = cv2.GaussianBlur(g, (0, 0), sigma)
    green = (hsv[..., 0] > 35) & (hsv[..., 0] < 95) & (hsv[..., 1] > 60)
    m = (((g - bg) > thr) & green).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return m

def front_mask():
    """front copper from the evenly lit photo (front_contrast2.jpg): copper under the mask is
    brighter than the surrounding green laminate."""
    im = cv2.imread(os.path.join(ROOT, "derived/front_contrast2_warped.png"))
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    H, S, V = [hsv[..., i].astype(np.float32) for i in range(3)]
    green = (H > 35) & (H < 95) & (S > 60)
    w = green.astype(np.float32)
    bg = cv2.GaussianBlur(V * w, (0, 0), 25) / np.maximum(cv2.GaussianBlur(w, (0, 0), 25), 1e-3)
    m = (((V - bg) > 10) & green).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

def norm(e):
    return e if (e.startswith("v") and e[1:].isdigit()) or "." in e else e + ".1"

PADS_PX = {}
if os.path.exists(os.path.join(HERE, "pads_px.json")):     # pad centres of the last build
    for _p in json.load(open(os.path.join(HERE, "pads_px.json"))):
        x0, y0, x1, y1 = _p["box"]
        PADS_PX.setdefault(_p["pad"], ((x0 + x1) / 2, (y0 + y1) / 2))

def pad_xy(ref_pin):
    ref, pin = ref_pin.split(".") if "." in ref_pin else (ref_pin, "1")
    if pin in B.PARTS[ref][3]:
        return B.PARTS[ref][3][pin]
    return PADS_PX[f"{ref}.{pin}"]     # pad numbers without a photo pin (buttons: 1,1,2,2)

def xy(e):
    return tuple(VIAS[e]) if e in VIAS else pad_xy(e)

def route(mask, a, b, step=2, block=None, end_r=9):
    """cheapest path on a 2x downsampled cost map: copper 1, elsewhere 25,
    copper already claimed by another net (block) 400."""
    x0, y0 = int(min(a[0], b[0]) - 120), int(min(a[1], b[1]) - 120)
    x1, y1 = int(max(a[0], b[0]) + 120), int(max(a[1], b[1]) + 120)
    x0, y0 = max(x0, 0), max(y0, 0)
    sub = mask[y0:y1:step, x0:x1:step]
    cost = np.where(sub > 0, 1.0, 25.0)
    if block is not None:
        cost[block[y0:y1:step, x0:x1:step] > 0] = 5000.0
    s = (int((a[1] - y0) / step), int((a[0] - x0) / step))
    e = (int((b[1] - y0) / step), int((b[0] - x0) / step))
    for (r, c) in (s, e):  # endpoints sit on a pad/via (not green): open a small disc
        cv2.circle(cost, (c, r), max(1, end_r // step) if end_r != 9 else 9, 1.0, -1)
    path, total = route_through_array(cost, s, e, fully_connected=True, geometric=True)
    pts = np.array([[c * step + x0, r * step + y0] for r, c in path], np.int32)
    straight = float(np.hypot(b[0] - a[0], b[1] - a[1]))
    rr = (end_r if end_r != 9 else 18) / step
    off = sum(1 for r, c in path if sub[r, c] == 0
              and np.hypot(r - s[0], c - s[1]) > rr and np.hypot(r - e[0], c - e[1]) > rr) * step
    if off > 0.35 * max(straight, 1) + 40:
        return [list(map(float, a)), list(map(float, b))], "straight", off

    poly = cv2.approxPolyDP(pts.reshape(-1, 1, 2), 3.0, False).reshape(-1, 2).tolist()
    poly[0], poly[-1] = list(map(float, a)), list(map(float, b))
    return poly, "copper", off

# hand-read waypoints (photo px) for long back traces the path finder gets wrong
WAYPOINTS = {
    ("U1.15", "TP12"): [(1560, 446), (1633, 446)],
    ("v95", "v109"): [(712, 1150), (712, 790), (885, 605), (1295, 605), (1305, 640)],
    ("R25.1", "v53"): [(1450, 762)],          # one bend, then straight up past v72
}

def route_wp(mask, a, b, va, vb, block=None):
    wp = WAYPOINTS.get((va, vb)) or (WAYPOINTS.get((vb, va)) or [])[::-1]
    if not wp:
        return route(mask, a, b, block=block)
    pts = [a] + list(wp) + [b]; poly = []; off = 0
    for p, q in zip(pts, pts[1:]):
        seg, fit, o = route(mask, p, q, block=block)
        if fit == "straight":
            seg = [list(map(float, p)), list(map(float, q))]
        poly += seg if not poly else seg[1:]; off += o
    return poly, "copper", off

def mst(points):
    n = len(points); used = {0}; edges = []
    while len(used) < n:
        best = None
        for i in used:
            for j in range(n):
                if j in used: continue
                d = np.hypot(points[i][0] - points[j][0], points[i][1] - points[j][1])
                if best is None or d < best[0]: best = (d, i, j)
        used.add(best[2]); edges.append((best[1], best[2]))
    return edges

def main():
    nets, _ = resolve()
    net_of = {}
    for name, d in nets.items():
        for p in d["pins"]: net_of[p] = name
        for v in d["vias"]: net_of[v] = name
    mB = copper_mask(os.path.join(ROOT, "derived/back_warped_into_front_coords.png"))
    mF = front_mask()
    idx = {n: i + 1 for i, n in enumerate(sorted(nets))}
    H, W = mB.shape

    def base_occ(front):
        """vias (both layers) and, on the front, every part pad, painted with their net index."""
        occ = np.zeros((H, W), np.int32)
        k = len(idx) + 1
        for v, (x, y) in VIAS.items():
            cv2.circle(occ, (int(x), int(y)), 15, idx.get(net_of.get(v), k), -1); k += 1
        for t in MANUAL:        # hand-drawn tracks: keep the router off them
            if (t["layer"] == "F.Cu") == front:
                n = idx.get(net_of.get(norm(t["links"][0][0])), k); k += 1
                for x0, y0, x1, y1 in t["segs"]:
                    cv2.line(occ, (int(x0), int(y0)), (int(x1), int(y1)), n, 13)
        if front:
            pp = os.path.join(HERE, "pads_px.json")
            if os.path.exists(pp):      # real pad outlines from the last build_pcb.py run
                for p in json.load(open(pp)):
                    if not p["front"]: continue
                    x0, y0, x1, y1 = p["box"]
                    cv2.rectangle(occ, (x0 - 3, y0 - 3), (x1 + 3, y1 + 3), idx.get(p["net"], k), -1); k += 1
            for ref, part in B.PARTS.items():
                for pin, (x, y) in part[3].items():
                    n = net_of.get(f"{ref}.{pin}")
                    cv2.circle(occ, (int(x), int(y)), 9, idx.get(n, k), -1); k += 1
        return occ

    # links already drawn by hand (MANUAL_TRACKS) are not routed again
    mpar = {}
    def mfind(x):
        x = norm(x); mpar.setdefault(x, x)
        while mpar[x] != x: x = mpar[x]
        return x
    for t in MANUAL:
        for a, b in t["links"]: mpar[mfind(a)] = mfind(b)
    covered = lambda a, b: mfind(a) == mfind(b)
    # jobs: (layer, net, a, b-or-candidates)
    back_groups = [(net_of[v[0]], v) for v, _ in B.VIA_NETS if len(v) > 1]
    front_jobs = []
    for a, b in B.FRONT_LINKS:
        if covered(a, b) and not b.startswith(("J1.", "J3.")):   # finger stubs join both layers: always
            continue
        net = net_of.get(norm(a)) or net_of.get(norm(b))
        front_jobs.append((net, a, b))

    routes_B = {}; routes_F = {}
    for it in range(3):
        # ---- back
        occ = base_occ(False)
        for (net, vias), polys in routes_B.items():
            for poly, _ in polys:
                if poly is None: continue
                cv2.polylines(occ, [np.int32(poly)], False, idx[net], 13)
        new = {}
        for net, vias in back_groups:
            blk = ((occ != 0) & (occ != idx[net])).astype(np.uint8)
            pts = [xy(v) for v in vias]
            n = len(pts); cand = {}
            for i in range(n):
                for j in range(i + 1, n):
                    if covered(vias[i], vias[j]):
                        cand[(i, j)] = (-1, None, "manual"); continue
                    poly, fit, off = route_wp(mB, pts[i], pts[j], vias[i], vias[j], block=blk)
                    L = sum(np.hypot(poly[k+1][0]-poly[k][0], poly[k+1][1]-poly[k][1]) for k in range(len(poly)-1))
                    cand[(i, j)] = (off * 5 + L + (10000 if fit == "straight" else 0), poly, fit)
            used = {0}; res = []
            while len(used) < n:
                k = min((k for k in cand if (k[0] in used) != (k[1] in used)), key=lambda k: cand[k][0])
                used |= set(k); res.append((cand[k][1], cand[k][2]))
            new[(net, tuple(vias))] = res
        routes_B = new
        # ---- front
        occ = base_occ(True)
        for (net, a, b), (poly, _) in routes_F.items():
            cv2.polylines(occ, [np.int32(poly)], False, idx[net], 13)
        new = {}
        for net, a, b in front_jobs:
            pa, pb = xy(a), xy(b)
            if b.startswith(("J1.", "J3.")):
                new[(net, a, b)] = ([list(pa), list(pb)], "stub"); continue
            blk = ((occ != 0) & (occ != idx[net])).astype(np.uint8)
            poly, fit, _ = route_wp(mF, pa, pb, a, b, block=blk)
            new[(net, a, b)] = (poly, fit)
        routes_F = new

    # ---- fill: join what is still separate within a net along front copper
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b): parent[find(norm(a))] = find(norm(b))
    for net, vias in back_groups:
        for v in vias[1:]: union(vias[0], v)
    for a, b in B.FRONT_LINKS: union(a, b)
    for t in MANUAL:
        for a, b in t["links"]: union(a, b)
    occ = base_occ(True)
    for (net, a, b), (poly, _) in routes_F.items():
        cv2.polylines(occ, [np.int32(poly)], False, idx[net], 13)
    fill, unrouted = [], []
    for net, d in sorted(nets.items()):
        elems = [norm(p) for p in d["pins"]] + list(d["vias"])
        elems = [e for e in elems if e in VIAS or e.split(".")[0] in B.PARTS]
        groups = {}
        for e in elems: groups.setdefault(find(e), []).append(e)
        isl = list(groups.values())
        while len(isl) > 1:
            best = None
            for i in range(len(isl)):
                for j in range(i + 1, len(isl)):
                    for a in isl[i]:
                        for b in isl[j]:
                            pa, pb = xy(a), xy(b)
                            dd = np.hypot(pa[0] - pb[0], pa[1] - pb[1])
                            if best is None or dd < best[0]: best = (dd, i, j, a, b)
            dd, i, j, a, b = best
            blk = ((occ != 0) & (occ != idx[net])).astype(np.uint8)
            poly, fit, _ = route_wp(mF, xy(a), xy(b), a, b, block=blk)
            if fit == "copper":
                fill.append({"layer": "F.Cu", "net": net, "pts": poly, "fit": "fill"})
                cv2.polylines(occ, [np.int32(poly)], False, idx[net], 13)
            else:
                unrouted.append((net, a, b, round(dd / 26.3, 1)))
            isl[i] = isl[i] + isl[j]; del isl[j]
    # clearance check: drop fill routes that come closer than 9 px (0.35 mm) to other nets' copper
    def segs(poly):
        return [(np.array(p, float), np.array(q, float)) for p, q in zip(poly, poly[1:])]
    def dseg(p, a, b):
        ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1)
        return np.linalg.norm(p - (a + t * ab))
    others = [(net, poly) for (net, _a, _b), (poly, _f) in routes_F.items()] + [(f["net"], f["pts"]) for f in fill]
    viapts = [(net_of.get(v), np.array(p, float)) for v, p in VIAS.items()]
    pp = os.path.join(HERE, "pads_px.json")
    padbox = json.load(open(pp)) if os.path.exists(pp) else []
    def pts_dense(poly):
        for p, q in zip(poly, poly[1:]):
            p, q = np.array(p, float), np.array(q, float)
            for t in np.linspace(0, 1, max(2, int(np.linalg.norm(q - p) / 3))):
                yield p + t * (q - p)
    keep = []
    for f in fill:
        bad = False
        fs = segs(f["pts"])
        pts = [np.array(p, float) for p in f["pts"]]
        for n, vp in viapts:
            if n != f["net"] and min(dseg(vp, a, b) for a, b in fs) < 20: bad = True; break
        if not bad:     # other nets' pads (real outlines from the last build)
            for pd in padbox:
                if pd["net"] == f["net"] or not pd["front"]: continue
                x0, y0, x1, y1 = pd["box"]
                for p in pts_dense(f["pts"]):
                    if x0 - 6 <= p[0] <= x1 + 6 and y0 - 6 <= p[1] <= y1 + 6: bad = True; break
                if bad: break
        if not bad:
            for n, poly in others:
                if n == f["net"] or poly is f["pts"]: continue
                for a, b in segs(poly):
                    # sample our polyline densely and test against the other segment
                    for (p, q) in fs:
                        for t in np.linspace(0, 1, max(2, int(np.linalg.norm(q - p) / 4))):
                            if dseg(p + t * (q - p), a, b) < 9: bad = True; break
                        if bad: break
                    if bad: break
                if bad: break
        if bad:
            unrouted.append((f["net"], "fill rejected (clearance)", "", 0))
        else:
            keep.append(f)
    fill = keep
    json.dump(unrouted, open(os.path.join(HERE, "unrouted.json"), "w"), indent=0)
    print("fill routes:", len(fill), " left as ratsnest:", len(unrouted))
    for u in unrouted: print("   ratsnest", *u)

    out = list(fill)
    for (net, vias), res in routes_B.items():
        for poly, fit in res:
            if poly is None: continue          # joined by a hand-drawn track
            out.append({"layer": "B.Cu", "net": net, "pts": poly, "fit": fit})
    for (net, a, b), (poly, fit) in routes_F.items():
        out.append({"layer": "F.Cu", "net": net, "pts": poly, "fit": fit})
        if fit == "stub":  # finger stubs exist on both sides
            out.append({"layer": "B.Cu", "net": net, "pts": poly, "fit": fit})
    for t in MANUAL:
        net = net_of.get(norm(t["links"][0][0]))
        for x0, y0, x1, y1 in t["segs"]:
            out.append({"layer": t["layer"], "net": net, "pts": [[x0, y0], [x1, y1]], "fit": "manual"})
    json.dump(out, open(os.path.join(HERE, "traces_px.json"), "w"))
    from collections import Counter
    print(len(out), Counter((t["layer"], t["fit"]) for t in out))

if __name__ == "__main__":
    main()
