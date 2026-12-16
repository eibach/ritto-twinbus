#!/usr/bin/env python3
"""Draw the documentation figures (docs/img/*.svg) from our own scope captures.

Inputs : derived/scope/bell1_bus.csv  (CH1 DC, a against b, bell 1 telegram on the house bus)
         derived/scope/bell2_bus.csv  (CH1 AC, bell 2 telegram + phone 2 acknowledgement)
Outputs: docs/img/bus_bell1.svg, bus_bell2_ack.svg, fm0_zoom.svg, fm0_coding.svg,
         telegram_structure.svg, bus_levels.svg

The bell 1 capture is sliced and decoded here as well; the script stops if the decode does not give
the known bell 1 telegram, so the figures cannot silently show something else.
"""
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/img"
H = 31.25e-6                      # half-cell
A_WORD, B_WORD = "11111111000", "11110000000"
BELL1 = "AAABABBBA ABBBABBAB AABAABAAA ABAAAAAAB"

plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e4e4e4", "grid.linewidth": 0.6,
    "svg.fonttype": "none",
})
C_SIG, C_PRE, C_GRP, C_ACK, C_TXT = "#1f4e79", "#f2e6c9", "#dbe8f5", "#f5d9d9", "#333333"


def load(name):
    d = np.loadtxt(ROOT / f"derived/scope/{name}.csv", delimiter=",", skiprows=1)
    return d[:, 0], d[:, 1]


def slice_levels(t, v, hyst=0.35, win=401):
    """Comparator with hysteresis around a moving mean; returns edge times and the logic trace."""
    base = np.convolve(v, np.ones(win) / win, "same")
    s = np.zeros(len(v), int)
    state = int(v[0] > base[0])
    for i, (x, b) in enumerate(zip(v, base)):
        if state and x < b - hyst:
            state = 0
        elif not state and x > b + hyst:
            state = 1
        s[i] = state
    e = np.flatnonzero(np.diff(s)) + 1
    return t[e], s


def decode(edges):
    """Edge times -> list of (t_start, t_end, unit) and FM0 symbols with their times."""
    lv = np.diff(edges)
    units = []
    for t0, L in zip(edges[:-1], lv):
        u = L / H
        if 0.6 <= u < 1.5:
            c = "H"
        elif 1.5 <= u < 2.5:
            c = "2H"
        elif 2.5 <= u < 3.6:
            c = "3H"
        elif 5.5 <= u < 8.0:
            c = "G"
        else:
            c = None
        units.append((t0, t0 + L, c))
    # keep the longest run of valid units (the telegram)
    best, cur = (0, 0), None
    for i, (_, _, c) in enumerate(units + [(0, 0, None)]):
        if c and cur is None:
            cur = i
        elif not c and cur is not None:
            if i - cur > best[1] - best[0]:
                best = (cur, i)
            cur = None
    units = units[best[0]:best[1]]
    syms, i = [], 0               # (t0, t1, symbol) with symbol in '0','1','|','#'
    while i < len(units):
        t0, t1, c = units[i]
        if c == "H" and i + 1 < len(units) and units[i + 1][2] == "H":
            syms.append((t0, units[i + 1][1], "1")); i += 2; continue
        syms.append((t0, t1, {"2H": "0", "3H": "|", "G": "#"}.get(c, "?"))); i += 1
    return units, syms


def words_of(syms):
    bits = "".join(s for _, _, s in syms)
    first1 = bits.index("1")
    start = max(bits.rfind("|", 0, first1), bits.rfind("#", 0, first1))
    out, i = [], start
    while i < len(bits):
        j = i + 1
        while j < len(bits) and bits[j] not in "|#":
            j += 1
        w = bits[i + 1:j]
        if w:
            out.append((syms[i + 1][0], syms[j - 1][1], "A" if w == A_WORD else "B" if w == B_WORD else "?"))
        i = j
    return out, syms[start][1]


