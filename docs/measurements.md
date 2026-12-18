# Measurement log (bench unit 7630/x0 HW:16, board unpowered)

Exported from the live sheet (revision 41). Continuity = beep mode; diode readings red→black.

## Confirmed connections

- a → B2; b → B1 (bridge input crossed).
- B4 → C100 minus (grey stripe) → PIC pin 5 (GND). B3 is not on C100 plus.
- ED1 → V1 → 2k2 (beside the bridge) top; 2k2 bottom → O3. ED2 → O4; O4 → PIC pin 5.
- O2 → PIC pin 10. O1 → left pad of "the resistor above the pushbutton" (exact part to confirm); O1 on no PIC pin.
- P1 → V2. V2 not on B1/B2, C100 plus, any PIC pin, reed, X1/X2 or jack.
- P1 → pad C (emitter) of the "3B"/BW PNP left of X1.
- B3 → left pad of the horizontal glass diode right of the bridge; its right pad → AD left pin (emitter).
- B3 open (no resistance) to all 18 PIC pins.
- C100 plus not on EG S78, BCP54, any PIC pin, AD pins, diode chain.
- AD right pin (base) → the lower 472 above AD (its left pad, inferred because the right pad is on the 1AW collector); lower 472 not on PIC or C100 plus.
- AD centre/tab (collector) → J1 (left jack contact).
- EG S78 top pin → PIC pin 5.
- 390 Ω upper pad → B3.
- PIC pin 14 → 10 µF + pad.
- B3 → 100 k (left pad); its right pad → 1B collector (tab).
- Second 100 k: left pad B3, right pad 1B base.
- 1B emitter (lower pin) → C100 plus. 1B base not on pin 5, pin 14 or C100 plus.
- Vertical glass diode near the reed: upper pad (anode) → PIC pin 5; lower pad (cathode) → 1B base.
- PIC pin 2 → via → upper 472 right pad; upper 472 left pad → 1AW (left one) base (top-right pin).
- 1AW (left) emitter (top-left) → PIC pin 5; collector (bottom) → lower 472 right pad.
- J3 → GND; J4 → C100 plus; J2 → BCP54 Q2 (collector). BCP54 Q3 (emitter) → PIC pin 5.
- BCP54 Q1 (base) → right pad of the horizontal 222 at the bottom left.
- X2 → PIC pin 5. X1 → F3 → PIC pin 13.
- F1 → pin 10, F2 → pin 12, F4 → pin 5. P3 → pin 5, T1 → pin 5. P1/V2, P2, T2 not on pin 4 or 14.
- BW PNP: pad A (collector) → LED1; base > 1 MΩ to every PIC pin; pad A not on pin 5 or 10 µF +.
- B3 → right pad of the 47 k below D1.

- 2026-12-13: Q6 (1B) tab → R2 (101 = 100 Ω) right pad; **not** R3 (104) right pad. So the earlier
  "B3 → 100 k → 1B collector" was R2 (100 Ω): LINE+ → R2 → Q6 collector.
- 2026-12-13: PIC pin 6 (RB0) → Q8 collector, → R3 (104) right pad, → R5 (273) lower/right pad.
- 2026-12-13: Q7 base: not on any PIC pin, not on Q7 emitter or collector.
- 2026-12-13: 222 (R12) left pad → PIC pin 5 (GND): R12 is the BCP54 base pull-down.
- 2026-12-13: R25 (274) upper pad → PIC pin 1 (RA2). RA2 → 270 k → Q9 base (LED driver chain).
- 2026-12-13: PIC pin 17 → R21 (104) left pad; R21 right pad → S78 base. TX path confirmed.
- 2026-12-13: optocoupler pin 4 (RB4) not on the Einstellen button's lower-right pad, but → right pad of
  R9 (103) left of the button.
