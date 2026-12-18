// WM8960 codec bring-up test for ESP32-S3 (no bus connection).
//
// Breakout: "Lobamop" WM8960 board, a clone of SparkFun BOB-21250 (onboard 24 MHz oscillator = MCLK).
// The codec is I2S master: its PLL turns 24 MHz into SYSCLK 12.288 MHz, fs = 16 kHz, BCLK = 32 * fs.
// The ESP32-S3 is I2S slave, full duplex, 16-bit stereo (Philips I2S).
//
// Signal path:
//   LINPUT1 -> input PGA (non-inverting input on VMID) -> boost mixer (0 dB) -> left ADC -> ESP (level meter)
//   ESP -> DAC (mono mix, both channels) -> output mixers -> HP_L / HP_R, OUT3 = VMID buffer (headphone common)
// The headphone outputs have no coupling capacitors: they sit at VMID (~1.65 V DC). Headphone common goes to
// OUT3, never to GND. A scope probe goes to HP_L with its ground clip on GND and AC coupling.
//
// Serial console (UART0, 921600 Bd), see README.md for the keys.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <fcntl.h>
#include <unistd.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/i2c_master.h"
#include "driver/i2s_std.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "wm8960.h"

// Pins (ESP32-S3; GPIO 4 stays free for the TwinBus receiver)
#define PIN_SDA     8
#define PIN_SCL     9
#define PIN_BCLK    5      // WM8960 J4-15 BCLK
#define PIN_WS      6      // WM8960 J4-14 DACLRC (also clocks the ADC, ADCLRC pin unused)
#define PIN_DOUT    7      // ESP -> WM8960 J4-13 DACDAT
#define PIN_DIN     15     // WM8960 J4-11 ADCDAT -> ESP

#define FS_HZ       16000
#define BLOCK       160    // frames per block = 10 ms
#define METER_MS    500
#define WM8960_I2C_ADDR 0x1A

// The component's register write is not in its public header.
esp_err_t wm8960_register_write(wm8960_t *wm8960, uint8_t reg, uint16_t value);
esp_err_t wm8960_register_write_bit(wm8960_t *wm8960, uint8_t register_address, uint8_t bit_number, bool bit_value);
esp_err_t wm8960_register_write_multi_bits(wm8960_t *wm8960, uint8_t register_address, uint8_t msb, uint8_t lsb, uint8_t setting);

static const char *TAG = "codec_test";

static i2c_master_bus_handle_t s_bus;
static wm8960_t s_codec;
static i2s_chan_handle_t s_tx, s_rx;

typedef enum { OUT_SILENCE, OUT_TONE, OUT_LOOP } out_mode_t;
static volatile out_mode_t s_mode = OUT_TONE;
static volatile float s_tone_db = -6.0f;   // tone level, dBFS (peak), keys [ and ]
static const float s_freqs[] = { 300.0f, 1000.0f, 3000.0f };
static volatile int s_freq_idx = 1;
static volatile float s_pga_db = 0.0f;   // input PGA gain, -17.25 ... +30 dB
static bool s_micbias = false;

// ---------------------------------------------------------------- codec

// Reset with a correctly sized copy of the defaults (the component's wm8960_reset() copies twice the
// size of its defaults table into the register shadow).
static esp_err_t codec_reset(void)
{
    memcpy(s_codec.register_local_copy, WM8960_REGISTER_DEFAULTS, sizeof(WM8960_REGISTER_DEFAULTS));
    return wm8960_register_write(&s_codec, WM8960_REG_RESET, 0);
}

#define CHK(x) do { esp_err_t e_ = (x); if (e_ != ESP_OK) { ESP_LOGE(TAG, "%s failed: %s", #x, esp_err_to_name(e_)); err++; } } while (0)

