# KiCad model of the 7630 board: status

Written 2026-12-12. KiCad 10 project in `kicad/`, generated from `tools/kicad/board_data.py`.

## Files

| File | What |
|---|---|
| `kicad/ritto7630.kicad_sch` + `kicad/sheets/*.kicad_sch` | **Hierarchical, wired schematic** (generated). Root = block overview with sheet pins wired between blocks; sub-sheets `bus_supply`, `ed_input`, `tx`, `audio`, `mcu`, `ui`, `misc` (unknown parts). GND / VDD / LINE+ are power symbols; other nets have net labels. Unconnected pins = not traced yet. PDF: `kicad/ritto7630_schematic.pdf`. The old flat schematic is in `kicad/ritto7630_flat_old.kicad_sch.bak` |
| `tools/kicad/gen_sch.py` | Generates the schematic from `board_data.py` + `nets_resolved.json`. Part placement per sheet is the `SHEETS` table at its top; wires come from a small grid router. Symbols come from `lib_symbols.cache` |
| `kicad/ritto7630.kicad_pcb` | Board: parts at their photo positions, vias, traces, outline. Front photo on layer **User.1 "Photo.Front"**, back copper (mirrored into front view) on **User.2 "Photo.Back"**, via numbers on **User.3**. Toggle these in the layer panel to compare. |
| `kicad/ritto7630.pretty` | Custom footprints: edge fingers, handset jack, X1/X2, reed switch |
| `derived/kicad_pcb_over_front.jpg` | Board copper rendered over the front photo (alignment check) |
| `derived/front_link_candidates.jpg` | Automatic front-link guesses, for review (see below) |
| `tools/kicad/board_data.py` | **Master data**: parts with photo pad positions, nets (meas/photo), back-copper groups, front links |
| `tools/kicad/resolve.py` | Merges nets, via groups and links into `nets_resolved.json`, reports conflicts |
| `tools/kicad/trace_paths.py` | Follows copper on the photos between known endpoints → `traces_px.json` (needs opencv, scikit-image) |
| `tools/kicad/build_pcb.py` | Builds the .kicad_pcb (system python3 with pcbnew), writes `fit_report.txt` |
| `tools/kicad/find_front_links.py` | Suggests front links for vias that have none |
| `tools/kicad/import_pcb_edits.py` | Brings tracks and pad/via nets added in pcbnew back into `board_data.py` (`PCB_NETS`, `MANUAL_TRACKS`) |

### Rebuild after editing `board_data.py`

```
cd tools/kicad
python3 resolve.py                       # check: "no problems"
python3 gen_sch.py                       # overwrites the schematic; must print "unrouted: none" per sheet
<venv>/bin/python trace_paths.py         # opencv + scikit-image
python3 build_pcb.py                     # overwrites kicad/ritto7630.kicad_pcb
```

A new part has to be given a sheet position in `gen_sch.SHEETS` (otherwise it lands in the `misc`
grid). `build_pcb.py` takes pad nets (full names like `/audio/MIC`) and symbol links from the
schematic netlist, via nets from `nets_resolved.json`.

Checks after a rebuild: `kicad-cli sch erc` should only report unconnected pins, single-pin labels
and the floating Q7 base; `kicad-cli pcb drc --schematic-parity` should give 0 parity
problems (Q3 uses the plain SOT-223 footprint, tab = pad 4 = collector = EAR). The remaining
"shorting_items" are generic footprints larger than the real pads (e.g. R30 pad on finger F6), not
real shorts.

**Warning:** `gen_sch.py` and `build_pcb.py` rebuild from scratch. Hand edits in Eeschema are
lost; put them into `board_data.py` / `gen_sch.SHEETS`. Board-editor edits can be imported (below).

### Working in the board editor

Connections can be entered in pcbnew and imported into `board_data.py`:

1. Open `kicad/ritto7630.kicad_pcb`. Use the photo layers (User.1 front, User.2 back) and
   ViaNumbers.
2. Either **draw a track** (F.Cu or B.Cu) from pad/via to pad/via along the copper. A track may
   branch; every end must sit exactly on a pad, via or existing track. Use router mode "Highlight
   collisions" (or switch the router off) when the track joins two different nets.
3. Or **set the net** of a pad or via in its properties (E), to the net it belongs to.
4. Save, then:
   ```
   python3 import_pcb_edits.py           # dry run: lists tracks, net changes, notes
   python3 import_pcb_edits.py --write   # appends to PCB_NETS / MANUAL_TRACKS in board_data.py
   ```
   then run the rebuild steps above.

