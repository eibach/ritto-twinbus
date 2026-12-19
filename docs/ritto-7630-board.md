# The Ritto Wohntelefon 7630 as a reference design

We traced one 7630 indoor phone (board `7630.0.006.16`, "HW:16", PIC16F628A) to learn **how a
station attaches to the bus**: how it draws current, how it sends, how it receives. Our own station
copies the *principles*, not the circuit or the firmware.

- The **PIC firmware has not been read out and is not part of this project.** Interoperability only.
- The schematic below was rebuilt by hand from photos and continuity/diode measurements of one board.
  It is incomplete and may contain errors; confidence levels are in [kicad_re_status.md](kicad_re_status.md).

![Front photo with back copper overlaid and vias numbered](img/ritto7630_xray.jpg)

*Front photo with the back copper overlaid (magenta) and every via numbered. Our own photos of our unit.*

---

## How the 7630 attaches to the bus

Everything hangs off **LINE+**, the bus rectified by a bridge (MB6S). Board ground = bridge minus.
**Data and speech both leave the phone as changes in current on LINE+**; the supply turns those into
voltage changes on a/b (see [line-physics.md](line-physics.md)).

| Function | Circuit (measured) | Lesson for our station |
|---|---|---|
| **Bus entry** | a/b → bridge rectifier → LINE+ / GND | polarity-free |
| **Data transmit** | LINE+ → 390 Ω → NPN Darlington → GND; base from PIC RA0 via 100 k (270 k pull-down) | a ≈ 60 mA current sink switched in FM0 rhythm |
| **Data receive** | LINE+ → C3 (AC coupling) → 10 k → two-transistor slicer (Q7/Q8) → PIC RB0/INT; 100 k from RB0 back to Q7's base = hysteresis | AC coupling + slicer with hysteresis; we use a transformer + comparator for isolation |
| **Microphone** | LINE+ → diode → PNP current source ("AD", SOT-89) → handset mic (7.6 kΩ); switched by PIC RA3 through an NPN | speech is sent as modulated current |
| **Earpiece** | earpiece (93 Ω) in the collector of a BCP54; base driven from PIC RB1 (tones) through C7∥C8 → 1 k, 2.2 k pull-down | where bus speech enters the earpiece path is still open |
| **Logic supply** | Q4 emitter follower, base on 47 k from LINE+ and a zener | the phone runs from a few mA of bus current |
| **Floor-call input (ED)** | LINE+ → optocoupler LED → 2.2 k → ED1; contact ED1–ED2 (= GND) lights it; transistor side → PIC RB4 | a contact input, isolated from the logic by an optocoupler |
| **Buttons / hook** | Einstellen RB3, Lautst. RB6, TÜ RB7, hook reed switch RB5, all to GND | |

## PIC16F628A pin map

| Pin | Port | Use |
|---|---|---|
| 1 | RA2 | → 270 k → LED1 driver |
| 2 | RA3 | microphone on/off |
| 3 | RA4 | not connected |
| 4 | MCLR | programming pad |
| 5 | VSS | GND |
| 6 | RB0/INT | **receive data in** (from the Q7/Q8 slicer) |
| 7 | RB1 | earpiece tone drive |
| 8 | RB2 | not connected |
| 9 | RB3 | "Einstellen" (set/learn) button |
| 10 | RB4/PGM | ED input (optocoupler) |
| 11 | RB5 | hook reed switch |
| 12 | RB6/PGC | "Lautst." button |
| 13 | RB7/PGD | "TÜ" (door release) button |
| 14 | VDD | from the Q4 regulator |
| 15 | RA6 | CLKOUT (test pad): a constant square wave at Fosc/4 |
| 16 | RA7 | RC oscillator (15 k / C): a constant ramp (capacitor charging) at Fosc; sets the phone's bit timing |
| 17 | RA0 | **transmit**: Darlington base via 100 k |
| 18 | RA1 | transmit-node feedback (100 k divider), also on edge finger P2 |

## Schematic (KiCad 10)

The project is in `kicad/`: a hierarchical schematic and a board with our photos on user layers
(User.1 front, User.2 back copper, User.3 via numbers), so every trace can be checked against the photo.
Both are **generated** from `tools/kicad/board_data.py`; see [kicad_re_status.md](kicad_re_status.md) for
the workflow, the checks and the list of open connections.

**Schematic: [kicad/ritto7630_schematic.pdf](../kicad/ritto7630_schematic.pdf)** (8 pages, A3)

| Page | Sheet |
|---|---|
| 1 | Overview: blocks and the signals between them |
| 2 | Bus entry and supply (bridge, LINE+, VDD regulator) |
| 3 | ED input (floor-call contact, optocoupler) |
| 4 | Transmit (390 Ω + Darlington current sink) |
| 5 | Audio: microphone current source, earpiece driver, earpiece reference |
| 6 | Microcontroller (PIC16F628A), hook reed switch |
| 7 | Buttons and LEDs |
| 8 | Parts not yet assigned to a block, including the receive slicer Q7/Q8 |

## How the board was traced

1. Photos of both sides (`photos/7630-own/`), registered onto each other with a homography
   (`tools/image/`, `derived/registration/`), giving the "x-ray" view above.
2. Vias numbered v1…v106, back-copper islands extracted (`tools/kicad/copper_islands.py`) and
   traces followed between known endpoints (`trace_paths.py`).
3. Every uncertain connection checked with a meter (continuity, diode mode) on the unpowered board,
   one location at a time with a labelled close-up (`derived/labelled/`). Results in
   [measurements.md](measurements.md).
4. All results go into `board_data.py`; `gen_sch.py` and `build_pcb.py` regenerate schematic and board.

## Open points

- Where received speech enters the earpiece path.
- The function of edge fingers P1–P3 and F1–F7 (module/relay connector).
- Powered measurements (DC operating points, currents).
