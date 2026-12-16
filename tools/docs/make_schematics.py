#!/usr/bin/env python3
"""Draw the circuit figures for the docs with schemdraw:

  docs/img/bus_model.svg   how the TwinBus works electrically (supply feed, a station's TX/RX)
  docs/img/rx_tap.svg      our receive tap as built (tap, clamp, bias, modified LM393 module, ESP32-S3)

    <venv>/bin/pip install schemdraw
    <venv>/bin/python tools/docs/make_schematics.py
"""
import pathlib
import schemdraw
import schemdraw.elements as elm

OUT = pathlib.Path(__file__).resolve().parents[2] / "docs/img"
schemdraw.config(bgcolor="white", fontsize=11, lw=1.3)
BLUE, RED, GREY, GREEN = "#1f4e79", "#a83232", "#777777", "#2a7a2a"


def box(d, x0, y0, x1, y1, text, color=GREY):
    """Dashed outline with a title in the top-left corner."""
    d += elm.Line().at((x0, y0)).to((x1, y0)).linestyle("--").color(color)
    d += elm.Line().at((x1, y0)).to((x1, y1)).linestyle("--").color(color)
    d += elm.Line().at((x1, y1)).to((x0, y1)).linestyle("--").color(color)
    d += elm.Line().at((x0, y1)).to((x0, y0)).linestyle("--").color(color)
    d += elm.Label().at((x0 + 0.15, y1 - 0.1)).label(text, loc="center", halign="left", valign="top", color=color)


def bus_model():
    with schemdraw.Drawing(file=str(OUT / "bus_model.svg"), show=False) as d:
        # ---- supply: DC source and electronic choke ----
        d += (src := elm.SourceV().up().at((0, 0)).label("≈ 30 V\nDC", loc="bottom"))
        d += elm.Line().up(0.5)
        d += elm.Line().right(0.6)
        d += (ch := elm.Inductor2(loops=3).right(2.4).label("electronic choke\n(low R for DC,\nhigh Z at 0.3–16 kHz)", loc="top"))
        d += elm.Line().right(1.4)
        d += (a_sup := elm.Dot())
        d += elm.Line().at(src.start).down(0.5)
        d += elm.Line().right(4.4)
        d += (b_sup := elm.Dot())
        d += elm.Line().at(a_sup.center).down(1.3)
        d += (rx := elm.MeterV().down(1.9).label("receiver\nsenses U(a–b)", loc="bottom", ofst=0.3))
        d += elm.Line().down().toy(b_sup.center)
        box(d, -1.6, -1.1, 5.4, 5.2, "Supply", BLUE)

        # ---- the pair ----
        d += elm.Line().at(a_sup.center).right(3.2).label("a", loc="top")
        d += (a_st := elm.Dot())
        d += elm.Line().at(b_sup.center).right(3.2).label("b", loc="bottom")
        d += (b_st := elm.Dot())
        d += elm.Label().at((7.0, -0.9 + b_sup.center[1])).label("two wires:\nDC + data + speech", color=GREY)

        # ---- station: bridge, LINE+, current sink, mic current source ----
        d += (br := elm.Ic(pins=[elm.IcPin("a", side="left", slot="2/2"),
                                         elm.IcPin("b", side="left", slot="1/2"),
                                         elm.IcPin("+", side="right", slot="2/2"),
                                         elm.IcPin("−", side="right", slot="1/2")],
                                   size=(1.4, 2.4), label="bridge").anchor("a").at((9.6, a_st.center[1] - 0.6)))
        d += elm.Line().at(a_st.center).toy(br.a).to(br.a)
        d += elm.Line().at(b_st.center).toy(br.b).to(br.b)
        d += elm.Line().at(br["+"]).right(1.0)
        d += elm.Line().up().toy(a_st.center[1] + 0.6)
        d += (lp := elm.Dot().label("LINE+", loc="top"))
        d += elm.Line().at(br["−"]).right(1.0)
        d += elm.Line().down().toy(b_st.center[1] - 0.6)
        d += (gnd := elm.Dot().label("GND", loc="bottom"))
        # data sink
        d += elm.Line().at(lp.center).right(1.6)
        d += (r390 := elm.Resistor().down(1.4).label("390 Ω", loc="bottom"))
        d += (sw := elm.Switch(action="close").down(1.3).label("Darlington:\ndata, ≈ 60 mA\nsink, FM0", loc="bottom", color=RED))
        d += elm.Line().down().toy(gnd.center)
        d += elm.Line().left().tox(gnd.center)
        # mic current source
        d += elm.Line().at((r390.start[0], lp.center[1])).right(3.4)
        d += (isrc := elm.SourceI().down().toy(gnd.center[1] + 0.0).label("mic: modulated\ncurrent (speech)", loc="bottom", color=GREEN))
        d += elm.Line().left().tox(r390.start[0])
        box(d, 9.0, b_st.center[1] - 1.6, 20.6, 5.2, "Station (e.g. 7630)", BLUE)
        d += elm.Label().at((9.5, -2.4 + b_st.center[1])).label(
            "a station changes its current; the choke turns that into a voltage change every station sees",
            color=GREY, fontsize=10)


