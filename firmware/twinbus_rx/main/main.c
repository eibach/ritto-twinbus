// TwinBus receive logger for ESP32-S3.
//
// Input: LM393 module OUT (3.3 V logic, already sliced FSK) on RX_GPIO.
// The RMT peripheral time-stamps every level change at 1 us resolution.
// A packet ends after IDLE_US without an edge (gaps between telegrams are ~10 ms).
// Each packet is printed as one summary line, an FM0 decode, and (toggle 'r') the raw durations.
//
// FM0 / biphase-mark as decoded from the third-party capture (see CLAUDE.md):
//   half-cell H = 31.25 us; "1" = two H levels (one 16 kHz cycle); "0" = one 2H level (half 8 kHz cycle);
//   3H level = coding violation used as word sync, printed as '|'.
// H is measured per packet from the preamble (preamble_h()): stations run on RC oscillators and differ by
// more than 10 % (a phone at 36.0 us next to a door station at 32.4 us on another installation).
//
// Serial console: UART0 (USB-UART bridge) at 921600 Bd. Keys: r = raw dump on/off, n = show noise, s = statistics.
// Packets with < MIN_LEVELS levels, < MIN_VALID_PCT % valid H/2H/3H levels or no run of MIN_PREAMBLE 2H levels
// (preamble) are only counted (NOISE).

#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "driver/rmt_rx.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "ha_mqtt.h"

#define RX_GPIO        4          // lower pin row, 4th pin after 3V3, 3V3, RST
#define RES_HZ         1000000    // 1 tick = 1 us
#define GLITCH_NS      2000       // pulses shorter than 2 us are ignored by the RMT filter
#define IDLE_US        2000       // no edge for 2 ms = end of packet
#define H_US           31.25f     // nominal half-cell; the decoder uses the preamble measurement
#define H_MIN_US       26.0f      // accepted range for the preamble measurement (else nominal)
#define H_MAX_US       42.0f
#define NBUF           4
#define PKT_SYMBOLS    4096       // 8192 levels per packet buffer (~250 ms of 16 kHz)
#define RX_CHUNK       512        // driver buffer, copied out in the callback (partial RX)

static const char *TAG = "twinbus_rx";

typedef struct {
    rmt_symbol_word_t sym[PKT_SYMBOLS];
    size_t n;
    bool truncated;
    bool last;                    // false = buffer filled while the signal continued
    int64_t t_end_us;
} pkt_t;

static pkt_t s_pkt[NBUF];
static volatile bool s_busy[NBUF];
static volatile int s_cur = 0;
static volatile uint32_t s_dropped = 0;
static rmt_symbol_word_t s_rx_chunk[RX_CHUNK];
static QueueHandle_t s_q;
static rmt_channel_handle_t s_ch;
static const rmt_receive_config_t s_rcfg = {
    .signal_range_min_ns = GLITCH_NS,
    .signal_range_max_ns = IDLE_US * 1000,
    .flags.en_partial_rx = true,
};

static bool IRAM_ATTR on_rx(rmt_channel_handle_t ch, const rmt_rx_done_event_data_t *e, void *ud)
{
    pkt_t *p = &s_pkt[s_cur];
    size_t n = e->num_symbols, room = PKT_SYMBOLS - p->n;
    if (n > room) { n = room; p->truncated = true; }
    memcpy(&p->sym[p->n], e->received_symbols, n * sizeof(rmt_symbol_word_t));
    p->n += n;
    if (!e->flags.is_last && p->n < PKT_SYMBOLS) return false;

    p->t_end_us = esp_timer_get_time();
    p->last = e->flags.is_last;
    int done = s_cur;
    int next = (s_cur + 1) % NBUF;
    if (s_busy[next]) {           // consumer too slow: overwrite the current buffer next time
        s_dropped++;
        p->n = 0; p->truncated = false;
        return false;
    }
    s_busy[done] = true;
    s_cur = next;
    s_pkt[next].n = 0; s_pkt[next].truncated = false;
    BaseType_t woken = pdFALSE;
    xQueueSendFromISR(s_q, &done, &woken);
    return woken == pdTRUE;
}

static bool s_raw = false;
static bool s_show_noise = false;
static uint32_t s_npkt = 0, s_nnoise = 0;
#define MIN_LEVELS   32      // shorter packets are counted as noise
#define MIN_VALID_PCT 75     // at least this share of levels must be H/2H/3H
#define MIN_PREAMBLE 16      // and a run of at least this many consecutive 2H levels (8 kHz preamble, ~1 ms)

