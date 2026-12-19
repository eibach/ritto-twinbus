# twinbus_rx: TwinBus receive logger (ESP32-S3)

Input: LM393 module OUT → **GPIO 4** (lower pin row, 4th pin after 3V3, 3V3, RST). Module powered from the
board's 3V3, grounds common. RMT RX at 1 µs resolution, 2 µs glitch filter, packet ends after 2 ms without an edge.

Output on the USB-UART port (CH343, `/dev/ttyACM1` here) at **921600 Bd**, one block per packet:

    PKT <n> t=<ms since boot> len=<ms> levels=<count> first=<level> H=.. 2H=.. 3H=.. other=.. min=.. max=.. us [CONT] [TRUNC]
    FM0 <bits: 0 = one 2H level, 1 = two H levels, | = 3H sync, ? = unclassified>
    RAW <durations in µs>        (only after key 'r')

CONT = the 4096-symbol buffer filled while the signal continued (e.g. a continuous generator signal).
Keys: `r` raw dump on/off, `n` show noise packets (fewer than 32 levels, under 75 % valid H/2H/3H, or no run of 16 consecutive 2H levels = preamble; hidden by default), `s` statistics.

Build/flash (ESP-IDF 5.5): `. ~/esp/esp-idf/export.sh; idf.py build; idf.py -p /dev/ttyACM1 flash`.
Log on the PC: `python3 tools/esp32/rx_log.py [--raw] [--seconds N]` (writes `captures/esp32/rx_<time>.log`).

## How the decoder works

The RMT peripheral (made for IR remote controls) is used only as a **hardware timestamp recorder**: in
receive mode it measures how long each input level lasts, without CPU load. All FM0 decoding is done
afterwards in software. Everything is in `main/main.c`.

**1. RMT setup** (`app_main`)
- GPIO 4 receives the LM393 output, already a clean square wave.
- Resolution 1 MHz (1 tick = 1 µs; one H = 31.25 µs ≈ 31 ticks).
- Glitch filter 2 µs (`signal_range_min_ns`): shorter spikes are ignored by the hardware.
- End of packet after 2 ms without an edge (`signal_range_max_ns`). The longest valid level is the
  213 µs group separator, so 2 ms safely marks the end of a telegram.
- `mem_block_symbols = 192` with **partial receive** (`en_partial_rx`): a telegram has about 2000 levels
  and does not fit into the RMT RAM, so the driver hands over chunks of 512 symbols while receiving.

**2. Collecting** (`on_rx`, interrupt context)
- RMT delivers *symbols*; each holds two levels with duration and level (`duration0/level0`, `duration1/level1`).
- The callback appends every chunk to one of 4 packet buffers (up to ≈8000 levels each) until the
  driver reports `is_last` (2 ms of silence).
- It then queues the buffer number (FreeRTOS queue) and switches to the next buffer. If the main loop
  falls behind, the packet is dropped and counted.

**3. Re-arming** (main loop)
- After a finished packet the RMT channel stops. The main loop calls `rmt_receive()` again first and
  evaluates the packet afterwards.
- The short gap is harmless, because every telegram starts with ≈10 ms of preamble.

