> Archived walkthrough. Sections on historical scheduling and single-flag control predate the current firmware. Use the [current outline](../Slide_Outline.md) and [source excerpts](../Slide_Code.md) for the defense.

# How an ESP32 decides when to ventilate a classroom

**Group 11 · IT4735E · Architecture and code walkthrough**

Use one room throughout the talk. A manager schedules a class, the ESP32 loses
Wi-Fi after receiving the plan, and a lecturer takes manual control after
reconnection. This is an illustrative walkthrough. The automated test on the
last slide exercises the replay path separately.

Each numbered section is one slide. Put the diagram or code on screen and use
the accompanying explanation as speaker notes. File links point to the exact
implementation. Excerpts omit surrounding code and share the original logic.

## 1. Who turns on the fan when Wi-Fi drops?

**On screen**

> A class starts at 09:00. The room has already received an 08:50 fan window.
> Wi-Fi drops at 08:48. What happens at 08:50?

**Speaker notes**

The ESP32 checks its own clock, saved windows and current mode. With a valid
clock and automatic mode, it requests fan operation even while disconnected.
If the manager changes the class during the outage, the device continues
using the last schedule it received. This distinction determines how we split
the system.

## 2. Four layers and two paths to the VPS

```mermaid
flowchart BT
  subgraph Room["1 · Room hardware"]
    D[DHT22] -->|GPIO27| E[ESP32]
    C[CO₂ sensor] -->|UART RX16 / TX17| E
    R[LD2420 OT2] -->|GPIO32 on installed node| E
    E -->|GPIO26| F[Fan relay]
    E -->|GPIO25| L[Alarm LED]
    E -->|GPIO23| O[Occupancy LED]
  end
  subgraph Transport["2 · Connectivity"]
    N[Nginx TLS endpoint] <-->|WebSocket loopback| M[Mosquitto]
  end
  subgraph Services["3 · Processing and storage"]
    P[Python API and scheduler] <-->|SQLite| S[(Room database)]
    Q[Python receiver] -->|SQLite| S
  end
  subgraph Application["4 · Application"]
    B[Manager or lecturer browser]
  end
  E <-->|MQTT over WSS /mqtt| N
  P -->|MQTT over TCP| M
  M -->|MQTT over TCP| Q
  B <-->|HTTPS REST / JSON| N
  N <-->|HTTP loopback| P
```

**Speaker notes**

Follow a sensor reading from the ESP32 to SQLite, then trace a
browser request through the API. Nginx terminates TLS. Mosquitto routes
messages. The receiver writes telemetry and ACKs. The API and scheduler read
the same per-room database. The browser needs a web session and never needs
the device's broker credentials. We use MQTT for asynchronous device traffic
and HTTP for authenticated requests and history queries.