// Known telegrams (2026-12-16, house bus). 36 words = 4 groups of 9; NULL group 1-3 = all A (phone's own keys).
#define MAX_WORDS 64
#define WORD_A "11111111000"
#define WORD_B "11110000000"
#define DOOR_ADDR  "AAABABBBAABBBABBABAABAABAAA"   // door station / supply, both bells
#define PHONE_ADDR "ABBAAABABABAAABBBAABBBBAAAA"   // phone 2 (confirmed with phone 1 disconnected)
typedef struct { const char *g123; const char *g4; const char *name; const char *type; } event_t;
static const event_t s_events[] = {
    { DOOR_ADDR,  "ABAAAAAAB", "BELL 1", "bell_1" },
    { DOOR_ADDR,  "BAAAAAAAB", "BELL 2", "bell_2" },
    { PHONE_ADDR, "BBBABAAAA", "PHONE 2 ACK (bell 2)", "phone_2_ack" },
    { NULL,       "AAAABAAAB", "OFF-HOOK", "off_hook" },
    { NULL,       "BAAABAAAA", "ON-HOOK", "on_hook" },
    { NULL,       "ABAABAAAA", "DOOR OPEN (TUE)", "door_open" },
    { NULL,       "BAAABBAAB", "LAUTST. (HANDSET UP)", "lautst" },
    { NULL,       "BBAABAAAB", "FLOOR CALL (ED)", "floor_call" },
};

static bool s_verbose = true;

// Byte view (hypothesis, 2026-12-18, consistent with every telegram seen so far): each group of 9 words is one
// byte, word B = 1, A = 0, least significant bit first, 9th word = even parity over the 8 data words (the number
// of B in a group is even). Written MSB first as 0xG1G2G3G4: group 4 is the command (e.g. 0x10 off-hook), groups
// 1-3 the sender address (000000 for a phone's own keys). Returns a 4-bit mask of groups whose parity fails.
static unsigned telegram_code(const char *w, uint32_t *code)
{
    unsigned bad = 0;
    *code = 0;
    for (int g = 0; g < 4; g++) {
        unsigned byte = 0, ones = 0;
        for (int b = 0; b < 9; b++) {
            if (w[9 * g + b] != 'B') continue;
            ones++;
            if (b < 8) byte |= 1u << b;
        }
        if (ones & 1) bad |= 1u << g;
        *code = (*code << 8) | byte;
    }
    return bad;
}

static void print_event(const char *w, int64_t t_us)
{
    static char last[37];
    static int64_t last_t = -1000000;
    const char *name = "UNKNOWN", *type = "unknown";
    bool all_a = strspn(w, "A") >= 27;
    for (size_t k = 0; k < sizeof s_events / sizeof s_events[0]; k++) {
        const event_t *e = &s_events[k];
        if (e->g123 ? strncmp(w, e->g123, 27) != 0 : !all_a) continue;
        if (strncmp(w + 27, e->g4, 9) == 0) { name = e->name; type = e->type; break; }
    }
    bool repeat = strncmp(w, last, 36) == 0 && t_us - last_t < 500000;
    memcpy(last, w, 36); last[36] = 0; last_t = t_us;
    uint32_t code;
    unsigned bad = telegram_code(w, &code);
    char cs[32];
    if (bad) snprintf(cs, sizeof cs, "0x%08lX PARITY!%X", (unsigned long)code, bad);
    else snprintf(cs, sizeof cs, "0x%08lX", (unsigned long)code);
    printf("\nEVENT t=%lld.%03lld ms %-20s %s | %.9s %.9s %.9s %.9s%s\n", t_us / 1000, t_us % 1000, name, cs,
           w, w + 9, w + 18, w + 27, repeat ? " (repeat)" : "");
    if (!repeat) {
        char ws[40];
        snprintf(ws, sizeof ws, "%.9s %.9s %.9s %.9s", w, w + 9, w + 18, w + 27);
        ha_mqtt_event(type, name, ws, cs);
    }
}

