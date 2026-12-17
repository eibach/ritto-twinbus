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

## Event lines (2026-12-16)

Every packet with 36 valid A/B words also prints one line, e.g.

    EVENT t=47319.488 ms BELL 2               | AAABABBBA ABBBABBAB AABAABAAA BAAAAAAAB
    EVENT t=47519.900 ms BELL 2               | ... (repeat)

Names come from `s_events[]` in `main.c` (bell 1/2, phone reply, off-/on-hook, door open, Lautst., ED);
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
Repeats (same telegram within 0.5 s) are not published.

## Troubleshooting: telegrams not recognised

The decoder accepts only telegrams with 36 exact A/B words and drops anything else. If events are missing
and the verbose output (`v` on the serial console) shows `?` in the words, first check the front end (signal level at the comparator, hysteresis,
trimmer). If the signal is simply marginal, the word decision can be made tolerant of single glitches;
see "Error handling" in [docs/protocol.md](../../docs/protocol.md#error-handling-and-how-to-make-it-more-robust-if-needed).