How the importer handles each case:
- **Drawn tracks:** they keep their shape (`MANUAL_TRACKS`, drawn verbatim, "manual" fit); their
  end points become links.
- **Changed nets:** a changed pad/via net becomes a `PCB_NETS` entry that joins it to a member of
  that net.
- **"?" photo pins:** a photo pin "?x" that the track lands on is renamed in `PARTS` to the pad
  number it was fitted to (not for buttons, whose pads repeat 1,1,2,2).
- **Only reported, not imported:** deleted or moved generated tracks, nets removed from a pad, new
  vias, moved footprints. Fix those in `board_data.py` by hand.
- **Conflicts:** if the new link contradicts an existing one, `resolve.py` prints "merged names";
  remove the wrong link in `board_data.py`.

`build_pcb.py` keeps the state it built in `tools/kicad/.pcb_baseline.json` and refuses to
overwrite a board with edits that haven't been imported yet (`--force` discards them).

## Confidence

- `meas`: beeped or diode-tested on the bench (docs/measurements.md).
- `photo`/`back`: followed on the photos only.
- PCB tracks: copper-following polylines are drawn along copper seen on the photos; straight
  segments are guesses (5 front links). The board is a drawing aid, not a manufacturable layout.
- DRC still reports via/pad overlaps and clearance hits. These come from the generic footprints being
  larger than the real pads; they are not connections.

## Changes made while building the model

- **Bridge pin numbers**: KiCad's TO-269AA footprint has + across from pin 2, so the photo puts the
  AC pins as pin 1 = B2 (a) and pin 2 = B1 (b). AC pins are interchangeable, so only the labels
  moved; physically a → B2 and b → B1 as before.
- **v95–v109 (R11 pin 2)** was checked on the back photo. v95 runs up the left side of the jack, along
  y ≈ 605 px, then down to v109.
- **EAR**: v66 goes to the BCP54 **tab** (= collector, same net as pin 2).

## Nets (resolved)