- 2026-12-13: P1 finger → B3: P1 = LINE+.
- 2026-12-13: Q7 base: not on B3, not on PIC pin 5 (GND).
- 2026-12-13: BCP54 base: not on any PIC pin, Q7 or Q8; only → R12 (222) right pad (R12 left pad = GND).
- 2026-12-13: Einstellen button: S1–S2 (top pair) and S3–S4 (bottom pair) beep both released and
  pressed: contacts pair left–right (as the footprint assumes: top = pin 1, bottom = pin 2 = GND trunk).
- 2026-12-13: button S1–S3 beeps only when pressed (switch works). S1 not on PIC pin 10, not on R9 right pad.
- 2026-12-13: R12 right pad (BCP54 base) → R11 (102) right pad: base fed through R11 1 k.
- 2026-12-13: Q7 base → right pad of the empty NP2 footprint (photo: also R3 left pad, R6 right pad).
- 2026-12-13: P2 finger – R17 (101) left pad beeps, R17 right pad – PIC pin 18 (RA1) beeps, P2 – pin 18 = 100 Ω.
  So P2 → R17 100 Ω → RA1 / TX_R node; P2 is not n.c.
- 2026-12-13: R6 (103) left pad – C3 left pad beeps; R6 left – C3 right (LINE+) no beep. C3 couples LINE+ into the
  Q7 base node (RX_AC = C3 left, R6 left, D6 band, NP1 left, v50/v60).
- 2026-12-13: D2 diode test in circuit: red on F (non-band, GND) / black on E (band, RA1 node) 0.6 V;
  red on E / black on F 2.7 V (zener ≈ 2.7 V, or a path through the PIC / 100 k resistors: check out of circuit).
- 2026-12-13: PIC pin 1 (RA2) – pin 10 (RB4): not connected.
- 2026-12-13: back via v53 – PIC pin 10 beeps, v53 – R9 right pad beeps, v53 – R25 upper pad no beep: v53 = RB4.
- 2026-12-13: reed switch SW4 (hook) left pad – finger pad 4 (GND): connected. So the hook reed pulls RB5 (pin 11) to GND.
- 2026-12-13: reed SW4 right pad – PIC pin 11 (RB5): beeps.
- 2026-12-13: PIC pin 3 (RA4) and pin 8 (RB2): no beep to R30, LED2, C10, C12, C14 or anything else on the board: unused.
- 2026-12-13: finger F5 – PIC pin 14 (VDD) beeps; finger F6 – R30 (471) bottom pad beeps.
- 2026-12-13: finger F7: not connected to anything (rechecked).
- 2026-12-13: C10 left pad – GND (pin 5), C10 right pad – VDD (pin 14); C12 lower pad – GND; NP3 pad 2 – R14 (473, below P1)
  left pad (MIC_SUP); TP6 and TP7: no connection to GND, VDD, LINE+.
- 2026-12-14: optocoupler O1 (LED anode) – B3 beeps, O1 – P1 beeps: anode on LINE+.

## Diode-mode readings

- EG S78: bottom→top 1.3 V, bottom→tab 0.7 V → NPN Darlington, top = E, bottom = B, tab = C.
- 1B: top→tab 0.7, top→bottom 0.7 → NPN, top = B, bottom = E, tab = C.
- AD: left→right 0.7, centre→right 0.7, centre→left 2.6 → PNP, right = B, centre = C, left = E.
- 1AW (left, mic switch): top-right→top-left 0.7, top-right→bottom 0.7 → NPN, TR = B, TL = E, bottom = C.
- BCP54: Q1 base, Q2 collector, Q3 emitter (NPN).
- Vertical diode near reed: top→bottom 0.7, reverse open (zener orientation).
- BW/3B: C→B 0.7, A→B 0.7, C→A 1.7 V (lights LED1), rest OL → PNP, B base, A collector, C emitter.
- D1 (beside 10 µF): left→right 0.7, right→left 2.8 V.

## Resistance readings

