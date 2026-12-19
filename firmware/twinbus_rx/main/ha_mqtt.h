#pragma once
void ha_mqtt_start(void);
// type: HA event type (bell_1, ...); name: readable name; words: "AAAB... AAAB... ..." (4 groups)
void ha_mqtt_event(const char *type, const char *name, const char *words, const char *code);
