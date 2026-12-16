"""Suggest front-copper links: for every via without a front link, try a copper-following route
to every not-yet-connected pad (and every via) nearby on the front photo; report routes that stay
on copper.  Output: front_link_candidates.json + a review montage in derived/.
Results are suggestions: confirm on the photo (or with the meter) before moving them into
board_data.FRONT_LINKS."""
import json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trace_paths as tp
import board_data as B
from resolve import resolve

def main():
    nets, _ = resolve()
    used = {p for d in nets.values() for p in d["pins"]}
    linked = {a for a, b in B.FRONT_LINKS} | {b for a, b in B.FRONT_LINKS}
    mF = tp.copper_mask(os.path.join(tp.ROOT, "derived/front_clahe.png"), sigma=12, thr=8)
    T = json.load(open(os.path.join(tp.HERE, "traces_px.json")))
    occ = np.zeros(mF.shape, np.uint8)
    for t in T:
        if t["layer"] == "F.Cu":
            cv2.polylines(occ, [np.int32(t["pts"])], False, 1, 9)
    pads = {}
    for ref, p in B.PARTS.items():
        for pin, xy in p[3].items():
            if pin.startswith("?") or f"{ref}.{pin}" in used or ref.startswith(("TP", "NP")):
                continue
            pads[f"{ref}.{pin}"] = xy
    for ref in [r for r in B.PARTS if r.startswith(("TP", "NP"))]:
        for pin, xy in B.PARTS[ref][3].items():
            if f"{ref}.{pin}" not in used:
                pads[f"{ref}.{pin}"] = xy
    allpads = [xy for p in B.PARTS.values() for xy in p[3].values()]
    out = []
    for v, a in tp.VIAS.items():
        if v in linked:
            continue
        res = []
        for name, b in pads.items():
            d = np.hypot(a[0] - b[0], a[1] - b[1])
            if d > 260 or d < 5:
                continue
            blk = occ.copy()
            for q in list(tp.VIAS.values()) + allpads:      # don't run through other pads/vias
                if np.hypot(q[0] - b[0], q[1] - b[1]) > 5 and np.hypot(q[0] - a[0], q[1] - a[1]) > 5:
                    cv2.circle(blk, (int(q[0]), int(q[1])), 10, 1, -1)
            poly, fit, off = tp.route(mF, a, b, block=blk, end_r=26)
            if fit != "copper":
                continue
            L = sum(np.hypot(poly[k + 1][0] - poly[k][0], poly[k + 1][1] - poly[k][1]) for k in range(len(poly) - 1))
            res.append((off, L, name, poly))
        res.sort(key=lambda r: (r[0], r[1]))
        if res and res[0][0] <= 14:
            off, L, name, poly = res[0]
            out.append({"via": v, "pad": name, "off_copper_px": off, "len_px": round(L), "pts": poly,
                        "runner_up": [(r[2], r[0]) for r in res[1:3]]})
    json.dump(out, open(os.path.join(tp.HERE, "front_link_candidates.json"), "w"), indent=1)
    # montage
    F = cv2.imread(os.path.join(tp.ROOT, "photos/7630-own/front_sharp.jpg"))
    tiles = []
    for c in out:
        im = F.copy()
        cv2.polylines(im, [np.int32(c["pts"])], False, (255, 0, 255), 3)
        xs = [p[0] for p in c["pts"]]; ys = [p[1] for p in c["pts"]]
        cx, cy = int(np.mean([min(xs), max(xs)])), int(np.mean([min(ys), max(ys)]))
        r = max(110, int(max(max(xs) - min(xs), max(ys) - min(ys)) / 2) + 40)
        x0, y0 = max(cx - r, 0), max(cy - r, 0)
        t = cv2.resize(im[y0:cy + r, x0:cx + r], (300, 300))
        cv2.rectangle(t, (0, 0), (300, 26), (0, 0, 0), -1)
        cv2.putText(t, f'{c["via"]} - {c["pad"]} ({c["off_copper_px"]})', (4, 19), 0, 0.6, (255, 255, 255), 2)
        tiles.append(t)
    while len(tiles) % 6:
        tiles.append(np.zeros((300, 300, 3), np.uint8))
    rows = [np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]
    if rows:
        cv2.imwrite(os.path.join(tp.ROOT, "derived/front_link_candidates.jpg"), np.vstack(rows))
    for c in out:
        print(f'{c["via"]:5s} -> {c["pad"]:8s} off {c["off_copper_px"]:3d}  len {c["len_px"]:4d}  next {c["runner_up"]}')

if __name__ == "__main__":
    main()
