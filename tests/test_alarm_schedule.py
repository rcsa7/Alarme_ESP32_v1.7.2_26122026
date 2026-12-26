"""Run the firmware's actual schedule functions on the Windows host with MSVC.

Usage: python tests\\test_alarm_schedule.py
Requires Visual Studio C++ build tools; does not connect to or flash the ESP32.
"""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = (
    "isInsideArmedWindow",
    "dayHasEnabledSlots",
    "isInsideWeeklyWindow",
    "isInsideActiveScheduleWindow",
    "copyDayToActiveSchedule",
    "setActiveWindowSummary",
    "selectActiveSchedule",
    "isInsideAnyArmedWindow",
)

HOST = r"""
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <string>
using String = std::string;
int parseTimeToSeconds(const String& value) {
    int h, m, s;
    if (std::sscanf(value.c_str(), "%d:%d:%d", &h, &m, &s) != 3) return -1;
    if (h < 0 || h > 23 || m < 0 || m > 59 || s < 0 || s > 59) return -1;
    return h * 3600 + m * 60 + s;
}
size_t strlcpy(char* target, const char* source, size_t size) {
    size_t length = std::strlen(source);
    if (size) {
        size_t copied = length < size - 1 ? length : size - 1;
        std::memcpy(target, source, copied);
        target[copied] = '\0';
    }
    return length;
}
struct ScheduleSlot { bool enabled; char arm[9]; char disarm[9]; };
const uint8_t MAX_WINDOWS_PER_DAY = 3;
ScheduleSlot weeklySchedule[7][MAX_WINDOWS_PER_DAY];
ScheduleSlot monthlySchedule[31][MAX_WINDOWS_PER_DAY];
ScheduleSlot activeScheduleWindows[MAX_WINDOWS_PER_DAY * 2];
uint8_t activeScheduleWindowCount = 0;
uint8_t activeCurrentDayWindowCount = 0;
char armTime[9] = "22:00:00", disarmTime[9] = "06:00:00";
char activeArmTime[9], activeDisarmTime[9], activeScheduleSource[16];
String currentTimeFormatted;
int testWeekDay = 0, testMonthDay = 1;
bool validDate = true;
bool getCurrentDateParts(int& weekDay, int& monthDay) {
    weekDay = testWeekDay;
    monthDay = testMonthDay;
    return validDate;
}
void setDayScheduleDefault(ScheduleSlot slots[], bool enabled, const char* arm, const char* disarm) {
    for (int i = 0; i < MAX_WINDOWS_PER_DAY; ++i) {
        slots[i].enabled = enabled && i == 0;
        strlcpy(slots[i].arm, arm, sizeof(slots[i].arm));
        strlcpy(slots[i].disarm, disarm, sizeof(slots[i].disarm));
    }
}
"""

