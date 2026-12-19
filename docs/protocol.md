# The TwinBus protocol (as far as we know it)

Everything on this page comes from our own measurements on a real installation
(Ritto Entravox kit: supply, door station with 2 bell buttons, 2 × Wohntelefon 7630, chime) and on a bench
7630. Nothing here is taken from Ritto documentation; Ritto does not publish the protocol.
Raw data: `derived/scope/*.csv` (oscilloscope), `captures/esp32/*.log` (ESP32 receiver), log book
[`measurements.md`](measurements.md).

Status legend: **confirmed** = measured several times; **observed** = seen, but few samples;
**hypothesis** = our interpretation.

---

## 1. Layers at a glance

| Layer | What | Status |
|---|---|---|
| Physical | 2-wire bus a/b, ≈30 V DC, data = current modulation by the sender | confirmed, see [line-physics.md](line-physics.md) |
| Line code | Biphase-mark (FM0), half-cell H ≈ 31.25 µs → 16 kbit/s; H differs between devices by more than 10 % | confirmed |
| Framing | Preamble of 159 zeros, 36 words of 11 bits, word sync = 3H coding violation, group separator = 213 µs | confirmed |
| Symbols | Only two words occur: **A** = `11111111000`, **B** = `11110000000` → 1 symbol per word, 36 symbols per telegram | confirmed |
| Bytes | each group of 9 symbols = 1 byte: 8 data bits (B = 1, LSB first) + even parity | confirmed on every telegram so far; independently found by shin10 on another installation |
| Telegram | 4 bytes, written 0xG1G2G3G4: bytes 1–3 = sender address, byte 4 = command | address/command split: hypothesis |
| Transactions | bell → acknowledgement → ring-back tone, otherwise repeat | observed |

---

## 2. Line code: biphase-mark (FM0)

![FM0 coding](img/fm0_coding.svg)

- The level on the bus changes at **every bit boundary**.
- A **"1"** has an extra transition in the middle of the bit: two half-cells H + H (= one 16 kHz cycle).
- A **"0"** has none: one level of 2H (= half an 8 kHz cycle).
- H = **31.25 µs**, one bit = 2H = 62.5 µs → **16 kbit/s**. Measured on the bus: H 31–34 µs, 2H 61–64 µs.
- A level of **3H (≈94 µs)** cannot occur in valid FM0. It is used as a **word sync**.
- A level of **≈213 µs (≈6.8 H)** separates the groups (see below).

Because every bit has a transition, the signal has no DC component and survives AC coupling
(capacitor or transformer). Polarity does not matter either: FM0 is decoded from level lengths only, which
fits a bus that is wired without polarity (the phones have a bridge rectifier at the input).

The same telegram, measured on the house bus and sliced in software:

![Zoom into a bell telegram](img/fm0_zoom.svg)

The forum figure of "31800 baud" that circulates for TwinBus is the half-cell rate (1/H = 32 kHz),
not the data rate.

---

## 3. Telegram structure

![Telegram structure](img/telegram_structure.svg)

| Part | Content | Duration |
|---|---|---|
| Preamble | 159 × "0" (a plain 8 kHz square wave) | ≈ 9.9 ms |
| Word sync | 3H | 94 µs |
| 36 words | 11 bits each, always `11111111000` (**A**) or `11110000000` (**B**) | 0.69 ms each |
| Separators | 3H between the words of a group; a **213 µs** level after words 9, 18 and 27 | |
| Total | | **≈ 39–41 ms** |

So a telegram carries **36 binary symbols** (A/B), written here in 4 groups of 9. Example, bell 1 from the
door station:

| Group 1 | Group 2 | Group 3 | Group 4 |
|---|---|---|---|
| `AAABABBBA` | `ABBBABBAB` | `AABAABAAA` | `ABAAAAAAB` |

A and B differ only in how long the run of "1"s is (8 vs 4 bits). In effect each word is one
pulse-width-coded symbol of 0.78 ms (word + sync); the FM0 layer below it gives clock recovery.

The preamble length varies slightly between telegrams: the first bell telegram of a pair is
39.37 ms long, its repeat 39.03 ms.

