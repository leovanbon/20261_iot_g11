# Classroom presence sensing and ventilation control

**Group 11 | Controller design and verification | 24 December 2026**

The LD2420 sometimes reports no presence while someone is still in the room.
The practical question is how long the controller should wait before it treats
the classroom as vacant. A short wait can interrupt ventilation for a seated
student. A long wait can keep a fan running after everyone leaves.

**Implemented in the 24 December revision.** The ESP32 uses the occupied
temperature limits at boot and immediately on detection. After 120 seconds
without OT2 HIGH it selects the vacant pair. The separate green LED hold
remains three seconds. CO₂ limits are shared and pre-ventilation uses the
timetable only. The timeout is configurable and still needs classroom tuning.

## 1. Follow the signal on the installed board

```mermaid
flowchart LR
    R["LD2420 OT2"] -->|GPIO32| P["ESP32 reads digital level"]
    P --> H["Three-second software hold"]
    P --> L["Green LED on GPIO23"]
    H --> L
    H -->|occupied| T["Telemetry every five seconds"]
    T -->|MQTT| B["Receiver and room database"]
    B --> D["Dashboard and history"]
    P --> V["Vacancy timer"]
    V --> X
    F["Planner"] -->|MQTT schedule| S["Saved windows in ESP32 NVS"]
    K["Class timetable"] --> F
    S --> A["Local fan decision"]
    X["Temperature and CO₂ hysteresis"] --> A
    M["Manual mode and requested state"] --> A
    A -->|GPIO26| Y["Relay"]
```

