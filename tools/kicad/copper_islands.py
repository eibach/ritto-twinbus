"""Front copper islands from the even-lit photo and the pads / vias each one touches.

    <venv>/bin/python copper_islands.py      # writes copper_islands.json, prints a report

For every island: terminals (pads from pads_px.json, vias), their current nets, and a verdict:
  ok        all terminals already on one net and already connected by links
  new       terminals of one net (plus unknown pads) that the data does not connect yet
  conflict  terminals of two or more known nets: mask merged traces, or the data is wrong
Review new / conflict islands on the crops in derived/islands/ before changing board_data.py.
"""
import json, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import board_data as B
import trace_paths as T

def main():
    m = T.front_mask()
    n, lab = cv2.connectedComponents(m)
    V = json.load(open(os.path.join(ROOT, "derived/registration/vias_all.json")))
    R = json.load(open(os.path.join(HERE, "nets_resolved.json")))
    net_of = {}
    for k, d in R.items():
        for p in d["pins"]: net_of[p] = k
        for v in d["vias"]: net_of[v] = k
    pads = [p for p in json.load(open(os.path.join(HERE, "pads_px.json"))) if p["front"]]
    # terminal masks: real pad centres from board_data are more reliable than footprint boxes
    term = []
    # each terminal = the bare-metal (silver, unsaturated) blob around its measured centre,
    # grown by a few px; the copper islands it touches are its connections
    im = cv2.imread(os.path.join(ROOT, "derived/front_contrast2_warped.png"))
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    silver = ((hsv[..., 1] < 50) & (hsv[..., 2] > 70)).astype(np.uint8)
    H, W = silver.shape
    def blob(x, y, win=50, seek=12):
        x, y = int(round(x)), int(round(y))
        x0, y0, x1, y1 = max(x - win, 0), max(y - win, 0), min(x + win, W - 1), min(y + win, H - 1)
        sub = silver[y0:y1 + 1, x0:x1 + 1].copy()
        cx, cy = x - x0, y - y0
        ys, xs = np.nonzero(sub)
        if not len(xs): return None
        d = np.hypot(xs - cx, ys - cy); k = d.argmin()
        if d[k] > seek: return None
        n_, l_ = cv2.connectedComponents(sub)
        b = (l_ == l_[ys[k], xs[k]]).astype(np.uint8)
        if b.sum() > 0.6 * b.size: return None          # ran into a big silver area (label, part body)
        full = np.zeros_like(silver); full[y0:y1 + 1, x0:x1 + 1] = b
        return full
    terms = {}
    for ref, part in B.PARTS.items():
        for pin, (x, y) in part[3].items():
            if pin.startswith("?"): continue
            terms[f"{ref}.{pin}"] = (x, y)
    for v, (x, y) in V.items():
        terms[v] = (x, y)
    # terminal id image (undilated blobs; a via without a blob gets a 12 px disc)
    names = list(terms)
    tid = np.zeros(silver.shape, np.int32)
    for k, name in enumerate(names, 1):
        x, y = terms[name]
        b = blob(x, y)
        if b is None:
            b = np.zeros_like(silver); cv2.circle(b, (int(x), int(y)), 12, 1, -1)
        tid[(b > 0) & (tid == 0)] = k
    # nearest terminal for every pixel (Voronoi), and the distance to it
    dist, vor = cv2.distanceTransformWithLabels((tid == 0).astype(np.uint8), cv2.DIST_L2, 5,
                                                labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(tid)
    lab2tid = np.zeros(vor.max() + 1, np.int32)
    lab2tid[vor[ys, xs]] = tid[ys, xs]
    near = lab2tid[vor]
    touch = (lab > 0) & (dist <= 5)
    hits = {}
    pairs, cnt = np.unique(np.stack([lab[touch], near[touch]], 1), axis=0, return_counts=True)
    for (i, k), c in zip(pairs, cnt):
        if c >= 6 and k > 0:
            hits.setdefault(int(i), set()).add(names[k - 1])
    # union of what the data already connects (same logic as trace_paths fill)
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for g, _name in B.VIA_NETS:
        for v in g[1:]: parent[find(v)] = find(g[0])
    for a, b in B.FRONT_LINKS:
        parent[find(T.norm(a))] = find(T.norm(b))
    out = []
    for i, ts in sorted(hits.items()):
        if len(ts) < 2: continue
        ts = sorted(ts)
        nets = sorted({net_of[t] for t in ts if t in net_of and not net_of[t].startswith("N_")})
        unnamed = sorted({net_of[t] for t in ts if t in net_of and net_of[t].startswith("N_")})
        unknown = [t for t in ts if t not in net_of]
        roots = {find(t) for t in ts}
        if len(nets) > 1:
            verdict = "conflict"
        elif len(roots) == 1:
            verdict = "ok"
        else:
            verdict = "new"
        ys, xs = np.nonzero(lab == i)
        out.append({"id": i, "verdict": verdict, "terminals": ts, "nets": nets, "unnamed": unnamed,
                    "unknown": unknown, "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                    "area": int(len(xs))})
    json.dump(out, open(os.path.join(HERE, "copper_islands.json"), "w"), indent=1)
    np.save(os.path.join(HERE, ".islands_lab.npy"), lab)
    for v in ("conflict", "new", "ok"):
        sel = [o for o in out if o["verdict"] == v]
        print(f"== {v}: {len(sel)}")
        for o in sel:
            print(f"  #{o['id']:4d} {o['nets']} {o['unnamed']} {' '.join(o['terminals'])}")

if __name__ == "__main__":
    main()