### Timing differs between devices

The stations run on RC oscillators (the 7630's PIC16F628A has a 15 kΩ / capacitor oscillator on RA7), so the
half-cell H is not exactly 31.25 µs and drifts with temperature. Measured from the preamble of each telegram:

| Sender | H | Source |
|---|---|---|
| our door station (bell telegrams) | 31.3–31.8 µs | our ESP32 logs, 2026-12-16 |
| our phones and the bench 7630 | 32.1–32.3 µs | our ESP32 logs |
| a door station on another installation | 32.4 µs | logic capture by shin10, decoded here |
| a 7630 on another installation | **36.0 µs** | same capture |

With a fixed H = 31.25 µs the 2H levels of the 36 µs phone come out at 2.30 H, exactly on the boundary to the
word sync. **The decoder therefore measures H from each telegram's preamble** (mean of up to 64 preamble levels,
an even number so that a slicer offset cancels) and classifies in units of that H. Firmware and offline decoder
do this since 2026-12-19; on our own logs it decodes 64 telegrams instead of 57 and loses none.

### Bytes: 8 data bits + parity per group

Each group of 9 symbols is **one byte**: read **B = 1, A = 0**, the first 8 symbols are the data bits,
**least significant bit first**, and the 9th symbol is an **even parity bit** (the number of B in a group is
always even). This holds for every telegram we have recorded (71 telegrams, 7 different ones, no exception), and
**shin10** found the same reading independently on a different installation (private communication,
2026-12-18). Written most significant byte first:

| Group | Symbols | Data bits (LSB first) | Parity symbol (B in group) | Byte |
|---|---|---|---|---|
| 1 | `AAABABBBA` | 0 0 0 1 0 1 1 1 | A (4) | 0xE8 |
| 2 | `ABBBABBAB` | 0 1 1 1 0 1 1 0 | B (6) | 0x6E |
| 3 | `AABAABAAA` | 0 0 1 0 0 1 0 0 | A (2) | 0x24 |
| 4 | `ABAAAAAAB` | 0 1 0 0 0 0 0 0 | B (2) | 0x02 |

So bell 1 is the telegram **0xE86E2402**: address E8 6E 24, command 02. The command values look like
plain numbers (0x10, 0x11, 0x12, 0x13, 0x17, 0x31), which supports the reading.

At the level below, the 11-bit word itself can be read the same way: `11111111` + `0` + `00` and
`11110000` + `0` + `00`, i.e. 8 bits, a parity bit and two stop bits. That explains the trailing `000` of both words.

---

## 4. Telegram catalogue

All telegrams below decoded bit-exact many times; identical actions give identical telegrams.

### From the door station / supply

| Event | Groups 1–3 | Group 4 | Code | Notes |
|---|---|---|---|---|
| **Bell 1** | `AAABABBBA ABBBABBAB AABAABAAA` | `ABAAAAAAB` | 0xE86E24**02** | sent twice 0.20 s apart (see §5) |
| **Bell 2** | `AAABABBBA ABBBABBAB AABAABAAA` | `BAAAAAAAB` | 0xE86E24**01** | repeat only if not acknowledged |

Groups 1–3 are the same for both buttons: we read them as the door station's (or supply's) address,
and group 4 as the button number. (Our "bell 2" is button 1.) On a larger installation the last byte runs
from 1 to 4 per address and the third byte takes values such as 0x04, 0x24, 0x44, so a door station with many
buttons seems to use several addresses (reported, not seen here).

### From an indoor station (Wohntelefon 7630)