def rx_tap():
    with schemdraw.Drawing(file=str(OUT / "rx_tap.svg"), show=False) as d:
        # ---- bus side ----
        d += elm.Dot(open=True).at((0, 3)).label("a", loc="left")
        d += elm.Capacitor().right(2.6).label("C1  100 nF\nMKP X2 275 V~", loc="top")
        d += elm.Resistor().right(2.6).label("R1  2.2 kΩ", loc="top")
        d += elm.Line().right(0.6)
        d += (t1 := elm.Transformer(t1=4, t2=4).anchor("p1").label("T1\n600:600", loc="top", ofst=(0, 0.2)))
        d += elm.Line().at(t1.p2).left().tox(0)
        d += elm.Dot(open=True).label("b", loc="left")
        box(d, -0.9, t1.p2[1] - 0.9, t1.p1[0] + 1.25, 4.9, "Bus side (floating)", BLUE)
        ytop, ybot = t1.s1[1], t1.s2[1]

        # ---- secondary: clamp ----
        d += elm.Line().at(t1.s1).right(1.6)
        d += (t_a := elm.Dot())
        d += elm.Line().right(1.4)
        d += (t_b := elm.Dot())
        d += elm.Line().at(t1.s2).right(1.6)
        d += (b_a := elm.Dot())
        d += elm.Line().right(1.4)
        d += (b_b := elm.Dot())
        d += elm.LED().at(t_a.center).down().toy(ybot)
        d += elm.LED().at(b_b.center).up().toy(ytop)
        d += elm.Label().at((b_b.center[0] + 0.4, (ytop + ybot) / 2)).label(
            "clamp ≈ ±1.8 V\n(2 red LEDs,\nantiparallel)", halign="left", color=GREY, fontsize=10)

        # ---- bias VMID ----
        d += elm.Line().at(b_a.center).down(1.6)
        d += (vmid := elm.Dot().label("VMID 1.65 V", loc="left"))
        d += elm.Capacitor(polar=True).down(1.6).reverse()
        d += elm.Ground()
        d += elm.Label().at((vmid.center[0] - 0.5, vmid.center[1] - 0.8)).label("10 µF", halign="right")
        d += elm.Line().at(vmid.center).right(4.2)
        d += (n := elm.Dot())
        d += elm.Resistor().up(1.8)
        d += elm.Vdd().label("3V3")
        d += elm.Resistor().at(n.center).down(1.6)
        d += elm.Label().at((n.center[0] + 0.5, n.center[1] + 0.9)).label("10 kΩ", halign="left")
        d += elm.Label().at((n.center[0] + 0.5, n.center[1] - 0.8)).label("10 kΩ", halign="left")
        d += elm.Ground()

        # ---- LM393 module ----
        d += elm.Line().at(t_b.center).right(4.6)
        x0 = t_b.center[0] + 4.6
        d += elm.Resistor().right(2.2).label("R3 10 kΩ", loc="top")
        d += (inp := elm.Dot())
        d += (op := elm.Opamp(leads=True).anchor("in2").at(inp.center).right())
        d += elm.Label().at((op.in1[0] + 1.3, (op.in1[1] + op.in2[1]) / 2)).label("LM393")
        d += elm.Line().at(op.in1).left(1.2)
        d += elm.Dot(open=True).label("trimmer ≈ VMID", loc="left")
        d += elm.Line().at(op.out).right(0.8)
        d += (o := elm.Dot())
        d += elm.Line().at(inp.center).down(1.6)
        d += elm.Resistor().right().tox(o.center).label("1 MΩ (added): hysteresis ≈ 33 mV", loc="bottom", color=RED)
        d += elm.Line().up().toy(o.center)
        d += elm.Line().at(o.center).right(2.2).label("output stage,\n5.1 kΩ pull-up", loc="top", fontsize=9)
        x1 = o.center[0] + 2.2
        box(d, x0 - 0.3, inp.center[1] - 3.0, x1, op.in1[1] + 1.6,
            "LM393 module, modified (R1, C1, C2, C4 removed)", GREY)

        # ---- ESP32-S3 ----
        d += elm.Line().at((x1, o.center[1])).right(1.6).label("OUT", loc="top")
        d += (esp := elm.Ic(pins=[elm.IcPin("GPIO4", side="left", slot="2/3")], size=(3.0, 2.2)).anchor("GPIO4"))
        d += elm.Label().at((x1 + 1.6 + 1.9, o.center[1] - 0.75)).label("ESP32-S3\nRMT receive,\nFM0 decode", fontsize=10)
        d += elm.Label().at(((t1.p1[0] + t1.s1[0]) / 2 + 4, -3.6)).label(
            "the transformer is the isolation barrier: nothing right of it may touch a or b", color=GREY, fontsize=10)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    bus_model()
    rx_tap()
    print("written: docs/img/bus_model.svg, docs/img/rx_tap.svg")
