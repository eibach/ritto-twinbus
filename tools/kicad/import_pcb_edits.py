"""Import connections made by hand in the board editor back into board_data.py.

Workflow (system python3, needs pcbnew):
  1. open kicad/ritto7630.kicad_pcb in pcbnew and add what you found:
       - draw tracks (F.Cu or B.Cu) from pad/via to pad/via over the photos
         (router mode "Highlight collisions" lets a track join two different nets), and/or
       - set a pad's or via's net in its properties (E) to the net it belongs to.
     Save the board.
  2. python3 import_pcb_edits.py          # shows what it found (dry run)
     python3 import_pcb_edits.py --write  # appends it to PCB_NETS / MANUAL_TRACKS in board_data.py
  3. rebuild: resolve.py, gen_sch.py, trace_paths.py, build_pcb.py

What is imported:
  - new tracks (not made by build_pcb.py): every pad / via / existing track their ends touch is
    joined; the drawn geometry is kept as it is (MANUAL_TRACKS, drawn verbatim by the next build)
  - pads and vias whose net was changed (PCB_NETS: joined to that net)
Only reported (fix board_data.py by hand): deleted or moved generated tracks, nets removed from a
pad, new vias, moved footprints.
build_pcb.py refuses to overwrite a board with unimported edits (use --force to discard them).
"""
import datetime, json, os, re, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import board_data as B

PCB = os.path.join(ROOT, "kicad", "ritto7630.kicad_pcb")
BASE = os.path.join(HERE, ".pcb_baseline.json")
DATA = os.path.join(HERE, "board_data.py")
S = B.PX_PER_MM

def short(name):
    return name.rsplit("/", 1)[1] if name.startswith("/") else name

def px(v):
    return [round((pcbnew.ToMM(v.x) - B.OFFSET_MM) * S, 1), round((pcbnew.ToMM(v.y) - B.OFFSET_MM) * S, 1)]

def geom(t):
    return [t.GetLayerName()] + px(t.GetStart()) + px(t.GetEnd())

def gkey(g):
    """generated tracks are recognised by their geometry: KiCad may give every item a new UUID on save"""
    a, b = tuple(g[1:3]), tuple(g[3:5])
    return (g[0],) + (a + b if a <= b else b + a)

VIAS_ALL = None
def via_id(v):
    """registered via id (v1..) at this position, or None for a via drawn by hand"""
    global VIAS_ALL
    if VIAS_ALL is None:
        VIAS_ALL = json.load(open(os.path.join(ROOT, "derived/registration/vias_all.json")))
    x, y = px(v.GetPosition())
    k = min(VIAS_ALL, key=lambda k: (VIAS_ALL[k][0] - x) ** 2 + (VIAS_ALL[k][1] - y) ** 2)
    return k if (VIAS_ALL[k][0] - x) ** 2 + (VIAS_ALL[k][1] - y) ** 2 < 9 else None

def via_items(board):
    return [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]

def seg_items(board):
    return [t for t in board.GetTracks() if t.Type() in (pcbnew.PCB_TRACE_T, pcbnew.PCB_ARC_T)]

def pad_items(board):
    for fp in board.GetFootprints():
        if fp.GetReference() in B.HOLES:
            continue
        seen = {}
        for p in fp.Pads():
            if p.GetNumber():      # buttons repeat pad numbers (1,1,2,2): keep them apart as SW1.1#2
                k = f"{fp.GetReference()}.{p.GetNumber()}"
                seen[k] = seen.get(k, 0) + 1
                yield (k if seen[k] == 1 else f"{k}#{seen[k]}"), p

def write_baseline(board, qpins):
    """called by build_pcb.py right after it saved the board"""
    base = {"tracks": [geom(t) for t in seg_items(board)],
            "vias": {via_id(v): short(v.GetNetname()) for v in via_items(board)},
            "pads": {k: short(p.GetNetname()) for k, p in pad_items(board)},
            "fps": {fp.GetReference(): px(fp.GetPosition()) + [fp.GetOrientationDegrees()]
                    for fp in board.GetFootprints()},
            "qpins": qpins,
            "pins": {r: {k: list(v) for k, v in p[3].items()} for r, p in B.PARTS.items()}}
    json.dump(base, open(BASE, "w"))