static int codec_setup(void)
{
    int err = 0;
    CHK(codec_reset());
    vTaskDelay(pdMS_TO_TICKS(10));

    // References. VMID 2 x 50 k (normal operation).
    CHK(wm8960_enableVREF(&s_codec));
    CHK(wm8960_enableVMID(&s_codec));

    // Clocks: MCLK 24 MHz -> prescale /2 = 12 MHz -> PLL f2 = 98.304 MHz -> SYSCLK = f2 / 4 / 2 = 12.288 MHz.
    // R = 98.304 / 12 = 8.192 -> N = 8, K = 0.192 * 2^24 = 0x3126E9 (fractional mode).
    CHK(wm8960_setPLLPRESCALE(&s_codec, WM8960_PLLPRESCALE_DIV_2));
    CHK(wm8960_setSMD(&s_codec, WM8960_PLL_MODE_FRACTIONAL));
    CHK(wm8960_setPLLN(&s_codec, 8));
    CHK(wm8960_setPLLK(&s_codec, 0x31, 0x26, 0xE9));
    CHK(wm8960_enablePLL(&s_codec));
    CHK(wm8960_setSYSCLKDIV(&s_codec, WM8960_SYSCLK_DIV_BY_2));
    CHK(wm8960_setCLKSEL(&s_codec, WM8960_CLKSEL_PLL));
    // fs = SYSCLK / 256 / div: div 3 (code 0b011) -> 16 kHz.
    CHK(wm8960_setADCDIV(&s_codec, 3));
    CHK(wm8960_setDACDIV(&s_codec, 3));
    // BCLK = SYSCLK / 24 (code 0b1100) = 512 kHz = 32 * fs (16-bit stereo frames).
    CHK(wm8960_setBCLKDIV(&s_codec, 12));

    // Audio interface: I2S format (default), 16-bit words, ADC uses DACLRC (set before the ADC is enabled).
    CHK(wm8960_setWL(&s_codec, WM8960_WL_16BIT));
    CHK(wm8960_setALRCGPIO(&s_codec));

    // Input: LINPUT1 -> PGA inverting input, non-inverting input on VMID, PGA -> boost mixer at 0 dB.
    CHK(wm8960_enableAINL(&s_codec));
    CHK(wm8960_enableLMIC(&s_codec));
    CHK(wm8960_connectLMN1(&s_codec));
    // Non-inverting input on VMID = LMP2 and LMP3 cleared. Written directly: the component's
    // wm8960_pgaLeftNonInvSignalSelect(..., WM8960_PGAL_VMID) clears the bits but always returns ESP_FAIL.
    CHK(wm8960_register_write_bit(&s_codec, WM8960_REG_ADCL_SIGNAL_PATH, 7, 0));
    CHK(wm8960_register_write_bit(&s_codec, WM8960_REG_ADCL_SIGNAL_PATH, 6, 0));
    CHK(wm8960_connectLMIC2B(&s_codec));
    CHK(wm8960_setLMICBOOST(&s_codec, WM8960_MIC_BOOST_GAIN_0DB));
    CHK(wm8960_setLINVOLDB(&s_codec, s_pga_db));
    CHK(wm8960_disableLINMUTE(&s_codec));
    CHK(wm8960_enableAdcLeft(&s_codec));
    CHK(wm8960_setAdcLeftDigitalVolumeDB(&s_codec, 0.0f));

    // Output: DAC (mono mix) -> output mixers -> headphone drivers, OUT3 as VMID buffer for the common.
    CHK(wm8960_enableDacLeft(&s_codec));
    CHK(wm8960_enableDacRight(&s_codec));
    CHK(wm8960_setDacMonoMix(&s_codec, true));
    // DAC digital volume 0 dB = 0xFF, with DACVU (bit 8). Written directly: the component's
    // setDac*DigitalVolumeDB() uses the ADC scale (0 dB -> 0xC3), which on the DAC is -30 dB.
    CHK(wm8960_register_write_multi_bits(&s_codec, WM8960_REG_LEFT_DAC_VOLUME, 7, 0, 0xFF));
    CHK(wm8960_register_write_multi_bits(&s_codec, WM8960_REG_RIGHT_DAC_VOLUME, 7, 0, 0xFF));
    CHK(wm8960_register_write_bit(&s_codec, WM8960_REG_LEFT_DAC_VOLUME, 8, 1));
    CHK(wm8960_register_write_bit(&s_codec, WM8960_REG_RIGHT_DAC_VOLUME, 8, 1));
    CHK(wm8960_enableLD2LO(&s_codec));
    CHK(wm8960_enableRD2RO(&s_codec));
    CHK(wm8960_enableLOMIX(&s_codec));
    CHK(wm8960_enableROMIX(&s_codec));
    CHK(wm8960_enableOUT3MIX(&s_codec));
    CHK(wm8960_enableHeadphones(&s_codec));
    CHK(wm8960_setHeadphoneVolumeDB(&s_codec, 0.0f));
    CHK(wm8960_disableDacMute(&s_codec));

    // Start the clocks last.
    CHK(wm8960_enableMasterMode(&s_codec));
    return err;
}

