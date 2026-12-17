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
| Line code | Biphase-mark (FM0), half-cell H = 31.25 µs → 16 kbit/s | confirmed |
| Framing | Preamble of 159 zeros, 36 words of 11 bits, word sync = 3H coding violation, group separator = 213 µs | confirmed |
| Symbols | Only two words occur: **A** = `11111111000`, **B** = `11110000000` → 1 symbol per word, 36 symbols per telegram | confirmed |
| Telegram | 4 groups of 9 symbols: groups 1–3 = address, group 4 = command | address/command split: hypothesis |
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

---

## 4. Telegram catalogue

All telegrams below decoded bit-exact many times; identical actions give identical telegrams.

### From the door station / supply

| Event | Groups 1–3 | Group 4 | Notes |
|---|---|---|---|
| **Bell 1** | `AAABABBBA ABBBABBAB AABAABAAA` | `ABAAAAAAB` | sent twice 0.20 s apart (see §5) |
| **Bell 2** | `AAABABBBA ABBBABBAB AABAABAAA` | `BAAAAAAAB` | repeat only if not acknowledged |

Groups 1–3 are the same for both buttons: we read them as the door station's (or supply's) address,
and group 4 as the button.

### From an indoor station (Wohntelefon 7630)

| Event | Groups 1–3 | Group 4 | Notes |
|---|---|---|---|
| **Acknowledge a bell** | station address, e.g. `ABBAAABAB ABAAABBBA ABBBBAAAA` | `BBBABAAAA` | ≈ 50 ms after the bell telegram starts |
| **Off-hook** (handset lifted) | `AAAAAAAAA ×3` | `AAAABAAAB` | |
| **On-hook** (handset back) | `AAAAAAAAA ×3` | `BAAABAAAA` | followed by a short burst ≈ 40 ms later |
| **Door release** (TÜ button) | `AAAAAAAAA ×3` | `ABAABAAAA` | same idle and during a call |
| **Lautst.** button | `AAAAAAAAA ×3` | `BAAABBAAB` | |
| **Floor call** (ED contact closed) | `AAAAAAAAA ×3` | `BBAABAAAB` | one telegram per closure |

Observations:

- A phone's **own button telegrams carry no address** (groups 1–3 all A), both on the bench unit
  (never learned into a system) and in the house. Only the **acknowledgement** carries the phone's address.
- In every telegram sent by a phone, symbol 5 of group 4 is **B**; in both bell telegrams it is **A**.
  (Observation only; it may be a direction bit.)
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

- What do groups 1–3 encode exactly (serial number? learned address?). How are they assigned when a
  phone is learned (the "Einstellen" button)?
- Does phone 1 acknowledge bell 2 too (test: disconnect phone 2)?
- What is the short burst ≈ 40 ms after on-hook (a supply reply)?
- Which telegrams does the supply send to start/stop a call, switch the door speaker, or answer a
  door release? We have only seen what the phones send so far.
- The learning procedure and the telegrams it produces.
- What a phone sends when it is called from another phone (internal call), if the kit supports it.