| Event | Groups 1–3 | Group 4 | Code | Notes |
|---|---|---|---|---|
| **Acknowledge a bell** | station address, e.g. `ABBAAABAB ABAAABBBA ABBBBAAAA` | `BBBABAAAA` | 0x46E21E**17** | ≈ 50 ms after the bell telegram starts; command 0x17 also in shin10's capture |
| **Off-hook** (handset lifted) | `AAAAAAAAA ×3` | `AAAABAAAB` | 0x00000010 | |
| **On-hook** (handset back) | `AAAAAAAAA ×3` | `BAAABAAAA` | 0x00000011 | followed by a short burst ≈ 40 ms later; the phone sends it ≈ 0.4–0.5 s after the reed switch closes |
| **Door release** (TÜ button) | `AAAAAAAAA ×3` | `ABAABAAAA` | 0x00000012 | same idle and during a call |
| **Lautst.** button with the handset **lifted** | `AAAAAAAAA ×3` | `BAAABBAAB` | 0x00000031 | sent on every press; on another installation this switches the stair light. See [Lautst.: mute or light](#lautst-mute-or-light) |
| **Floor call** (ED contact closed) | `AAAAAAAAA ×3` | `BBAABAAAB` | 0x00000013 | one telegram per closure; reported to be the same for every floor button in a building; also sent when Lautst. un-mutes the ringer with the handset down (reported) |

### Lautst.: mute or light

The Lautst. button has two meanings, depending on the hook switch (reported by shin10, 2026-12-19):

- **Handset down:** it toggles the phone's own ringer mute. Muting sends **nothing**; un-muting sends **0x13**,
  the same code as a floor call.
- **Handset lifted:** every press sends **0x31**. On shin10's installation this switches the stair light; on ours
  no effect has been noticed so far.

This explains why we first read the button as "mute" while shin10 read 0x31 as "light". Our bench 7630 has no
magnet on its hook reed switch, so it always behaves as if the handset is lifted and sent 0x31 for Lautst.
In the house log of 2026-12-16 (packets 4–7) a phone sent 0x31 twice and later 0x13; whether the handset was
lifted at the time was not noted. To check: press Lautst. twice with the handset down, then twice with it lifted.

Observations:

- A phone's **own button telegrams carry no address** (groups 1–3 all A), both on the bench unit
  (never learned into a system) and in the house. Only the **acknowledgement** carries the phone's address.
- In every telegram sent by a phone, symbol 5 of group 4 is **B**; in both bell telegrams it is **A**.
  In the byte view that is bit 4: phone commands are 0x1x/0x3x, bell commands are button numbers.
- The often quoted third-party logic-analyser capture of a TwinBus system shows the "strong" message
  `AAAABABAA BABABBBBA AAABABAAA BBBABAAAA`, preceded by a weak packet ≈ 35 ms earlier. Group 4 is the
  acknowledgement code: it is a **different phone acknowledging a bell**, and the weak packet was the bell
  telegram. Both captures agree.

---

## 5. Transactions

![Bell 2 and the acknowledgement](img/bus_bell2_ack.svg)

### Bell with acknowledgement

```mermaid
sequenceDiagram
    participant D as Door station / supply
    participant P as Called phone
    D->>P: bell telegram (≈39 ms, ≈2.5 Vpp)
    Note over P: ≈10 ms after the end
    P->>D: acknowledgement: own address + BBBABAAAA (≈40 ms, ≥11 Vpp)
    Note over D: ≈0.26 s after the bell
    D-->>P: ring-back tone, 1.6 s (also heard at the door speaker)
```

### Bell without (valid) acknowledgement

```mermaid
sequenceDiagram
    participant D as Door station / supply
    participant X as stations on this bell
    D->>X: bell telegram
    Note over X: no reply, or two phones reply at once (garbled)
    D->>X: same bell telegram again, 0.20 s after the first
```

- **Bell 1** in our house rings only the chime. The chime never acknowledges, so bell 1 is **always**
  sent twice and is never followed by a ring-back tone.
- **Bell 2** rings both phones and the chime. A clean acknowledgement (we identified **phone 2**
  by disconnecting phone 1) stops the repeat and starts the ring-back tone. When the reply is garbled,
  the supply repeats the bell telegram.
- Garbled replies are most likely **two phones acknowledging at the same moment**. This fits a rule in the
  TwinBus system documentation: at most two indoor stations per bus line may be set to the same bell button.
  A station of our own that wants to **acknowledge** a bell therefore needs a button of its own;
  just **listening** is always possible.

### Call

Bell 2 → off-hook → door release → on-hook, measured:

| t | Telegram |
|---|---|
| 0 | `BELL 2` (supply) |
| +0.05 s | acknowledgement (phone 2) |
| +0.26 s … +1.9 s | ring-back tone |
| (user lifts the handset) | `OFF-HOOK` |
| (user presses TÜ) | `DOOR OPEN` |
| (user hangs up) | `ON-HOOK` + short burst |

Speech during the call is analog on the same two wires (see [line-physics.md](line-physics.md)).

---

## 6. Decoding it yourself

The ESP32 firmware (`firmware/twinbus_rx/main/main.c`) decodes in these steps (how the RMT peripheral
is used, buffering and noise filter: [firmware README](../firmware/twinbus_rx/README.md#how-the-decoder-works)):

1. Capture edge-to-edge level durations (ESP32 RMT peripheral, 1 µs resolution, 2 µs glitch filter,
   a telegram ends after 2 ms without an edge).
2. Classify every level as H (≤ 1.5 H), 2H, 3H, or separator (5.5–8 H); anything else is noise.
3. FM0: two consecutive H → "1", one 2H → "0", 3H → `|`, separator → `#`.
4. Find the first "1", step back to the separator before it, then cut words between separators;
   map `11111111000` → A and `11110000000` → B.
5. A telegram is valid with 36 words of A/B. Compare against the table above.

Offline tools for the same job: `tools/protocol/decode_esp_log.py` (ESP logs, with glitch merging and
slicing-offset correction) and `tools/docs/make_figures.py` (slices a scope CSV in software).

### Error handling, and how to make it more robust if needed

FM0 itself only **detects** some errors (a level of impossible length); it cannot correct anything.
The redundancy of TwinBus lies one layer up: every 11-bit word carries a single bit (A or B), A and B
differ in four bits (positions 5–8), and bells are sent twice and repeated until acknowledged.

The firmware currently uses only the detection part and is deliberately strict: any level that does not
fit, or any word that is not exactly A or B, discards the whole telegram. A damaged telegram is dropped,
never misnamed. On our house bus this has been enough; a lost copy of a bell is covered by its repeat.

**If you see telegrams being dropped** (weak signal, long lines, noisy installation: switch on verbose output with `v` on the
serial console and look for `?` in the decoded words), the word decision can use the redundancy instead of an exact match. The words sit between
syncs at a fixed spacing, and A and B have the same length; they differ only in the middle section
(bits 5–8 fast in A, slow in B). Counting the level changes in that window between two syncs, or
comparing the word with A and B and taking the nearer one, tolerates a single glitch: such a glitch
shifts the bit sequence but barely changes the count. Not implemented yet; a small change in
`print_packet()` in `main.c`, best tested offline with `tools/protocol/decode_esp_log.py` on a recorded log first.

---

## 7. Open questions

- Is the byte reading (B = 1, LSB first, even parity) right in every case? It fits all telegrams so far.
- **Timing tolerance:** shin10 reports that the word sync of door stations can be as short as ≈80 µs
  (≈2.5 H). Our decoder accepts the sync from 2.3 H (since 2026-12-18) and measures H per telegram (since
  2026-12-19, see [Timing differs between devices](#timing-differs-between-devices)). How short does the sync
  get relative to the sender's own H?
- The preamble is reported as 158 zeros when the line is already low at the start (159 otherwise).

- What do groups 1–3 encode exactly (serial number? learned address?). How are they assigned when a
  phone is learned (the "Einstellen" button)?
- Does phone 1 acknowledge bell 2 too (test: disconnect phone 2)?
- What is the short burst ≈ 40 ms after on-hook (a supply reply, or the speech path being switched off, as
  shin10 suspects)? A similar glitch appears on RB0 of another installation's 7630 ≈ 0.3 s after off-hook.
- Which telegrams does the supply send to start/stop a call, switch the door speaker, or answer a
  door release? We have only seen what the phones send so far. shin10 has not seen any supply telegrams
  either.
- The learning procedure and the telegrams it produces.
- What a phone sends when it is called from another phone (internal call), if the kit supports it.