// Half-cell H from the preamble: the first run of >= MIN_PREAMBLE levels of 40..100 us (2H of
// H = 20..50 us), each within 25 % of the level two before (same polarity, so a slicer offset does not break the run). The mean of an even number of levels cancels
// the slicer offset (high levels longer, low levels shorter). Falls back to H_US.
static float preamble_h(const uint16_t *dur, size_t nd)
{
    size_t start = 0, n = 0;
    for (size_t i = 0; i < nd; i++) {
        bool ok = dur[i] >= 40 && dur[i] <= 100 &&
                  (n < 2 || (dur[i] * 4 >= dur[i - 2] * 3 && dur[i] * 3 <= dur[i - 2] * 4));
        if (ok) { if (n == 0) start = i; n++; }
        else if (n >= MIN_PREAMBLE) break;
        else n = 0;
    }
    if (n < MIN_PREAMBLE) return H_US;
    // skip the first 2 levels (start-up), use at most 64, keep the count even
    size_t a = start + 2, m = n - 2 > 64 ? 64 : n - 2;
    m &= ~(size_t)1;
    uint32_t sum = 0;
    for (size_t i = a; i < a + m; i++) sum += dur[i];
    float h = sum / (2.0f * m);
    return (h >= H_MIN_US && h <= H_MAX_US) ? h : H_US;
}

static void print_packet(const pkt_t *p)
{
    // Flatten symbols into level durations; a zero duration marks the end.
    static uint16_t dur[PKT_SYMBOLS * 2];
    static uint8_t lvl[PKT_SYMBOLS * 2];
    size_t nd = 0;
    for (size_t i = 0; i < p->n; i++) {
        if (p->sym[i].duration0 == 0) break;
        dur[nd] = p->sym[i].duration0; lvl[nd++] = p->sym[i].level0;
        if (p->sym[i].duration1 == 0) break;
        dur[nd] = p->sym[i].duration1; lvl[nd++] = p->sym[i].level1;
    }
    // Drop the trailing idle level (RMT stops after IDLE_US of no edges).
    if (nd && dur[nd - 1] >= IDLE_US - 50) nd--;

    uint32_t total = 0, c1 = 0, c2 = 0, c3 = 0, cg = 0, bad = 0, dmin = 0xffff, dmax = 0;
    static char units[PKT_SYMBOLS * 2 + 1];
    const float h = preamble_h(dur, nd);
    for (size_t i = 0; i < nd; i++) {
        uint32_t d = dur[i];
        total += d;
        if (d < dmin) dmin = d;
        if (d > dmax) dmax = d;
        float u = d / h;
        char c;
        if (u >= 0.6f && u < 1.5f)      { c = '1'; c1++; }
        else if (u >= 1.5f && u < 2.3f) { c = '2'; c2++; }
        else if (u >= 2.3f && u < 3.5f) { c = '3'; c3++; }   // word sync: door stations send it as short as ~2.56 H
        else if (u >= 5.5f && u < 8.0f) { c = 'G'; cg++; }   // 213 us group separator
        else                            { c = 'x'; bad++; }
        units[i] = c;
    }
    units[nd] = 0;

    uint32_t valid = c1 + c2 + c3 + cg, run = 0, best_run = 0;
    for (size_t i = 0; i < nd; i++) {
        run = units[i] == '2' ? run + 1 : 0;
        if (run > best_run) best_run = run;
    }
    // FM0 decode: '2' -> 0, '1''1' -> 1, '3' -> | (sync), 'G' -> # (group separator), anything else -> ? (resync on next level)
    static char bits[PKT_SYMBOLS * 2 + 1];
    size_t nb = 0;
    for (size_t i = 0; i < nd; i++) {
        char c = units[i];
        if (c == '2') bits[nb++] = '0';
        else if (c == '3') bits[nb++] = '|';
        else if (c == 'G') bits[nb++] = '#';
        else if (c == '1' && i + 1 < nd && units[i + 1] == '1') { bits[nb++] = '1'; i++; }
        else bits[nb++] = '?';
    }
    bits[nb] = 0;

    // Words: the segments between separators after the preamble. A = 11111111000, B = 11110000000.
    static char words[MAX_WORDS + 1];
    size_t nw = 0, i = 0;
    // Start at the separator in front of the first '1': a stray 3H inside the preamble must not count as a word.
    while (i < nb && bits[i] != '1') i++;
    while (i > 0 && bits[i] != '|' && bits[i] != '#') i--;
    while (i < nb && nw < MAX_WORDS) {
        size_t s0 = ++i;
        while (i < nb && bits[i] != '|' && bits[i] != '#') i++;
        size_t len = i - s0;
        if (len == 0 && i >= nb) break;
        char w = '?';
        if (len == 11 || (len > 11 && i >= nb)) {     // the last word may carry trailing junk
            if (!strncmp(bits + s0, WORD_A, 11)) w = 'A';
            else if (!strncmp(bits + s0, WORD_B, 11)) w = 'B';
        }
        words[nw++] = w;
    }
    words[nw] = 0;
    bool telegram = nw >= 36 && strspn(words, "AB") >= 36;

    bool noise = !telegram && (nd < MIN_LEVELS || valid * 100 < (uint32_t)MIN_VALID_PCT * nd || best_run < MIN_PREAMBLE);
    if (noise) {
        s_nnoise++;
        if (!s_show_noise) return;
    }

    int64_t t_start = p->t_end_us - total - (p->last ? IDLE_US : 0);
    if (telegram) print_event(words, t_start);
    if (!s_verbose) { fflush(stdout); return; }
    printf("\n%s %lu t=%lld.%03lld ms len=%lu.%03lu ms levels=%u first=%d Hus=%.1f H=%lu 2H=%lu 3H=%lu other=%lu min=%lu max=%lu us%s%s\n",
           noise ? "NOISE" : "PKT", (unsigned long)(noise ? s_nnoise : ++s_npkt), t_start / 1000, t_start % 1000,
           (unsigned long)(total / 1000), (unsigned long)(total % 1000), (unsigned)nd, nd ? lvl[0] : -1, (double)h,
           (unsigned long)c1, (unsigned long)c2, (unsigned long)c3, (unsigned long)bad,
           (unsigned long)(nd ? dmin : 0), (unsigned long)dmax,
           p->last ? "" : " CONT", p->truncated ? " TRUNC" : "");

    const int W = 120;
    for (size_t i = 0; i < nb; i += W) printf("FM0 %.*s\n", W, bits + i);

    if (s_raw) {
        printf("RAW first=%d", nd ? lvl[0] : -1);
        for (size_t i = 0; i < nd; i++) printf("%s%u", (i % 32) ? "," : "\nRAW ", dur[i]);
        printf("\n");
    }
    fflush(stdout);
}