CASES = r"""
int checks = 0;
void require(bool condition, const char* message) {
    ++checks;
    if (!condition) {
        std::fprintf(stderr, "FAILED: %s (day=%d time=%s source=%s)\n",
            message, testWeekDay, currentTimeFormatted.c_str(), activeScheduleSource);
        std::exit(1);
    }
}
void reset() {
    for (auto& day : weeklySchedule)
        setDayScheduleDefault(day, false, armTime, disarmTime);
    for (auto& day : monthlySchedule)
        setDayScheduleDefault(day, false, armTime, disarmTime);
    validDate = true;
}
void slot(ScheduleSlot& item, const char* arm, const char* disarm) {
    item.enabled = true;
    strlcpy(item.arm, arm, sizeof(item.arm));
    strlcpy(item.disarm, disarm, sizeof(item.disarm));
}
bool evaluate(int day, const char* time) {
    testWeekDay = day;
    currentTimeFormatted = time;
    selectActiveSchedule();
    require(activeScheduleWindowCount <= MAX_WINDOWS_PER_DAY * 2, "active capacity");
    return isInsideAnyArmedWindow(currentTimeFormatted);
}
void expect(int day, const char* time, bool armed, const char* source) {
    require(evaluate(day, time) == armed, "armed state");
    require(std::strcmp(activeScheduleSource, source) == 0, "schedule priority");
}
int main() {
    // The day-of-start rule, midnight, exact boundaries and Saturday/Sunday wrap.
    for (int day = 0; day < 7; ++day) {
        reset();
        int next = (day + 1) % 7;
        slot(weeklySchedule[day][0], "22:00:00", "04:00:00");
        slot(weeklySchedule[next][0], "22:00:00", "06:00:00");
        slot(monthlySchedule[0][0], "00:00:00", "23:59:59");
        expect(day, "03:00:00", false, "weekly");
        expect(day, "21:59:59", false, "weekly");
        expect(day, "22:00:00", true, "weekly");
        expect(day, "23:59:59", true, "weekly");
        expect(next, "00:00:00", true, "weekly");
        expect(next, "03:59:59", true, "weekly");
        require(std::strcmp(activeDisarmTime, "04:00:00") == 0, "inherited summary");
        expect(next, "04:00:00", false, "weekly");
        expect(next, "05:59:59", false, "weekly");
        expect(next, "21:59:59", false, "weekly");
        expect(next, "22:00:00", true, "weekly");
        require(std::strcmp(activeDisarmTime, "06:00:00") == 0, "current summary");
    }
    // Three current windows plus three inherited windows must fit and overlap.
    reset();
    for (int i = 0; i < MAX_WINDOWS_PER_DAY; ++i) {
        slot(weeklySchedule[0][i], "22:00:00", "04:00:00");
        slot(weeklySchedule[1][i], "03:00:00", "08:00:00");
    }
    expect(1, "03:59:59", true, "weekly");
    require(activeScheduleWindowCount == 6, "six selected windows");
    expect(1, "04:00:00", true, "weekly");
    expect(1, "07:59:59", true, "weekly");
    expect(1, "08:00:00", false, "weekly");
    // All three current slots are independent; disabled/equal slots do not arm.
    reset();
    slot(weeklySchedule[2][0], "08:00:00", "10:00:00");
    slot(weeklySchedule[2][1], "12:00:00", "14:00:00");
    slot(weeklySchedule[2][2], "18:00:00", "18:00:00");
    expect(2, "08:00:00", true, "weekly");
    expect(2, "10:00:00", false, "weekly");
    expect(2, "12:00:00", true, "weekly");
    expect(2, "14:00:00", false, "weekly");
    expect(2, "18:00:00", false, "weekly");
    weeklySchedule[2][0].enabled = false;
    expect(2, "09:00:00", false, "weekly");
    // Inheritance outranks monthly only until it ends if today has no weekly rule.
    reset();
    slot(weeklySchedule[0][0], "22:00:00", "04:00:00");
    slot(monthlySchedule[0][0], "08:00:00", "18:00:00");
    expect(1, "03:59:59", true, "weekly");
    expect(1, "04:00:00", false, "monthly");
    expect(1, "08:00:00", true, "monthly");
    slot(monthlySchedule[0][0], "22:00:00", "06:00:00");
    expect(1, "04:00:00", true, "monthly");
    monthlySchedule[0][0].enabled = false;
    expect(1, "04:00:00", true, "fallback");
    // Monthly date selection and invalid-date fallback retain their behavior.
    reset();
    testMonthDay = 31;
    slot(monthlySchedule[30][0], "08:00:00", "18:00:00");
    expect(3, "09:00:00", true, "monthly");
    testMonthDay = 1;
    expect(3, "09:00:00", false, "fallback");
    validDate = false;
    slot(weeklySchedule[3][0], "08:00:00", "18:00:00");
    expect(3, "09:00:00", false, "fallback");
    // Exhaustive second-by-second regression for the unchanged generic evaluator.
    const ScheduleSlot pairs[] = {
        {true, "08:00:00", "18:00:00"},
        {true, "22:00:00", "06:00:00"},
        {true, "12:00:00", "12:00:00"}
    };
    for (const auto& pair : pairs) {
        int start = parseTimeToSeconds(pair.arm), end = parseTimeToSeconds(pair.disarm);
        for (int second = 0; second < 86400; ++second) {
            char time[9];
            std::snprintf(time, sizeof(time), "%02d:%02d:%02d",
                second / 3600, (second / 60) % 60, second % 60);
            bool generic = start == end ? false :
                start < end ? second >= start && second < end :
                second >= start || second < end;
            require(isInsideArmedWindow(time, pair.arm, pair.disarm) == generic, "generic unchanged");
            bool today = start != end && second >= start && (start > end || second < end);
            bool previous = start > end && second < end;
            require(isInsideWeeklyWindow(time, pair, false) == today, "weekly current-day seconds");
            require(isInsideWeeklyWindow(time, pair, true) == previous, "weekly inherited seconds");
        }
    }
    reset();
    slot(weeklySchedule[0][0], "22:00:00", "00:00:00");
    expect(0, "23:59:59", true, "weekly");
    slot(weeklySchedule[1][0], "12:00:00", "12:00:00");
    expect(1, "00:00:00", false, "weekly");
    require(!isInsideWeeklyWindow("--:--:--", weeklySchedule[0][0], false), "invalid time");
    std::printf("PASS: %d schedule checks\n", checks);
}
"""


def firmware_function(source, name):
    """Extract complete definitions, not a reimplementation of the scheduler."""
    start = source.index(f"bool {name}(") if name.startswith(("is", "day")) else source.index(f"void {name}(")
    opening = source.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]


class AlarmScheduleTest(unittest.TestCase):
    def test_firmware_schedule(self):
        source = (ROOT / "src" / "main.cpp").read_text(encoding="utf-8")
        functions = "\n\n".join(firmware_function(source, name) for name in FUNCTIONS)
        vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
        installation = subprocess.check_output(
            [str(vswhere), "-latest", "-products", "*", "-requires",
             "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
            text=True,
        ).strip()
        self.assertTrue(installation, "Visual Studio C++ build tools are required")
        vcvars = Path(installation) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
        with tempfile.TemporaryDirectory(prefix="alarm-schedule-") as directory:
            work = Path(directory)
            (work / "schedule.cpp").write_text(HOST + functions + CASES, encoding="utf-8")
            command = (
                f'call "{vcvars}" >nul && '
                'cl /nologo /EHsc /std:c++14 /W4 /WX /O2 /MT /D_CRT_SECURE_NO_WARNINGS '
                'schedule.cpp /Fe:schedule.exe && schedule.exe'
            )
            result = subprocess.run(command, shell=True, cwd=work, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())


if __name__ == "__main__":
    unittest.main()