| Net | Source | Pins | Vias |
|---|---|---|---|
| BUS_A | back/meas | BR1.1 J1.1 | v7 |
| BUS_B | back/meas | BR1.2 J1.2 | v8 |
| D3_A | photo | D3.2 | v58 v96 v108 |
| D3_K | photo | D3.1 R29.1 | – |
| EAR | back/meas | J2.2 Q3.2 | v66 v70 |
| EAR_B | meas | Q3.1 R12.2 | – |
| ED1 | back/meas | J1.3 R1.1 | v9 v15 |
| ED_A | photo | C4.1 C5.1 R10.1 U2.1 | – |
| ED_K | mixed | C4.2 C5.2 R1.2 R10.2 U2.2 | – |
| F5 | meas | J3.5 | v104 |
| F6 | meas | J3.6 | v105 |
| F7 | meas | J3.7 | v106 |
| GND | back/mixed | BR1.4 C1.2 C11.2 C13.2 C2.2 C9.2 D1.2 D5.2 J1.4 J1.5 J2.3 J3.4 JP1.2 Q1.3 Q3.3 Q5.2 Q9.2 R19.1 R20.1 TP1.1 U1.5 U2.3 | v2 v5 v6 v10 v11 v16 v19 v26 v35 v41 v42 v55 v69 v71 v75 v103 |
| LED1_K | meas | LED1.1 Q10.3 R24.2 TP19.1 | – |
| LINE+ | back/mixed | BR1.3 D4.2 NP2.2 R18.1 R23.2 R3.1 R4.1 | v1 v49 |
| MCLR | photo | C9.1 TP10.1 U1.4 | v32 v37 |
| MIC | back/meas | J2.1 Q2.2 | v56 v65 |
| MIC_B | back/mixed | Q2.1 R14.2 R16.1 | v4 v22 |
| MIC_SUP | back/mixed | D4.1 Q2.3 R14.1 | v14 v28 v31 v45 |
| MIC_SW | meas | Q5.3 R16.2 | – |
| N_v20_v21 | photo | – | v20 v21 |
| N_v39_v47 | photo | – | v39 v47 |
| N_v40_v48 | photo | – | v40 v48 |
| N_v50_v60 | photo | – | v50 v60 |
| N_v53_v77 | photo | – | v53 v77 |
| N_v62_v89 | photo | – | v62 v89 |
| N_v72_v86 | photo | – | v72 v86 |
| N_v74_v82 | photo | – | v74 v82 |
| P1_LED | back/meas | J1.7 LED1.2 Q10.2 | v13 v27 |
| P2 | meas | J1.6 | v12 |
| PGC | back/meas | J3.2 U1.12 | v93 v101 |
| PGD | back/meas | J3.3 JP1.1 U1.13 | v67 v68 v84 v102 |
| Q10_B | photo | Q10.1 R26.2 R27.2 R28.2 | v83 v90 |
| Q4_B | photo | D1.1 Q4.1 R23.1 | – |
| Q4_C | photo | Q4.3 R24.1 | – |
| Q5_B | meas | Q5.1 R15.1 | – |
| Q6_B | mixed | D5.1 Q6.1 R4.2 | v44 v63 |
| Q6_C | back/mixed | Q6.3 R3.2 | v30 v43 |
| Q7_E | photo | NP2.1 Q7.2 | – |
| Q8_B | photo | Q8.1 R7.2 | – |
| Q9_B | photo | Q9.1 R25.2 | – |
| Q9_C | photo | Q9.3 R26.1 TP22.1 | – |
| R11_2 | photo | R11.2 | v95 v109 |
| R13_1 | photo | R13.1 R9.2 | v78 v81 v98 |
| R28_R29 | photo | R28.1 R29.2 | v88 v94 |
| R30_2 | photo | R30.2 | v52 v97 |
| R8_R9 | photo | R8.2 R9.1 | v80 v85 |
| RA0_TX | photo | R21.1 U1.17 | – |
| RA2 | photo | U1.1 | v25 v38 |
| RA3_MIC | back/meas | R15.2 U1.2 | v23 v24 |
| RA6_CLKOUT | photo | TP12.1 U1.15 | – |
| RA7_OSC1 | photo | C11.1 R22.1 U1.16 | – |
| RB0 | photo | Q8.3 U1.6 | v36 v61 v79 |
| RB1_TP | back/photo | R13.2 TP13.1 U1.7 | v57 v91 v99 |
| RB3 | photo | U1.9 | v51 v64 |
| RB4_ED | back/meas | J3.1 U1.10 U2.4 | v92 v100 |
| RB5_HOOK | back/photo | SW4.2 U1.11 | v29 v46 |
| SW2_A | photo | – | v73 v76 v87 |
| TX_B | photo | Q1.1 R20.2 | – |
| TX_C | mixed | Q1.2 R18.2 | – |
| TX_R | back/photo | R19.2 R21.2 U1.18 | v17 v18 |
| VDD | mixed | C12.1 C13.1 C2.1 Q4.2 R22.2 U1.14 | v33 v34 v54 v59 |
| VREF_C100 | meas | C1.1 J2.4 Q6.2 | – |

`N_vXX_vYY` = back-copper groups whose net is not known yet.

## Read off the evenly lit front photo (2026-12-12)

`photos/7630-own/front_contrast2.jpg` (shadows compensated) is registered the same way
(`derived/front_contrast2_warped.png`, `H_contrast2_2front.npy`, `tools/image/register_front_contrast2.py`)
and is now the front reference image (User.1). It settles several points and corrects the section below:

- **VDD source found: Q4 is a series regulator, not a receive stage.** LINE+ → R23 47 k → Q4 base;
  D1 (zener) cathode on the base, anode → v35 → GND; Q4 emitter = **VDD** (C2 +, C13, C12, R22,
  v34 → v33 under the PIC, presumably pin 14). Q4 collector ← R24 470 Ω ← LED1 K / Q10 C node.
  D1's diode-test reading of 2.8 V fits a zener whose voltage is above what the meter can push.
  Nets renamed: RX_B → Q4_B, RX_C → Q4_C, RX_E merged into VDD.
- **PIC clock = RC oscillator**: VDD → R22 15 k → RA7/OSC1 (pin 16) with C11 → GND. RA6/CLKOUT
  (pin 15) → TP12: the clock (Fosc/4) can be measured there.
  The earlier guess v33 → pin 15 is withdrawn.
- **LED1 driver chain**: R25 270 k → Q9 base; Q9 emitter → GND; Q9 collector → R26 270 k → Q10 base
  (also v83 → v90 → R27/R28). R25's other end disappears under the PIC at x ≈ 1455 px
  (v46 or v53): **beep R25.1 against the PIC pins.**
- **Q8**: base ← R7 100 k; collector → v79 → **RB0** (pin 6). **Q7**: emitter → empty NP2 → LINE+.
  Q7/Q8/Q9 pin numbers follow the SOT-23 orientation (checked on Q9).
