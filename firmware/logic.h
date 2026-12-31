#pragma once
// Demo-only thresholds; calibrate for the exact sensor before any real use.
enum State { SAFE, ALARM, FAULT };
static const int GAS_LIMIT = 2000, FAULT_LOW = 50, FAULT_HIGH = 4045;
static const int WINDOW = 5, CONFIRM = 3;

struct Detector {
  int buf[WINDOW] = {0};
  int n = 0, idx = 0, high = 0, bad = 0, valid_samples = 0;
  bool fault_latched = false;
  State state = FAULT; // fail closed during startup

  State update(int raw, bool reset) {
    const bool invalid = raw < FAULT_LOW || raw > FAULT_HIGH;
    if (invalid) {
      if (bad < CONFIRM) ++bad;
      valid_samples = 0;
    } else {
      bad = 0;
      if (valid_samples < WINDOW) ++valid_samples;
    }
    // Keep saturated readings in the gas calculation so extreme high values
    // cannot be hidden by the invalid-reading band.
    if (raw >= FAULT_LOW) {
      buf[idx] = raw;
      idx = (idx + 1) % WINDOW;
      if (n < WINDOW) ++n;
    }
    long sum = 0;
    for (int i = 0; i < n; ++i) sum += buf[i];
    const bool gas = n > 0 && sum / n >= GAS_LIMIT;
    if (gas) { if (high < CONFIRM) ++high; } else high = 0;

    if (high >= CONFIRM) state = ALARM;
    else if (bad >= CONFIRM && state != ALARM) {
      fault_latched = true;
      state = FAULT;
    } else if (reset && !gas && !invalid) {
      fault_latched = false;
      state = SAFE;
    } else if (state == FAULT && !fault_latched && valid_samples >= WINDOW) {
      state = SAFE;
    }
    return state;
  }
};
