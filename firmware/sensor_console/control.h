#pragma once

#include <Arduino.h>
#include <Preferences.h>
#include <time.h>

#ifndef G11_RELAY_ACTIVE_HIGH
#define G11_RELAY_ACTIVE_HIGH 0
#endif

namespace control {
constexpr int RELAY_PIN = 26;
constexpr int ALARM_PIN = 25;
constexpr int RELAY_ON = G11_RELAY_ACTIVE_HIGH ? HIGH : LOW;
constexpr int RELAY_OFF = G11_RELAY_ACTIVE_HIGH ? LOW : HIGH;
constexpr size_t WINDOW_LIMIT = 32;

struct Thresholds {
  double tempOn = 30;
  double tempOff = 28;
  double co2On = 1000;
  double co2Off = 800;
  double tempAlarm = 30;
  double co2Alarm = 1000;
  double humidityAlarm = 80;
};

struct Window {
  int64_t start;
  int64_t end;
};

struct Schedule {
  uint64_t revision = 0;
  size_t count = 0;
  Window windows[WINDOW_LIMIT]{};
};

inline Preferences nvs;
inline bool storageReady;
inline Thresholds config;
inline Schedule schedule;
inline bool manualMode;
inline bool manualFan;
inline bool thresholdFan;
inline bool fan;
inline bool alarm;
inline bool sensorError;
inline float temperature = NAN;
inline float humidity = NAN;
inline int co2 = -1;

inline int64_t clockTime() {
  const int64_t now = time(nullptr);
  return now >= 1704067200 ? now : 0;
}

inline void begin() {
  pinMode(RELAY_PIN, RELAY_OFF == HIGH ? INPUT_PULLUP : INPUT_PULLDOWN);
  digitalWrite(RELAY_PIN, RELAY_OFF);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(ALARM_PIN, OUTPUT);
  digitalWrite(ALARM_PIN, LOW);
  storageReady = nvs.begin("g11-control", false);
  if (storageReady) {
    Thresholds saved;
    if (nvs.getBytesLength("thresholds") == sizeof(saved) &&
        nvs.getBytes("thresholds", &saved, sizeof(saved)) == sizeof(saved)) {
      config = saved;
    }
    Schedule savedSchedule;
    if (nvs.getBytesLength("schedule") == sizeof(savedSchedule) &&
        nvs.getBytes("schedule", &savedSchedule, sizeof(savedSchedule)) == sizeof(savedSchedule) &&
        savedSchedule.count <= WINDOW_LIMIT) {
      schedule = savedSchedule;
    }
  }
}

inline void update() {
  if ((isfinite(temperature) && temperature > config.tempOn) || (co2 >= 0 && co2 > config.co2On)) {
    thresholdFan = true;
  } else if (isfinite(temperature) && temperature < config.tempOff && co2 >= 0 && co2 < config.co2Off) {
    thresholdFan = false;
  }
  alarm = (isfinite(temperature) && temperature > config.tempAlarm) ||
          (isfinite(humidity) && humidity > config.humidityAlarm) ||
          (co2 >= 0 && co2 > config.co2Alarm);

  const int64_t now = clockTime();
  bool scheduled = false;
  for (size_t i = 0; i < schedule.count && schedule.windows[i].start <= now; ++i) {
    if (now < schedule.windows[i].end) {
      scheduled = true;
      break;
    }
  }
  fan = manualMode ? manualFan : thresholdFan || scheduled;
  digitalWrite(RELAY_PIN, fan ? RELAY_ON : RELAY_OFF);
  digitalWrite(ALARM_PIN, alarm || sensorError ? HIGH : LOW);
}

inline bool saveConfig(const Thresholds &value) {
  if (memcmp(&value, &config, sizeof(value)) == 0) return true;
  if (!storageReady || nvs.putBytes("thresholds", &value, sizeof(value)) != sizeof(value)) return false;
  config = value;
  return true;
}

inline bool saveSchedule(const Schedule &value) {
  if (value.revision == schedule.revision) return true;
  if (!storageReady || nvs.putBytes("schedule", &value, sizeof(value)) != sizeof(value)) return false;
  schedule = value;
  return true;
}
}