[Production routes](../../deploy/ubuntu/nginx-https.conf#L28) · [Broker listeners](../../deploy/ubuntu/mqtt-local.conf) · [Room storage](../../backend/storage.py#L42)

## 3. The firmware services commands between sensor reads

[firmware/sensor_console/sensor_console.ino · lines 118–135](../../firmware/sensor_console/sensor_console.ino#L118)

```cpp
void loop() {
  telemetry::poll();
  control::update();
  const unsigned long now = millis();
  const bool detected = digitalRead(PRESENCE_PIN) == HIGH;
  if (detected) {
    occupied = true;
    lastPresenceAt = now;
  } else if (now - lastPresenceAt >= PRESENCE_HOLD_MS) {
    occupied = false;
  }
  // Start the hold with a dark half-cycle so a dropout is visible immediately.
  const bool blink = occupied && ((now - lastPresenceAt) / 500UL) % 2;
  digitalWrite(OCCUPANCY_LED_PIN, detected || blink ? HIGH : LOW);
  if (now - lastSampleAt < SAMPLE_INTERVAL_MS) {
    delay(1);
    return;
  }
```

**Speaker notes**

Start at the top of `loop()`. The ESP32 polls communication and updates
control before checking whether another sensor sample is due. A five-second
sampling interval therefore does not impose a five-second sleep on commands.
The radar hold prevents a brief low signal from immediately clearing presence.
UART reads can still take time. This is a cooperative loop, with FreeRTOS
queues separating MQTT callbacks from command processing.

[MQTT callbacks](../../firmware/sensor_console/telemetry.h#L90) · [Command queue](../../firmware/sensor_console/telemetry.h#L257)

**Lab 4 connection.** In Wokwi, `checkMotion()` ran every pass while
`millis()` gated DHT22 reads. Here the fast path also services commands and
the relay. A PIR driving an LED became radar presence with a hold time.
Presence feeds planning, while temperature and CO₂ drive automatic thresholds.

## 4. A missing CO₂ reading must not look like clean air

[firmware/sensor_console/sensor_console.ino · lines 174–183](../../firmware/sensor_console/sensor_console.ino#L174)

```cpp
const char *co2Status = "ok";
if (ppm < 0) co2Status = "uart_error";
else if (outOfRange) co2Status = "out_of_range";
else if (elapsed < CO2_WARMUP_MS) co2Status = "warmup";
control::temperature = temperature >= -40 && temperature <= 80 ? temperature : NAN;
control::humidity = humidity >= 0 && humidity <= 100 ? humidity : NAN;
control::co2 = strcmp(co2Status, "ok") == 0 ? ppm : -1;
control::sensorError = !isfinite(control::temperature) || !isfinite(control::humidity) || ppm < 0 || outOfRange;
control::update();
telemetry::send(occupied, co2Status);
```

**Speaker notes**

Point to the difference between `warmup`, a UART error and an out-of-range
reading. The firmware gives control a sentinel value of `-1` for unavailable
CO₂ and sends the status separately. Temperature can still demand ventilation.
The next slide shows why a missing CO₂ reading cannot clear an existing
threshold request.

## 5. Three inputs determine one relay output

[firmware/sensor_console/control.h · lines 81–85](../../firmware/sensor_console/control.h#L81)

```cpp
if ((isfinite(temperature) && temperature > config.tempOn) || (co2 >= 0 && co2 > config.co2On)) {
  thresholdFan = true;
} else if (isfinite(temperature) && temperature < config.tempOff && co2 >= 0 && co2 < config.co2Off) {
  thresholdFan = false;
}
```

[firmware/sensor_console/control.h · lines 98–100](../../firmware/sensor_console/control.h#L98)

```cpp
fan = manualMode ? manualFan : thresholdFan || scheduled;
digitalWrite(RELAY_PIN, fan ? RELAY_ON : RELAY_OFF);
digitalWrite(ALARM_PIN, alarm || sensorError ? HIGH : LOW);
```

**Speaker notes**

Either high reading sets the latch. Both readings must be valid and below
their off thresholds to clear it. Between the thresholds, neither branch runs,
so the previous value survives. This avoids rapid relay switching.

In automatic mode, a schedule can start the fan before either sensor crosses a
threshold. Manual mode takes precedence. Humidity contributes to the alarm
logic. It does not drive the fan latch. The physical relay polarity is handled
by `RELAY_ON` and `RELAY_OFF`.

**Ask the audience**

At 09:00 the window ends but CO₂ is still high. Does
the fan stop? In automatic mode, the threshold latch keeps it running.

**Lab 9 comparison.** ThingsBoard raised a temperature alarm above 35 °C
and cleared it below 34 °C. Ask what happens at 34.5 °C after a high reading.
The previous state matters. In the capstone, the ESP32 uses that principle
for the fan latch with two sensor inputs. The separate alarm LED uses its
own thresholds and sensor-error flag.

## 6. The server turns a class into a candidate window

```mermaid
flowchart LR
  T[Timetable] --> A[Expected occupancy]
  H[Half-hour presence counts] --> U[Qualifying uncovered slots]
  U --> A
  A --> W[Subtract lead time]
  S[Latest room conditions] --> W
  W --> J[Merge overlapping windows]
  J --> P[Device schedule]
```

[backend/planning.py · lines 93–97](../../backend/planning.py#L93)

```python
end = start + SLOT
local = datetime.fromtimestamp(start, ROOM_ZONE)
ratio = ratios.get((local.weekday(), local.hour, local.minute), 0)
if ratio < 0.65 or any(row['start'] < end and start < row['end'] for row in classes):
    continue
```

**Speaker notes**

The timetable works from day one. The planner also groups presence by weekday
and local half-hour. It averages each qualifying day's occupied fraction.
At least two days with twelve samples each are needed for a slot. The
65 percent cutoff applies to that mean. A class wins when sources overlap.
The displayed rate describes past occupancy. It does not estimate calibrated
forecast confidence.

Raw telemetry ages out after seven days. Separate slot counts give the planner
a 28-day lookback. The forecast covers the next day.

[Presence aggregation](../../backend/planning.py#L33) · [Historical slots](../../backend/planning.py#L63)

## 7. Why the fan starts at 08:50

[backend/planning.py · lines 74–83](../../backend/planning.py#L74)

```python
def lead_seconds(reading):
    config = reading.get('config') or DEFAULTS
    temp, co2 = reading.get('temperature'), reading.get('co2')
    if ((temp is not None and temp > config['temp_on']) or
            (co2 is not None and co2 > config['co2_on'])):
        return 15 * 60
    if ((temp is not None and temp > config['temp_off']) or
            (co2 is not None and co2 > config['co2_off'])):
        return 10 * 60
    return 5 * 60
```

**Speaker notes**

Assume CO₂ lies between its off and on thresholds and temperature is low.
The middle branch returns ten minutes, so the default window runs from
08:50 until 09:00. If either reading exceeds its on threshold the lead is
fifteen minutes. Otherwise the shortest lead is five minutes.

The scheduler caches the lead as the class approaches so a changing reading
does not continually move the start time. Overlapping or touching intervals
merge, then the planner keeps up to 32 windows. The device receives start
and end times only. It needs neither class titles nor historical occupancy.

[Lead caching](../../backend/scheduler.py#L17) · [Window construction](../../backend/planning.py#L105) · [Interval merging](../../backend/planning.py#L99)

## 8. How a revised schedule reaches flash

```mermaid
sequenceDiagram
  participant S as Scheduler
  participant B as Mosquitto
  participant E as ESP32
  participant R as Receiver and SQLite
  S->>R: Read latest live revision and last command
  S->>B: Publish schedule with newer revision
  B->>E: Deliver windows and revision
  E->>E: Validate intervals and save to NVS
  E->>B: Application ACK with command ID
  B->>R: Store ACK
  E->>B: Report schedule_revision in telemetry
  B->>R: Store actual revision
```

[backend/scheduler.py · lines 39–41](../../backend/scheduler.py#L39)

```python
    version = max(int(now*1000), observed+1, last['value']['revision']+1 if last else 1)
    cmd = queue_command(db, room, 'schedule', {'revision': version, 'windows': windows}, now)
deliver(store, room, cmd)
```

[firmware/sensor_console/control.h · lines 110–115](../../firmware/sensor_console/control.h#L110)

```cpp
inline bool saveSchedule(const Schedule &value) {
  if (value.revision == schedule.revision) return true;
  if (!storageReady || nvs.putBytes("schedule", &value, sizeof(value)) != sizeof(value)) return false;
  schedule = value;
  return true;
}
```

**Speaker notes**

The backend chooses a revision above both its previous command and the
device's reported revision. The firmware rejects older revisions and treats
the current revision as a repeat. It updates the in-memory schedule only
after the write succeeds. A future telemetry sample lets the scheduler
check what the device actually has. A pending command suppresses duplicate
sends, and an applied ACK allows a short grace period for fresh telemetry.

[Device validation](../../firmware/sensor_console/telemetry.h#L204) · [Retry conditions](../../backend/scheduler.py#L29)

## 9. What survives a disconnection?

| State | Stored where | Consequence |
|---|---|---|
| Thresholds and schedule | ESP32 NVS | Loaded at boot |
| Threshold latch and manual mode | ESP32 RAM | Survive Wi-Fi loss, reset on reboot |
| Unsent samples | Bounded RAM buffer | Can replay after reconnect, lost on power failure |
| Timetable, history and command records | VPS SQLite | Available to the backend while the node is away |

[firmware/sensor_console/control.h · lines 90–97](../../firmware/sensor_console/control.h#L90)

```cpp
const int64_t now = clockTime();
bool scheduled = false;
for (size_t i = 0; i < schedule.count && schedule.windows[i].start <= now; ++i) {
  if (now < schedule.windows[i].end) {
    scheduled = true;
    break;
  }
}
```

**Speaker notes**

Return to 08:48. Losing Wi-Fi while the clock is valid still allows the
08:50 comparison to succeed. A cold boot with no valid wall clock is a
different failure. The saved schedule exists but cannot yet be matched
against the current time. Local sensor thresholds still work.
The node uses SNTP with an HTTPS Date fallback for time acquisition.

[Clock and NVS restore](../../firmware/sensor_console/control.h#L51) · [Time synchronization](../../firmware/sensor_console/clock_sync.h)

## 10. Recover live status while draining the backlog

[firmware/sensor_console/telemetry.h · lines 335–343](../../firmware/sensor_console/telemetry.h#L335)

```cpp
if (!hasIP || !connected || now < retryAtMs) return;
if (!pendingActive && queuedSamples) {
  const size_t newest = (firstSample + queuedSamples - 1) % SAMPLE_CAPACITY;
  const bool fresh = (preferFresh.exchange(false) || now - lastFreshMs >= FRESH_PUBLISH_INTERVAL_MS)
                     && now - samples[newest].capturedMs < FRESH_SAMPLE_MS;
  pending = samples[fresh ? newest : firstSample];
  if (!fresh) firstSample = (firstSample + 1) % SAMPLE_CAPACITY;
  --queuedSamples;
  pendingActive = true;
```

**Speaker notes**

A strict oldest-first queue could leave the operator looking at stale
measurements during recovery. When selecting a new pending sample, the
firmware can prioritize the newest sufficiently fresh sample after reconnect
or when another live update is due. Otherwise it advances the oldest index.
One pending publish is tracked by MQTT message ID. A matching PUBACK lets
the sender move on.

A retry may deliver the same sample twice. Across retries the application
uses the stable sample ID to recognize the same reading. The MQTT message ID
serves a different purpose and is local to the publish exchange.

[Sample encoding](../../firmware/sensor_console/telemetry.h#L288) · [PUBACK handling](../../firmware/sensor_console/telemetry.h#L326)

**Lab 7 connection.** In `TaskSend()`, a pending HTTP reading survives a
failed attempt while `TaskSensor()` continues to enqueue samples. Here
`pendingActive` survives until the matching publish acknowledgement or expiry.
The sample backlog lives in a ring buffer. The [two FreeRTOS queues](../../firmware/sensor_console/telemetry.h#L135)
carry commands and publish acknowledgements. The three pinned tasks in the
lab are a different implementation of the same separation of work.

## 11. A replay belongs in history without reviving the room

[backend/storage.py · lines 21–23](../../backend/storage.py#L21)

```sql
CREATE UNIQUE INDEX IF NOT EXISTS reading_sample ON readings(
    json_extract(payload, '$.source'), json_extract(payload, '$.sample_id')
) WHERE json_extract(payload, '$.sample_id') IS NOT NULL;
```

[backend/storage.py · lines 33–38](../../backend/storage.py#L33)

```python
def latest(db, room):
    row = db.execute("""
        SELECT received,payload FROM readings WHERE json_extract(payload, '$.source')=?
        AND json_extract(payload, '$.device_id')=? AND observed IS NULL
        ORDER BY received DESC, id DESC LIMIT 1
        """, (room.source, room.device_id)).fetchone()
```

**Speaker notes**

The receiver checks topic, room, source and device identity before accepting
a reading. It uses sample age and, when usable, capture time to set
`observed` for replayed data. History uses the capture timeline. The live
query filters for `observed IS NULL` and uses receipt time to assess freshness.

The unique index and `ON CONFLICT DO NOTHING` prevent duplicate writes.
A failed insert returns before updating the presence aggregate. Otherwise a
retry could bias tomorrow's schedule as well as today's chart.

[Message validation](../../backend/receiver.py#L72) · [Time reconstruction](../../backend/receiver.py#L49) · [Insert and aggregation](../../backend/storage.py#L65)

**Lab 8 comparison.** The individual API groups by sensor name and selects
the newest value in each group. That can combine readings taken at different
times. Our live endpoint selects one device snapshot and excludes replays.
Both implementations use a secondary ID to settle timestamp ties. Ask why
the newest database insert might represent an older observation.

## 12. What a lecturer can actually command

[web/app.js · lines 76–81](../../web/app.js#L76)

```javascript
const target = roomId;
try {
  const result = await change('/api/commands', 'POST', {type, value});
  if (target !== roomId) return;
  activeCommand = {id: result.id, type};
  $('message').textContent = 'Đang chờ thiết bị xác nhận…';
```

[backend/server.py · lines 237–240](../../backend/server.py#L237)

```python
def control(self, room, user, payload):
    kind, value = payload.get('type'), payload.get('value')
    if user.role != 'manager' and kind not in ('mode', 'fan'):
        return self.reply({'error': 'Cần quyền quản lý tòa nhà'}, 403)
```

**Speaker notes**

The browser remembers which room initiated the request. If the user switches
rooms before the response arrives, the guard prevents the previous room's
command from replacing the current status.

The server resolves the selected room against the signed-in user's
assignments before calling `control()`. A lecturer may change mode and issue
fan commands for assigned rooms. Manager-only actions include configuring
thresholds and editing the timetable. MQTT also has its own per-device topic
permissions. The web and broker checks protect different parts of the path.

[Room check](../../backend/server.py#L191) · [Command construction](../../backend/commands.py#L11)

## 13. What does “applied” prove?

```mermaid
sequenceDiagram
  participant W as Dashboard
  participant A as Python API
  participant M as Mosquitto
  participant E as ESP32
  participant R as Receiver and SQLite
  W->>A: POST /api/commands
  A->>R: Save pending ID, target and expiry
  A->>M: Publish g11/room01/command
  A-->>W: HTTP 202 with ID
  M->>E: Deliver command
  E->>E: Check ID, target, time and mode
  E->>M: Publish g11/room01/ack
  M->>R: Update matching command
  W->>A: GET /api/state
  A-->>W: Return command status and latest reading
  E->>M: Publish fresh fan state
  M->>R: Store new telemetry
```

[firmware/sensor_console/telemetry.h · lines 247–251](../../firmware/sensor_console/telemetry.h#L247)

```cpp
if (strcmp(type->valuestring, "fan") == 0 && cJSON_IsBool(value)) {
  if (!control::manualMode) return "Switch to manual mode first";
  control::manualFan = cJSON_IsTrue(value);
  return nullptr;
}
```

**Speaker notes**

Use the example of a lecturer sending a fan command while automatic mode is
active. The backend may accept the request, then the device rejects it. An
invalid ID or a different target is ignored before application ACK generation.
The server sets a five-second expiry. An addressed command that arrives too
late is rejected.

HTTP 202 means pending. MQTT PUBACK confirms broker receipt for a publish.
An application ACK reports the firmware decision. A fresh sample confirms
the reported relay state. Measuring airflow would require separate evidence.
The sequence shows one possible ordering of asynchronous events.

[Pending record and publish](../../backend/server.py#L251) · [Firmware ACK](../../firmware/sensor_console/telemetry.h#L257) · [ACK persistence](../../backend/storage.py#L78)

**Labs 3, 5, 6 and 9 connection.** The RabbitMQ consumer acknowledged a
delivery even after logging malformed JSON. The ThingSpeak client checked
the returned entry ID as well as HTTP status. The ESP32 MQTT lab validated
both LED fields before changing outputs, then published the resulting state.
ThingsBoard matched an RPC response to its request through the topic suffix.
Our command ID connects one operator action to one device decision. The
next telemetry sample answers a separate question about the current state.

## 14. Prove the design with one test and one demo

[tests/test_receiver.py · lines 75–80](../../tests/test_receiver.py#L75)

```python
self.assertTrue(self.receiver.accept_frame(self.frame(replay), received))
with self.store.connection(self.room) as db:
    self.assertEqual(latest(db, self.room), (None, None))
self.assertTrue(self.receiver.accept_frame(self.frame(live), received))
self.assertFalse(self.receiver.accept_frame(self.frame(replay), received + 1))
self.assertEqual(self.accepted, [(received, live)])
```

**Speaker notes**

Walk through the assertions. A replay is accepted into history while the
latest live reading remains empty. A fresh sample then arrives. Repeating the
replay adds nothing. Only the fresh sample triggers the live callback.

**Demo from the repository root**

```sh
python3 -m unittest discover -s tests -p test_receiver.py -k replay -v
python3 run.py
```

1. Use the local manager account in the README. Select a simulated room.
2. Open **Lịch học và quạt**. Add a class and trace its proposed window.
3. In **Tổng quan**, switch to manual, change the fan, then compare the
   command result with the reported state. Restore automatic mode.
4. Under **Cài đặt → Kịch bản thử nghiệm**, trigger the simulated network
   interruption. Explain the difference between a stale display and an
   unavailable local controller. The simulator demonstrates the interface.
   The receiver test above demonstrates replay handling.
5. Remove the demo class. Return to the opening question and identify the
   three dependencies for scheduled control during a network outage. These are a saved
   window, valid device time and automatic mode.

Keep the [benchmark tables](../IoT_Group11_Report.md#53-hardware-benchmark-results)
and [trial log](../IoT_Group11_Report.md#appendix-i-trial-operation-log) available
for questions. The key design decision is that the server plans future
operation while the ESP32 makes the final relay decision.

---

### Presenter reference | How the nine assignments connect

For deeper questions, see [From nine assignments to the IoT backend](../Assignments_and_IoT_Backend.md).
It covers the ThingsBoard decision, replay ordering and command timeouts.

Use these comparisons for discussion. The paths in the middle column are
relative to the local IT4735 course folder. For Labs 8 and 9, `Bai8/` and
`Bai9/` sit under `last_assignments/CaNhan_202416803/`. The comparisons
describe shared patterns. They do not establish that code was copied or
that each assignment preceded the project.

| Lab | What the solution actually does | Where to point in the capstone |
|---|---|---|
| 1 · HTTP API | `bai1_lab/server.py` returns simulated JSON through `GET /api/sensors`. The individual `bai1_http_api/` client also reads and writes ThingSpeak data. | [Python HTTP handler](../../backend/server.py#L94) uses the same standard-library server pattern. The dashboard reads authenticated room state and history. MQTT carries device readings. |
| 2 · MQTT | `bai2_mqtt/lab_nhom11/subscriber.py` subscribes at QoS 1 and handles invalid JSON. The individual subscriber uses a wildcard. | [Receiver](../../backend/receiver.py#L72) routes telemetry and ACKs by room and verifies device ID and source before saving. [Storage](../../backend/storage.py#L65) suppresses repeat sample IDs. |
| 3 · AMQP | `bai3_amqp/consumer.py` declares a durable RabbitMQ queue, sets prefetch to one and explicitly acknowledges deliveries. | [Firmware ACK](../../firmware/sensor_console/telemetry.h#L257) reports an application decision. RabbitMQ is a comparison point. The deployed broker is Mosquitto, and the ESP32 backlog is volatile. |
| 4 · ESP32 in Wokwi | `bai4_wokwi/sketch.ino` lines 121–130 separate continuous PIR checks from timed DHT22 reads. | [Main loop](../../firmware/sensor_console/sensor_console.ino#L118) polls radar and control between samples. The physical device adds UART CO₂ and a relay. |
| 5 · ESP32 HTTP | `bai5_http/lab_nhom11/sketch.ino` compares GET, form POST and JSON POST. The individual `sendThingSpeak()` checks response content and spaces retries. | [Publish and retry](../../firmware/sensor_console/telemetry.h#L326) uses asynchronous MQTT. [Broker setup](../../firmware/sensor_console/telemetry.h#L154) supplies a CA certificate for production WSS. |
| 6 · ESP32 MQTT | `bai6_mqtt/sketch.ino` lines 23–45 validate the LED command before GPIO changes. The sketch publishes retained LED state. | [MQTT callback](../../firmware/sensor_console/telemetry.h#L90) rejects retained commands and queues complete messages. [Command processing](../../firmware/sensor_console/telemetry.h#L226) checks target, expiry and mode before actuation. |
| 7 · FreeRTOS | `bai7_freertos/sketch.ino` lines 48–82 and 149–179 separate sensor production from HTTP delivery with a bounded queue and pending reading. | [Firmware queues](../../firmware/sensor_console/telemetry.h#L135) separate MQTT callbacks from control. [Replay](../../firmware/sensor_console/telemetry.h#L326) gives fresh samples a chance to pass the backlog. |
| 8 · Web API | The group ASP.NET Core API provides CRUD. The individual `Bai8/IoTApi/Controllers/SensorDataController.cs` adds bounded time queries and latest-per-sensor selection using EF Core and SQLite. | [Python and SQLite](../../backend/storage.py#L92) bound time ranges and sample across the chart interval. [Access rules](../../backend/access.py#L40) scope each user by room or building. |
| 9 · ThingsBoard | `Bai9/device.py` provisions a simulated device, publishes readings and correlates LED RPC replies. The report also compares HTTP connection reuse and MQTT on loopback. | [Provisioning](../../deploy/ubuntu/provision.py), [commands](../../backend/commands.py#L11) and [local control](../../firmware/sensor_console/control.h#L80) implement selected platform functions in our own stack. The lab benchmark cannot establish ESP32-to-VPS performance. |

**What the capstone adds.** Trace one class from the timetable through
[historical occupancy](../../backend/planning.py#L63), [window merging](../../backend/planning.py#L99),
[revision checks](../../backend/scheduler.py#L24) and [NVS storage](../../firmware/sensor_console/control.h#L110).
That is where the separate lab exercises come together. A future class can
cause an action after the network goes down because the device already has
the plan and can evaluate it locally.