// ---------------------------------------------------------------- I2C / I2S

static void i2c_init(void)
{
    i2c_master_bus_config_t bc = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PIN_SDA,
        .scl_io_num = PIN_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,   // the breakout has 2.2 k pull-ups as well
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&bc, &s_bus));
    s_codec.i2c_config.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    s_codec.i2c_config.device_address = WM8960_I2C_ADDR;
    s_codec.i2c_config.scl_speed_hz = 100000;
    ESP_ERROR_CHECK(i2c_master_bus_add_device(s_bus, &s_codec.i2c_config, &s_codec.handle));
}

static bool codec_probe(void)
{
    // The WM8960 registers are write-only: an ACK on its address is all we can read back.
    esp_err_t e = i2c_master_probe(s_bus, WM8960_I2C_ADDR, 100);
    printf("I2C probe 0x%02X: %s\n", WM8960_I2C_ADDR, e == ESP_OK ? "ACK" : esp_err_to_name(e));
    return e == ESP_OK;
}

static void i2s_init(void)
{
    i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_SLAVE);
    cc.dma_frame_num = BLOCK;
    ESP_ERROR_CHECK(i2s_new_channel(&cc, &s_tx, &s_rx));
    i2s_std_config_t sc = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(FS_HZ),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = PIN_BCLK,
            .ws = PIN_WS,
            .dout = PIN_DOUT,
            .din = PIN_DIN,
        },
    };
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(s_tx, &sc));
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(s_rx, &sc));
    // Preload silence so the slave transmitter has data at the first clock edges.
    static int16_t zero[BLOCK * 2];
    size_t loaded;
    for (int i = 0; i < 4; i++) i2s_channel_preload_data(s_tx, zero, sizeof zero, &loaded);
    ESP_ERROR_CHECK(i2s_channel_enable(s_tx));
    ESP_ERROR_CHECK(i2s_channel_enable(s_rx));
}

// ---------------------------------------------------------------- audio task

static void audio_task(void *arg)
{
    static int16_t in[BLOCK * 2], out[BLOCK * 2];
    float phase = 0.0f;
    double sum2 = 0, sum = 0;
    int32_t peak = 0;
    uint32_t n = 0, timeouts = 0;
    int64_t t0 = esp_timer_get_time();

    while (1) {
        size_t got = 0;
        esp_err_t e = i2s_channel_read(s_rx, in, sizeof in, &got, pdMS_TO_TICKS(100));
        if (e == ESP_ERR_TIMEOUT || got == 0) {
            if (++timeouts % 10 == 1)
                printf("no I2S data: check BCLK/DACLRC wiring and that the codec is master (key i = re-init)\n");
            continue;
        }
        size_t frames = got / 4;

        // Level meter on the left channel (LINPUT1).
        for (size_t i = 0; i < frames; i++) {
            int32_t v = in[2 * i];
            sum += v; sum2 += (double)v * v;
            if (abs(v) > peak) peak = abs(v);
        }
        n += frames;

        // Output block.
        out_mode_t mode = s_mode;
        float inc = 2.0f * (float)M_PI * s_freqs[s_freq_idx] / FS_HZ;
        float amp = 32767.0f * powf(10.0f, s_tone_db / 20.0f);
        for (size_t i = 0; i < frames; i++) {
            int16_t v = 0;
            if (mode == OUT_TONE) {
                v = (int16_t)(amp * sinf(phase));
                phase += inc;
                if (phase > 2.0f * (float)M_PI) phase -= 2.0f * (float)M_PI;
            } else if (mode == OUT_LOOP) {
                v = in[2 * i];
            }
            out[2 * i] = v; out[2 * i + 1] = v;
        }
        size_t wr;
        i2s_channel_write(s_tx, out, frames * 4, &wr, pdMS_TO_TICKS(100));

        int64_t t = esp_timer_get_time();
        if (t - t0 >= METER_MS * 1000) {
            double mean = sum / n, rms = sqrt(sum2 / n - mean * mean);
            double fs = n * 1e6 / (double)(t - t0);
            printf("IN  rms %6.1f dBFS  peak %6.1f dBFS  dc %6.0f  | fs %6.0f Hz | PGA %+5.2f dB | out %s %+.0f dBFS\n",
                   20 * log10(rms / 32768.0 + 1e-9), 20 * log10(peak / 32768.0 + 1e-9), mean, fs, s_pga_db,
                   mode == OUT_TONE ? (s_freqs[s_freq_idx] < 1000 ? "tone 300 Hz" : s_freqs[s_freq_idx] < 2000 ? "tone 1 kHz" : "tone 3 kHz")
                   : mode == OUT_LOOP ? "loopback" : "silence", (double)s_tone_db);
            sum = sum2 = 0; peak = 0; n = 0; t0 = t;
        }
    }
}

