"""Merge NETS, VIA_NETS and FRONT_LINKS from board_data into one pin/via-level netlist.

python3 resolve.py  -> prints the nets and writes nets_resolved.json next to this file.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import board_data as B

PIC = {1: "RA2", 2: "RA3", 3: "RA4", 4: "MCLR", 6: "RB0", 7: "RB1", 8: "RB2", 9: "RB3",
       10: "RB4", 11: "RB5", 12: "RB6", 13: "RB7", 15: "RA6", 16: "RA7", 17: "RA0", 18: "RA1"}

def resolve():
    parent = {}
    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        parent[find(a)] = find(b)
    names = {}      # item -> list of (name, source)
    def node(x):
        return x if (x.startswith("v") and x[1:].isdigit()) else ("P:" + (x if "." in x else x + ".1"))
    for name, (src, members) in B.NETS.items():
        nodes = [node(m) for m in members]
        for n in nodes:
            find(n)
        for a, b in zip(nodes, nodes[1:]):
            union(a, b)
        names.setdefault(nodes[0], []).append((name, src))
    for vias, name in B.VIA_NETS:
        for a, b in zip(vias, vias[1:]):
            union(a, b)
        find(vias[0])
        if name:
            names.setdefault(vias[0], []).append((name, "back"))
    for a, b in B.FRONT_LINKS:
        union(node(a), node(b))
    for name, members in getattr(B, "PCB_NETS", []):     # set in the board editor
        nodes = [node(m) for m in members]
        for n in nodes:
            find(n)
        for a, b in zip(nodes, nodes[1:]):
            union(a, b)
        if name:
            names.setdefault(nodes[0], []).append((name, "pcb"))
    for t in getattr(B, "MANUAL_TRACKS", []):             # drawn in the board editor
        for a, b in t["links"]:
            union(node(a), node(b))
    groups = {}
    for x in list(parent):
        groups.setdefault(find(x), []).append(x)
    out, problems = {}, []
    for root, items in groups.items():
        nm = sorted({n for it in items for n in names.get(it, [])})
        uniq = sorted({n for n, _ in nm})
        if len(uniq) > 1:
            problems.append(f"merged names {uniq}")
        if uniq:
            name = uniq[0]
            src = sorted({s for n, s in nm})
        else:
            pins = sorted(i[2:] for i in items if i.startswith("P:"))
            pic = [p for p in pins if p.startswith("U1.")]
            if pic:
                name = PIC[int(pic[0][3:])]
            elif pins:
                name = "N_" + pins[0].replace(".", "_")
            else:
                name = "N_" + "_".join(sorted(items, key=lambda s: int(s[1:])))
            src = ["photo"]
        pins = sorted(i[2:] for i in items if i.startswith("P:"))
        vias = sorted((i for i in items if not i.startswith("P:")), key=lambda s: int(s[1:]))
        if name in out:
            problems.append(f"duplicate name {name}")
            name += "_2"
        out[name] = {"pins": pins, "vias": vias, "source": src}
    # sanity: every pin ref exists
    for name, d in out.items():
        for p in d["pins"]:
            ref, pin = p.split(".")
            if ref not in B.PARTS:
                problems.append(f"{name}: unknown ref {ref}")
            elif pin not in B.PARTS[ref][3] and ref not in ("U1",) \
                    and not any(k.startswith("?") for k in B.PARTS[ref][3]) and not B.PARTS[ref][2].startswith("TestPoint"):
                problems.append(f"{name}: {p} has no photo pad")
    return out, problems

if __name__ == "__main__":
    nets, problems = resolve()
    for n in sorted(nets):
        d = nets[n]
        print(f"{n:12s} {','.join(d['source']):14s} {' '.join(d['pins'])}   [{' '.join(d['vias'])}]")
    print("\n".join(problems) or "no problems")
    json.dump(nets, open(os.path.join(os.path.dirname(__file__), "nets_resolved.json"), "w"), indent=1)