The installed sample uses GPIO32 for OT2. The sketch defaults to GPIO33.
GPIO23 drives the green LED through a series resistor to ground. GPIO25
remains the alarm output. The [firmware loop](../firmware/sensor_console/sensor_console.ino#L118)
reads OT2 more often than it sends telemetry.

| OT2 at the last poll | Time since the last HIGH | Green LED | Firmware `occupied` |
|---|---|---|---|
| HIGH | Just detected | Steady on | True |
| LOW after a detection | Under 3 s | Starts dark, toggles every 0.5 s while polled | True |
| LOW | At least 3 s, or no detection since boot | Off | False |

The LED shows the module's digital output and the ESP32 hold. It cannot
show individual radar reflections, count people or identify a sensor fault.
A dropout shorter than half a second can look like a brief dark flash.
Sensor reads can delay loop updates. A dashboard sample can miss the whole
blink interval. A disconnected dashboard should show unknown presence.

The [earlier circuit record](../evaluation/results/ket-qua-kiem-tra-mach-cuoi-ky.json)
lists `radar_gate = 1` and `radar_hold_s = 15`. It does not establish the
current gate limits or the effective classroom range. The module can hold
OT2 high after motion stops. The ESP32's three-second hold starts from the
last HIGH it reads. Measure departure to OT2 LOW and OT2 LOW to clearance
separately. Do not assume a fixed 18-second delay.

## 2. Why the fan can run in an empty room

The [controller](../firmware/sensor_console/control.h#L111) updates
independent temperature and CO₂ requests. Either request or a saved fan
window can run the relay. Manual control has priority.

```cpp
fan = manualMode ? manualFan : thermalDemand || co2Demand || scheduled;
```

Even after the LED goes dark the occupied limits apply until the timeout.
At 32 °C and 600 ppm, with default settings and no active window, the fan
turns off when vacancy is confirmed. At 34 °C an already running fan can
remain on because the vacant off threshold is 33 °C. The alarm LED uses
independent limits. A warning alone never requests the fan.

## 3. Occupancy-aware controller

### Keep sensing and control timers separate

Continue reporting the short-held presence signal so the dashboard and
history remain comparable with earlier data. Track the active control profile
separately. Extending the existing `occupied` value to five minutes would
also inflate the historical occupied fraction and conceal short dropouts.

```mermaid
stateDiagram-v2
    [*] --> Unknown
    Unknown --> Occupied: First HIGH
    Unknown --> Vacant: No HIGH for the full startup timeout
    Occupied --> Waiting: OT2 goes LOW
    Waiting --> Occupied: Any new HIGH
    Waiting --> Vacant: Vacancy timeout since last HIGH
    Vacant --> Occupied: Any new HIGH
```

Use the occupied profile during startup, detection and the waiting period.
Only confirmed vacancy selects the relaxed profile. Start the timer from
the last raw HIGH so the three-second display hold does not get added twice.
Use elapsed device uptime for this timer. Wall-clock synchronization is
needed for class windows, while elapsed time works through a Wi-Fi outage.

Use 120 s initially and compare it with 300 s in the field. Neither
setting has been validated for classroom coverage. OT2 alone cannot
distinguish a disconnected or stuck-low sensor from an empty room. Set
both temperature pairs equal if detection cannot be trusted.

### Profile settings

The table gives factory values. The
[firmware defaults](../firmware/sensor_console/control.h#L17) can be changed
through stored settings. Read the actual configuration before a trial.

| Profile | Temperature ON / OFF | CO₂ ON / OFF |
|---|---|---|
| Occupied or uncertain | 30 / 28 °C | 1,000 / 800 ppm |
| Confirmed vacancy | 35 / 33 °C | 1,000 / 800 ppm |

Keep CO₂ thresholds common so an unreliable radar cannot relax CO₂ control.
Use separate temperature and CO₂ latches. Re-evaluate temperature immediately
on a profile change, keeping its previous state inside the new hysteresis
band. A missing reading cannot clear its own demand. Leave alarm thresholds
independent. A high-temperature warning can therefore remain active even
when the vacant profile allows the fan to stop.

```text
Control logic, evaluated on the ESP32

profile = vacant only after confirmed absence, otherwise occupied
thermal_request = hysteresis(temperature, profile, previous_thermal_request)
air_request = hysteresis(co2, shared_limits, previous_air_request)
automatic_request = thermal_request OR air_request OR active_saved_window
relay = manual_request if manual_mode else automatic_request
```

Separate latches change one existing behavior. If temperature started the fan,
then cooled below its off threshold while CO₂ stayed between its limits
without ever demanding ventilation, the previous shared latch stays on.
Separate latches allow the fan to stop. The unit tests cover this case.

### Worked example and acceptance checks

Assume automatic mode, valid readings and no active window unless specified.
These are expected outcomes under the default settings, not measurements.

| Event | Expected decision |
|---|---|
| Empty room, 32 °C and 600 ppm, vacancy confirmed | Thermal request clears below 33 °C. Fan off. |
| A student enters under the same conditions | Occupied profile applies immediately. Temperature exceeds 30 °C. Fan on. |
| OT2 goes LOW for 20 s while the student reads | Green LED clears after the short hold. The occupied control profile remains active. |
| OT2 goes HIGH again | Reset the vacancy timer. No profile change. |
| Everyone leaves, the timeout expires and conditions remain unchanged | Vacant profile applies. Fan off. |
| CO₂ exceeds 1,000 ppm during vacancy | CO₂ requests the fan regardless of the temperature profile. |
| A saved window starts before class with both demands clear | Fan runs until the window ends or manual mode takes precedence. |
| The operator takes manual control | Preserve the current fan state on entry. Honor the subsequent manual command. |

### Configuration, migration and verification

- **Firmware.** The loader reads `thresholdsV2` first. On upgrade it can
  read the original seven thresholds, retain the occupied, CO₂ and alarm
  settings, and raise each vacant default if needed to match a higher
  occupied limit. The next changed configuration is saved under the new
  key. Schedule revisions remain independent.
- **Configuration.** Send `vacant_temp_on`, `vacant_temp_off` and
  `vacancy_seconds` together. Each vacant limit must be at least its occupied
  counterpart, each off limit lower than its on limit, and the timer an
  integer from 5 to 1800 seconds. Five seconds is useful for simulator tests.
- **Telemetry.** Fresh samples include `occupied`, `profile`,
  `vacancy_remaining_s` and `fan_reason`. The latter reports one reason
  in priority order: manual, CO₂, temperature, schedule or idle. Multiple
  requests can be active together. The dashboard hides the new fields for
  older devices. A live reading may show no recent detection and still
  use occupied limits.
- **Planning.** Only classes generate windows. Lead times use the occupied
  thresholds and shared CO₂ limits. The scheduler replaces obsolete windows
  on the next successful sync. Existing presence aggregates expire after
  28 days as new readings arrive. No new aggregates are written.
- **Tests.** `tests/test_firmware_control.py` exercises the actual C++
  controller with simulated pins, time and NVS. `evaluation/check_dashboard.py`
  uses the simulated heat-only scenario to check switching and CO₂ demand.
  Neither substitutes for a labelled radar trial.

## 4. Hardware test protocol

**Status.** Intermittent detection was reported by the operator. The [post-upgrade readings](../evaluation/results/occupancy-profile-20261224.json)
confirm automatic mode with the occupied profile active. The installed
occupied limits are 26/24 °C. The vacant pair is 35/33 °C. Visual
confirmation of the full LED sequence, seated detection gaps, effective range
and departure delay remain open. The earlier circuit benchmark predates the
new LED. No data below are field results.

Use an independent observer or time-aligned recording to label actual
occupancy. Mark the sensor position, orientation, enclosure, desk locations
and distances. Keep them fixed across repeated trials. Keep the observer
outside the sensing area. Test one person at a time before group trials.

| Trial | Suggested procedure | What to record |
|---|---|---|
| Empty room | Observe five minutes each with fan off and on | False detections, their duration and whether they coincide with fan operation |
| Arrival and range | Start with LED off. Walk across the field at 0.5, 1, 1.5, 2, 3 m and farther where space permits. Repeat three times per mark. | Successful detections per attempt and time to steady green |
| Seated occupancy | At representative seats, type and then read quietly for five minutes each. Include a desk obstruction. | Longest continuous LOW while occupied, false vacancy time and missed seats |
| Departure | Leave the coverage area completely. Repeat five times. | Departure time, first LOW, last re-detection and final LED clearance |
| Enclosure | Repeat the weakest seat and empty-room trials with the open box in its intended position | Changes in detection or false triggers relative to the uncovered board |
| Recovery | Interrupt Wi-Fi with a synchronized schedule and valid clock | Local LED, relay state, dashboard freshness and replay after reconnect |

The current serial output samples the held flag about every five seconds.
For precise timing, add a timestamped OT2 transition logger or use an
independent logic capture. LED observations alone give approximate timings.
If a transition was missed, mark it unknown. Do not infer raw edges from
five-second telemetry.

**Blank trial record** · Repeat one row per event. Use the same time base
for observed human activity and device transitions.

| Trial ID | Seat / distance | Fan and enclosure | Actual arrival / departure | OT2 HIGH / LOW | Held flag cleared | Notes |
|---|---|---|---|---|---|---|
| Pending | | | | | | |

For each candidate timeout, replay the same recorded edges and compare
false-vacancy seconds while people were present, time spent in the occupied
profile after departure, and the number of unnecessary profile changes.
Select the shortest timeout that covers observed seated dropouts, then test
it on a separate session. If no candidate is reliable across the intended
seats, retain single-profile control and investigate radar placement.

To isolate the effect of the radar, compare single-profile and dual-profile
control with identical timetable windows and environmental inputs. Compare
historical planning separately. Report fan runtime and empty-room runtime
as durations. Energy savings require power measurements, and ventilation
effectiveness requires evidence of outdoor air exchange.
