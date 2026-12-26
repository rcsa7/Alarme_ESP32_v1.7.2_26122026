"""Exercise the firmware's GPIO12 alarm logic on Windows with MSVC."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_alarm_schedule import firmware_function


ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = (
    "startRelay12ViolationTimer",
    "resetRelay12Violation",
    "updateRelay12Violation",
    "performAlarmAcknowledge",
    "applyAuxRelayOutputs",
)

HOST = r"""
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
const int LOW = 0, HIGH = 1;
const int RELAY_ALARM_PIN = 14, RELAY_CH3_PIN = 12, RELAY_CH4_PIN = 13;
const int SECTOR_COUNT = 2, SECTOR_PINS[] = {19, 18};
const unsigned long RELAY12_ALARM_DELAY_MS = 5UL * 60UL * 1000UL;
bool relay12ViolationPending = false, relay12AlarmActive = false;
bool relay12TestActive = false, relay13TestActive = false, relay13ScheduledActive = false;
bool alarmTriggered = false, waitSensorsNormalizationAfterAck = false;
unsigned long relay12ViolationTime = 0, relay12CycleTime = 0;
long alarmCycleDurationMs = 500, alarmCycleIntervalMs = 700;
int relay12BlinkState = LOW;
int alarmBlinkState = LOW, pins[32] = {};
int cleared = 0, events = 0;
void applyAuxRelayOutputs();
void digitalWrite(int pin, int value) { pins[pin] = value; }
int digitalRead(int pin) { return pins[pin]; }
void clearViolationState() { ++cleared; }
void addEventLog(const char*) { ++events; }
"""

CASES = r"""
void require(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "FAILED: %s\n", message);
        std::exit(1);
    }
}
int main() {
    pins[19] = pins[18] = HIGH;
    startRelay12ViolationTimer(100);
    updateRelay12Violation(300099);
    require(pins[12] == LOW, "off before five minutes");
    startRelay12ViolationTimer(120100); // another violation after primary timeout
    updateRelay12Violation(300100);
    require(pins[12] == HIGH && relay12AlarmActive, "on at five minutes from first violation");
    updateRelay12Violation(300599);
    require(pins[12] == HIGH, "auxiliary remains on until configured on duration");
    updateRelay12Violation(300600);
    require(pins[12] == LOW && relay12AlarmActive, "auxiliary turns off after configured on duration");
    relay12TestActive = true;
    applyAuxRelayOutputs();
    require(pins[12] == HIGH, "manual test keeps auxiliary output on during off phase");
    relay12TestActive = false;
    applyAuxRelayOutputs();
    updateRelay12Violation(301299);
    require(pins[12] == LOW, "auxiliary remains off until configured interval");
    updateRelay12Violation(301300);
    require(pins[12] == HIGH && events == 1, "auxiliary restarts without repeated event");
    performAlarmAcknowledge(); // GPIO14 already auto-reset
    require(pins[12] == LOW && !relay12ViolationPending && cleared == 1,
            "ACK after primary timeout resets auxiliary");

    startRelay12ViolationTimer(1000);
    pins[19] = LOW;
    performAlarmAcknowledge();
    updateRelay12Violation(301000);
    require(pins[12] == LOW && waitSensorsNormalizationAfterAck,
            "early ACK cancels timer and blocks open sensor");

    pins[19] = HIGH;
    pins[14] = HIGH; // independent manual test, after the primary auto-reset
    startRelay12ViolationTimer(1500);
    performAlarmAcknowledge();
    require(pins[14] == HIGH, "auxiliary ACK preserves primary relay test");

    alarmTriggered = true;
    pins[14] = HIGH;
    startRelay12ViolationTimer(2000);
    performAlarmAcknowledge();
    require(!alarmTriggered && pins[14] == LOW && !waitSensorsNormalizationAfterAck,
            "ACK still silences primary alarm");

    startRelay12ViolationTimer(3000);
    updateRelay12Violation(303000);
    relay12TestActive = true;
    resetRelay12Violation(); // scheduled disarm
    require(pins[12] == HIGH && !relay12AlarmActive, "disarm preserves manual test");
    relay12TestActive = false;
    applyAuxRelayOutputs();
    require(pins[12] == LOW, "end of manual test turns output off");
    startRelay12ViolationTimer(4000);
    resetRelay12Violation();
    updateRelay12Violation(304000);
    require(pins[12] == LOW, "disarm cancels pending timer");

    startRelay12ViolationTimer(ULONG_MAX - 100UL);
    updateRelay12Violation(299898UL);
    require(pins[12] == LOW, "rollover before deadline");
    updateRelay12Violation(299899UL);
    require(pins[12] == HIGH, "rollover at deadline");
    std::puts("PASS: delayed GPIO12 alarm");
}
"""


class Relay12AlarmTest(unittest.TestCase):
    def test_firmware_relay12_alarm(self):
        source = (ROOT / "src" / "main.cpp").read_text(encoding="utf-8")
        functions = "\n\n".join(
            firmware_function(
                source[source.index("void applyAuxRelayOutputs() {"):]
                if name == "applyAuxRelayOutputs" else source,
                name,
            )
            for name in FUNCTIONS
        )
        vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
        installation = subprocess.check_output(
            [str(vswhere), "-latest", "-products", "*", "-requires",
             "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
            text=True,
        ).strip()
        self.assertTrue(installation, "Visual Studio C++ build tools are required")
        vcvars = Path(installation) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
        with tempfile.TemporaryDirectory(prefix="alarm-relay12-") as directory:
            work = Path(directory)
            (work / "relay12.cpp").write_text(HOST + functions + CASES, encoding="utf-8")
            command = (
                f'call "{vcvars}" >nul && '
                'cl /nologo /EHsc /std:c++14 /W4 /WX /O2 /MT /D_CRT_SECURE_NO_WARNINGS '
                'relay12.cpp /Fe:relay12.exe && relay12.exe'
            )
            result = subprocess.run(command, shell=True, cwd=work, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())


if __name__ == "__main__":
    unittest.main()