- 1B base ↔ collector ≈ 100 k both ways but drifting (capacitor charging in path).
- Handset: J4–J2 93 Ω (earpiece), J3–J1 7.6 kΩ (mic).

## Not yet tested (selection)

- 270 k S78 base pull-down; S78 tab → 390 Ω lower pad (photo says yes).
- 47 k left pad → Q4 pad B; Q4 diode test; Q4 A/C → PIC pins.
- O1 resistor far end; BCP54 base bias; 222 left pad onward; the two ceramic caps.
- Reed contacts, buttons, LEDs → PIC pins; X1/X2 purpose.
- Mic polarity (J1↔J3 both directions).

## Powered measurement list (to do, DC volts to GND = C100 grey stripe)

B3; diode right pad / AD left pin; AD tab; AD right pin; C100 plus (idle and during telegrams);
PIC pin 14; EG S78 pins; BCP54 Q1–Q3; O1; O2 / pin 10; pin 2; pin 4; ED1 open; 1B base, emitter,
collector; D1 both pads; Q4 pads.

## 2026-12-15 ESP32 receive front-end bench test (ZT703S generator, no bus)

Circuit: generator → 100 nF 250 V film → 4.7 k → 600:600 transformer primary; secondary → LM393 module IN/G, module at 3.3 V.
Captures in `derived/scope/fe_*` (CSV + PNG).
- 9 kHz square 1.2 Vpp, secondary unloaded: 0.90 Vpp on the secondary (gain 0.75), 21 µs rise time 10–90 % (corner ≈ 17 kHz).
- With the module, 12.4 Vpp in: 9 kHz square → clean 0/3.26 V output, ±3 µs edge jitter.
- Sine 8 kHz: clean apart from 2 sub-µs glitches. Sine 16 kHz: chatter on the output's rising edges
  (30 glitch pulses ≤ 4.4 µs in 0.65 ms), duty about 25 µs low / 37 µs high (threshold offset).
  → The module has effectively no hysteresis; it needs feedback (or a centred reference) before use on the bus.

### 2026-12-15 evening: CH1 probe correction and LM393 module modification

- Correction: from the "LM393 connected" captures on, the CH1 probe was switched to ×1 while the scope
  assumed ×10, so those CH1 readings were 10× too high (the "12.4 Vpp" was ≈1.2 Vpp). The ZT703S generator
  is a 3.3 V DAC: level set by `SOUR:LEV:LOW/HIGH` codes 0–4095 (no volts command on the 703S).
  (Correction 2026-12-18, measured into a scope probe: the code range 0–4095 gives only ≈2.4 Vpp, e.g.
  codes 853/3243 = 0.507 Vrms sine, 1170/2925 = 0.37 Vrms. Levels set from codes before that are ≈27 % lower than intended.)
- Module "BUCCK_LM393_PT_V1.1" (EG393): IN → R3 10 k → pin 3 (IN+ A); R1 10 k IN→G; C1, C2, C4 to G
  (input low-pass); pin 2 (IN− A) = trimmer wiper; R9 5.1 k = pin 1 pull-up to V; R7 100 k = pin 1 → output
  transistor base (inverting stage, R6 5.1 k pull-up at OUT). **No hysteresis.** Photos in
  `interface/receive/lm393_module/` (front, back, pins_labelled, modded, modded2).
- Mod: removed R1, C1, C2, C4; added 1 M (1004) from R9 right (pin 1) to R3 right (pin 3) → ≈33 mV hysteresis.
  Secondary top → IN directly, secondary bottom → 1.65 V bias (10 k/10 k + 100 nF). Bias now reads 1.6 V
  at IN (R1 had pulled it to 1.13 V). Trimmer set by meter (pin 2 ≈ pin 3).
