#!/usr/bin/env python3
"""ZOYI ZT703S with OpenOSC firmware: SCPI over the USB serial port (CDC).

    python3 zt703s.py idn
    python3 zt703s.py grab [--ch 1 2] [--out capture]          # read what is on screen now
    python3 zt703s.py single --ch 1 2 --tscale 2e-3 --trig-src CHAN2 --trig-slope NEG --trig-level 1.5
                            [--coup1 AC] [--scale1 0.5] [--scale2 1] [--timeout 60] [--out telegram]
    python3 zt703s.py cmd "TIM:SCAL?"                           # any SCPI command / query

Writes <out>.csv (t, ch1 V, ch2 V ...) and <out>.png when matplotlib is available.
Preamble (WAV:PRE?): format,type,points,count,xinc,xorig,xref,yinc,yorig,yref; volts = (byte - yref - yorig) * yinc.
Only the 200/100 profile has USB data. The scope's USB is NOT isolated from its inputs, and both channels share
one ground: clip both probe grounds to the same node.
"""
import argparse, sys, time
import serial

PORT = "/dev/ttyACM0"


class Scope:
    def __init__(self, port=PORT, timeout=3):
        self.s = serial.Serial(port, 115200, timeout=timeout)
        self.s.reset_input_buffer()

    def w(self, cmd):
        self.s.write((cmd + "\n").encode())

    def q(self, cmd, timeout=None):
        old = self.s.timeout
        if timeout: self.s.timeout = timeout
        self.w(cmd)
        r = self.s.readline().decode(errors="replace").strip()
        self.s.timeout = old
        return r

    def check(self, cmd):
        """send a setting and report the error queue (so a wrong command name shows at once)"""
        self.w(cmd)
        e = self.q("SYST:ERR?")
        if not e.startswith("0"):
            print(f"  !! {cmd}: {e}", file=sys.stderr)
        return e

    def block(self):
        """read an IEEE 488.2 definite-length block: #<n><len><data>\\n"""
        h = self.s.read(2)
        if len(h) < 2 or h[:1] != b"#":
            raise IOError(f"no block header, got {h!r}")
        n = int(h[1:2])
        ln = int(self.s.read(n))
        data = b""
        while len(data) < ln:
            chunk = self.s.read(ln - len(data))
            if not chunk:
                raise IOError(f"short block: {len(data)} of {ln} bytes")
            data += chunk
        self.s.read(1)          # trailing LF
        return data

    def channel(self, ch):
        self.w(f"WAV:SOUR CHAN{ch};:WAV:MODE RAW;:WAV:FORM BYTE")
        pre = [float(x) for x in self.q("WAV:PRE?").split(",")]
        self.w("WAV:DATA?")
        raw = self.block()
        xinc, xorig, yinc, yorig, yref = pre[4], pre[5], pre[7], pre[8], pre[9]
        volts = [(b - yref - yorig) * yinc for b in raw]
        return xinc, xorig, volts


def save(out, chans, xinc, xorig):
    n = min(len(v) for v in chans.values())
    with open(out + ".csv", "w") as f:
        f.write("t_s," + ",".join(f"ch{c}_V" for c in chans) + "\n")
        for i in range(n):
            f.write(f"{xorig + i * xinc:.9g}," + ",".join(f"{chans[c][i]:.4g}" for c in chans) + "\n")
    print(f"wrote {out}.csv ({n} points, {n * xinc * 1e3:.3f} ms)")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(len(chans), 1, sharex=True, figsize=(14, 3 * len(chans)))
        axs = axs if len(chans) > 1 else [axs]
        t = [(xorig + i * xinc) * 1e3 for i in range(n)]
        for ax, (c, v) in zip(axs, chans.items()):
            ax.plot(t, v[:n], lw=0.6)
            ax.set_ylabel(f"CH{c} [V]")
            ax.grid(alpha=0.3)
        axs[-1].set_xlabel("t [ms]")
        fig.tight_layout()
        fig.savefig(out + ".png", dpi=110)
        print(f"wrote {out}.png")
    except ImportError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["idn", "grab", "single", "cmd"])
    ap.add_argument("command", nargs="?")
    ap.add_argument("--port", default=PORT)
    ap.add_argument("--ch", type=int, nargs="+", default=[1])
    ap.add_argument("--out", default="capture")
    ap.add_argument("--tscale", type=float)
    ap.add_argument("--trig-src"); ap.add_argument("--trig-slope"); ap.add_argument("--trig-level", type=float)
    ap.add_argument("--coup1"); ap.add_argument("--coup2")
    ap.add_argument("--scale1", type=float); ap.add_argument("--scale2", type=float)
    ap.add_argument("--timeout", type=float, default=60)
    a = ap.parse_args()
    sc = Scope(a.port)
    if a.action == "idn":
        print(sc.q("*IDN?"))
        return
    if a.action == "cmd":
        if a.command.rstrip().endswith("?"):
            print(sc.q(a.command))
        else:
            print(sc.check(a.command))
        return
    if a.action == "single":
        for c in a.ch:
            sc.check(f"CHAN{c}:DISP ON")
        for c, coup, scale in ((1, a.coup1, a.scale1), (2, a.coup2, a.scale2)):
            if coup: sc.check(f"CHAN{c}:COUP {coup}")
            if scale: sc.check(f"CHAN{c}:SCAL {scale}")
        if a.tscale: sc.check(f"TIM:SCAL {a.tscale}")
        if a.trig_src: sc.check(f"TRIG:EDGE:SOUR {a.trig_src}")
        if a.trig_slope: sc.check(f"TRIG:EDGE:SLOP {a.trig_slope}")
        if a.trig_level is not None: sc.check(f"TRIG:EDGE:LEV {a.trig_level}")
        sc.check("TRIG:SWE NORM")      # AUTO would fire without a trigger
        sc.check("SING")
        print(f"armed, waiting up to {a.timeout:.0f} s for a trigger (press the bell button now) ...")
        r = sc.q("*OPC?", timeout=a.timeout)
        if r != "1":
            print(f"no trigger ({r!r})")
            sys.exit(1)
    chans = {}
    for c in a.ch:
        xinc, xorig, v = sc.channel(c)
        chans[c] = v
    save(a.out, chans, xinc, xorig)


if __name__ == "__main__":
    main()
