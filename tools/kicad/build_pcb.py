"""Build kicad/ritto7630.kicad_pcb from the RE data (run with the system python3: needs pcbnew).

  python3 build_pcb.py            # uses traces_px.json (from trace_paths.py) and the schematic netlist

- footprints fitted to the photo pads (rotation 0/90/180/270, '?' pins matched freely)
- pad nets from the schematic netlist (kicad-cli), via nets from nets_resolved.json
- vias at the photo positions, B.Cu/F.Cu tracks along the copper seen on the photos
- Edge.Cuts outline traced from the front photo
- photos as reference images: front on User.1, back copper (mirrored into front view) on User.2
Writes fit_report.txt with each part's residual (mm).
"""
import base64, itertools, json, os, re, subprocess, sys, uuid
import xml.etree.ElementTree as ET
import pcbnew
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KDIR = os.path.join(ROOT, "kicad")
sys.path.insert(0, HERE)
import board_data as B

PCB = os.path.join(KDIR, "ritto7630.kicad_pcb")
SCH = os.path.join(KDIR, "ritto7630.kicad_sch")
STD = "/usr/share/kicad/footprints"
S = B.PX_PER_MM

def mm(px, py):
    return (px / S + B.OFFSET_MM, py / S + B.OFFSET_MM)

def V(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))

# board outline (photo px), read off the front photo: top finger slots, jack slot at the bottom
OUTLINE = [(30, 35), (212, 35), (212, 205), (240, 205), (240, 35), (568, 35), (568, 212),
           (600, 212), (600, 35), (645, 35), (645, 192), (680, 192), (680, 35), (862, 35),
           (862, 192), (900, 192), (900, 35), (2100, 35), (2100, 1455), (1220, 1455),
           (1220, 1180), (930, 1180), (930, 1462), (30, 1462)]

def netlist():
    """pin -> net name (full hierarchical name, e.g. /bus/BUS_A) and ref -> symbol path"""
    xml = os.path.join(HERE, ".netlist.xml")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", xml, SCH], check=True, capture_output=True)
    root = ET.parse(xml).getroot()
    pin_net, paths = {}, {}
    for n in root.iter("net"):
        for nd in n.iter("node"):
            name = n.get("name")
            if name.startswith("unconnected-("):     # KiCad escapes '/' in pin names inside net names
                name = "unconnected-(" + name[len("unconnected-("):].replace("/", "{slash}")
            pin_net[(nd.get("ref"), nd.get("pin"))] = name
    for c in root.iter("comp"):
        sp = c.find("sheetpath").get("tstamps")
        ts = c.find("tstamps").text.strip().split()[0]
        paths[c.get("ref")] = sp + ts
    os.remove(xml)
    return pin_net, paths

def short(name):
    """/sheet/NET -> NET (the names used in board_data and nets_resolved.json)"""
    return name.rsplit("/", 1)[1] if name.startswith("/") else name