// ---------------------------------------------------------------- console

static void help(void)
{
    printf("keys: t tone, f tone frequency (300 Hz / 1 kHz / 3 kHz), l loopback LINPUT1 -> HP, m silence,\n"
           "      [ / ] tone level -/+ 6 dB (0 ... -60 dBFS), + / - input PGA gain 3 dB steps, b mic bias on/off, i probe + re-init codec, h help\n");
}

static void set_pga(float db)
{
    if (db < -17.25f) db = -17.25f;
    if (db > 30.0f) db = 30.0f;
    s_pga_db = db;
    if (wm8960_setLINVOLDB(&s_codec, db) != ESP_OK) printf("I2C write failed\n");
}

static void console_poll(void)
{
    int c = getchar();
    switch (c) {
    case 't': s_mode = OUT_TONE; break;
    case 'l': s_mode = OUT_LOOP; break;
    case 'm': s_mode = OUT_SILENCE; break;
    case 'f': s_freq_idx = (s_freq_idx + 1) % 3; s_mode = OUT_TONE; break;
    case '[': if (s_tone_db > -60.0f) s_tone_db -= 6.0f; s_mode = OUT_TONE; break;
    case ']': if (s_tone_db < 0.0f) s_tone_db += 6.0f; s_mode = OUT_TONE; break;
    case '+': set_pga(s_pga_db + 3.0f); break;
    case '-': set_pga(s_pga_db - 3.0f); break;
    case 'b':
        s_micbias = !s_micbias;
        if ((s_micbias ? wm8960_enableMicBias(&s_codec) : wm8960_disableMicBias(&s_codec)) != ESP_OK) printf("I2C write failed\n");
        printf("mic bias %s\n", s_micbias ? "ON (0.9 * AVDD on MICBIAS)" : "OFF");
        break;
    case 'i':
        if (codec_probe()) printf("codec setup: %d errors\n", codec_setup());
        s_micbias = false;
        break;
    case 'h': help(); break;
    default: break;
    }
}

void app_main(void)
{
    fcntl(fileno(stdin), F_SETFL, O_NONBLOCK);
    printf("\nWM8960 codec test: I2C SDA %d SCL %d, I2S slave BCLK %d WS %d DOUT %d DIN %d, fs %d Hz\n",
           PIN_SDA, PIN_SCL, PIN_BCLK, PIN_WS, PIN_DOUT, PIN_DIN, FS_HZ);
    i2c_init();
    if (codec_probe()) printf("codec setup: %d errors\n", codec_setup());
    else printf("no ACK from the codec: check 3.3V, VIN, GND, SDA/SCL. Fix and press i.\n");
    i2s_init();
    help();
    xTaskCreatePinnedToCore(audio_task, "audio", 4096, NULL, 10, NULL, 1);
    while (1) {
        console_poll();
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}