**4. Decoding in software** (`print_packet`)
1. Flatten the symbols into a list of level durations and drop the final 2 ms idle level.
2. Measure H from the preamble (`preamble_h()`: the first run of ≥ 16 levels of 40–100 µs, each within 25 % of
   the level two before; mean of up to 64 of them, an even number so a slicer offset cancels; nominal 31.25 µs if
   none is found or the result is outside 26–42 µs). Devices differ by more than 10 %, see
   [protocol.md](../../docs/protocol.md#timing-differs-between-devices). The PKT line shows it as `Hus=`.
   Then classify every duration in units of that H: 0.6–1.5 → `1` (H), 1.5–2.3 → `2` (2H), 2.3–3.5 → `3` (word sync;
   door stations are reported to send it as short as ≈2.56 H, so the bound was lowered from 2.5 H on 2026-12-18),
   5.5–8 → `G` (group separator), anything else → `x`.
3. Noise filter: at least 32 levels, at least 75 % valid, and a run of at least 16 × 2H (the 8 kHz preamble).
   Otherwise the packet only counts as noise.
4. FM0: 2H → `0`, H + H → `1`, 3H → `|`, G → `#`, anything else → `?`.
5. Cut words between the separators, starting at the separator before the first `1` (a stray 3H in the
   preamble must not count as a word). Exactly `11111111000` → A, `11110000000` → B.
6. With 36 A/B words: compute the 4-byte code (each group of 9 = 8 data bits, B = 1, LSB first, + even parity;
   see [docs/protocol.md](../../docs/protocol.md#bytes-8-data-bits--parity-per-group)), look the telegram up in
   `s_events[]`, print the EVENT line and publish it over MQTT
   (an identical telegram within 0.5 s is a repeat and not published).

The decoder uses only the **lengths** of the levels, never whether a level is high or low (the RMT
`level` fields appear only in the raw dump). So the polarity of the comparator output and of the bus
connection does not matter, which is exactly the FM0 property described in
[docs/protocol.md](../../docs/protocol.md#2-line-code-biphase-mark-fm0).

## Event lines (2026-12-16)

Every packet with 36 valid A/B words also prints one line, e.g.

    EVENT t=47319.488 ms BELL 2               0xE86E2401 | AAABABBBA ABBBABBAB AABAABAAA BAAAAAAAB
    EVENT t=47519.900 ms BELL 2               0xE86E2401 | ... (repeat)

The hex value is the telegram as 4 bytes (address E8 6E 24, command 01). A group with odd parity is flagged
`PARITY!n` (n = bit mask of the bad groups); none has occurred so far.

Names come from `s_events[]` in `main.c` (bell 1/2, phone reply, off-/on-hook, door open, Lautst. with the handset lifted, ED; Lautst. with the handset down sends nothing or the ED code, see [protocol.md](../../docs/protocol.md#lautst-mute-or-light));
anything else is `UNKNOWN`. A telegram identical to the previous one within 0.5 s is marked `(repeat)`.
Key `v` hides the PKT/FM0/RAW lines so that only EVENT lines remain. The 213 µs group separator now prints as `#`.

## Home Assistant (MQTT discovery, 2026-12-16)

`main/ha_mqtt.c` joins Wi-Fi and an MQTT broker (tested with the Home Assistant Mosquitto add-on, which accepts
HA users: create a local, non-admin HA user, e.g. `twinbus`). Before building, create
`secrets/settings.json` (git-ignored; format in the docstring of `tools/esp32/make_secrets.py`) and run
`python3 tools/esp32/make_secrets.py`. It writes `main/secrets.h` and keeps the MQTT password in
`secrets/mqtt_password` (both mode 600; never commit or print them).

Entities on the device "Ritto TwinBus":
- `event.ritto_twinbus_klingel` (doorbell; `bell_1`, `bell_2`)
- `event.ritto_twinbus_bus_ereignis` (all named events + `unknown`)
- `sensor.ritto_twinbus_letztes_telegramm` (words of the last telegram; attribute `event`)

Topics: `twinbus/status` (online/offline, LWT), `twinbus/bell`, `twinbus/event`, `twinbus/telegram`.
Payloads carry `words` and, since 2026-12-18, `code` (the 4-byte hex value). Repeats (same telegram within 0.5 s)
are not published.

### Privacy

The receiver publishes **every** telegram it decodes, including the sender address. In a single-family house
that is only your own equipment. In a building with several parties, the bus also carries your neighbours'
bells, door releases and call events, and Home Assistant's recorder would store them. That is personal data of
other people (GDPR in the EU). In such a building, publish only the telegrams addressed to or sent by your own
stations (filter in `print_event()` before `ha_mqtt_event()`), or exclude the entities from the recorder.

## Troubleshooting: telegrams not recognised

The decoder accepts only telegrams with 36 exact A/B words and drops anything else. If events are missing
and the verbose output (`v` on the serial console) shows `?` in the words, first check the front end (signal level at the comparator, hysteresis,
trimmer). If the signal is simply marginal, the word decision can be made tolerant of single glitches;
see "Error handling" in [docs/protocol.md](../../docs/protocol.md#error-handling-and-how-to-make-it-more-robust-if-needed).