- D3 cathode → R29 (4.7 k); D3 anode → v96 and R30.2 → v97 (less certain).

## Read off the high-contrast front photo (2026-12-12)

`photos/7630-own/front_contrast.jpg` is registered onto `front_sharp.jpg` coordinates (SIFT
homography, 0.9 px median error): `derived/front_contrast_warped.png`,
`derived/registration/H_contrast2front.npy`, script `tools/image/register_front_contrast.py`. It is
now the front reference image in the board (User.1). Links added to `board_data.FRONT_LINKS`
(photo only, not beeped):

- **PIC**: RA7 (16) → C11.1. RA6 (15) → TP12. RA1 (18) → R19.2 / v17 (the TX_R node; R19.1 → v16 =
  GND, so RA0 → R21 100k → RA1 node → R19 100k → GND). VDD (14) → C12.1. MCLR (4) → C9.1 → TP10
  (MCLR test pad); C9.2 → VSS.
- *(superseded, see above)* **Q4 is not on a separate receive input as assumed**: its emitter (RX_E) → C13.1 and → v34 → v33
  (under the PIC, guessed → pin 15 RA6). C13.2 → D1 anode (net D1_A). Collector → R24 470 Ω →
  LED1 K / Q10 collector / TP19. Where D1's cathode goes is not clear (toward R23.1 = Q4 base or
  v49 = LINE+): **probe D1 cathode against Q4 base and LINE+.**
- **LED1 driver**: Q9 collector → R26.1 / TP22. Q10 base → v83 → v90 → R27.2 / R28.2. R28.1 → R29.2
  (v88/v94). R26.2: not seen. (LED1 pins were swapped in the data: K = top pad.)
- **Left**: R8.2 – R9.1 (v80/v85), R9.2 → v81 (joins R13.1).
- **Lautst. button** SW2 top-left pad → v73 (group v73-v76-v87).
- R17.2's trace runs under the PIC at x ≈ 1457 px (toward v33 or v19, not visible).

Seen but too unclear to enter: C11.2/R22.1 diagonal, C13.1 ↔ R22, D3.1 ↔ R29.1, D3.2 → GND,
Q9 B/E, Q7/NP2 network, R7.2 → Q8, Q8.3 → v79 (RB0), C3 → BR1.3, LED2/TP24, C14.

The front-link candidate list further down was made before these links and is out of date.

## Copper-island survey (front_contrast2, 2026-12-12)

`tools/kicad/copper_islands.py` splits the front copper mask into islands and lists the pads/vias
each island touches (bare-metal blob around every measured pad centre, nearest-terminal
assignment). Every island that disagreed with the data was checked on a zoomed crop; 40 links were
added to `FRONT_LINKS` (marked "copper_islands"). Findings that change the circuit:

| Finding | Effect |
|---|---|
| Vertical trace Q1.1 – R20.2 – R21.2 | **TX path complete**: RA0 → R21 100k → Q1 base; the node is also RA1, R19 100k and R20 270k to GND (old TX_B merged into TX_R) |
| Q5.3 → v22, back trace v22 – v4 – R14.2 | v22/v4 are MIC_SW, not MIC_B (old front link v22 → R16.1 was wrong). R14 47k sits MIC_SUP → Q5 collector, R16 4.7k → Q2 base |
| v87 → v93, v73 → SW2 pad 1 | **Lautst. button (SW2) is on RB6/PGC** (old SW2_A merged into PGC); TP18 is on it too |
| v59 → v58 | D3 anode on VDD (old D3_A merged into VDD) |
| Q7.3 → R7.1 → R8.1 | Q7 collector drives the Q8 base through R7 100k (net Q7_C) |
| Test pads | TP2 = ED1, TP14 = VDD, TP16 = MIC, TP17 = RB4_ED, TP18 = PGC, TP19 = LED1_K, TP20 = EAR, TP21 = PGD, TP23 = GND, TP24 = R28_R29, TP4 = C6.1, TP5 = R11.1 |
| Other new members | R2.1, C3.2, NP3.1 = LINE+; C14.1, NP4.1 = GND; C12.2 on v39/v47; v40/v48 and v72/v86 groups = PGD / RB4_ED |
| R25.1 → v53 (bend, then straight up under the PIC) | Q9 base resistor goes to **v53** (back group v53/v77), not v46; which PIC pin v77 reaches is still open |
| Second pass (large islands) | R5.1 = R8_R9, R6.2 = LINE+, v10 → D5.2 (GND), Q6.1 → D5.1 |