- Result (generator 0–4095 codes ≈ 3.3 Vpp; IN 1.2–1.5 Vpp around 1.5–1.6 V), `derived/scope/fe_mod2_*`:
  8 and 16 kHz, sine and square: one output edge per input crossing, **no glitches**.
  Duty 16 kHz sine 27.8/34.7 µs (ideal 31.25), 8 kHz 57.3/67.7 µs; switching points ≈1.65 V / 1.77 V
  (centre ≈1.55 V), i.e. threshold ≈0.15 V high; lowering pin 2 by ≈0.1 V would centre it.

## 2026-12-16 First telegrams from the bench 7630 (ESP32-S3 receive chain)

Setup: bench supply 30 V → 150 Ω → 7630 a/b (no door station, no Entravox supply); tap 100 nF X2 → 4.7 k →
600:600 transformer, 1N4148 pair across the secondary, modified LM393 module → ESP32-S3 GPIO 4,
firmware `firmware/twinbus_rx`. Log: `captures/esp32/bench_7630_20261216_085317.log`.

User pressed TÜ, Lautst., Einstellen, each several times, in that order. 12 packets, all decoded cleanly
(every level H, 2H or 3H except 3 levels of 213 µs per packet). Each packet ≈ 40 ms, 863–871 levels:
- preamble ≈ 159 "0" bits (8 kHz), then **36 words** of 11 bits, each = A `11111111000` or B `11110000000`
  (same two words as in the third-party capture), separated by 3H syncs.
- After words 9, 18 and 27 the sync is a **213 µs level (≈ 6.8 H)** instead of 3H: the 36 words form
  **4 groups of 9**.

| Button | Packets | Group 1–3 | Group 4 |
|---|---|---|---|
| TÜ | 3 presses → 3 packets | all A | `ABAABAAAA` |
| Lautst. | 3 presses → 3 packets | all A | `BAAABBAAB` |
| Einstellen | 3 presses → 6 packets, pairs ≈ 0.37 s apart | all A | 1st `AAAABAAAB`, 2nd `BAAABAAAA` |

| TÜ (again, t = 259 s) | 1 → 1 | all A | `ABAABAAAA` (identical to before) |
| ED1–ED2 bridged | 6 → 6 | all A | `BBAABAAAB` |

Identical presses give bit-identical telegrams. The ED contact (floor-call input) also makes the 7630 send a
telegram, one per closure. Groups 1–3 all A here, whereas the third-party message
`AAAAB ABAAB ABABB BBAAA ABABA AABBB ABAAAA` varies there: probably address/station fields that are
empty on this unconfigured bench unit (no supply, nothing learned). Einstellen sends two telegrams per press.

## 2026-12-16 House bus (Entravox supply, door station, 2 × 7630, chime): first log

Log `captures/esp32/house_20261216_092443.log` (logger `--raw`). User sequence: bell 1, bell 2, buttons on the
chime, buttons on the level-1 phone, buttons on the level-2 phone, handset off and back on.
Offline decode: `tools/protocol/decode_esp_log.py` (glitch merge, slicing-offset correction, A/B words).

| Pkt | t [s] | Source (presumed) | Group 1 | Group 2 | Group 3 | Group 4 |
|---|---|---|---|---|---|---|
| 1 | 40.8 | bell 1 | `?AAABABBB` | `??AB??B??` | `BBABAABAA` | `BAAAABAAA` (+`AAAB`) |
| 2 | 44.2 | bell 2 | `AAABABBB?` | `???BBBABB` | `ABAABAABA` | `AAB??????` |
| 3 | 75.5 | phone | all A | all A | all A | `ABAABAAAA` (TÜ code) |
| 4, 5 | 77.3, 79.2 | phone | all A | all A | all A | `BAAABBAAB` (Lautst. code) |
| 6 | 98.7 | phone | all A | all A | all A | `ABAABAAAA` (TÜ) |
| 7 | 100.2 | phone | all A | all A | all A | `BBAABAAAB` (ED code on the bench) |
| 8 | 103.6 | phone | all A | all A | all A | `AAAABAAA?` (Einstellen 1st) + an immediate reply burst |
| 9 | 108.1 | phone | all A | all A | all A | `BAAABAAA?` (Einstellen 2nd) + an immediate reply burst |