static void console_poll(void)
{
    int c = getchar();
    if (c == 'r') { s_raw = !s_raw; printf("\nraw dump %s\n", s_raw ? "ON" : "OFF"); }
    else if (c == 'v') { s_verbose = !s_verbose; printf("\nverbose (PKT/FM0 lines) %s\n", s_verbose ? "ON" : "OFF"); }
    else if (c == 'n') { s_show_noise = !s_show_noise; printf("\nnoise packets %s\n", s_show_noise ? "SHOWN" : "HIDDEN"); }
    else if (c == 's') printf("\npackets %lu, noise %lu, dropped %lu, gpio %d, glitch %d ns, idle %d us\n",
                              (unsigned long)s_npkt, (unsigned long)s_nnoise, (unsigned long)s_dropped, RX_GPIO, GLITCH_NS, IDLE_US);
}

void app_main(void)
{
    fcntl(fileno(stdin), F_SETFL, O_NONBLOCK);
    s_q = xQueueCreate(NBUF, sizeof(int));

    rmt_rx_channel_config_t cfg = {
        .gpio_num = RX_GPIO,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = RES_HZ,
        .mem_block_symbols = 192,     // 4 RMT memory blocks, ping-pong
    };
    ESP_ERROR_CHECK(rmt_new_rx_channel(&cfg, &s_ch));
    rmt_rx_event_callbacks_t cbs = { .on_recv_done = on_rx };
    ESP_ERROR_CHECK(rmt_rx_register_event_callbacks(s_ch, &cbs, NULL));
    ESP_ERROR_CHECK(rmt_enable(s_ch));
    ESP_ERROR_CHECK(rmt_receive(s_ch, s_rx_chunk, sizeof(s_rx_chunk), &s_rcfg));

    ha_mqtt_start();
    ESP_LOGI(TAG, "listening on GPIO %d, 1 us resolution, glitch filter %d ns, packet end after %d us idle",
             RX_GPIO, GLITCH_NS, IDLE_US);
    printf("keys: r = raw durations on/off, n = show noise packets, v = PKT/FM0 lines on/off (EVENT lines stay), s = statistics\n");

    while (1) {
        int idx;
        if (xQueueReceive(s_q, &idx, pdMS_TO_TICKS(50)) == pdTRUE) {
            // A finished packet stops the receiver: re-arm first, print afterwards.
            if (s_pkt[idx].last) ESP_ERROR_CHECK(rmt_receive(s_ch, s_rx_chunk, sizeof(s_rx_chunk), &s_rcfg));
            print_packet(&s_pkt[idx]);
            s_busy[idx] = false;
        }
        console_poll();
    }
}