def bell1_figures():
    t, v = load("bell1_bus")
    edges, logic = slice_levels(t, v)
    units, syms = decode(edges)
    words, pre_end = words_of(syms)
    got = "".join(w for _, _, w in words[:36])
    want = BELL1.replace(" ", "")
    if got != want:
        raise SystemExit(f"bell1 decode mismatch: {got} != {want}")
    tms = t * 1e3
    tel0, tel1 = units[0][0] * 1e3, words[35][1] * 1e3
    idle = np.median(v[(tms < tel0 - 1)])

    # --- full telegram on the bus -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.add_patch(Rectangle((tel0, 27.8), pre_end * 1e3 - tel0, 5.4, color=C_PRE, zorder=0))
    ax.text((tel0 + pre_end * 1e3) / 2, 32.95, "preamble\n159 × \"0\"", ha="center", va="top", color=C_TXT, fontsize=8.5)
    for g in range(4):
        a, b = words[9 * g][0] * 1e3, words[9 * g + 8][1] * 1e3
        ax.add_patch(Rectangle((a, 27.8), b - a, 5.4, color=C_GRP, zorder=0))
        ax.text((a + b) / 2, 32.95, f"group {g + 1}\n{want[9 * g:9 * g + 9]}", ha="center", va="top",
                color=C_TXT, family="monospace", fontsize=7.5)
    ax.plot(tms, v, color=C_SIG, lw=0.5)
    ax.axhline(idle, color="#888", lw=0.8, ls="--")
    ax.text(tms[-1] - 1, idle + 0.45, f"idle {idle:.2f} V", color="#555", fontsize=9, ha="right",
            bbox=dict(fc="white", ec="none", pad=1))
    ax.set_xlim(tms[0], tms[-1]); ax.set_ylim(27.8, 33.2)
    ax.set_xlabel("time [ms]"); ax.set_ylabel("U(a–b) [V]")
    ax.set_title("Bell 1 telegram from the door station, measured on the house bus (DC coupled)", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "bus_bell1.svg"); plt.close(fig)

    # --- zoom: end of preamble, group start ---------------------------------------------------
    z0, z1 = pre_end * 1e3 - 0.45, words[1][1] * 1e3 + 0.15
    m = (tms >= z0) & (tms <= z1)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, gridspec_kw={"height_ratios": [3, 1.3]})
    a1.plot(tms[m], v[m], color=C_SIG, lw=0.9)
    a1.set_ylabel("U(a–b) [V]")
    a1.set_title("Zoom: preamble end, first two words (A, A) of group 1 — same capture", loc="left")
    a2.step(tms[m], logic[m], where="post", color="#444", lw=0.9)
    a2.set_yticks([0, 1]); a2.set_ylabel("sliced"); a2.set_xlabel("time [ms]")
    top = v[m].max() + 0.15
    for s0, s1, s in syms:
        s0, s1 = s0 * 1e3, s1 * 1e3
        if s1 < z0 or s0 > z1:
            continue
        lab = {"|": "sync\n3H", "#": "sep"}.get(s, s)
        col = "#b03030" if s in "|#" else C_TXT
        a1.text((s0 + s1) / 2, top, lab, ha="center", va="bottom", fontsize=8, color=col, family="monospace")
        a2.axvline(s0, color="#bbb", lw=0.5)
    for w0, w1, w in words[:2]:
        a1.annotate("", xy=(w0 * 1e3, top + 0.55), xytext=(w1 * 1e3, top + 0.55),
                    arrowprops=dict(arrowstyle="<->", color="#2a7a2a"))
        a1.text((w0 + w1) * 1e3 / 2, top + 0.6, f"word {w} = {A_WORD if w == 'A' else B_WORD}",
                ha="center", va="bottom", fontsize=8.5, color="#2a7a2a")
    a1.set_ylim(v[m].min() - 0.2, top + 1.0)
    a1.set_xlim(z0, z1)
    fig.tight_layout(); fig.savefig(OUT / "fm0_zoom.svg"); plt.close(fig)
    return idle, v


def bell2_figure():
    t, v = load("bell2_bus")
    tms = t * 1e3
    fig, ax = plt.subplots(figsize=(10, 3.6))
    spans = [(-0.2, 39.2, C_GRP, "bell 2 telegram (door station / supply)\n≈ 2.45 Vpp"),
             (50.5, 89.0, C_ACK, "acknowledgement from phone 2\n≥ 11.5 Vpp, clipped at the screen edge")]
    for a, b, c, lab in spans:
        ax.axvspan(a, b, color=c, zorder=0)
        ax.text((a + b) / 2, 5.3, lab, ha="center", va="top", fontsize=9, color=C_TXT)
    ax.plot(tms, v, color=C_SIG, lw=0.45)
    ax.axhline(-8.96, color="#b03030", lw=0.8, ls=":")
    ax.text(tms[-1], -8.7, "scope limit", ha="right", color="#b03030", fontsize=8.5)
    ax.set_xlim(tms[0], tms[-1]); ax.set_ylim(-9.6, 5.6)
    ax.set_xlabel("time after the bell telegram starts [ms]"); ax.set_ylabel("U(a–b), AC coupled [V]")
    ax.set_title("Bell 2 and the called phone's acknowledgement 50 ms later (house bus)", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "bus_bell2_ack.svg"); plt.close(fig)


