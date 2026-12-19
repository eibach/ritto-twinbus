# ritto-twinbus: an open, self-built station on the Ritto TwinBus door intercom bus

**Goal:** a station of our own design that sits on a Ritto TwinBus two-wire bus **as an equal participant**.
It should hear the bells, open the door and, eventually, carry speech to and from the door station
(for example to a SIP phone or Home Assistant). It is built from an ESP32, an audio codec and an isolated
bus interface.

## What makes this project different

Most "smart doorbell" projects for existing intercoms **hack an existing indoor station**: they solder an
ESP into the phone and tap its buttons, LEDs or speaker, or put a relay across the door-release button.
The result depends on that one device, and only does what that device can do.

**This project does not modify any Ritto device.** Instead we:

- **decoded the bus protocol itself**: line code, framing, telegram catalogue, transactions
  ([protocol.md](docs/protocol.md));
- **measured the line physics**: levels, impedance behaviour, what a receiver and a transmitter must
  cope with ([line-physics.md](docs/line-physics.md));
- **reverse engineered one 7630 indoor phone** only as a *reference design*: to learn how a station
  attaches to the bus, not to reuse its firmware ([ritto-7630-board.md](docs/ritto-7630-board.md));
- are building **our own station** from scratch: a galvanically isolated tap, our own decoder firmware, and
  later our own transmit stage and audio path ([hardware-setup.md](docs/hardware-setup.md)).

The existing installation stays untouched. Our station clips onto a/b next to the phones, like any other
station would.

## Status (2026-12)

| Part | State |
|---|---|
| Line code and telegram framing | ✅ decoded (FM0, 16 kbit/s, 36 A/B symbols = 4 bytes with parity: 3 address + 1 command) |
| Telegram catalogue | ✅ bell 1/2, acknowledgement, off-hook, on-hook, door release, Lautst. (0x31 with handset lifted, e.g. stair light), floor call |
| Transactions | ✅ bell → acknowledgement → ring-back, or repeat; ❓ call set-up from the supply side |
| Bus measurements | ✅ idle, door-station and phone telegrams; ❓ speech, ring-back tone, currents |
| Receiver (isolated tap → comparator → ESP32-S3) | ✅ running on the house bus, every telegram decoded |
| Home Assistant integration (MQTT discovery) | ✅ doorbell events, notifications |
| Reverse-engineered 7630 schematic (KiCad) | 🟡 most of the board; earpiece receive path open |
| Audio codec (WM8960) | 🟡 bench test passed (16 kHz in/out, linear over 60 dB); bus coupling open |
| Transmitter (isolated current sink) | 🔜 next |
| Own PCB | 🔜 |

## A look at the bus

A bell telegram from the door station, measured on our house bus:

![Bell 1 telegram on the bus](docs/img/bus_bell1.svg)

Zoomed in: biphase-mark coding, 31.25 µs half-cells, two kinds of 11-bit words (A and B):

![FM0 zoom](docs/img/fm0_zoom.svg)

The called phone acknowledges 50 ms later. Its telegram is four times stronger, because phones sink
≈ 60 mA, while the door station's signal is only ≈ 2.5 Vpp:

![Bell and acknowledgement](docs/img/bus_bell2_ack.svg)

## Repository map

