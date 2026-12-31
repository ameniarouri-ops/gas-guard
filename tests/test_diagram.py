import json
from pathlib import Path

def test_wokwi_diagram_matches_firmware_pins():
    diagram=json.loads((Path(__file__).parents[1]/"firmware"/"diagram.json").read_text())
    connections={tuple(c[:2]) for c in diagram["connections"]}
    expected={("gas:AOUT","esp:D34"),("bz:2","esp:D25"),("r:A","esp:D26"),
              ("g:A","esp:D27"),("sv:PWM","esp:D18"),("btn:1.l","esp:D4")}
    assert expected <= connections
    types={part["type"] for part in diagram["parts"]}
    assert "wokwi-esp32-devkit-v1" in types and "wokwi-gas-sensor" in types