Seen on the photo but **not** entered (need a beep):
- v13 (P1) → long top trace → v1 (LINE+): would make P1 = LINE+.
- Y-shaped trace Q10.2 – LED1.2 – v83: v83 is on Q10_B in the data; either Q10's pin
  assignment or the v83 link is wrong.
- BR1.1 → v21: very short bridge, would put v20/v21 on BUS_A.
- C6.1 / C6.2 traces run under the SW1 body; far ends not visible.
- **U2.4 (RB4) → SW1 lower-right pad.** Fine only if the 4-pad button pairs left/right
  (then "Einstellen" pulls RB4 low, wired-OR with the opto). With top/bottom pairing, as the
  footprint assumes, it would short RB4 to GND. One beep across SW1 (released / pressed) decides.
- A LINE+ trace (v49 / R23.2) ends next to SW2's right pad; C14.2 → R29 (which end?);
  v8 → BR1.2 runs under the reed switch (hidden, so it stays ratsnest).

Remaining DRC "shorts" are footprint-size artefacts: R30 pad on finger F6, vias next to the
generic R2 / R5 / C8 pads, and v53 under the PIC next to the oversized pin-10 pad.

## Left GND trunk (front_contrast2, 2026-12-12)

The wide front trace down the left edge is GND: it starts at v42 (GND by back-copper group) and
branches to the **D6 anode**, the **Q8 emitter**, **SW1 ("Einstellen") pad 2** and via **v89**
(so the back group v62/v89 is GND too). Before this it had no tracks, because none of those pads
were in a net and the router only connects known net members. Photo only; one beep v42 to Q8.2
or SW1.2 confirms it. `trace_paths.py` now also rejects fill tracks that come within 6 px of
another net's pad.

## Still open

### Pins without a connection
- **PIC**: U1.3 (RA4), U1.8 (RB2) have no outward trace on the front; RA2 (1), RB0 (6), RB3 (9) end in back groups whose far end is not known yet. Under the chip sit
  the vias v19 v25 v32 v33 v37 v38 v39 v40 v46 v52 v53. Their front ends are hidden under the
  package, so the via → pin links are photo guesses (v25→1, v32→4, v33→15, v46→11). **Beep each
  under-chip via against the 18 pins**: that settles most PIC pins in one session.
- **Receive input still not found.** Q4 turned out to be the VDD regulator, so the bus data input to the PIC is somewhere else (candidates: RB0 via Q8, RA1 on the TX resistor node, RA2/RB3 back groups).
- **VDD**: found (Q4 regulator). D2 not connected.
- **Q7, Q8, Q9** (BC846B), R2, R5–R9, R17, R19.1, R22, R25–R30, C3, C6–C14, D1–D3, D6, LED2,
  SW1–SW3, SW4.1, Q10 base.

### Front links suggested by the photo search (not yet in the netlist)

`find_front_links.py` routes along front copper from each via to nearby free pads. The front copper
mask is too generous, so several candidates often score the same. Treat these as hints for probing.
`derived/front_link_candidates.jpg` shows each one.

Looked at by eye on the front photo:
- **v91 → C7 right pad** (RB1_TP): via touches the pad. Likely.
- **v50 → NP1 left pad** (empty footprint): via touches the pad. Likely.
- v80 → 103 resistor at (447,957): possible, not clear.
- v43, v26, v36, v57, v83: not connected to the neighbouring pad (DRC overlap only).

Unreviewed guesses (first choice / runner-up): v19→C10.1, v34→C13.1, v42→D6.1, v44/v45→NP3.2,
v47→C12.2, v48→TP12, v53→TP17, v56→TP16, v60→R6.1, v61/v62→R5.2, v64→TP15, v67→TP18,
v72/v75/v76→R25.1, v77/v81→R9.2, v79→Q8.3, v82→C6.2, v84→TP21, v85→R8.2, v86/v87→R27.1, v88→R28.1,
v90→R28.2, v92/v93→R27.2, v94→R29.2, v96→C14.2, v97→D3.2.

### Suggested probing order
1. Under-chip vias v19 v25 v32 v33 v37 v38 v39 v40 v46 v52 v53 against PIC pins 1–18 (beep).
2. R24 far end and Q4 emitter (receive path) → which PIC pin.
3. VDD: D1 / R22 / D2 ends.
4. The guesses above, starting with the ones next to Q7–Q9.
