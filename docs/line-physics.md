# TwinBus line physics

How signals look on the two wires, why they look that way, and what that means for building a station.
Measured on our installation (Entravox supply, door station, 2 × 7630, chime) with a
ZOYI ZT703S scope, probe tip on **a**, ground on **b**, laptop on battery so the scope floats.
Raw captures: `derived/scope/bell1_bus.csv` (DC), `derived/scope/bell2_bus.csv` (AC).

---

## 1. The bus is a current loop with a DC feed

```
        Supply                                  Station (e.g. 7630)
   ┌───────────────────┐        a          ┌──────────────────────────────┐
   │  DC source ≈30 V  ├──[ "choke" ]──────┼──┬──[bridge]──┬── LINE+       │
   │                   │                   │  │            │               │
   │  receiver: senses │                   │  │     current sink (data)    │
   │  voltage on a/b   │                   │  │     current source (mic)   │
   │                   ├───────────────────┼──┘            │               │
   └───────────────────┘        b          └───────────────┴── GND ───────┘
```

- The supply feeds DC through an **electronic choke**: low resistance for DC, high impedance at audio and
  data frequencies. A station that changes its current draw therefore changes the **voltage** on the pair,
  and every other station sees it.
- Stations **do not drive voltage** onto the bus. The 7630 sends data by switching a load
  (390 Ω + Darlington, ≈ 60 mA) and speech by modulating its microphone current. See
  [ritto-7630-board.md](ritto-7630-board.md).
- The phones have a bridge rectifier at the input, so a/b polarity does not matter for them.
- The DC budget per station is small: the system documentation allows only a few mA idle current per
  indoor station. A station of our own must not be powered from the bus.

---

## 2. Measured levels

![Voltage on the house bus](img/bus_levels.svg)

| Signal | Level on a–b |
|---|---|
| Idle | **30.45 V DC**, ≈ 1 Vpp ripple/noise |
| Telegram from the door station / supply | **≈ 2.5–2.8 Vpp**: ≈ 1.75 V below and ≈ 1 V above idle |
| Telegram from a phone | **≥ 11.5 Vpp**, mostly *below* idle (current sink); the scope clipped at −9 V, so the real swing is larger |
| Ring-back tone | 1.6 s, level not measured yet |
| Speech | not measured yet |

Phone telegrams are about **4 × stronger** than door-station telegrams. A receiver has to handle both:
≈ 2.5 Vpp reliably, without being overdriven by > 11 Vpp.

A rough estimate of the bus's AC source impedance: a phone pulls ≈ 60 mA and the bus drops by ≥ 9 V,
i.e. ≥ 150 Ω at 8–16 kHz. (A lower bound only, because the reading was clipped.)

---

## 3. A door-station telegram, DC coupled

![Bell 1 telegram on the bus](img/bus_bell1.svg)

What the capture shows:

- **Preamble (first ≈ 10 ms):** a plain 8 kHz square wave. At the start the whole signal dips
  ≈ 2 V and recovers within ≈ 2 ms: the sender's average current changes, and the supply's choke
  regulates the DC back. The long preamble gives AC-coupled receivers time to settle before the
  data starts.
- **Words:** two levels only (≈ 29.1 and 31.5 V), with fine 16 kHz runs ("1" bits) and wider
  8 kHz parts ("0" bits). The 213 µs group separators are visible as slightly wider gaps.
- **After the end:** the bus stays ≈ 0.5 V above idle for ≈ 2 ms, then settles. That is the choke
  recovering again.

---

## 4. Bell, acknowledgement and the difference in strength

![Bell 2 and the acknowledgement](img/bus_bell2_ack.svg)

- The bell 2 telegram (left) swings −1.3…+1.1 V around idle.
- 50 ms after its start phone 2 acknowledges (right). Its current sink pulls the bus down by ≥ 9 V.
  The envelope wanders: the choke reacting to the large change in average current.
- After the acknowledgement the AC-coupled trace recovers slowly; the ring-back tone starts ≈ 0.26 s
  after the bell.

---

## 5. Spectrum and coupling

- The data energy is at **8 kHz** (zeros, preamble) and **16 kHz** (ones). FM0 has no DC component, so
  the signal passes a series capacitor or a transformer.
- Speech uses the same pair in the normal voice band (≈ 300 Hz–3.4 kHz assumed; not measured yet).
- A passive receive tap therefore needs a pass band of ≈ 100 Hz to ≈ 20 kHz if it should serve both
  data and speech.

### What we learned building the receive tap

Our tap: 100 nF X2 capacitor → series resistor → 600:600 audio transformer → clamp → comparator
(details in [hardware-setup.md](hardware-setup.md)).

| Lesson | Why |
|---|---|
| Series resistor **2.2 k**, not 4.7 k | With 4.7 k the weak door-station telegrams lost transitions in 2H/3H runs: the transformer's magnetising inductance with the source resistance gives a droop time constant of ≈ 0.2 ms, so long levels sag across the threshold. With 2.2 k every telegram decodes. |
| The capacitor sets the low-frequency corner | 100 nF with ≈ 2.2 k gives ≈ 700 Hz: fine for data, too high for speech. For speech use 470 nF–1 µF (≈ 70–150 Hz). |
| Hysteresis in the slicer | The cheap LM393 module has none and chatters at 16 kHz. 1 MΩ positive feedback (≈ 33 mV) fixed it. |
| Clamp after the transformer | Phone telegrams are 4× larger than door-station telegrams; the clamp keeps the comparator input inside its range. |
| The tap must stay floating | With the laptop on its charger, the scope ground on bus b showed 28 Vpp of 50 Hz and the USB link reset. Keep the bus galvanically isolated from anything earthed. |

---

## 6. Requirements for transmitting (not built yet)

To be heard like a 7630, a station has to do what the 7630 does:

- **Data:** sink ≈ 60 mA in FM0 rhythm (31.25 µs half-cells). The bus-side switch needs an isolated drive
  fast enough for 31 µs (e.g. a fast optocoupler such as H11L1/6N137; a PC817 is too slow).
- **Speech:** a linear current modulation in the voice band. Options: a second audio transformer, a linear
  optocoupler, or a hybrid that uses one transformer in both directions.
- **Safety:** the firmware must never leave the sink switched on (it would pull the whole bus down);
  a hardware time-out is advisable.
- **Topology:** at most two stations per bus line on one bell button (see [protocol.md](protocol.md) §5).

---

## 7. Not measured yet

- A phone telegram unclipped (5 V/div)
- The 1.6 s ring-back tone (level, frequency)
- Speech levels in both directions during a call
- DC level on off-hook, during a call and at door release
- Bus current (idle, during telegrams, during a call)
- Cable length and capacitance effects (only one installation measured)