- Phone telegrams on the house bus are identical to the bench unit's: groups 1–3 all A on both phones, so
  groups 1–3 do **not** carry the phone's own address.
- The bell telegrams have content in groups 1–3 but arrive distorted: 8 kHz preamble sliced 45/82 µs instead
  of 62/62 (slicing offset, DC shift during the telegram) plus 3–7 µs glitch pairs that pass the 2 µs RMT
  filter. Decoded only partly (`?`). Needs the 220 k hysteresis and a look at IN with the scope during a bell.
- After Einstellen a second burst follows within < 2 ms (merged into the same packet): probably a reply
  from the supply. Handset off/on: no telegram.

### 2026-12-16 Bell 1 measured directly on the bus (CH1 a against b)

`derived/scope/bell1_bus.*` (10 ms/div, 3 µs sampling). Idle 30.5 V; the bell telegram swings only ≈2.4 Vpp
(29.1–31.5 V), 40 ms. Sliced in software (adaptive threshold, ±0.35 V hysteresis) and decoded with
`tools/protocol/decode_esp_log.py` functions: clean, 159-bit preamble, 36 words, 4 groups of 9:

    Bell 1:  AAABABBBA  ABBBABBAB  AABAABAAA  ABAAAAAAB

Levels on the bus are exact (2H 61/64 µs, H 31/34 µs, 3H 95 µs). At IN (after the tap,
`derived/scope/bell1_house.*`) the same telegram loses transitions in 2H/3H runs (e.g. L95 H41 L115 instead
of L62 H62 L62 H94): the weak signal does not drive the clamp hard, and the droop (transformer magnetising
inductance with the 4.7 k, τ ≈ 0.2 ms) pulls long levels across the threshold. Phone telegrams are large and
unaffected. Fix to try: primary series resistor 4.7 k → 2.2 k (web design value).
CH2 (OUT, ESP side) showed 28 Vpp of 50 Hz against bus b: the laptop was not floating (charger); this also
explains the USB resets when the probe ground was clipped to b.

### 2026-12-16 Bells with 2.2 k primary resistor: all telegrams clean

Log `captures/esp32/house_2k2_20261216_095136.log` (laptop on battery). Primary series resistor 4.7 k → 2.2 k.
16 telegrams, every one fully decoded (0 bad levels, 36/36 words), identical to the bus-side decode:

| Event | Telegrams | Groups 1–3 | Group 4 |
|---|---|---|---|
| bell 1 (×3, plus one earlier) | 2 per press, 0.20 s apart, identical | `AAABABBBA ABBBABBAB AABAABAAA` | `ABAAAAAAB` |
| bell 2 (×3, plus one earlier) | 2 per press, 0.22 s apart, identical | `AAABABBBA ABBBABBAB AABAABAAA` | `BAAAAAAAB` |

- Groups 1–3 are the same for both bells (door station / system identity?); group 4 carries the bell number.
- Phone telegrams have groups 1–3 all A (no source identity), group 4 = command.
- The first telegram of each pair is 39.37 ms, the repeat 39.03 ms long (slightly different preamble length).

### 2026-12-16 The reply after bell 2

- After every bell 2 (never after bell 1) a strong telegram follows ≈50 ms after the bell telegram's start
  (≈10 ms after its end). On the bus (`derived/scope/bell2_bus.*`, CH1 a–b) it is ≥11.6 Vpp, i.e. a 7630
  current-sink transmitter. Preamble clean, then garbled, with a wandering envelope.
