# GasGuard

[![CI](https://github.com/ameniarouri-ops/gas-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/ameniarouri-ops/gas-guard/actions/workflows/ci.yml)

GasGuard is an educational gas-leak monitoring prototype built around an ESP32, an analog gas sensor, local alarm outputs, MQTT telemetry and a FastAPI/SQLite dashboard.

> SAFETY: This is not a certified gas detector or safety controller. Do not connect it to a real gas shutoff system, rely on it to protect people or property, or test it using combustible gas. Use certified detectors and professionally designed equipment for real installations.

## Architecture

Analog sensor -> ESP32 detector -> buzzer / LEDs / servo demonstration
                         -> Wi-Fi / MQTT -> FastAPI -> SQLite -> dashboard

The detector runs independently from the network task. A broker outage should not stop local alarm processing.

## Repository layout

- firmware/sketch.ino: ESP32 Arduino firmware and FreeRTOS tasks.
- firmware/logic.h: hardware-independent detector state machine.
- firmware/diagram.json: Wokwi ESP32 DevKit V1 circuit.
- tests/test_logic.cpp: native C++ detector tests.
- tests/test_backend.py: backend storage and payload-validation tests.
- tests/test_diagram.py: circuit wiring integrity check.
- backend/app.py: MQTT subscriber, SQLite event store, health endpoint and dashboard.
- docs/verification-checklist.md: manual simulator and integration checks.
- .github/workflows/ci.yml: host tests and ESP32 compile check.

## Detector behaviour

- Starts in FAULT (closed actuator / red indicator) until five valid sensor samples arrive.
- Uses a five-sample moving average and three consecutive threshold confirmations.
- Latches ALARM until the reading is below threshold and the reset button is pressed.
- Latches repeated invalid readings as FAULT; a valid manual reset is required.
- Network publishing runs in a lower-priority task and is not part of the local alarm decision.

The constants in firmware/logic.h are demo values only. They have not been calibrated against a physical sensor. The low/high fault bands may need adjustment for the exact sensor and simulation model.

## Wokwi simulation

1. Create an ESP32 DevKit V1 project in Wokwi.
2. Add firmware/sketch.ino, firmware/logic.h and firmware/diagram.json.
3. Add PubSubClient and ESP32Servo if the editor asks.
4. Start with a low sensor reading. After five valid samples, expect SAFE, green LED, buzzer off and the servo's configured open position.
5. Raise the gas reading. After the moving average and confirmation conditions are met, expect ALARM, buzzer, red LED and servo closed.
6. Lower the reading. The alarm remains latched until the blue reset button is pressed while the reading is valid and below threshold.

Record raw sensor values at low and high simulated gas levels. Do not call the threshold calibrated until measurements justify it.

## Run the backend

Requires Python 3.10 or newer.

    cd backend
    python -m venv .venv
    # Windows: .venv\Scripts\activate
    # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. API endpoints:
- GET /health: API and MQTT connection status.
- GET /events?limit=50: recent events, maximum 100.

The firmware and backend must use the same MQTT topic. The backend topic can be configured with GASGUARD_MQTT_TOPIC; update MQTT_TOPIC in the firmware to match.

## Run local tests

    g++ -std=c++11 -Wall -Wextra -Werror tests/test_logic.cpp -o test_logic
    ./test_logic
    pip install -r backend/requirements.txt pytest
    cd backend
    python -m pytest ../tests -q

## Security and validation limits

- The default broker is public and uses unencrypted MQTT on port 1883. Messages can be observed, spoofed or disrupted. Use an authenticated TLS broker and unique credentials before broader deployment.
- The dashboard is a demonstration interface, not an authenticated monitoring product.
- The servo is only a visual actuator in the simulation. Its angle convention is not a validated mechanical gas-valve design.
- Physical sensor calibration, ESP32 board testing, Wokwi execution, end-to-end MQTT testing and real-browser acceptance testing are not claimed until actually performed.
