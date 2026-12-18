# codec_test: WM8960 bring-up on the ESP32-S3

First test of the audio codec for speech on the bus, **without any bus connection**: I2C control, I2S in both
directions, a test tone on the headphone output and a level meter on LINPUT1.

Codec: WM8960 breakout ("Lobamop", printed "sparkfun … v10", same layout as SparkFun BOB-21250, notes in [docs/codec/](../../docs/codec/wm8960_breakout.md)).
Driver: the community component [`jonlidgard/wm8960`](https://github.com/jonlidgard/wm8960) 0.0.3 (MIT), a port of
SparkFun's Arduino library; it only provides register setters. esp_codec_dev has no WM8960 driver (checked 2026-12-17,
versions 1.6.2 and 2.0.0-rc1).

## Wiring

| WM8960 breakout | ESP32-S3 | Note |
|---|---|---|
| J4-8 3.3V | 3V3 | digital core and 24 MHz oscillator |
| J4-4 VIN | 3V3 | onboard LDO → AVDD (≈3.25 V), speaker supply; 5 V also works if the ESP board has a 5V pin |
| J4-1/2/6/7/16 GND | GND | |
| J4-9 SDA | GPIO 8 | 2.2 k pull-ups on the breakout; address 0x1A |
| J4-10 SCL | GPIO 9 | |
| J4-15 BCLK | GPIO 5 | from the codec (codec is I2S master) |
| J4-14 DACLRC | GPIO 6 | frame clock for DAC **and** ADC |
| J4-13 DACDAT | GPIO 7 | ESP → codec |
| J4-11 ADCDAT | GPIO 15 | codec → ESP |
| J4-12 ADCLRC | open | the codec is set to clock the ADC from DACLRC |

GPIO 4 stays free for the TwinBus receiver. Jumpers and pin labels of our board were checked against this table on
2026-12-18: all four solder jumpers are in the factory state (SPKVDD on VIN, AVDD-ISO, LED and I2C closed).

Analog (header J5):
- **Input:** signal → J5-12 LINPUT1, ground → GND. The input has 1 µF + 100 Ω in series on the board.
  With the PGA at 0 dB, full scale is roughly 1 Vrms; stay below about ±1.5 V at the pin.
- **Electret microphone** (optional): LINPUT1 plus MICBIAS (J5-9) through about 2.2 k, switched on with key `b`.
- **Headphones:** tip → J5-8 HP_L (and/or J5-6 HP_R), **common → J5-7 OUT3, not GND.** The outputs have no
  coupling capacitors and sit at VMID (≈1.65 V DC); OUT3 is the VMID buffer for the common (capless mode).
- **Scope:** probe on HP_L, ground clip on **GND**, channel AC-coupled. Never clip the scope ground to OUT3:
  it would short the VMID buffer through the (USB-shared) ground.

## Codec setup

- MCLK 24 MHz (onboard) → prescaler /2 → PLL (N = 8, K = 0x3126E9, f2 = 98.304 MHz) → SYSCLK 12.288 MHz.
- fs = SYSCLK / 256 / 3 = **16 kHz**, BCLK = SYSCLK / 24 = 512 kHz = 32 × fs, 16-bit stereo, Philips I2S.
- The codec is I2S master; the ESP is slave (full duplex) and needs no MCLK.
- Input: LINPUT1 → PGA (non-inverting input on VMID) → boost mixer 0 dB → left ADC.
- Output: DAC (mono mix) → output mixers → HP_L/HP_R at 0 dB, OUT3 as VMID buffer.
- The WM8960 registers are **write-only**: the firmware keeps a shadow copy, and the only thing it can read
  back is the I2C acknowledge.

### Bugs in jonlidgard/wm8960 0.0.3 (all worked around in `main.c`)

1. `wm8960_reset()` copies twice the size of its defaults table into the register shadow (over-read):
   own `codec_reset()`.
2. `wm8960_init()` is declared but not implemented: the setup is done step by step in `codec_setup()`.
3. `wm8960_enableHeadphones()` returns the bitwise `&` of two `esp_err_t` values, so a single failure can be
   reported as success. Harmless here (both writes ACK), noted for later.
4. `wm8960_pgaLeftNonInvSignalSelect(..., WM8960_PGAL_VMID)` clears the right bits but always returns `ESP_FAIL`:
   the two bits are written directly.
5. `wm8960_setDac{Left,Right}DigitalVolumeDB()` use the ADC scale (0 dB → 0xC3); on the DAC 0xC3 is **−30 dB**
   (0 dB = 0xFF): the registers are written directly with 0xFF and DACVU.

## Use

Build and flash (ESP-IDF 5.5): `. ~/esp/esp-idf/export.sh; idf.py build; idf.py -p /dev/ttyACM1 flash monitor`
(console 921600 Bd). The first build downloads the driver component.

Keys: `t` tone, `f` tone frequency (300 Hz / 1 kHz / 3 kHz), `l` loopback LINPUT1 → headphones (through the ESP),
`m` silence, `[`/`]` tone level −/+ 6 dB (0 … −60 dBFS, start −6), `+`/`-` input PGA gain in 3 dB steps (−17.25 … +30 dB), `b` mic bias on/off,
`i` probe and re-initialise the codec, `h` help.

Every 0.5 s it prints one line:

    IN  rms  -42.3 dBFS  peak  -36.0 dBFS  dc     -3 | fs  16000 Hz | PGA +0.00 dB | out tone 1 kHz -6 dBFS

## Test steps and what to expect

1. **I2C:** `I2C probe 0x1A: ACK` and `codec setup: 0 errors`. No ACK: check 3.3V, VIN, GND, SDA/SCL.
2. **Clocks:** the meter line appears and shows **fs ≈ 16000 Hz**. "no I2S data" means no BCLK/DACLRC from the
   codec (wiring, or PLL/master setup). A clearly different fs means the PLL or divider settings are wrong.
3. **Output:** with `t`, a 1 kHz sine on HP_L. The tone is −6 dBFS, so expect roughly 0.5 Vrms
   (about 1.4 Vpp) on the scope; listen with headphones (common on OUT3!) at low volume first.
4. **Input:** generator (ZT703S) into LINPUT1, e.g. 1 kHz at 0.5 Vrms: expect about −6 dBFS **peak**
   (−9 dBFS RMS: the RMS reading is relative to a full-scale square, so a full-scale sine reads −3 dBFS RMS).
5. **Loopback:** `l` plays LINPUT1 on the headphones through ESP and codec: checks both I2S directions together.
   With a microphone, also judge noise and delay by ear.
6. **Linearity without a generator:** wire HP_L straight to LINPUT1 (the input's 1 µF blocks the VMID DC) and step
   the tone with `[`/`]`. **Never use `l` with this wiring** (feedback loop).

## Results (2026-12-18)

All steps passed; details in [docs/measurements.md](../../docs/measurements.md#2026-12-18-wm8960-codec-test-no-bus).
fs 16000 Hz; −6 dBFS tone = 0.475 Vrms on HP_L; 0.507 Vrms in = −5.9 dBFS peak (full scale ≈1 Vrms in and out);
loopback −0.5 dB; HP_L → LINPUT1 linear in 6 dB steps from 0 to −60 dBFS; noise floor −91 dBFS RMS.
