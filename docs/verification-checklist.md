# GasGuard verification checklist

Only mark a check complete after actually running it. Record date, simulator/board, raw readings and result.

| Check | Expected result | Status |
|---|---|---|
| Power-on / warm-up | Red indicator and closed servo until five valid readings | Not run |
| Stable low reading | SAFE, green indicator, buzzer off | Not run |
| Brief high spike | One spike does not trigger alarm | Not run |
| Sustained high reading | ALARM, red indicator, buzzer on, servo closed | Not run |
| Reading returns low | Alarm remains latched | Not run |
| Manual reset at low reading | Returns to SAFE | Not run |
| Manual reset at high reading | Alarm remains active | Not run |
| Repeated invalid readings | FAULT, red indicator, fault tone, servo closed | Not run |
| Wi-Fi / broker unavailable | Local alarm keeps operating | Not run |
| MQTT event received | Backend stores state and raw reading | Not run |
| Dashboard | Latest state and recent events update | Not run |

## Sensor observations

| Scenario | Raw ADC | Notes |
|---|---:|---|
| Lowest simulator setting | Not measured | — |
| Highest simulator setting | Not measured | — |
| Threshold crossing | Not measured | — |

Threshold and fault bands are provisional. Do not claim calibration without measured evidence. Never test with combustible gas.