def find_edits(board, base):
    """-> dict(nets=[(name|None, [members])], tracks=[{layer, links, segs}], notes=[str], renames={})"""
    resolved = json.load(open(os.path.join(HERE, "nets_resolved.json")))
    notes, renames, nets, tracks = [], {}, [], []
    qp = base.get("qpins", {})
    btracks = base["tracks"] if isinstance(base["tracks"], list) else list(base["tracks"].values())
    bvias = base["vias"] if all(k.startswith("v") for k in base["vias"]) else \
        {vv[0]: vv[1] for vv in base["vias"].values()}          # older baseline format

    def pin_name(key, use=True):
        """pad key -> ref.pin; with use=True (the pad really becomes a member) a photo pin '?x'
        fitted onto that pad is renamed in PARTS"""
        key = key.split("#")[0]
        ref, num = key.split(".", 1)
        q = qp.get(ref, {}).get(num)
        if use and q and num not in B.PARTS[ref][3] and list(qp[ref]).count(num) == 1:
            renames[(ref, q)] = num
        return key

    def anchor(net):
        """some member of an existing net, to join a new member to"""
        net = short(net)
        if net in resolved:
            d = resolved[net]
            # names made up by resolve.py (N_..., PIC port names) are not pinned: just join
            keep = net in B.NETS or any(n == net for _, n in B.VIA_NETS)
            return (net if keep else None, (d["pins"] or d["vias"])[0])
        m = re.match(r"unconnected-\((.+)-Pad(\w+)\)$", net)
        if m:
            return (None, pin_name(f"{m.group(1)}.{m.group(2)}"))
        return (net, None)          # a new name: becomes a new net

    def nearest_member(net, pt, lay):
        """the net member closest to where a new track joins an existing one (on B.Cu: vias only)"""
        d = resolved.get(short(net))
        if not d:
            return None
        if VIAS_ALL is None:
            via_id(via_items(board)[0])
        x, y = px(pt)
        cand = [(VIAS_ALL[v], v) for v in d["vias"] if v in VIAS_ALL]
        if lay != pcbnew.B_Cu:
            for m in d["pins"]:
                r, k = m.split(".")
                if r in B.PARTS and k in B.PARTS[r][3]:
                    cand.append((B.PARTS[r][3][k], m))
        return min(cand, key=lambda c: (c[0][0] - x) ** 2 + (c[0][1] - y) ** 2)[1] if cand else None

    # ---- pads / vias with a changed net
    pads = dict(pad_items(board))
    # an old net that still exists on the board keeps its board_data link: that one must go
    alive = {short(p.GetNetname()) for p in pads.values()} | {short(v.GetNetname()) for v in via_items(board)}
    for key, p in pads.items():
        old, cur = base["pads"].get(key), short(p.GetNetname())
        if old is None or old == cur:
            continue
        if not cur:
            notes.append(f"{key}: net removed (was {old}): delete it from board_data.py by hand")
            continue
        name, a = anchor(cur)
        nets.append((name, [m for m in (a, pin_name(key)) if m]))
        if old in alive and not old.startswith("unconnected-"):
            notes.append(f"{key}: moved from {old} to {cur}: remove the old link in board_data.py")
    vid = {}
    for v in via_items(board):
        u = v.m_Uuid.AsString()
        i = via_id(v)
        if i is None or i not in bvias:
            notes.append(f"new via at photo px {px(v.GetPosition())}: not imported "
                         "(via ids come from derived/registration/vias_all.json)")
            continue
        vid[u] = i
        old, cur = bvias[i], short(v.GetNetname())
        if old != cur:
            if not cur:
                notes.append(f"{vid[u]}: net removed (was {old}): fix board_data.py by hand")
                continue
            name, a = anchor(cur)
            nets.append((name, [m for m in (a, vid[u]) if m]))
            if old in alive:
                notes.append(f"{vid[u]}: moved from {old} to {cur}: remove the old link in board_data.py")

    # ---- tracks
    segs = seg_items(board)
    known = {gkey(geom(t)) for t in segs}
    gen = {gkey(g) for g in btracks}
    # hand-drawn tracks (MANUAL_TRACKS) whose segments were deleted again
    def mkey(t, sg):
        return gkey([t["layer"]] + [round(v) for v in sg])
    rkey = lambda g: gkey([g[0]] + [round(v) for v in g[1:]])
    now = {rkey(geom(t)) for t in segs}
    manual_seg = set()
    dropped = []
    for t in getattr(B, "MANUAL_TRACKS", []):
        ks = [mkey(t, sg) for sg in t["segs"] if sg[:2] != sg[2:]]     # zero-length bits are not built
        manual_seg |= set(ks)
        gone = [k for k in ks if k not in now]
        if gone and len(gone) == len(ks):
            dropped.append(t["links"])
            notes.append(f"hand-drawn track {t['links']} deleted: removed from MANUAL_TRACKS with --write")
        elif gone:
            notes.append(f"hand-drawn track {t['links']}: {len(gone)} of {len(ks)} segments deleted "
                         "(not imported; delete the rest too to drop the link, or redraw it)")
    for g in btracks:
        if gkey(g) not in known and rkey(g) not in manual_seg:
            notes.append(f"generated track deleted or moved: {g[0]} {g[1:3]}->{g[3:5]} "
                         "(wrong link? fix board_data.py)")
    new = [t for t in segs if gkey(geom(t)) not in gen]
    acc = pcbnew.FromMM(0.05)
    parent = list(range(len(new)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    extra = {}     # new-track index -> extra segments (snap stubs, copied generated copper)

    def gen_path(seg, pt, member, lay):
        """generated segments (same layer and net) from the junction on seg to the member's position"""
        import heapq
        if member in (VIAS_ALL or {}):
            goal = VIAS_ALL[member]
        else:
            r, k = member.split(".")
            goal = B.PARTS[r][3].get(k)
        if goal is None:
            return []
        net = seg.GetNetname()
        adj = {}
        for o in segs:
            if o.GetLayer() == lay and o.GetNetname() == net and gkey(geom(o)) in gen:
                a, b = tuple(px(o.GetStart())), tuple(px(o.GetEnd()))
                d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
                adj.setdefault(a, []).append((b, d)); adj.setdefault(b, []).append((a, d))
        j = tuple(px(pt))
        a, b = tuple(px(seg.GetStart())), tuple(px(seg.GetEnd()))
        dist, prev, q = {j: 0}, {}, [(0, j)]
        for e in (a, b):
            if e == j:
                continue        # junction on the segment's own end: nothing to add there
            d = ((e[0] - j[0]) ** 2 + (e[1] - j[1]) ** 2) ** .5
            dist[e] = d; prev[e] = j; q.append((d, e))
        heapq.heapify(q)
        end = None
        while q:
            d, n = heapq.heappop(q)
            if d > dist.get(n, 1e18):
                continue
            if (n[0] - goal[0]) ** 2 + (n[1] - goal[1]) ** 2 < 15 ** 2:
                end = n; break
            for m, w in adj.get(n, []):
                if d + w < dist.get(m, 1e18):
                    dist[m] = d + w; prev[m] = n; heapq.heappush(q, (d + w, m))
        out = []
        seen = set()
        while end is not None and end in prev and end not in seen:
            seen.add(end)
            out.append(list(prev[end]) + list(end)); end = prev[end]
        return out

    ends_at = {}
    for t in new:
        for q in (t.GetStart(), t.GetEnd()):
            ends_at[tuple(px(q))] = ends_at.get(tuple(px(q)), 0) + 1
    ends = []      # (track index, terminal or None)
    for i, t in enumerate(new):
        lay = t.GetLayer()
        for pt in (t.GetStart(), t.GetEnd()):
            hits = [((p.GetPosition() - pt).EuclideanNorm(), pin_name(key, False)) for key, p in pads.items()
                    if p.IsOnLayer(lay) and p.HitTest(pt, acc)]
            hits += [((v.GetPosition() - pt).EuclideanNorm(), vid[v.m_Uuid.AsString()])
                     for v in via_items(board) if v.m_Uuid.AsString() in vid and v.HitTest(pt, acc)]
            shared = ends_at.get(tuple(px(pt)), 0) > 1 or any(
                o.GetLayer() == lay and o.HitTest(pt, acc) for j, o in enumerate(new) if j != i)
            if not hits and not shared:    # open end drawn just beside a pad: accept up to 0.3 mm
                near = pcbnew.FromMM(0.3)
                hits = [((p.GetPosition() - pt).EuclideanNorm(), pin_name(key, False)) for key, p in pads.items()
                        if p.IsOnLayer(lay) and p.HitTest(pt, near)]
                hits += [((v.GetPosition() - pt).EuclideanNorm(), vid[v.m_Uuid.AsString()])
                         for v in via_items(board) if v.m_Uuid.AsString() in vid and v.HitTest(pt, near)]
                if hits:   # draw the missing bit from the end to the pad / via centre
                    c = min(hits)
                    tgt = [o for k, o in pads.items() if pin_name(k, False) == c[1] and o.HitTest(pt, near)] or \
                          [v for v in via_items(board) if vid.get(v.m_Uuid.AsString()) == c[1]]
                    extra.setdefault(i, []).append(px(pt) + px(tgt[0].GetPosition()))
                if hits and f"snapped to {min(hits)[1]}" not in " ".join(notes[-1:]):
                    notes.append(f"track end at photo px {px(pt)} snapped to {min(hits)[1]} (ended beside it)")
            term = min(hits)[1] if hits else None     # several overlap (via on a finger): nearest centre
            if term and "." in term:
                pin_name(term)                        # record a '?' pin rename for the chosen pad only
            for j, o in enumerate(new):
                if j != i and o.GetLayer() == lay and o.HitTest(pt, acc):
                    parent[find(i)] = find(j)
            if term is None:
                for o in segs:
                    if gkey(geom(o)) in gen and o.GetLayer() == lay \
                            and o.HitTest(pt, acc) and o.GetNetname():
                        term = nearest_member(o.GetNetname(), pt, lay) or anchor(o.GetNetname())[1]
                        # the generated copper from here to that member is no longer drawn once this
                        # link counts as hand-drawn: copy it into the manual track
                        if term:
                            extra.setdefault(i, []).extend(gen_path(o, pt, term, lay))
                        break
            ends.append((i, term, pt))
    clusters = {}
    for i, term, pt in ends:
        c = clusters.setdefault(find(i), {"terms": [], "open": [], "idx": set()})
        c["idx"].add(i)
        if term and term not in c["terms"]:
            c["terms"].append(term)
        elif term is None:
            c["open"].append(px(pt))
    for c in clusters.values():
        lay = new[min(c["idx"])].GetLayerName()
        # a free end shared by two segments, or lying on another segment, is a joint, not a loose end
        cnt = {}
        for j in c["idx"]:
            for q in (px(new[j].GetStart()), px(new[j].GetEnd())):
                cnt[tuple(q)] = cnt.get(tuple(q), 0) + 1
        loose = []
        for p in c["open"]:
            if cnt[tuple(p)] > 1 or p in loose:
                continue
            v = pcbnew.VECTOR2I(*[pcbnew.FromMM(q / S + B.OFFSET_MM) for q in p])
            if not any(new[j].HitTest(v, acc) for j in c["idx"]
                       if p not in (px(new[j].GetStart()), px(new[j].GetEnd()))):
                loose.append(p)
        if len(c["terms"]) < 2:
            notes.append(f"new {lay} track touching only {c['terms'] or 'nothing'} (loose ends {loose}): "
                         "not imported; end it exactly on a pad, via or track")
            continue
        if loose:
            notes.append(f"new {lay} track {c['terms']}: loose ends at photo px {loose}")
        tracks.append({"layer": lay,
                       "links": list(zip(c["terms"], c["terms"][1:])),
                       "segs": [sg for sg in [px(new[j].GetStart()) + px(new[j].GetEnd()) for j in sorted(c["idx"])]
                                + [x for j in sorted(c["idx"]) for x in extra.get(j, [])]
                                if sg[:2] != sg[2:]]})      # no zero-length bits
    # moved / rotated footprints: move the part's photo pin positions with it
    moves = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        old = base.get("fps", {}).get(ref)
        if not old or ref not in B.PARTS:
            continue
        orot = old[2] if len(old) > 2 else fp.GetOrientationDegrees()
        new_xy, rot = px(fp.GetPosition()), fp.GetOrientationDegrees()
        if max(abs(a - b) for a, b in zip(old[:2], new_xy)) <= 1 and abs(rot - orot) < 0.1:
            continue
        import math
        d = math.radians(-(rot - orot))       # KiCad angles are counter-clockwise, y points down
        c_, s_ = math.cos(d), math.sin(d)
        pins = {}
        src = base.get("pins", {}).get(ref, B.PARTS[ref][3])
        for k, (x, y) in src.items():
            dx, dy = x - old[0], y - old[1]
            pins[k] = (round(new_xy[0] + c_ * dx - s_ * dy), round(new_xy[1] + s_ * dx + c_ * dy))
        moves[ref] = pins
        notes.append(f"{ref} moved/rotated: photo pins {B.PARTS[ref][3]} -> {pins}")
    # merge net entries with the same name
    merged = {}
    for name, members in nets:
        key = name or members[0]
        e = merged.setdefault(key, [name, []])
        e[1] += [m for m in members if m not in e[1]]
    return {"nets": [tuple(v) for v in merged.values()], "tracks": tracks, "notes": notes,
            "renames": renames, "moves": moves, "dropped": dropped}

def pending(e):
    """drop what board_data.py already has"""
    have_nets = {(n, tuple(m)) for n, m in getattr(B, "PCB_NETS", [])}
    have_links = {tuple(l) for t in getattr(B, "MANUAL_TRACKS", []) for l in t["links"]}
    resolved = json.load(open(os.path.join(HERE, "nets_resolved.json")))
    def done(n, m):
        if (n, tuple(m)) in have_nets or len(set(m)) < 2:
            return True
        d = resolved.get(n) if n else None
        mem = set(d["pins"] + d["vias"]) if d else set()
        return bool(d) and set(m) <= mem
    e["nets"] = [(n, m) for n, m in e["nets"] if not done(n, m)]
    # a track whose links are already imported is new only if its route differs: then it replaces
    # the old MANUAL_TRACKS entries with those links
    keep = []
    for t in e["tracks"]:
        ls = {tuple(l) for l in t["links"]}
        if not ls <= have_links:
            keep.append(t); continue
        old = [m for m in getattr(B, "MANUAL_TRACKS", []) if {tuple(l) for l in m["links"]} & ls]
        rs = lambda sg: [round(v) for v in sg]
        oseg = {gkey([m["layer"]] + rs(sg)) for m in old for sg in m["segs"]}
        nseg = {gkey([t["layer"]] + rs(sg)) for sg in t["segs"] if rs(sg)[:2] != rs(sg)[2:]}
        if not nseg <= oseg:
            t["replaces"] = [m["links"] for m in old]
            keep.append(t)
    e["tracks"] = keep
    e["moves"] = {r: p for r, p in e.get("moves", {}).items()
                  if any(max(abs(a - b) for a, b in zip(p[k], B.PARTS[r][3][k])) > 1 for k in p)}
    return e

def has_edits(board):
    if not os.path.exists(BASE):
        return None
    e = pending(find_edits(board, json.load(open(BASE))))
    e["dropped"] = [l for l in e.get("dropped", [])
                    if any(t["links"] == l for t in getattr(B, "MANUAL_TRACKS", []))]
    return e if (e["nets"] or e["tracks"] or e["moves"] or e["dropped"]) else None

def insert(text, table, lines):
    m = re.search(rf"^{table} = \[\n(.*?)^\]$", text, re.S | re.M)
    if not m:
        text = text.rstrip("\n") + f"\n\n{table} = [\n]\n"
        m = re.search(rf"^{table} = \[\n(.*?)^\]$", text, re.S | re.M)
    return text[:m.end(1)] + "".join(l + "\n" for l in lines) + text[m.end(1):]

def main():
    write = "--write" in sys.argv
    if not os.path.exists(BASE):
        raise SystemExit("no .pcb_baseline.json: run build_pcb.py first")
    board = pcbnew.LoadBoard(PCB)
    e = pending(find_edits(board, json.load(open(BASE))))
    nets, tracks, moves = e["nets"], e["tracks"], e["moves"]
    dropped = [l for l in e.get("dropped", []) if any(t["links"] == l for t in getattr(B, "MANUAL_TRACKS", []))]
    for n, m in nets:
        print(f"net  {n or '(join)'}: {' + '.join(m)}")
    for t in tracks:
        if t.get("replaces"):
            print(f"redrawn: replaces hand-drawn track(s) {t['replaces']}")
        print(f"track {t['layer']}: {' - '.join(a for a, _ in t['links'])} - {t['links'][-1][1]}"
              f"  ({len(t['segs'])} segments)")
    for (ref, q), num in e["renames"].items():
        print(f"rename photo pin {ref}.{q} -> {ref}.{num} (the pad build_pcb fitted it to)")
    for n in e["notes"]:
        print("note:", n)
    if not (nets or tracks or moves or dropped):
        print("nothing new to import")
        return
    if not write:
        print("\ndry run: add --write to put this into board_data.py")
        return
    today = datetime.date.today().isoformat()
    text = open(DATA).read()
    for (ref, q), num in e["renames"].items():
        xy = B.PARTS[ref][3][q]
        text, n = re.subn(rf'"{re.escape(q)}": \({xy[0]}, {xy[1]}\)', f'"{num}": ({xy[0]}, {xy[1]})', text)
        if n != 1:
            print(f"!! could not rename {ref}.{q} in PARTS: do it by hand")
        text = re.sub(rf'"{ref}\.{re.escape(q)}"', f'"{ref}.{num}"', text)
    for ref, pins in moves.items():     # rewrite the part's pin coordinates inside its own PARTS entry
        m = re.search(rf'^    "{re.escape(ref)}": .*?(?=^    "|^    #|^}})', text, re.M | re.S)
        if not m:
            print(f"!! could not find PARTS entry {ref}: move it by hand"); continue
        blk = m.group(0)
        for k, (x, y) in B.PARTS[ref][3].items():
            blk, n = re.subn(rf'\({x}, {y}\)', f'({pins[k][0]}, {pins[k][1]})', blk, count=1)
            if n != 1:
                print(f"!! could not move {ref}.{k} in PARTS: do it by hand")
        text = text[:m.start()] + blk + text[m.end():]
    dropped = dropped + [l for t in tracks for l in t.get("replaces", []) if l not in dropped]
    for l in dropped:       # comment out the whole MANUAL_TRACKS entry
        m = re.search(r'^    \{"layer": "[FB]\.Cu", "links": ' + re.escape(repr(l)) + r',.*?\n     "segs": [^\n]*\n',
                      text, re.M)
        if m:
            text = text[:m.start()] + "".join("    # " + x.strip() + "\n" for x in
                                              ([f"deleted in the board editor {today}:"] + m.group(0).splitlines())) \
                + text[m.end():]
        else:
            print(f"!! could not find MANUAL_TRACKS entry {l}: remove it by hand")
    text = insert(text, "PCB_NETS", [f"    ({n!r}, {m!r}),  # {today}" for n, m in nets])
    text = insert(text, "MANUAL_TRACKS", [
        f'    {{"layer": "{t["layer"]}", "links": {t["links"]!r},  # {today}\n'
        f'     "segs": {[[round(v) for v in s] for s in t["segs"] if [round(v) for v in s[:2]] != [round(v) for v in s[2:]]]!r}}},'
        for t in tracks])
    open(DATA, "w").write(text)
    print(f"\nwrote {len(nets)} net edits, {len(moves)} moved parts, {len(dropped)} dropped and {len(tracks)} tracks to board_data.py; now rebuild:")
    print("  python3 resolve.py && python3 gen_sch.py && <venv>/python trace_paths.py && python3 build_pcb.py")

if __name__ == "__main__":
    main()