| Path | Content |
|---|---|
| [`docs/protocol.md`](docs/protocol.md) | **The protocol**: line code, framing, telegram catalogue, transactions, open questions |
| [`docs/line-physics.md`](docs/line-physics.md) | **Line physics**: DC feed, current-modulated signalling, measured levels, design lessons |
| [`docs/hardware-setup.md`](docs/hardware-setup.md) | Current receive prototype, circuit as built, firmware, tools |
| [`docs/ritto-7630-board.md`](docs/ritto-7630-board.md) | The 7630 as a reference design: circuit blocks, PIC pin map, KiCad sheets |
| [`docs/measurements.md`](docs/measurements.md) | Complete measurement log (meter, scope, ESP logs), in order |
| [`docs/references.md`](docs/references.md) | External sources (linked, not included) |
| `docs/codec/` | WM8960 breakout notes for the audio stage |
| `firmware/twinbus_rx/` | ESP-IDF firmware: RMT receive, FM0 decoder, telegram names, MQTT to Home Assistant |
| `firmware/codec_test/` | ESP-IDF firmware: WM8960 bring-up (tone, level meter, loopback) |
| `interface/receive/` | Receive tap design drawing, LM393 module photos |
| `kicad/` | Reverse-engineered 7630 schematic and board (generated, see `docs/kicad_re_status.md`) |
| `tools/kicad/`, `tools/image/` | Board-tracing pipeline: photo registration, copper extraction, schematic/board generators |
| `tools/protocol/` | Offline decoders (ESP logs, Saleae `.sal` files) |
| `tools/scope/zt703s.py` | Remote control and capture for the ZOYI ZT703S scope |
| `tools/esp32/` | Serial logger, secrets generator |
| `tools/docs/` | `make_figures.py` draws the measurement figures in `docs/img/` from the scope captures; `make_schematics.py` draws the circuit figures (schemdraw) |
| `derived/scope/` | Scope captures (CSV + PNG) |
| `captures/esp32/` | Receiver logs from the bench and the house bus |
| `photos/7630-own/`, `derived/` | Photos of our 7630 and the registered/labelled images derived from them |

## Quick start (receiver)

1. Build the tap and comparator as in [hardware-setup.md](docs/hardware-setup.md). Keep the bus side
   floating; do not connect bus wires to anything earthed.
2. ESP-IDF 5.5:
   ```sh
   cd firmware/twinbus_rx
   # optional, for Home Assistant: create secrets/settings.json, then
   python3 ../../tools/esp32/make_secrets.py
   idf.py set-target esp32s3 build flash monitor
   ```
3. Press a bell: the serial log shows `EVENT … BELL 1 | AAABABBBA ABBBABBAB AABAABAAA ABAAAAAAB`.
   Groups 1–3 (the address) will differ in your installation; please report them!

## Contributing observations

Telegrams from other installations are very welcome: other door stations, more phones, video units,
learning sequences. Please open an issue with the `EVENT` lines and a description of what you did.
In a building with several parties, please mask the addresses (first three bytes) of other people's stations.

## Acknowledgements

- [GreatScott!](https://www.youtube.com/@greatscottlab): the oscilloscope shots of a TwinBus in the
  [video](https://www.youtube.com/watch?v=ZrkAWSemDC8) gave the first DC-coupled look at the bus levels and telegram timing.
- The contributors to the [mikrocontroller.net TwinBus thread](https://www.mikrocontroller.net/topic/164874), whose
  logic capture, voltage readings and supply drawing were the starting point for the protocol decode.

See [docs/references.md](docs/references.md) for all sources.

## Legal

- This is an independent interoperability project. It is **not affiliated with, endorsed or supported by
  Ritto or Schneider Electric**. "Ritto", "TwinBus" and "Entravox" are trademarks of their owners and are
  used here only to describe compatibility.
- No Ritto firmware is read out, included or distributed. No Ritto documentation is included; see
  [references.md](docs/references.md) for links.
- The 7630 schematic is our own work, rebuilt from measurements of a device we own, for interoperability.
- Working on a live installation is at your own risk. The bus carries ≈ 30 V DC, which is harmless to touch,
  but a wrong load can disable the whole intercom.

## License

| What | License |
|---|---|
| **Code**: `firmware/`, `tools/`, and the scripts in `interface/receive/` and `schematic/` (`*.py`, `*.c`, `*.h`, CMake files) | [MIT](LICENSE) |
| **Documentation and data**: `README.md`, `docs/` (text and figures), the reverse-engineered schematic and board in `kicad/`, `schematic/index.html`, `interface/receive/receive_interface.html`, photos, measurement data (`derived/`, `captures/`) | [CC BY-SA 4.0](LICENSE-docs) |
| `docs/codec/sparkfun_wm8960_breakout.sch` | © SparkFun Electronics, CC BY-SA 4.0 (third party, unchanged) |

© 2026 Dirk Eibach.
