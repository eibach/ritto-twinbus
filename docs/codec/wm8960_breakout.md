# WM8960 breakout (clone of SparkFun BOB-21250)

Our board: "Lobamop Audio-Codec-Breakout WM8960", a clone of
https://github.com/sparkfun/SparkFun_Audio_Codec_Breakout_WM8960.
Data below is from SparkFun's Eagle schematic `sparkfun_wm8960_breakout.sch` (copied unchanged on 2026-12-16 from
that repository, file `Hardware/Stereo_Audio_Codec_Breakout_WM8960.sch`; © SparkFun Electronics, licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).
**Checked on 2026-12-18 against a photo of our board** (printed "sparkfun … v10"): pin labels match the tables
below, and all solder jumpers are in the factory state (SPKVDD → VIN, AVDD-ISO, LED, I2C closed).

## Clock
- **Onboard 24 MHz oscillator Y1 → 10 Ω → MCLK.** No MCLK from the ESP needed; MCLK is not on the headers.
- The ESP32-S3 drives (or receives) only BCLK, DACLRC/ADCLRC, DACDAT, ADCDAT. To get 8/16/48 kHz exactly, the
  WM8960 PLL makes SYSCLK 12.288 MHz from the 24 MHz MCLK. The codec can be the I2S master (simplest) or slave.

## Header J4 (digital + power)
| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 9 | SDA (2.2 k pull-up, I2C jumper) |
| 2 | GND | 10 | SCL (2.2 k pull-up) |
| 3 | EN (regulator enable, 100 k to VIN) | 11 | ADCDAT (codec → ESP) |
| 4 | VIN (→ XC6222 3.3 V LDO → AVDD) | 12 | ADCLRC |
| 5 | SPKVDD | 13 | DACDAT (ESP → codec) |
| 6 | GND | 14 | DACLRC |
| 7 | GND | 15 | BCLK |
| 8 | 3.3V (DCVDD, DBVDD, oscillator) | 16 | GND |

All digital lines have 10 Ω series resistors. A Qwiic connector J1 carries 3.3V/GND/SDA/SCL.

## Header J5 (analog)
| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | SPK_RN | 9 | MICBIAS |
| 2 | SPK_RP | 10 | LINPUT3 |
| 3 | SPK_LN | 11 | LINPUT2 |
| 4 | SPK_LP | 12 | LINPUT1 |
| 5 | AVDD | 13 | RINPUT1 |
| 6 | HP_R | 14 | RINPUT2 |
| 7 | OUT3 | 15 | RINPUT3 |
| 8 | HP_L | 16 | GND |

Inputs are AC-coupled on the board (1 µF series caps, 100 Ω series resistors). Speaker outputs are class D
(BTL, 1 W into 8 Ω, ferrite + 1 nF filter); headphone outputs drive 16 Ω.

## Power
- **Both 3.3V and VIN are needed:** 3.3V feeds the digital core and the oscillator; VIN feeds the onboard LDO for
  AVDD (jumper AVDD-ISO) and, by default, the speaker supply SPKVDD (3-way jumper: 3.3V / VIN).
  From the ESP32-S3 board: 3V3 → pin 8; VIN → 5 V (USB) or simply 3V3. With 3.3 V on VIN the LDO drops only a few
  tens of mV at the small analog current (AVDD ≈ 3.25 V, allowed 1.71–3.6 V); SPKVDD then gets 3.3 V (allowed from 2.7 V).
- I2C address of the WM8960: 0x1A (7-bit, fixed).

## For the TwinBus test
- Speech from the bus → transformer → LINPUT1 (or differential LINPUT1/LINPUT2) → ADC → ESP.
- ESP → DAC → HP_L or OUT3 (line level) → transformer/driver → bus current modulation. The speaker outputs (class D)
  are not suitable for driving a bus interface.
- Sample rate 8 or 16 kHz is enough for the intercom.