def coding_figure():
    """Synthetic FM0 example: three preamble zeros, sync, word A, sync, start of word B."""
    seq = ["0", "0", "0", "|"] + list(A_WORD) + ["|"] + list(B_WORD[:6])
    lv, labs = [], []
    for s in seq:
        n = {"0": [2], "1": [1, 1], "|": [3]}[s]
        labs.append((len(lv), len(n), s))
        lv += n
    x, lvl, xs, ys = 0.0, 1, [0.0], [1]
    for n in lv:
        x += n; xs.append(x); ys.append(lvl); lvl ^= 1
        xs.append(x); ys.append(lvl)
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ax.plot(np.array(xs[:-1]) * 31.25, ys[:-1], color=C_SIG, lw=1.4, drawstyle="default")
    pos = np.concatenate([[0], np.cumsum(lv)])
    for k, (i0, n, s) in enumerate(labs):
        a, b = pos[i0] * 31.25, pos[i0 + n] * 31.25
        ax.axvline(a, color="#ccc", lw=0.6, zorder=0)
        col = "#b03030" if s == "|" else C_TXT
        ax.text((a + b) / 2, 1.18, "sync" if s == "|" else s, ha="center", fontsize=9, color=col, family="monospace")
    sA = pos[labs[4][0]] * 31.25; eA = pos[labs[14][0] + labs[14][1]] * 31.25
    ax.annotate("", xy=(sA, -0.35), xytext=(eA, -0.35), arrowprops=dict(arrowstyle="<->", color="#2a7a2a"))
    ax.text((sA + eA) / 2, -0.55, "word A = 11111111000 (11 bits, 0.69 ms, then a 94 µs sync)", ha="center",
            va="top", color="#2a7a2a", fontsize=9)
    ax.text(0, -0.55, "preamble …", va="top", fontsize=9, color=C_TXT)
    ax.set_ylim(-0.9, 1.45); ax.set_yticks([0, 1], ["low", "high"]); ax.grid(False)
    ax.set_xlim(0, pos[-1] * 31.25)
    ax.set_xlabel("time [µs]   (H = 31.25 µs: \"1\" = H+H, \"0\" = 2H, sync = 3H, every level boundary is a transition)")
    ax.set_title("Biphase-mark (FM0) coding on the TwinBus", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "fm0_coding.svg"); plt.close(fig)


def structure_figure():
    pre = 159 * 62.5e-3                          # ms
    wA = (8 * 2 * 31.25 + 3 * 62.5) / 1e3        # 8 ones + 3 zeros = 0.6875 ms
    sync, sep = 3 * 31.25e-3, 0.213
    fig, ax = plt.subplots(figsize=(10, 2.3))
    x = 0.0
    ax.add_patch(Rectangle((x, 0), pre, 1, color=C_PRE, ec="#999")); ax.text(pre / 2, 0.5, "preamble\n159 × \"0\" ≈ 9.9 ms", ha="center", va="center", fontsize=9)
    x = pre
    for g in range(4):
        g0 = x
        for w in range(9):
            x += sync if (w > 0 or g == 0) else 0
            ax.add_patch(Rectangle((x, 0.1), wA, 0.8, color=C_GRP, ec="#7f9fbf", lw=0.5))
            x += wA
        ax.text((g0 + x) / 2, 1.15, f"group {g + 1}: 9 words", ha="center", fontsize=9)
        if g < 3:
            ax.add_patch(Rectangle((x, 0), sep, 1, color="#b03030")); x += sep
    ax.text(x + 0.3, 0.5, f"≈ {x:.0f} ms", va="center", fontsize=9)
    ax.text(pre + 0.1, -0.35, "each word: 11 bits, A = 11111111000 or B = 11110000000, words separated by a 3H sync;"
            " groups separated by a 213 µs level (red)", fontsize=8.5, va="top")
    ax.set_xlim(-0.3, x + 3); ax.set_ylim(-0.75, 1.5); ax.axis("off")
    ax.set_title("Telegram structure (36 words in 4 groups of 9)", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "telegram_structure.svg"); plt.close(fig)


def levels_figure(idle, bell):
    lo, hi = np.percentile(bell, [1, 99])
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    rows = [("idle", idle - 0.5, idle + 0.5, "#888", "30.45 V, ≈1 Vpp ripple"),
            ("door station telegram", lo, hi, C_SIG, f"{lo:.1f}–{hi:.1f} V  (≈{hi - lo:.1f} Vpp)"),
            ("phone telegram", idle - 8.96, idle + 2.52, "#b03030",
             "≥ 11.5 Vpp, mostly below idle (clipped)")]
    for k, (lab, a, b, c, note) in enumerate(rows):
        ax.barh(k, b - a, left=a, color=c, alpha=0.8, height=0.5)
        ax.text(b + 0.3, k, note, va="center", fontsize=9)
    ax.text(idle - 8.96 - 0.3, 2, "◄ more", va="center", ha="right", fontsize=8.5, color="#b03030")
    ax.axvline(idle, color="#888", ls="--", lw=0.8)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlim(18, 44); ax.set_xlabel("U(a–b) [V]")
    ax.set_title("Voltage on the house bus (Entravox supply, 2 phones, chime)", loc="left")
    fig.tight_layout(); fig.savefig(OUT / "bus_levels.svg"); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idle, bell = bell1_figures()
    bell2_figure()
    coding_figure()
    structure_figure()
    levels_figure(idle, bell)
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
