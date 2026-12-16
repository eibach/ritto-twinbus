# References

Third-party documents are **not** included in this repository (copyright of their owners). They are
linked here so that statements in our docs can be checked.

## Ritto / Schneider Electric documentation

| Document | Used for |
|---|---|
| TwinBus system manual, edition 10/2001 (supply 4573): [merten.de archive](https://www.merten.de/fileadmin/import/files/ritto/technische_informationen/Archiv_4573_Systemhandbuch_10_2001.pdf) | rule "at most 2 indoor stations per bus line on one bell button" (section 4.3.12), installation limits |
| TwinBus system manual 2011: [mikrocontroller.net attachment 658167](https://www.mikrocontroller.net/attachment/658167/Ritto_System_Handbuch_2011_online.pdf) | 7630 section, learning procedure, troubleshooting tables |
| Entravox kit (18411–18414) installation manual: e.g. via [conrad.com](https://asset.conrad.com/media10/add/160267/c1/-/de/000552346ML01/instrukcja-obslugi-552346-domofon-ritto-by-schneider-entravox-1841270.pdf) | terminal table, DC measuring points, idle current per station |

## Community sources

| Source | Used for |
|---|---|
| [mikrocontroller.net topic 164874](https://www.mikrocontroller.net/topic/164874) "Ritto TwinBus" | bus voltages from other installations, a Saleae logic capture of a bus (decoded in `tools/protocol/twinbus_decode.py`; the capture itself is not included), a drawing of the 4573 supply's line feed |
| [GreatScott!](https://www.youtube.com/@greatscottlab), YouTube video [`ZrkAWSemDC8`](https://www.youtube.com/watch?v=ZrkAWSemDC8): DC-coupled scope shots of a TwinBus | first look at the real bus levels and telegram timing, before our own measurements. Thanks to GreatScott! for showing them (frames not included) |
| [Doorman S3](https://github.com/AzonInc/Doorman) (TCS:Bus gateway) | comparison: a gateway for a different bus; why its approach (DC divider, hard short) does not fit TwinBus, see `docs/progress_2026-12-15.md` |

## Parts

| Part | Link |
|---|---|
| WM8960 audio codec breakout (SparkFun BOB-21250, open hardware, CC BY-SA 4.0) | [SparkFun repository](https://github.com/sparkfun/SparkFun_Audio_Codec_Breakout_WM8960); its schematic is copied with attribution into `docs/codec/` |
| ESP-IDF (RMT, MQTT) | <https://docs.espressif.com/projects/esp-idf/> |