- Cause of the garbling: phone 1 was off-hook (case opened to tap the bus, handset out of the cradle), so its
  speech path was active. With a magnet on phone 1's reed (= on-hook), the reply decodes
  (log `captures/esp32/house_noise_20261216_095913.log`, PKT 38 at 759.3 s):

      reply:  ABBAAABAB  ABAAABBBA  ABBBBAAAA  BBABA… (end of group 4 not decoded)

  Groups 1–3 carry content (unlike the phones' own button telegrams), different from the bell's
  `AAABABBBA ABBBABBAB AABAABAAA`. The bell 2 telegram in front of it (PKT 37) is the usual bell 2 code.
- Right after it the ESP logged a 1.6 s burst of 2H/3H levels (NOISE 64): probably the ring or call tone on the bus.

### 2026-12-16 Call test: bell 2, then magnet off phone 1's reed, then back on

Log `captures/esp32/house_call_20261216_101436.log`.

| t [s] | Telegram | Content |
|---|---|---|
| 47.32 | bell 2 | `AAABABBBA ABBBABBAB AABAABAAA BAAAAAAAB` |
| 47.37 | reply (phone) | `ABBAAABAB ABAAABBBA ABBBBAAAA BBBABAAAA` (now complete) |
| 47.63 | 1.6 s burst of 2H/3H levels | ring or call tone? |
| 59.09 | phone 1 | `AAAAAAAAA ×3, BAAABAAAA`, followed within ms by a short reply burst |
| 59.31 | phone 1 | `AAAAAAAAA ×3, AAAABAAAB` |
| 59.79 | phone 1 | `BAAABAAAA` (+ reply burst) |
| 60.40 | phone 1 | `AAAABAAAB` |
| 68.57 | phone 1 | `BAAABAAAA` (+ reply burst) |

The two hook codes are the same two that Einstellen sends. Which one means off-hook and which on-hook is
still open (a magnet that is taken off by hand probably produces several reed transitions).

### Note 2026-12-16: the clamp "diodes" are red LEDs

The antiparallel pair across the secondary is **two red LEDs**, not 1N4148 (none at hand). They clamp at about
±1.7–1.8 V around the 1.65 V bias, so IN swings about −0.1…3.5 V on strong telegrams (seen in
`bell_pair_in`). That is the clamp, not a sagging bias point. Every decode on 2026-12-16 was made with the LEDs.
Harmless for the module: R3 10 k limits the current into pin 3, and pin 2 (reference) stays inside the
LM393's common-mode range. Replace with 1N4148 or BAT54S later.

### 2026-12-16 Hook test (magnet off phone 1's reed in one movement, back on; twice)

| t [s] | Action | Group 4 (groups 1–3 all A) |
|---|---|---|
| 264.15 | magnet off = **off-hook** | `AAAABAAAB` |
| 270.18 | magnet on = **on-hook** | `BAAABAAAA` (+ short burst 40 ms later) |
| 272.96 | off-hook | `AAAABAAAB` |
| 277.05 | on-hook | `BAAABAAAA` (+ short burst) |

So **off-hook = `AAAABAAAB`, on-hook = `BAAABAAAA`**. These are the two codes previously attributed to
Einstellen; on the bench the Einstellen press probably coincided with, or caused, hook events. Recheck
Einstellen with the handset firmly on-hook. In the call test the magnet was moved by hand and bounced
(off/on several times).

### 2026-12-16 Call sequence with event firmware (`captures/esp32/house_events_*.log`, first run)

Bell 2 → off-hook → TÜ → on-hook gave `BELL 2`, garbled phone reply, `BELL 2` repeat, `OFF-HOOK`, `DOOR OPEN (TUE)`,
`ON-HOOK`. TÜ during a call is the same telegram as TÜ when idle (groups 1–3 all A, group 4 `ABAABAAAA`).
The repeat bell telegram had a stray 3H inside its preamble, so the firmware found no event; fixed by starting
the word search at the separator in front of the first '1'. The phone reply was garbled again this time,
with phone 1 on-hook.
- The door speaker squeaks while a bell rings. That was already the case before the tap was connected: it is
  probably the ring tone fed back to the door station (the 1.6 s tone-like burst after each bell telegram),
  not an effect of the tap.
- With the fix, both bell 2 presses gave `BELL 2` and then `BELL 2 (repeat)`. There was no phone reply in the
  PKT lines; the logger ran without `--noise`, so a garbled reply would not show.

### 2026-12-16 Phone 1 disconnected, bell 2 ×2 (`captures/esp32/house_reply_*.log`, with `--noise`)

- 1st press: `BELL 2`, then a **clean reply 50 ms later** with groups 1–3 `ABBAAABAB ABAAABBBA ABBBBAAAA` and group 4
  `BBBABAAAA`, then the 1.6 s tone burst. **No repeat** of the bell telegram.
- 2nd press: `BELL 2`, an 11 ms fragment of a reply (decoded `AAABBBABA AA…`), then the 1.6 s tone. No repeat.
- So the replying phone is **phone 2**, and the reply address is phone 2's address.
- (An `OFF-HOOK` at 26.6 s came while phone 1 was being disconnected.)

Pattern over all of today's logs, a working hypothesis:

| Case | After the bell telegram |
|---|---|
| bell 1 (always) | no reply, no tone burst, bell telegram **repeated** after 0.2 s |
| bell 2, reply clean | reply after 50 ms, 1.6 s tone burst after ≈0.26 s, **no repeat** |
| bell 2, reply garbled | bell telegram repeated after 0.2 s, (garbled) reply again |

So the bell telegram is probably **acknowledged by the called phone**; without a valid acknowledgement the
supply sends the bell telegram once more. The tone burst is the ring-back tone to the door station (the
"squeak", which was there before the tap). Bell 1 seems to be acknowledged by nobody.
- Configuration (from the user): **bell 2 → both phones and the chime; bell 1 → chime only.** So the chime does not
  acknowledge (bell 1 is always repeated and gets no ring-back tone). Bell 2's acknowledgement comes from phone 2;
  whether phone 1 also acknowledges (a collision would explain the garbled replies) is open.

### Note: several phones on one bell (Ritto documentation)

TwinBus system manual 10/2001, section 4.3.12 (paraphrased): if all indoor stations are to ring on one common
bell button, they must be split so that at most 2 of them share one bus line (a1-b, a2-b, a3-b).
In short: at most 2 stations per bus line on one bell button. The house (Entravox, single line a1/b,
2 phones on bell 2) is at that limit. This fits the colliding acknowledgements after bell 2.
The manuals are Ritto's copyright and not part of this repository; see `docs/references.md`.

## Summary: the bus signal on the house bus (2026-12-16)

Entravox supply, door station, 2 × 7630, chime, our tap. Scope ZT703S, CH1 ×10 probe tip on **a**, ground clip on **b**,
laptop on battery (scope ground floating). Numbers from the archived CSVs (1st–99th percentile):

| Capture | Setting | Signal | Level |
|---|---|---|---|
| `derived/scope/bell1_bus.*` | CH1 DC, 10 ms/div, 3.06 µs/sample | idle | **30.45 V** (30.1–31.15 V; ≈1 Vpp noise/ripple) |
| | | bell 1 telegram (door station) | 28.7–31.5 V = **≈2.8 Vpp**, ≈1.75 V below and ≈1 V above idle |
| `derived/scope/bell2_bus.*` | CH1 **AC**, 2 V/div, 10 ms/div, window −5…95 ms | bell 2 telegram | −1.33…+1.12 V = **≈2.45 Vpp** |
| | | phone 2 acknowledgement (50.5–89 ms) | −8.96 (screen limit, **clipped**)…+2.52 V = **≥11.5 Vpp**, mostly downward (current sink) |
| | | after the reply (92–95 ms) | −1.4…+0.6 V (the AC coupling recovering, then the ring-back tone starts) |

- Timing on the bus matches the decode from the ESP side: H = 31.25 µs, 2H = 62.5 µs, 3H sync, 213 µs group
  separator, 159-bit preamble, telegram ≈39–41 ms.
- Door-station/supply telegrams are weak (≈2.5–2.8 Vpp); phone telegrams are 4× larger. A receiver must
  handle ≈2.4 Vpp reliably (hence 2.2 k instead of 4.7 k in the tap).
- CH2 in these captures is the LM393 module OUT (ESP side, sharing the scope ground = bus b).
- `bell2_bus` has no screenshot (the scope dropped off USB during the screenshot); the CSV and the plot are complete.

Captures on the tap side (CH1 = module IN): `bell1_house.*` (4.7 k, distorted bell), `bell_pair_in.*` (2.2 k, bell 2
+ garbled reply), `bell1_onephone.*` (20 ms/div, 6 µs/sample, 200 ms window, no reply after bell 1).
ESP logs (`captures/esp32/`): `house_20261216_092443` (first house run, 4.7 k), `house_2k2_*` (bells clean),
`house_noise_*` (bell 2 replies, magnet test), `house_call_*` (call and hook test), `house_events_*` (named events),
`house_reply_*` (phone 1 disconnected, clean reply), `house_mqtt_*` (HA run).

**Not measured yet on the bus:** a phone telegram unclipped (use 5 V/div), the 1.6 s ring-back tone, speech
levels during a call, the DC level change on off-hook, during a call and on door release, and bus current.

## 2026-12-18 WM8960 codec test (no bus)

Setup: WM8960 breakout (SparkFun BOB-21250 layout, all solder jumpers factory state) on the ESP32-S3 DevKit, wiring as in
`firmware/codec_test/README.md`, **VIN from 3V3** (the DevKit has no 5 V pin in use). Firmware `firmware/codec_test`
(16 kHz, codec I2S master, PGA 0 dB, HP volume 0 dB). Scope ZT703S CH1 ×10, DC; captures `derived/scope/codec_*.csv`,
ESP log `captures/esp32/codec_levels_20261218.log`.

- I2C: ACK at 0x1A, setup 0 errors (after working around the component bugs listed in the codec_test README).
- Clocks: measured fs = **16000 Hz** (PLL from the onboard 24 MHz MCLK).
- Empty LINPUT1: **−91 dBFS RMS** (noise floor).
- Output, tone −6 dBFS 1 kHz on HP_L: **0.475 Vrms (1.55 Vpp) on 1.63 V DC** (VMID). Before the DAC-volume fix it was
  15 mVrms (−30 dB, `codec_hpl_dacvol_bug.csv`).
- Input, generator 1 kHz **0.507 Vrms** into LINPUT1 (`codec_gen_0v5rms.csv`): **−9.0 dBFS RMS, −5.9 dBFS peak**
  → ADC full scale at PGA 0 dB ≈ **1.42 V peak ≈ 1.0 Vrms**, as in the datasheet. (Meter RMS is relative to a
  full-scale square, so a full-scale sine reads −3 dBFS RMS.)
- Loopback LINPUT1 → ESP → HP_L with the generator: **0.479 Vrms** on HP_L, i.e. −0.5 dB end to end, clean
  (`codec_hpl_loopback.csv`).
- HP_L wired straight to LINPUT1, tone stepped with `[`: meter peak = tone level − 0.5 dB at every 6 dB step from
  0 to −60 dBFS (0 dBFS → −0.5 dBFS peak, no clipping; −60 → −59.7). Silence: −91 dBFS RMS. **Linear over 60 dB,
  ≈88 dB dynamic range.**
- Conclusion: the codec path works at 16 kHz for speech in and out; full scale ≈1 Vrms in and out.
  Open: levels and coupling to the bus (needs the speech level on the bus, still unmeasured), PGA steps, mic input.
