#!/usr/bin/env python3
"""Decode Ritto TwinBus FSK from a Saleae Logic 2 .sal capture (channel 0).

Usage: python3 twinbus_decode.py capture.sal [channel]

Findings this implements (from Bernhard's 2021 capture):
  - binary FSK, phase-continuous: '0' = half cycle of 8 kHz, '1' = full cycle of 16 kHz
    -> identical to biphase-mark (FM0) at 16 kbit/s, half-cell 31.25 us
  - a run of 3 half-cells (~94 us) is a code violation used as word sync
  - word = 11 bits + sync = 12.5 bit cells = 0.78 ms
Note: the .sal digital-N.bin layout was reverse engineered from one file; it may differ
between Logic 2 versions.
"""
import io, json, struct, sys, zipfile

def varints(blob):
    i, out = 0, []
    while i < len(blob):
        x = blob[i]; n = (x >> 6) + 1; v = x & 0x3F
        for j in range(1, n):
            v = (v << 7) | (blob[i + j] & 0x7F)
        rep = 1
        if n > 1 and blob[i + n - 1] & 0x80:      # run-length flag -> idle stretch
            rep = blob[i + n] + 1; i += 1
        out.append(v + 1 if rep == 1 else ('IDLE', (v + 1) * rep)); i += n
    return out

def transitions(binfile):
    b = binfile; p = 40; tr = []; rate = None
    while p < len(b) - 48:
        s, e, l, k, st, nb = struct.unpack_from('<QQQQQQ', b, p)
        if l and e - s == l and l < 1 << 24 and 1e5 < k < 1e9 and nb < 1 << 20 and p + 48 + nb <= len(b):
            rate = k; t = s
            for v in varints(b[p + 48:p + 48 + nb]):
                if isinstance(v, tuple): t += v[1]; continue
                t += v
                if t < e: tr.append(t)
            p += 48 + nb; continue
        p += 1
    return sorted(set(tr)), rate

def main():
    sal, ch = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
    z = zipfile.ZipFile(sal)
    tr, rate = transitions(z.read(f'digital-{ch}.bin'))
    t = [x / rate for x in tr]
    f = []                                   # glitch filter (<10 us pulses)
    for x in t:
        if f and x - f[-1] < 10e-6: f.pop()
        else: f.append(x)
    H = 31.25e-6
    segs, cur = [], [f[0]]
    for a, c in zip(f, f[1:]):
        if c - a > 4.5 * H: segs.append(cur); cur = [c]
        else: cur.append(c)
    segs.append(cur)
    for sg in segs:
        if len(sg) < 4: continue
        runs = ''.join(str(round((c - a) / H)) for a, c in zip(sg, sg[1:]))
        bits, i = '', 0
        while i < len(runs):
            if runs[i] == '2': bits += '0'; i += 1
            elif runs[i:i + 2] == '11': bits += '1'; i += 2
            elif runs[i] == '3': bits += '|'; i += 1
            else: bits += '?'; i += 1
        print(f'{sg[0]:10.5f}s {1e3*(sg[-1]-sg[0]):6.2f}ms {bits}')

if __name__ == '__main__':
    main()