def load_fp(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(KDIR, lib + ".pretty") if lib == B.FP_LIB else os.path.join(STD, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit("footprint not found: " + fpid)
    return fp

def fit(fp, pins):
    """best rotation + translation; returns (rot, (x, y), rms, ['?' pins matched]).
    Known pin numbers must land on a pad with that number; '?' pins go to the nearest free pad."""
    pads = []
    for p in fp.Pads():
        pos = p.GetFPRelativePosition()
        pads.append((p.GetNumber(), (pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y))))
    known = {k: mm(*v) for k, v in pins.items() if not k.startswith("?")}
    unknown = [mm(*v) for k, v in pins.items() if k.startswith("?")]
    best = None
    for rot in (0, 90, 180, 270):
        def r(pt):
            x, y = pt
            return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[rot]
        loc = [(n, r(q)) for n, q in pads]
        choices = [[i for i, (n, _) in enumerate(loc) if n == k] for k in known]
        if any(not c for c in choices):
            continue
        for sel in itertools.product(*choices):
            tgt = list(known.values())
            if sel:
                tx = sum(t[0] - loc[i][1][0] for i, t in zip(sel, tgt)) / len(sel)
                ty = sum(t[1] - loc[i][1][1] for i, t in zip(sel, tgt)) / len(sel)
            else:
                cx = sum(q[0] for _, q in loc) / len(loc); cy = sum(q[1] for _, q in loc) / len(loc)
                tx = sum(u[0] for u in unknown) / len(unknown) - cx
                ty = sum(u[1] for u in unknown) / len(unknown) - cy
            e2 = [(loc[i][1][0] + tx - t[0]) ** 2 + (loc[i][1][1] + ty - t[1]) ** 2 for i, t in zip(sel, tgt)]
            free = [i for i in range(len(loc)) if i not in sel]
            got = []
            for u in unknown:
                if not free:
                    e2.append(99); continue
                j = min(free, key=lambda i: (loc[i][1][0] + tx - u[0]) ** 2 + (loc[i][1][1] + ty - u[1]) ** 2)
                e2.append((loc[j][1][0] + tx - u[0]) ** 2 + (loc[j][1][1] + ty - u[1]) ** 2)
                free.remove(j); got.append(loc[j][0])
            err = (sum(e2) / len(e2)) ** .5
            if best is None or err < best[2]:
                best = (rot, (tx, ty), err, got)
    return best

def add_image_block(text, png, layer):
    """append a reference image (PNG with 668 dpi so scale 1 = photo px at 26.3 px/mm)."""
    im = Image.open(png)
    w, h = im.size
    cx, cy = mm(w / 2, h / 2)
    data = base64.b64encode(open(png, "rb").read()).decode()
    chunks = " ".join('"%s"' % data[i:i + 76] for i in range(0, len(data), 76))
    blk = ('\t(image\n\t\t(at %.4f %.4f)\n\t\t(layer "%s")\n\t\t(scale 1)\n\t\t(locked yes)\n'
           '\t\t(uuid "%s")\n\t\t(data %s)\n\t)\n' % (cx, cy, layer, uuid.uuid4(), chunks))
    i = text.rstrip().rfind(")")
    return text[:i] + blk + text[i:]

def photo_png(src, dst, maxw=2212):
    im = Image.open(src).convert("RGB")
    im.save(dst, dpi=(S * 25.4, S * 25.4), optimize=True)
    return dst

def main():
    import import_pcb_edits as IMP
    if os.path.exists(PCB) and "--force" not in sys.argv:
        e = IMP.has_edits(pcbnew.LoadBoard(PCB))
        if e:
            raise SystemExit("the board has edits that are not in board_data.py yet:\n"
                             "  run import_pcb_edits.py --write first (or build_pcb.py --force to discard them)")
    qpins = {}
    pin_net, sym_path = netlist()
    full = {short(n): n for n in pin_net.values()}   # short net name -> schematic net name
    resolved = json.load(open(os.path.join(HERE, "nets_resolved.json")))
    vias_xy = json.load(open(os.path.join(ROOT, "derived/registration/vias_all.json")))
    via_net = {}
    for name, d in resolved.items():
        for v in d["vias"]:
            via_net[v] = name

    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    board.SetCopperLayerCount(2)
    netinfo = {}
    def net(name):
        name = full.get(name, name)
        if name not in netinfo:
            ni = pcbnew.NETINFO_ITEM(board, name, len(netinfo) + 1)   # explicit code: default codes collide
            board.Add(ni)
            netinfo[name] = ni
        return netinfo[name]

    report = []
    for ref, (lib_id, val, fpid, pins, note) in sorted(B.PARTS.items()):
        fp = load_fp(fpid)
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetFPID(pcbnew.LIB_ID(*fpid.split(":")))
        if ref in sym_path:
            fp.SetPath(pcbnew.KIID_PATH(sym_path[ref]))
        rot, (tx, ty), err, extra = fit(fp, pins)
        q = [k for k in pins if k.startswith("?")]
        if q:
            qpins[ref] = {}
            for num, k in zip(extra, q):         # pad number -> photo pin '?x' (unique numbers only)
                qpins[ref][num] = None if num in qpins[ref] else k
            qpins[ref] = {n: k for n, k in qpins[ref].items() if k}

        fp.SetOrientationDegrees(rot)
        fp.SetPosition(V(tx, ty))
        board.Add(fp)
        for p in fp.Pads():
            n = pin_net.get((ref, p.GetNumber()))
            if n:
                p.SetNet(net(n))
        flag = "  <-- check" if err > 0.35 else ""
        report.append(f"{ref:6s} {fpid:45s} rot {rot:3d}  rms {err:5.2f} mm"
                      + (f"  ?->{extra}" if extra else "") + flag)
    # pad outlines in photo px, used by trace_paths.py to keep routes off other nets' pads
    padpx = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            x0, y0 = (pcbnew.ToMM(bb.GetLeft()) - B.OFFSET_MM) * S, (pcbnew.ToMM(bb.GetTop()) - B.OFFSET_MM) * S
            x1, y1 = (pcbnew.ToMM(bb.GetRight()) - B.OFFSET_MM) * S, (pcbnew.ToMM(bb.GetBottom()) - B.OFFSET_MM) * S
            padpx.append({"pad": f"{fp.GetReference()}.{p.GetNumber()}", "net": short(p.GetNetname()),
                          "box": [round(x0), round(y0), round(x1), round(y1)],
                          "front": bool(p.IsOnLayer(pcbnew.F_Cu))})
    json.dump(padpx, open(os.path.join(HERE, "pads_px.json"), "w"))
    for ref, ((px, py), fpid) in sorted(B.HOLES.items()):
        fp = load_fp(fpid); fp.SetReference(ref); fp.SetPosition(V(*mm(px, py)))
        fp.SetFPID(pcbnew.LIB_ID(*fpid.split(":")))
        fp.SetBoardOnly(True)           # mounting holes have no schematic symbol
        board.Add(fp)

    for vid, (px, py) in vias_xy.items():
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(V(*mm(px, py)))
        v.SetWidth(pcbnew.FromMM(0.8)); v.SetDrill(pcbnew.FromMM(0.4))
        n = via_net.get(vid)
        if n:
            v.SetNet(net(n))
        board.Add(v)
        t = pcbnew.PCB_TEXT(board)
        t.SetText(vid); t.SetLayer(pcbnew.User_3)
        t.SetPosition(V(*mm(px + 14, py - 14)))
        t.SetTextSize(V(0.6, 0.6)); t.SetTextThickness(pcbnew.FromMM(0.1))
        board.Add(t)

    traces = json.load(open(os.path.join(HERE, "traces_px.json")))
    for tr in traces:
        layer = pcbnew.B_Cu if tr["layer"] == "B.Cu" else pcbnew.F_Cu
        w = 0.4 if tr["net"] in ("GND", "LINE+") else 0.25
        for a, b in zip(tr["pts"], tr["pts"][1:]):
            if abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) < 0.5:
                continue                      # zero-length bits (rounding of hand-drawn tracks)
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(V(*mm(*a))); t.SetEnd(V(*mm(*b)))
            t.SetLayer(layer); t.SetWidth(pcbnew.FromMM(w))
            if tr["net"]:
                t.SetNet(net(tr["net"]))
            board.Add(t)

    pts = OUTLINE + [OUTLINE[0]]
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*mm(*a))); s.SetEnd(V(*mm(*b)))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)

    for txt, pos, lay in [("User.1 = front photo, User.2 = back copper (seen from the front), "
                           "User.3 = via numbers", (30, 1540), pcbnew.User_3),
                          ("track fit: copper-following = photo; straight = guessed", (30, 1580), pcbnew.User_3)]:
        t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(lay)
        t.SetPosition(V(*mm(*pos))); t.SetTextSize(V(1.2, 1.2))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        board.Add(t)

    board.SetLayerName(pcbnew.User_1, "Photo.Front")
    board.SetLayerName(pcbnew.User_2, "Photo.Back")
    board.SetLayerName(pcbnew.User_3, "ViaNumbers")
    pcbnew.SaveBoard(PCB, board)

    # reference images (pcbnew's SWIG API cannot load images, so add them to the file text)
    pdir = os.path.join(KDIR, "photos"); os.makedirs(pdir, exist_ok=True)
    f = photo_png(os.path.join(ROOT, "derived/front_contrast2_warped.png"), os.path.join(pdir, "front.png"))
    b = photo_png(os.path.join(ROOT, "derived/back_warped_clahe.png"), os.path.join(pdir, "back_in_front_view.png"))
    text = open(PCB).read()
    text = re.sub(r'\(paper "[^"]*"\)', '(paper "A3")', text, count=1)
    text = add_image_block(text, f, "User.1")
    text = add_image_block(text, b, "User.2")
    open(PCB, "w").write(text)

    IMP.write_baseline(pcbnew.LoadBoard(PCB), qpins)   # what import_pcb_edits.py compares against
    open(os.path.join(HERE, "fit_report.txt"), "w").write("\n".join(report) + "\n")
    bad = [r for r in report if "check" in r]
    print(f"{len(B.PARTS)} footprints, {len(vias_xy)} vias, {len(traces)} traces, {len(netinfo)} nets")
    print("fit > 0.35 mm:", *bad, sep="\n  ")

if __name__ == "__main__":
    main()
